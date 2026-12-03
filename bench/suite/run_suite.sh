#!/usr/bin/env bash
# Pagoda bench suite: voxel scene -> video pipeline -> voxel film, for any model dsh can drive. Method: bench/suite/BENCH.md.
#
#   MODEL=models/ernie-5.5-local.cordis.yml LABEL=ernie55-htr-v2 bash bench/suite/run_suite.sh            # all arms
#   ARMS="voxel_vision video_free" MODEL=... LABEL=... bash bench/suite/run_suite.sh                        # a subset
#
# Run it detached so a long suite survives the terminal: systemd-run --user --unit=suite-<label> --setenv=MODEL=... \
#   --setenv=LABEL=... --working-directory=$HOME/ernie bash bench/suite/run_suite.sh
#
# Every arm is one fresh dsh session in an empty, randomly named directory with no siblings (~/bench-iso/<random>/work):
# the dsh sandbox can read the whole disk, and in an earlier run one arm found and reused a sibling arm's finished files.
# Results move to data/run/suite/<label>-<date>/<arm>/ when the arm ends. Arms run one at a time (one model, one GPU).
set -u
SUITE="$(cd "$(dirname "$0")" && pwd)"; HERE="$SUITE/../.."
MODEL="$(realpath "${MODEL:?set MODEL to a models/*.cordis.yml patch}")"
LABEL="${LABEL:?set LABEL, e.g. ernie55-htr-v2}"
ALL="voxel_novision voxel_vision video_medium video_free video_strict film"
ARMS="${ARMS:-$ALL}"
OUT="${OUT:-$HERE/data/run/suite/$LABEL-$(date +%Y%m%d-%H%M)}"; mkdir -p "$OUT"
DSH="${DSH:-$HOME/.local/bin/dsh}"; NOVIS="$HERE/tools/vision_mcp/novision.cordis.yml"
log(){ echo "$*" | tee -a "$OUT/progress.log"; }

preflight(){
  local ok=1
  "$DSH" --profile headless --patch "$MODEL" --dump-config >/dev/null 2>&1 || { log "PREFLIGHT model patch does not compose"; ok=0; }
  case " $ARMS " in *video_*)
    curl -sf -m5 127.0.0.1:30198/health | grep -q ready || { log "PREFLIGHT H3 :30198 not ready"; ok=0; }
    curl -sf -m5 127.0.0.1:8193/system_stats >/dev/null || { log "PREFLIGHT MOSS :8193 not reachable"; ok=0; };; esac
  case " $ARMS " in *voxel_vision*|*video_*|*film*)
    curl -sf -m5 127.0.0.1:52625/v1/models >/dev/null || { log "PREFLIGHT vision model :52625 not reachable"; ok=0; };; esac
  [ $ok = 1 ] || { log "preflight failed; fix the services above (or set SKIP_PREFLIGHT=1)"; [ "${SKIP_PREFLIGHT:-0}" = 1 ] || exit 1; }
}

arm_setup(){  # sets: prompt, extra (dsh args), cap (s); copies task files into $1
  local d=$1 a=$2; extra=(); cap=10800
  case $a in
    voxel_novision) prompt="$(cat "$SUITE/tasks/voxel/prompt_novision.txt")"; extra=(--patch "$NOVIS");;
    voxel_vision)   prompt="$(cat "$SUITE/tasks/voxel/prompt_vision.txt")";;
    video_medium|video_free|video_strict)
      cp "$SUITE/tasks/video/BRIEF_${a#video_}.md" "$d/BRIEF.md"; cp "$SUITE/tasks/video/TOOLS.md" "$d/TOOLS.md"
      prompt="$(cat "$SUITE/tasks/video/launch.txt")";;
    film)           prompt="$(cat "$SUITE/tasks/film/prompt.txt")"; cap=14400;;
    lighthouse)     prompt="$(cat "$SUITE/tasks/lighthouse/prompt.txt")"; cap=3600;;   # grade: lighthouse_check.py
    *) log "unknown arm $a"; return 1;;
  esac
  [ -n "${CAP:-}" ] && cap=$CAP; return 0
}

[ "${SKIP_PREFLIGHT:-0}" = 1 ] || preflight
cp "$MODEL" "$OUT/model.cordis.yml"
log "=== suite $LABEL  model patch $(sha256sum "$MODEL" | cut -c1-12)  dsh $("$DSH" --version 2>/dev/null | head -1)  arms: $ARMS"
for a in $ARMS; do
  iso="$HOME/bench-iso/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d"
  arm_setup "$d" "$a" || { rm -rf "$iso"; continue; }
  if [ "${GUIDE:-0}" = 1 ]; then GD="$SUITE/capability/${GUIDE_DIR:-guidance_v3}"; cp "$GD/AGENTS.md" "$d/"; cp -r "$GD/toolkit" "$d/"; fi
  log "=== $a $(date +%T) in $d (cap ${cap}s)"
  t0=$(date +%s)
  (cd "$d" && timeout "$cap" "$DSH" --profile headless --patch "$MODEL" "${extra[@]}" --json \
     --permission-mode workspace-write --approval-policy never "$prompt" > events.jsonl 2> stderr.log)
  rc=$?; t1=$(date +%s)
  sid=$(head -1 "$d/events.jsonl" 2>/dev/null | grep -o 'session-[0-9a-f-]*' || true)
  printf '{"arm":"%s","label":"%s","exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"workdir":"%s","session":"%s"}\n' \
    "$a" "$LABEL" $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) "$d" "$sid" > "$d/run.json"
  log "$a exit $rc wall $((t1-t0))s"
  find "$d" -type d \( -name squashfs-root -o -name .venv -o -name __pycache__ \) -prune -exec rm -rf {} + 2>/dev/null   # tool copies, not results
  rm -rf "$OUT/$a"; mv "$d" "$OUT/$a"; rmdir "$iso"
done
log "=== done $(date +%T); analyse with: python3 bench/suite/analyze.py $OUT"
