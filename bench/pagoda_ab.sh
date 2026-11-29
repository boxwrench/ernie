#!/usr/bin/env bash
# The owner's original voxel pagoda one-shot (dsh session 035ce058, 2026-11-27), A = no vision tools, B = vision tools. Fresh dsh session per run.
# Vision is inserted by ~/.dsh/cordis.patch.yml, so A turns it off with novision.cordis.yml.
# Isolation: the dsh sandbox can read the whole disk, and in E043 run B found run A in a sibling directory and reused it. So each run works in
# an empty, randomly named directory with no siblings (~/bench-iso/<random>/work); results are moved to OUT only after the run ends.
# Run detached: systemd-run --user --unit=pagoda-ab bash bench/pagoda_ab.sh data/run/<dir>     (RUNS="pagoda_B" for one arm)
set -u
OUT="$(realpath -m "$1")"; mkdir -p "$OUT"
NOVIS="$HOME/ernie/tools/vision_mcp/novision.cordis.yml"
# B is the owner's prompt verbatim; A is the same prompt with the vision clause taken out.
PROMPT_B="create a 3d voxel pagoda, you can call vision to observe and adjust.  make the best possible scen you can that is striking and beautiful in 3d"
PROMPT_A="create a 3d voxel pagoda.  make the best possible scen you can that is striking and beautiful in 3d"
for r in ${RUNS:-pagoda_A pagoda_B}; do
  iso="$HOME/bench-iso/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d"
  case $r in pagoda_A) args=(--patch "$NOVIS"); prompt="$PROMPT_A";; pagoda_B) args=(); prompt="$PROMPT_B";; esac
  echo "=== $r $(date +%T) in $d" | tee -a "$OUT/progress.log"
  t0=$(date +%s)
  (cd "$d" && timeout "${RUN_TIMEOUT:-3600}" "$HOME/.local/bin/dsh" --profile headless "${args[@]}" --json \
     --permission-mode workspace-write --approval-policy never "$prompt" > events.jsonl 2> stderr.log)
  echo "$r exit $? wall $(( $(date +%s) - t0 ))s" | tee "$d/wall.txt" | tee -a "$OUT/progress.log"
  echo "$d" > "$d/workdir.txt"
  rm -rf "$OUT/$r"; mv "$d" "$OUT/$r"; rmdir "$iso"
done
echo "=== done $(date +%T)" | tee -a "$OUT/progress.log"
