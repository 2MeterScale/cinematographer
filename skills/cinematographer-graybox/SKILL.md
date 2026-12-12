---
name: cinematographer-graybox
description: "Use when building the Blender gray-box (clay previs) of a shot that a video model will restyle: scene shapes, gray values, Workbench GPU rendering, 24 fps at the storyboard's length, and the first, middle and last check frames. 美術・白模型: 形、芝居、カメラ、尺だけの灰色の動画を Blender で作る時。"
license: MIT
compatibility: "Blender 4.1+ with a GPU; install the sibling skills cinematographer-camera and cinematographer-acting in the same parent folder"
metadata:
  family: cinematographer
---

# 美術・白模型: 場面の形と灰色の描画

> 同梱: `scripts/blender_build.py`（ショット JSON から Blender の場面を組み、Rain、モーキャプ、髪のばね、カメラを入れる参照実装。`cinematographer-camera` と `cinematographer-acting` のスクリプトを読む）。**描画の経路は Cycles + HDRI で、下の白模型（Workbench）モードはまだ実装されていない。** 白模型は、この手順どおりに Blender で組むか、このスクリプトに足す（足すもの: ショット JSON に `graybox` ブロック（解像度、灰色 3 段の値、セーフフレームの比率）、`--graybox` で Workbench を使い HDRI、質感、霞、Cycles の設定を通らず、人物の材質を白い粘土に差し替える）。

| | |
|---|---|
| 決めること | 場面の形（地面、地平線、遠景の物）、灰色の値、描画の設定 |
| 受け取るもの | 承認済みの絵コンテ、`camera` ブロック、焼き終えた芝居 |
| 渡すもの | 白模型の動画 `renders/<name>_gray/gray.mp4`（1440×1080、24 fps、絵コンテと同じ尺）と、最初・中央・最後の PNG |
| 完了の条件 | 三枚の PNG に余計な物がなく、人物が 1.43:1 の枠の中にあり、尺が絵コンテと一致する |
| ユーザーの承認 | なし |

白模型が持つのは形、芝居、カメラ、尺だけ。光と質感は作らない（`cinematographer-look` の基準画と言葉が決める）。
Seedance の白模型ガイドが勧めるのは「粗い」白模型（代役の形、軌跡、カメラ、ブロッキング、カットの間）である。

## 手順
1. `shots/<name>.json` に場面と `graybox` を書く。地面と遠景は形だけ残す（起伏、水たまりの形、杭の列、砂州）。
2. 人物は Rain + モーキャプ + ばねのまま、材質を白い粘土に差し替える。
3. **Workbench（GPU）で描く。CPU では描かない。** 最初・中央・最後のフレームを PNG で見てから全フレームを描く。
4. 枠は画に焼かない。書き出した PNG に後から 1.43:1 の枠を重ねて確かめる。

## 規則
- **色は「何か」の区別だけ。** 地面は中間灰、空は明るい一様な灰、人物は地面より明るい白。地平線は一本はっきり。
  影と陰影は形が読める程度（Workbench のスタジオ光）。質感・色温度・霞は付けない（付けると見た目として写る）。
- **画面に余計な物を出さない。** グリッド、軸、カメラ、軌跡、文字は画の中身として描かれる。描画結果だけを書き出す。
- **縦横比。** 4:3（1440×1080）で作り、1.43:1 は仕上げで中央から切り出す。
- **24 fps、絵コンテと同じ尺。** 音のキューは白模型のリグから測るので、尺とタイミングを生成でずらさないことが前提。
- **手足のある代役は硬くなりやすい。** 対策は二つ: (a) 動きそのものをモーキャプで正しく付けた人体（Rain + CMU）を
  白い粘土で描く、(b) 単純な形の代役にして、体の動きを区間ごとに言葉で書く。既定は (a)。下書きで (b) と比べる。

## よくある失敗
- 白模型に色、質感、ライトを付ける。付けない。HDRI、地面のテクスチャ、霞、現像は通らない。
- 影の濃いライトを当てる。影の形が見た目として写る。

## 出典
- 白模型（previz blockout）の手順: https://pixo.video/blog/seedance-previz-blockout
- Blender の白模型を Seedance の前段にする: https://www.besthub.dev/articles/how-to-use-blender-for-ai-video-previsualization-before-seedance-generation-adc9fec7c95c
- 灰色の描画は奥行きの参照として働く: https://invideo.io/faq/why-do-filmmakers-use-low-poly-blender-blockouts-as/
