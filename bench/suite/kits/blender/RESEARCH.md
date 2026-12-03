# Blender kit research

Goal: permissively licensed helper libraries, add-ons, assets and templates for
Blender 5.2 headless (bpy), CPU only. Web search was unavailable in this build, so
candidates were checked by direct download and known upstream licences; every URL in
`lib/VERSIONS.txt` was fetched and sha256-pinned.

## Python libraries

| Name | Licence | What it gives | Why |
|---|---|---|---|
| `bpy`, `bpy_extras`, `mathutils`, `numpy` | Blender GPL-2.0+ (bundled with the app) | the whole API, BVH, vectors, arrays | **IN** — shipped with Blender, zero install, no version drift |
| `fake-bpy-module` | MIT | static type stubs for IDEs | OUT — no runtime value, extra weight |
| `pygltflib` | MIT/BSD | read/write glTF in Python | OUT — Blender's built-in glTF IO already covers `--glb` |
| `trimesh` | MIT | mesh IO, repair, analysis | OUT — pip into Blender's Python; `bmesh` already does manifold/bbox |
| `blenderproc` | MIT | procurement + rendering pipeline | OUT — pip, heavy, GPU-oriented, fragile headless |
| add-on scaffolding (`blender-addon-template`) | MIT | cookiecutter for add-ons | OUT — the kit is scripts, not an installed add-on |

## Bundled add-ons

| Name | Licence | What it gives | Why |
|---|---|---|---|
| `add_mesh_extra_objects`, `add_curve_extra_objects` | GPL-2.0+ | extra primitives | OUT — GPL is outside the allowed list; primitives are 3 lines of bpy |
| `node_wrangler`, `rigify` | GPL-2.0+ | node/rig helpers | OUT — same licence reason; not needed for scenes |
| Blender asset browser ships | GPL-2.0+ | brushes/materials | OUT — same |

Conclusion: no external Python library is worth the install fragility. The kit is pure
`bpy` + `lib/kit.py`, so a fresh `blender -b --factory-startup` is all it needs.

## Assets

| Name | Licence | What it gives | Why |
|---|---|---|---|
| Poly Haven HDRIs + textures | CC0 1.0 | dawn HDRI 1k, wood/roof/stone diff+rough 1k | **IN** — tiny (~5.5 MB), high quality, no account |
| ambientCG | CC0 1.0 | large texture library | considered, not vendored — Poly Haven covered the needed surfaces |
| Kenney | CC0 | low-poly game packs | OUT — style mismatch for a hero pagoda; large zips |
| Quaternius | CC0 | low-poly models | OUT — same |
| BlenderKit / Sketchfab | mixed, account | models/textures | OUT — licence filtering and accounts; no trademarked characters |
| Poly Haven models | CC0 | scanned props | OUT — the template builds its own pagoda part |

## Templates

| Name | Licence | What it gives | Why |
|---|---|---|---|
| `template/build_scene.py` + `template/pagoda.py` (this kit) | MIT | working pagoda scene + seeded part | **IN** — matches the pagoda task domain |
| Blender Studio project files (Sprite Fright, Charge) | CC-BY 4.0 | full production scenes | OUT — CC-BY not in the allowed list |
| Blender bundled startup templates | GPL-2.0+ | general startup | OUT — no pagoda, GPL |

## Notes for the tools

- Blender 5.2 API drift: `Principled BSDF` socket names (`Specular IOR Level`,
  `Emission Color`), `Material.use_nodes`/`World.use_nodes` deprecated, default engine
  is `BLENDER_EEVEE` — so `kit.setup_render` always sets the engine explicitly and
  refuses EEVEE/OptiX/HIP.
- `object.dimensions` is the *local* bbox; `kit.bbox_report` uses
  `matrix_world @ bound_box` for a true world size (a rotated pyramid reads 12.8 m
  locally, 6.4 m in world).
- Headless Cycles CPU and Workbench both render fine at 320x180/16 samples (~0.3 s);
  Workbench is not needed because Cycles CPU is already cheap at test sizes.
