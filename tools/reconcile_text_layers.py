"""Create a compact, auditable comparison of OCR subtitles and Whisper words."""

from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path


def canon(text: str) -> str:
    return re.sub(r"[^а-яёa-z0-9]", "", text.lower())


def as_seconds(value: str) -> float:
    hours, minutes, seconds = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def overlap_words(words: list[dict[str, object]], start: float, end: float) -> str:
    return " ".join(
        str(word["word"]).strip()
        for word in words
        if float(word["end"]) >= start - 0.15 and float(word["start"]) <= end + 0.15
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--derived-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    queue: list[dict[str, object]] = []
    summary: list[dict[str, object]] = []
    for ocr_path in sorted(args.derived_dir.glob("*/ocr_subtitle_states.json")):
        video_dir = ocr_path.parent
        ocr = json.loads(ocr_path.read_text(encoding="utf-8"))
        whisper = json.loads((video_dir / "transcript_whisper_small.json").read_text(encoding="utf-8"))
        words = [word for segment in whisper["segments"] for word in segment.get("words", [])]
        rows = []
        for state in ocr["states"]:
            if not state["ocr_text"]:
                continue
            spoken = overlap_words(words, as_seconds(state["start"]), as_seconds(state["end"]))
            similarity = difflib.SequenceMatcher(None, canon(str(state["ocr_text"])), canon(spoken)).ratio()
            classification = "autochecked" if similarity >= 0.82 and (state["ocr_min_confidence"] or 0) >= 0.5 else "review_queue"
            row = {
                "subtitle_state_id": state["id"],
                "start": state["start"],
                "end": state["end"],
                "frame": state["representative_path"],
                "ocr_raw": state["ocr_text"],
                "ocr_min_confidence": state["ocr_min_confidence"],
                "whisper_overlap_raw": spoken,
                "normalized_similarity": round(similarity, 4),
                "status": classification,
            }
            rows.append(row)
            if classification == "review_queue":
                reasons = []
                if similarity < 0.82:
                    reasons.append("OCR и речь расходятся")
                if (state["ocr_min_confidence"] or 0) < 0.5:
                    reasons.append("низкая уверенность OCR")
                queue.append({"video_archive_id": video_dir.name, "reason": "; ".join(reasons), **row})
        output = {
            "source_ocr": str(ocr_path).replace("\\", "/"),
            "source_whisper": str(video_dir / "transcript_whisper_small.json").replace("\\", "/"),
            "method": "normalized-character similarity of temporally overlapping OCR and Whisper text; machine triage only",
            "subtitle_rows": rows,
        }
        (video_dir / "text_reconciliation.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        summary.append({"video_archive_id": video_dir.name, "subtitle_rows": len(rows), "review_queue_rows": sum(row["status"] == "review_queue" for row in rows)})

    args.output.write_text(json.dumps({"method": "machine triage, not lore conclusions", "items": queue, "summary": summary}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"videos": len(summary), "queue_items": len(queue), "output": str(args.output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
