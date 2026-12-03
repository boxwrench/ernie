# Running the benches on another model

One page for an agent or a person who wants to put a new model through everything here. The detailed method lives in
`BENCH.md` (pagoda suite) and `capability/CAPABILITY.md` (tool benches); this page is the operating guide.

## What there is

| Suite | Arms | What it tests | Needs |
|---|---|---|---|
| **Pagoda** (`run_suite.sh`) | `voxel_novision`, `voxel_vision` | a striking 3D voxel scene in three.js, with and without vision tools | vision MCP (:52625) for the vision arm |
| | `video_medium`, `video_free`, `video_strict` | a multi-tool video pipeline: MOSS-Image stills, MiniMax-H3 image-to-video with sound, ffmpeg stitching, and a Python 2D animated version; three brief styles | H3 (:30198) and MOSS (:8193), on separate GPUs |
| | `film` | an epic voxel film on one seekable timeline, rendered to MP4 | vision MCP |
| **Capability** (`capability/run_capability.sh`) | `cad_t1/t2/t3` | OpenSCAD: exact bracket, parametric enclosure, printable pagoda | `openscad`, grader venv |
| | `cad_sc_t1/t2/t3` | the same in SolidCraft, driven over MCP on a second machine | `ssh nautilus` |
| | `bl_t1`, `bl_fix`, `bl_t2`, `bl_t3` | Blender 5.2: exact scene, repair six planted faults, pagoda generator with a textured stage, cinematic dawn shot | `blender` |
| | `gd_t1`, `gd_t2`, `gd_t3` | Godot 4.7: platformer controller, small complete game with a Linux export, explorable 3D pagoda | `godot` |
| | Unity (`un_*`) | Unity 6 on Nautilus | not set up yet; skip |

Each capability arm has hidden graders (`capability/*/hidden/`) that run only after the arm ends. Reading them during a
run is contamination and invalidates the arm.

## Studio and kits

The film studio (`studio/`) and the starter kits (`kits/{blender,cad,godot}/`) are the same pattern: a short
`AGENTS.md` (about 10 lines), pinned libraries with `VERSIONS.txt`, CPU-only `tools/` (a renderer, a turntable that
prints four views + a silhouette + the real size, and an inspect/check tool), one working `template/` scene + one hero
part, `tests/run.sh`, `README.md` and `RESEARCH.md`. Tools and working examples beat prose, so the notes stay short
(`kits/LESSONS.md`). Every model gets a way to be looked at alone and a printed real-world size, because auto-fit views
hid a 64x scale error (`studio/LESSONS.md`).

Briefs are written like an artist/director, not a spec: a concrete picture, then sizes in metres (1 unit = 1 m), then
the deliverables (`studio/prompt_kaiju.txt`). Stated sizes were the single biggest fix for scale errors
(`studio/LESSONS.md`, run 3). Renders default to 854x480 with 4 workers; winners are re-rendered higher. Runs launch
through `data/run/studio/run_studio.sh` with `KIT`/`LABEL`/`CAP`/`PROMPT` under a systemd user unit, and results are
reviewed by contact sheet, turntable and wide views, not by score alone. See `docs/WORKFLOW.md` for the end-to-end
workflow and `studio/LESSONS.md` / `kits/LESSONS.md` for what the runs taught us.

## Settings that matter

- **Reasoning effort: low.** Measured on ERNIE 5.5 Flash: low was 3 to 5 times faster than high with the same scores on
  every spec, repair and engineering arm, and high effort failed the hardest brief outright (one 24K-token planning
  block ended the session). Start every model at low (`models/TEMPLATE-openai-compatible.cordis.yml` defaults to it).
  Only try medium or high if low clearly fails a tier, and then only on that tier.
- **Tool guidance for long and creative arms.** `GUIDE=1 GUIDE_DIR=guidance_v3` drops `capability/guidance_v3/AGENTS.md`
  and a `toolkit/` into each work dir (the harness loads `AGENTS.md` as workspace instructions). In short, it says:
  think in short steps; compute numbers in a script, not in prose; for CAD write a `spec.json` of parts, dimensions and
  clearances first; export a first working version within 15 minutes, then iterate; one focused check per requirement;
  tune to stated targets; render close-ups of repeated details; README of 60 lines or less. The toolkit has an STL
  measurer with ray probes, a standard-view renderer, worked OpenSCAD and Blender examples, and Blender 5 / Godot 4 API
  notes. On ERNIE it rescued high effort and made the creative tier finish; at low effort its effect on short tasks was
  mixed. Use it for `*_t3` creative arms; it is optional elsewhere. Keep it the same across models you compare.
