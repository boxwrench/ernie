#!/usr/bin/env bash
# Tool tests: missing __seek, a throwing __seek mid-render, and a good page end to end.
cd "$(dirname "$0")/.."; T=$(mktemp -d); fail=0
out=$(python3 tools/preview.py tests/broken.html --out $T/p.png 2>&1); rc=$?
[ $rc -ne 0 ] && grep -q "window.__seek missing" <<<"$out" && echo "PASS missing __seek" || { echo "FAIL missing __seek (rc $rc): $out"; fail=1; }
out=$(python3 tools/render_film.py tests/throws.html --fps 10 --w 320 --h 180 --out $T/t.mp4 --force 2>&1); rc=$?
[ $rc -ne 0 ] && grep -q "frame 11" <<<"$out" && grep -q "boom at 1.10" <<<"$out" && echo "PASS throw names frame and error" || { echo "FAIL throw (rc $rc): $out"; fail=1; }
out=$(python3 tools/render_film.py tests/ok.html --fps 10 --w 320 --h 180 --out $T/ok.mp4 --poster 1 --force 2>&1); rc=$?
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $T/ok.mp4 2>/dev/null)
[ $rc -eq 0 ] && [ -f $T/poster.png ] && python3 -c "import sys; sys.exit(0 if abs(float('$d' or 0)-2.0)<0.15 else 1)" && grep -q "s/frame" <<<"$out" && echo "PASS ok.html renders 2.0 s with poster and timing" || { echo "FAIL ok render (rc $rc, dur $d): $out"; fail=1; }
out=$(python3 tools/preview.py tests/ok.html --out $T/sheet.png 2>&1); rc=$?
[ $rc -eq 0 ] && [ -s $T/sheet.png ] && echo "PASS preview sheet" || { echo "FAIL preview: $out"; fail=1; }
rm -rf $T; exit $fail
