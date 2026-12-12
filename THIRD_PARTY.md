# Third-party material

This repository bundles no third-party files (no rigs, mocap, textures, HDRIs, images or audio). The skills only
reference the items below by URL, and `skills/cinematographer-acting/scripts/fetch_assets.sh` downloads some of
them on the user's own machine. Each item stays under its owner's licence; check the source before you use it.

## Referenced assets (not bundled)

| Item | Source | Licence / terms |
|---|---|---|
| Rain rig v3.3 (Blender Studio) | https://studio.blender.org/ | CC BY. Credit: "Rain Rig (CC) Blender Foundation \| studio.blender.org" |
| Snow rig v4.2 (Blender Studio) | https://studio.blender.org/ | CC BY. Credit: "Snow Rig (CC) Blender Foundation \| studio.blender.org" |
| CMU Graphics Lab Motion Capture Database, BVH conversion (B. Hahne / cgspeed; GitHub una-dinosauria/cmu-mocap) | http://mocap.cs.cmu.edu/ | CMU states the data is free for any use, research or commercial. Recommended acknowledgement: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217." Resale of the raw data is not allowed. |
| Quaternius Animated Man / Woman | https://quaternius.com/ | CC0 |
| Khronos CesiumMan (glTF-Sample-Assets) | https://github.com/KhronosGroup/glTF-Sample-Assets | CC BY 4.0, (c) 2017 Cesium |
| Poly Haven HDRIs and textures (`overcast_soil_puresky`, `damp_beach_sand_02`, ...) | https://polyhaven.com/ | CC0 |
| ambientCG textures | https://ambientcg.com/ | CC0 |
| Wikimedia Commons reference photographs (tidal flats) | URLs in `references/assets.md` | CC0 per each file page; used for comparison only |
| Freesound recordings (named in `cinematographer-sound`) | https://freesound.org/ | CC0 or CC BY per recording; CC BY needs a credit |
| Wiggle 2 (Blender add-on), mentioned and not used | (Blender add-on; see its own page) | GPL-3; not bundled or required (the repo uses its own `spring_chain.py`) |

## Referenced documents (quoted as short facts with links, not copied)

- Runway: Seedance 2.5 prompt guide, and Help Center "Creating with Seedance 2.5" (prompt structure, modes, credit costs as of 2026-11).
- Segmind blog explanation of the ByteDance six-part prompt formula.
- Storyboard conventions: Graphic-sha storyboard textbook PDF, JSCP contest storyboard sample, Toon Boom "The language of storyboards", Vancouver Public Library storyboarding conventions, StudioBinder storyboard rules, an anime-terms note.
- Previs and gray-box guidance: pixo.video, besthub.dev, invideo.io (links in `cinematographer-graybox`).
- Style numbers (`cinematographer-direction/references/nolan.md`): SMPTE ST 417 (IMAX 15/70 frame), Kodak film data sheets and interviews, and published cinematographer interviews. Only short facts and figures are quoted, each with its source named.

## Tools the scripts call (not bundled)

Blender (GPL), ffmpeg, Python with NumPy and Pillow (SciPy for `film_look.py`, OpenEXR for `develop.py`). Install them from their own distributions.

The names Runway, Seedance, Blender, Kodak, IMAX and others belong to their owners. This project is not affiliated with them.
