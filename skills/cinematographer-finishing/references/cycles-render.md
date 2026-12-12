# 最終画を Blender Cycles で描いていた頃の記録（2026-11-08〜09、第 1・2 版）

2026-11-09 に方針を変更した。Blender は白模型（形・芝居・カメラ・尺）だけを作り、見た目は Seedance（Runway 経由）が作る。
この文書は旧 SKILL.md の写しで、Cycles で最終画を描き直すとき（Runway が使えない、完全にコードだけで作る）にだけ読む。
スクリプト（develop.py、film_look.py、blender_build.py の Cycles 経路）はそのまま動く。

# Cinematographer

## Overview

コードだけで一本のショットを「撮る」。場面は Blender を Python から組み、実在のカメラの数値（センサー、焦点距離、
T 値、ピント、シャッター角）で撮り、線形 EXR を numpy で現像し、音は実録音の手順と聞いて確かめる道具で付ける。
原則はホイテマの一言、**「美しさではなく現実」**。光源は場面に一つ、グレードは焼き補正だけ、レンズは球面。

**外部のスキル（同梱しない）:** 音は実録音のみを使う手順があれば先に読む。聞いて確かめる音の道具があればそれを使う。
**背景:** Blender の API は、一般の手順（シーン、レンダリング）の別スキルがあれば先に読む（5.x の変更点）。

## When to Use

- 「ノーラン風」「IMAX っぽく」「映画のワンショット」「5 秒の映像」を頼まれた
- 描いた画がゲームや広告に見える（ティール＆オレンジ、フレア、逆光の縁取り、ブルーム、ビネット）
- 被写界深度やピントの数値を聞かれた、センサーと焦点距離から画角を出したい

使わない: UI のモーショングラフィックス、ゲームのリアルタイム描画、既存映像の編集だけの仕事。

## The shape of a shot

一ショット一 JSON（`shots/<name>.json`）。カメラ、光、霞、被写体、描画設定を一つに書く。例: `templates/shot.json`。
素材は `bash scripts/fetch_assets.sh <project>` で `assets/` に入る（Rain リグは CC BY、クレジット必須）。

JSON の読み方（迷いやすい所）:
- `camera.f_number` には T 値をそのまま書く（T2.8 → 2.8）。Blender の絞りは F 値だが、被写界深度の差は無視できる。
- `subject.facing_deg: 0` は人物がカメラに背を向けた状態（カメラは −Y 側、人物は +Y を向く）。`turn.angle_deg` が正なら
  カメラ側へ振り返る。`BUILD` 出力の `last.nose_dir` の Y が負なら最後にカメラを見ている。
- `light.key_fill_ratio` は確認用の目標値。曇天の HDRI は何もしなくても 2:1 前後になる。色温度は HDRI の白が持っているので
  JSON にはない。色の寄せは現像の `DEFAULT_PRINT_GAINS`（RGB 利得）だけで行う。
- 現像の既定値（`develop.py` / `film_look.py`）: 露出 −0.35 段、利得 (0.97, 1.0, 1.04)、ハレーション 閾値 +4 段・半径 6 px・
  強さ 0.15、粒子 0.008（暗部で 2.5 倍）、霞 強さ 0.9・ガンマ 1.4。

0. **絵コンテを先に描く（SVG、必須）。** 何かを組む前に `templates/storyboard.json` を複製して `boards/<name>.json` を書き、
   `python3 scripts/storyboard.py boards/x.json boards/x.svg` で日本式の用紙（カット｜画面｜内容｜セリフ・音｜秒数）に組む。
   `picture` は SVG 断片で、地平線・人物のシルエット・目線・カメラワークの矢印だけを描く（T.U. は枠の中の枠、
   カメラの矢印は太く縁に、人物の矢印は細く脇に）。秒数は「秒+コマ」、累計がショットの尺と一致すること。
   書き方と記号は `cinematographer-storyboard`。絵コンテが承認されるまで shot.json もレンダーも作らない。
1. **数値を先に出す。** `python3 scripts/camera.py imax_1570 50 2.8 6` で画角、過焦点距離、合焦範囲を見てからピントと距離を決める。
2. **素材を拾う。** `cinematographer-acting` の `references/assets.md` の CC0 / CC BY 素材（曇天 HDRI、湿った砂、Rain リグ）。モデルを自作しない。時間は照明と質感に使う。
3. **場面を組んで一枚試す。** `blender -b --python scripts/blender_build.py -- shots/x.json renders/x --frame 60 --samples 32 --scale 50`
   出力の `BUILD {...}` を読む: GPU 名、被写体の向き（`nose_dir`）、無効なシェーダー接続があれば例外で止まる。
4. **現像して見る。** `python3 scripts/develop.py renders/x/frames renders/x/dev --grain 0` で粒子なしの画を見る。
   見方は画を見る手順（小さく縮める、グレースケールにして明暗の構造を見る、同じ場所の参照写真と並べる。止め絵だけで判じず、連番の一覧画も見る）。直すのは JSON と素材で、現像で誤魔化さない。
