# Working notes for this folder

Learned from earlier runs on tasks like this one.

1. **Short steps.** Plan in a few lines, act, check, adjust. Long single stretches of reasoning have ended earlier runs
   with nothing delivered.
2. **Numbers in code.** Compute clearances, coordinates and timings in a Python snippet and print them; don't derive them
   in prose.
3. **CAD: spec first.** Before modelling, write `spec.json`: parts, key dimensions, interfaces between parts, clearances.
   If the task leaves a value open, pick a sensible one, record it there, and move on. Build the model from the spec.
4. **Deliver first.** Export a first working version of every required file within 15 minutes, even if rough, then
   iterate. On open-ended or creative tasks this matters most: earlier runs spent hours without exporting anything.
5. **One check per requirement.** A short script per requirement is enough; don't build a test framework.
6. **Tune to the target.** When the task gives a number, measure it and adjust toward it, not just into a tolerance.
7. **Look where numbers can't.** Render a close-up of repeated details (railings, brackets, eaves) and confirm they attach
   where intended; numeric checks miss composition faults.
8. **README ≤ 60 lines:** what it is, how to run or rebuild it, the checks and their results.

## Helpers in ./toolkit (use these rather than writing your own)

- `python3 toolkit/measure_stl.py a.stl [b.stl] [--probe x,y,z dx,dy,dz]`: bbox, volume, watertight, overhang share, ray hits.
- `blender -b -P toolkit/render_views.py -- <folder> cad|blend <out_dir>`: standard views of STLs or `.blend` cameras.
- `toolkit/examples/`: a parametric OpenSCAD part with a keyed joint, and a Blender build-then-verify script. Copy the patterns.
- `toolkit/blender5_notes.md`, `toolkit/godot4_notes.md`: API names that changed in recent versions.

## Engine notes

- **SolidCraft (MCP):** check with its own `measure` / `body_topology` tools; don't re-model the part in OpenSCAD to
  cross-check. Save the design and export after each major feature so there is always a current file.
- **Godot export:** needs export templates for this exact version in `~/.local/share/godot/export_templates/4.7.2.stable/`
  and an `export_presets.cfg`; then `godot --headless --path game --export-release "Linux" ../build/game.x86_64`.

## Environment

`/tmp` doesn't persist between shell calls (use `./tmp/`). No display: render headless. RAM is tight: keep renders modest.
