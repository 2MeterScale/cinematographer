---
name: cinematographer-direction
description: "Use when a short cinematic shot or film clip is requested and the event, start and end state, duration and style are not yet fixed, when a request says only 'cinematic' or 'Nolan style', or when a director's or cinematographer's look has to be turned into numbers before storyboarding. 演出: 「映画っぽく」「ノーラン風」を、出来事と数値に直す。"
license: MIT
metadata:
  family: cinematographer
---

# 演出: このショットで何が起きるか

> 同梱: `references/nolan.md`（様式の数値と出典）、`references/craft.md`（様式を問わない手法）。全体の順番と規則は `cinematographer`。

| | |
|---|---|
| 決めること | 一本のショットの出来事、始めと終わりの状態、尺とカットの数、様式 |
| 受け取るもの | ユーザーの依頼、参考にする作品や監督の名前 |
| 渡すもの | 四行: 出来事（一文）／始めの状態 → 終わりの状態／尺とカット数／様式と、その様式で動かさない数値 |
| 完了の条件 | 出来事が一文で言え、絵コンテの行に割れる。様式が形容詞ではなく数値で書かれている |
| ユーザーの承認 | なし |

## 手順
1. 依頼を「誰が、どこで、何をして、どう変わるか」の一文にする。
   例:「曇天の干潟に一人で立つ女性が、ゆっくり近づくカメラの前で振り返る」。
2. 始めと終わりの状態を書く（背中 → 正面、遠い → 近い）。変化がないショットは絵コンテの行に割れない。
3. 尺とカット数を決める。ユーザーが尺を言ったらそれに従う（干潟のショットは 1 カット 6 秒だった）。尺は生成の費用に比例する（`cinematographer-generation` の表）。
4. 様式を選び、動かさない数値を書き出す。既定はノーラン（`references/nolan.md`: IMAX 1.43:1、50 mm、T2.8、
   曇天の一灯、焼き補正だけ）。原則はホイテマの「美しさではなく現実」。
   既定と違う条件（夜、雨、室内）なら、時刻、天気、光源をここに書く。`cinematographer-look` がそれを現象の言葉に直す。
5. カメラが動くなら理由を一つ書く（押し込みは感情の高まり、手持ちの揺れは現場感）。様式を問わない手法は `references/craft.md`。

## よくある失敗
- 「映画っぽく」「エモく」のまま絵コンテに進む。出来事と変化の一文に直してから進む。
- 様式を名前で持ち回る（「ノーラン風」）。後の要素が使えるのは数値だけ。
