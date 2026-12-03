# Studio lessons

## Run 1: kaiju film (ERNIE v3, low effort, 2026-12-01, 97 min of a 180 min cap, 93 steps, 38.6K tokens, 0 continues)

Result: a complete 40 s film on brief (approach, pagoda, Mothra, beam battle, climax). Pagoda, Mothra's lit wings,
the beam and spine glow work. Godzilla reads as a stack of spheres; several tilted horizons; stray floating blocks;
a white sun-halo band across many shots.

| # | Evidence | Pattern | Fix for run 2 |
|---|---|---|---|
| 1 | PLAN.md at 2 min, 11-shot list with scale cues, light arc | Plans well from the notes | keep |
| 2 | First full preview at 7 min; final render launched at 25 min after ~3 previews | Skips the refinement passes the notes ask for, despite 2.5 h left | **gate**: `render_film.py` refuses a full render until `PLAN.md` has 3 `Pass N:` entries (preview, weakest three, fix) — `--force` overrides |
| 3 | `nohup … &` render killed at frame 25 when the bash call returned; ERNIE read the stalled log as "buffering" and waited 15 min | Harness kills detached processes; progress printed too rarely to notice | notes: run renders in the foreground with a long timeout; tool prints progress every 30 frames and a heartbeat |
| 4 | Real cost 1.67 s/frame (template 0.6) → 33 min render; one full re-render of the climax range | Render budget unknown up front | notes: render a 2 s test range first (`--from/--to`) and read s/frame; tool estimates the full time |
| 5 | Godzilla = spheres + spines | Hero creature built from primitives, not a silhouette | **voxel helper `fromProfiles(side, front, top)`** (visual hull from ASCII masks) + a worked creature example; notes: draw the side profile first |
| 6 | Mothra close-up took 3 tries ("read as a winged ship"; fixed by camera angle) | Good self-critique where it did look | keep; prompt the same check for every hero |
| 7 | Tilted horizons in shots 1–3; floating slabs in the sky | Unintended camera roll; stray objects | notes: keep the horizon level unless the shot calls for it; check each preview for stray objects |
| 8 | Bright halo band across the sky in many shots | Sun near the lens axis + bloom | already in notes; add to the pass checklist |
| 9 | Wrote its own `tools/look.py` (ASCII view of a frame) | Builds its own checking tools | consider shipping a pixel-measure tool |

## Run 2 (studio v2: 24-line checklist, turntable + silhouette, fromProfiles, --proxy, 3-pass gate)

Result: 81 min (run 1: 97), process followed end to end, three logged passes, no `--force`, no dead renders, no
continuations. **The film is worse than run 1**: every shot is a low camera in the sand with a giant green block
(Godzilla, scaled up) filling half the frame; the pagoda and Mothra are barely visible.

| # | Evidence | Pattern | Fix for run 3 |
|---|---|---|---|
| 10 | Godzilla turntable redone 6 times in 8 min (journal 07:57–08:05); Mothra in 2; silhouettes read | Turntable + `fromProfiles` used exactly as intended; hero shapes better than run 1 | keep |
| 11 | First film preview (08:10) black frames with cameras inside an orange box; Pass 1 = "pagoda ~30 units deep engulfed the island", fixed by `scale 0.12`; island `scale 0.5`, heroes `0.85` | Heroes built in their own units, then shrunk/grown ad hoc: no shared world scale, so cameras end up inside or under giants | **scale contract** in notes/template: 1 unit = 1 m, island radius, hero heights (e.g. Godzilla 50, pagoda 30), cameras never inside a bounding box |
| 12 | Passes judged by "green coverage 0.15–0.19, orange 0.02–0.06" | Replaced looking with a pixel-colour metric; the metric passed while every frame was framed wrong | pass lines must name the shot and what a viewer sees; ship a **layout map** (`tools/layout.py`: top-down + side plot of bounding boxes and camera paths) so framing is checkable without trusting vision |
| 13 | 08:14–08:19 debug stills (normals, cube, red, hemi) chasing dark frames | Lighting rabbit hole caused by cameras inside geometry | layout map would show it in one image |
| 14 | Gate never tripped: it logged 3 passes on its own before the full render | The checklist alone carried the pass discipline | gate is cheap insurance; keep |
| 15 | `heroes/pagoda.js: new VoxelModel(64)`, `mothra.js: new VoxelModel(30)` / `(24)`; Godzilla used the default | **Root cause of 11**: read `VoxelModel(size)` as a grid size, not the voxel edge length, so the pagoda's voxels were 64 units (7.7 after its 0.12 fix) and Mothra's 25: buildings-sized blocks swallowed the island and the cameras. The turntable auto-fits, so every hero looked right alone | **API fix**: `new VoxelModel({ voxel: 0.5 })` (or warn above 2), and turntable prints the model's real size in metres next to the views |

