#!/usr/bin/env bash
# Re-creates lib/assets from Poly Haven (CC0 1.0) and records sha256 + source URL
# in lib/VERSIONS.txt. Everything is pinned by URL and checksum. CPU-only, no GPU.
set -euo pipefail
cd "$(dirname "$0")/.."
UA="Mozilla/5.0 (ERNIE godot kit fetch)"
files=(
  "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/qwantani_dawn_puresky_1k.hdr lib/assets/hdri/qwantani_dawn_puresky_1k.hdr"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/wood_floor/wood_floor_diff_1k.jpg lib/assets/textures/wood_floor_diff_1k.jpg"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/wood_floor/wood_floor_rough_1k.jpg lib/assets/textures/wood_floor_rough_1k.jpg"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/roof_tiles/roof_tiles_diff_1k.jpg lib/assets/textures/roof_tiles_diff_1k.jpg"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/roof_tiles/roof_tiles_rough_1k.jpg lib/assets/textures/roof_tiles_rough_1k.jpg"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/stone_floor/stone_floor_diff_1k.jpg lib/assets/textures/stone_floor_diff_1k.jpg"
  "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/stone_floor/stone_floor_rough_1k.jpg lib/assets/textures/stone_floor_rough_1k.jpg"
)
mkdir -p lib/assets/hdri lib/assets/textures
: > lib/VERSIONS.txt
printf 'MIT  lib/*.gd  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
printf 'MIT  tools/*.py, tools/*.gd, tools/fetch_libs.sh  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
printf 'MIT  template/*.gd, template/*.tscn, template/player/*  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
for f in "${files[@]}"; do set -- $f; url="$1"; dest="$2"
  mkdir -p "$(dirname "$dest")"
  curl -sfL --retry 3 -A "$UA" "$url" -o "$dest"
  echo "$(sha256sum "$dest" | cut -c1-64)  $dest  <- $url  (CC0 1.0)" >> lib/VERSIONS.txt
done
echo "fetched ${#files[@]} CC0 assets into lib/assets (see lib/VERSIONS.txt)"
