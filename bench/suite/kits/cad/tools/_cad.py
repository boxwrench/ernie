"""Shared helpers for the cad kit tools (MIT). CPU only, OpenSCAD 2021.01."""
import math
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "lib")
OPENSCAD = os.environ.get("OPENSCAD_BIN") or os.path.expanduser(
    "~/.local/opt/openscad/OpenSCAD-2021.01-x86_64.AppImage")
LABELS = ["front", "side", "back", "other side", "silhouette"]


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
        print(f"waiting for memory (>= {threshold // 1000000} GB free)...", flush=True)
        time.sleep(wait)
    return False


def ensure_venv(script):
    """Re-exec under .venv/bin/python if trimesh is not importable."""
    try:
        import trimesh  # noqa: F401
        return
    except ImportError:
        pass
    vpy = os.path.join(ROOT, ".venv", "bin", "python")
    if os.path.exists(vpy) and os.path.abspath(sys.executable) != os.path.abspath(vpy):
        os.execv(vpy, [vpy, os.path.abspath(script)] + sys.argv[1:])
    raise SystemExit(die("trimesh is missing; run tools/fetch_libs.sh to create .venv"))


def run_openscad(args, timeout=600):
    env = dict(os.environ)
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    env["OPENSCADPATH"] = LIB
    return subprocess.run([OPENSCAD] + args, capture_output=True, text=True,
                          env=env, timeout=timeout)


def export_stl(scad, out_stl):
    if not os.path.isfile(OPENSCAD):
        raise SystemExit(die(f"OpenSCAD not found at {OPENSCAD} (set OPENSCAD_BIN)"))
    r = run_openscad(["-o", out_stl, os.path.abspath(scad)])
    if r.returncode != 0 or not os.path.isfile(out_stl) or os.path.getsize(out_stl) == 0:
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:])
        raise SystemExit(die(f"OpenSCAD failed to build {scad}:\n{tail}"))
    return out_stl


def load_mesh(path):
    import trimesh
    try:
        m = trimesh.load(path, force="mesh")
    except Exception as e:
        raise SystemExit(die(f"cannot read mesh {path}: {e}"))
    if m is None or len(m.vertices) == 0:
        raise SystemExit(die(f"{path} is empty (no vertices); check the .scad top level"))
    return m


def bbox_size(m):
    return [float(v) for v in m.extents]


def frame_distance(size, margin=1.3):
    """Ortho camera distance that frames the bbox with `margin` (OpenSCAD 2021.01)."""
    r = 0.5 * math.sqrt(sum(float(s) ** 2 for s in size))
    return 5.0 * r * margin


def parse_size(text):
    parts = str(text).strip().lower().replace(",", "x").split("x")
    if len(parts) != 3:
        raise ValueError(str(text))
    vals = [float(p) for p in parts]
    if any(v <= 0 for v in vals):
        raise ValueError(str(text))
    return vals


def parse_camera(text):
    vals = [float(v) for v in str(text).replace(",", " ").split()]
    if len(vals) not in (6, 7):
        raise ValueError(str(text))
    return vals


def clean_tmp(prefixes):
    import glob
    tmp = os.path.join(ROOT, ".tmp")
    for pre in prefixes:
        for p in glob.glob(os.path.join(tmp, pre)):
            try:
                os.remove(p)
            except OSError:
                pass
