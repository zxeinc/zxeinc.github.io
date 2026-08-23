"""Find OCR/Whisper states already covered by one atomic record observation.

Read-only preview: it never changes the source queue, evidence cards, or
resolution journal. Its output is a candidate count for batch closure.
"""
from __future__ import annotations

import json
import re
import argparse
import sys
from collections import Counter
from pathlib import Path

from exception_progress import QUEUE_DIR, QUEUE_FILES, RESOLUTIONS, key, read_jsonl, resolution_keys

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data/tiktok/records/rebuild_2026-08-19"
OBS = re.compile(r"^- `(OBS-RB-\d+-\d+)` — (\d\d:\d\d:\d\d\.\d{3})–(\d\d:\d\d:\d\d\.\d{3}),", re.MULTILINE)
URL = re.compile(r"/video/(\d+)")

def seconds(value: str) -> float:
    hours, minutes, rest = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)

def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="omit candidate rows")
    parser.add_argument("--by-video", action="store_true", help="include only candidate counts by video")
    parser.add_argument("--uncovered", action="store_true", help="show only the states requiring semantic review")
    args = parser.parse_args()
    by_archive: dict[str, list[tuple[str, float, float]]] = {}
    for path in RECORDS.glob("TT-*.md"):
        text = path.read_text(encoding="utf-8")
        match = URL.search(text)
        if match:
            by_archive[match.group(1)] = [(obs_id, seconds(start), seconds(end)) for obs_id, start, end in OBS.findall(text)]
    queued = {}
    for name in QUEUE_FILES:
        for item in json.loads((QUEUE_DIR / name).read_text(encoding="utf-8"))["items"]:
            queued.setdefault(key(item), item)
    resolved = {state for item in read_jsonl(RESOLUTIONS) for state in resolution_keys(item)}
    open_items = {state: item for state, item in queued.items() if state not in resolved}
    candidates = []
    uncovered = []
    for state, item in open_items.items():
        start, end = seconds(item["start"]), seconds(item["end"])
        covers = [obs_id for obs_id, left, right in by_archive.get(item["video_archive_id"], []) if left <= start and end <= right]
        if len(covers) == 1:
            candidates.append({"archive_id": item["video_archive_id"], "subtitle_state_id": item["subtitle_state_id"], "observation": covers[0]})
        else:
            uncovered.append({
                "archive_id": item["video_archive_id"],
                "subtitle_state_id": item["subtitle_state_id"],
                "start": item["start"],
                "end": item["end"],
                "reason": item["reason"],
                "ocr": item["ocr_raw"],
                "speech": item["whisper_overlap_raw"],
            })
    result = {
        "open": len(open_items),
        "auto_coverage_candidates": len(candidates),
        "needs_review": len(open_items) - len(candidates),
    }
    if args.uncovered:
        result["uncovered"] = uncovered
    elif args.by_video:
        result["candidate_videos"] = [
            {"archive_id": archive_id, "states": count}
            for archive_id, count in sorted(Counter(row["archive_id"] for row in candidates).items())
        ]
    elif not args.summary:
        result["candidates"] = candidates
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
