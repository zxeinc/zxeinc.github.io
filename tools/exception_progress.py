"""Report unresolved OCR/reconciliation exceptions without changing source queues."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
QUEUE_DIR = ROOT / "data/tiktok/records"
QUEUE_FILES = ("OCR_EXCEPTION_QUEUE.json", "OCR_EXCEPTION_QUEUE_21_60.json")
RESOLUTIONS = QUEUE_DIR / "EXCEPTION_RESOLUTIONS.jsonl"


def key(item: dict) -> tuple[str, str]:
    return (item["video_archive_id"], item["subtitle_state_id"])


def resolution_keys(item: dict) -> list[tuple[str, str]]:
    """Expand a compact phrase-level resolution into its subtitle states."""
    states = list(item.get("subtitle_state_ids") or ([item["subtitle_state_id"]] if "subtitle_state_id" in item else []))
    for state_range in item.get("subtitle_state_ranges", []):
        match = re.fullmatch(r"(sub-)(\d+)\.\.(\d+)", state_range)
        if not match:
            raise ValueError(f"Неверный диапазон состояний: {state_range}")
        prefix, start, end = match.groups()
        width = len(start)
        states.extend(f"{prefix}{number:0{width}d}" for number in range(int(start), int(end) + 1))
    return [(item["video_archive_id"], state) for state in states]


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-id", help="show one TikTok archive ID only")
    parser.add_argument("--summary", action="store_true", help="omit the list of open items")
    parser.add_argument("--by-video", action="store_true", help="group open states by video for batch review")
    args = parser.parse_args()

    queued: dict[tuple[str, str], dict] = {}
    for name in QUEUE_FILES:
        path = QUEUE_DIR / name
        if not path.exists():
            continue
        for item in json.loads(path.read_text(encoding="utf-8"))["items"]:
            queued.setdefault(key(item), item)

    resolved = {
        resolved_key: item
        for item in read_jsonl(RESOLUTIONS)
        for resolved_key in resolution_keys(item)
    }
    all_items = list(queued.values())
    if args.archive_id:
        all_items = [item for item in all_items if item["video_archive_id"] == args.archive_id]
    open_items = [item for item in all_items if key(item) not in resolved]
    result = {
        "unique_queue_items": len(all_items),
        "resolved": len(all_items) - len(open_items),
        "open": len(open_items),
    }
    if args.by_video:
        grouped: dict[str, list[dict]] = defaultdict(list)
        for item in open_items:
            grouped[item["video_archive_id"]].append(item)
        result["open_videos"] = [
            {
                "video_archive_id": archive_id,
                "open_states": len(items),
                "from": min(item["start"] for item in items),
                "to": max(item["end"] for item in items),
                "reasons": sorted({item["reason"] for item in items}),
            }
            for archive_id, items in sorted(grouped.items(), key=lambda pair: (-len(pair[1]), pair[0]))
        ]
    elif not args.summary:
        result["open_items"] = [
            {
                "video_archive_id": item["video_archive_id"],
                "subtitle_state_id": item["subtitle_state_id"],
                "start": item["start"],
                "reason": item["reason"],
                "frame": item["frame"],
            }
            for item in open_items
        ]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
