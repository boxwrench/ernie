#!/usr/bin/env python3
"""Look at one model alone: 4 views + a black silhouette, and its real size in metres.

  python3 tools/turntable.py template/main.tscn --node Pagoda
  python3 tools/turntable.py scene.tscn --node Hero --out tt.png --size 300

The views auto-fit, so always read the printed real size (1 unit = 1 m, Y up) and
compare it with the size you planned. CPU only: the tool refuses to render unless the
GL renderer is llvmpipe.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _godot as G
from PIL import Image, ImageDraw


def run_look(scene, node=None, group=None, out=None, size=400, views=4,
             silhouette=True, margin=1.2, timeout=300):
    scene = os.path.abspath(scene)
    if not os.path.isfile(scene):
        return G.die(f"no such scene: {scene}")
    if not os.path.exists(G.GODOT):
        return G.die(f"godot not found at {G.GODOT} (set GODOT_BIN)")
    if size < 32:
        return G.die("size must be >= 32")
    if not G.require_display():
        return 2
    if not G.require_llvmpipe():
        return 2
    if not G.wait_for_mem():
        return G.die("not enough free memory (< 3 GB)")
    project_dir = G.project_dir_for(scene)
    r = G.import_project(project_dir)
    errs = G.check_script_errors(r.stdout + r.stderr)
    if errs:
        sys.stderr.write(r.stderr)
        return G.die("scene/project has script errors (run tools/inspect.py)")
    out = os.path.abspath(out or (os.path.splitext(os.path.basename(scene))[0] + "_turntable.png"))
    out_dir = os.path.join(os.path.dirname(out), ".look_tmp")
    os.makedirs(out_dir, exist_ok=True)
    args = [G.GODOT, "--path", project_dir,
            "--rendering-driver", "opengl3", "--rendering-method", "gl_compatibility",
            "--resolution", f"{size}x{size}",
            "--script", os.path.join(G.HERE, "_look.gd"), "--",
            "--scene", scene, "--out-dir", out_dir, "--size", str(size),
            "--kit-dir", G.ROOT, "--views", str(views), "--margin", str(margin)]
    if node:
        args += ["--node", node]
    if group:
        args += ["--group", group]
    if silhouette:
        args += ["--silhouette"]
    r = subprocess.run(args, capture_output=True, text=True, env=G.env_cpu(), timeout=timeout)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode:
        return G.die(f"look render failed (rc {r.returncode})")
    errs = G.check_script_errors(r.stdout + r.stderr)
    if errs:
        return G.die("scene has script errors; see above")
    line = next((l for l in r.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        return G.die("no RESULT line from Godot; cannot read the size")
    data = json.loads(line[len("RESULT "):])
    panels = []
    for p in data["panels"]:
        im = Image.open(p).convert("RGB")
        if im.size != (size, size):
            im = im.resize((size, size))
        panels.append(im)
    sheet = Image.new("RGB", (len(panels) * size, size), "white")
    d = ImageDraw.Draw(sheet)
    for k, im in enumerate(panels):
        sheet.paste(im, (k * size, 0))
        if not (silhouette and k == len(panels) - 1):
            d.rectangle([k * size, 0, k * size + 78, 20], fill="black")
            d.text((k * size + 6, 5), data["labels"][k], fill="white")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    sheet.save(out)
    s = data["size"]
    print(f"{out}: {', '.join(data['labels'])}")
    print(f"real size: {s[0]:.3f} m wide (x) x {s[1]:.3f} m tall (y) x {s[2]:.3f} m deep (z), "
          f"{data['objects']} meshes, {data['verts']} verts, camera {data['dist']:.2f} m out")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--node", default=None)
    ap.add_argument("--group", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--margin", type=float, default=1.2)
    a = ap.parse_args()
    return run_look(a.scene, node=a.node, group=a.group, out=a.out, size=a.size,
                    views=4, silhouette=True, margin=a.margin)


if __name__ == "__main__":
    sys.exit(main())
