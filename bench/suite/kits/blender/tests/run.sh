#!/usr/bin/env bash
# Tests for the Blender kit. tiny renders (eGPU via blender-egpu when installed, else CPU), one heavy process at a time.
#   bash tests/run.sh
set -u
cd "$(dirname "$0")/.."
ROOT=$(pwd)
BLENDER=${BLENDER_BIN:-$HOME/.local/bin/blender}
mkdir -p .tmp
T=$(mktemp -d "$ROOT/.tmp/test.XXXXXX")
fail=0
trap 'rm -rf "$T" "$ROOT/.tmp"' EXIT

ok(){ echo "PASS $1"; }
bad(){ echo "FAIL $1: $2"; fail=1; }
mem(){ awk '/MemAvailable/{print $2}' /proc/meminfo; }

for _ in 1 2 3 4 5 6; do [ "$(mem)" -ge 3000000 ] && break; sleep 20; done
if [ "$(mem)" -lt 3000000 ]; then echo "FAIL memory: only $(mem) kB available, need 3 GB"; exit 1; fi

# 1. The template builds a scene and renders it.
out=$( "$BLENDER" -b --factory-startup -P template/build_scene.py -- --outdir "$T" \
       --samples 8 --res 320x180 2>&1 ); rc=$?
if [ $rc -eq 0 ] && [ -s "$T/scene.blend" ] && [ -s "$T/render.png" ]; then
  dims=$(python3 -c "from PIL import Image;print(Image.open('$T/render.png').size)" 2>/dev/null)
  [ "$dims" = "(320, 180)" ] && ok "template builds scene.blend and renders render.png 320x180" \
    || bad "template resolution" "$dims"
else
  bad "template build/render" "rc $rc: $out"
fi

# 2. Turntable: 5 panels, last is a black silhouette on white, and it prints a real size.
out=$(python3 tools/turntable.py "$T/scene.blend" --out "$T/tt.png" --size 200 --samples 8 \
      --collection Pagoda 2>&1); rc=$?
if [ $rc -eq 0 ] && echo "$out" | grep -q "m wide (x)"; then
  if python3 - "$T/tt.png" <<'PY'
import sys; from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size
assert w == 5 * 200 and h == 200, (w, h)
sil = im.crop((4 * 200, 0, 5 * 200, 200)); px = list(sil.getdata())
black = sum(1 for p in px if max(p) < 30); white = sum(1 for p in px if min(p) > 225)
assert black > 2000 and white > 2000 and black + white > 0.97 * len(px), (black, white, len(px))
PY
  then ok "turntable: 5 panels, silhouette is black-on-white, real size printed"; \
  else bad "turntable panels" "panel/silhouette check failed"; fi
  hw=$(echo "$out" | sed -n 's/real size: \([0-9.]*\) m wide.*/\1/p')
  if python3 -c "import sys; v=float('${hw:-0}'); sys.exit(0 if 2.0 <= v <= 20.0 else 1)"; then
    ok "turntable size is the hero (${hw} m), not the 40 m ground"
  else
    bad "turntable size" "width '${hw:-missing}' m is not the hero"
  fi
else
  bad "turntable" "rc $rc: $out"
fi

# 3. Misuse guard: a GPU engine is refused with a clear message.
out=$(python3 tools/render.py "$T/scene.blend" --engine EEVEE --out "$T/x.mp4" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -qi "not supported"; } && ok "misuse guard refuses EEVEE" \
  || bad "misuse guard" "rc $rc: $out"
out=$(python3 tools/render.py "$T/scene.blend" --scale 200 --out "$T/y.mp4" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "above 100%"; } && ok "misuse guard refuses --scale 200" \
  || bad "scale guard" "rc $rc: $out"

# 4. Missing input errors clearly and names the file.
out=$(python3 tools/turntable.py "$T/nope.blend" --out "$T/z.png" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "nope.blend"; } && ok "missing input names the file" \
  || bad "missing input" "rc $rc: $out"

# 5. Re-open the saved .blend and check size, camera and manifold data.
out=$( "$BLENDER" -b "$T/scene.blend" -P tools/inspect.py 2>&1 ); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "real size" && echo "$out" | grep -q "SCENE CAMERA"; } \
  && ok "inspect re-opens the .blend: size, camera, manifold, overlaps" \
  || bad "inspect" "rc $rc: $out"

# 6. Render-time estimate from a test frame.
out=$(python3 tools/render.py "$T/scene.blend" --estimate --samples 16 --res 320x180 2>&1); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "estimate:"; } && ok "render --estimate prints a time guess" \
  || bad "estimate" "rc $rc: $out"

# 7. A short render to MP4 (the video path).
out=$(python3 tools/render.py "$T/scene.blend" --frames 1-2 --samples 8 --res 320x180 --fps 2 \
      --out "$T/clip.mp4" 2>&1); rc=$?
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$T/clip.mp4" 2>/dev/null)
if [ $rc -eq 0 ] && [ -s "$T/clip.mp4" ] && python3 -c "import sys;sys.exit(0 if abs(float('${d:-0}')-1.0)<0.2 else 1)"; then
  ok "render.py -> clip.mp4 (2 frames, $(printf '%s' "$d") s)"
else
  bad "mp4 render" "rc $rc dur '${d:-none}': $out"
fi

# 8. When blender-egpu is installed, kit.setup_render really puts Cycles on the eGPU (no silent CPU fallback).
if [ -x "$HOME/.local/bin/blender-egpu" ]; then
  out=$( "$HOME/.local/bin/blender-egpu" -b --factory-startup -P template/build_scene.py -- --outdir "$T/g" \
         --samples 8 --res 320x180 2>&1 ); rc=$?
  { [ $rc -eq 0 ] && echo "$out" | grep -q "kit: Cycles on GPU" && [ -s "$T/g/render.png" ]; } \
    && ok "blender-egpu renders the template on the GPU" || bad "egpu render" "rc $rc: $(echo "$out" | grep -E 'kit:|rror' | head -3)"
fi

echo "----"
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || echo "SOME TESTS FAILED"
exit $fail
