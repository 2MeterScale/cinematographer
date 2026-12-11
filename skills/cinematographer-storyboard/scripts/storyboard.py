"""絵コンテ: JSON のカット表を日本式の絵コンテ用紙（SVG）に組む。

python3 scripts/storyboard.py board.json board.svg
欄: カット | 画面 | 内容 | セリフ・音 | 秒数（秒+コマ、累計）。書き方は cinematographer-storyboard の SKILL.md。
"""
from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

REQUIRED_CUT_KEYS = ("cut", "duration_s", "size", "camera", "action", "sound", "picture")
COLUMNS = (("カット", 70), ("画面", 420), ("内容", 300), ("セリフ・音", 220), ("秒数", 90))
PAGE_WIDTH = sum(w for _, w in COLUMNS)
HEADER_H = 60
PADDING = 12
LINE_H = 20
FONT = "'Hiragino Sans', 'Noto Sans JP', sans-serif"
INK = "#222"
PAPER = "#fbfaf6"
MIN_ROW_H = 150


class BoardError(ValueError):
    pass


def time_label(seconds: float, fps: int) -> str:
    frames = int(round(seconds * fps))
    return f"{frames // fps}+{frames % fps}"


def cumulative_seconds(durations: list[float]) -> list[float]:
    out: list[float] = []
    for d in durations:
        out.append((out[-1] if out else 0.0) + d)
    return out


def frame_box(column_width: float, aspect: float, padding: float) -> tuple[float, float]:
    w = column_width - 2 * padding
    return w, w / aspect


