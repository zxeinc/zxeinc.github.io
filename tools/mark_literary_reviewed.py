"""Record completed human literary reviews without hiding future evidence changes."""
from __future__ import annotations

import argparse
import json
from datetime import date

import build_literary_review_queue as queue


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("entity_ids", nargs="+", help="Published entity IDs reviewed in this batch.")
    parser.add_argument("--note", required=True, help="Short description of the human review batch.")
    args = parser.parse_args()

    relations = [json.loads(line) for line in (queue.WIKI / "relations/relations.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    cards = {item["id"]: item for item in (queue.card(path) for path in queue.ENTITY.glob("*.md") if path.name != "README.md")}
    missing = [entity_id for entity_id in args.entity_ids if entity_id not in cards or cards[entity_id]["hidden"]]
    if missing:
        raise SystemExit(f"Unknown or unpublished entity IDs: {', '.join(missing)}")

    records = []
    for entity_id in args.entity_ids:
        item = cards[entity_id]
        records.append({
            "entity_id": entity_id,
            "reviewed_at": date.today().isoformat(),
            "evidence_fingerprint": queue.signature(item, relations),
            "note": args.note,
        })
    with queue.REVIEW_LOG.open("a", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"recorded": len(records), "entity_ids": args.entity_ids, "log": str(queue.REVIEW_LOG)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
