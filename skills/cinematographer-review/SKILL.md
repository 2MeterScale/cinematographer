---
name: cinematographer-review
description: "Use when a generated or rendered take must be judged before delivery: contact sheet against the gray-box, identity, horizon and camera path, timing within one frame, stiffness, leftover clay look, style and framing, and deciding which department to return to and what single thing to change. 検査: テイクの合否と、戻る部門、変える一点。"
license: MIT
compatibility: "Python 3 with Pillow for the contact sheet; run from the skill folder"
metadata:
  family: cinematographer
---

# 検査: 白模型と並べて見る

> 同梱: `scripts/contact_sheet.py`（連番の一覧画。Pillow が要る）。

| | |
|---|---|
| 決めること | このテイクを通すか、通さないならどの要素に戻って何を一つ変えるか |
| 受け取るもの | 白模型の連番、生成したテイク、絵コンテ、基準画 |
| 渡すもの | 白模型と生成を並べた一覧画、項目ごとの合否、戻る要素と変える一点 |
| 完了の条件 | 下の項目がすべて合格、または戻る要素と変える一点が決まっている |
| ユーザーの承認 | なし |

生成をそのまま納品しない。動いたことは検査ではない。

## 手順
1. 生成したテイクを連番 PNG に書き出す。白模型と生成のそれぞれに `python3 scripts/contact_sheet.py <png_dir> <out.png> --every 12` を掛け、二枚の一覧画を同じ位置のコマどうしで見比べる。
2. 一覧画を見て、下の項目を一つずつ判定する。
3. 不合格があれば、表の「戻る要素」を左から順に試す。一度に変えるのは一つだけ。次のテイクは `cinematographer-generation` の予算の中で出す。

## 見る項目
| 項目 | 合格 | 不合格のとき戻る要素 |
|---|---|---|
| 人物の同一性 | 顔、髪、服が全区間で同じ | まず `cinematographer-look`（基準画を一枚に絞る）。一枚なのに変わるなら `cinematographer-prompt`（特徴を区間ごとに繰り返す） |
| 地平線とカメラの軌跡 | 白模型と同じ位置、同じ動き | まず `cinematographer-prompt`（Preserve の一文があるか）。あるのにずれるなら `cinematographer-generation`（参照モード） |
| 動きのタイミング | 白模型とのずれが 1 コマ（42 ms）以内 | `cinematographer-generation`（edit モード）。直らなければ `cinematographer-sound` でキューをずらす |
| 動きの質 | 硬くない、勝手な芝居がない | `cinematographer-generation`（参照モードを切り替える）。白模型の時点で不自然なら `cinematographer-acting` |
| 白模型の名残 | 灰色の面や粘土の質感が残っていない | `cinematographer-prompt`（基準画の役割、Only change its look） |
| 様式 | リムライト、ティール＆オレンジ、フレア、ブルームがない | `cinematographer-look`（数値と現象の言葉に直す） |
| 構図 | 主題が 1.43:1 の枠の中 | `cinematographer-camera` |

用語: Preserve の一文 = プロンプトに入れる「地平線とカメラの軌跡を保つ」文（`cinematographer-prompt`）。edit / 参照モード = 白模型動画の渡し方（`cinematographer-generation` の表）。Only change its look = 基準画の見た目だけを変える指示（同 `cinematographer-prompt`）。

タイミングを測る道具はまだ同梱していない。必要になった時に作る。ずれていればキューをずらす。
方法は、白模型と生成のフレーム差分（動きの量）の曲線の相互相関。それまでは一覧画の同じコマを見比べる。

## 直し方の報告
- 動きが参照に忠実すぎて硬い / 逆に勝手に芝居を作る → 参照モード（edit / 参照のみ）を切り替える。一度に一つだけ変える。
- 人物の顔や服が途中で変わる → 基準画を一枚に絞り、特徴を区間ごとに繰り返す。「no face drift」は効くという報告がある。
- 白模型の灰色が見た目に残る → 基準画の役割を明記し、edit の「Only change its look」を入れる。

コミュニティの報告である。自分で確かめたら「確認済み」と書き足す。
