#!/usr/bin/env python3
"""Look at one model alone: 4 orthographic views (front/side/back/other) plus a
black-on-white silhouette, and print its real size in millimetres.

  python3 tools/turntable.py template/bracket.scad
  python3 tools/turntable.py bracket.stl --out tt.png --size 400

The views auto-fit, so always read the printed size and compare it with the size
you planned: a 10x scale error is invisible in a zoomed view. CPU only
(LIBGL_ALWAYS_SOFTWARE=1); OpenSCAD runs in the foreground.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cad
from PIL import Image, ImageDraw


def _mask_bbox(im, n):
    import numpy as np
    arr = np.array(im.convert("RGB")).astype(int)
    bg = arr[0, 0]
    mask = np.abs(arr - bg).sum(axis=2) > 40
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()), mask


def _render(render_src, eye, center, n, out_path, colorscheme="Cornfield"):
    cam = ",".join(f"{v:.3f}" for v in list(eye) + list(center))
    r = _cad.run_openscad(["-o", out_path, f"--camera={cam}", f"--imgsize={n},{n}",
                           "--projection=ortho", f"--colorscheme={colorscheme}",
                           render_src])
    if r.returncode != 0 or not os.path.isfile(out_path):
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:])
        raise SystemExit(_cad.die(f"render failed:\n{tail}"))
    return Image.open(out_path).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help=".scad or .stl")
    ap.add_argument("--out", default=None)
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--margin", type=float, default=1.3)
    ap.add_argument("--views", type=int, default=4)
    a = ap.parse_args()
    _cad.ensure_venv(__file__)

    if not os.path.isfile(a.target):
        return _cad.die(f"no such file: {a.target}")
    ext = os.path.splitext(a.target)[1].lower()
    if ext not in (".scad", ".stl"):
        return _cad.die(f"target must be .scad or .stl, got {a.target}")
    if a.size < 64 or a.size > 2000:
        return _cad.die("--size must be 64..2000")
    if a.margin < 1.0:
        return _cad.die("--margin must be >= 1.0")
    if a.views < 1 or a.views > 4:
        return _cad.die("--views must be 1..4")
    if not _cad.wait_for_mem():
        return _cad.die("not enough free memory (< 3 GB); wait for the model server")

    tmp = os.path.join(_cad.ROOT, ".tmp")
    os.makedirs(tmp, exist_ok=True)
    stl = a.target if ext == ".stl" else _cad.export_stl(a.target, os.path.join(tmp, "_tt.stl"))
    m = _cad.load_mesh(stl)
    size = _cad.bbox_size(m)
    center = [float(v) for v in m.bounds.mean(axis=0)]

    render_src = os.path.abspath(a.target)
    if ext == ".stl":
        wrapper = os.path.join(tmp, "_tt_import.scad")
        with open(wrapper, "w") as f:
            f.write(f'import("{os.path.abspath(a.target)}");\n')
        render_src = wrapper

    n = a.size
    dist = _cad.frame_distance(size, a.margin)
    out = os.path.abspath(a.out or (os.path.splitext(os.path.basename(a.target))[0]
                                    + "_turntable.png"))
    labels = _cad.LABELS[:a.views] + ["silhouette"]
    panels = [None] * (a.views + 1)

    def eye_at(ang_deg):
        ang = math.radians(ang_deg)
        return [center[0] + dist * math.sin(ang), center[1] - dist * math.cos(ang),
                center[2]]

    # Frame once from the flat Monotone front view: its background is constant,
    # so the object mask is clean and the distance can be checked for border contact.
    print("framing from the front silhouette...", flush=True)
    for _ in range(4):
        im = _render(render_src, eye_at(0.0), center, n, os.path.join(tmp, "_tt_sil.png"),
                     colorscheme="Monotone")
        bb = _mask_bbox(im, n)
        if bb is None:
            return _cad.die("silhouette view is empty; nothing was rendered")
        x0, x1, y0, y1, mask = bb
        if min(x0, y0) > 2 and max(x1, y1) < n - 3:
            break
        dist *= 1.6
        print("object touches the frame; pulling the camera back", flush=True)
    import numpy as np
    panels[a.views] = Image.fromarray(np.where(mask, 0, 255).astype("uint8")).convert("RGB")

    for k in range(a.views):
        print(f"rendering {labels[k]} ({k + 1}/{a.views})...", flush=True)
        panels[k] = _render(render_src, eye_at(90.0 * k), center, n,
                            os.path.join(tmp, f"_tt_{k}.png"))

    sheet = Image.new("RGB", ((a.views + 1) * n, n), "white")
    d = ImageDraw.Draw(sheet)
    for k, im in enumerate(panels):
        sheet.paste(im, (k * n, 0))
        d.rectangle([k * n, 0, k * n + 78, 20], fill="black")
        d.text((k * n + 6, 5), labels[k], fill="white")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    sheet.save(out)
    _cad.clean_tmp(["_tt_*"])
    print(f"{out}: {', '.join(labels)}")
    print(f"real size: {size[0]:.2f} mm wide (x) x {size[1]:.2f} mm deep (y) x "
          f"{size[2]:.2f} mm tall (z), {m.body_count} part(s), {len(m.faces)} faces")
    return 0


if __name__ == "__main__":
    sys.exit(main())
