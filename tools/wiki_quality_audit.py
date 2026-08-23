"""Read-only batch audit for the evidence-backed wiki core.

This is a cheap gate, not an AI lore reviewer. It finds mechanical exceptions so
human attention is spent only on concrete rows that need a source check.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "data/wiki"
ENTITY_DIR = WIKI / "entities"
ALLOWED_TYPES = {"персонаж", "существо", "предмет", "место", "группа", "термин", "временный визуальный объект"}
EXPECTED = {
    "ent-": {"персонаж", "существо"},
    "obj-": {"предмет"},
    "loc-": {"место"},
    "grp-": {"группа"},
    "term-": {"термин"},
    "vis-": {"временный визуальный объект"},
}
TECHNICAL_PROSE = re.compile(
    r"\b(?:субтитр\w*|ocr|whisper|архив\w*|сло[йя]\w*|карточк\w*|"
    r"идентификатор\w*|редактор\w*|техническ\w*)\b",
    re.IGNORECASE,
)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def entity(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    fields = dict(re.findall(r"^- (ID|Тип|Состояние): `?(.+?)`?$", text, re.MULTILINE))
    history = re.search(r"^## История\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    status = fields.get("Состояние", "")
    return {
        "id": fields.get("ID", path.stem),
        "type": fields.get("Тип", "не определён"),
        "hidden": "не публиковать" in text.lower() or "временн" in status.lower(),
        "history": history.group(1).strip() if history else "",
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    entities = {item["id"]: item for item in (entity(path) for path in ENTITY_DIR.glob("*.md") if path.name != "README.md")}
    media = {item["id"]: item for path in (WIKI / "media").glob("*.json") for item in json.loads(path.read_text(encoding="utf-8"))}
    appearances = jsonl(WIKI / "appearances.jsonl")
    relations = jsonl(WIKI / "relations/relations.jsonl")
    media_decisions = {item["entity_id"] for item in jsonl(WIKI / "MEDIA_REVIEW_DECISIONS.jsonl")}
    issues: list[dict] = []

    for item in entities.values():
        if item["type"] not in ALLOWED_TYPES:
            issues.append({"kind": "invalid_type", "id": item["id"], "detail": item["type"]})
        prefix = next((value for key, value in EXPECTED.items() if item["id"].startswith(key)), None)
        if prefix and item["type"] not in prefix:
            issues.append({"kind": "type_prefix_conflict", "id": item["id"], "detail": item["type"]})
        if not item["hidden"]:
            if not item["history"]:
                issues.append({"kind": "missing_history", "id": item["id"]})
            if ";" in item["history"]:
                issues.append({"kind": "semicolon_in_history", "id": item["id"]})
            if TECHNICAL_PROSE.search(item["history"]):
                issues.append({"kind": "technical_prose", "id": item["id"]})

    appearances_by_entity = Counter()
    for item in appearances:
        appearances_by_entity[item.get("entity_id")] += 1
        if item.get("entity_id") not in entities:
            issues.append({"kind": "appearance_unknown_entity", "id": item.get("id"), "detail": item.get("entity_id")})
        medium = media.get(item.get("media_id"))
        if not medium:
            issues.append({"kind": "appearance_unknown_media", "id": item.get("id"), "detail": item.get("media_id")})
        elif not (ROOT / medium.get("frame", "")).exists():
            issues.append({"kind": "missing_media_frame", "id": item.get("id"), "detail": medium.get("frame")})

    seen_relations = set()
    for item in relations:
        if item.get("from_id") not in entities or item.get("to_id") not in entities:
            issues.append({"kind": "relation_unknown_entity", "id": item.get("id")})
        evidence = item.get("evidence", {})
        key = (item.get("from_id"), item.get("predicate"), item.get("to_id"), evidence.get("video_id"), evidence.get("start"), evidence.get("end"))
        if key in seen_relations:
            issues.append({"kind": "duplicate_relation", "id": item.get("id")})
        seen_relations.add(key)

    missing_media = [item["id"] for item in entities.values() if not item["hidden"] and not appearances_by_entity[item["id"]]]
    verified_no_frame = [entity_id for entity_id in missing_media if entity_id in media_decisions]
    unresolved_media = [entity_id for entity_id in missing_media if entity_id not in media_decisions]
    summary = {
        "entities_total": len(entities),
        "entities_published": sum(not item["hidden"] for item in entities.values()),
        "type_counts": dict(sorted(Counter(item["type"] for item in entities.values()).items())),
        "published_without_frame": len(missing_media),
        "verified_no_frame": len(verified_no_frame),
        "unresolved_media": len(unresolved_media),
        "issue_counts": dict(sorted(Counter(item["kind"] for item in issues).items())),
        "issues": issues,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
