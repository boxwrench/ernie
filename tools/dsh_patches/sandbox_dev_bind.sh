#!/usr/bin/env bash
# Opt-in device passthrough for dsh's bwrap sandbox (owner-approved 2026-12-03; re-run after any dsh update; idempotent).
# With DSH_SANDBOX_DEV_BIND="/dev/kfd:/dev/dri/renderD129" set, each existing path is --dev-bind'ed into the
# sandbox; unset = stock behaviour. Used so ERNIE's Blender kit can reach the eGPU (blender-egpu).
set -euo pipefail
F=$(find "$HOME/.local/share/node24" -path "*dsh-sandbox-local/lib/index.js" | head -1)
[ -n "$F" ] || { echo "dsh-sandbox-local not found"; exit 1; }
grep -q DSH_SANDBOX_DEV_BIND "$F" && { echo "already patched: $F"; exit 0; }
cp -n "$F" "$F.orig"
python3 - "$F" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read()
old = '''		"--die-with-parent"
	];
	if (policy.mode === "workspace-write") {'''
new = '''		"--die-with-parent"
	];
	for (const dev of (process.env.DSH_SANDBOX_DEV_BIND ?? "").split(":")) if (dev && existsSync(dev)) args.push("--dev-bind", dev, dev);
	if (policy.mode === "workspace-write") {'''
assert t.count(old) == 1, "anchor not found; dsh changed, update this patch"
open(p, "w").write(t.replace(old, new))
PY
echo "patched: $F"
