#!/usr/bin/env bash
# Single-prompt A/B of ERNIE (dsh headless) without / with NPU vision tools (tools/vision_mcp). Every run is a fresh
# dsh session in its own empty directory, so no run sees another's context. Usage: bash bench/vision_ab.sh <outdir> [run ...]
set -u
OUT="$(realpath "$1")"; shift
IMG="$OUT/images"
PATCH="$HOME/ernie/tools/vision_mcp/vision.cordis.yml"
CHECK="You cannot see, but you have vision tools: render your file with them and check it visually, then fix anything that looks wrong before you finish."
PAGODA="Create a single self-contained file pagoda.html that draws a pixel-art scene of a Japanese pagoda on an HTML canvas: a five-tiered pagoda with red walls and dark curved roofs, cherry blossom trees, a stone path, a sunset gradient sky with a sun and a few clouds, and a pond reflecting the pagoda. Use a chunky pixel grid (each art pixel at least 4x4 screen pixels). No external assets."
HTML="Create a single self-contained file index.html: a landing page for a fictional bakery called Golden Crumb, with a hero section, three product cards with prices, an opening-hours table and a footer. HTML and CSS only, responsive, no external assets."
SVG="Create a file pelican.svg: an SVG image of a pelican riding a bicycle."
declare -A PROMPT=(
  [d_photo]="Look at the image file photo.jpg in the current directory and tell me what it shows."
  [d_screenshot]="Look at the image file screenshot.png in the current directory and tell me what it shows."
  [d_chart]="Look at the image file chart.png in the current directory and tell me what it shows, including the numbers."
  [pagoda_A]="$PAGODA" [pagoda_B]="$PAGODA $CHECK"
  [html_A]="$HTML" [html_B]="$HTML $CHECK"
  [svg_A]="$SVG" [svg_B]="$SVG $CHECK"
)
RUNS="${*:-d_photo d_screenshot d_chart pagoda_A pagoda_B html_A html_B svg_A svg_B}"
for r in $RUNS; do
  d="$OUT/runs/$r"; rm -rf "$d"; mkdir -p "$d"
  case $r in d_photo) cp "$IMG/photo.jpg" "$d/";; d_screenshot) cp "$IMG/screenshot.png" "$d/";; d_chart) cp "$IMG/chart.png" "$d/";; esac
  vis=(); [[ $r == d_* || $r == *_B ]] && vis=(--patch "$PATCH")
  echo "=== $r $(date +%T)"
  t0=$(date +%s)
  (cd "$d" && timeout "${RUN_TIMEOUT:-1500}" dsh --profile headless "${vis[@]}" --json --permission-mode workspace-write --approval-policy never \
     "${PROMPT[$r]}" > events.jsonl 2> stderr.log)
  echo "exit $? wall $(( $(date +%s) - t0 ))s" | tee "$d/wall.txt"
done
