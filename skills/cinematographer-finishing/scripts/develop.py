"""現像: Blender のマルチレイヤー EXR（Combined + Mist）→ 霞 → フィルムの質感 → PNG。

使い方: python3 develop.py <frames_dir> <out_dir> [--strength 0.6] [--gamma 1.4] [--exposure 0] [--jobs 8]
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from film_look import FilmLook, apply_film_look  # noqa: E402

SKY_ROWS_FRACTION = 0.08
DEFAULT_HAZE_STRENGTH = 0.9
DEFAULT_HAZE_GAMMA = 1.4
DEFAULT_EXPOSURE_STOPS = -0.35          # 曇天の重さ。空を飛ばさず、泥を沈める
DEFAULT_PRINT_GAINS = (0.97, 1.0, 1.04)  # 焼き補正: わずかに冷たい。RGB 全体の利得だけ


def pick_channel(names: list[str], pass_name: str, component: str | None) -> str:
    """Blender の "ViewLayer.<Pass>.<C>"（または束ねられた "ViewLayer.<Pass>"）を探す。"""
    suffix = f".{pass_name}.{component}" if component else f".{pass_name}"
    bare = suffix[1:]
    matches = [n for n in names if n.endswith(suffix) or n == bare]
    if not matches:
        raise KeyError(f"no channel ending with {suffix!r} in {names}")
    return matches[0]


def estimate_sky_colour(linear: np.ndarray, fraction: float = SKY_ROWS_FRACTION) -> np.ndarray:
    rows = max(1, int(linear.shape[0] * fraction))
    return np.median(linear[:rows].reshape(-1, 3), axis=0).astype(np.float32)


def find_horizon_row(mist: np.ndarray, sky_level: float = 0.001) -> int | None:
    """中央列を上から走査し、最初に地物（ミスト > 0、空は 0）が現れる行を返す。"""
    width = mist.shape[1]
    centre = mist[:, width // 3: 2 * width // 3]
    has_geometry = np.any(centre > sky_level, axis=1)
    rows = np.flatnonzero(has_geometry)
    return int(rows[0]) if rows.size else None


def estimate_horizon_sky_colour(linear: np.ndarray, mist: np.ndarray, band_fraction: float = 0.03) -> np.ndarray:
    """霞の色は水平線のすぐ上の空から採る。天頂より明るく、遠景はそこへ溶ける。"""
    horizon = find_horizon_row(mist)
    if horizon is None or horizon < 4:
        return estimate_sky_colour(linear)
    band = max(2, int(linear.shape[0] * band_fraction))
    top = max(0, horizon - band - 2)
    return np.median(linear[top: horizon - 2].reshape(-1, 3), axis=0).astype(np.float32)


def apply_haze(linear: np.ndarray, mist: np.ndarray, sky: np.ndarray, strength: float, gamma: float) -> np.ndarray:
    """ミスト（0 = 手前、1 = 最遠）に応じて空の色へ寄せる。奥ほど明るく低彩度になる。"""
    if linear.shape[:2] != mist.shape:
        raise ValueError(f"apply_haze: image {linear.shape[:2]} and mist {mist.shape} differ")
    factor = (np.clip(mist, 0.0, 1.0) ** gamma * strength)[..., None].astype(np.float32)
    return linear * (1.0 - factor) + sky[None, None, :] * factor


def _collect_channels(exr) -> dict[str, np.ndarray]:
    """マルチパート EXR の全チャンネルを一つの辞書にまとめる。"""
    merged: dict[str, np.ndarray] = {}
    for part in exr.parts:
        for name, channel in part.channels.items():
            merged[name] = channel.pixels
    return merged


def composite_sky(combined_rgba: np.ndarray, environment: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    """透明フィルムの Combined（前乗算）に環境パスの空を戻す。戻り値: (rgb, 地物のアルファ)。"""
    rgb = combined_rgba[..., :3]
    alpha = combined_rgba[..., 3]
    if environment is None:
        return rgb, np.ones_like(alpha)
    return rgb + environment[..., :3] * (1.0 - alpha)[..., None], alpha


def read_exr(path: Path) -> tuple[np.ndarray, np.ndarray | None]:
    """戻り値: (線形 RGB、地物だけのミスト or None)。空の画素のミストは 0 にする。"""
    import OpenEXR  # 遅延 import: テストは numpy だけで動く

    with OpenEXR.File(str(path)) as exr:
        channels = _collect_channels(exr)
    names = list(channels)
    combined = np.asarray(channels[pick_channel(names, "Combined", None)], dtype=np.float32)
    try:
        environment = np.asarray(channels[pick_channel(names, "Environment", None)], dtype=np.float32)
    except KeyError:
        environment = None
    rgb, alpha = composite_sky(combined, environment)
    try:
        mist = np.asarray(channels[pick_channel(names, "Mist", "Z")], dtype=np.float32) * alpha
    except KeyError:
        mist = None
    return rgb, mist


def develop_frame(args: tuple[Path, Path, float, float, FilmLook]) -> str:
    src, dst, strength, gamma, look = args
    from PIL import Image

    linear, mist = read_exr(src)
    if mist is not None and strength > 0:
        linear = apply_haze(linear, mist, estimate_horizon_sky_colour(linear, mist), strength, gamma)
    Image.fromarray(apply_film_look(linear, look)).save(dst)
    return dst.name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames_dir", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--strength", type=float, default=DEFAULT_HAZE_STRENGTH)
    parser.add_argument("--gamma", type=float, default=DEFAULT_HAZE_GAMMA)
    parser.add_argument("--exposure", type=float, default=DEFAULT_EXPOSURE_STOPS)
    parser.add_argument("--grain", type=float, default=0.008)
    parser.add_argument("--jobs", type=int, default=8)
    ns = parser.parse_args(argv)

    frames = sorted(ns.frames_dir.glob("*.exr"))
    if not frames:
        print(f"no EXR frames in {ns.frames_dir}", file=sys.stderr)
        return 2
    ns.out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [
        (f, ns.out_dir / f.with_suffix(".png").name, ns.strength, ns.gamma,
         FilmLook(exposure_stops=ns.exposure, print_gains=DEFAULT_PRINT_GAINS, grain_amount=ns.grain, grain_seed=i))
        for i, f in enumerate(frames)
    ]
    with ProcessPoolExecutor(max_workers=ns.jobs) as pool:
        for name in pool.map(develop_frame, jobs):
            print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
