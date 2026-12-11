---
name: cinematographer-finishing
description: Use when delivering a shot: cropping 4:3 to 1.43:1, fixing frame rate, muxing the soundtrack, assembling PNG sequences to mp4, and updating credits, with checks on ratio, fps, length and A/V sync.
---

# 編集・仕上げ: 切り出して結合する

> 同梱: `scripts/assemble.py`（PNG の連番 + 音 → mp4、ffmpeg が要る）、`tests/`。

| | |
|---|---|
| 決めること | 切り出しの枠、コマ数、音との結合、クレジット |
| 受け取るもの | 検査を通ったテイク、`out/audio/soundtrack.wav` |
| 渡すもの | 完成した mp4（`out/film_<版>_sound.mp4`）とクレジット |
| 完了の条件 | 比率が 1.43:1、24 fps、尺が絵コンテと一致し、音とのずれが 1 コマ以内 |
| ユーザーの承認 | なし |

## 手順
1. 4:3 から 1.43:1 を中央で切り出し、24 fps にそろえる（1440×1080 なら 1440×1006 になる）:
   `ffmpeg -i <take>.mp4 -vf "crop=iw:trunc(iw/1.43/2)*2,fps=24" -an -c:v libx264 -crf 16 -pix_fmt yuv420p out/film.mp4`
2. 手順 1 の mp4 に、real-sound の `mux.mjs` で音を載せる。
   `python3 scripts/assemble.py <png_dir> out/film.mp4 --audio out/audio/soundtrack.wav` は PNG の連番をそのまま mp4 にする道具で、
   切り出しはしない。白模型の確認用の動画などに使う。
3. クレジットを更新する: Rain（CC BY）、CMU のモーキャプ、Freesound の録音、生成モデルの表記。

## 未確定
- 仕上げで粒子を足すか。最初の生成を見てから決める（足さないで済むなら足さない）。
