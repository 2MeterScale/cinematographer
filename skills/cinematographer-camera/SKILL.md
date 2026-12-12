---
name: cinematographer-camera
description: "Use when choosing or checking camera numbers for a shot: format and aspect (IMAX 1.43:1), focal length, T-stop, focus distance, depth of field, start and end camera positions, handheld, or when a shot spec JSON must be written and validated. 撮影: 画角、焦点距離、絞り、被写界深度、ショット JSON。"
license: MIT
compatibility: "Python 3 with NumPy; run scripts from the skill folder"
metadata:
  family: cinematographer
---

# 撮影: カメラの数値

> 同梱: `scripts/camera.py`（画角・過焦点・被写界深度、CLI あり）、`scripts/shot_spec.py`（ショット JSON の読み込みと検証）、`templates/shot.json`、`tests/`。コマンドはこのスキルのフォルダで実行する。全体の順番と規則は `cinematographer`。

| | |
|---|---|
| 決めること | フォーマット（センサーと比率）、焦点距離、絞り、カメラの距離とピント、動きの始点と終点、セーフフレーム |
| 受け取るもの | 承認済みの絵コンテ、演出が選んだ様式の数値 |
| 渡すもの | `shots/<name>.json` の `camera` ブロック（sensor, focal_mm, f_number, focus_target, shutter_angle_deg, start, end, handheld）と `camera.py` の出力 |
| 完了の条件 | 被写界深度が計算値で書かれ、主題が全区間で 1.43:1 の枠の中にあり、始点と終点が絵コンテのカメラワークと一致する |
| ユーザーの承認 | なし |

## 手順
1. `python3 scripts/camera.py <sensor> <focal_mm> <f_number> <focus_m>`（例: `imax_1570 50 2.8 6`）で画角と被写界深度を出す。
   例の結果は水平画角 70.3°、合焦 4.35〜9.68 m。この数値を見てからカメラの距離とピントを決める。
2. 絵コンテのカメラワーク（T.U.、PAN、FIX、Follow）を `start` と `end` の位置に直す。手持ちは `handheld`。
   `duration_s` には絵コンテの秒数の累計をそのまま書く。
3. 白模型は 4:3（1440×1080）で描き、仕上げで中央の 1.43:1 を切り出す。主題は全区間でその枠（上下 37 px ずつ内側）に置く。

## 既定値
| 項目 | 既定値 | 根拠 |
|---|---|---|
| 仕上げの比率 | IMAX 1.43:1（4:3 から中央切り出し） | SMPTE ST 417 |
| 焦点距離 | 50 mm（広）、80 mm（寄り） | Kodak |
| 絞り | T2.8 | テネット、インセプション |
| コマ数とシャッター | 24 fps、180° | 業界標準 |
| レンズ | 球面（アナモルフィックは使わない） | テネット、ダンケルク |

残りの数値と出典は `cinematographer-direction` の `references/nolan.md`。

## よくある失敗
- 被写界深度を勘で書く。スキルなしの試行は「約 5.6 m から約 50 m」と書いたが、計算では 6.1〜27 m だった（`cinematographer-look` の `references/baseline.md`）。
- 2.20:1 を選ぶ。既定は IMAX 1.43:1。帯で見せるなら帯の中に主題を収める。
- 1.43:1 のまま生成に送る。受け付けるかは未確認。4:3 で作って後で切る（確かめたら `cinematographer-generation` を直す）。
