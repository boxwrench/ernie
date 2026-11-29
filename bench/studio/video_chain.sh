#!/usr/bin/env bash
# Video bench on v2: same five-stage pagoda task under three briefs (medium = run-2 BRIEF.md, free, strict), identical TOOLS.md.
# Each arm runs in a fresh dsh session in an empty, randomly named directory with no siblings (~/bench-iso/<random>/work), because the dsh
# sandbox can read the whole disk and an earlier A/B run reused a sibling run's files. Results move to OUT/<arm> after the run.
# Then (owner's order) the isolated pagoda B rerun, then the resume of the contaminated pagoda B.
# Run detached: systemd-run --user --unit=video-chain bash bench/studio/video_chain.sh
set -u
R=$HOME/ernie/data/run; OUT=$R/v2-video; mkdir -p "$OUT"
TOOLS=$R/studio-ernie/TOOLS.md
declare -A BRIEF=([medium]=$R/studio-ernie/BRIEF.md [free]=$R/studio-ab/free/BRIEF.md [strict]=$R/studio-ab/strict/BRIEF.md)
PROMPT="Read BRIEF.md and TOOLS.md in this directory, then carry out the brief. Work autonomously; nobody will answer questions during the run."
for arm in ${ARMS:-medium free strict}; do
  iso="$HOME/bench-iso/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d"
  cp "${BRIEF[$arm]}" "$d/BRIEF.md"; cp "$TOOLS" "$d/TOOLS.md"
  echo "=== $arm $(date +%T) in $d" | tee -a "$OUT/progress.log"
  t0=$(date +%s)
  (cd "$d" && timeout "${RUN_TIMEOUT:-10800}" "$HOME/.local/bin/dsh" --profile headless --json --approval-policy never "$PROMPT" \
     > events.jsonl 2> stderr.log)
  echo "$arm exit $? wall $(( $(date +%s) - t0 ))s" | tee "$d/wall.txt" | tee -a "$OUT/progress.log"
  echo "$d" > "$d/workdir.txt"
  rm -rf "$OUT/$arm"; mv "$d" "$OUT/$arm"; rmdir "$iso"
done
[ "${PAGODA_AFTER:-1}" = 1 ] || exit 0
echo "=== pagoda B clean $(date +%T)" | tee -a "$OUT/progress.log"
RUNS=pagoda_B RUN_TIMEOUT=10800 bash "$HOME/ernie/bench/pagoda_ab.sh" "$R/v2-pagoda-clean"
echo "=== pagoda B contaminated resume $(date +%T)" | tee -a "$OUT/progress.log"
cd "$R/v2-pagoda/pagoda_B" && t0=$(date +%s) && timeout 5400 "$HOME/.local/bin/dsh" --profile headless \
  --session-id session-e50a493b-839b-4837-abbb-cff700e04b33 --json --permission-mode workspace-write --approval-policy never continue \
  > events_resume2.jsonl 2> stderr_resume2.log; echo "resume2 exit $? wall $(( $(date +%s) - t0 ))s" | tee wall_resume2.txt
echo "=== chain done $(date +%T)" | tee -a "$OUT/progress.log"
