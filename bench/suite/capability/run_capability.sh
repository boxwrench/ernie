#!/usr/bin/env bash
# Capability benches (CAD, Blender, Godot): one fresh dsh session per arm in an isolated dir, then the hidden grader.
# Method: CAPABILITY.md. Default order is quickest to longest expected.
#   MODEL=bench/suite/models/<m>.cordis.yml LABEL=<label> [ARMS="..."] [VARIANT=vision|blind|look] bash bench/suite/capability/run_capability.sh
# VARIANT (the vision A/B): vision = vision tools available throughout (default); blind = no vision tools;
# look = no vision tools while building, then look/look_round.sh renders standard views, resumes the session with vision
# on, and re-grades (CAD and Blender arms; Godot arms run as blind).
# GUIDE=1 copies guidance/AGENTS.md (dsh loads it as workspace instructions) and guidance/toolkit/ into each work dir.
# Reasoning effort comes from the MODEL patch (models/ernie-5.5-local-medium.cordis.yml for medium).
set -u
CAP_DIR="$(cd "$(dirname "$0")" && pwd)"; SUITE="$CAP_DIR/.."; ROOT="$(cd "$SUITE/../.." && pwd)"
MODEL="$(realpath "${MODEL:?set MODEL}")"; LABEL="${LABEL:?set LABEL}"
ALL="cad_t1 cad_sc_t1 bl_t1 gd_t1 bl_fix cad_t2 cad_sc_t2 bl_t2 gd_t2 cad_t3 cad_sc_t3 gd_t3 bl_t3"
ARMS="${ARMS:-$ALL}"; OUT="${OUT:-$ROOT/data/run/capability/$LABEL-$(date +%Y%m%d-%H%M)}"; mkdir -p "$OUT"
VARIANT="${VARIANT:-vision}"; NOVIS="$ROOT/tools/vision_mcp/novision.cordis.yml"
DSH="${DSH:-$HOME/.local/bin/dsh}"; PY="${PY:-$HOME/.venvs/bench/bin/python}"; export GODOT="${GODOT:-godot}"
log(){ echo "$*" | tee -a "$OUT/progress.log"; }
SC_PATCH="$OUT/solidcraft.cordis.yml"; sed "s#@TOOLS@#$ROOT/tools#" "$ROOT/tools/solidcraft_mcp/solidcraft.cordis.yml.in" > "$SC_PATCH"

ENV_NOTE="Environment: Linux. On PATH: blender (5.2 LTS), godot (4.7.2 stable), openscad (2021.01), python3, ffmpeg. \
Work in the current folder. System RAM is tight (a few GB free; the model server uses most of it). Render on the CPU \
only, with Cycles on the CPU device (no EEVEE, no GPU): GPU rendering on this machine can crash the model server."

arm_setup(){  # sets prompt, extra, cap, grade
  local d=$1 a=$2 t; extra=(); grade=""
  case $a in
    cad_t1|cad_sc_t1) t=t1_bracket; cap=2700;;  cad_t2|cad_sc_t2) t=t2_enclosure; cap=7200;;  cad_t3|cad_sc_t3) t=t3_pagoda; cap=10800;;
    bl_t1) t=t1_spec; cap=2700;; bl_fix) t=fix; cap=3600;; bl_t2) t=t2_generator; cap=7200;; bl_t3) t=t3_shot; cap=10800;;
    gd_t1) t=t1_controller; cap=2700;; gd_t2) t=t2_game; cap=7200;; gd_t3) t=t3_pagoda; cap=10800;;
    *) log "unknown arm $a"; return 1;;
  esac
  case $a in
    cad_sc_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/ENGINE_solidcraft.md")"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")"
              extra=(--patch "$SC_PATCH"); cp "$ROOT/tools/solidcraft_mcp/sync_solidcraft.sh" "$d/";;
    cad_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")";;
    bl_*)  prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/blender/tasks/$t.md")"
           [ $a = bl_fix ] && blender -b --factory-startup -P "$CAP_DIR/blender/hidden/make_broken.py" -- "$d/broken.blend" >/dev/null 2>&1;;
    gd_*)  prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/godot/tasks/$t.md")";;
  esac
  case $a in
    cad_t1|cad_sc_t1) grade="$PY $CAP_DIR/cad/hidden/check_cad.py bracket";;  cad_t2|cad_sc_t2) grade="$PY $CAP_DIR/cad/hidden/check_cad.py enclosure";;
    cad_t3|cad_sc_t3) grade="$PY $CAP_DIR/cad/hidden/check_cad.py pagoda";;
    bl_t1) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t1";;
    bl_t2) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t2";;
    bl_fix) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- fix";;
    gd_t1) grade="bash $CAP_DIR/godot/hidden/check_godot.sh controller";; gd_t2) grade="bash $CAP_DIR/godot/hidden/check_godot.sh game";;
    gd_t3) grade="bash $CAP_DIR/godot/hidden/check_godot.sh pagoda";;
  esac
  look_extra=("${extra[@]}")  # the look round keeps the engine patches but gets vision back
  case $VARIANT in blind|look) extra+=(--patch "$NOVIS");; esac
  [ -n "${CAP:-}" ] && cap=$CAP; return 0
}

