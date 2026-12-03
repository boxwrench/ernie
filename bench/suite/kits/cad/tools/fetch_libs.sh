#!/usr/bin/env bash
# Re-creates lib/BOSL2 from the pinned GitHub commit and (re)creates .venv with
# trimesh. Records commit + per-file sha256 + licence in lib/VERSIONS.txt.
# CPU only; no GPU. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

COMMIT=2d4ebeb88bea9a332de0fcca8b8d2f67b691f9ea
URL=https://github.com/revarbat/BOSL2/archive/$COMMIT.tar.gz
SHA=3d636c0e1315bf28cd1fdfa469e1505448e8727917c00ea7df864d304fd3f0c9

mkdir -p lib .tmp
curl -sfL --retry 3 "$URL" -o .tmp/bosl2.tar.gz
echo "$SHA  .tmp/bosl2.tar.gz" | sha256sum -c -
rm -rf .tmp/BOSL2-src lib/BOSL2
mkdir -p .tmp/BOSL2-src lib/BOSL2
tar -xzf .tmp/bosl2.tar.gz -C .tmp/BOSL2-src
SRC=.tmp/BOSL2-src/BOSL2-$COMMIT
cp "$SRC"/*.scad lib/BOSL2/
cp "$SRC/LICENSE" "$SRC/README.md" lib/BOSL2/
rm -rf .tmp/bosl2.tar.gz .tmp/BOSL2-src

if [ ! -x .venv/bin/python ]; then
  python3 -m venv --system-site-packages .venv
fi
.venv/bin/pip install --quiet --disable-pip-version-check trimesh rtree

: > lib/VERSIONS.txt
printf 'MIT  lib/kit.scad  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
printf 'MIT  tools/*.py, tools/*.sh  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
printf 'MIT  template/*.scad  <- authored for this kit (no upstream)\n' >> lib/VERSIONS.txt
printf 'BOSL2 %s  <- %s  (BSD-2-Clause)\n' "$COMMIT" "$URL" >> lib/VERSIONS.txt
for f in lib/BOSL2/*.scad lib/BOSL2/LICENSE lib/BOSL2/README.md; do
  echo "$(sha256sum "$f" | cut -c1-64)  $f  <- $URL  (BSD-2-Clause)" >> lib/VERSIONS.txt
done
# Python checker dependencies (installed into .venv by this script).
VENV_LINE=$(.venv/bin/python -c 'import trimesh,rtree;print(f"python trimesh {trimesh.__version__} + rtree {rtree.__version__}  <- PyPI (MIT / Apache-2.0)")')
printf '%s\n' "$VENV_LINE" >> lib/VERSIONS.txt
echo "fetched BOSL2 $COMMIT (BSD-2-Clause) into lib/BOSL2; .venv has $(.venv/bin/python -c 'import trimesh;print("trimesh "+trimesh.__version__)')"
