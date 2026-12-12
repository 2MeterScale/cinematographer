---
name: cinematographer-prompt
description: "Use when writing the text prompt for a reference-video generation (Seedance via Runway or similar): reference roles, one-sentence summary, gap-free timeline from the storyboard, Look paragraph, consistency line, and what to leave out. 参照動画からの生成プロンプトの書き方（参照の役割、タイムライン、否定を並べない）。"
license: MIT
metadata:
  family: cinematographer
---

# プロンプト: 生成に渡す文章

> 同梱: `templates/seedance_prompt.txt`（プロンプトの見本）。

| | |
|---|---|
| 決めること | 参照の役割、一文の要約、タイムライン、見た目、一貫性の一行 |
| 受け取るもの | 承認済みの絵コンテ（行と秒数）、承認済みの基準画、Look の段落と固定する特徴 |
| 渡すもの | `shots/<name>.prompt.txt`（見本: `templates/seedance_prompt.txt`） |
| 完了の条件 | タイムラインに隙間がなく合計が尺と一致し、絵コンテの行と一対一で、形容詞だけの様式語と見た目の否定がない |
| ユーザーの承認 | なし |

## 構造（Runway の Seedance 2.5 ガイド）。この順に書く
1. **参照の割り当て。** 各ファイルに番号と役割を一つずつ。
   「@Video 1 defines the camera move, the blocking and the timing. @Image 1 defines the woman, her clothes and the place.」
   edit では「範囲、A→B の変化、変えないもの」の三つを続ける:
   「Preserve the composition, camera position and performance timing of @Video 1. Only change its look:」
2. **一文の要約。** 被写体、場所、出来事、様式、カメラを一文に。
3. **タイムライン。** 隙間のない整数秒の区間（0–2 s, 2–3 s …）。絵コンテの一行が一区間。隙間は指示されない時間として扱われる。
4. **見た目。** `cinematographer-look` の Look の段落をそのまま置く。
5. **一貫性の一行。** 「Consistency: flat overcast light, the same woman and clothes, the same slow handheld push-in throughout.」
6. **否定は字幕と音だけ。** 「No subtitles. No music.」

## 規則
- 参照をプロンプトで言い直さない（別の物として描かれる）。`@Video 1`、`@Image 1` を名指しする。
- 人物の描写は承認済みの基準画から書く。固定する特徴は 2〜3 個にし、区間ごとに繰り返す（一度だけだと流れる）。
- 長さの上限: seedance-2.5 は 15,000 字、seedance-2 は 3,500 字。

## 出典
- Runway「Seedance 2.5 prompt guide」: https://runway.com/resources/seedance-2-5-prompt-guide
- ByteDance の六要素の式（解説）: https://blog.segmind.com/the-official-seedance-2-5-prompt-guide-bytedances-six-part-formula-explained-with-examples/
