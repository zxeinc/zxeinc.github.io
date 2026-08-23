"""Audit structural coverage from video observation maps into the wiki core.

This is deliberately conservative: it verifies links and source intervals, not
the artistic interpretation of a source.  It makes a small queue of records
that need semantic reading instead of asking an editor to reread every card.
"""
from __future__ import annotations

import json
import re
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data/tiktok/records/rebuild_2026-08-19"
WIKI = ROOT / "data/wiki"
ENTITY = WIKI / "entities"
OBS = re.compile(r"^- `?(OBS-RB-\d+-\d+)`? — (\d\d:\d\d:\d\d\.\d{3})(?:–(\d\d:\d\d:\d\d\.\d{3}))?,", re.MULTILINE)
ROW = re.compile(r"^\| `?(OBS-RB-\d+-\d+)`? \| (.+) \|$", re.MULTILINE)
ID = re.compile(r"\b(?:ent|obj|loc|grp|term|vis|rel|app|med)-[a-z0-9-]+\b")
FACT = re.compile(r"^- (TT-\d+), (\d\d:\d\d:\d\d\.\d{3})(?:–(\d\d:\d\d:\d\d\.\d{3}))?:", re.MULTILINE)


def seconds(value: str) -> float:
    hours, minutes, rest = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


def overlaps(left_start: str, left_end: str, right_start: str, right_end: str) -> bool:
    return seconds(left_start) <= seconds(right_end) and seconds(right_start) <= seconds(left_end)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="include every issue and editorial advisory")
    args = parser.parse_args()
    entities = {}
    for path in ENTITY.glob("*.md"):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^- ID: `?(.+?)`?$", text, re.MULTILINE)
        if match:
            entities[match.group(1)] = [(video, start, end or start) for video, start, end in FACT.findall(text)]
    relations = {item["id"]: item for item in load_jsonl(WIKI / "relations/relations.jsonl")}
    appearances = {item["id"]: item for item in load_jsonl(WIKI / "appearances.jsonl")}
    media = {item["id"]: item for item in json.loads((WIKI / "media/first_20_media.json").read_text(encoding="utf-8"))}
    all_ids = set(entities) | set(relations) | set(appearances) | set(media)
    issues = []
    advisories = []
    reviewed = 0
    for path in sorted(RECORDS.glob("TT-*.md")):
        text = path.read_text(encoding="utf-8")
        video_id = path.stem
        observations = {obs_id: (start, end or start) for obs_id, start, end in OBS.findall(text)}
        rows = dict(ROW.findall(text))
        for obs_id, (start, end) in observations.items():
            reviewed += 1
            mapping = rows.get(obs_id)
            if not mapping:
                issues.append({"video_id": video_id, "observation": obs_id, "kind": "missing_map_row"})
                continue
            ids = set(ID.findall(mapping))
            resolved_ids = set()
            unknown = []
            for item_id in ids:
                if item_id in all_ids:
                    resolved_ids.add(item_id)
                    continue
                prefix_matches = [known_id for known_id in all_ids if known_id.startswith(item_id + "-")]
                if len(prefix_matches) == 1:
                    resolved_ids.add(prefix_matches[0])
                else:
                    unknown.append(item_id)
            if unknown:
                issues.append({"video_id": video_id, "observation": obs_id, "kind": "unknown_target_id", "ids": unknown})
                continue
            if not resolved_ids:
                advisories.append({"video_id": video_id, "observation": obs_id, "kind": "editorial_mapping_without_id", "mapping": mapping})
                continue
            matching = False
            for item_id in resolved_ids:
                if item_id in entities:
                    matching |= any(source_video == video_id and overlaps(source_start, source_end, start, end) for source_video, source_start, source_end in entities[item_id])
                elif item_id in relations:
                    evidence = relations[item_id]["evidence"]
                    matching |= evidence["video_id"] == video_id and overlaps(evidence["start"], evidence.get("end", evidence["start"]), start, end)
                elif item_id in appearances:
                    appearance = appearances[item_id]
                    matching |= appearance["video_id"] == video_id and overlaps(appearance["start"], appearance.get("end", appearance["start"]), start, end)
                elif item_id in media:
                    matching |= media[item_id]["video_id"] == video_id and overlaps(media[item_id]["timestamp"], media[item_id]["timestamp"], start, end)
            if not matching:
                issues.append({"video_id": video_id, "observation": obs_id, "kind": "target_has_no_overlapping_evidence", "targets": sorted(resolved_ids), "mapping": mapping})
    report = {
        "observations": reviewed,
        "issues": len(issues),
        "issue_counts": {kind: sum(item["kind"] == kind for item in issues) for kind in sorted({item["kind"] for item in issues})},
        "editorial_advisories": len(advisories),
    }
    if args.verbose:
        report["items"] = issues
        report["advisory_items"] = advisories
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
