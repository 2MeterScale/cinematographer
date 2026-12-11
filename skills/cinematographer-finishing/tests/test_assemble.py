"""ffmpeg コマンドの組み立て。実行はしない。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from assemble import build_ffmpeg_command  # noqa: E402


def test_video_only_command_uses_24fps_and_yuv420p():
    cmd = build_ffmpeg_command(Path("dev"), Path("out/film.mp4"), fps=24, audio=None)
    joined = " ".join(cmd)
    assert cmd[0] == "ffmpeg" and "-framerate 24" in joined
    assert "dev/%04d.png" in joined and "yuv420p" in joined and "libx264" in joined
    assert "-shortest" not in joined


def test_audio_is_muxed_and_cut_to_picture():
    cmd = build_ffmpeg_command(Path("dev"), Path("out/film.mp4"), fps=24, audio=Path("mix.wav"))
    joined = " ".join(cmd)
    assert "-i mix.wav" in joined and "aac" in joined and "-shortest" in joined


def test_rejects_non_positive_fps():
    with pytest.raises(ValueError):
        build_ffmpeg_command(Path("dev"), Path("o.mp4"), fps=0, audio=None)
