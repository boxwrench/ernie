# Cad kit research

Goal: permissively licensed helper libraries and templates for OpenSCAD 2021.01
(CPU only), plus a Python-side mesh checker. Candidates were checked by direct
download; every vendored URL is pinned by commit + sha256 in `lib/VERSIONS.txt`.

## OpenSCAD libraries

| Name | Licence | What it gives | Why |
|---|---|---|---|
| BOSL2 @ `2d4ebeb` | BSD-2-Clause | gears, threads, screws, attachments, rounding, shapes, math | **IN** — pinned commit, verified on 2021.01 (`spur_gear`, `threaded_rod`, `cuboid`); 5.2 MB of `.scad` |
| MCAD | LGPL-2.1 | gears, bearings, stepper/servo mounts | OUT — LGPL is allowed only for tools in the brief, and BOSL2 covers gears/bearings |
| NopSCADlib | GPL-3.0 | large parts library, bill of materials | OUT — copyleft, outside the allowed list |
| `threads.scad` (D. Kirschner) | not verified | metric/imperial threads | OUT — BOSL2 `threading.scad` covers it; licence unverified |
| OpenSCAD bundled examples | GPL-2.0+ | demo models | OUT — copyleft; not redistributed |

## Python / backend

| Name | Licence | What it gives | Why |
|---|---|---|---|
| trimesh 5.2.2 | MIT | STL IO, watertight/winding, volume, bounds, body count, rays | **IN** — the checker; installed in `.venv` |
| rtree 1.4.1 | Apache-2.0 | spatial index for trimesh ray queries | **IN** — wall-thickness sampling |
| numpy, Pillow | BSD-3 / MIT-like | arrays, image compositing | **IN** — already system packages |
| build123d 0.13.0 / CadQuery | Apache-2.0 | B-rep CAD, exact fillets, STEP | OUT — installs cleanly, but the venv is **1002 MB** (`cadquery-ocp` wheel ~67 MB), over the ~150 MB kit budget; no GPU deps, weight is disqualifying |
| manifold3d | Apache-2.0 | fast booleans / manifold checks | OUT — trimesh + OpenSCAD CGAL already cover manifold/export |

## Assets / templates

| Name | Licence | Why |
|---|---|---|
| none (CAD is code-first) | — | OpenSCAD PNG export needs no textures/HDRIs; Poly Haven CC0 considered and rejected |
| kit templates (bracket, scene, pagoda) | MIT | **IN** — match tasks t1/t2/t3; authored for this kit |
| Blender Studio / CC-BY project files | CC-BY 4.0 | OUT — not in the allowed licence list |

## Notes

- BOSL2's README requires OpenSCAD >= 2021.01; the pinned commit works with the
  installed 2021.01 (tested). Latest master also works, but the commit is pinned.
- `check.py` wall thickness is a sampled inward-ray estimate (face centroids),
  not an exact offset; treat `--min-wall` as a sanity floor.
- OpenSCAD is preinstalled at `~/.local/opt/openscad` and is not redistributed.
- Kit size: BOSL2 5.2 MB + `.venv` 20 MB + templates/tools, well under 150 MB.
