"""Create timestamped draft Russian transcripts from archival video files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import imageio_ffmpeg
import whisper
import whisper.audio


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--derived-dir", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--model", default="small")
    args = parser.parse_args()

    ffmpeg_executable = imageio_ffmpeg.get_ffmpeg_exe()
    original_run = whisper.audio.run

    def run_with_bundled_ffmpeg(command: list[str], **kwargs: object) -> object:
        return original_run([ffmpeg_executable, *command[1:]], **kwargs)

    whisper.audio.run = run_with_bundled_ffmpeg
    model = whisper.load_model(args.model, download_root=str(args.model_dir), device="cpu")
    videos = sorted(args.raw_dir.glob("*.mp4"))

    for video in videos:
        result = model.transcribe(
            str(video), language="ru", task="transcribe", fp16=False, verbose=False,
            word_timestamps=True,
        )
        payload = {
            "source_video": str(video).replace("\\", "/"),
            "method": "openai-whisper 20250625",
            "model": args.model,
            "language_requested": "ru",
            "text": result["text"].strip(),
            "segments": result["segments"],
        }
        target_dir = args.derived_dir / video.stem
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"transcript_whisper_{args.model}.json"
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"id": video.stem, "segments": len(result["segments"]), "target": str(target)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
