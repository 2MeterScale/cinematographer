"""物理カメラの数値計算。bpy に依存しない純粋な数学部分。

センサー寸法、焦点距離、F 値、ピント距離から、画角、許容錯乱円、
過焦点距離、被写界深度を求める。Blender への適用は blender_scene.py 側。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

# 許容錯乱円の慣用値: センサー対角 ÷ 1500（Zeiss の慣例）
COC_DIAGONAL_DIVISOR = 1500.0
MM_PER_M = 1000.0


@dataclass(frozen=True)
class Sensor:
    name: str
    width_mm: float
    height_mm: float
    source: str

    @property
    def aspect(self) -> float:
        return self.width_mm / self.height_mm

    @property
    def diagonal_mm(self) -> float:
        return math.hypot(self.width_mm, self.height_mm)


SENSORS: dict[str, Sensor] = {
    # SMPTE ST 417 15-perf 70mm
    "imax_1570": Sensor("IMAX 15/70", 70.41, 49.2, "SMPTE ST 417"),
    # 5-perf 65mm (Todd-AO 系)
    "five_perf_65": Sensor("5-perf 65mm", 52.48, 23.01, "5-perf 65mm camera aperture"),
    "super35": Sensor("Super 35", 24.89, 18.66, "Kodak Super 35 4-perf"),
    "full_frame": Sensor("Full frame 35mm still", 36.0, 24.0, "135 format"),
}


def _require_positive(**values: float) -> None:
    for key, value in values.items():
        if not value > 0:
            raise ValueError(f"{key} must be positive, got {value!r}")


def horizontal_fov_deg(sensor_width_mm: float, focal_mm: float) -> float:
    _require_positive(sensor_width_mm=sensor_width_mm, focal_mm=focal_mm)
    return math.degrees(2.0 * math.atan(sensor_width_mm / (2.0 * focal_mm)))


def circle_of_confusion_mm(width_mm: float, height_mm: float) -> float:
    _require_positive(width_mm=width_mm, height_mm=height_mm)
    return math.hypot(width_mm, height_mm) / COC_DIAGONAL_DIVISOR


def hyperfocal_m(focal_mm: float, f_number: float, coc_mm: float) -> float:
    _require_positive(focal_mm=focal_mm, f_number=f_number, coc_mm=coc_mm)
    return (focal_mm ** 2 / (f_number * coc_mm) + focal_mm) / MM_PER_M


def depth_of_field_m(
    focal_mm: float, f_number: float, coc_mm: float, focus_m: float
) -> tuple[float, float]:
    """ピント距離 focus_m に対する近点と遠点（m）。遠点は無限大になりうる。"""
    _require_positive(focus_m=focus_m)
    h_mm = hyperfocal_m(focal_mm, f_number, coc_mm) * MM_PER_M
    s_mm = focus_m * MM_PER_M
    near_mm = h_mm * s_mm / (h_mm + s_mm - focal_mm)
    far_denominator = h_mm - (s_mm - focal_mm)
    far_mm = math.inf if far_denominator <= 0 else h_mm * s_mm / far_denominator
    return near_mm / MM_PER_M, far_mm / MM_PER_M


@dataclass(frozen=True)
class PhysicalCamera:
    """一本のレンズとセンサーの組み合わせ。Blender 非依存の報告を返す。"""

    sensor: str
    focal_mm: float
    f_number: float
    focus_m: float
    shutter_angle_deg: float = 180.0
    fps: float = 24.0

    def __post_init__(self) -> None:
        if self.sensor not in SENSORS:
            raise KeyError(f"unknown sensor {self.sensor!r}; choose from {sorted(SENSORS)}")
        _require_positive(
            focal_mm=self.focal_mm,
            f_number=self.f_number,
            focus_m=self.focus_m,
            shutter_angle_deg=self.shutter_angle_deg,
            fps=self.fps,
        )

    @property
    def sensor_spec(self) -> Sensor:
        return SENSORS[self.sensor]

    @property
    def exposure_time_s(self) -> float:
        return (self.shutter_angle_deg / 360.0) / self.fps

    def report(self) -> dict:
        spec = self.sensor_spec
        coc = circle_of_confusion_mm(spec.width_mm, spec.height_mm)
        near, far = depth_of_field_m(self.focal_mm, self.f_number, coc, self.focus_m)
        return {
            **asdict(self),
            "sensor_width_mm": spec.width_mm,
            "sensor_height_mm": spec.height_mm,
            "aspect": round(spec.aspect, 3),
            "fov_h_deg": round(horizontal_fov_deg(spec.width_mm, self.focal_mm), 2),
            "coc_mm": round(coc, 4),
            "hyperfocal_m": round(hyperfocal_m(self.focal_mm, self.f_number, coc), 2),
            "near_m": round(near, 2),
            "far_m": far if far == math.inf else round(far, 2),
            "exposure_s": round(self.exposure_time_s, 5),
        }


if __name__ == "__main__":
    import json
    import sys

    args = sys.argv[1:]
    if len(args) != 4:
        print("usage: camera.py <sensor> <focal_mm> <f_number> <focus_m>", file=sys.stderr)
        sys.exit(2)
    cam = PhysicalCamera(args[0], float(args[1]), float(args[2]), float(args[3]))
    print(json.dumps(cam.report(), ensure_ascii=False, indent=2))