5. **本番。** `--render` で全フレーム。`render.time_budget_min` を超えるならサンプル数か解像度を下げる。
6. **音。** `out/cues.json` を JSON の時刻から書く（例: `templates/cues.json`。振り返りなら衣擦れ 2 点と足の重心移動 3 点）。
   実録音の手順で素材、設計、QA。静かな屋外の一本なら音楽なし、−20 LUFS を目標にする（広告の −14 ではない）。
   音の採点の道具（広告映像を基準にする物）は広告映像が基準なので「音楽がない」「−14 LUFS でない」を critical と言う。意図した静けさなら
   SOUND_BRIEF に理由を書いて受け入れる。見るべきは realness、クリック、エッジ、同期、足音と衣擦れの風に対する高さ。
7. **結合。** `python3 scripts/assemble.py renders/x/dev out/film.mp4 --audio out/audio/soundtrack.wav`

## Rules that the baseline broke（`cinematographer-look` の `references/baseline.md`）

| したくなること | 代わりにすること |
|---|---|
| 暖色のリムライトで人物を縁取る | 光源は HDRI 一つ。曇天ならランプはゼロ。分離は霞と明度差で作る |
| 曇天に「雲越しの太陽」を置く | 置かない。空の形がそのままキー:フィル比になる |
| 影を青緑、ハイライトを暖色に | `print_timing(gains)` は RGB 全体の利得しか受け付けない。色の対比は被写体と空の固有色で作る |
| ブルーム、ビネット、LUT、「Resolve で仕上げ」 | 現像は `film_look.py` の四段（焼き補正、ハレーション、特性曲線、粒子）だけ。全部数式で再現できる |
| 球や円錐で人物のプロキシを作る | `cinematographer-acting` の `references/assets.md` のリグを読み込む。T ポーズは `pose_arms_down` で立ち姿にする |
| 被写界深度を勘で書く | `camera.py` の数値を JSON に写す |
| 2.20:1 や 2.39:1 を選ぶ | 既定は IMAX 1.43:1。帯で見せるなら主題を帯の中に収める |

## What actually made the picture (this shot)

- 曇天に影はない。地面の質感は面の傾きの差でしか出ないので、近景 160 m を実際に起伏させた（砂紋 3 cm、うねり 7 cm）。
- 水たまりは「低い所を水位で平らに切り、底を暗く、粗さ 0.02」。鏡面が空を映して初めて干潟に見える。
- 遠景の平面は近景メッシュの下に隠れる。穴を開けるか下げる。見えない水たまりはたいていこれ。
- 霞は空にかけない。透明フィルム + 環境パスで空を分け、地物だけをミストで水平線の空色へ溶かす。
- ShaderNodeMix の float は入力 2/3・出力 0。接続の `is_valid` を必ず確かめる（`diagnostics()` が例外にする）。

## What made the motion (second pass of the same shot)

人物が動かない・髪が浮く、の原因は「オブジェクトを回しただけ」だった。直したのはリグを Python で直接動かす三段:
- **体はモーキャプを流用する。** `subject.motion` に CMU の BVH（`cinematographer-acting` の `references/assets.md`、利用自由）と使う区間を書く。
  `blender_mocap.py` が Rain の FK（腰、背骨 3、首、頭、鎖骨、上腕、前腕、腿、脛、足、つま先）へ世界回転を写す。
  レスト姿勢の差（CMU は脚 20° 開き、Rain は腕 27° 後ろ）はボーンごとに向きを合わせる最小回転で吸収する。
  区間の外はクリップの端を保持し、腰に 4 mm の揺れと胸に 0.8° の呼吸を足す（止まった人物は死ぬ）。
  手は写さない（CMU の手ボーンは指の子へ向くので手首が 90° 曲がる）。`head_pitch_deg` で俯きを戻す（俳優は床を見る）。
- **髪・布は後追いのばね。** `blender_hair.py` がポニーテール 4 節、前髪 2 節、スカーフ 3 節を根元から順に、
  剛体で付いていたときの先端位置を目標にしたばね（`spring_chain.py`、剛性 200 / 減衰 11 / 重力 1.2）で遅らせ、
  向きの差を回転として焼く。24 fps で頭から 2〜3 コマ遅れ、行き過ぎて戻る。
- **数値で確かめてから描く。** `BUILD` の `first/last.nose_dir`、`ground_offset_m`、`clip_window_frames`、髪の
  `max_deflection_deg`。足の接地は `DEF-Toe` の z の極小、振り返りの区間は腰の yaw の速度で測って `out/cues.json` に写す。

## Quick reference

| 項目 | 既定値 | 根拠 |
|---|---|---|
| センサー | IMAX 70.41 × 49.2 mm（1.43:1） | SMPTE ST 417 |
| 焦点距離 | 50 mm（広）、80 mm（寄り） | Kodak |
| 絞り | T2.8 | テネット、インセプション |
| シャッター | 180°、24 fps | 業界標準 |
| 光 | 大きな柔らかい光源を一つ、セットの外から | ホイテマ |
| 色 | 夜 3200K、昼 5600K。焼き補正は RGB 利得だけ | Kodak 5219 / 5207 |
| 階調 | 中間グレー 0.42、+5.8 段で 0.95、−5 段で 0.04 | 5219 データシート |
| GPU 時間 | 1920×1342、64 spp、OIDN で約 11〜14 秒/フレーム（M4） | 計測 |

