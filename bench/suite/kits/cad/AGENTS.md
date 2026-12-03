# Cad kit (OpenSCAD 2021.01, millimetres)
- `template/bracket.scad`: parametric L-bracket (origin at the outside corner, X along the base, Z up). `template/scene.scad`: bracket bolted to a plate. `template/pagoda.scad`: 5-tier stackable pagoda (`part = "base"/"tier"/"finial"/"assembly"`).
- `lib/BOSL2/`: pinned BOSL2 (BSD-2) for gears, threads, attachments, rounding. `include <BOSL2/std.scad>`. `lib/kit.scad`: holes, counterbores, standoffs, stack keys.
- Export: `openscad part.scad -o part.stl`. Render: `python3 tools/render.py part.scad --out part.png`.
- Look at one part alone: `python3 tools/turntable.py part.scad` -> 4 views + silhouette + real size in mm. The views auto-fit, so always read the printed size.
- Measure it: `.venv/bin/python tools/check.py part.stl --expect 40x20x30 --expect-volume 6387.8 --min-wall 0.8 --parts 1` (watertight, bbox, volume, wall, parts).
- CPU only: LIBGL_ALWAYS_SOFTWARE=1, no GPU, no EEVEE/HIP/OptiX. Run OpenSCAD in the foreground. Re-fetch libs + venv: `tools/fetch_libs.sh`.
