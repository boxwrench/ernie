# Godot kit

A starter kit for ERNIE doing creative/technical work in Godot 4.7 headless: notes
(`AGENTS.md`), GDScript helpers (`lib/`), CC0 assets (`lib/assets`), CPU-only tools
(`tools/`), a working pagoda scene + hero part + 2D controller example (`template/`),
and tests (`tests/run.sh`). Kit code is MIT; assets are CC0 (see `lib/VERSIONS.txt`).

## Layout

```
lib/voxel.gd          VoxelBuilder: integer voxel grid, box/cylinder/sphere/line,
                      hidden-face culling, to_mesh() -> ArrayMesh (vertex colours)
lib/kit.gd            metres, camera aim/fit, bbox/size reports, overlaps, materials
lib/platformer.gd     reference 2D controller (run/jump/coyote/buffer feel spec)
lib/assets/           Poly Haven CC0: dawn HDRI 1k + stone/wood/roof diff+rough 1k
tools/turntable.py    one model alone: 4 views + black silhouette + real size
tools/preview.py      a scene from N angles in one contact sheet
tools/render.py       scene -> PNG frames -> MP4 (llvmpipe, foreground, --estimate)
tools/inspect.py      headless: node counts, real size, cameras, overlaps, input actions
tools/fetch_libs.sh   re-download the assets, rewrite lib/VERSIONS.txt
template/main.tscn    example scene: voxel pagoda, plinth, trees, day-night cycle
template/pagoda.gd    example hero/part: parametric voxel pagoda (seeded, 2..9 tiers)
template/player/      example 2D controller scene (Player.tscn + level.tscn)
tests/run.sh          renders/builds the template, turntable, guards, inspect, logic, MP4
```

## Commands

```bash
# look at the pagoda alone: 5 views + real size
python3 tools/turntable.py template/main.tscn --node Pagoda

# quick scene contact sheet
python3 tools/preview.py template/main.tscn --views 4 --size 320

# check a scene's data headless
python3 tools/inspect.py template/main.tscn

# render a short clip (CPU; --estimate first)
python3 tools/render.py template/main.tscn --estimate
python3 tools/render.py template/main.tscn --frames 24 --res 640x360 --out clip.mp4

# run the tests
bash tests/run.sh
```

## Rules

- **CPU only.** llvmpipe + `gl_compatibility`; the tools verify the GL renderer is
  llvmpipe and refuse otherwise. No Vulkan/EEVEE/GPU.
- **1 unit = 1 m, Y up.** The turntable and inspect print the real size; auto-fit
  views can hide a scale error, so always read the printed size.
- **Foreground only.** A backgrounded render is killed when the shell call returns.
- **Tiny test renders.** 320x320 or so, few frames, one heavy process at a time. The
  tools wait for >= 3 GB free memory before starting Godot.
- **Headless for logic.** `--headless` renders nothing; use `--script` for logic and
  the windowed llvmpipe path for screenshots/movies.

Assets are fetched from Poly Haven (CC0 1.0) and pinned by URL + sha256 in
`lib/VERSIONS.txt`. `tools/fetch_libs.sh` re-creates them.
