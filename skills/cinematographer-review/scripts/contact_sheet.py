"""現像済み連番から一覧画を作る。動き（押し込み、振り返り）を一枚で見るため。

使い方: python3 contact_sheet.py <png_dir> <out.png> [--every 12] [--cols 5] [--width 480]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def build_sheet(frames: list[Path], cols: int, width: int) -> Image.Image:
    if not frames:
        raise ValueError("no frames")
    first = Image.open(frames[0])
    height = round(first.height * width / first.width)
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * width, rows * height), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(frames):
        tile = Image.open(path).resize((width, height))
        x, y = (i % cols) * width, (i // cols) * height
        sheet.paste(tile, (x, y))
        draw.text((x + 8, y + 6), path.stem, fill=(255, 255, 255))
    return sheet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("png_dir", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--every", type=int, default=12)
    parser.add_argument("--cols", type=int, default=5)
    parser.add_argument("--width", type=int, default=480)
    ns = parser.parse_args(argv)
    frames = sorted(ns.png_dir.glob("[0-9]*.png"))[:: max(1, ns.every)]
    if not frames:
        print(f"no PNG frames in {ns.png_dir}", file=sys.stderr)
        return 2
    build_sheet(frames, ns.cols, ns.width).save(ns.out)
    print(ns.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
