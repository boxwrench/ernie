# Blender

Tool: **Blender 5.2 LTS**, headless only (`blender -b -P script.py`, `blender -b file.blend -f N`). The model writes
Python against `bpy`. Graders open the delivered `.blend` in Blender and inspect the data, so a pretty render with the
wrong scene underneath fails.

| Arm | Task | Graded by |
|---|---|---|
| `bl_t1_spec` | `tasks/t1_spec.md`: an exact scene from a written spec, saved and rendered | `hidden/check_blender.py t1`: names, transforms, dimensions, modifiers, material values, camera aim, render settings, image |
| `bl_t2_generator` | `tasks/t2_generator.md`: a parametric pagoda generator CLI, a turntable, a glTF export; final stage `--textured` (shader-node surfaces, baked into the glTF) | `hidden/check_blender.py t2`: the grader runs the generator at 3 / 5 / 7 tiers and seed changes; budgets; animation; glTF re-import |
| `bl_fix` | `tasks/fix.md` + `hidden/make_broken.py`: a scene with six planted faults | `hidden/check_blender.py fix`: each planted fault fixed? anything else broken? |
| `bl_t3_shot` | `tasks/t3_shot.md`: a 10 s cinematic pagoda shot at dawn | `../../checks.py` video checks plus the `../../BENCH.md` rubric |

Set up the Fix arm before the run: `blender -b -P hidden/make_broken.py -- <workdir>/broken.blend`.

What separates models here: `bpy` API drift (5.x renamed and removed things models learned on 2.8–4.x), getting
`matrix_world` and camera aim right, and whether it re-opens its saved `.blend` to check it or trusts its script.
