"""現像: ミストパスによる霞と EXR チャンネルの探索。"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from develop import apply_haze, estimate_sky_colour, pick_channel  # noqa: E402


def test_haze_pulls_far_pixels_toward_sky_colour_and_leaves_near_alone():
    img = np.zeros((4, 4, 3), dtype=np.float32)
    mist = np.zeros((4, 4), dtype=np.float32)
    mist[0] = 1.0  # 一番上の行だけ最遠
    sky = np.array([0.5, 0.6, 0.7], dtype=np.float32)
    out = apply_haze(img, mist, sky, strength=0.8, gamma=1.0)
    assert np.allclose(out[0], sky * 0.8)
    assert np.allclose(out[1:], 0.0)


def test_haze_rejects_mismatched_shapes():
    with pytest.raises(ValueError):
        apply_haze(np.zeros((4, 4, 3)), np.zeros((3, 3)), np.ones(3), strength=0.5, gamma=1.0)


def test_sky_colour_is_median_of_top_rows():
    img = np.zeros((10, 6, 3), dtype=np.float32)
    img[:2] = (0.4, 0.5, 0.6)
    assert np.allclose(estimate_sky_colour(img, fraction=0.2), (0.4, 0.5, 0.6))


def test_pick_channel_matches_blender_view_layer_names():
    names = ["ViewLayer.Combined.R", "ViewLayer.Combined.G", "ViewLayer.Combined.B", "ViewLayer.Mist.Z"]
    assert pick_channel(names, "Combined", "R") == "ViewLayer.Combined.R"
    assert pick_channel(names, "Mist", "Z") == "ViewLayer.Mist.Z"
    with pytest.raises(KeyError):
        pick_channel(names, "Depth", "Z")


def test_pick_channel_accepts_bundled_rgba_pass():
    names = ["ViewLayer.Combined", "ViewLayer.Mist.Z"]
    assert pick_channel(names, "Combined", None) == "ViewLayer.Combined"


def test_horizon_sky_colour_comes_from_band_just_above_first_geometry_row():
    from develop import estimate_horizon_sky_colour, find_horizon_row
    img = np.zeros((100, 30, 3), dtype=np.float32)
    img[:50] = (0.3, 0.3, 0.3)       # 天頂側
    img[44:50] = (0.9, 0.9, 0.95)    # 水平線のすぐ上
    mist = np.zeros((100, 30), dtype=np.float32)
    mist[50:] = 0.5                  # 50 行目から地面（空は 0）
    assert find_horizon_row(mist) == 50
    assert np.allclose(estimate_horizon_sky_colour(img, mist), (0.9, 0.9, 0.95))


def test_composite_sky_fills_transparent_pixels_with_environment():
    from develop import composite_sky
    combined = np.zeros((2, 2, 4), dtype=np.float32)
    combined[0, 0] = (0.2, 0.2, 0.2, 1.0)   # 地物
    env = np.full((2, 2, 3), 0.9, dtype=np.float32)
    rgb, alpha = composite_sky(combined, env)
    assert np.allclose(rgb[0, 0], 0.2) and np.allclose(rgb[1, 1], 0.9)
    assert alpha[0, 0] == 1.0 and alpha[1, 1] == 0.0
