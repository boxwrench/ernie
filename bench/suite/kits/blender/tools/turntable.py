#!/usr/bin/env python3
"""Look at one model alone: front, side, back, other side, and a black silhouette.

  python3 tools/turntable.py scene.blend
  python3 tools/turntable.py scene.blend --out tt.png --size 400 --samples 16

The views auto-fit, so always read the real size it prints (1 unit = 1 m, Z up) and
compare it with the size you planned. Cycles (eGPU via blender-egpu, else CPU) or Workbench.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time


from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_EGPU = os.path.expanduser("~/.local/bin/blender-egpu")   # Cycles on the eGPU; plain blender = CPU
BLENDER = os.environ.get("BLENDER_BIN", _EGPU if os.path.exists(_EGPU) else os.path.expanduser("~/.local/bin/blender"))
GPU = {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "EEVEE", "OPTIX", "HIP", "CUDA",
       "VULKAN", "METAL"}


def die(msg, code=2):
    print(f"ERROR: {msg}", file=sys.stderr)
    return code


def wait_for_mem(threshold=3000000, tries=6, wait=20):
    for _ in range(tries):
        try:
            with open("/proc/meminfo") as f:
                for line in f:
                    if line.startswith("MemAvailable") and int(line.split()[1]) >= threshold:
                        return True
        except OSError:
            return True
        print("waiting for memory (>= 3 GB free)...", flush=True)
        time.sleep(wait)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help=".blend file, or a builder script with --builder")
    ap.add_argument("--builder", action="store_true", help="target is a Python scene builder")
    ap.add_argument("--out", default=None)
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--collection", default=None,
                    help="frame one collection (e.g. Pagoda) instead of the whole scene")
    a = ap.parse_args()

    if not os.path.isfile(a.target):
        return die(f"no such file: {a.target}")
    if not os.path.exists(BLENDER):
        return die(f"blender not found at {BLENDER} (set BLENDER_BIN)")
    eng = a.engine.upper()
    if eng in GPU or eng.startswith("BLENDER_EEVEE"):
        return die(f"{a.engine} is not supported here. Use --engine CYCLES (eGPU or CPU, "
                   f"chosen for you) or BLENDER_WORKBENCH.")
    if eng not in ("CYCLES", "BLENDER_WORKBENCH"):
        return die(f"unknown engine {a.engine!r}; use CYCLES or BLENDER_WORKBENCH")
    if a.size < 32 or a.samples < 1:
        return die("size must be >= 32 and samples >= 1")
    if not wait_for_mem():
        return die("not enough free memory (< 3 GB); wait for the model server to free some")

    out = os.path.abspath(a.out or (os.path.splitext(os.path.basename(a.target))[0] + "_turntable.png"))
    outdir = os.path.join(HERE, ".turntable_tmp")
    os.makedirs(outdir, exist_ok=True)
    args = ["-b", "--factory-startup", "-P", os.path.join(HERE, "_turntable.py"), "--"]
    args += ["--outdir", outdir, "--size", str(a.size), "--samples", str(a.samples),
             "--engine", eng]
    args += ["--builder" if a.builder else "--blend", a.target]
    if a.collection:
        args += ["--collection", a.collection]
    r = subprocess.run([BLENDER] + args, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode:
        return die(f"turntable render failed (rc {r.returncode})")
    line = next((l for l in r.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        return die("no RESULT line from Blender; cannot read the size")
    data = json.loads(line[len("RESULT "):])
    panels = [Image.open(p).convert("RGB") for p in data["panels"]]
    n = a.size
    sheet = Image.new("RGB", (5 * n, n), "white")
    draw = ImageDraw.Draw(sheet)
    for k, im in enumerate(panels):
        sheet.paste(im, (k * n, 0))
        if k < 4:
            draw.rectangle([k * n, 0, k * n + 78, 20], fill="black")
            draw.text((k * n + 6, 5), data["labels"][k], fill="white")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    sheet.save(out)
    shutil.rmtree(outdir, ignore_errors=True)
    s = data["size"]
    print(f"{out}: {', '.join(data['labels'])}")
    print(f"real size: {s[0]:.3f} m wide (x) x {s[1]:.3f} m deep (y) x {s[2]:.3f} m tall (z), "
          f"{data['objects']} objects, {data['tris']} tris, camera {data['dist']:.2f} m out")
    return 0


if __name__ == "__main__":
    sys.exit(main())
