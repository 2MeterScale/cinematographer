#!/usr/bin/env bash
# 確認済みの CC0 / CC BY 素材をプロジェクトの assets/ に取得する（references/assets.md の URL）。
# 使い方: bash scripts/fetch_assets.sh <project_dir>
set -euo pipefail
P="${1:?project dir}"
mkdir -p "$P/assets/hdri" "$P/assets/sand" "$P/assets/rain"
cd "$P/assets"
[ -f hdri/overcast_soil_puresky_4k.hdr ] || curl -sL -o hdri/overcast_soil_puresky_4k.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/overcast_soil_puresky_4k.hdr
for id in damp_beach_sand_02 damp_beach_sand; do
  [ -f sand/${id}_diff_2k.jpg ]   || curl -sL -o sand/${id}_diff_2k.jpg   https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$id/${id}_diff_2k.jpg
  [ -f sand/${id}_rough_2k.exr ]  || curl -sL -o sand/${id}_rough_2k.exr  https://dl.polyhaven.org/file/ph-assets/Textures/exr/2k/$id/${id}_rough_2k.exr
  [ -f sand/${id}_nor_gl_2k.exr ] || curl -sL -o sand/${id}_nor_gl_2k.exr https://dl.polyhaven.org/file/ph-assets/Textures/exr/2k/$id/${id}_nor_gl_2k.exr
done
if [ ! -f "rain/Rain v3.3/rain_v3.2.blend" ]; then
  curl -sL -o rain/rain_v3.3.zip "https://studio.blender.org/download-source/files/ee/a7/eea73e55dba1cea31c09848df6a794b2-4.zip"
  (cd rain && unzip -q -o rain_v3.3.zip)
fi
echo "assets ready in $P/assets (Rain rig is CC BY: credit 'Rain Rig (CC) Blender Foundation | studio.blender.org')"
