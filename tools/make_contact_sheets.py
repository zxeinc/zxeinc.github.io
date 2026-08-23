"""Create labelled visual indexes from the complete derived frame sets."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--derived-dir", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8)
    args = parser.parse_args()

    for video_dir in sorted(path for path in args.derived_dir.iterdir() if path.is_dir()):
        frames = sorted((video_dir / "frames").glob("*.png"))
        if not frames:
            continue
        indices = np.linspace(0, len(frames) - 1, args.samples, dtype=int)
        tiles = []
        for index in indices:
            image = cv2.imread(str(frames[index]))
            label = frames[index].stem.replace("frame_", "#")
            cv2.putText(image, label, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(image, label, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(image)
        columns = 4
        rows = [tiles[i : i + columns] for i in range(0, len(tiles), columns)]
        padded_rows = []
        for row in rows:
            while len(row) < columns:
                row.append(np.zeros_like(tiles[0]))
            padded_rows.append(np.hstack(row))
        sheet = np.vstack(padded_rows)
        cv2.imwrite(str(video_dir / "contact_sheet_8.png"), sheet)
        print(video_dir.name)


if __name__ == "__main__":
    main()
