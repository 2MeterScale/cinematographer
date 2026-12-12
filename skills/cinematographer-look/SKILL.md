---
name: cinematographer-look
description: "Use when deciding what a generated shot should look like: the single reference image (clothes, hair, build, place), the Look paragraph, turning a style's numbers into photographic phenomena, or when output looks like a game or an advert (teal and orange, flare, rim light, bloom). ルック: 基準画一枚と見た目の段落を決める。生成がゲームや広告に見える時。"
license: MIT
metadata:
  family: cinematographer
---

# ルック: 基準画と見た目の言葉

> 同梱: `references/baseline.md`（スキルなしの試行で起きた見た目の失敗）。様式の数値は `cinematographer-direction` の `cinematographer-direction` の `references/nolan.md`。

| | |
|---|---|
| 決めること | 人物の服・髪・体格、場所の質感、光、色、粒子 |
| 受け取るもの | 白模型の代表フレーム（全身が見える所）、演出が選んだ様式の数値 |
| 渡すもの | 基準画一枚（`shots/<name>.ref.png`、プロンプトの @Image 1）と、見た目を書いた一段落（プロンプトの Look:） |
| 完了の条件 | ユーザーが基準画を承認し、Look の段落が数値と現象だけで書かれている |
| ユーザーの承認 | **必須。** 動画に課金する前にこの一枚を見せる。画像の生成でクレジットを使うなら、枚数と額（`generate_image` の説明で確かめる）を先に示す |

## 手順
1. 白模型の代表フレーム（干潟では振り返りの直前）を画像モデル（`generate_image`、nano-banana-pro、無料プランでも使える）に
   参照として入れ、同じ構図・同じカメラのまま実写（干潟では「実写の曇天の干潟」）に描き直す。2〜3 案を出す。
2. ユーザーが一枚選ぶ。人物の服装、髪型、体格はここで一度だけ決まる。
3. 選ばれた画を見て、固定する特徴を 2〜3 個選ぶ（例: dark ponytail、knitted scarf）。`cinematographer-prompt` が区間ごとに繰り返す。
4. 下の表で様式の数値を言葉に直し、Look の段落を書く。

## 規則
- 一人の人物・一つの場所を定義する画像は一枚にする。二枚あると、どちらが正か曖昧になる。
- 「cinematic」「Nolan style」「epic」は書かない（広告的な画に寄る）。数値と現象で書く。
- 見た目は肯定で書く（natural muted colours of wet grey sand）。「no lens flare, no teal」のような否定は効きが悪い。

## 様式を言葉にする（ノーランの数値 → プロンプト）
| 数値 | 書き方 |
|---|---|
| IMAX 1.43:1、50 mm、球面 | photographed on large-format film with a 50mm spherical lens, natural perspective |
| T2.8、ピントは目 | shallow depth of field, focus held on her face, background softly out of focus |
| 曇天の一灯、2:1 | soft flat overcast daylight from the whole sky, gentle shadowless modelling |
| 焼き補正だけ、ティール＆オレンジなし | natural muted colours of wet grey sand and pale sky, true skin tones |
| 細かい粒子、控えめなハレーション | fine film grain, highlights roll off softly |
| 手持ちのゆっくりした押し込み | slow steady handheld push-in, no cuts |

この表は曇天の干潟の例である。別の時刻や天気（夜、雨、室内）では、同じ欄を、その場面で実際に起きる現象で書き直す:
何が光源か、どこが濡れているか、何が霞むか。演出の四行目に書かれた条件から外れない。

数値の出典は `cinematographer-direction` の `references/nolan.md`。スキルなしで起きた見た目の失敗（暖色のリムライト、曇天の太陽キー、
分割トーン、ブルームと LUT）は `references/baseline.md`。
