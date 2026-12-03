#!/usr/bin/env python3
"""Shared helpers for the Godot kit tools: CPU-only env, llvmpipe guard, memory wait."""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GODOT = os.environ.get("GODOT_BIN") or os.path.expanduser(
    "~/.local/opt/godot/Godot_v4.7.2-stable_linux.x86_64")
GPU_ENGINES = {"vulkan", "optix", "hip", "cuda", "metal", "eevee"}


def die(msg, code=2):
    print(f"ERROR: {msg}", file=sys.stderr)
    return code


def mem_kb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable"):
                    return int(line.split()[1])
    except OSError:
        pass
    return 1 << 30


def wait_for_mem(threshold=3000000, tries=6, wait=20):
    for _ in range(tries):
        if mem_kb() >= threshold:
            return True
        print(f"waiting for memory (>= {threshold // 1000000} GB free)...", flush=True)
        time.sleep(wait)
    return False


def env_cpu():
    e = dict(os.environ)
    e["LIBGL_ALWAYS_SOFTWARE"] = "1"
    e["GALLIUM_DRIVER"] = "llvmpipe"
    return e


def renderer_string():
    env = env_cpu()
    exe = shutil.which("glxinfo")
    if exe:
        try:
            r = subprocess.run([exe, "-B"], capture_output=True, text=True,
                               env=env, timeout=60)
        except Exception:
            return ""
        for line in (r.stdout + r.stderr).splitlines():
            if "OpenGL renderer string:" in line:
                return line.split(":", 1)[1].strip()
        return ""
    return ""


def require_llvmpipe():
    s = renderer_string()
    if "llvmpipe" not in s.lower():
        print(f"ERROR: GL renderer is {s!r}, not llvmpipe; this kit is CPU-only. "
              f"Refusing to render.", file=sys.stderr)
        return False
    return True


def require_display():
    if not os.environ.get("DISPLAY"):
        print("ERROR: no DISPLAY set; the CPU render path needs an X display "
              "(llvmpipe). Set DISPLAY or run on a machine with one.", file=sys.stderr)
        return False
    return True


def project_dir_for(path):
    p = os.path.dirname(os.path.abspath(path))
    while True:
        if os.path.isfile(os.path.join(p, "project.godot")):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            return os.path.dirname(os.path.abspath(path))
        p = parent


def scene_arg(project_dir, scene_path):
    """A scene path Godot will accept as a positional argument."""
    ap = os.path.abspath(scene_path)
    rel = os.path.relpath(ap, project_dir)
    if not rel.startswith(".."):
        return "res://" + rel.replace(os.sep, "/")
    return ap


def import_project(project_dir, timeout=300):
    return subprocess.run(
        [GODOT, "--headless", "--path", project_dir, "--import"],
        capture_output=True, text=True, env=env_cpu(), timeout=timeout)


def check_script_errors(text):
    return [ln for ln in text.splitlines() if "SCRIPT ERROR" in ln or "Parse Error" in ln]
