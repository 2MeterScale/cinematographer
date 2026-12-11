# 既製素材（2026-11-08 に URL と HTTP 応答を確認。同梱はしない。ライセンスは各配布元の物が正）

すべてログイン不要で直接ダウンロードできる。CC BY のものはクレジットを CREDITS.md に書く。

注: 空（HDRI）と地面のテクスチャは Cycles で最終画まで描く旧手順の素材。白模型（Workbench）では使わない。

## 空（HDRI、Poly Haven、CC0）

| ID | 4k 直接 URL | 用途 |
|---|---|---|
| overcast_soil_puresky | https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/overcast_soil_puresky_4k.hdr | 第一候補。均一な曇天、太陽なし。自前の地面を敷く場合 |
| overcast_soil | https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/overcast_soil_4k.hdr | 上の地面入り版。簡易確認用 |
| kloofendal_overcast_puresky | https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_overcast_puresky_4k.hdr | 暗く厚い曇天（EV 6） |
| mud_road_puresky | https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/mud_road_puresky_4k.hdr | 薄曇り、明るめ |

他の解像度は `https://api.polyhaven.com/files/<id>` から取れる。

## 地面（PBR テクスチャ、2k）

Poly Haven（CC0）。個別マップの URL パターン:
`https://dl.polyhaven.org/file/ph-assets/Textures/<fmt>/2k/<id>/<id>_<map>_2k.<ext>`

| ID | マップ | 用途 |
|---|---|---|
| damp_beach_sand_02 | diff (jpg), rough (exr), nor_gl (exr), disp (png) | 第一候補。潮が引いた縞と窪みのある湿った砂 |
| damp_beach_sand | 同上 | 02 とノイズで混ぜてタイル感を消す |
| aerial_beach_02 | 同上 | 遠景のスケール用 |

ambientCG（CC0）: `https://ambientcg.com/get?file=Ground057_2K-JPG.zip`（滑らかな濡れ砂）、Ground061、Ground095A（泥の波模様）。302 で CDN へ転送される。

## 人物（リグ付き）

| 名前 | URL | 形式 | ライセンス |
|---|---|---|---|
| Blender Studio Rain v3.3 | https://studio.blender.org/download-source/files/ee/a7/eea73e55dba1cea31c09848df6a794b2-4.zip | .blend（67.6 MB、アドオン不要、Blender 4.1+） | CC BY。表記「Rain Rig (CC) Blender Foundation \| studio.blender.org」 |
| Blender Studio Snow v4.2 | https://studio.blender.org/download-source/files/ba/0f/ba0fe6d810333b1d73c1c359e4dc03cb-6.zip | .blend（111.6 MB） | CC BY。表記「Snow Rig (CC) Blender Foundation \| studio.blender.org」 |
| Quaternius Animated Man / Woman | https://quaternius.com/packs/animatedman.html （Google Drive フォルダ経由） | FBX / .blend、アイドル等のアニメ付き | CC0 |
| Khronos CesiumMan | https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CesiumMan/glTF-Binary/CesiumMan.glb | .glb 0.44 MB、歩行アニメ | CC BY 4.0（© 2017 Cesium） |

Poly Haven に人物モデルはない。Sketchfab はダウンロードにログインが要るので除外。Mixamo も除外。

## 参考写真（Wikimedia Commons、構図と露出の比較だけに使う）

- https://upload.wikimedia.org/wikipedia/commons/4/45/Fisherman_at_Gullmarsvik_mudflats.jpg （CC0、干潟に人物一人）
- https://upload.wikimedia.org/wikipedia/commons/8/84/Das_Watt_vor_Friedrichskoog-Spitze.jpg （CC0、広い干潟と低い水平線）
- https://upload.wikimedia.org/wikipedia/commons/b/bb/Wadden_Sea_%28land_reclamation%29_near_Pieterburen%2C_the_Netherlands.jpg （CC0、泥と水たまりの反射）

Unsplash と Pexels は独自ライセンスなので使わない。


## モーション
- CMU Graphics Lab Motion Capture Database、BVH 変換版（B. Hahne / cgspeed、GitHub una-dinosauria/cmu-mocap）。
  利用制限なし（研究・商用とも自由）。謝辞の推奨文: "The data used in this project was obtained from mocap.cs.cmu.edu.
  The database was created with funding from NSF EIA-0196217." 取得: `data/069/69_18.bvh` など、120 fps、1 単位 ≈ 5.2 cm。
  振り返り向き: 69_18（2.46–5.35 s で 173° その場回転）。69_16/17/19 は 85° 前後の 4 連続ターン、76_10 は小さな向き直し。
  向きの変化が最大の区間を探す考え方は `scripts/retarget_math.py` の `largest_turn`。
- Wiggle 2（GPL-3）は Blender 5.2 で読めるが、当方の環境では外部コードを実行できず未使用。代わりに `spring_chain.py`。
