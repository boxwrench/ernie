#!/usr/bin/env python3
"""Render a scene to MP4 on the CPU, foreground, with a time estimate.

  python3 tools/render.py template/main.tscn --frames 24 --res 640x360 --out clip.mp4
  python3 tools/render.py scene.tscn --estimate

CPU only: llvmpipe + gl_compatibility. Godot's --write-movie records at the project's
viewport size; the tool scales the result to --res with ffmpeg. A backgrounded render
is killed when your shell call returns, so this runs in the foreground.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _godot as G


def viewport_size(project_dir):
    w, h = 1152, 648
    path = os.path.join(project_dir, "project.godot")
    try:
        with open(path) as f:
            for line in f:
                if line.startswith("window/size/viewport_width"):
                    w = int(line.split("=")[1].strip())
                elif line.startswith("window/size/viewport_height"):
                    h = int(line.split("=")[1].strip())
    except OSError:
        pass
    return w, h


def parse_frames(s):
    m = re.match(r"^(\d+)(?:-(\d+))?$", str(s))
    if not m:
        return None
    f0 = int(m.group(1))
    f1 = int(m.group(2) or m.group(1))
    return f0, f1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--out", default="shot.mp4")
    ap.add_argument("--frames", default=None, help="N (count) or N-M (count from 0)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default="320x180", help="output size, scaled with ffmpeg")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    scene = os.path.abspath(a.scene)
    if not os.path.isfile(scene):
        return G.die(f"no such scene: {scene}")
    if not os.path.exists(G.GODOT):
        return G.die(f"godot not found at {G.GODOT} (set GODOT_BIN)")
    try:
        w, h = a.res.lower().split("x")
        w, h = int(w), int(h)
    except ValueError:
        return G.die(f"--res must be WxH, got {a.res!r}")
    if w * h > 1920 * 1080 and not a.force:
        return G.die(f"--res {a.res} is above 1080p; CPU rendering is slow. Use --force.")
    n = 1
    if a.frames:
        fr = parse_frames(a.frames)
        if fr is None:
            return G.die(f"--frames must be N or N-M, got {a.frames!r}")
        n = fr[1]
        if n > 240 and not a.force:
            return G.die(f"{n} frames is a lot on CPU; use --force if you mean it.")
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

    tmp = os.path.join(G.HERE, ".render_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    scene_arg = G.scene_arg(project_dir, scene)
    base = [G.GODOT, "--path", project_dir, scene_arg,
            "--rendering-driver", "opengl3", "--rendering-method", "gl_compatibility"]
    pw, ph = viewport_size(project_dir)

    if a.estimate:
        t0 = time.time()
        r = subprocess.run(base + ["--write-movie", os.path.join(tmp, "est.png"),
                                   "--fixed-fps", str(a.fps), "--quit-after", "1"],
                           capture_output=True, text=True, env=G.env_cpu(), timeout=300)
        dt = time.time() - t0
        if r.returncode:
            sys.stderr.write(r.stderr)
            return G.die(f"test render failed (rc {r.returncode})")
        per = max(dt, 0.01)
        print(f"estimate: test frame {dt:.2f}s at {pw}x{ph} -> ~{per * n / 60.0:.1f} min "
              f"for {n} frames at {a.fps} fps ({per:.2f}s/frame). Rough; render a short "
              f"range first.")
        shutil.rmtree(tmp, ignore_errors=True)
        return 0

    frames = os.path.join(tmp, "frames")
    os.makedirs(frames)
    args = base + ["--write-movie", os.path.join(frames, "frame.png"),
                   "--fixed-fps", str(a.fps), "--quit-after", str(n)]
    print("+", " ".join(args), flush=True)
    t0 = time.time()
    r = subprocess.run(args, env=G.env_cpu(), timeout=3600)
    if r.returncode:
        return G.die(f"render failed (rc {r.returncode}); frames are in {frames}")
    dt = time.time() - t0
    print(f"PROGRESS rendered {n} frames in {dt:.1f}s ({dt / max(n, 1):.2f}s/frame)")
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    enc = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(a.fps),
                          "-start_number", "0", "-i", os.path.join(frames, "frame%08d.png"),
                          "-vf", f"scale={w}:{h}", "-c:v", "libx264", "-crf", "18",
                          "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out])
    if enc.returncode:
        return G.die("ffmpeg failed; frames are in " + frames)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"done: {out} ({n} frames, {w}x{h}, {a.fps} fps)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
