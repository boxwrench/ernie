#!/usr/bin/env bash
# Tests for the cad kit. CPU only, tiny renders, one heavy process at a time.
#   bash tests/run.sh
set -u
cd "$(dirname "$0")/.."
ROOT=$(pwd)
OPENSCAD=${OPENSCAD_BIN:-$HOME/.local/opt/openscad/OpenSCAD-2021.01-x86_64.AppImage}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
mkdir -p .tmp
T=$(mktemp -d "$ROOT/.tmp/test.XXXXXX")
fail=0
trap 'rm -rf "$T"' EXIT

ok(){ echo "PASS $1"; }
bad(){ echo "FAIL $1: $2"; fail=1; }
mem(){ awk '/MemAvailable/{print $2}' /proc/meminfo; }

for _ in 1 2 3 4 5 6; do [ "$(mem)" -ge 3000000 ] && break; sleep 20; done
if [ "$(mem)" -lt 3000000 ]; then echo "FAIL memory: only $(mem) kB available, need 3 GB"; exit 1; fi

export LIBGL_ALWAYS_SOFTWARE=1
export OPENSCADPATH="$ROOT/lib"

# 1. The template builds an STL and renders a PNG.
out=$("$OPENSCAD" -o "$T/bracket.stl" template/bracket.scad 2>&1); rc=$?
{ [ $rc -eq 0 ] && [ -s "$T/bracket.stl" ]; } && ok "template bracket builds bracket.stl" \
  || bad "template build" "rc $rc: $out"
out=$("$OPENSCAD" -o "$T/bracket.png" --camera=60,-60,40,0,0,15 --imgsize=320,180 \
      template/bracket.scad 2>&1); rc=$?
dims=$("$PY" -c "from PIL import Image;print(Image.open('$T/bracket.png').size)" 2>/dev/null)
{ [ $rc -eq 0 ] && [ "$dims" = "(320, 180)" ]; } && ok "template renders a 320x180 PNG" \
  || bad "template render" "rc $rc dims '$dims': $out"

# 2. The example scene builds (multi-part assembly).
out=$("$OPENSCAD" -o "$T/assembly.stl" template/scene.scad 2>&1); rc=$?
{ [ $rc -eq 0 ] && [ -s "$T/assembly.stl" ]; } && ok "example scene builds assembly.stl" \
  || bad "scene build" "rc $rc: $out"

# 2b. The pagoda template: builds, 7 parts, within the t3 envelope.
out=$("$OPENSCAD" -o "$T/pagoda.stl" template/pagoda.scad 2>&1); rc=$?
{ [ $rc -eq 0 ] && [ -s "$T/pagoda.stl" ]; } && ok "pagoda template builds pagoda.stl" \
  || bad "pagoda build" "rc $rc: $out"
out=$("$PY" tools/check.py "$T/pagoda.stl" --expect 76x76x112.5 --parts 7 --min-wall 0.8 2>&1); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "^OK"; } && \
  ok "pagoda: 76x76x112.5 mm, 7 parts, min wall >= 0.8" \
  || bad "pagoda check" "rc $rc: $out"

# 3. The checker measures the bracket: watertight, bbox, volume, wall, parts.
out=$("$PY" tools/check.py "$T/bracket.stl" --expect 40x20x30 \
       --expect-volume 6387.8 --min-wall 0.8 --parts 1 2>&1); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "^OK"; } && \
  ok "checker: watertight, bbox 40x20x30, volume, min wall, 1 part" \
  || bad "checker bracket" "rc $rc: $out"

# 4. The checker fails a non-watertight mesh.
"$PY" - <<'PY'
import trimesh, numpy as np
v = np.array([[0,0,0],[10,0,0],[10,10,0],[0,10,0],[0,0,10],[10,0,10],[10,10,10],[0,10,10]], float)
f = np.array([[0,2,1],[0,3,2],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
trimesh.Trimesh(vertices=v, faces=f).export(".tmp/open.stl")
PY
out=$("$PY" tools/check.py .tmp/open.stl 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "watertight"; } && \
  ok "checker fails an open (non-watertight) mesh" || bad "broken mesh" "rc $rc: $out"

# 5. Turntable: 5 panels, last is a black silhouette on white, real size printed.
out=$(python3 tools/turntable.py template/bracket.scad --out "$T/tt.png" --size 200 2>&1); rc=$?
size=$(echo "$out" | sed -n 's/real size: \([0-9.]*\) mm wide.*/\1/p')
{ [ $rc -eq 0 ] && python3 -c "import sys;sys.exit(0 if abs(float('${size:-0}')-40.0)<=0.05 else 1)"; } && \
  ok "turntable prints the real size (40 mm wide)" || bad "turntable size" "rc $rc '$size': $out"
if python3 - "$T/tt.png" <<'PY'
import sys; from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size
assert w == 5 * 200 and h == 200, (w, h)
sil = im.crop((4 * 200, 0, 5 * 200, 200)); px = list(sil.getdata())
black = sum(1 for p in px if max(p) < 30); white = sum(1 for p in px if min(p) > 225)
assert black > 2000 and white > 2000 and black + white > 0.97 * len(px), (black, white, len(px))
PY
then ok "turntable: 5 panels, silhouette is black-on-white"; \
else bad "turntable panels" "panel/silhouette check failed"; fi

# 6. Misuse guards fire with a clear message.
out=$(python3 tools/render.py template/bracket.scad --out "$T/g.png" --imgsize 8000x600 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -qi "above 4000"; } && \
  ok "misuse guard refuses a huge image" || bad "imgsize guard" "rc $rc: $out"
out=$(python3 tools/turntable.py template/bracket.scad --out "$T/g2.png" --size 8 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "64..2000"; } && \
  ok "misuse guard refuses a tiny --size" || bad "size guard" "rc $rc: $out"
out=$("$PY" tools/check.py "$T/bracket.stl" --expect 40x20 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "40x20x30"; } && \
  ok "misuse guard rejects a malformed --expect" || bad "expect guard" "rc $rc: $out"

# 7. Missing input errors clearly and names the file.
out=$(python3 tools/turntable.py "$T/nope.scad" --out "$T/x.png" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "nope.scad"; } && \
  ok "turntable missing input names the file" || bad "turntable missing" "rc $rc: $out"
out=$("$PY" tools/check.py "$T/nope.stl" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "nope.stl"; } && \
  ok "checker missing input names the file" || bad "checker missing" "rc $rc: $out"

# 8. render.py renders an STL to PNG at the requested size.
out=$(python3 tools/render.py "$T/bracket.stl" --out "$T/r.png" --imgsize 320x180 2>&1); rc=$?
dims=$("$PY" -c "from PIL import Image;print(Image.open('$T/r.png').size)" 2>/dev/null)
{ [ $rc -eq 0 ] && [ "$dims" = "(320, 180)" ]; } && ok "render.py renders an STL to 320x180" \
  || bad "render.py" "rc $rc dims '$dims': $out"

# 9. The vendored BOSL2 library works with OpenSCAD 2021.01.
cat > "$T/gear.scad" <<'EOF'
include <BOSL2/std.scad>
include <BOSL2/gears.scad>
spur_gear(teeth=20, mod=1, thickness=5);
EOF
out=$("$OPENSCAD" -o "$T/gear.stl" "$T/gear.scad" 2>&1); rc=$?
{ [ $rc -eq 0 ] && [ -s "$T/gear.stl" ]; } && ok "BOSL2 spur_gear builds with OpenSCAD 2021.01" \
  || bad "BOSL2" "rc $rc: $out"

echo "----"
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || echo "SOME TESTS FAILED"
exit $fail
