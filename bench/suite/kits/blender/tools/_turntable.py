"""Inside-Blender turntable: 4 views + a black-on-white silhouette, plus a size report.

  blender -b scene.blend -P tools/_turntable.py -- --outdir tt --size 400 --samples 16
Prints one RESULT {...} line for tools/turntable.py to read.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kit  # noqa: E402

LABELS = ["front", "side", "back", "other side", "silhouette"]


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {}
    i = 0
    while i < len(argv):
        opt[argv[i].lstrip("-")] = argv[i + 1]
        i += 2
    if opt.get("blend"):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(opt["blend"]))
    elif opt.get("builder"):
        path = os.path.abspath(opt["builder"])
        if not os.path.isfile(path):
            fail(f"no such builder script: {path}")
        sys.path.insert(0, os.path.dirname(path))
        exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})
    else:
        fail("pass a .blend (--blend) or a builder script (--builder)")
    outdir = os.path.abspath(opt.get("outdir", "."))
    os.makedirs(outdir, exist_ok=True)
    size = int(opt.get("size", 400))
    samples = int(opt.get("samples", 16))
    engine = opt.get("engine", "CYCLES").upper()
    if engine in kit.GPU_ENGINES or engine.startswith("BLENDER_EEVEE"):
        fail(f"{engine} is not supported; use CYCLES (eGPU or CPU, chosen for you) or WORKBENCH")

    col_name = opt.get("collection")
    if col_name:
        col = bpy.data.collections.get(col_name)
        if col is None:
            fail(f"no collection named {col_name!r}; look at the whole scene or name a "
                 f"collection that exists")
        meshes = [o for o in col.all_objects if o.type == "MESH"]
        if not meshes:
            fail(f"collection {col_name!r} has no mesh objects; nothing to look at")
    else:
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not meshes:
            fail("no mesh objects in this scene; nothing to look at")
    rep = kit.bbox_report(meshes)
    center = rep["center"]
    radius = max((Vector(c) - center).length for o in meshes for c in o.bound_box)
    radius = max(radius, 1e-3)

    kit.setup_render(engine=engine, samples=samples, res=(size, size), percentage=100)
    kit.add_world_sky(color=(0.35, 0.35, 0.38, 1.0), strength=1.0)
    sun = kit.add_sun("__tt_sun", energy=3.0, angle_deg=5.0, direction=(-1, -1, -1))
    cam = kit.add_camera("TurntableCam", loc=(0, -10, center.z + 2), target=center, lens=50.0)
    dist = kit.fit_distance(radius, lens=50.0, sensor=36.0, aspect=1.0, margin=1.2)
    elev = math.radians(15.0)

    def shot(az_deg, path):
        az = math.radians(az_deg)
        cam.location = (center.x + dist * math.sin(az) * math.cos(elev),
                        center.y - dist * math.cos(az) * math.cos(elev),
                        center.z + dist * math.sin(elev))
        kit.aim_at(cam, center)
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

    paths = []
    for k, az in enumerate((0, 90, 180, 270)):
        p = os.path.join(outdir, f"tt_{k + 1}.png")
        shot(az, p)
        paths.append(p)

    black = bpy.data.materials.new("__tt_black")
    nt = black.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    em.inputs["Strength"].default_value = 1.0
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    hidden = []
    for o in bpy.context.scene.objects:
        if o not in meshes and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    saved = []
    for o in meshes:
        for s in o.material_slots:
            saved.append((s, s.material))
            s.material = black
    world = bpy.context.scene.world
    bg = world.node_tree.nodes.get("Background")
    sc = bpy.context.scene
    saved_bg = (bg.inputs["Color"].default_value[:], bg.inputs["Strength"].default_value)
    saved_vt = sc.view_settings.view_transform
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 1.0
    sc.view_settings.view_transform = "Standard"  # so linear white saves as 255
    p = os.path.join(outdir, "tt_5.png")
    shot(0, p)
    paths.append(p)
    for s, mat in saved:
        s.material = mat
    for o in hidden:
        o.hide_render = False
    bg.inputs["Color"].default_value = saved_bg[0]
    bg.inputs["Strength"].default_value = saved_bg[1]
    sc.view_settings.view_transform = saved_vt
    bpy.data.objects.remove(sun)
    bpy.data.objects.remove(cam)

    s = rep["size"]
    print("RESULT " + json.dumps({
        "panels": paths, "labels": LABELS, "size": [s.x, s.y, s.z],
        "center": [center.x, center.y, center.z], "objects": rep["objects"],
        "tris": rep["tris"], "dist": dist, "engine": engine,
    }), flush=True)


main()
