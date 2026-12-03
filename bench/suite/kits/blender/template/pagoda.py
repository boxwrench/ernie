"""Example hero/part: a small parametric pagoda (MIT). Used by template/build_scene.py.

    import pagoda
    objs = pagoda.build_pagoda(tiers=5, seed=0, base=4.5, loc=(0, 0, 1))

1 unit = 1 m, Z up. The seed only changes proportions/ornament within +/-10%, so the
same seed always gives the same building. Each tier is body + balcony + roof; the top
tier gets a finial. Materials come from the caller so the example stays render-agnostic.
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kit  # noqa: E402


def build_pagoda(tiers=5, seed=0, base=4.5, tier_h=1.15, loc=(0, 0, 0), mats=None,
                 collection="Pagoda"):
    if not 2 <= int(tiers) <= 9:
        raise kit.KitError(f"tiers must be 2..9, got {tiers!r}")
    mats = mats or {}
    rng = random.Random(seed)
    objs = []
    col = bpy.data.collections.get(collection) or bpy.data.collections.new(collection)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    w = float(base)
    z = float(loc[2])
    x, y = float(loc[0]), float(loc[1])
    for i in range(int(tiers)):
        body_h = tier_h * rng.uniform(0.9, 1.1)
        roof_h = body_h * 0.7 * rng.uniform(0.9, 1.1)
        overhang = w * rng.uniform(0.35, 0.5)
        body = kit.add_box(f"Tier{i+1}_Body", size=(w, w, body_h),
                           loc=(x, y, z + body_h / 2.0), mat=mats.get("wood"))
        balcony = kit.add_box(f"Tier{i+1}_Balcony", size=(w + 2 * overhang, w + 2 * overhang, 0.1),
                              loc=(x, y, z + 0.05), mat=mats.get("lacquer"))
        roof = kit.add_pyramid_roof(f"Tier{i+1}_Roof", base=w + 2 * overhang,
                                    height=roof_h, loc=(x, y, z + body_h + roof_h / 2.0),
                                    mat=mats.get("roof"))
        objs += [body, balcony, roof]
        if i == 0:
            door = kit.add_box(f"Door", size=(w * 0.32, 0.06, body_h * 0.62),
                               loc=(x, y - w / 2.0 - 0.03, z + body_h * 0.31),
                               mat=mats.get("lacquer"))
            objs.append(door)
        z += body_h + roof_h * 0.55
        w *= 0.86
    finial = kit.add_cylinder("Finial", radius=base * 0.03, depth=tier_h * 0.7,
                              loc=(x, y, z + tier_h * 0.35), vertices=12,
                              mat=mats.get("gold"))
    tip = kit.add_cylinder("FinialTip", radius=base * 0.012, depth=tier_h * 0.5,
                           loc=(x, y, z + tier_h * 0.9), vertices=8,
                           mat=mats.get("gold"))
    objs += [finial, tip]

    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return objs


if __name__ == "__main__":
    kit.reset_scene()
    m = kit.make_material("Wood", base=(0.35, 0.2, 0.1, 1), rough=0.6)
    objs = build_pagoda(tiers=5, seed=0, mats={"wood": m})
    print("pagoda:", len(objs), "objects;", kit.format_size(kit.bbox_report(objs)))
