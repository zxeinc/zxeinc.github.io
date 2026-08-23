"""Extract every frame from archival TikTok MP4 files without modifying them."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2


def extract_video(video_path: Path, output_root: Path) -> dict[str, object]:
    video_id = video_path.stem
    output_dir = output_root / video_id / "frames"
    output_dir.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    expected_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    index = 0

    while True:
        ok, frame = capture.read()
        if not ok:
            break
        timestamp_ms = capture.get(cv2.CAP_PROP_POS_MSEC)
        target = output_dir / f"frame_{index:06d}_{timestamp_ms:010.3f}ms.png"
        if not cv2.imwrite(str(target), frame):
            raise RuntimeError(f"Cannot write frame: {target}")
        index += 1

    capture.release()
    manifest: dict[str, object] = {
        "source_video": str(video_path).replace("\\", "/"),
        "extraction_method": "OpenCV VideoCapture; every decodable frame saved as PNG",
        "fps_reported": fps,
        "width": width,
        "height": height,
        "frames_reported_by_container": expected_frames,
        "frames_extracted": index,
    }
    (output_dir.parent / "frame_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--derived-dir", type=Path, required=True)
    args = parser.parse_args()

    videos = sorted(args.raw_dir.glob("*.mp4"))
    if not videos:
        raise SystemExit("No MP4 files found")

    summaries = [extract_video(video, args.derived_dir) for video in videos]
    print(json.dumps({"videos": len(summaries), "results": summaries}, ensure_ascii=False))


if __name__ == "__main__":
    main()
