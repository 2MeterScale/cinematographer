"""フィルムの質感: 階調、ハレーション、粒子、焼き補正。"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from film_look import (  # noqa: E402
    MIDDLE_GREY,
    FilmLook,
    add_grain,
    add_halation,
    apply_film_look,
    print_timing,
    tone_curve,
)


def stops(n: float) -> float:
    return MIDDLE_GREY * 2.0 ** n


def test_tone_curve_is_monotonic_and_bounded():
    x = np.logspace(-4, 2, 500)
    y = tone_curve(x)
    assert np.all(np.diff(y) > 0)
    assert y.min() >= 0.0 and y.max() <= 1.0


def test_tone_curve_places_middle_grey_near_display_middle():
    assert 0.38 <= float(tone_curve(np.array(MIDDLE_GREY))) <= 0.48


def test_tone_curve_shoulder_keeps_plus_five_stops_below_clip():
    bright = float(tone_curve(np.array(stops(5.8))))
    assert 0.93 <= bright < 1.0


def test_tone_curve_toe_does_not_crush_minus_five_stops():
    dark = float(tone_curve(np.array(stops(-5.0))))
    assert 0.01 <= dark <= 0.08


def test_halation_leaves_dark_image_untouched():
    img = np.full((32, 32, 3), 0.05, dtype=np.float32)
    out = add_halation(img, threshold_stops=4.0, radius_px=3.0, strength=0.1)
    assert np.allclose(out, img)


def test_halation_bleeds_red_orange_around_hot_spot():
    img = np.full((64, 64, 3), 0.05, dtype=np.float32)
    img[32, 32] = stops(6.0)
    out = add_halation(img, threshold_stops=4.0, radius_px=4.0, strength=0.3)
    neighbour = out[32, 36] - img[32, 36]
    assert neighbour[0] > neighbour[2] > 0  # 赤 > 青、どちらも増える
    assert neighbour[0] > 0.001


def test_grain_is_deterministic_and_stronger_in_shadows():
    shadows = np.full((128, 128, 3), 0.1, dtype=np.float32)
    highlights = np.full((128, 128, 3), 0.9, dtype=np.float32)
    a = add_grain(shadows, amount=0.03, seed=7)
    b = add_grain(shadows, amount=0.03, seed=7)
    h = add_grain(highlights, amount=0.03, seed=7)
    assert np.array_equal(a, b)
    assert a.std() > h.std()
    assert abs(a.mean() - 0.1) < 0.005


def test_print_timing_is_global_rgb_gain_only():
    img = np.random.default_rng(0).random((16, 16, 3)).astype(np.float32)
    out = print_timing(img, gains=(1.1, 1.0, 0.9))
    assert np.allclose(out[..., 0], img[..., 0] * 1.1)
    assert np.allclose(out[..., 2], img[..., 2] * 0.9)


def test_print_timing_rejects_split_toning_arguments():
    img = np.zeros((4, 4, 3), dtype=np.float32)
    with pytest.raises(TypeError):
        print_timing(img, gains=(1, 1, 1), shadow_tint=(0, 0.2, 0.3))  # type: ignore[call-arg]


def test_apply_film_look_returns_uint8_srgb_of_same_shape():
    rng = np.random.default_rng(1)
    linear = (rng.random((24, 36, 3)) * 2.0).astype(np.float32)
    out = apply_film_look(linear, FilmLook())
    assert out.dtype == np.uint8 and out.shape == linear.shape


def test_apply_film_look_rejects_non_linear_input_shapes():
    with pytest.raises(ValueError):
        apply_film_look(np.zeros((10, 10), dtype=np.float32), FilmLook())
