import sys
from pathlib import Path
import math

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from retarget_math import (
    CMU_TO_RAIN,
    align_rotation,
    clip_frame_for_time,
    largest_turn,
    quat_to_matrix,
    rotate,
    unwrap_degrees,
)


def test_align_rotation_maps_from_onto_to():
    q = align_rotation(np.array([1.0, 0, 0]), np.array([0, 0, -1.0]))
    out = rotate(q, np.array([1.0, 0, 0]))
    assert np.allclose(out, [0, 0, -1], atol=1e-9)


def test_align_rotation_parallel_is_identity():
    q = align_rotation(np.array([0, 1.0, 0]), np.array([0, 2.0, 0]))
    assert np.allclose(quat_to_matrix(q), np.eye(3), atol=1e-9)


def test_align_rotation_antiparallel_is_half_turn():
    q = align_rotation(np.array([0, 0, 1.0]), np.array([0, 0, -1.0]))
    out = rotate(q, np.array([0, 0, 1.0]))
    assert np.allclose(out, [0, 0, -1], atol=1e-9)
    assert math.isclose(np.linalg.det(quat_to_matrix(q)), 1.0, abs_tol=1e-9)


def test_cmu_to_rain_map_is_complete_and_unique():
    assert len(CMU_TO_RAIN) >= 16
    assert len(set(CMU_TO_RAIN.values())) == len(CMU_TO_RAIN)
    for part in ("MSTR-Hips", "FK-Head", "FK-Thigh.L", "FK-Foot.R"):
        assert part in CMU_TO_RAIN
    assert "FK-Hand.L" not in CMU_TO_RAIN  # CMU hand bones point at a finger child; copying them bends the wrist
    assert "FK-Toe.L" not in CMU_TO_RAIN  # Rain toe controls are constraint-driven; writing them flips the toe


def test_unwrap_degrees_removes_360_jumps():
    series = [170.0, 179.0, -178.0, -170.0]
    out = unwrap_degrees(series)
    assert out == pytest.approx([170.0, 179.0, 182.0, 190.0])


def test_largest_turn_finds_the_long_segment():
    ft = 1 / 120
    n = 120 * 9
    yaw = np.zeros(n)
    # 90 deg over 1.5 s from 1 s, then 170 deg over 2.5 s from 4 s
    t = np.arange(n) * ft
    yaw += 90 * np.clip((t - 1.0) / 1.5, 0, 1)
    yaw += 170 * np.clip((t - 4.0) / 2.5, 0, 1)
    seg = largest_turn(list(yaw), ft)
    assert seg.start_s == pytest.approx(4.0, abs=0.3)
    assert seg.end_s == pytest.approx(6.5, abs=0.3)
    assert seg.degrees == pytest.approx(170, abs=10)


def test_clip_frame_for_time_offsets_and_scales():
    # shot frame 1 at 24 fps = 0 s; clip turn starts at 2.46 s; shot turn starts at 2.4 s
    f = clip_frame_for_time(shot_time_s=2.4, clip_offset_s=2.46 - 2.4, clip_fps=120)
    assert f == pytest.approx(2.46 * 120)
    assert clip_frame_for_time(0.0, 0.06, 120, speed=2.0) == pytest.approx(0.06 * 120)
    assert clip_frame_for_time(1.0, 0.0, 120, speed=0.5) == pytest.approx(60.0)
