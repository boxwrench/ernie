#!/usr/bin/env bash
# Tests for the Godot kit. CPU only, tiny renders, one heavy process at a time.
#   bash tests/run.sh
set -u
cd "$(dirname "$0")/.."
ROOT=$(pwd)
GODOT=${GODOT_BIN:-$HOME/.local/opt/godot/Godot_v4.7.2-stable_linux.x86_64}
mkdir -p .tmp
T=$(mktemp -d "$ROOT/.tmp/test.XXXXXX")
fail=0
trap 'rm -rf "$T"' EXIT

ok(){ echo "PASS $1"; }
bad(){ echo "FAIL $1: $2"; fail=1; }
mem(){ awk '/MemAvailable/{print $2}' /proc/meminfo; }

for _ in 1 2 3 4 5 6; do [ "$(mem)" -ge 3000000 ] && break; sleep 20; done
if [ "$(mem)" -lt 3000000 ]; then echo "FAIL memory: only $(mem) kB available, need 3 GB"; exit 1; fi
if [ -z "${DISPLAY:-}" ]; then echo "FAIL no DISPLAY: the CPU render path needs X (llvmpipe)"; exit 1; fi

# 1. The template renders.
out=$(python3 tools/preview.py template/main.tscn --views 1 --size 320 --out "$T/preview.png" 2>&1); rc=$?
if [ $rc -eq 0 ] && [ -s "$T/preview.png" ]; then
  dims=$(python3 -c "from PIL import Image;print(Image.open('$T/preview.png').size)" 2>/dev/null)
  [ "$dims" = "(320, 320)" ] && ok "template renders preview.png 320x320" || bad "template resolution" "$dims"
else
  bad "template render" "rc $rc: $out"
fi

# 2. Turntable: 5 panels, last is a black silhouette on white, and it prints a real size.
out=$(python3 tools/turntable.py template/main.tscn --node Pagoda --out "$T/tt.png" --size 200 2>&1); rc=$?
if [ $rc -eq 0 ] && echo "$out" | grep -q "m wide (x)"; then
  if python3 - "$T/tt.png" <<'PY'
import sys; from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size
assert w == 5 * 200 and h == 200, (w, h)
sil = im.crop((4 * 200, 0, 5 * 200, 200)); px = list(sil.getdata())
black = sum(1 for p in px if max(p) < 30); white = sum(1 for p in px if min(p) > 225)
assert black > 2000 and white > 2000 and black + white > 0.97 * len(px), (black, white, len(px))
PY
  then ok "turntable: 5 panels, silhouette is black-on-white"; else bad "turntable panels" "panel/silhouette check failed"; fi
  hw=$(echo "$out" | sed -n 's/real size: \([0-9.]*\) m wide.*/\1/p')
  if python3 -c "import sys; v=float('${hw:-0}'); sys.exit(0 if 2.0 <= v <= 20.0 else 1)"; then
    ok "turntable real size is the hero (${hw} m), not the 80 m ground"
  else
    bad "turntable size" "width '${hw:-missing}' m is not the hero"
  fi
else
  bad "turntable" "rc $rc: $out"
fi

# 3. Misuse guards fire with a clear message.
mkdir -p "$T/bin"
printf '#!/bin/sh\necho "OpenGL renderer string: NVIDIA GeForce RTX"\n' > "$T/bin/glxinfo"
chmod +x "$T/bin/glxinfo"
out=$(PATH="$T/bin:$PATH" python3 tools/preview.py template/main.tscn --size 100 --out "$T/guard.png" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -qi "not llvmpipe"; } && ok "misuse guard refuses a non-llvmpipe renderer" \
  || bad "renderer guard" "rc $rc: $out"
out=$(python3 tools/render.py template/main.tscn --res 3840x2160 --frames 1 --out "$T/x.mp4" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "above 1080p"; } && ok "misuse guard refuses --res 3840x2160" \
  || bad "res guard" "rc $rc: $out"

# 4. Missing input errors clearly and names the file.
out=$(python3 tools/turntable.py "$T/nope.tscn" --node X --out "$T/z.png" 2>&1); rc=$?
{ [ $rc -ne 0 ] && echo "$out" | grep -q "nope.tscn"; } && ok "missing input names the file" \
  || bad "missing input" "rc $rc: $out"

# 5. Headless inspect prints measurable values.
out=$(python3 tools/inspect.py template/main.tscn 2>&1); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "real size" && echo "$out" | grep -q "camera Cam"; } \
  && ok "inspect prints real size and camera" || bad "inspect" "rc $rc: $out"

# 6. Headless logic checks (voxel builder, pagoda, controller feel).
out=$("$GODOT" --headless --path . --script res://tests/check.gd 2>&1); rc=$?
{ [ $rc -eq 0 ] && echo "$out" | grep -q "CHECK PASS"; } \
  && ok "headless logic checks ($(echo "$out" | grep -c 'CHECK PASS') passed)" \
  || bad "headless logic" "rc $rc: $out"

# 7. A short CPU render to MP4 (the video path).
out=$(python3 tools/render.py template/main.tscn --frames 2 --res 320x180 --out "$T/clip.mp4" 2>&1); rc=$?
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$T/clip.mp4" 2>/dev/null)
if [ $rc -eq 0 ] && [ -s "$T/clip.mp4" ] && python3 -c "import sys;sys.exit(0 if abs(float('${d:-0}')-0.0833)<0.05 else 1)"; then
  ok "render.py -> clip.mp4 (2 frames, ${d}s)"
else
  bad "mp4 render" "rc $rc dur '${d:-none}': $out"
fi

echo "----"
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || echo "SOME TESTS FAILED"
exit $fail
