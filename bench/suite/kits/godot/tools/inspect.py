#!/usr/bin/env python3
"""Headless scene/project check: node counts, real size, cameras, overlaps, inputs.

  python3 tools/inspect.py template/main.tscn
  python3 tools/inspect.py template/main.tscn --json

Prints measurable values (no GPU, no render). Exits non-zero on script errors.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _godot as G


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    scene = os.path.abspath(a.scene)
    if not os.path.isfile(scene):
        return G.die(f"no such scene: {scene}")
    if not os.path.exists(G.GODOT):
        return G.die(f"godot not found at {G.GODOT} (set GODOT_BIN)")
    project_dir = G.project_dir_for(scene)
    r = G.import_project(project_dir)
    errs = G.check_script_errors(r.stdout + r.stderr)
    if errs:
        sys.stderr.write(r.stderr)
        return G.die("scene/project has script errors")
    args = [G.GODOT, "--headless", "--path", project_dir, "--script",
            os.path.join(G.HERE, "_inspect.gd"), "--",
            "--scene", scene, "--kit-dir", G.ROOT]
    r = subprocess.run(args, capture_output=True, text=True, env=G.env_cpu(), timeout=300)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode:
        return G.die(f"inspect failed (rc {r.returncode})")
    errs = G.check_script_errors(r.stdout + r.stderr)
    if errs:
        return G.die("scene has script errors; see above")
    line = next((l for l in r.stdout.splitlines() if l.startswith("INSPECT ")), None)
    if not line:
        return G.die("no INSPECT line from Godot")
    d = json.loads(line[len("INSPECT "):])
    if a.json:
        print(json.dumps(d, indent=2))
        return 0
    if d.get("error"):
        return G.die(d["error"])
    print(f"scene: {d.get('scene') or '(none)'}")
    print(f"nodes: {d.get('nodes')}  meshes: {d.get('meshes')}")
    if d.get("size"):
        s = d["size"]
        print(f"real size: {s[0]:.3f} m wide (x) x {s[1]:.3f} m tall (y) x {s[2]:.3f} m deep (z)")
    for c in d.get("cameras", []):
        print(f"  camera {c['name']}: loc {tuple(round(v, 2) for v in c['loc'])}, fov {c['fov']}")
    for p in d.get("overlaps", []):
        print(f"  overlap: {p['a']} / {p['b']} depth {p['depth']:.3f} m")
    print("input actions: " + ", ".join(d.get("input_actions", [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
