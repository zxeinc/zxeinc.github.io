"""Create contact sheets for the unresolved evidence-media queue.

The sheets are disposable review aids. They copy no data into the wiki and never
assign a frame to an entity. Every future assignment still needs a media object,
an appearance, and a source timecode.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from build_media_completion_queue import DECISIONS, ENTITY_DIR, FACT, WIKI, entity_card


ROOT = Path(__file__).resolve().parents[1]
OUT = WIKI / "media-review-sheets"
TIME = re.compile(r"frame_\d+_(\d+(?:\.\d+)?)ms\.png$")


def seconds(value: str) -> float:
    hours, minutes, rest = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


def nearest_frame(archive_id: str, at: str) -> Path | None:
    frames = ROOT / "data/tiktok/derived" / archive_id / "frames"
    candidates = []
    for path in frames.glob("frame_*.png"):
        match = TIME.search(path.name)
        if match:
            candidates.append((abs(float(match.group(1)) / 1000 - seconds(at)), path))
    return min(candidates, default=(None, None), key=lambda item: item[0])[1]


def load_missing() -> tuple[dict[str, dict], dict[str, str], dict[str, list[tuple[str, str, str]]]]:
    entities = {card["id"]: card for card in (entity_card(path) for path in ENTITY_DIR.glob("*.md") if path.name != "README.md")}
    appearances = [json.loads(line) for line in (WIKI / "appearances.jsonl").read_text(encoding="utf-8").splitlines() if line]
    decisions = {json.loads(line)["entity_id"] for line in DECISIONS.read_text(encoding="utf-8").splitlines() if line.strip()}
    archive_by_video = {}
    for path in (ROOT / "data/tiktok/records/rebuild_2026-08-19").glob("TT-*.md"):
        match = re.search(r"/video/(\d+)", path.read_text(encoding="utf-8"))
        if match:
            archive_by_video[path.stem] = match.group(1)
    sources: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for entity in entities.values():
        if entity["hidden"] or entity["id"] in {row["entity_id"] for row in appearances} or entity["id"] in decisions:
            continue
        sources[entity["id"]].extend(entity["facts"])
    return entities, archive_by_video, sources


def sample_times(start: str, end: str) -> list[str]:
    if start == end:
        return [start]
    left, right = seconds(start), seconds(end)
    middle = left + (right - left) / 2
    def stamp(value: float) -> str:
        hours, value = divmod(value, 3600)
        minutes, value = divmod(value, 60)
        return f"{int(hours):02}:{int(minutes):02}:{value:06.3f}"
    return [start, stamp(middle), end]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    entities, archive_by_video, sources = load_missing()
    made = 0
    for entity_id, candidates in sources.items():
        images: list[tuple[np.ndarray, str]] = []
        seen = set()
        for video_id, start, end in candidates:
            for at in sample_times(start, end):
                frame = nearest_frame(archive_by_video[video_id], at)
                if not frame or frame in seen:
                    continue
                seen.add(frame)
                image = cv2.imread(str(frame), cv2.IMREAD_COLOR)
                if image is None:
                    continue
                scale = min(250 / image.shape[1], 444 / image.shape[0])
                image = cv2.resize(image, (round(image.shape[1] * scale), round(image.shape[0] * scale)))
                images.append((image, f"{video_id} {at}"))
                if len(images) >= 6:
                    break
            if len(images) >= 6:
                break
        if not images:
            continue
        width, height, header = 3 * 260, 2 * 500, 48
        sheet = np.full((header + height, width, 3), (29, 17, 21), dtype=np.uint8)
        cv2.putText(sheet, entity_id, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (215, 231, 238), 1, cv2.LINE_AA)
        for index, (image, label) in enumerate(images):
            col, row = index % 3, index // 3
            x, y = col * 260 + 5, header + row * 500 + 4
            left = x + (250 - image.shape[1]) // 2
            sheet[y:y + image.shape[0], left:left + image.shape[1]] = image
            cv2.putText(sheet, label, (x, y + 470), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (142, 201, 183), 1, cv2.LINE_AA)
        cv2.imwrite(str(OUT / f"{entity_id}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        made += 1
    print(json.dumps({"sheets": made, "output": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
