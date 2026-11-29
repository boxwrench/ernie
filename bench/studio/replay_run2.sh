#!/usr/bin/env bash
# Replay ERNIE's exact run-2 H3 requests (prompts, sizes, frames, seeds, references copied from run-2 events.jsonl)
# to separate model behaviour from orchestration. Output: data/run/studio-ernie/replay/
set -u
S=$HOME/ernie/data/run/studio-ernie; O=$S/replay; mkdir -p "$O"; cd "$S"
H=http://127.0.0.1:30198/v1/videos/generations
call(){ # name prompt w h frames seed ref
  t0=$(date +%s.%N)
  curl -sS -D "$O/$1.headers" -o "$O/$1.mp4" -X POST $H --form-string "prompt=$2" -F width=$3 -F height=$4 -F num_frames=$5 -F seed=$6 -F "image=@$7"
  echo "$1 exit=$? wall=$(echo "$(date +%s.%N) - $t0" | bc)s" | tee -a "$O/replay.log"
}
call stage2_3s "Slow cinematic push-in on the five-story pagoda; the bronze wind bells under the eaves sway gently in the breeze, a few leaves drift across the mossy garden, soft overcast light, calm and steady camera, photorealistic documentary footage" 1280 704 73 7 pagoda_stage1.png
call stage3_explainer "Short documentary explainer about a Japanese five-story pagoda. The camera slowly tracks to the right and cranes up, revealing each tiered roof and the bronze wind bells; a calm narrator explains that a pagoda houses sacred relics, that its five stories represent earth, water, fire, wind and sky, and that the central shinbashira pillar lets the tower flex safely in earthquakes. Gentle breeze, distant temple bell, informative and serene tone, photorealistic" 1024 576 243 11 pagoda_stage3_ref.png
call stage4b_segment2 "Continuation of the pagoda explainer: the camera cranes upward and pulls back smoothly from the wooden eaves, revealing the full five-story pagoda standing against a soft overcast sky, bronze wind bells swaying, mist drifting between the pine trees; the narrator concludes that the tower has survived centuries of earthquakes and still keeps its relics safe. Calm, informative, photorealistic documentary footage" 1024 576 243 23 out/stage3_last.png
echo done | tee -a "$O/replay.log"
