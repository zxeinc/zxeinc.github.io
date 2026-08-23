"""Index every frame's subtitle state and OCR only unique visual states.

The source frames are never changed.  A state record retains the full list of
frame paths and timestamps it represents, so deduplication does not discard
evidence and a later review can open any original frame.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import easyocr
import numpy as np


def subtitle_signature(image: np.ndarray) -> np.ndarray:
    """Return a compact binary signature of the lower subtitle area."""
    height, width = image.shape[:2]
    crop = image[int(height * 0.48): int(height * 0.92), :]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    # Bright lettering is deliberately retained; the threshold removes most
    # scenery while preserving the shapes that distinguish caption states.
    binary = (gray >= 185).astype(np.uint8)
    return cv2.resize(binary, (64, 64), interpolation=cv2.INTER_AREA) >= 0.25


def timestamp_from_name(frame_path: Path) -> str:
    milliseconds = float(frame_path.stem.rsplit("_", 1)[-1].removesuffix("ms"))
    hours, remainder = divmod(int(milliseconds), 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def flush_state(reader: easyocr.Reader, state: dict[str, object]) -> None:
    frame = cv2.imread(str(state["representative_path"]))
    height, width = frame.shape[:2]
    crop = frame[int(height * 0.48): int(height * 0.92), :]
    result = reader.readtext(crop, detail=1, paragraph=False)
    words = []
    for box, text, confidence in result:
        words.append({
            "text": text,
            "confidence": round(float(confidence), 6),
            "box_in_subtitle_crop": [[round(float(x), 1), round(float(y), 1)] for x, y in box],
        })
    state["ocr"] = words
    state["ocr_text"] = " ".join(word["text"] for word in words)
    state["ocr_min_confidence"] = min((word["confidence"] for word in words), default=None)


def process(video_dir: Path, reader: easyocr.Reader, threshold: float) -> dict[str, object]:
    frames = sorted((video_dir / "frames").glob("*.png"))
    states: list[dict[str, object]] = []
    previous_signature: np.ndarray | None = None
    state: dict[str, object] | None = None

    for index, frame_path in enumerate(frames):
        image = cv2.imread(str(frame_path))
        if image is None:
            raise RuntimeError(f"Cannot read frame: {frame_path}")
        signature = subtitle_signature(image)
        changed = previous_signature is None or np.mean(signature != previous_signature) > threshold
        if changed:
            if state is not None:
                flush_state(reader, state)
                states.append(state)
            state = {
                "id": f"sub-{len(states) + 1:04d}",
                "representative_frame_index": index,
                "representative_path": str(frame_path).replace("\\", "/"),
                "start_frame_index": index,
                "start": timestamp_from_name(frame_path),
                "frame_paths": [str(frame_path).replace("\\", "/")],
            }
        else:
            assert state is not None
            state["frame_paths"].append(str(frame_path).replace("\\", "/"))
        previous_signature = signature

    if state is not None:
        flush_state(reader, state)
        state["end_frame_index"] = len(frames) - 1
        state["end"] = timestamp_from_name(frames[-1])
        states.append(state)

    # End fields are filled after the following state is known.  The final
    # state already received its own end field above.
    for current, following in zip(states, states[1:]):
        current["end_frame_index"] = following["start_frame_index"] - 1
        current["end"] = timestamp_from_name(frames[current["end_frame_index"]])

    return {
        "source_frame_dir": str(video_dir / "frames").replace("\\", "/"),
        "method": "EasyOCR 1.7.2; lower subtitle-area visual-state index; every frame retained",
        "state_change_threshold": threshold,
        "frames_indexed": len(frames),
        "unique_states_ocr": len(states),
        "states": states,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--derived-dir", type=Path, required=True)
    parser.add_argument("--video-id", action="append", required=True)
    parser.add_argument("--threshold", type=float, default=0.012)
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()

    user_network_dir = args.model_dir / "user_network"
    reader = easyocr.Reader(
        ["ru", "en"],
        gpu=False,
        model_storage_directory=str(args.model_dir),
        user_network_directory=str(user_network_dir),
        verbose=False,
    )
    for video_id in args.video_id:
        video_dir = args.derived_dir / video_id
        payload = process(video_dir, reader, args.threshold)
        target = video_dir / "ocr_subtitle_states.json"
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"video_id": video_id, "frames": payload["frames_indexed"], "states": payload["unique_states_ocr"], "target": str(target)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
