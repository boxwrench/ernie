"""Re-open a saved .blend and print measurable checks (no GPU, no render).

  blender -b scene.blend -P tools/inspect.py
  blender -b scene.blend -P tools/inspect.py -- --json --target 0,0,2.5

Checks: real size, object/triangle counts, manifold edges, camera aim, whether a
camera sits inside another object's bounding box, and overlapping bounding boxes.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kit  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            opt[argv[i].lstrip("-")] = argv[i + 1] if i + 1 < len(argv) else True
            i += 2
        else:
            i += 1
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == "MESH"]
    out = {"file": bpy.data.filepath, "objects": len(sc.objects), "meshes": len(meshes),
           "engine": sc.render.engine, "units": sc.unit_settings.system,
           "scale_length": sc.unit_settings.scale_length}
    if meshes:
        rep = kit.bbox_report(meshes)
        out["size"] = [rep["size"].x, rep["size"].y, rep["size"].z]
        out["center"] = [rep["center"].x, rep["center"].y, rep["center"].z]
        out["tris"] = rep["tris"]
    stats = kit.scene_stats()
    out["detail"] = stats["detail"]
    out["overlaps"] = stats["pairs"]
    cams = []
    for o in sc.objects:
        if o.type != "CAMERA":
            continue
        d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        entry = {"name": o.name, "loc": list(o.location), "dir": [d.x, d.y, d.z],
                 "lens": o.data.lens, "scene_camera": sc.camera == o}
        if "target" in opt:
            t = Vector([float(v) for v in str(opt["target"]).split(",")])
            want = (t - o.location).normalized()
            entry["angle_to_target_deg"] = round(d.angle(want, 0.0) * 180.0 / 3.141592653589793, 3)
        for m in meshes:
            cs = [m.matrix_world @ Vector(c) for c in m.bound_box]
            mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
            mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
            if (mn.x - 0.1 <= o.location.x <= mx.x + 0.1 and
                    mn.y - 0.1 <= o.location.y <= mx.y + 0.1 and
                    mn.z - 0.1 <= o.location.z <= mx.z + 0.1):
                entry.setdefault("inside", []).append(m.name)
        cams.append(entry)
    out["cameras"] = cams
    if opt.get("json"):
        print("INSPECT " + json.dumps(out, default=str), flush=True)
        return 0
    print(f"file: {out['file']}  engine: {out['engine']}  units: {out['units']} "
          f"(1 unit = {out['scale_length']} m)")
    print(f"objects: {out['objects']}  meshes: {out['meshes']}")
    if "size" in out:
        s = out["size"]
        print(f"real size: {s[0]:.3f} m wide (x) x {s[1]:.3f} m deep (y) x {s[2]:.3f} m tall (z), "
              f"{out['tris']} tris")
    for d in out["detail"]:
        flag = "ok" if d["boundary"] == 0 and d["nonmanifold"] == 0 else "OPEN/NON-MANIFOLD"
        print(f"  {d['name']}: {d['tris']} tris, boundary edges {d['boundary']}, "
              f"non-manifold {d['nonmanifold']} [{flag}]")
    for c in out["cameras"]:
        extra = f", angle to target {c['angle_to_target_deg']} deg" if "angle_to_target_deg" in c else ""
        print(f"  camera {c['name']}: loc {tuple(round(v, 3) for v in c['loc'])}, "
              f"aim dir {tuple(round(v, 3) for v in c['dir'])}, lens {c['lens']} mm"
              f"{extra}{', SCENE CAMERA' if c['scene_camera'] else ''}")
        if c.get("inside"):
            print(f"    WARNING: camera is inside the bounding box of {', '.join(c['inside'])}")
    for p in out["overlaps"]:
        print(f"  overlap: {p['a']} / {p['b']} depth {p['depth']}")
    return 0


main()
