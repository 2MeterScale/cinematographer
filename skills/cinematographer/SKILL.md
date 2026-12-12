---
name: cinematographer
description: "Use when asked to make a short cinematic shot or film clip from code, to turn a Blender white-model (gray-box, clay, previs, blockout) into finished footage with a video model such as Seedance through Runway, to imitate a director's or cinematographer's style (Nolan, van Hoytema, IMAX, 65mm), or when a generated or rendered shot looks like a game or an advert (teal and orange, lens flare, rim light, bloom, a face that drifts). Entry point: order and cross-department rules. 映画のような短いショット、ワンカット、白模型（ホワイトモデル、プレビズ）から実写風の映像、ノーラン風、IMAX 風、生成映像がゲームや広告に見える時の入口。"
license: MIT
compatibility: "Needs paid Runway credits (Seedance video; image generation for look frames); Blender 4.1+ with a GPU (Metal or CUDA); Python 3 with NumPy and Pillow; ffmpeg for finishing."
metadata:
  family: cinematographer
---

# Cinematographer

## Overview

一本のショットを三つの層に分けて撮る。
- **Blender = 白模型。** 何がどこにあり、いつ・どう動き、カメラがどう動くか。形、芝居、カメラ、尺だけを作る。光と質感は作らない。
- **動画モデル（Seedance、Runway MCP 経由）= 見た目。** 白模型の動画を参照に、光、質感、人物、空気を作る。
- **コード = 後処理と音。** 1.43:1 への切り出し、同期の確認、実録音の音、結合。

ショットを作る仕事は一つではない。映画の現場と同じく部門に分ける。部門ごとに独立したスキルが一つあり、
決めること、受け取るもの、渡すもの、完了の条件、手順、失敗が書いてある。その部門に来たらそのスキルを開き、
渡すものを書き出してから次へ進む。部門のスキルは単独でも使える。

**外部のスキル（同梱しない）:** 音は実録音のみを使う手順と、音を聞いて確かめる解析の道具。
Blender は Blender の一般の手順（シーン、アニメーション）。生成は、使う経路の `generate_video` の説明（モデル表、費用、制約）を毎回読む。

## 用語（ここで一度だけ定義する）

- **ショット:** 途切れない一本の映像。尺は数秒。**カット:** ショットの中の画面の切り替わりの単位。
- **白模型（ホワイトモデル、gray-box、プレビズ）:** 形、芝居、カメラ、尺だけを持つ灰色の動画。光、色、質感は持たない。
- **基準画:** 白模型の一フレームを実写の一枚に描き直した画。人物の服、髪、場所を固定する。動画モデルに渡す。
- **Look の段落:** 見た目（光、質感、色、粒子）を現象の言葉で書いた一段落。プロンプトにそのまま置く。
- **テイク:** 一回の生成で出た一本の動画。**キュー:** 音を置く時刻と種類の一行。
- **ショット JSON（`shot.json`）:** 一ショットのカメラ、被写体、描画設定、生成設定を一つに書く仕様。雛形は `cinematographer-camera` の `templates/shot.json`。
- **Rain:** Blender Studio が CC BY で公開している人物のリグ（骨組み）。芝居の部門が使う。**BUILD:** `blender_build.py` が最後に出す数値の報告の行。
- **部門:** 下の表の一行ごとの仕事。部門ごとに一つのスキルがある。**承認:** 人（依頼主）に見せて、了解の返事をもらうこと。

道具ごとの読み替え（サブエージェント、並列、入れ方）は `references/harnesses.md`。

## When to Use

- 「ノーラン風」「IMAX っぽく」「映画のワンショット」「5 秒の映像」を頼まれた
- Blender の白模型やプレビズを実写のような映像にしたい
- 生成した画や描いた画がゲームや広告に見える、人物の顔や服が途中で変わる

使わない: UI のモーショングラフィックス、ゲームのリアルタイム描画、既存の実写映像の部分修正だけの仕事（編集 API を直接使う）。

## 部門のスキル

