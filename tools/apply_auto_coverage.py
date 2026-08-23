"""Write compact technical resolutions for already-covered OCR/Whisper states.

This program never creates or edits observations, entities, media, relations, or
stories.  It only records that a machine-text state is wholly contained in an
existing atomic observation.  Run without --write to preview the exact batch.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from exception_progress import QUEUE_DIR, QUEUE_FILES, RESOLUTIONS, key, read_jsonl, resolution_keys


ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data/tiktok/records/rebuild_2026-08-19"
OBS = re.compile(
    r"^- `(OBS-RB-\d+-\d+)` — (\d\d:\d\d:\d\d\.\d{3})–(\d\d:\d\d:\d\d\.\d{3}), (.+)$",
    re.MULTILINE,
)
URL = re.compile(r"/video/(\d+)")


def seconds(value: str) -> float:
    hours, minutes, rest = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


def state_number(value: str) -> int:
    return int(value.removeprefix("sub-"))


def load_observations() -> tuple[dict[str, list[dict]], dict[str, str]]:
    observations: dict[str, list[dict]] = {}
    video_ids: dict[str, str] = {}
    for path in RECORDS.glob("TT-*.md"):
        text = path.read_text(encoding="utf-8")
        match = URL.search(text)
        if not match:
            continue
        archive_id = match.group(1)
        video_ids[archive_id] = path.stem
        observations[archive_id] = [
            {
                "id": obs_id,
                "start": start,
                "end": end,
                "left": seconds(start),
                "right": seconds(end),
                "text": text_value.removeprefix("текст и речь: "),
            }
            for obs_id, start, end, text_value in OBS.findall(text)
        ]
    return observations, video_ids


def candidates() -> list[tuple[dict, dict]]:
    observations, _ = load_observations()
    queued: dict[tuple[str, str], dict] = {}
    for queue_name in QUEUE_FILES:
        queue_path = QUEUE_DIR / queue_name
        if not queue_path.exists():
            continue
        for item in json.loads(queue_path.read_text(encoding="utf-8"))["items"]:
            item = dict(item)
            item["_source_queue"] = queue_name
            queued.setdefault(key(item), item)
    resolved = {state for item in read_jsonl(RESOLUTIONS) for state in resolution_keys(item)}
    rows: list[tuple[dict, dict]] = []
    for state, item in queued.items():
        if state in resolved:
            continue
        left, right = seconds(item["start"]), seconds(item["end"])
        covered_by = [
            observation
            for observation in observations.get(item["video_archive_id"], [])
            if observation["left"] <= left and right <= observation["right"]
        ]
        if len(covered_by) == 1:
            rows.append((item, covered_by[0]))
    return rows


def build_resolutions() -> list[dict]:
    _, video_ids = load_observations()
    grouped: dict[tuple[str, str], list[tuple[dict, dict]]] = defaultdict(list)
    for item, observation in candidates():
        grouped[(item["video_archive_id"], observation["id"])].append((item, observation))
    checked_at = datetime.now(timezone(timedelta(hours=3))).isoformat(timespec="seconds")
    results = []
    for (archive_id, observation_id), rows in sorted(grouped.items()):
        items = sorted((item for item, _ in rows), key=lambda item: state_number(item["subtitle_state_id"]))
        observation = rows[0][1]
        video_id = video_ids[archive_id]
        results.append(
            {
                "id": f"EXC-2026-08-24-auto-{video_id.lower()}-{observation_id.lower()}",
                "checked_at": checked_at,
                "source_queue": items[0]["_source_queue"],
                "video_id": video_id,
                "video_archive_id": archive_id,
                "subtitle_state_ids": [item["subtitle_state_id"] for item in items],
                "start": items[0]["start"],
                "end": items[-1]["end"],
                "frame": items[0]["frame"],
                "decision": "auto_covered_text",
                "verified_text": observation["text"],
                "covered_by": observation_id,
                "reason": "Автоматическое техническое покрытие: каждое состояние целиком входит в ранее проверенное атомарное наблюдение.",
            }
        )
    return results


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="append the proposed compact resolutions")
    args = parser.parse_args()
    resolutions = build_resolutions()
    existing_ids = {item["id"] for item in read_jsonl(RESOLUTIONS)}
    pending = [item for item in resolutions if item["id"] not in existing_ids]
    if args.write and pending:
        with RESOLUTIONS.open("a", encoding="utf-8") as handle:
            for item in pending:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    result = {
        "proposed_compact_resolutions": len(resolutions),
        "states": sum(len(item["subtitle_state_ids"]) for item in resolutions),
        "new_resolutions": len(pending),
        "written": len(pending) if args.write else 0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
