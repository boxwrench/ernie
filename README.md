# ERNIE 5.5 Flash HTR: benchmarks and artifacts

What a local **ERNIE-5.5-Flash-Preview-HTR** (by [HawgAuto / hstolte](https://huggingface.co/hstolte/ERNIE-5.5-Flash-Preview-HTR),
served with [vllm-htr](https://github.com/HawgAuto/vllm-htr)) produced on a single 128 GB Strix Halo, and the harness used to
produce and grade it. The model does the work; this repo holds the tasks, graders and results.

## Contents

| Path | What |
|---|---|
| `bench/suite/` | **Pagoda bench**: voxel scene → video pipeline → voxel film (`BENCH.md`), model-agnostic runner, checks |
| `bench/suite/capability/` | **Capability benches**: CAD (OpenSCAD, SolidCraft), Blender, Godot, Unity, three tiers each with hidden graders (`CAPABILITY.md`); speed and vision A/B variants; `LESSONS.md` (tool-use patterns) and `guidance*/` (the resulting AGENTS.md + toolkit) |
| `bench/suite/studio/` | **Film studio**: a small kit for voxel films in three.js (pinned three.js + GSAP, `voxel.js` with `fromProfiles`, time-driven particles, a working template with a posed example hero), CPU-only tools (contact sheet, turntable with real size and motion strip, parallel 480p renderer with a proxy mode and a three-pass gate), tests, and `LESSONS.md` from four film runs and a kit ablation |
| `bench/suite/kits/` | **Starter kits** in the same shape for Blender (bpy helpers, CC0 assets, Cycles-CPU render, turntable, inspect), OpenSCAD (BOSL2, mesh checker for watertight/volume/wall/parts, turntable) and Godot (voxel builder, llvmpipe-only render tools, headless logic checks); `LESSONS.md` |
| `bench/aa_lcr/` | **AA-LCR v1.1** reproduction: runner and results (79/100 on v2 weights) |
| `bench/pagoda_ab.sh`, `bench/vision_ab*.sh` | Earlier voxel/vision A/B drivers (the v1/v2 video pipeline is in the git history) |
| `bench/serve_best.sh` | How the model was served (vllm-htr, iGPU only) |
| `tools/vision_mcp/`, `tools/solidcraft_mcp/` | MCP tools given to the model (small NPU vision model; SolidCraft CAD over SSH) |

Rendered outputs (films, scenes, reports) are attached to the [releases](../../releases).

## Setup notes

- Model server: `bench/serve_best.sh` (v3 weights on vllm-htr v0.3.0, adaptive DSpark, NVFP4 KV, 64K context), on the Strix Halo iGPU.
- Reasoning effort: low by default (as fast or faster with the same scores on the graded arms; `bench/suite/RUNNING.md`).
- Rendering is CPU-only (Cycles CPU, SwiftShader, llvmpipe): GPU work while the model serves corrupted its output.
- Agent harness: DeepSeek Harness (`dsh`) headless; model patches in `bench/suite/models/`.
- Tools that can't share the model machine's memory run on a second box and are reached over SSH/MCP; each run records
  where its tools ran.

## What we learned (short version)

- **Tools and working examples beat prose.** A small kit (proven libraries, a working template, checking tools) and
  notes of about 8 lines did better than long guidance; in a three-arm ablation the kit carried the visible gain and a
  24-line checklist added none (`bench/suite/studio/LESSONS.md`).
- **The model's vision is weak, so give it measurable checks**: real sizes, turntable silhouettes, a motion strip,
  watertight/volume/wall checks. It trusts numbers and even invents its own (hide-a-hero pixel diffs, NDC boxes).
- **State sizes in the brief and write it like a director.** Sizes fixed scale errors; describing the action
  ("each stride throwing up spray, tail lashing") got the hero animated without the word "animate".
- **Each run fixes what you point at and lets something else slip**: at low effort there is a fixed attention budget,
  so the next lever is reusing the model's own best parts rather than adding words.
- **Rendering**: under SwiftShader resolution barely matters; parallel workers do (0.36 s/frame at 480p with 4 workers
  vs 1.0 s at 720p with one).

Model weights are not included.
