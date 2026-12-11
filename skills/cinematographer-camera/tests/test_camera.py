"""被写界深度と画角の計算を手計算の値と突き合わせる。"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from camera import (  # noqa: E402
    SENSORS,
    circle_of_confusion_mm,
    depth_of_field_m,
    horizontal_fov_deg,
    hyperfocal_m,
    PhysicalCamera,
)


def test_imax_sensor_dimensions_follow_smpte_st_417():
    # Arrange / Act
    imax = SENSORS["imax_1570"]
    # Assert
    assert math.isclose(imax.width_mm, 70.41, abs_tol=0.01)
    assert math.isclose(imax.height_mm, 49.2, abs_tol=0.1)
    assert math.isclose(imax.aspect, 1.43, abs_tol=0.01)


def test_horizontal_fov_of_50mm_on_imax_is_about_70_degrees():
    fov = horizontal_fov_deg(sensor_width_mm=70.41, focal_mm=50)
    assert math.isclose(fov, 70.3, abs_tol=0.2)


def test_circle_of_confusion_uses_diagonal_over_1500():
    coc = circle_of_confusion_mm(width_mm=70.41, height_mm=49.2)
    assert math.isclose(coc, 0.0573, abs_tol=0.0005)


def test_hyperfocal_imax_50mm_t28():
    h = hyperfocal_m(focal_mm=50, f_number=2.8, coc_mm=0.05727)
    assert math.isclose(h, 15.64, abs_tol=0.05)


def test_depth_of_field_at_6m_imax_50mm_t28():
    near, far = depth_of_field_m(focal_mm=50, f_number=2.8, coc_mm=0.05727, focus_m=6.0)
    assert math.isclose(near, 4.35, abs_tol=0.05)
    assert math.isclose(far, 9.68, abs_tol=0.05)


def test_focus_beyond_hyperfocal_gives_infinite_far_limit():
    _, far = depth_of_field_m(focal_mm=50, f_number=2.8, coc_mm=0.05727, focus_m=20.0)
    assert far == math.inf


def test_physical_camera_report_contains_dof_in_metres():
    cam = PhysicalCamera(sensor="imax_1570", focal_mm=50, f_number=2.8, focus_m=6.0)
    report = cam.report()
    assert report["near_m"] < 6.0 < report["far_m"]
    assert "fov_h_deg" in report


def test_rejects_non_positive_values():
    import pytest
    with pytest.raises(ValueError):
        PhysicalCamera(sensor="imax_1570", focal_mm=0, f_number=2.8, focus_m=6.0)
    with pytest.raises(ValueError):
        PhysicalCamera(sensor="imax_1570", focal_mm=50, f_number=-1, focus_m=6.0)
    with pytest.raises(KeyError):
        PhysicalCamera(sensor="nope", focal_mm=50, f_number=2.8, focus_m=6.0)
