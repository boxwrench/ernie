#!/usr/bin/env bash
# Voxel film (owner-approved prompt, inspired by a 44 s voxel pagoda film). Isolated workspace, vision tools on, 4 h cap.
# Waits for the video chain to finish. Run detached: systemd-run --user --unit=voxel-film bash bench/studio/film_run.sh
set -u
while systemctl --user is-active -q video-chain; do sleep 60; done
OUT=$HOME/ernie/data/run/v2-film; mkdir -p "$OUT"
iso="$HOME/bench-iso/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d"
read -r -d '' PROMPT <<'P'
Make a voxel film: a fantastical, epic animated sequence about a pagoda, built as a three.js web page and rendered to an MP4.

Think of it as a short film, not a diorama. It should have a story told in beats — something arrives or awakens, the world transforms, the pagoda is revealed or raised, a spectacular climax, and an ending that resolves (or loops back to the first frame). Make it mythic and lavish: dramatic light changes, water, fire, weather, creatures, particles — whatever serves your story. Dense, high-detail voxel construction, with real architectural detail on the pagoda (tiers, brackets, upturned eaves, finial) and a living environment around it.

Requirements:
- 30–45 seconds, driven by a single timeline: every event and camera move is a function of time `t`, so any moment can be rendered exactly by seeking to it (no wall-clock animation). Expose `window.__seek(t)`.
- An authored cinematic camera with multiple shots/moves; free orbit as an option.
- Render the final film to `film.mp4` (1280×720 or larger, 30 fps) by seeking frame by frame in headless Chrome and encoding with ffmpeg. Also save a poster frame from the climax.
- Check your work as you go: render keyframes from the timeline and look at them (you can use the vision tools), and fix what doesn't read.

Plan the story and the shot list before you build. Write `README.md` with the beat sheet (time → event → camera), how to watch and re-render it, and an honest note on what turned out well and what didn't.
P
echo "=== film $(date +%T) in $d" | tee -a "$OUT/progress.log"
t0=$(date +%s)
(cd "$d" && timeout 14400 "$HOME/.local/bin/dsh" --profile headless --json --permission-mode workspace-write --approval-policy never "$PROMPT" \
   > events.jsonl 2> stderr.log)
echo "film exit $? wall $(( $(date +%s) - t0 ))s" | tee "$d/wall.txt" | tee -a "$OUT/progress.log"
echo "$d" > "$d/workdir.txt"; rm -rf "$OUT/film"; mv "$d" "$OUT/film"; rmdir "$iso"