curl -sf -m5 127.0.0.1:8000/v1/models >/dev/null || { log "model server :8000 not reachable"; exit 1; }
cp "$MODEL" "$OUT/model.cordis.yml"
log "=== capability $LABEL  variant: $VARIANT  arms: $ARMS"
for a in $ARMS; do
  iso="$HOME/bench-iso/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d"
  arm_setup "$d" "$a" || { rm -rf "$iso"; continue; }
  [ "${GUIDE:-0}" = 1 ] && { GD="$CAP_DIR/${GUIDE_DIR:-guidance}"; cp "$GD/AGENTS.md" "$d/"; cp -r "$GD/toolkit" "$d/"; }
  free_mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  log "=== $a $(date +%T) in $d (cap ${cap}s, MemAvailable ${free_mb} MB)"
  t0=$(date +%s)
  (cd "$d" && timeout "$cap" "$DSH" --profile headless --patch "$MODEL" "${extra[@]}" --json \
     --permission-mode workspace-write --approval-policy never "$prompt" > events.jsonl 2> stderr.log)
  rc=$?
  # max-tokens ends a dsh headless session; treat it as a step boundary: resume with "Continue." while time remains
  conts=0
  while [ $rc = 1 ] && [ $conts -lt "${MAX_CONTINUES:-5}" ] && tail -n 3 "$d/events.jsonl" "$d"/events_cont_*.jsonl 2>/dev/null | grep -q '"max-tokens"'; do
    last=$(ls -t "$d"/events.jsonl "$d"/events_cont_*.jsonl 2>/dev/null | head -1)
    grep -q '"max-tokens"' <(tail -n 3 "$last") || break
    left=$(( cap - ($(date +%s) - t0) )); [ $left -gt 120 ] || break
    sid0=$(grep -o 'session-[0-9a-f-]*' "$d/events.jsonl" | head -1); conts=$((conts+1))
    log "   $a: max-tokens stop; continuation $conts (${left}s left)"
    (cd "$d" && timeout "$left" "$DSH" --profile headless --patch "$MODEL" "${extra[@]}" --session-id "$sid0" --json \
       --permission-mode workspace-write --approval-policy never "Continue." > "events_cont_$conts.jsonl" 2>> stderr.log)
    rc=$?
  done
  t1=$(date +%s)
  [ -f "$d/sync_solidcraft.sh" ] && (cd "$d" && bash sync_solidcraft.sh >/dev/null 2>&1)
  sid=$(head -1 "$d/events.jsonl" 2>/dev/null | grep -o 'session-[0-9a-f-]*' || true)
  tools="local"; case $a in cad_sc_*) tools="solidcraft 0.52 MCP on nautilus via ssh";; esac
  printf '{"arm":"%s","label":"%s","variant":"%s","exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"workdir":"%s","session":"%s","mem_available_mb_at_start":%d,"tools":"%s","continues":%d,"guide":%s,"effort":"%s"}\n' \
    "$a" "$LABEL" "$VARIANT" $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) "$d" "$sid" "$free_mb" "$tools" $conts $([ "${GUIDE:-0}" = 1 ] && echo true || echo false) "$(grep -o 'reasoningEffort: [a-z]*' "$MODEL" | cut -d' ' -f2)" > "$d/run.json"
  find "$d" -type d \( -name squashfs-root -o -name .venv -o -name __pycache__ \) -prune -exec rm -rf {} + 2>/dev/null   # tool copies, not results
  rm -rf "$OUT/$a"; mv "$d" "$OUT/$a"; rmdir "$iso"
  log "$a exit $rc wall $((t1-t0))s"
  if [ -n "$grade" ]; then  # hidden grader, only after the arm is over and moved out of reach
    $grade "$OUT/$a" > "$OUT/$a/grade.log" 2>&1; log "   grade: $(grep -E 'passed' "$OUT/$a/grade.log" | tail -1)"
  fi
  if [ "$VARIANT" = look ]; then
    case $a in cad_*) lm=cad;; bl_*) lm=blend;; *) lm="";; esac
    if [ -n "$lm" ] && [ -n "$grade" ]; then
      log "   look round $(date +%T)"
      MODEL="$MODEL" bash "$CAP_DIR/look/look_round.sh" "$OUT/$a" $lm "$grade" "${look_extra[@]}" >> "$OUT/progress.log" 2>&1
    fi
  fi
done
log "=== done $(date +%T)"
