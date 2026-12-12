---
name: cinematographer-generation
description: "Use when about to spend credits sending a gray-box video and reference image to a video model: choosing mode, resolution, number of takes and budget, getting approval for the cost, uploading, polling and recording each take with its settings. 生成・制作進行: 課金の前の承認、モード、解像度、テイクの記録。"
license: MIT
metadata:
  family: cinematographer
---

# 生成・制作進行: 送る、払う、記録する

| | |
|---|---|
| 決めること | 使うモデルと参照のモード、解像度、テイクの数、予算 |
| 受け取るもの | 白模型の mp4、承認済みの基準画、プロンプト |
| 渡すもの | テイクごとに `renders/<name>/gen/<take>.mp4` と、プロンプトと設定を書いた同じ名前の JSON |
| 完了の条件 | 承認された予算の中でテイクが保存され、どのテイクが何を一つ変えたものか記録から分かる |
| ユーザーの承認 | **毎回必須。** 「何本、どの解像度、合計何クレジット」を示して承認を得てから送る。超えるときはもう一度聞く |

経路（いまは Runway MCP）に固有のことは、このファイルだけに書く。経路を変えるときに直すのはここと `cinematographer` の早見表だけ。
調べた日: 2026-11-09。数値と制約は Runway MCP の `generate_video` の説明が正。毎回読み、ここと食い違ったら説明文に従ってここを直す。

## 使えるか（毎回最初に）
- `whoami` → `availableVideoModels` に `seedance-2.5`（または `seedance-2`）があること。
  確認の例（2026-11-09）: Free プランのワークスペースでは動画モデルが空で、画像モデル（nano-banana-pro 等）だけが使えた。
- 空なら `show_plans_and_credits`（`gatedCapability: "Generating video"`）を出して止まる。別モデルで回避しない。
- Runway の料金表で「Runway MCP」は Pro（月 35 ドル、2,250 クレジット）の特典に書かれている。Standard で MCP から動画を作れるかは未確認。
- 使えない間も、白模型（`cinematographer-graybox`）と基準画（`cinematographer-look`）までは進めてよい。

## どのモードで送るか
| 目的 | 送り方 | 尺・比率 |
|---|---|---|
| 白模型の動き・カメラ・尺を保って見た目だけ作る（既定） | `seedance-2.5` + `referenceVideo` + `referenceVideoMode: "edit"` + `referenceImages`（基準画） | 元動画に従う（尺は ±0.3 s 程度） |
| 白模型は緩い参考でよい、動きを作り直させたい | `seedance-2.5` + `referenceVideos`（モードなし）+ `duration` | 指定どおり |
| 最初と最後の画を固定したい（動きの参照なし） | `startFrame` + `endFrame`（Keyframe） | 指定どおり。参照画像・参照動画とは併用できない |

- Seedance では start/end フレームと参照画像・参照動画を同時に使えない。白模型を使うなら基準画は `referenceImages` で渡す。
- `generate_video` の出力はそのまま `referenceVideo` に使えない。再利用するなら `init_upload` で上げ直す。
- 生成の音は使わない: `generateAudio: false`。音は `cinematographer-sound`。

## 費用（seedance-2.5、クレジット/秒、出力 | 入力動画）
| 解像度 | 出力 | 入力 | 6 秒の一本 |
|---|---|---|---|
| 480p | 20 | 10 | 180 |
| 720p | 30 | 15 | 270 |
| 1080p | 68 | 34 | 612 |

- edit は出力 30 秒分を先に予約し、使わなかった分を返す（1080p なら 2,040 + 入力）。残高が予約額を下回ると送れない。
  `referenceVideo.durationSeconds` を必ず渡す（不明だと入力が 30 秒として課金される）。
- 残高が予約額に足りないときは、参照のみ（`referenceVideos`、モードなし、`duration: 6`）で送る。予約が要らない。
- 目安（6 秒のショット）: 480p の下書き 4 本（720）+ 1080p の本番 1 本（612）= 約 1,330 クレジット。
- `draft: true`（480p の下書き → `enhance_video_draft` で 1080p）は合計が直接 1080p より高い。何本か試して選ぶときだけ使う。
- 同じ依頼を 10 分以内に再送すると前の結果が返る。別テイクが欲しいときだけ `confirmRepeat: true`。

## 送り方
1. 白模型の mp4 と基準画を `init_upload` → curl → `complete_upload` で上げる。
2. `generate_video` に `model: "seedance-2.5"`、`referenceVideo`（`durationSeconds` を必ず付ける）、
   `referenceVideoMode: "edit"`、`referenceImages: [基準画]`、`generateAudio: false`、`resolution` を渡す。
3. 下書きは `resolution` を 480p にして送る（`draft: true` は使わない。使うのは上の「費用」に書いた場合だけ）。
   構図、動き、同一性が決まってから 1080p を一本。
4. `get_task` は 60〜120 秒おきに見る。結果を保存し、プロンプトと設定を JSON に残す。
5. 一本ごとに `cinematographer-review` で見る。次のテイクで変えるのは一つだけ。

## よくある失敗
- 最初から 1080p で出す。480p で確かめてから。
- うまくいかないので同じ依頼を何度も送る。原因を一つ決めて一つ変える。同じ依頼の再送は 10 分以内なら前の結果が返る。
- 動画モデルが使えないので別のモデルで回避する。止まってユーザーに聞く。

## 出典
- Runway Help「Creating with Seedance 2.5」: https://help.runwayml.com/hc/en-us/articles/53542207042323-Creating-with-Seedance-2-5
- 参照動画でカメラと動きを写す: https://dev.to/preecha/how-to-use-reference-video-in-seedance-20-copy-motion-and-camera-moves-4g36
