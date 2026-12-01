# Working notes for this folder

Learned from earlier runs on tasks like this one.

1. **Short steps.** Plan in a few lines, act, check, adjust. Long single stretches of reasoning have ended earlier runs
   with nothing delivered.
2. **Numbers in code.** Compute clearances, coordinates and timings in a Python snippet and print them; don't derive them
   in prose.
3. **CAD: spec first.** Before modelling, write `spec.json`: parts, key dimensions, interfaces between parts, clearances.
   If the task leaves a value open, pick a sensible one, record it there, and move on. Build the model from the spec.
4. **Deliver first.** Within the first third of your time, have every required file present (working version plus a
   README with the required sections). Then verify and refine.
5. **One check per requirement.** A short script per requirement is enough; don't build a test framework.

## Helpers in ./toolkit (use these rather than writing your own)

- `python3 toolkit/measure_stl.py a.stl [b.stl] [--probe x,y,z dx,dy,dz]`: bbox, volume, watertight, overhang share, ray hits.
- `blender -b -P toolkit/render_views.py -- <folder> cad|blend <out_dir>`: standard views of STLs or `.blend` cameras.
- `toolkit/examples/`: a parametric OpenSCAD part with a keyed joint, and a Blender build-then-verify script. Copy the patterns.
- `toolkit/blender5_notes.md`, `toolkit/godot4_notes.md`: API names that changed in recent versions.

## Environment

`/tmp` doesn't persist between shell calls (use `./tmp/`). No display: render headless. RAM is tight: keep renders modest.
