"""現像済みの連番 PNG（と任意の音声）を ffmpeg で mp4 にする。

使い方: python3 assemble.py <png_dir> <out.mp4> [--fps 24] [--audio mix.wav]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

X264_CRF = "16"
X264_PRESET = "slow"
AUDIO_BITRATE = "256k"


def build_ffmpeg_command(png_dir: Path, out: Path, fps: int, audio: Path | None) -> list[str]:
    if fps <= 0:
        raise ValueError(f"fps must be positive, got {fps}")
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(png_dir / "%04d.png")]
    if audio is not None:
        cmd += ["-i", str(audio)]
    cmd += ["-c:v", "libx264", "-preset", X264_PRESET, "-crf", X264_CRF, "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    if audio is not None:
        cmd += ["-c:a", "aac", "-b:a", AUDIO_BITRATE, "-shortest"]
    cmd.append(str(out))
    return cmd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("png_dir", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--audio", type=Path)
    ns = parser.parse_args(argv)
    if not any(ns.png_dir.glob("*.png")):
        print(f"no PNG frames in {ns.png_dir}", file=sys.stderr)
        return 2
    if ns.audio is not None and not ns.audio.exists():
        print(f"audio file not found: {ns.audio}", file=sys.stderr)
        return 2
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(build_ffmpeg_command(ns.png_dir, ns.out, ns.fps, ns.audio), capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        return result.returncode
    print(ns.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