数値の出典と残りは `cinematographer-direction` の `references/nolan.md`、様式を問わない手法は同じ `references/craft.md`。

## Common mistakes

- `hide_viewport=True` にした元スケルトンはバックグラウンドで評価されず、全フレーム同じポーズを写してしまう。`hide_render` だけにし、焼いた後に削除する。
- BVH のルートは `head_local` が原点なので「レスト時の腰の高さ」が 0 になる。区間の先頭フレームの腰を基準にする。
- IK→FK の切り替え直後にフレーム 1 を書くとドライバが追いつかずポーズが壊れる。フレーム 1 は二度書く。
- 書き込み順は Rain の階層ではなく元骨格の階層で決める。Rain の FK は「ヒンジ」などの補助ボーンにぶら下がり、腰より浅い深さに見えるので、腰より先に腿を書くと親が後から動いて 20° ずれる。
- レスト姿勢の向き合わせ（最小回転）は向きが 45° 以内のボーンだけ。腰（Rain は上向き、BVH は子へ向く）や足（下向き vs 前向き）に使うとねじれが任意に決まり、ジーンズが腰で潰れ、膝が横を向く。そこは回転の差分だけを写す。
- Rain の髪は造形上「跳ねた形」がレストなので、ばねの目標をそのまま使うと地面と平行のまま。目標の向きを真下へ 70°（前髪 35°、スカーフ 25°）倒してから追従させる。
- Rain の目のターゲット（TGT-Eyes）は既定で骨盤に親付けされている。体だけ振り返ると目は元の正面を見続け、白目になる。`eye_target_parents` を DEF-Head の枠に切り替える（`parent_eye_target_to_head`）。
- つま先（FK-Toe）は Armature コンストレイントで駆動されるので書いても上書きされ、裏返る。手と同じく写さない。
- Euler で毎フレーム焼くと ±180° の折り返しで 1 コマの間に一回転する。写すボーンは四元数にする（Rain のドライバは Euler を読まない）。

- Mitsuba 3 を Apple Silicon で GPU に使おうとする。CUDA 専用。Metal は Blender Cycles。
- ワールド全体にボリューム霞を置く。1 フレーム 3 分になる。ミストパスで現像時にかける。
- 現像の霞を空にもかける。雲が消えて灰色一色になる。
- 粒子を強くして「フィルムらしさ」を出す。IMAX の粒子は細かい。0.012 程度、暗部で強め。
- 画を見ずに全フレームを描く。必ず 1 フレームを 50% で描いて見てから。

## Files（分割後の置き場所。各スキルのフォルダ内）

```
cinematographer-storyboard/scripts/storyboard.py      絵コンテ JSON → SVG 用紙（秒+コマ、累計、1.43:1 の枠）
cinematographer-storyboard/templates/storyboard.json  絵コンテの雛形（欄、ショットサイズ、記号は SKILL.md）
cinematographer-acting/scripts/retarget_math.py       モーキャプ→Rain のボーン対応、向き合わせ、振り返り区間の検出（bpy 非依存）
cinematographer-acting/scripts/blender_mocap.py       CMU BVH を Rain の FK に焼き込む（レスト姿勢の差を補正、保持区間はムービングホールド）
cinematographer-acting/scripts/spring_chain.py        髪・布のばね後追い（numpy、テスト済み）
cinematographer-acting/scripts/blender_hair.py        ポニーテール・前髪・スカーフにばねを焼く
cinematographer-camera/scripts/camera.py              画角・許容錯乱円・過焦点・被写界深度（bpy 非依存、CLI あり）
cinematographer-camera/scripts/shot_spec.py           ショット JSON の読み込みと検証（GPU 以外を拒否、アスペクト比を検証）
cinematographer-graybox/scripts/blender_build.py      場面の構築と描画（HDRI、起伏する干潟、Rain リグ、振り返り、物理カメラ、手持ち）
cinematographer-finishing/scripts/develop.py          EXR → 空の合成 → 霞 → フィルム → PNG（並列）
cinematographer-finishing/scripts/film_look.py        焼き補正、ハレーション、特性曲線、粒子
cinematographer-finishing/scripts/assemble.py         連番 + 音 → mp4
各スキルの tests/                                      python3 -m pytest（各スキルのフォルダで）
cinematographer-direction/references/nolan.md, craft.md   数値と出典、様式を問わない手法
cinematographer-acting/references/assets.md           確認済みの素材 URL とライセンス
cinematographer-look/references/baseline.md           スキルなしの失敗の記録
cinematographer-camera/templates/shot.json            干潟のショットの JSON
cinematographer-sound/templates/cues.json             同じショットの音のキュー
cinematographer-acting/scripts/fetch_assets.sh        素材の取得
cinematographer-review/scripts/contact_sheet.py       連番の一覧画
```
