"""フィルムの質感を線形 HDR の画にかける（numpy / scipy、bpy 非依存）。

順序は現像の順に合わせる。
  露出・焼き補正（線形、RGB 全体の利得だけ） → ハレーション（線形） →
  特性曲線（対数露光のシグモイド。肩と足を持ち、黒を潰さない） → 粒子 → 8bit。

Kodak Vision3 5219 のデータシートに合わせた目安:
  中間グレーを表示の 0.42 付近、+5.8 段を 0.95（肩）、−5 段を 0.04（足）。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter

MIDDLE_GREY = 0.18
LINEAR_FLOOR = 1e-6
UINT8_MAX = 255.0

# 特性曲線（対数露光 l = log2(x / 0.18) に対するロジスティック）
CURVE_SLOPE = 0.567
CURVE_CENTER_STOPS = 0.6

# ハレーション: 赤橙の色味（Vision3 の支持体を抜けて赤層に戻る光）
HALATION_TINT = np.array([1.0, 0.35, 0.05], dtype=np.float32)

# 粒子: 暗部で強め。輝度 0 のとき (1 + SHADOW_BOOST) 倍、輝度 1 のとき 1 倍
GRAIN_SHADOW_BOOST = 1.5
GRAIN_SOFTNESS_PX = 0.8
LUMA_WEIGHTS = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def _require_rgb(img: np.ndarray, where: str) -> None:
    if img.ndim != 3 or img.shape[-1] != 3:
        raise ValueError(f"{where}: expected an array of shape (H, W, 3), got {img.shape}")


def tone_curve(linear: np.ndarray) -> np.ndarray:
    """線形露光 → 表示値 [0, 1]。単調増加で有界。"""
    x = np.maximum(np.asarray(linear, dtype=np.float32), LINEAR_FLOOR)
    log_exposure = np.log2(x / MIDDLE_GREY)
    return 1.0 / (1.0 + np.exp(-CURVE_SLOPE * (log_exposure - CURVE_CENTER_STOPS)))


def add_halation(
    linear: np.ndarray, threshold_stops: float = 4.0, radius_px: float = 6.0, strength: float = 0.15
) -> np.ndarray:
    """閾値（中間グレーからの段数）を超えた光だけをぼかし、赤橙で足す。"""
    _require_rgb(linear, "add_halation")
    threshold = MIDDLE_GREY * 2.0 ** threshold_stops
    luma = linear @ LUMA_WEIGHTS
    excess = np.maximum(luma - threshold, 0.0)
    if not np.any(excess > 0):
        return linear.copy()
    glow = gaussian_filter(excess, sigma=radius_px)
    return linear + glow[..., None] * HALATION_TINT * strength


def add_grain(display: np.ndarray, amount: float = 0.025, seed: int = 0) -> np.ndarray:
    """表示値に粒子を足す。seed で決定的。暗部ほど強い。"""
    _require_rgb(display, "add_grain")
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(display.shape[:2]).astype(np.float32)
    if GRAIN_SOFTNESS_PX > 0:
        noise = gaussian_filter(noise, sigma=GRAIN_SOFTNESS_PX)
        noise /= max(float(noise.std()), 1e-6)
    luma = np.clip(display @ LUMA_WEIGHTS, 0.0, 1.0)
    weight = amount * (1.0 + GRAIN_SHADOW_BOOST * (1.0 - luma))
    return display + (noise * weight)[..., None]


def print_timing(linear: np.ndarray, gains: tuple[float, float, float]) -> np.ndarray:
    """焼き補正。RGB それぞれの全体利得だけ。分割トーン（ティール＆オレンジ）は受け付けない。"""
    _require_rgb(linear, "print_timing")
    if len(gains) != 3 or any(g <= 0 for g in gains):
        raise ValueError(f"print_timing: gains must be three positive numbers, got {gains!r}")
    return linear * np.asarray(gains, dtype=np.float32)


@dataclass(frozen=True)
class FilmLook:
    exposure_stops: float = 0.0
    print_gains: tuple[float, float, float] = (1.0, 1.0, 1.0)
    halation_threshold_stops: float = 4.0
    halation_radius_px: float = 6.0
    halation_strength: float = 0.15
    grain_amount: float = 0.008
    grain_seed: int = 0


def apply_film_look(linear_rgb: np.ndarray, look: FilmLook) -> np.ndarray:
    """線形 HDR (H, W, 3) float → 表示用 uint8 (H, W, 3)。"""
    _require_rgb(np.asarray(linear_rgb), "apply_film_look")
    linear = np.asarray(linear_rgb, dtype=np.float32) * (2.0 ** look.exposure_stops)
    linear = print_timing(linear, look.print_gains)
    linear = add_halation(linear, look.halation_threshold_stops, look.halation_radius_px, look.halation_strength)
    display = tone_curve(linear)
    display = add_grain(display, look.grain_amount, look.grain_seed)
    return (np.clip(display, 0.0, 1.0) * UINT8_MAX + 0.5).astype(np.uint8)
