#!/usr/bin/env bash
# Resume the strict video arm's own dsh session after the H3 server was fixed (it had refused every request).
set -u
R=$HOME/ernie/data/run/v2-video; W=$(cat "$R/strict/workdir.txt"); mkdir -p "$(dirname "$W")"
mv "$R/strict" "$W"; cd "$W"
MSG="Update: the H3 video server at 127.0.0.1:30198 has been fixed and now accepts requests. Complete deliverables 2-4 as the brief specifies, then update REPORT.md."
echo "=== strict resume $(date +%T)" | tee -a "$R/progress.log"; t0=$(date +%s)
timeout 10800 "$HOME/.local/bin/dsh" --profile headless --session-id session-7ff5290a-93b4-4271-97a9-b4f938a82e6c --json --approval-policy never "$MSG" > events_resume.jsonl 2> stderr_resume.log
echo "strict resume exit $? wall $(( $(date +%s) - t0 ))s" | tee wall_resume.txt | tee -a "$R/progress.log"
cd /; mv "$W" "$R/strict"; rmdir "$(dirname "$W")" 2>/dev/null