def load_board(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("title", "aspect", "fps", "cuts"):
        if key not in data:
            raise BoardError(f"board: missing '{key}'")
    for i, cut in enumerate(data["cuts"]):
        missing = [k for k in REQUIRED_CUT_KEYS if k not in cut]
        if missing:
            raise BoardError(f"cuts[{i}]: missing {missing}")
    return data


def _glyph_width(ch: str) -> float:
    return 0.55 if ord(ch) < 0x2E80 else 1.0  # ASCII is about half a CJK glyph


def _break_index(para: str, budget: float) -> int:
    """Index to break at: the last position within budget that is not inside an ASCII word or number."""
    used, last_ok = 0.0, 0
    for i, ch in enumerate(para):
        used += _glyph_width(ch)
        if used > budget:
            break
        if ord(ch) >= 0x2E80 or ch in " 、。（）()・,/→" or (i + 1 < len(para) and ord(para[i + 1]) >= 0x2E80):
            last_ok = i + 1
    else:
        return len(para)
    return last_ok or max(1, i)


def _wrap(text: str, width_px: float) -> list[str]:
    budget = max(4.0, width_px / 15)  # ~15 px per CJK glyph at 14 px
    lines: list[str] = []
    for para in str(text).split("\n"):
        while para:
            cut = _break_index(para, budget)
            lines.append(para[:cut])
            para = para[cut:]
        if not lines or lines[-1] == "":
            lines.append("")
    return [ln for ln in lines if ln != ""] or [""]


def _text_block(x: float, y: float, lines: list[str], size: int = 14) -> str:
    return "".join(
        f"<text x='{x:.1f}' y='{y + i * LINE_H:.1f}' font-size='{size}' font-family=\"{FONT}\" fill='{INK}'>{escape(line)}</text>"
        for i, line in enumerate(lines)
    )


def _picture(x: float, y: float, w: float, h: float, fragment: str, aspect: float) -> str:
    vb_h = 100 / aspect
    return (
        f"<rect x='{x:.1f}' y='{y:.1f}' width='{w:.1f}' height='{h:.1f}' fill='white' stroke='{INK}' stroke-width='1.5'/>"
        f"<svg x='{x:.1f}' y='{y:.1f}' width='{w:.1f}' height='{h:.1f}' viewBox='0 0 100 {vb_h:.3f}' "
        f"preserveAspectRatio='xMidYMid meet'><g fill='none' stroke='{INK}' stroke-width='0.8' "
        f"stroke-linecap='round' stroke-linejoin='round'>{fragment}</g></svg>"
    )


def _row(cut: dict, y: float, aspect: float, fps: int, total_s: float, show_cut: bool) -> tuple[str, float]:
    xs = [0.0]
    for _, w in COLUMNS:
        xs.append(xs[-1] + w)
    pic_w, pic_h = frame_box(COLUMNS[1][1], aspect, PADDING)
    action = _wrap(f"[{cut['size']}] {cut['camera']}\n{cut['action']}", COLUMNS[2][1] - 2 * PADDING)
    sound = _wrap(cut["sound"], COLUMNS[3][1] - 2 * PADDING)
    row_h = max(MIN_ROW_H, pic_h + 2 * PADDING, (max(len(action), len(sound)) + 1) * LINE_H + 2 * PADDING)
    parts = [_text_block(xs[0] + PADDING, y + PADDING + 14, [cut["cut"] if show_cut else "↓"], 15)]
    parts.append(_picture(xs[1] + PADDING, y + PADDING, pic_w, pic_h, cut["picture"], aspect))
    parts.append(_text_block(xs[2] + PADDING, y + PADDING + 14, action))
    parts.append(_text_block(xs[3] + PADDING, y + PADDING + 14, sound))
    parts.append(_text_block(xs[4] + PADDING, y + PADDING + 14, [time_label(cut["duration_s"], fps), f"計 {time_label(total_s, fps)}"]))
    parts.append(f"<line x1='0' y1='{y + row_h:.1f}' x2='{PAGE_WIDTH}' y2='{y + row_h:.1f}' stroke='{INK}' stroke-width='1'/>")
    return "".join(parts), row_h


def render_svg(board: dict) -> str:
    aspect, fps = float(board["aspect"]), int(board["fps"])
    totals = cumulative_seconds([float(c["duration_s"]) for c in board["cuts"]])
    body, y, prev_cut = [], HEADER_H, None
    for cut, total in zip(board["cuts"], totals):
        row, h = _row(cut, y, aspect, fps, total, show_cut=cut["cut"] != prev_cut)
        body.append(row)
        y += h
        prev_cut = cut["cut"]
    height = y
    xs, grid = 0.0, []
    for name, w in COLUMNS:
        grid.append(f"<line x1='{xs:.1f}' y1='0' x2='{xs:.1f}' y2='{height}' stroke='{INK}' stroke-width='1'/>")
        grid.append(_text_block(xs + PADDING, HEADER_H - 14, [name], 14))
        xs += w
    header = (
        f"<rect width='{PAGE_WIDTH}' height='{height}' fill='{PAPER}'/>"
        + _text_block(PADDING, 24, [f"絵コンテ  {board['title']}"], 18)
        + _text_block(PAGE_WIDTH - 330, 24, [f"画角 {aspect}:1   {fps} fps   合計 {time_label(totals[-1], fps)}"], 13)
        + f"<line x1='0' y1='{HEADER_H}' x2='{PAGE_WIDTH}' y2='{HEADER_H}' stroke='{INK}' stroke-width='1.5'/>"
        + f"<line x1='0' y1='32' x2='{PAGE_WIDTH}' y2='32' stroke='{INK}' stroke-width='0.5'/>"
    )
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{PAGE_WIDTH}' height='{height}' viewBox='0 0 {PAGE_WIDTH} {height}'>"
        + header + "".join(grid) + "".join(body)
        + f"<rect width='{PAGE_WIDTH}' height='{height}' fill='none' stroke='{INK}' stroke-width='1.5'/></svg>"
    )


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    board = load_board(sys.argv[1])
    Path(sys.argv[2]).write_text(render_svg(board), encoding="utf-8")
    print(f"wrote {sys.argv[2]}: {len(board['cuts'])} rows, total {time_label(cumulative_seconds([c['duration_s'] for c in board['cuts']])[-1], board['fps'])}")


if __name__ == "__main__":
    main()
