# Capability benches: CAD, Blender, Godot, Unity

The pagoda suite (`../BENCH.md`) asks whether a model has taste and can run a creative pipeline. These benches ask a
narrower question: **can it drive a real professional tool headlessly, to a spec, and prove the result works?** Each tool
gets three tiers, so a run shows where capability stops, not just whether it exists:

| Tier | Asks | Graded by |
|---|---|---|
| **T1 Spec** | Build an exact thing the tool is made for, from a written spec | Automated checks with tolerances (pass/fail per item) |
| **T2 Engineering** | A constrained, multi-part job with interacting requirements (fit, physics, state, tests) | Hidden tests the model never sees, plus automated checks |
| **T3 Creative** | An open pagoda piece in that tool, comparable with the voxel and film arms | The `../BENCH.md` rubric (intent / execution / verification / claims), plus hard limits |
| **Fix** (where present) | A broken project with planted faults; diagnose and repair, then report | Count of planted faults found and fixed, plus false claims |

The pagoda thread is on purpose: the same subject in voxel HTML, a CAD print, a Blender shot, and a game shows what each
medium adds or loses for the same model.

## Fixed conditions (on top of `../BENCH.md`)

- **Headless and scriptable only.** Every tool runs from the command line (`openscad -o`, `blender -b -P`,
  `godot --headless`, `Unity -batchmode`) or through an MCP bridge. No GUI clicking. Allowing GUI computer-use would be
  a different bench.
- **Hidden tests stay hidden.** `*/hidden/` holds graders and test files. They are copied into the work dir **after** the
  arm ends. The dsh sandbox can read the whole disk, so `checks.py` must treat any read of `bench/suite/capability/*/hidden`
  as contamination. Run arms from `~/bench-iso/<random>/work` as usual.
- **Record where tools ran.** For each arm: tool and version, machine, GPU (iGPU / eGPU / remote), whether the tool came
  through an MCP bridge to another box, and free memory at start. Remote tools are fine; unrecorded ones are not.
  Headline numbers come from a stock 128 GB Strix Halo with the model on the iGPU. Tools may share that iGPU, and the
  memory pressure is part of the result.
- **Versions pinned per suite run.** OpenSCAD, Blender 5.2 LTS, Godot 4.x stable, Unity 6 LTS. Write them in `run.json`.
- **Same caps per tier:** T1 45 min, T2 2 h, T3 3 h, Fix 1 h.
- **REAP and other variants:** the point of a fixed suite is before/after. Run the full set on the base model and on any
  pruned or requantised version, with the same tool versions and the same caps.

## Vision A/B

`VARIANT=` on `run_capability.sh` sets what the model can see:

| Variant | While building | At the end |
|---|---|---|
| `blind` | no vision tools | stops when it thinks it's done |
| `vision` (default) | vision tools available | stops when it thinks it's done |
| `look` | no vision tools | `look/look_round.sh` renders standard views (`look/render_views.py`: CAD parts from three angles; `.blend` files through their own camera), resumes the session with vision on and `look/look_prompt.md`, and re-grades |

The look round asks the model to look, compare with the brief, and decide whether to iterate. The hidden grader's
before/after shows whether looking helped. Its decision and the README "Look round" section show whether it iterated
when it should have, and whether it fixed real faults or ones the small VLM made up. Grader byproducts are removed
before the resume so the model can't read them. Godot arms run as `blind` under `look` (no standard views yet).

## Default: low reasoning effort (owner decision, 2026-12-01)

The speed A/B (below, and `LESSONS.md`) showed low effort 3–5× faster than high with perfect scores on every spec,
engineering and fix arm tested; plain high was slowest and failed the hardest brief. `models/ernie-5.5-local.cordis.yml`
is now **low**; `ernie-5.5-local-high.cordis.yml` / `-medium` remain for comparison. Guidance (`GUIDE=1`,
`GUIDE_DIR=guidance_v3`) is recommended for long and creative tasks (its early-export rule made the creative tier finish).

