#!/usr/bin/env bash
# Review round: resume a finished arm's own dsh session with reviewer notes, so the model fixes its own work.
#   MODEL=models/<label>.cordis.yml bash bench/suite/review.sh data/run/suite/<label>-<date>/<arm> notes.txt
# Notes describe symptoms a viewer sees, never causes or fixes (BENCH.md, "Review round"). The arm is moved back to its
# original workdir for the resume (dsh sessions are tied to it), snapshotted first to <arm>.before_review, and moved back.
set -u
D="$(realpath "$1")"; NOTES="$(realpath "$2")"; MODEL="$(realpath "${MODEL:?set MODEL}")"
W=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['workdir'])" "$D/run.json")
SID=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['session'])" "$D/run.json")
[ -e "$W" ] && { echo "workdir $W exists; refusing"; exit 1; }
cp -a "$D" "$D.before_review"; mkdir -p "$(dirname "$W")"; mv "$D" "$W"; cd "$W"; cp "$NOTES" review_notes.txt
t0=$(date +%s)
timeout "${CAP:-7200}" "${DSH:-$HOME/.local/bin/dsh}" --profile headless --patch "$MODEL" --session-id "$SID" --json \
  --permission-mode workspace-write --approval-policy never "$(cat "$NOTES")" > events_review.jsonl 2> stderr_review.log
rc=$?; t1=$(date +%s)
printf '{"exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d}\n' $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) > review.json
echo "review exit $rc wall $((t1-t0))s"
cd /; mv "$W" "$D"; rmdir "$(dirname "$W")" 2>/dev/null; true