- **Harness:** DeepSeek Harness (`dsh`) headless, one fresh session per arm, `--permission-mode workspace-write
  --approval-policy never`. Context 64K and max output 24,576 tokens, as in the reference runs.
- **Auto-continue:** a session that stops on the output cap is resumed with "Continue." (up to 5 times, logged as
  `continues` in `run.json`). Report the count; it is a signal of overthinking.
- **Isolation:** every arm runs in an empty random dir under `~/bench-iso/`; the runners handle this. Libraries found
  anywhere are fine; reading another run's outputs or the hidden graders is contamination (`checks.py` flags it).
- **One run per arm** by default. Variance is large (the same arm scored 15/19 and 19/19 in two low-effort runs), so
  repeat anything a conclusion depends on.

## Steps

1. **Serve the model** behind an OpenAI-compatible endpoint (vLLM, llama.cpp server, LM Studio, a hosted API).
   On this machine port 8000 belongs to the ERNIE server; use another port or host.
2. **Model patch:** `cp bench/suite/models/TEMPLATE-openai-compatible.cordis.yml bench/suite/models/<label>.cordis.yml`,
   set `baseURL`, the served model id and name, and `apiKeyEnv` if needed. Check it:
   `dsh --profile headless --patch bench/suite/models/<label>.cordis.yml --dump-config`.
3. **Check services** for the arms you will run: H3 `curl -s 127.0.0.1:30198/health`, MOSS
   `curl -s 127.0.0.1:8193/system_stats`, vision `curl -s 127.0.0.1:52625/v1/models` (`systemctl --user start flm-vision`
   if it is down), `ssh nautilus true` for SolidCraft.
4. **Run, detached** so it survives the terminal (one suite at a time; arms share the machine):
   ```bash
   cd ~/ernie
   # pagoda suite
   systemd-run --user --unit=suite-<label> --setenv=MODEL=bench/suite/models/<label>.cordis.yml --setenv=LABEL=<label> \
     --working-directory=$HOME/ernie bash bench/suite/run_suite.sh
   # capability: spec, repair and engineering arms at low
   systemd-run --user --unit=cap-<label> --setenv=MODEL=bench/suite/models/<label>.cordis.yml --setenv=LABEL=<label>-low \
     --setenv=ARMS="cad_t1 cad_sc_t1 bl_t1 gd_t1 bl_fix cad_t2 cad_sc_t2 bl_t2 gd_t2" \
     --setenv=PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin --working-directory=$HOME/ernie bash bench/suite/capability/run_capability.sh
   # capability: creative arms at low with guidance
   systemd-run --user --unit=capc-<label> --setenv=MODEL=bench/suite/models/<label>.cordis.yml --setenv=LABEL=<label>-low-guide3-creative \
     --setenv=GUIDE=1 --setenv=GUIDE_DIR=guidance_v3 --setenv=ARMS="cad_t3 cad_sc_t3 gd_t3 bl_t3" \
     --setenv=PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin --working-directory=$HOME/ernie bash bench/suite/capability/run_capability.sh
   ```
   Progress: `tail -f data/run/<suite|capability>/<label>-*/progress.log`. Caps: spec 45 min, repair 60, engineering
   2 h, creative 3 h; pagoda arms 3 to 4 h.
5. **Measure and check:** `python3 bench/suite/analyze.py <run>` and `python3 bench/suite/checks.py <run> --sheets` for
   the pagoda suite; capability arms are graded automatically (`grade.log` in each arm). Collect everything with
   `python3 bench/suite/capability/results/collect.py > /tmp/runs.csv`.
6. **Look at the outputs.** Scores don't judge taste. Watch every video with sound, open every scene, render the CAD
   parts (`blender -b -P bench/suite/capability/look/render_views.py -- <arm> cad <out>`), and read the model's README
   claims against the files.
7. **Report** per `BENCH.md` ("Reporting") and add what you learned about the model's tool use to
   `capability/LESSONS.md`.

## Reference results (ERNIE 5.5 Flash HTR v2, low effort)

Bracket 7/7 in 6 min; Blender spec scene 24/24 in 4; repair 10/10 in 13; Godot controller 17/17 in 11; enclosure
19/19 in 23. Creative tier at low with guidance: OpenSCAD pagoda 24/24 in 20 min (blocky), SolidCraft pagoda 19/24
(eaves need supports), Godot pagoda 7/7 (3 h, no README), Blender dawn shot complete in 2 h (the best output).
High-effort numbers and the full table are in `capability/CAPABILITY.md` and `capability/LESSONS.md`.
