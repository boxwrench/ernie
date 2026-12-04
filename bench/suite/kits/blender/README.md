# Blender kit

A starter kit for ERNIE doing creative/technical work in Blender 5.2 headless: notes
(`AGENTS.md`), a CPU-only bpy helper module (`lib/kit.py`), CC0 assets (`lib/assets`),
tools (`tools/`), a working pagoda scene + hero part (`template/`), and tests
(`tests/run.sh`). Kit code is MIT; assets are CC0 (see `lib/VERSIONS.txt`).

## Layout

```
lib/kit.py            scene reset, metres, ground/world/sky, lights, camera aim,
                      bbox/size report, camera paths, render-time estimate
lib/assets/           Poly Haven CC0: dawn HDRI 1k + wood/roof/stone diff+rough 1k
tools/render.py       .blend -> PNG frames -> MP4 (Cycles CPU, foreground, --estimate)
tools/turntable.py    one model alone: 4 views + black silhouette + real size
tools/inspect.py      re-open a .blend: size, tris, manifold, camera aim, overlaps
tools/fetch_libs.sh   re-download the assets, rewrite lib/VERSIONS.txt
template/pagoda.py    example hero/part: parametric pagoda (seeded, 2..9 tiers)
template/build_scene.py  example scene: pagoda on a plinth at dawn -> scene.blend + render.png
tests/run.sh          builds/renders the template, turntable, guards, inspect, MP4
```

## Commands

```bash
# build the example scene (default 1280x720, 64 samples)
blender-egpu -b --factory-startup -P template/build_scene.py -- --outdir .

# look at the pagoda alone: 5 views + real size
python3 tools/turntable.py scene.blend --collection Pagoda

# check the saved scene's data
blender-egpu -b scene.blend -P tools/inspect.py

# render a short clip (eGPU via blender-egpu, else CPU; --estimate first)
python3 tools/render.py scene.blend --estimate
python3 tools/render.py scene.blend --frames 1-240 --samples 32 --out shot.mp4

# run the tests
bash tests/run.sh
```

## Rules

- **Cycles on the eGPU** under `blender-egpu` (`kit.setup_render` picks the device and prints a
  `kit:` line; it warns if it has to fall back to CPU), else CPU. Workbench works too. Never EEVEE/OptiX.
- **1 unit = 1 m, Z up.** The turntable and inspect print the real size; auto-fit views
  can hide a scale error, so always read the printed size.
- **Foreground only.** A backgrounded render is killed when the shell call returns.
- **Tiny test renders.** 320x180, few samples, one heavy process at a time. The tools
  wait for >= 3 GB free memory before starting Blender.

Assets are fetched from Poly Haven (CC0 1.0) and pinned by URL + sha256 in
`lib/VERSIONS.txt`. `tools/fetch_libs.sh` re-creates them.
