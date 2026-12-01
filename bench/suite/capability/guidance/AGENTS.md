# How to work here (tool-work guidance)

These notes come from watching earlier runs on tasks like yours. They are about working efficiently, not about what to
build.

## Pace

- **Think in short steps.** Plan in a few lines, act, look at the result, adjust. A single long stretch of reasoning
  (thousands of tokens) has ended earlier runs with nothing delivered. If you notice you are working through many cases
  in your head, stop and write a small script instead.
- **Do arithmetic in code.** Clearances, tolerances, coordinates, timing: compute them in a Python snippet and print the
  numbers, then decide. Don't derive them in prose.
- **Deliver first, then improve.** Within the first third of your time, have every required file present (a working
  version, plus a README stub with the sections the task asks for). Then verify and refine. Earlier runs finished
  perfect work but ran out of time before writing the README.
- **Size verification to the task.** One focused check per requirement is enough. Don't build a test framework when a
  20-line script answers the question.

## Use what's here

`./toolkit/` has ready-made helpers. Use them instead of writing your own:

| Helper | Does |
|---|---|
| `python3 toolkit/measure_stl.py part.stl [more.stl]` | bbox, size, volume, triangle count, watertight check, overhang share; `--probe x,y,z dx,dy,dz` reports ray hits (for holes and cut-outs) |
| `blender -b -P toolkit/render_views.py -- <folder> cad\|blend <out_dir>` | standard views of every STL (three angles), or of each `.blend` through its camera |
| `toolkit/blender5_notes.md` | Blender 5.x API names that differ from older versions |
| `toolkit/godot4_notes.md` | Godot 4 API changes and a headless test pattern (simulated input, physics frames, JSON results) |

## Environment facts

- Files outside this folder don't persist between your shell calls in `/tmp`: keep scratch files in `./tmp/` here.
- There is no display. Render with headless tools (`blender -b`, `openscad -o file.png`, Godot `--headless`).
- RAM is tight because the model server uses most of it. Keep renders modest (EEVEE or a few Cycles samples) unless the
  task needs more.
