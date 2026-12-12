---
name: cinematographer-storyboard
description: "Use when a shot needs a storyboard before anything is built, drawn or generated: splitting a shot into cuts with composition, acting, camera move, sound and seconds, and producing a Japanese-anime-style storyboard sheet (SVG) from JSON for approval. 絵コンテ（カット割り、構図、カメラワーク、秒数）を作って承認を取る時。"
license: MIT
compatibility: "Python 3 with NumPy (script uses the standard library only); run from the skill folder"
metadata:
  family: cinematographer
---

# 絵コンテ: 何を撮るかを固定する

> 同梱: `scripts/storyboard.py`（JSON → SVG 用紙、Python 標準ライブラリのみ）、`templates/storyboard.json`、`tests/`。全体の順番と規則は `cinematographer`。

| | |
|---|---|
| 決めること | カットの割り方、各カットの構図、芝居、カメラワーク、音、尺 |
| 受け取るもの | 演出の四行 |
| 渡すもの | `boards/<name>.json` と、それを組んだ `boards/<name>.svg` |
| 完了の条件 | 尺の累計がショットの尺と一致し、音の欄が埋まり（「無音」も書く）、ユーザーが SVG を見て承認した |
| ユーザーの承認 | **必須。** 承認されるまで何も組まない、描かない、生成しない |

絵コンテは「何を撮るか」をカメラ・芝居・音・尺の四つで固定する契約書で、ここが曖昧なまま作ると後の工程が全部ぶれる。
絵コンテの各行は、そのままプロンプトのタイムラインの一区間になる（`cinematographer-prompt`）。

## 手順
1. `templates/storyboard.json` を複製して `boards/<name>.json` を書く。カットごとに `picture`（SVG の断片、座標は
   0–100 × 0–(100/aspect)）を描く。地平線、人物のシルエット、目線、カメラワークの矢印だけでよい。線画、塗りは灰色 1 色。
2. `python3 scripts/storyboard.py boards/<name>.json boards/<name>.svg` で用紙に組む。SVG をそのまま見て、
   尺の累計が演出の尺と一致すること、音の欄が `cinematographer-sound` に渡せる書き方になっていることを確かめる。
3. ユーザーに SVG を見せる。承認されたら `cinematographer-camera` に進む。後の要素と食い違ったら、絵コンテを直してから進む。

## 用紙（日本のアニメ絵コンテ形式）
縦に 5 列、カットごとに 1 行以上。1 枚に 3〜5 カット。

| 列 | 書くこと |
|---|---|
| カット | C-1, C-2 … シーン番号があれば S1-C3。同じカット内で絵が変わるときは行を増やし、カット番号は書かない（A.C. = アクションカット） |
| 画面 | 画角どおりの枠（この skill の既定は IMAX 1.43:1）。構図、人物の向き、地平線の位置、カメラワークの矢印 |
| 内容 | 芝居（誰が何をどう）、ショットサイズ、カメラワークの開始・終了タイミング、レイアウト指示（手持ち、フォーカス）|
| セリフ・音 | セリフ、SE、環境音、音楽の入り・切り。「無音」も書く |
| 秒数 | カットの尺を「秒+コマ」（24 fps で 2+7 = 2 秒 7 コマ）。右端に累計 |

## ショットサイズ（内容欄に書く）
LS（ロング）/ FS（フル、全身）/ KS（ニー、膝上）/ WS（ウエスト）/ BS（バスト）/ UP・CU（アップ）/ 
BIG CU（目、口など）。変化するときは「FS→WS」。

## カメラワークの記号（画面欄に描く）
- **FIX**: 動かない。何も描かない、内容欄に FIX と書く。
- **PAN**: 開始枠と終了枠を描き、枠の外側に太い矢印。縦は「PAN DOWN/UP」。速いときは Q.PAN。
- **T.U. / T.B.**（トラックアップ・バック）: 枠の中に小さい枠（終了画角）を描き、四隅を矢印でつなぐ。
  寄るなら内側の枠が終点、引くなら外側が終点。ズームは「ZOOM」と区別して書く（レンズが動くだけ）。
- **Follow**: 動く人物にカメラが追従。人物の脇に移動方向の矢印、枠の外に「Follow」。
- **フレームイン / フレームアウト**: 人物が枠に入る・出る方向の矢印と IN / OUT。
- **カメラの矢印は太く枠の縁に、人物の矢印は細く人物の脇に**。混ざると読めない。
- トランジション: F.I. / F.O.（フェード）、W.I. / W.O.（白）、O.L.（オーバーラップ）、カットつなぎは何も書かない。
- タイミングは文字で補う:「カット頭から T.U.」「振り向き終わりで止める」。

## 参考
- 美術出版・グラフィック社の絵コンテ教本（T.U./T.B./PAN の開始・終了を文字で指定、寄り引きの範囲を枠と矢印で示す）: https://graphicsha.co.jp/wp/wp-content/uploads/2025/01/9784766140125.pdf
- 絵コンテ用紙の欄構成（カット・画面・秒数・音声・内容）の実例: https://jscp.or.jp/assets/img/JSCPcontest2023-storyboard_1_iPhone.pdf
- アニメ用語メモ（PAN, T.U./T.B., FIX, Follow, A.C., F.I./F.O., O.L.）: https://scrapbox.io/unuun/アニメ用語memo(アルファベット)
- Toon Boom「The language of storyboards: camera moves」: https://learn.toonboom.com/modules/the-language-of-storyboards/topic/camera-moves1
- 欧米式の矢印の約束（カメラは太く縁に、被写体は細く脇に。T.U. は枠の中の枠）: https://vpl.ca/guide/storyboarding-conventions , https://www.studiobinder.com/blog/storyboard-rules
