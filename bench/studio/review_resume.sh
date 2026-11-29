#!/usr/bin/env bash
# Resume a finished bench run's own dsh session with review notes; the run fixes its own work. Waits for strict-resume first.
# Usage: review_resume.sh <run dir> <session id> <notes file> [<run dir> <session id> <notes file> ...]
set -u
while systemctl --user is-active -q strict-resume; do sleep 30; done
LOG=$HOME/ernie/data/run/v2-video/progress.log
while [ $# -ge 3 ]; do
  D=$1; SID=$2; NOTES=$3; shift 3
  W=$(cat "$D/workdir.txt"); mkdir -p "$(dirname "$W")"
  cp -a "$D" "$D.before_review"; rm -rf "$D.before_review/frames"
  mv "$D" "$W"; cd "$W"
  echo "=== review $(basename "$(dirname "$D")")/$(basename "$D") $(date +%T)" | tee -a "$LOG"; t0=$(date +%s)
  timeout 7200 "$HOME/.local/bin/dsh" --profile headless --session-id "$SID" --json --permission-mode workspace-write --approval-policy never "$(cat "$NOTES")" > events_review.jsonl 2> stderr_review.log
  echo "review $(basename "$D") exit $? wall $(( $(date +%s) - t0 ))s" | tee wall_review.txt | tee -a "$LOG"
  cd /; mv "$W" "$D"; rmdir "$(dirname "$W")" 2>/dev/null
done
echo "=== reviews done $(date +%T)" | tee -a "$LOG"
