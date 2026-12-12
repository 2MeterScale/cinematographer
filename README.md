# cinematographer

A set of agent skills for making a short cinematic shot from code. The shot is split into three layers, and the work is split into eleven departments, as on a film set.

- **Blender: the gray-box.** Shapes, acting, camera and length only. No light, no texture.
- **A video model (Seedance through Runway) for the look.** The gray-box video is the reference; the model adds light, texture, people and air.
- **Code for finishing and sound.** Crop to 1.43:1, check sync, add real recordings, mux.

Each department is a skill of its own, so you can use one alone (for example `cinematographer-camera` to compute depth of field) or run the whole chain from the entry skill `cinematographer`.

## Install

Each skill is a folder with a `SKILL.md` (Agent Skills format). Install all twelve folders side by side in one skills directory: some scripts read the sibling skills by relative path. Keep the real files in one place and link to them.

Tested in Claude Code. The other tools in this table read the same format; their paths were checked against each tool's docs, not run.

| Harness | Project | User |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex CLI | `.agents/skills/` | `~/.agents/skills/` |
| Gemini CLI | `.gemini/skills/` or `.agents/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` |
| OpenCode, Goose | `.agents/skills/` (also `.claude/skills/`) | `~/.agents/skills/` |
| VS Code / Copilot | `.github/skills/` | `~/.copilot/skills/` |

Example: `ln -s "$PWD"/skills/* ~/.claude/skills/`. If your harness has no skills, add one line to its always-on file (AGENTS.md or equivalent): "for cinematic shot work, read `skills/cinematographer/SKILL.md` first". Tool-by-tool differences: `skills/cinematographer/references/harnesses.md`.

You need Python 3 with NumPy and Pillow, and ffmpeg for finishing. Blender 4.1+ is needed for the Blender scripts. Generation needs a video model; the skills are written for Seedance 2.5 through the Runway MCP and say where that is specific.

## Skills

| Skill | Job | Ships |
|---|---|---|
| `cinematographer` | Entry: glossary, three layers, order, cross-department rules, "return to department" table, quick reference | `references/harnesses.md` |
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
| `cinematographer-finishing` | Crop, fps, mux, credits, grain | `scripts/assemble.py`, `scripts/film_look.py`, `scripts/develop.py`, `references/cycles-render.md` (old all-Blender path), tests |

`cinematographer-sound` expects a separate skill for recording and QA of real sound, and a listening tool. They are not part of this repository.

## Order

1. Direction, storyboard, camera, acting, gray-box, in that order. No cost so far.
2. Look starts when the gray-box has a representative frame. The prompt is written from the storyboard and the look.
3. Generation starts only when the gray-box, look and prompt exist and the user has approved the number of takes, the resolution and the cost. Every take goes through review.
4. A failed review returns to a named department; change one thing, make the next take.
5. Sound after review has confirmed the timing. Finishing is last.

Cross-department rules: storyboard first and approved; gray-box on the GPU; approve every spend; no look in the gray-box; compute numbers before writing them; real recordings only for sound.

## Tests

Run in each skill folder that has a `tests/` directory:

```
python3 -m pytest tests
```

## Questions and answers

**Who is it for?**
Someone who wants a short film-like shot made by an AI agent: you set story, storyboard and look; the agent builds a Blender gray-box, sends it to a video model, checks each take and finishes the file.

**What do I need first, and what does it cost?**
A tool that reads SKILL.md. Tested in Claude Code; other tools in the table are format-supported (paths checked against their docs). Python 3 (NumPy, Pillow), ffmpeg, Blender 4.1+ and a GPU (the scripts refuse other devices; Apple Silicon works through Metal in Cycles). The gray-box is decided as a Workbench render; the bundled `blender_build.py` currently uses Cycles + HDRI. Paid: video generation (Seedance 2.5 via Runway credits) and any reference-image generation credits. Per `cinematographer-generation` on 2026-11-09 (prices may have changed): a 6-second shot is about 180 credits at 480p, 270 at 720p, 612 at 1080p. The agent must show the total and get your approval before each send. Sound: Freesound CC0 and CC BY clips may be used; CC BY needs the author's credit. MIT-licensed.

**How is it different from nearby tools?**
songguoxs/seedance-prompt-skill writes Seedance 2.0 prompts to paste into its site. kevinbadi/blender-skills renders product camera moves in Blender. cinematographer joins both ends: a Blender gray-box as motion reference, a video model for the look, code for finishing.

**What does a session look like?**
You ask for "a 5-second Nolan-style shot". You get a direction memo, a storyboard and a reference image for your approval, a gray-box video, then (after you approve the cost) reviewed takes, a 1.43:1 crop, sound and the final mp4.

## License

MIT, see `LICENSE`. Outside material is only referenced; see `THIRD_PARTY.md`.

## 日本語

映画の撮影現場のように、一本のショットを部門に分けて作るスキル集です。Blender で白模型（形、芝居、カメラ、尺）を作り、動画モデル（Seedance）で見た目を作り、コードで切り出しと音と結合をします。本文は日本語です。

- 入口は `cinematographer`。順番と、どの部門にも掛かる規則が書いてあります。
- 部門ごとに独立したスキルがあり、単独でも使えます（演出、絵コンテ、撮影、芝居、美術・白模型、ルック、プロンプト、生成・制作進行、検査、音、編集・仕上げ）。
- `skills/` の下を丸ごと同じ場所にコピーまたは symlink してください（スクリプトが隣のスキルを読みます）。各道具への入れ方は上の表です。
- 素材（リグ、モーキャプ、テクスチャ）は同梱せず、出典とライセンスを `THIRD_PARTY.md` に書いています。
- ライセンスは MIT です。

### よくある質問

- **誰のため?** 数秒の映画のような一本のショットを、AI エージェントにコードで作らせたい人。物語、絵コンテ、見た目はあなたが決め、エージェントが Blender の白模型、動画モデルへの送信、テイクの検査、仕上げを行います。
- **要る物、お金は?** SKILL.md を読む道具（Claude Code で試しています。Install の表の他の道具は、形式は対応で、置き場は各道具の文書で確かめました（動かしてはいません）。）、Python 3（NumPy、Pillow）、ffmpeg、Blender 4.1 以上と GPU（同梱の台本は GPU 以外を拒みます。Apple Silicon は Metal の Cycles で動きます）。白模型は GPU の Workbench で描く決めですが、同梱の `blender_build.py` は今 Cycles + HDRI で、Workbench モードはまだありません。有料: 動画の生成（Runway 経由の Seedance 2.5 のクレジット）と、基準画を生成する場合の画像のクレジット。`cinematographer-generation` の記述（2026-11-09 時点、値段は変わりえます）では 6 秒で 480p が 180、720p が 270、1080p が 612 クレジット。送る前に本数、解像度、合計を示して承認を取ります。音: Freesound の CC0 と CC BY の物は使えます。CC BY は作者の表示が要ります。MIT ライセンス。
- **似た物との違い:** seedance-prompt-skill は Seedance のサイトに貼る文を作ります。blender-skills は Blender で商品のカメラ移動を描きます。cinematographer は白模型、動画モデル、仕上げを一本につなぎます。
- **例:** 「5 秒のノーラン風ショット」と頼むと、演出メモ、絵コンテ、白模型、基準画を作り、費用の承認後にテイクを生成して検査し、切り出し、音、結合まで進めます。