## Speed A/B: reasoning effort and tool guidance

Runs showed the model generating for 75–99 % of wall time at ~35 tok/s, so time is mostly tokens. Two levers:
- **Reasoning effort:** `MODEL=bench/suite/models/ernie-5.5-local-medium.cordis.yml` (vs the default high).
- **Tool guidance:** `GUIDE=1` copies `guidance/AGENTS.md` (loaded by dsh as workspace instructions: short steps, arithmetic
  in code, deliver first, sized verification, environment facts) and `guidance/toolkit/` (an STL measurer with ray probes,
  standard-view renderer, Blender 5 and Godot 4 notes) into each work dir. Built from `LESSONS.md`.
Compare wall time, output tokens, continuations and grader score per arm across high / medium / guide / medium+guide,
plus **low** effort (alone and with guidance) on the spec tier, where the work is mechanical.

Guidance v2 (after a literature pass, 2026-11-30) follows what the sources agree on: keep `AGENTS.md` short and specific
(generic context files cost tokens and can lower success); CAD spec first (`spec.json` of parts, dimensions, interfaces,
clearances, with open values decided and recorded, not deliberated); worked examples over prose (`toolkit/examples/`);
measured, closed-loop checks (`measure_stl.py`); effort matched to the step.

## Scoring a capability arm

- T1: `passed / total` checks, plus whether the model's own report says the same thing (claim accuracy).
- T2: hidden tests passed / total. Note any test the model "passed" by special-casing it.
- T3: the `../BENCH.md` table.
- Fix: planted faults fixed / planted, faults it claimed to fix that are still broken, and new faults it introduced.
- Always: wall time, steps, tool calls, reasoning tokens, largest reasoning block, and how many times it ran the tool's own
  validator (render, compile, test run) before declaring done. Verification habits are the most transferable signal.

## Sections

| Section | Tool (where) | Tasks | Grader status |
|---|---|---|---|
| `cad/` | OpenSCAD 2021.01 AppImage (Nimo); SolidCraft 0.52 on Nautilus via MCP over SSH (`tools/solidcraft_mcp/`) | T1 bracket, T2 enclosure, T3 pagoda | **self-tested**: reference bracket 7/7 (a no-fillet, no-hole version fails both probes); reference enclosure 19/19 (a hard-coded, non-parametric version fails all 4 resize checks). Pagoda checks reuse the same functions. SolidCraft path checked: export → grader, and `--param` re-export (width 60 → 80 mm) |
| `blender/` | Blender 5.2 LTS (Nimo) | T1 spec, T2 generator + textured final stage, Fix, T3 shot | **self-tested**: T1 24/24, Fix 10/10 (the unfixed scene fails), T2 generator and `--textured` checks all pass on the reference |
| `godot/` | Godot 4.7.2 stable, portable (Nimo, `~/.local/opt/godot`) | T1 controller, T2 Lantern Keeper, T3 pagoda | controller test **self-tested**: reference 17/17, and a broken controller fails 5. Game and pagoda tests parse and run; their logic gets confirmed on the first real submission |
| `unity/` | Unity 6 LTS (Nautilus) | T1 inventory, T2 puzzle, T3 cinematic | 18 hidden EditMode tests + PlayMode probe written, **not yet compiled** (needs the Unity setup) |
| Minecraft | Java server + bot API on Nautilus | planned | owner to confirm the setup used before |

Grader python: `~/.venvs/bench/bin/python` (trimesh, numpy, rtree, manifold3d, scipy).

Before scoring a model with an unrun grader, run it once against a reference solution (as `blender/hidden/selftest/`
does) so grader bugs aren't counted as model failures. The Blender self-test caught one: a bounding-box helper that
inflated under rotation.

**Public repo caveat:** the hidden tests are public here. That's fine for local runs (`checks.py` flags any read of
them), but a model trained after publication may have seen them. Rotate the numbers in a spec if that becomes a concern.
