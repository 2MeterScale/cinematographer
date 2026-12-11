"""Pure-numpy helpers for retargeting a mocap skeleton onto the Rain (CloudRig) rig.

Blender-free so it can be unit tested; blender_mocap.py wraps it with bpy/mathutils.
Quaternions are (w, x, y, z) numpy arrays.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Rain FK control -> CMU BVH joint (cgspeed conversion names).
# Hands are left out on purpose: the CMU hand bone points at a finger child, so copying it bends the wrist 90 deg.
# Toes too: Rain's FK-Toe carries an Armature constraint (influence 1), so a written pose is overridden and the toe flips.
CMU_TO_RAIN: dict[str, str] = {
    "MSTR-Hips": "Hips",
    "FK-Spine": "LowerBack",
    "FK-RibCage": "Spine",
    "FK-Chest": "Spine1",
    "FK-Neck": "Neck",
    "FK-Head": "Head",
    "MSTR-Clavicle.L": "LeftShoulder",
    "FK-Upperarm.L": "LeftArm",
    "FK-Forearm.L": "LeftForeArm",
    "MSTR-Clavicle.R": "RightShoulder",
    "FK-Upperarm.R": "RightArm",
    "FK-Forearm.R": "RightForeArm",
    "FK-Thigh.L": "LeftUpLeg",
    "FK-Shin.L": "LeftLeg",
    "FK-Foot.L": "LeftFoot",
    "FK-Thigh.R": "RightUpLeg",
    "FK-Shin.R": "RightLeg",
    "FK-Foot.R": "RightFoot",
}

TURN_RATE_DEG_S = 40.0
TURN_WINDOW_S = 0.5


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    if n == 0:
        raise ValueError("zero-length vector")
    return v / n


def align_rotation(from_dir: np.ndarray, to_dir: np.ndarray) -> np.ndarray:
    """Minimal rotation (quaternion) taking from_dir onto to_dir."""
    a, b = _unit(np.asarray(from_dir, float)), _unit(np.asarray(to_dir, float))
    dot = float(np.clip(a @ b, -1.0, 1.0))
    if dot > 1 - 1e-12:
        return np.array([1.0, 0.0, 0.0, 0.0])
    if dot < -1 + 1e-12:
        axis = np.cross(a, [1.0, 0, 0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(a, [0, 1.0, 0])
        axis = _unit(axis)
        return np.array([0.0, *axis])
    axis = np.cross(a, b)
    q = np.array([1.0 + dot, *axis])
    return q / np.linalg.norm(q)


def quat_to_matrix(q: np.ndarray) -> np.ndarray:
    w, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def rotate(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    return quat_to_matrix(q) @ np.asarray(v, float)


def unwrap_degrees(series: list[float]) -> list[float]:
    out = [float(series[0])]
    for value in series[1:]:
        delta = value - out[-1]
        delta -= 360.0 * round(delta / 360.0)
        out.append(out[-1] + delta)
    return out


@dataclass(frozen=True)
class TurnSegment:
    start_s: float
    end_s: float
    degrees: float


def _turn_segments(yaw: list[float], frame_time: float) -> list[tuple[int, int]]:
    n = len(yaw)
    step = max(1, int(round(TURN_WINDOW_S / frame_time)))
    rate = [(yaw[min(n - 1, k + step)] - yaw[k]) / TURN_WINDOW_S for k in range(n)]
    raw: list[list[int]] = []
    for k, r in enumerate(rate):
        if abs(r) <= TURN_RATE_DEG_S:
            continue
        if raw and k - raw[-1][1] <= step:
            raw[-1][1] = k
        else:
            raw.append([k, k])
    return [(a, min(n - 1, b + step)) for a, b in raw]


def largest_turn(yaw_deg: list[float], frame_time: float) -> TurnSegment:
    """The turn segment (by |angle|) of an unwrapped-or-not hips yaw series."""
    yaw = unwrap_degrees(yaw_deg)
    segments = _turn_segments(yaw, frame_time)
    if not segments:
        raise ValueError("no turn faster than %.0f deg/s found" % TURN_RATE_DEG_S)
    a, b = max(segments, key=lambda s: abs(yaw[s[1]] - yaw[s[0]]))
    return TurnSegment(a * frame_time, b * frame_time, yaw[b] - yaw[a])


def clip_frame_for_time(shot_time_s: float, clip_offset_s: float, clip_fps: float, speed: float = 1.0) -> float:
    """Clip frame (0-based, fractional) to sample at a shot time."""
    return (clip_offset_s + shot_time_s * speed) * clip_fps
