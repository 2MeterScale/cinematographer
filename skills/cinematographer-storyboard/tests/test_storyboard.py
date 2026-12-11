import sys
from pathlib import Path
import json
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from storyboard import (
    BoardError,
    cumulative_seconds,
    frame_box,
    load_board,
    render_svg,
    time_label,
)


def _board():
    return {
        "title": "干潟の振り返り",
        "aspect": 1.43,
        "fps": 24,
        "cuts": [
            {"cut": "C-1", "duration_s": 2.3, "size": "LS", "camera": "T.U.（ゆっくり）手持ち",
             "action": "後ろ姿。カメラが寄る。", "sound": "風、遠くにカモメ",
             "picture": "<circle cx='50' cy='50' r='10'/>"},
            {"cut": "C-1", "duration_s": 3.7, "size": "FS→WS", "camera": "T.U.続く",
             "action": "振り返る。髪が遅れて追従。", "sound": "足音 2、衣擦れ",
             "picture": "<rect x='10' y='10' width='20' height='20'/>"},
        ],
    }


def test_time_label_uses_seconds_plus_frames():
    assert time_label(6.0, 24) == "6+0"
    assert time_label(2.3, 24) == "2+7"
    assert time_label(0.5, 24) == "0+12"


def test_cumulative_seconds_runs_across_cuts():
    assert cumulative_seconds([2.3, 3.7, 1.0]) == pytest.approx([2.3, 6.0, 7.0])


def test_frame_box_keeps_aspect_inside_column():
    w, h = frame_box(column_width=300, aspect=1.43, padding=10)
    assert w == pytest.approx(280)
    assert h == pytest.approx(280 / 1.43)


def test_load_board_rejects_missing_fields(tmp_path):
    bad = _board()
    bad["cuts"][0].pop("duration_s")
    p = tmp_path / "b.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(BoardError, match="duration_s"):
        load_board(p)


def test_render_svg_is_valid_xml_with_all_columns_and_pictures():
    svg = render_svg(load_board_dict := _board())
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    text = svg
    for header in ("カット", "画面", "内容", "セリフ・音", "秒数"):
        assert header in text
    assert "<circle" in text and "<rect x='10'" in text
    assert "2+7" in text and "6+0" in text  # per-cut and cumulative
    assert "1.43" in text  # aspect declared in header


def test_wrap_does_not_split_numbers_or_ascii_words():
    from storyboard import _wrap
    src = "カット頭から T.U.（13 m→9.5 m、ゆっくり）手持ち"
    lines = _wrap(src, 200)
    assert "".join(lines) == src
    assert any("13 m" in ln for ln in lines)  # the number and its unit stay on one line
    assert not any(ln.endswith("1") or ln.startswith("3 m") for ln in lines)
