#!/usr/bin/env bash
# Look round (arm C of the vision A/B): render standard views of a finished arm's deliverables, resume the arm's own
# session with vision tools on and look_prompt.md, then re-run the hidden grader. The pre-look state is kept in
# <arm>.before_look (with its grade.log), so the grader's before/after shows what looking changed.
#   MODEL=... bash look_round.sh <armdir> <cad|blend> "<grade command>" [extra dsh args...]
set -u
H="$(cd "$(dirname "$0")" && pwd)"; D="$(realpath "$1")"; MODE=$2; GRADE=$3; shift 3; EXTRA=("$@")
MODEL="$(realpath "${MODEL:?set MODEL}")"
W=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['workdir'])" "$D/run.json")
SID=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['session'])" "$D/run.json")
[ -e "$W" ] && { echo "workdir $W exists; refusing"; exit 1; }
blender -b --factory-startup -P "$H/render_views.py" -- "$D" "$MODE" "$D/views" > "$D/views_render.log" 2>&1
n=$(ls "$D/views" 2>/dev/null | wc -l); echo "views: $n"
rm -rf "$D.before_look"; cp -a "$D" "$D.before_look"
# hidden-grader byproducts must not be visible to the model during the look
rm -rf "$D/game/tests" "$D"/*_checks.json "$D/grade.log" "$D/godot_test.log" 2>/dev/null
mkdir -p "$(dirname "$W")"; mv "$D" "$W"; cd "$W"
t0=$(date +%s)
timeout "${CAP:-3600}" "${DSH:-$HOME/.local/bin/dsh}" --profile headless --patch "$MODEL" "${EXTRA[@]}" --session-id "$SID" --json \
  --permission-mode workspace-write --approval-policy never "$(cat "$H/look_prompt.md")" > events_look.jsonl 2> stderr_look.log
rc=$?; t1=$(date +%s)
[ -f sync_solidcraft.sh ] && bash sync_solidcraft.sh >/dev/null 2>&1
printf '{"exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"views":%d}\n' $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) $n > look.json
cd /; mv "$W" "$D"; rmdir "$(dirname "$W")" 2>/dev/null
$GRADE "$D" > "$D/grade_after_look.log" 2>&1
echo "look exit $rc wall $((t1-t0))s; before: $(grep passed "$D.before_look/grade.log" | tail -1); after: $(grep passed "$D/grade_after_look.log" | tail -1)"
