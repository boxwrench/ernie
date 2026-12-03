#!/usr/bin/env bash
# v2 tool tests: proxy cuts, the refinement gate on full renders, turntable + silhouette, fromProfiles.
cd "$(dirname "$0")/.."; T=$(mktemp -d); fail=0
cp tests/ok.html $T/ok.html; mkdir -p $T/lib && cp -r lib/* $T/lib/ 2>/dev/null; sed -i 's#\.\./lib#./lib#g' $T/ok.html
ok(){ echo "PASS $1"; }; bad(){ echo "FAIL $1: $2"; fail=1; }
out=$(python3 tools/render_film.py $T/ok.html --proxy 2>&1); rc=$?
wh=$(ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate -of csv=p=0 $T/proxy.mp4 2>/dev/null)
[ $rc -eq 0 ] && [ "$wh" = "640,360,12/1" ] && ok "proxy is 640x360 at 12 fps" || bad proxy "rc $rc wh '$wh' $out"
out=$(python3 tools/render_film.py $T/ok.html --fps 10 --w 320 --h 180 --out $T/full.mp4 2>&1); rc=$?
[ $rc -ne 0 ] && grep -q "Pass 3:" <<<"$out" && [ ! -f $T/full.mp4 ] && ok "full render refused without 3 passes" || bad gate "rc $rc $out"
printf '# Plan\nPass 1: fixed tail\n- Pass 2: rim light\nPass 3: horizon\n' > $T/PLAN.md
out=$(python3 tools/render_film.py $T/ok.html --fps 10 --w 320 --h 180 --out $T/full.mp4 2>&1); rc=$?
[ $rc -eq 0 ] && [ -f $T/full.mp4 ] && ok "full render runs after 3 passes" || bad gate-pass "rc $rc $out"
rm $T/PLAN.md $T/full.mp4
out=$(python3 tools/render_film.py $T/ok.html --fps 10 --w 320 --h 180 --out $T/full.mp4 --force 2>&1); rc=$?
[ $rc -eq 0 ] && [ -f $T/full.mp4 ] && ok "--force overrides the gate" || bad force "rc $rc $out"
out=$(python3 tools/turntable.py tests/hero_cube.js --out $T/tt.png 2>&1); rc=$?
[ $rc -eq 0 ] && python3 - $T/tt.png <<'PY' && ok "turntable: 5 panels, last is a black silhouette on white" || bad turntable "rc $rc $out"
import sys; from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size
assert w == 5 * 400 and h == 400, (w, h)
sil = im.crop((4 * 400, 0, 5 * 400, 400)); px = list(sil.getdata())
black = sum(1 for p in px if max(p) < 30); white = sum(1 for p in px if min(p) > 225)
assert black > 2000 and white > 2000 and black + white > 0.97 * len(px), (black, white, len(px))
PY
out=$(python3 tools/turntable.py template/heroes/turtle.js --out $T/tm.png 2>&1); rc=$?
[ $rc -eq 0 ] && grep -q "motion strip" <<<"$out" && python3 -c "
from PIL import Image; im=Image.open('$T/tm.png'); assert im.size==(2000,800), im.size" && ok "turntable adds a motion strip for a posed hero" || bad motion "rc $rc $out"
out=$(python3 tools/turntable.py tests/hero_cube.js --out $T/tc.png 2>&1)
grep -q "static" <<<"$out" && ok "turntable reports a hero without pose(t) as static" || bad static "$out"
out=$(python3 tools/turntable.py tests/nope.js --out $T/tt2.png 2>&1); rc=$?
[ $rc -ne 0 ] && grep -qi "nope.js" <<<"$out" && ok "turntable names a missing module" || bad turntable-missing "rc $rc $out"
out=$(python3 tools/render_film.py $T/ok.html --fps 10 --w 320 --h 180 --out $T/par.mp4 --force --workers 3 2>&1); rc=$?
n=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $T/par.mp4 2>/dev/null)
[ $rc -eq 0 ] && [ "$n" = 20 ] && grep -q "3 workers" <<<"$out" && ok "--workers 3 renders all 20 frames" || bad workers "rc $rc n '$n' $out"
out=$(python3 tools/render_film.py $T/ok.html --fps 10 --out $T/def.mp4 --force 2>&1)
wh=$(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 $T/def.mp4 2>/dev/null)
[ "$wh" = "854,480" ] && ok "default resolution is 854x480" || bad default-res "'$wh' $out"
out=$(python3 tools/selftest.py 2>&1); [ "$out" = ok ] && ok "helpers incl. fromProfiles" || bad selftest "$out"
rm -rf $T; exit $fail
