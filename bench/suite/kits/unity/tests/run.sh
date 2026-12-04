#!/usr/bin/env bash
# Tests for the Unity kit, end to end on a throwaway project: create, open on the eGPU, build the example, turntable,
# check, capture, MCP tool list. Needs Unity 6000.3.30f1 + unity-cli signed in with an active licence. ~3 min.
#   bash tests/run.sh
set -u
cd "$(dirname "$0")/.."; KIT=$(pwd)
export UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1
U=$HOME/.local/bin/unity; T=$(mktemp -d /tmp/unitykit.XXXXXX); P=$T/project; UNIT=unitykit-test-$$
fail=0; ok(){ echo "PASS $1"; }; bad(){ echo "FAIL $1: $2"; fail=1; }
cleanup(){ $U close "$P" >/dev/null 2>&1; sleep 3; systemctl --user stop "$UNIT" 2>/dev/null; rm -rf "$T"; }; trap cleanup EXIT
cmd(){ UNITY_PROJECT_PATH="$P" $U command "$@" 2>&1; }

$U projects create project --output-dir "$T" --editor-version 6000.3.30f1 --template 3d --no-cloud >/dev/null 2>&1 \
  && [ -d "$P/Assets" ] && ok "project created" || { bad "project create" "see unity logs"; exit 1; }
cp -r "$KIT/template/Kit" "$P/Assets/"
systemd-run --user --unit="$UNIT" "$HOME/ernie/tools/unity-egpu" "$P" >/dev/null 2>&1
for i in $(seq 120); do cmd script recompile_status | grep -q -E "status: (completed|idle)" && break; sleep 5; done
for i in $(seq 120); do cmd script eval -- --code 'return "re"+"ady";' | grep -q "^ready" && break; sleep 5; done   # main thread serviceable
cmd script eval -- --code 'UnityEditor.EditorUserSettings.desiredImportWorkerCount = 2; UnityEditor.EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds = 10000; return "ok";' >/dev/null
cmd script recompile_status | grep -q "failed: false" && ok "editor up, kit compiles" || { bad "compile" "$(cmd console get -- --level error --tail 5)"; exit 1; }
grep -q 'RX 7900 XT' "$P/Logs/Editor.log" && ! grep -q 'GFX1151' "$P/Logs/Editor.log" && ok "editor graphics on the eGPU only" \
  || bad "gpu" "$(grep -m3 'Physical Device' "$P/Logs/Editor.log")"

out=$(cmd script eval -- --code 'return Example.Build();')
echo "$out" | grep -q "Pagoda: 9.0 m wide" && echo "$out" | grep -q "materials: ok" && ok "example builds, saves, reports size and health" || bad "example" "$out"

out=$(cmd script eval -- --code 'return Kit.Turntable("Pagoda");')
if echo "$out" | grep -q "11.3 m tall" && python3 - "$P/Captures/turntable.png" <<'PY'
import sys; from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size; assert (w, h) == (2000, 400), (w, h)
sil = im.crop((1600, 0, 2000, 400)); px = list(sil.getdata())
assert sum(max(p) < 40 for p in px) > 0.08 * len(px), "silhouette not black"
assert sum(min(p) > 230 for p in px) > 0.5 * len(px), "silhouette background not white"
PY
then ok "turntable: 5 panels, black-on-white silhouette, real size"; else bad "turntable" "$out"; fi

cmd script eval -- --code 'return Kit.Turntable("Pagoda", "Captures/tt1.png");' >/dev/null
out=$(cmd script eval -- --code 'var root = new GameObject("World"); GameObject.Find("Pagoda").transform.SetParent(root.transform); GameObject.Find("Island").transform.SetParent(root.transform); return Kit.Turntable("Pagoda", "Captures/tt2.png");')
python3 - "$P/Captures/tt1.png" "$P/Captures/tt2.png" <<'PY' && ok "turntable hides siblings under a shared parent" || bad "turntable siblings" "$out"
import sys; from PIL import Image, ImageChops
a, b = (Image.open(p).convert("RGB") for p in sys.argv[1:3])
d = ImageChops.difference(a, b); assert max(e[1] for e in d.getextrema()) < 40, d.getextrema()
PY
out=$(cmd script eval -- --code 'return Kit.Turntable("Nope");'); echo "$out" | grep -q "no GameObject named 'Nope'. Roots:" && ok "missing name lists the roots" || bad "missing name" "$out"
out=$(cmd script eval -- --code 'var g = GameObject.CreatePrimitive(PrimitiveType.Cube); g.name = "Lost"; g.transform.position = new Vector3(0, -50, 0); return Kit.Check();')
echo "$out" | grep -q "BELOW y=-1.*Lost" && ok "check flags an object below the ground" || bad "check below" "$out"

cmd capture game_view -- --output-path Captures/shot.png >/dev/null; [ -s "$P/Captures/shot.png" ] && ok "game view capture" || bad "capture" "no file"

n=$(python3 - "$P" <<'PY'
import json, subprocess, sys, os
p = subprocess.Popen([os.path.expanduser("~/ernie/tools/unity-mcp"), sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
def rpc(i, m, prm=None):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": prm or {}}) + "\n"); p.stdin.flush()
    while True:
        l = p.stdout.readline()
        if not l: return {}
        try: msg = json.loads(l)
        except Exception: continue
        if msg.get("id") == i: return msg
rpc(1, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); p.stdin.flush()
t = rpc(2, "tools/list")["result"]["tools"]
r = rpc(3, "tools/call", {"name": "script_eval", "arguments": {"code": "return Kit.Size(\"Pagoda\");"}})
print(len(t), "eval-ok" if "9.0 m wide" in json.dumps(r) else "eval-bad"); p.kill()
PY
)
[ "$n" = "13 eval-ok" ] && ok "unity-mcp: 13 tools, script_eval works" || bad "mcp" "$n"

echo "----"; [ $fail = 0 ] && echo "ALL TESTS PASSED" || { echo "SOME TESTS FAILED"; exit 1; }
