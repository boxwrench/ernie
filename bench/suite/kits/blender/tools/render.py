#!/usr/bin/env python3
"""Render a .blend (Cycles on the eGPU via blender-egpu, else CPU), foreground, with progress and a time estimate.

  python3 tools/render.py scene.blend --out shot.mp4
  python3 tools/render.py scene.blend --estimate          # test frame -> projected minutes
  python3 tools/render.py scene.blend --frames 1-24 --samples 16 --scale 50 --out clip.mp4

Cycles (device chosen for you) or Workbench; EEVEE/OptiX are refused. Runs in
the foreground; a backgrounded render is killed when your shell call returns.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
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
                    if line.startswith("MemAvailable"):
                        if int(line.split()[1]) >= threshold:
                            return True
        except OSError:
            return True
        print(f"waiting for memory (>= {threshold // 1000000} GB free)...", flush=True)
        time.sleep(wait)
    return False


def run_blender(args):
    cmd = [BLENDER, "-b", "--factory-startup", "-P", os.path.join(HERE, "_render.py"), "--"] + args
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("--out", default="shot.mp4")
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames", default=None)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default=None, help="WxH for the real render")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if not os.path.isfile(a.blend):
        return die(f"no such .blend: {a.blend}")
    if not os.path.exists(BLENDER):
        return die(f"blender not found at {BLENDER} (set BLENDER_BIN)")
    eng = a.engine.upper()
    if eng in GPU or eng.startswith("BLENDER_EEVEE"):
        return die(f"{a.engine} is not supported here. Use --engine CYCLES (eGPU or CPU, "
                   f"chosen for you) or BLENDER_WORKBENCH.")
    if eng not in ("CYCLES", "BLENDER_WORKBENCH"):
        return die(f"unknown engine {a.engine!r}; use CYCLES or BLENDER_WORKBENCH")
    if a.samples < 1 or a.scale < 1:
        return die("samples and scale must be >= 1")
    if a.scale > 100 and not a.force:
        return die(f"--scale {a.scale} renders above 100%; that is slow. "
                   f"Use --force if you mean it.")
    cap = 1024 if "egpu" in BLENDER else 256
    if a.samples > cap and not a.force:
        return die(f"--samples {a.samples} is a lot (cap {cap}); use --force if you mean it.")
    if not wait_for_mem():
        return die("not enough free memory (< 3 GB); wait for the model server to free some")

    if a.estimate:
        test_res = (320, 180)
        tmp = os.path.join(HERE, ".render_tmp")
        test_samples = max(1, min(a.samples, 32))
        cmd = [BLENDER, "-b", "--factory-startup", "-P", os.path.join(HERE, "_render.py"),
               "--", "--blend", a.blend, "--outdir", tmp, "--frames", "1-2",
               "--engine", eng, "--samples", str(test_samples),
               "--res", f"{test_res[0]}x{test_res[1]}"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.stderr.write(r.stderr)
            return die(f"test render failed (rc {r.returncode})")
        m = re.search(r"s_per_frame_warm=([0-9.]+)", r.stdout)   # 2nd frame: excludes kernel compile
        if not m:
            return die("no s_per_frame in the test render output")
        spf = float(m.group(1))
        target_res = (1920, 1080)
        if a.res:
            w, h = a.res.lower().split("x")
            target_res = (int(w), int(h))
        elif a.scale != 100:
            target_res = (target_res[0] * a.scale // 100, target_res[1] * a.scale // 100)
        px = (target_res[0] * target_res[1]) / float(test_res[0] * test_res[1])
        # Cycles has per-frame overhead, so pixels and samples scale sub-linearly.
        est = spf * (px ** 0.75) * ((a.samples / test_samples) ** 0.6)
        print(f"estimate: test frame {spf:.2f}s at {test_res[0]}x{test_res[1]}, "
              f"{test_samples} samples -> ~{est / 60.0:.1f} min per frame for "
              f"{target_res[0]}x{target_res[1]} at {a.samples} samples ({est:.1f}s). "
              f"Rough; check a short range before committing to a long render.")
        shutil.rmtree(tmp, ignore_errors=True)
        return 0

    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    frames = os.path.join(os.path.dirname(out), "frames")
    os.makedirs(frames, exist_ok=True)
    args = ["--blend", a.blend, "--outdir", frames, "--engine", eng,
            "--samples", str(a.samples), "--scale", str(a.scale), "--fps", str(a.fps)]
    if a.frames:
        args += ["--frames", a.frames]
    if a.res:
        args += ["--res", a.res]
    r = run_blender(args)
    if r.returncode:
        return die(f"render failed (rc {r.returncode})")
    f0 = 1
    if a.frames and "-" in a.frames:
        f0 = int(a.frames.split("-")[0])
    enc = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(a.fps),
                          "-start_number", str(f0), "-i", os.path.join(frames, "frame_%04d.png"),
                          "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
    if enc.returncode:
        return die("ffmpeg failed; frames are in " + frames)
    print(f"done: {out} (frames in {frames})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
