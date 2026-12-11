"""Damped spring follow-through for hair/cloth bones (pure numpy; blender_hair.py applies it to the rig).

A point mass on a rigid rod of fixed length hangs from a pivot (the bone head). Each frame it is pulled toward the
rigidly-attached target (where the tail would be with no lag), with damping, then projected back onto the rod.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

SUBSTEPS = 4


@dataclass(frozen=True)
class SpringParams:
    stiffness: float  # 1/s^2 : pull toward the rigid target
    damping: float  # 1/s   : velocity loss
    gravity: float = 0.0  # m/s^2 downward (-Z)


def simulate_point(targets: np.ndarray, pivots: np.ndarray, length: float, dt: float, params: SpringParams) -> np.ndarray:
    """Positions (n, 3) of the mass given per-frame rigid targets and pivots (n, 3)."""
    targets, pivots = np.asarray(targets, float), np.asarray(pivots, float)
    if targets.shape != pivots.shape or targets.ndim != 2 or targets.shape[1] != 3:
        raise ValueError("targets and pivots must both be (n, 3)")
    h = dt / SUBSTEPS
    pos = targets[0].copy()
    vel = np.zeros(3)
    out = np.empty_like(targets)
    for i in range(len(targets)):
        for s in range(SUBSTEPS):
            t = (s + 1) / SUBSTEPS
            target = targets[i] if i == 0 else targets[i - 1] * (1 - t) + targets[i] * t
            pivot = pivots[i] if i == 0 else pivots[i - 1] * (1 - t) + pivots[i] * t
            acc = params.stiffness * (target - pos) - params.damping * vel + np.array([0, 0, -params.gravity])
            vel = vel + acc * h
            new_pos = pos + vel * h
            rod = new_pos - pivot
            norm = np.linalg.norm(rod)
            new_pos = pivot + rod / norm * length if norm > 1e-9 else target
            vel = (new_pos - pos) / h
            pos = new_pos
        out[i] = pos
    return out


def lag_frames(pos: np.ndarray, targets: np.ndarray, tolerance_deg: float, step_frame: int) -> int:
    """Frames after step_frame until the mass direction is within tolerance of the target direction."""
    for k in range(step_frame, len(pos)):
        a, b = pos[k] / np.linalg.norm(pos[k]), targets[k] / np.linalg.norm(targets[k])
        if np.degrees(np.arccos(np.clip(a @ b, -1, 1))) <= tolerance_deg:
            return k - step_frame
    return len(pos) - step_frame


def droop(direction: np.ndarray, degrees: float) -> np.ndarray:
    """Rotate a bone direction toward straight down by `degrees` (never past vertical). Hair at rest hangs."""
    d = np.asarray(direction, float)
    length = np.linalg.norm(d)
    if length < 1e-9 or degrees <= 0:
        return d.copy()
    down = np.array([0.0, 0.0, -1.0])
    unit = d / length
    axis = np.cross(unit, down)
    if np.linalg.norm(axis) < 1e-9:
        return d.copy()
    axis /= np.linalg.norm(axis)
    angle_to_down = np.degrees(np.arccos(np.clip(unit @ down, -1, 1)))
    theta = np.radians(min(degrees, angle_to_down))
    # Rodrigues rotation about axis
    rotated = unit * np.cos(theta) + np.cross(axis, unit) * np.sin(theta) + axis * (axis @ unit) * (1 - np.cos(theta))
    return rotated * length
