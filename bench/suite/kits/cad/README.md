# Cad kit

A starter kit for ERNIE doing creative/technical work in OpenSCAD 2021.01: notes
(`AGENTS.md`), a pinned helper library (`lib/BOSL2`, BSD-2) plus small OpenSCAD
helpers (`lib/kit.scad`), CPU-only tools (`tools/`), working examples
(`template/`), and tests (`tests/run.sh`). Kit code is MIT; BOSL2 is BSD-2.

## Layout

```
lib/BOSL2/           vendored BOSL2 at a pinned commit (gears, threads, attachments, rounding)
lib/kit.scad         holes, counterbores, standoffs, stack keys (1 unit = 1 mm)
tools/render.py      .scad/.stl -> PNG (CPU software GL, foreground, --force for >4000 px)
tools/turntable.py   one model alone: 4 ortho views + black silhouette + real size in mm
tools/check.py       trimesh: watertight, volume, bbox (mm), sampled wall, part count
tools/fetch_libs.sh  re-download BOSL2, recreate .venv, rewrite lib/VERSIONS.txt
template/bracket.scad  example hero/part: parametric L-bracket (task t1 spec)
template/scene.scad    example scene: bracket bolted to a plate (multi-part assembly)
template/pagoda.scad   example hero model: 5-tier stackable pagoda (task t3 shape)
tests/run.sh           builds/renders the templates, turntable, guards, checker
```

## Commands

```bash
# export and render the bracket
openscad template/bracket.scad -o bracket.stl
python3 tools/render.py template/bracket.scad --out bracket.png --imgsize 800x600

# look at it alone: 4 views + silhouette + real size
python3 tools/turntable.py template/bracket.scad

# measure it against a spec
.venv/bin/python tools/check.py bracket.stl --expect 40x20x30 \
    --expect-volume 6387.8 --min-wall 0.8 --parts 1

# pagoda: assembly and one tier
openscad template/pagoda.scad -o pagoda_assembly.stl
openscad -D 'part="tier"' -D 'tier_num=3' template/pagoda.scad -o tier3.stl

# run the tests
bash tests/run.sh
```

## Rules

- **CPU only.** OpenSCAD PNG export runs with `LIBGL_ALWAYS_SOFTWARE=1`; no GPU,
  no EEVEE/HIP/OptiX. Tools wait for >= 3 GB free memory and run in the foreground.
- **1 unit = 1 mm.** The turntable and checker print the real size; auto-fit views
  can hide a scale error, so always read the printed size.
- **Measure, don't eyeball.** ERNIE's vision is weak: use `check.py` for watertight,
  bbox, volume, wall thickness and part count, and `turntable.py` for the silhouette.
- **Tiny test renders.** 320x180, one heavy process at a time.

BOSL2 is fetched from GitHub at a pinned commit and sha256-recorded in
`lib/VERSIONS.txt`; `tools/fetch_libs.sh` re-creates it and the `.venv`.
