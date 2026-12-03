#!/usr/bin/env python3
"""Measure a mesh with trimesh: watertight/manifold, volume, bounding box in mm,
sampled wall thickness and part count. Accepts an .stl or a .scad (exported first).

  .venv/bin/python tools/check.py bracket.stl --expect 40x20x30 --expect-volume 6386.6
  python3 tools/check.py bracket.scad --expect 40x20x30 --min-wall 0.8 --parts 1 --json

Exit code is 0 when every requested check passes, 1 when one fails.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cad


def thickness_report(m, samples=500, cos_min=0.3):
    """Cast an inward ray from sampled face centres; the exit face is the local
    wall thickness. Grazing hits on adjacent faces are dropped (their normal is
    not aligned with the ray), so a sharp edge is not mistaken for a thin wall.
    Returns (min, 5th percentile, median) in mm."""
    import numpy as np
    from trimesh.ray.ray_triangle import RayMeshIntersector
    ri = RayMeshIntersector(m)
    tri = m.triangles_center
    nrm = m.face_normals
    if len(tri) > samples:
        sel = np.linspace(0, len(tri) - 1, samples).astype(int)
        tri, nrm = tri[sel], nrm[sel]
    eps = 1e-3
    org = tri - nrm * eps
    locs, idx_ray, idx_tri = ri.intersects_location(org, -nrm, multiple_hits=False)
    if len(locs) == 0:
        return None
    d = np.linalg.norm(locs - org[idx_ray], axis=1)
    facing = np.einsum("ij,ij->i", m.face_normals[idx_tri], -nrm[idx_ray])
    d = d[facing > cos_min]
    if len(d) == 0:
        return None
    return float(d.min()), float(np.percentile(d, 5)), float(np.median(d))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help=".stl or .scad")
    ap.add_argument("--expect", default=None, help="expected bbox as WxHxD in mm")
    ap.add_argument("--expect-volume", type=float, default=None, help="expected volume in mm^3")
    ap.add_argument("--min-wall", type=float, default=None, help="flag walls thinner than this (mm)")
    ap.add_argument("--parts", type=int, default=None, help="expected number of separate parts")
    ap.add_argument("--tolerance", type=float, default=0.2, help="bbox tolerance in mm")
    ap.add_argument("--vol-tolerance", type=float, default=2.0, help="volume tolerance in percent")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    _cad.ensure_venv(__file__)

    if not os.path.isfile(a.target):
        return _cad.die(f"no such file: {a.target}")
    ext = os.path.splitext(a.target)[1].lower()
    if ext not in (".scad", ".stl"):
        return _cad.die(f"target must be .stl or .scad, got {a.target}")

    tmp = os.path.join(_cad.ROOT, ".tmp")
    os.makedirs(tmp, exist_ok=True)
    stl = a.target if ext == ".stl" else _cad.export_stl(a.target, os.path.join(tmp, "_c.stl"))
    m = _cad.load_mesh(stl)
    size = _cad.bbox_size(m)
    vol = float(m.volume) if m.is_watertight else None
    thick = thickness_report(m)

    expect = None
    if a.expect:
        try:
            expect = _cad.parse_size(a.expect)
        except ValueError:
            return _cad.die(f"--expect must look like 40x20x30 (mm), got {a.expect!r}")
    if a.min_wall is not None and a.min_wall <= 0:
        return _cad.die("--min-wall must be > 0")

    checks = []
    checks.append(("watertight", m.is_watertight, "true" if m.is_watertight else "false"))
    checks.append(("winding consistent", m.is_winding_consistent,
                   "true" if m.is_winding_consistent else "false"))
    if expect:
        diffs = [abs(size[i] - expect[i]) for i in range(3)]
        ok = max(diffs) <= a.tolerance
        checks.append((f"bbox {a.expect}", ok,
                       f"got {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}, "
                       f"max diff {max(diffs):.3f} mm"))
    if a.expect_volume is not None:
        if vol is None:
            checks.append((f"volume {a.expect_volume}", False, "mesh is not watertight"))
        else:
            pct = abs(vol - a.expect_volume) / a.expect_volume * 100.0
            ok = pct <= a.vol_tolerance
            checks.append((f"volume {a.expect_volume:.1f} mm^3", ok,
                           f"got {vol:.2f} mm^3 ({pct:.2f}% off)"))
    if a.min_wall is not None:
        if thick is None:
            checks.append((f"min wall {a.min_wall} mm", False, "no inward ray hit"))
        else:
            ok = thick[1] >= a.min_wall
            checks.append((f"min wall {a.min_wall} mm", ok,
                           f"sampled 5th pct {thick[1]:.2f} mm, min {thick[0]:.2f} mm, "
                           f"median {thick[2]:.2f} mm"))
    if a.parts is not None:
        ok = m.body_count == a.parts
        checks.append((f"{a.parts} part(s)", ok, f"got {m.body_count}"))

    failed = [c for c in checks if not c[1]]
    report = {
        "file": os.path.abspath(a.target), "vertices": len(m.vertices),
        "faces": len(m.faces), "parts": m.body_count,
        "watertight": bool(m.is_watertight),
        "winding_consistent": bool(m.is_winding_consistent),
        "size_mm": size, "volume_mm3": vol,
        "wall_mm": {"min": thick[0], "p5": thick[1], "median": thick[2]} if thick else None,
        "checks": [{"name": n, "ok": bool(o), "detail": d} for n, o, d in checks],
        "ok": not failed,
    }
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"file: {report['file']}")
        print(f"size: {size[0]:.2f} mm (x) x {size[1]:.2f} mm (y) x {size[2]:.2f} mm (z), "
              f"{len(m.faces)} faces, {m.body_count} part(s)")
        print(f"watertight: {m.is_watertight}  winding consistent: {m.is_winding_consistent}")
        print(f"volume: {vol:.2f} mm^3" if vol is not None else "volume: n/a (not watertight)")
        if thick:
            print(f"wall thickness (sampled): 5th pct {thick[1]:.2f} mm, "
                  f"min {thick[0]:.2f} mm, median {thick[2]:.2f} mm")
        for n, o, d in checks:
            print(f"  [{'ok' if o else 'FAIL'}] {n}: {d}")
    _cad.clean_tmp(["_c_*"])
    print("OK" if not failed else "FAIL: " + "; ".join(n for n, _, _ in failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
