#!/usr/bin/env python3
"""Render one PNG of a .scad or .stl on the CPU (software GL), foreground.

  python3 tools/render.py template/bracket.scad --out bracket.png
  python3 tools/render.py bracket.stl --imgsize 800x600 --camera 60,-60,40,0,0,15

Camera is either ex,ey,ez,cx,cy,cz (look-at) or tx,ty,tz,rx,ry,rz,dist (orbit).
Without --camera a 3/4 orthographic view is framed from the model's bbox.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help=".scad or .stl")
    ap.add_argument("--out", default="render.png")
    ap.add_argument("--imgsize", default="800x600", help="WIDTHxHEIGHT in pixels")
    ap.add_argument("--camera", default=None)
    ap.add_argument("--projection", default="ortho", choices=["ortho", "perspective"])
    ap.add_argument("--colorscheme", default="Cornfield")
    ap.add_argument("--margin", type=float, default=1.35)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    _cad.ensure_venv(__file__)

    if not os.path.isfile(a.target):
        return _cad.die(f"no such file: {a.target}")
    ext = os.path.splitext(a.target)[1].lower()
    if ext not in (".scad", ".stl"):
        return _cad.die(f"target must be .scad or .stl, got {a.target}")
    try:
        w, h = a.imgsize.lower().split("x")
        w, h = int(w), int(h)
    except ValueError:
        return _cad.die(f"--imgsize must look like 800x600, got {a.imgsize!r}")
    if w < 32 or h < 32:
        return _cad.die("--imgsize must be at least 32x32")
    if (w > 4000 or h > 4000) and not a.force:
        return _cad.die(f"--imgsize {w}x{h} is above 4000 px; CPU software rendering "
                        f"is slow. Use --force if you mean it.")
    if a.camera:
        try:
            cam = _cad.parse_camera(a.camera)
        except ValueError:
            return _cad.die("--camera needs 6 numbers (ex,ey,ez,cx,cy,cz) or 7 "
                        f"(tx,ty,tz,rx,ry,rz,dist), got {a.camera!r}")
        cam = ",".join(str(v) for v in cam)
    if not _cad.wait_for_mem():
        return _cad.die("not enough free memory (< 3 GB); wait for the model server")

    tmp = os.path.join(_cad.ROOT, ".tmp")
    os.makedirs(tmp, exist_ok=True)
    stl = a.target if ext == ".stl" else _cad.export_stl(a.target, os.path.join(tmp, "_r.stl"))
    m = _cad.load_mesh(stl)
    size = _cad.bbox_size(m)
    center = [float(v) for v in m.bounds.mean(axis=0)]

    render_src = os.path.abspath(a.target)
    if ext == ".stl":
        wrapper = os.path.join(tmp, "_r_import.scad")
        with open(wrapper, "w") as f:
            f.write(f'import("{os.path.abspath(a.target)}");\n')
        render_src = wrapper
    if not a.camera:
        d = _cad.frame_distance(size, a.margin)
        v = [0.6, -1.0, 0.45]
        norm = math.sqrt(sum(x * x for x in v))
        eye = [center[i] + d * v[i] / norm for i in range(3)]
        cam = ",".join(f"{x:.3f}" for x in eye + center)

    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    print(f"rendering {a.target} -> {out} ({w}x{h}, {a.projection})...", flush=True)
    r = _cad.run_openscad(["-o", out, f"--camera={cam}", f"--imgsize={w},{h}",
                           f"--projection={a.projection}",
                           f"--colorscheme={a.colorscheme}", render_src])
    if r.returncode != 0 or not os.path.isfile(out):
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:])
        return _cad.die(f"render failed:\n{tail}")
    _cad.clean_tmp(["_r_*"])
    print(f"done: {out} ({w}x{h}), real size {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
