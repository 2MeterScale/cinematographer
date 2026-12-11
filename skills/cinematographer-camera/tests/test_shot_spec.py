"""ショット記述 JSON の読み込みと検証。"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from shot_spec import load_shot, ShotSpecError  # noqa: E402

VALID = {
    "name": "mudflat_turn",
    "duration_s": 5.0,
    "fps": 24,
    "resolution": [1920, 1342],
    "camera": {
        "sensor": "imax_1570", "focal_mm": 50, "f_number": 2.8,
        "focus_target": "person", "shutter_angle_deg": 180,
        "start": {"position": [0, -12, 1.6], "look_at": [0, 0, 1.2]},
        "end": {"position": [0, -9, 1.55], "look_at": [0, 0, 1.2]},
        "handheld": {"amplitude_m": 0.01, "amplitude_deg": 0.15, "frequency_hz": 0.6}
    },
    "light": {"hdri": "assets/overcast.exr", "strength": 1.0, "rotation_deg": 90, "key_fill_ratio": 2.0},
    "atmosphere": {"density": 0.004, "anisotropy": 0.6},
    "subject": {"model": "assets/person.glb", "position": [0, 0, 0], "turn": {"start_s": 2.5, "end_s": 4.0, "angle_deg": 160}},
    "render": {"samples": 128, "denoise": True, "device": "GPU", "time_budget_min": 15}
}


def write(tmp_path, data):
    p = tmp_path / "shot.json"
    p.write_text(json.dumps(data))
    return p


def test_loads_valid_shot_and_derives_frame_count(tmp_path):
    shot = load_shot(write(tmp_path, VALID))
    assert shot.frame_count == 120
    assert shot.camera.sensor == "imax_1570"
    assert shot.resolution == (1920, 1342)


def test_rejects_missing_camera(tmp_path):
    data = {k: v for k, v in VALID.items() if k != "camera"}
    with pytest.raises(ShotSpecError, match="camera"):
        load_shot(write(tmp_path, data))


def test_rejects_unknown_sensor(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["camera"]["sensor"] = "iphone"
    with pytest.raises(ShotSpecError, match="sensor"):
        load_shot(write(tmp_path, data))


def test_rejects_resolution_that_does_not_match_sensor_aspect(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["resolution"] = [1920, 1080]
    with pytest.raises(ShotSpecError, match="aspect"):
        load_shot(write(tmp_path, data))


def test_rejects_turn_outside_duration(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["subject"]["turn"]["end_s"] = 9.0
    with pytest.raises(ShotSpecError, match="turn"):
        load_shot(write(tmp_path, data))


def test_rejects_cpu_device_when_gpu_required(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["render"]["device"] = "CPU"
    with pytest.raises(ShotSpecError, match="GPU"):
        load_shot(write(tmp_path, data))


def test_parses_motion_block(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["subject"].pop("turn")
    data["subject"]["motion"] = {
        "bvh": "assets/mocap/cmu/69_18.bvh",
        "clip_in_s": 2.40,
        "clip_out_s": 5.40,
        "shot_start_s": 2.3,
        "face_camera_at_end": True,
    }
    shot = load_shot(write(tmp_path, data))
    assert shot.subject.motion is not None
    assert shot.subject.motion.bvh.endswith("69_18.bvh")
    assert shot.subject.motion.speed == 1.0
    assert shot.subject.motion.clip_out_s == 5.4
    assert shot.subject.motion.hold_sway_m == pytest.approx(0.004)
    assert shot.subject.motion.head_pitch_deg == 0.0


def test_rejects_motion_with_bad_clip_range(tmp_path):
    data = json.loads(json.dumps(VALID))
    data["subject"]["motion"] = {"bvh": "x.bvh", "clip_in_s": 3.0, "clip_out_s": 2.0, "shot_start_s": 0.0}
    with pytest.raises(ShotSpecError, match="motion"):
        load_shot(write(tmp_path, data))
