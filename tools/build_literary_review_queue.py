"""Rank public articles that most need a human literary completeness review.

This does not judge style automatically. It uses only measurable signals:
many source facts/relations with little narrative text, or a very short
history.  The result lets an editor read the highest-risk cards first.
"""
from __future__ import annotations

import json
import re
import hashlib
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "data/wiki"
ENTITY = WIKI / "entities"
OUT = WIKI / "LITERARY_REVIEW_QUEUE.md"
REVIEW_LOG = WIKI / "LITERARY_REVIEW_LOG.jsonl"
FACT = re.compile(r"^- TT-\d+, ", re.MULTILINE)


def card(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    entity_id = re.search(r"^- ID: `?(.+?)`?$", text, re.MULTILINE).group(1)
    name = re.search(r"^# (.+)$", text, re.MULTILINE).group(1)
    status = re.search(r"^- Состояние: (.+)$", text, re.MULTILINE).group(1)
    history_match = re.search(r"^## История\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    history = history_match.group(1).strip() if history_match else ""
    return {"id": entity_id, "name": name, "hidden": "временн" in status.lower() or "не публиковать" in status.lower(), "facts": len(FACT.findall(text)), "history": history, "text": text}


def signature(item: dict, relations: list[dict]) -> str:
    """Fingerprint only evidence and relations, not literary wording itself."""
    fact_lines = [line for line in item["text"].splitlines() if FACT.match(line)]
    related = [relation for relation in relations if item["id"] in (relation["from_id"], relation["to_id"])]
    payload = "\n".join(fact_lines) + "\n" + "\n".join(
        json.dumps(relation, ensure_ascii=False, sort_keys=True) for relation in related
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def latest_reviews() -> dict[str, dict]:
    if not REVIEW_LOG.exists():
        return {}
    result = {}
    for line in REVIEW_LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            result[record["entity_id"]] = record
    return result


def main() -> None:
    relations = [json.loads(line) for line in (WIKI / "relations/relations.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    relation_counts = Counter(entity_id for relation in relations for entity_id in (relation["from_id"], relation["to_id"]))
    reviews = latest_reviews()
    items = []
    reviewed_current = 0
    for item in (card(path) for path in ENTITY.glob("*.md") if path.name != "README.md"):
        if item["hidden"]:
            continue
        paragraphs = [paragraph for paragraph in item["history"].split("\n\n") if paragraph.strip()]
        words = len(re.findall(r"\w+", item["history"], re.UNICODE))
        relations_count = relation_counts[item["id"]]
        density = item["facts"] + relations_count * 2
        score = density * 12 - words - len(paragraphs) * 8
        fingerprint = signature(item, relations)
        review = reviews.get(item["id"])
        if review and review.get("evidence_fingerprint") == fingerprint:
            reviewed_current += 1
            continue
        items.append({**item, "relations": relations_count, "paragraphs": len(paragraphs), "words": words, "priority": score})
    items.sort(key=lambda item: (-item["priority"], -item["facts"], item["name"].casefold()))
    lines = ["# Очередь литературной проверки", "", "Это не оценка качества текста. Порядок рассчитан по сочетанию числа источников/связей и объёма истории, чтобы сначала читать карточки с наибольшим риском неполного пересказа.", "", f"Проверено без новых доказательных изменений: **{reviewed_current}**. Требуют литературной проверки: **{len(items)}**.", "", "Карточка возвращается в очередь только после изменения её доказательных наблюдений или связей. Изменение одной лишь литературной формулировки не считается новым лором.", "", "| Статья | Фактов | Связей | Абзацев | Слов | Приоритет |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for item in items:
        lines.append(f"| {item['name']} (`{item['id']}`) | {item['facts']} | {item['relations']} | {item['paragraphs']} | {item['words']} | {item['priority']} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"reviewed_current": reviewed_current, "needs_review": len(items), "top": [{key: item[key] for key in ('id', 'name', 'facts', 'relations', 'words', 'priority')} for item in items[:12]], "output": str(OUT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
