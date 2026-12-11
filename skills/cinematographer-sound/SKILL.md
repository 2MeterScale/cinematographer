---
name: cinematographer-sound
description: Use when a finished or nearly finished shot needs its sound: placing cues from the gray-box rig, choosing real recordings (never generated or code-synthesized sound), levels and loudness, and checking sync with picture.
---

# 音: 実録音で付ける

> 同梱: `templates/cues.json`（キューの雛形）。音の録音と QA の手順は別のスキル（`real-sound` 相当）を使う。無ければ、実録音（CC0 / CC BY）だけを使い、聞いて確かめる（`earshot` 相当）。

| | |
|---|---|
| 決めること | キューのフレーム、音の種類、レベル、音楽の有無 |
| 受け取るもの | 絵コンテの音の欄、白模型のリグ、検査を通ったテイク |
| 渡すもの | `out/cues.json`、`out/audio/soundtrack.wav`、`CREDITS.md` |
| 完了の条件 | real-sound の QA に不合格がなく、キューが画と 1 コマ以内で合い、CC BY の表記がそろっている |
| ユーザーの承認 | なし |

**REQUIRED SUB-SKILL:** `real-sound`（実録音のみ。手順、ゲート、役割はそちら）。聞くのは `earshot`。

## 手順
1. キューは白模型のリグから測る: 腰の yaw の速度で振り返り、`DEF-Toe` の z の極小で接地。
2. `cinematographer-review` で生成のタイミングがずれていないことを確かめてから `out/cues.json` に使う。ずれていればキューをずらす。
   素材集めと下ごしらえは、白模型のキューで先に進めてよい。
3. あとは real-sound の手順。静かな屋外は音楽なし、−20 LUFS。
4. 完成したファイルを `earshot timeline` で聞き、同期を確かめる。

## 規則
- 生成の音は使わない（`generateAudio: false`）。コードで音を合成しない。
- Freesound の CC0 / CC BY は使ってよい。CC BY はクレジットが要る。
