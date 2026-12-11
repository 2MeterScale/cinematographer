# cinematographer

A set of Claude skills for making a short cinematic shot from code. The shot is split into three layers, and the work is split into eleven departments, as on a film set.

- **Blender: the gray-box.** Shapes, acting, camera and length only. No light, no texture.
- **A video model (Seedance through Runway) for the look.** The gray-box video is the reference; the model adds light, texture, people and air.
- **Code for finishing and sound.** Crop to 1.43:1, check sync, add real recordings, mux.

Each department is a skill of its own, so you can use one alone (for example `cinematographer-camera` to compute depth of field) or run the whole chain from the entry skill `cinematographer`.

## Install

Copy (or symlink) every folder under `skills/` into your skills directory, side by side:

```
cp -R skills/* ~/.claude/skills/
```

Keep them in the same parent folder: `blender_build.py` and `blender_mocap.py` import scripts from the sibling skills `cinematographer-camera` and `cinematographer-acting`.

You need Python 3 with NumPy and Pillow, and ffmpeg for finishing. Blender 4.1+ is needed for the Blender scripts. Generation needs a video model; the skills are written for Seedance 2.5 through the Runway MCP and say where that is specific.

## Skills

| Skill | Job | Ships |
|---|---|---|
| `cinematographer` | Entry: three layers, order, cross-department rules, "return to department" table, quick reference | |
| `cinematographer-direction` | What happens in the shot; style as numbers | `references/nolan.md`, `references/craft.md` |
| `cinematographer-storyboard` | Cuts, composition, camera, sound, seconds; approval sheet (SVG) | `scripts/storyboard.py`, template, tests |
| `cinematographer-camera` | Format, lens, T-stop, focus, depth of field, shot JSON | `scripts/camera.py`, `scripts/shot_spec.py`, template, tests |
| `cinematographer-acting` | Mocap retargeting, hair and cloth lag | `blender_mocap.py`, `retarget_math.py`, `spring_chain.py`, `blender_hair.py`, `fetch_assets.sh`, tests |
| `cinematographer-graybox` | The gray-box render | `scripts/blender_build.py` |
| `cinematographer-look` | One reference image and the Look paragraph | `references/baseline.md` |
| `cinematographer-prompt` | The generation prompt | `templates/seedance_prompt.txt` |
| `cinematographer-generation` | Mode, resolution, budget, takes (needs approval every time) | |
| `cinematographer-review` | Judge a take; which department to return to | `scripts/contact_sheet.py` |
| `cinematographer-sound` | Cues and real recordings | `templates/cues.json` |
| `cinematographer-finishing` | Crop, fps, mux, credits | `scripts/assemble.py`, tests |

`cinematographer-sound` expects a separate skill for recording and QA of real sound, and a listening tool. They are not part of this repository.

## Order

1. Direction, storyboard, camera, acting, gray-box, in that order. No cost so far.
2. Look starts when the gray-box has a representative frame. The prompt is written from the storyboard and the look.
3. Generation starts only when the gray-box, look and prompt exist and the user has approved the number of takes, the resolution and the cost. Every take goes through review.
4. A failed review returns to a named department; change one thing, make the next take.
5. Sound after review has confirmed the timing. Finishing is last.

Cross-department rules: storyboard first and approved; gray-box on the GPU; approve every spend; no look in the gray-box; compute numbers before writing them; real recordings only for sound.

## Tests

```
python3 -m pytest
```

## License

MIT, see `LICENSE`. Outside material is only referenced; see `THIRD_PARTY.md`.

## 日本語

映画の撮影現場のように、一本のショットを部門に分けて作るスキル集です。Blender で白模型（形、芝居、カメラ、尺）を作り、動画モデル（Seedance）で見た目を作り、コードで切り出しと音と結合をします。本文は日本語です。

- 入口は `cinematographer`。順番と、どの部門にも掛かる規則が書いてあります。
- 部門ごとに独立したスキルがあり、単独でも使えます（演出、絵コンテ、撮影、芝居、美術・白模型、ルック、プロンプト、生成・制作進行、検査、音、編集・仕上げ）。
- `skills/` の下を丸ごと同じ場所にコピーしてください（スクリプトが隣のスキルを読みます）。
- 素材（リグ、モーキャプ、テクスチャ）は同梱せず、出典とライセンスを `THIRD_PARTY.md` に書いています。
- ライセンスは MIT です。
