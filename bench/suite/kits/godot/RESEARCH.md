# Godot kit research

Goal: permissively licensed helper libraries, assets and templates for Godot 4.7
headless (GDScript), CPU only. Web search was unavailable in this build, so candidates
were checked by direct download and known upstream licences; every URL in
`lib/VERSIONS.txt` was fetched and sha256-pinned.

## Engine

| Name | Licence | What it gives | Why |
|---|---|---|---|
| Godot 4.7.2 (`~/.local/opt/godot`) | MIT | the engine, GDScript, gl_compatibility renderer | **IN** — the app; CPU path is llvmpipe + GL compatibility |
| Vulkan / EEVEE | engine | hardware rendering | OUT — GPU forbidden; tools refuse non-llvmpipe |

## GDScript helper libraries

| Name | Licence | What it gives | Why |
|---|---|---|---|
| `lib/voxel.gd`, `lib/kit.gd` (this kit) | MIT | voxel mesh builder, camera fit, bbox/size, overlaps | **IN** — small, pinned, no install |
| GUT | MIT | editor unit-test framework | OUT — plugin install + version drift; kit ships a 12-check headless script |
| gdUnit4 | MIT | unit-test framework | OUT — same; needs editor plugin |
| WAT | MIT | unit-test framework | OUT — same |
| godot-jolt | MIT | Jolt physics extension | OUT — native lib, overkill for the tasks |
| gdtoolkit | MIT | GDScript parser/linter/formatter | considered, not vendored — dev-time only, no runtime value |
| godot-voxel | LGPL/GPL | voxel terrain module | OUT — licence outside the allowed list, heavier than needed |

## Assets

| Name | Licence | What it gives | Why |
|---|---|---|---|
| Poly Haven HDRIs + textures | CC0 1.0 | dawn HDRI 1k, stone/wood/roof diff+rough 1k | **IN** — tiny (~5.5 MB), no account, pinned |
| ambientCG | CC0 1.0 | large texture library | considered, not vendored — Poly Haven covered the needed surfaces |
| Kenney | CC0 | low-poly game packs | OUT — style mismatch for a hero pagoda; large zips |
| Quaternius | CC0 | low-poly models | OUT — same |
| BlenderKit / Sketchfab | mixed, account | models/textures | OUT — licence filtering and accounts; no trademarked characters |

## Templates / examples

| Name | Licence | What it gives | why |
|---|---|---|---|
| `template/main.tscn` + `template/pagoda.gd` (this kit) | MIT | working pagoda scene + seeded hero part | **IN** — matches the 3D pagoda task domain |
| `template/player/` + `lib/platformer.gd` (this kit) | MIT | reference 2D controller + test level | **IN** — matches the controller feel spec |
| Godot demo projects (2D platformer, 3D) | MIT | full demos | OUT — large, not pinned, and the kit's examples are smaller |
| Blender Studio project files | CC-BY 4.0 | production scenes | OUT — CC-BY not in the allowed list |

## Notes for the tools

- Godot 4 API drift: `KinematicBody2D` -> `CharacterBody2D`, `move_and_slide(velocity)` ->
  `move_and_slide()`, `yield` -> `await`; `.tscn` is `format=3`. `set()` conflicts with
  `Object.set`, so the voxel builder uses `put()`.
- `--headless` uses a dummy renderer: `get_viewport().get_texture()` is null. Logic tests
  run headless; screenshots/movies need a window with llvmpipe. `--resolution` sizes the
  window (and screenshots) but `--write-movie` records at the project viewport size, so
  `tools/render.py` scales with ffmpeg.
- Multiple `WorldEnvironment` nodes: hiding one does not disable it, so the tools remove
  the scene's environments and add their own for the turntable/silhouette.
