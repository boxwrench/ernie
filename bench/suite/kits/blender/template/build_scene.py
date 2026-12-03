"""Example scene: a pagoda on a stone plinth at dawn (Cycles CPU). MIT.

  blender -b --factory-startup -P template/build_scene.py -- --outdir .
  blender -b --factory-startup -P template/build_scene.py -- --outdir /tmp/x --samples 8 --res 320x180

Builds scene.blend and render.png in --outdir. Uses template/pagoda.py for the hero
part and lib/kit.py for everything else. 1 unit = 1 m, Z up.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "lib"))
sys.path.insert(0, HERE)
import kit   # noqa: E402
import pagoda  # noqa: E402

ASSETS = os.path.join(ROOT, "lib", "assets")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"outdir": ".", "samples": 64, "res": "1280x720", "engine": "CYCLES",
           "seed": 0, "tiers": 5, "render": True, "save": True}
    i = 0
    while i < len(argv):
        k = argv[i].lstrip("-").replace("-", "_")
        if k in ("render", "save"):
            opt[k] = argv[i + 1].lower() not in ("0", "false", "no")
            i += 2
        elif k in opt:
            opt[k] = argv[i + 1]
            i += 2
        else:
            i += 1
    return opt


def main():
    opt = parse_args()
    outdir = os.path.abspath(opt["outdir"])
    os.makedirs(outdir, exist_ok=True)
    w, h = opt["res"].lower().split("x")
    sc = kit.reset_scene()
    kit.setup_render(engine=opt["engine"], samples=int(opt["samples"]), res=(int(w), int(h)))

    def tex(name, diff, rough=None):
        p = os.path.join(ASSETS, "textures", diff)
        if os.path.isfile(p):
            return kit.make_textured_material(name, p,
                                               os.path.join(ASSETS, "textures", rough)
                                               if rough and os.path.isfile(os.path.join(ASSETS, "textures", rough)) else None)
        return kit.make_material(name, base=(0.5, 0.5, 0.5, 1), rough=0.8)

    stone = tex("Stone", "stone_floor_diff_1k.jpg", "stone_floor_rough_1k.jpg")
    stone_plain = kit.make_material("StonePlain", base=(0.30, 0.30, 0.32, 1), rough=0.9)
    lacquer = kit.make_material("Lacquer", base=(0.55, 0.05, 0.04, 1), rough=0.35)
    wood = tex("Wood", "wood_floor_diff_1k.jpg", "wood_floor_rough_1k.jpg")
    roof = tex("Roof", "roof_tiles_diff_1k.jpg", "roof_tiles_rough_1k.jpg")
    gold = kit.make_material("Gold", base=(0.83, 0.66, 0.25, 1), rough=0.3, metallic=1.0)

    ground = kit.add_ground(40.0, mat=stone)
    plinth = kit.add_box("Plinth", size=(4.0, 4.0, 1.0), loc=(0, 0, 0.5), mat=stone_plain)
    kit.add_bevel(plinth, width=0.05, segments=3)
    objs = pagoda.build_pagoda(tiers=int(opt["tiers"]), seed=int(opt["seed"]), base=4.0,
                               loc=(0, 0, 1.0),
                               mats={"wood": wood, "lacquer": lacquer, "roof": roof,
                                     "gold": gold})

    hdri = os.path.join(ASSETS, "hdri", "qwantani_dawn_puresky_1k.hdr")
    kit.add_world_sky(hdri=hdri if os.path.isfile(hdri) else None,
                      color=(0.05, 0.07, 0.12, 1.0), strength=1.0)
    sun = kit.add_sun("Sun", energy=3.0, angle_deg=2.0, direction=(-1.0, -0.35, -0.4))
    sun.data.color = (1.0, 0.72, 0.45)
    kit.add_three_point(target=(0, 0, 3.0), dist=12.0, key=600.0, fill=200.0, rim=400.0)

    rep = kit.bbox_report(objs)
    center = rep["center"]
    radius = max((Vector(c) - center).length for o in objs for c in o.bound_box)
    dist = kit.fit_distance(radius, lens=50.0, sensor=36.0,
                            aspect=float(w) / float(h), margin=1.15)
    az, el = math.radians(35.0), math.radians(12.0)
    loc = (center.x + dist * math.sin(az) * math.cos(el),
           center.y - dist * math.cos(az) * math.cos(el),
           center.z + dist * math.sin(el))
    kit.add_camera("Cam", loc=loc, target=center, lens=50.0)

    print("scene:", kit.format_size(rep))
    if opt["save"]:
        print("saved:", kit.save_blend(os.path.join(outdir, "scene.blend")))
    if opt["render"]:
        print("rendered:", kit.render_still(os.path.join(outdir, "render.png")))
    return 0


main()
