"""Inside-Blender renderer for tools/render.py. Renders frames to PNG, prints progress.

  blender -b scene.blend -P tools/_render.py -- --outdir frames --frames 1-240 \
      --engine CYCLES --samples 32 --scale 100
"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kit  # noqa: E402


def parse_frames(s):
    s = str(s)
    if "-" in s:
        a, b = s.split("-", 1)
        return int(a), int(b)
    return int(s), int(s)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {}
    i = 0
    while i < len(argv):
        k = argv[i].lstrip("-")
        opt[k] = argv[i + 1]
        i += 2
    blend = opt.get("blend")
    if blend:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    outdir = os.path.abspath(opt.get("outdir", "."))
    os.makedirs(outdir, exist_ok=True)
    prefix = opt.get("prefix", "frame")
    engine = opt.get("engine", "CYCLES")
    samples = int(opt.get("samples", 32))
    scale = int(opt.get("scale", 100))
    sc = bpy.context.scene
    res = (sc.render.resolution_x, sc.render.resolution_y)
    if "res" in opt:
        w, h = opt["res"].lower().split("x")
        res = (int(w), int(h))
    kit.setup_render(engine=engine, samples=samples, res=res, percentage=scale)
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    if "fps" in opt:
        sc.render.fps = int(opt["fps"])
    f0, f1 = parse_frames(opt.get("frames", f"{sc.frame_start}-{sc.frame_end}"))
    sc.frame_start, sc.frame_end = f0, f1
    total = f1 - f0 + 1
    t0 = time.time(); t_first = None
    for n, f in enumerate(range(f0, f1 + 1), 1):
        if n == 2:
            t_first = time.time() - t0   # frame 1 can include a one-time GPU kernel compile
        sc.frame_set(f)
        path = os.path.join(outdir, f"{prefix}_{f:04d}.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if n == 1 or n % 10 == 0 or n == total:
            dt = time.time() - t0
            print(f"PROGRESS {n}/{total} frame {f} {path} {dt / n:.2f}s/frame", flush=True)
    dt = time.time() - t0
    warm = (dt - t_first) / (total - 1) if t_first is not None else dt / max(total, 1)
    print(f"STATS frames={total} seconds={dt:.2f} s_per_frame={dt / max(total, 1):.3f} "
          f"s_per_frame_warm={warm:.3f}", flush=True)


main()