| # | 部門 | 決めること | 渡すもの | 承認 | スキル |
|---|---|---|---|---|---|
| 1 | 演出 | 出来事、始めと終わりの状態、尺、様式 | 四行の演出メモ | | `cinematographer-direction` |
| 2 | 絵コンテ | カット、構図、芝居、カメラワーク、音、秒数 | `boards/<name>.svg` | **ユーザー** | `cinematographer-storyboard` |
| 3 | 撮影 | フォーマット、レンズ、絞り、距離とピント、動き | shot.json の `camera` と計算値 | | `cinematographer-camera` |
| 4 | 芝居 | 体の動き、髪と布の遅れ、目線 | リグに焼いた動きと数値 | | `cinematographer-acting` |
| 5 | 美術・白模型 | 場面の形、灰色の値、描画の設定 | 白模型の mp4 | | `cinematographer-graybox` |
| 6 | ルック | 人物の服と髪、質感、光、色、粒子 | 基準画一枚と Look の段落 | **ユーザー** | `cinematographer-look` |
| 7 | プロンプト | 参照の役割、タイムライン、一貫性 | `shots/<name>.prompt.txt` | | `cinematographer-prompt` |
| 8 | 生成・制作進行 | モード、解像度、テイクの数、予算 | テイクの mp4 と設定の JSON | **ユーザー（毎回）** | `cinematographer-generation` |
| 9 | 検査 | テイクを通すか、どの部門に戻るか | 一覧画、合否、戻る部門と変える一点 | | `cinematographer-review` |
| 10 | 音 | キュー、音の種類、レベル | `out/cues.json` と soundtrack | | `cinematographer-sound` |
| 11 | 編集・仕上げ | 切り出し、コマ数、結合、クレジット | 完成した mp4 | | `cinematographer-finishing` |

スキルは同じ `skills/` フォルダの下に並べて入れる。一部のスクリプト（`blender_build.py`、`blender_mocap.py`）は隣のスキルの `scripts/` を読む。

## 順番

1. 1 → 2 → 3 → 4 → 5 はこの順。ここまで課金はない。
2. 6 は 5 の代表フレームができたら始める。7 は 2 と 6 から書く。
3. 8 は 5、6、7 がそろい、ユーザーが本数・解像度・費用を承認してから。生成のたびに 9 を通す。
4. 9 の不合格は部門の名前で戻す。そのスキルを開き、一つだけ変えて、次のテイクを出す。
5. 10 は 9 でタイミングを確かめてからキューを確定する。11 が最後。

## どの部門にも掛かる規則

- **絵コンテが先。** ユーザーが SVG を承認するまで、何も組まない、描かない、生成しない。
- **描画は GPU。** 白模型は GPU で描く（Workbench が速い）。CPU では描かない。（同梱の `blender_build.py` は今 Cycles + HDRI の経路。Workbench の白模型モードは `cinematographer-graybox` の指示どおりに足す。）
- **課金は毎回承認。** 生成の前に「何本、どの解像度、合計いくら」を示す。承認された予算を超えるときはもう一度聞く。
- **白模型に見た目を作らない。** 色、質感、ライトは基準画と言葉が決める。
- **数値は出してから書く。** 被写界深度は `camera.py`、動きは `BUILD` の数値、タイミングは計測。
- **音は実録音。** 生成の音もコードで合成した音も使わない。

## こうなったら、その部門に戻る

| 見えたこと | 戻る部門 |
|---|---|
| 絵コンテなしで shot.json や Blender を触っている | 絵コンテ |
| 「映画っぽく」のまま進んでいる | 演出 |
| 被写界深度やカメラの距離を勘で書いた | 撮影 |
| 球や円錐の代役、手付けの振り返り | 芝居 |
| 白模型に色、質感、ライト、霞を付けた。画面にグリッドや文字がある | 美術・白模型 |
| 「cinematic」「Nolan style」と書いた。人物の参照画像が何枚もある | ルック |
| 参照を言葉で言い直した。「no lens flare, no teal」と否定を並べた | プロンプト |
| 最初から 1080p。同じ依頼を何度も送る。費用を示さずに送る | 生成・制作進行 |
| 生成をそのまま納品する | 検査 |
| 生成の音を使う | 音 |

## Quick reference

| 項目 | 既定値 | 根拠 | 部門 |
|---|---|---|---|
| 生成モデル | seedance-2.5、edit、480p で下書き → 1080p | Runway MCP の説明 | 生成 |
| 費用（6 秒） | 480p 180 / 720p 270 / 1080p 612 クレジット | Runway MCP の説明（2026-11 時点。毎回確かめる） | 生成 |
| 白模型 | Workbench（GPU）、1440×1080、24 fps、灰色 3 段 | Seedance 白模型ガイド | 美術・白模型 |
| 仕上げの比率 | IMAX 1.43:1（4:3 から中央切り出し） | SMPTE ST 417 | 撮影、編集 |
| 焦点距離 | 50 mm（広）、80 mm（寄り） | Kodak | 撮影 |
| 絞り | T2.8 | テネット、インセプション | 撮影 |
| 光 | 大きな柔らかい光を一つ（言葉で指定） | ホイテマ | ルック |
| 音 | 実録音、静かな屋外は −20 LUFS、音楽なし | 実録音の手順 | 音 |
