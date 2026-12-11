"""ショット記述 JSON の読み込みと検証。bpy 非依存。

一ショット一ファイル。カメラ、光、霞、被写体、描画設定を一つの JSON に書く。
検証はここで済ませ、Blender 側は検証済みの値だけを受け取る。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from camera import SENSORS, PhysicalCamera

ASPECT_TOLERANCE = 0.02
REQUIRED_TOP_LEVEL = ("name", "duration_s", "fps", "resolution", "camera", "light", "subject", "render")
REQUIRED_CAMERA = ("sensor", "focal_mm", "f_number", "start", "end")
REQUIRED_RENDER_DEVICE = "GPU"


class ShotSpecError(ValueError):
    """ショット記述が不正なときに送出する。メッセージに項目名を含める。"""


@dataclass(frozen=True)
class CameraPose:
    position: tuple[float, float, float]
    look_at: tuple[float, float, float]


@dataclass(frozen=True)
class Handheld:
    amplitude_m: float = 0.0
    amplitude_deg: float = 0.0
    frequency_hz: float = 0.5


@dataclass(frozen=True)
class CameraSpec:
    sensor: str
    focal_mm: float
    f_number: float
    start: CameraPose
    end: CameraPose
    focus_target: str = "person"
    shutter_angle_deg: float = 180.0
    handheld: Handheld = field(default_factory=Handheld)


@dataclass(frozen=True)
class Turn:
    start_s: float
    end_s: float
    angle_deg: float


@dataclass(frozen=True)
class MotionSpec:
    """A mocap clip driving the rig. Outside [clip_in_s, clip_out_s] the clip is held (moving hold)."""
    bvh: str
    clip_in_s: float
    clip_out_s: float
    shot_start_s: float  # shot time at which clip_in_s plays
    speed: float = 1.0
    face_camera_at_end: bool = True
    hold_sway_m: float = 0.004
    hold_breath_deg: float = 0.8
    ground_sink_m: float = 0.01
    head_pitch_deg: float = 0.0  # + lifts the chin (mocap actors tend to look at the floor)


@dataclass(frozen=True)
class SubjectSpec:
    model: str
    position: tuple[float, float, float]
    turn: Turn | None
    facing_deg: float = 0.0
    scale: float = 1.0
    motion: MotionSpec | None = None


@dataclass(frozen=True)
class RenderSpec:
    samples: int = 128
    denoise: bool = True
    device: str = "GPU"
    time_budget_min: float = 15.0


@dataclass(frozen=True)
class Shot:
    name: str
    duration_s: float
    fps: int
    resolution: tuple[int, int]
    camera: CameraSpec
    light: dict[str, Any]
    atmosphere: dict[str, Any]
    subject: SubjectSpec
    render: RenderSpec
    source_path: Path

    @property
    def frame_count(self) -> int:
        return int(round(self.duration_s * self.fps))

    def physical_camera(self, focus_m: float) -> PhysicalCamera:
        return PhysicalCamera(
            sensor=self.camera.sensor,
            focal_mm=self.camera.focal_mm,
            f_number=self.camera.f_number,
            focus_m=focus_m,
            shutter_angle_deg=self.camera.shutter_angle_deg,
            fps=self.fps,
        )


def _require_keys(data: dict, keys: tuple[str, ...], where: str) -> None:
    missing = [k for k in keys if k not in data]
    if missing:
        raise ShotSpecError(f"{where}: missing {', '.join(missing)}")


def _vec3(value: Any, where: str) -> tuple[float, float, float]:
    if not (isinstance(value, (list, tuple)) and len(value) == 3):
        raise ShotSpecError(f"{where}: expected 3 numbers, got {value!r}")
    return tuple(float(v) for v in value)  # type: ignore[return-value]


def _pose(data: dict, where: str) -> CameraPose:
    _require_keys(data, ("position", "look_at"), where)
    return CameraPose(_vec3(data["position"], f"{where}.position"), _vec3(data["look_at"], f"{where}.look_at"))


def _camera(data: dict) -> CameraSpec:
    _require_keys(data, REQUIRED_CAMERA, "camera")
    if data["sensor"] not in SENSORS:
        raise ShotSpecError(f"camera.sensor: unknown {data['sensor']!r}; choose from {sorted(SENSORS)}")
    handheld = Handheld(**data.get("handheld", {}))
    return CameraSpec(
        sensor=data["sensor"],
        focal_mm=float(data["focal_mm"]),
        f_number=float(data["f_number"]),
        start=_pose(data["start"], "camera.start"),
        end=_pose(data["end"], "camera.end"),
        focus_target=data.get("focus_target", "person"),
        shutter_angle_deg=float(data.get("shutter_angle_deg", 180.0)),
        handheld=handheld,
    )


def _motion(data: dict) -> MotionSpec:
    _require_keys(data, ("bvh", "clip_in_s", "clip_out_s", "shot_start_s"), "subject.motion")
    spec = MotionSpec(
        bvh=str(data["bvh"]),
        clip_in_s=float(data["clip_in_s"]),
        clip_out_s=float(data["clip_out_s"]),
        shot_start_s=float(data["shot_start_s"]),
        speed=float(data.get("speed", 1.0)),
        face_camera_at_end=bool(data.get("face_camera_at_end", True)),
        hold_sway_m=float(data.get("hold_sway_m", 0.004)),
        hold_breath_deg=float(data.get("hold_breath_deg", 0.8)),
        ground_sink_m=float(data.get("ground_sink_m", 0.01)),
        head_pitch_deg=float(data.get("head_pitch_deg", 0.0)),
    )
    if not (0 <= spec.clip_in_s < spec.clip_out_s) or spec.speed <= 0 or spec.shot_start_s < 0:
        raise ShotSpecError("subject.motion: need 0 <= clip_in_s < clip_out_s, speed > 0, shot_start_s >= 0")
    return spec


def _subject(data: dict, duration_s: float) -> SubjectSpec:
    _require_keys(data, ("model", "position"), "subject")
    turn = None
    if "turn" in data:
        _require_keys(data["turn"], ("start_s", "end_s", "angle_deg"), "subject.turn")
        turn = Turn(float(data["turn"]["start_s"]), float(data["turn"]["end_s"]), float(data["turn"]["angle_deg"]))
        if not (0 <= turn.start_s < turn.end_s <= duration_s):
            raise ShotSpecError(
                f"subject.turn: start_s/end_s must satisfy 0 <= start < end <= duration ({duration_s}s)"
            )
    return SubjectSpec(
        model=data["model"],
        position=_vec3(data["position"], "subject.position"),
        turn=turn,
        facing_deg=float(data.get("facing_deg", 0.0)),
        scale=float(data.get("scale", 1.0)),
        motion=_motion(data["motion"]) if "motion" in data else None,
    )


def _render(data: dict) -> RenderSpec:
    spec = RenderSpec(**data)
    if spec.device != REQUIRED_RENDER_DEVICE:
        raise ShotSpecError(f"render.device: must be {REQUIRED_RENDER_DEVICE!r}, got {spec.device!r}")
    if spec.samples <= 0:
        raise ShotSpecError("render.samples: must be positive")
    return spec


def _resolution(value: Any, sensor: str) -> tuple[int, int]:
    if not (isinstance(value, (list, tuple)) and len(value) == 2):
        raise ShotSpecError(f"resolution: expected [width, height], got {value!r}")
    width, height = int(value[0]), int(value[1])
    if width <= 0 or height <= 0:
        raise ShotSpecError("resolution: must be positive")
    sensor_aspect = SENSORS[sensor].aspect
    if abs(width / height - sensor_aspect) > ASPECT_TOLERANCE:
        raise ShotSpecError(
            f"resolution: aspect {width / height:.3f} does not match sensor aspect {sensor_aspect:.3f}"
        )
    return width, height


def parse_shot(data: dict, source_path: Path) -> Shot:
    _require_keys(data, REQUIRED_TOP_LEVEL, "shot")
    duration_s = float(data["duration_s"])
    fps = int(data["fps"])
    if duration_s <= 0 or fps <= 0:
        raise ShotSpecError("duration_s and fps must be positive")
    camera = _camera(data["camera"])
    return Shot(
        name=str(data["name"]),
        duration_s=duration_s,
        fps=fps,
        resolution=_resolution(data["resolution"], camera.sensor),
        camera=camera,
        light=dict(data["light"]),
        atmosphere=dict(data.get("atmosphere", {})),
        subject=_subject(data["subject"], duration_s),
        render=_render(data["render"]),
        source_path=source_path,
    )


def load_shot(path: str | Path) -> Shot:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ShotSpecError(f"shot file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ShotSpecError(f"shot file is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ShotSpecError("shot: top level must be an object")
    return parse_shot(data, path)
