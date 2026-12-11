import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from spring_chain import SpringParams, lag_frames, simulate_point


def _step_targets(n=96, dt=1 / 24, radius=0.2):
    """A tail target that swings 90 degrees at frame 24 (a head turn) and then holds."""
    angles = np.where(np.arange(n) < 24, 0.0, np.pi / 2)
    return np.stack([radius * np.cos(angles), radius * np.sin(angles), np.zeros(n)], axis=1)


def test_simulate_point_keeps_bone_length():
    targets = _step_targets()
    pivot = np.zeros((len(targets), 3))
    pos = simulate_point(targets, pivot, length=0.2, dt=1 / 24, params=SpringParams(stiffness=60, damping=6))
    lengths = np.linalg.norm(pos - pivot, axis=1)
    assert np.allclose(lengths, 0.2, atol=1e-6)


def test_simulate_point_lags_then_settles():
    targets = _step_targets()
    pivot = np.zeros((len(targets), 3))
    pos = simulate_point(targets, pivot, length=0.2, dt=1 / 24, params=SpringParams(stiffness=150, damping=9))
    lag = lag_frames(pos, targets, tolerance_deg=10.0, step_frame=24)
    assert 1 <= lag <= 5  # hair should trail the head by a few frames at 24 fps, not more
    assert np.allclose(pos[-1], targets[-1], atol=0.01)  # settled on the new rest


def test_overshoot_exists_with_light_damping_and_not_with_heavy():
    targets = _step_targets()
    pivot = np.zeros((len(targets), 3))
    light = simulate_point(targets, pivot, 0.2, 1 / 24, SpringParams(stiffness=60, damping=2))
    heavy = simulate_point(targets, pivot, 0.2, 1 / 24, SpringParams(stiffness=60, damping=20))
    ang = lambda p: np.degrees(np.arctan2(p[:, 1], p[:, 0]))
    assert ang(light).max() > 95
    assert ang(heavy).max() <= 91


def test_rejects_mismatched_inputs():
    with pytest.raises(ValueError):
        simulate_point(np.zeros((10, 3)), np.zeros((9, 3)), 0.2, 1 / 24, SpringParams(60, 6))


def test_droop_rotates_a_horizontal_direction_toward_down():
    from spring_chain import droop
    d = droop(np.array([0.2, 0.0, 0.0]), 60.0)
    assert np.isclose(np.linalg.norm(d), 0.2)
    assert d[2] < -0.17 and d[0] > 0.09  # 60 deg below horizontal, same heading
    straight_down = droop(np.array([0.0, 0.0, -0.2]), 60.0)
    assert np.allclose(straight_down, [0, 0, -0.2])  # already hanging: unchanged
