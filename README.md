# ERNIE 5.5 Flash HTR: benchmarks and artifacts

What a local **ERNIE-5.5-Flash-Preview-HTR** (by [HawgAuto / hstolte](https://huggingface.co/hstolte/ERNIE-5.5-Flash-Preview-HTR),
served with [vllm-htr](https://github.com/HawgAuto/vllm-htr)) produced on a single 128 GB Strix Halo, and the harness used to
produce and grade it. The model does the work; this repo holds the tasks, graders and results.

## Contents

| Path | What |
|---|---|
| `bench/suite/` | **Pagoda bench**: voxel scene → video pipeline → voxel film (`BENCH.md`), model-agnostic runner, checks |
| `bench/suite/capability/` | **Capability benches**: CAD (OpenSCAD, SolidCraft), Blender, Godot, Unity, three tiers each with hidden graders (`CAPABILITY.md`); speed and vision A/B variants; `LESSONS.md` (tool-use patterns) and `guidance*/` (the resulting AGENTS.md + toolkit) |
| `bench/aa_lcr/` | **AA-LCR v1.1** reproduction: runner and results (79/100 on v2 weights) |
| `bench/studio/`, `bench/pagoda_ab.sh`, `bench/vision_ab*.sh` | Earlier video/voxel bench drivers |
| `bench/serve_best.sh` | How the model was served (vllm-htr, iGPU only) |
| `tools/vision_mcp/`, `tools/solidcraft_mcp/` | MCP tools given to the model (small NPU vision model; SolidCraft CAD over SSH) |

Rendered outputs (films, scenes, reports) are attached to the [releases](../../releases).

## Setup notes

- Model server: `bench/serve_best.sh` (vllm-htr, adaptive DSpark, NVFP4 KV, 64K context), on the Strix Halo iGPU.
- Agent harness: DeepSeek Harness (`dsh`) headless; model patches in `bench/suite/models/`.
- Tools that can't share the model machine's memory run on a second box and are reached over SSH/MCP; each run records
  where its tools ran.

Model weights are not included.