## Smoke ablation (same still-image task, 25 min cap, one run per arm, after the VoxelModel size guard)

| Arm | Wall | Steps | Used | Still |
|---|---|---|---|---|
| bare (three.js + 10-line page + preview) | 11 min | 38 | 18 previews, smooth primitives | clean, golden hour right, pagoda reads; Godzilla a smooth teddy-bear figure |
| kit (+ voxel.js, fx.js, template, turtle, turntable) | 17 min | 50 | template, 6 turntables, 14 previews | best: crouched voxel kaiju with tail, glowing pagoda, reflections; sun bloom washes the left third |
| kit + v2 checklist | 15 min | 38 | template, 5 turntables, fromProfiles, PLAN.md | blocky but readable kaiju, good pagoda; lost golden hour (blue sky), sun glare blob |

All three got scale right with sizes stated in the prompt. The kit (template + voxel helpers + turntable) carries
the visible gain; the checklist added no visible gain on a single still. n = 1 per arm.

## Run 3 (kit + 8-line notes, sizes in the brief, VoxelModel guard)

Result: 102 min (6 h cap unused), 42 s film, best of the three runs. Scale right everywhere; Godzilla (glowing
plates, wading pose), Mothra (orange/black wings with glowing eye-spots) and the pagoda all read; the 0–26 s half has
real cinematic shots (wade-in with Mothra overhead and pagoda behind; Mothra over the lit pagoda; three-way standoff).
The 26–42 s battle washes out in sun haze.

| # | Evidence | Pattern | Fix |
|---|---|---|---|
| 16 | Sizes in the brief + size readout: no scale errors | Stated sizes are the single biggest fix | keep sizes in every brief |
| 17 | Measured hero coverage by hiding each hero and diffing frames; caught Godzilla fully submerged and Mothra hidden behind him | Invents measurable checks when vision is weak | ship a `tools/coverage.py` (per-hero screen share per shot) |
| 18 | Pass 4: found that identical seeks gave different pixels (water uniform read last frame's camera matrix), fixed, re-rendered | Strong self-verification | template: place camera and update matrices before water/sun uniforms |
| 19 | Sun haze swamps 26–42 s; "sun out of the lens" was cut with the 24-line notes | Some rules fixed real faults: keep rules that name a failure ERNIE actually produced | restore one line: sun out of the lens, check bloom/fog at the climax |

## Renderer speed (run 3's film, frames 600–659, two LongCat builders sharing the CPU)

| Setting | s/frame | 42 s film (1260 frames) |
|---|---|---|
| 1280x720, 1 worker | 1.00 | 21 min |
| 854x480, 1 worker | 0.87 | 18 min |
| 854x480, 4 workers (new default) | 0.36 | 7.5 min |
| 854x480, 8 workers | 0.26 | 5.4 min |

Resolution barely matters (SwiftShader cost is mostly per-frame work, not pixels); parallel workers do. Default 4
keeps memory modest while the model server runs (each Chrome ~0.3–0.5 GB).
