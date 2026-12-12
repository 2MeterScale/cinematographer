---
name: cinematographer-acting
description: "Use when a figure in a Blender previs must move like a person: retargeting CMU mocap BVH onto the Rain (CloudRig) rig, adding hair and cloth lag with spring chains, checking turn timing and ground contact, or fetching a rigged character and mocap clips. 芝居: モーキャプの流用、髪と布の遅れ、振り返りの時刻。"
license: MIT
compatibility: "Blender 4.1+ for the bpy scripts; Python 3 with NumPy for the math; install the sibling skill cinematographer-camera in the same parent folder"
metadata:
  family: cinematographer
---

# 芝居: 人物の動き

> 同梱: `scripts/blender_mocap.py`、`scripts/retarget_math.py`（numpy のみ）、`scripts/spring_chain.py`（numpy のみ）、`scripts/blender_hair.py`、`scripts/fetch_assets.sh`、`references/assets.md`（素材の URL とライセンス）、`tests/`。`blender_mocap.py` は `cinematographer-camera` の `shot_spec.py` を読む（同じ `skills/` の下に置くこと）。素材そのものは同梱しない。

| | |
|---|---|
| 決めること | 体の動き（どのモーキャプのどの区間か）、髪と布の遅れ、目線 |
| 受け取るもの | 承認済みの絵コンテ（芝居の欄と秒数）、`camera` ブロック |
| 渡すもの | `shots/<name>.json` の `subject.motion`、Rain に焼いた動き、`BUILD` の数値 |
| 完了の条件 | 数値が絵コンテと合う（最初と最後の向き、接地、振り返りの区間）。最初・中央・最後のフレームで姿勢が読める |
| ユーザーの承認 | なし |

白模型の人物は、動きの正しさがそのまま生成に写る。体はモーキャプ、髪と布はばねで付ける。
**背景:** Blender のシーンとアニメーションの一般の手順（別のスキルがあれば先に読む）。

## 手順
- **体。** `subject.motion` に CMU の BVH（`references/assets.md`、利用自由）と使う区間を書く。`blender_mocap.py` が Rain の FK
  （腰、背骨 3、首、頭、鎖骨、上腕、前腕、腿、脛、足）へ世界回転を写す。区間の外は端を保持し、腰に 4 mm の揺れと胸に 0.8° の呼吸を足す。
  `head_pitch_deg` で俯きを戻す。
- **髪・布。** `blender_hair.py` がポニーテール 4 節、前髪 2 節、スカーフ 3 節にばね（`spring_chain.py`）を焼く。頭から 2〜3 コマ遅れる。
- **数値で確かめる。** `BUILD` の `first/last.nose_dir`、`ground_offset_m`、`clip_window_frames`、髪の `max_deflection_deg`。

## よくある失敗
- 書き込み順は Rain の階層ではなく元骨格の階層で決める。Rain の FK は補助ボーンにぶら下がるので、腰より先に腿を書くと 20° ずれる。
- レスト姿勢の向き合わせ（最小回転）は向きが 45° 以内のボーンだけ。腰や足に使うとねじれが任意に決まり、膝が横を向く。
- 手とつま先は写さない（CMU の手ボーンは指へ向く。FK-Toe はコンストレイントで上書きされて裏返る）。
- Rain の髪のレストは跳ねた形。ばねの目標を真下へ 70°（前髪 35°、スカーフ 25°）倒してから追従させる。
- Rain の目のターゲットは骨盤に親付けされている。振り返ると白目になるので `parent_eye_target_to_head` で頭へ。
- `hide_viewport=True` の元スケルトンはバックグラウンドで評価されない。`hide_render` だけにし、焼いた後に削除する。
- IK→FK の切り替え直後のフレーム 1 はドライバが追いつかない。フレーム 1 は二度書く。Euler で焼かず四元数にする。
- 球や円錐で人物の代役を作る。既製のリグ（`references/assets.md`）を読み込む。
