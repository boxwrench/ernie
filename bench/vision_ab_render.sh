#!/usr/bin/env bash
# Render every A/B output with the same headless Chrome settings for the report: <outdir>/shots/<run>.png
set -u
OUT="$(realpath "$1")"; mkdir -p "$OUT/shots"
shot() {  # run file width height
  local f="$OUT/runs/$1/$2"; [ -f "$f" ] || { echo "missing $f"; return; }
  local prof; prof=$(mktemp -d)
  google-chrome --headless=new --disable-gpu --no-first-run --hide-scrollbars --user-data-dir="$prof" \
    --window-size="$3,$4" --virtual-time-budget=3000 --screenshot="$OUT/shots/$1.png" "file://$f" > /dev/null 2>&1
  rm -rf "$prof"; echo "$1 -> shots/$1.png"
}
for r in pagoda_A pagoda_B pagoda_B_timeout25; do shot $r pagoda.html 1024 768; done
for r in html_A html_B; do shot $r index.html 1280 2200; done
for r in svg_A svg_B; do shot $r pelican.svg 800 600; done
