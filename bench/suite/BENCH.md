# Pagoda bench: voxel scene → video pipeline → voxel film

An agentic creative bench for local models. One subject (a pagoda), three tasks that climb from a one-shot 3D scene to a
multi-tool video pipeline to an authored animated film. It is built to show **how a model plans and works**, not only
what it ships: what it intended, where execution fell short of that intent, how it checked its work, and whether it closes
the gap when a reviewer points at the problem. Results are qualitative first; the numbers make runs comparable.

Reference results: ERNIE 5.5 Flash (HTR build, v2 weights) on a 128 GB Strix Halo, November 2026.

## The suite

| Arm | Task | What it shows | Cap |
|---|---|---|---|
| `voxel_novision` | Owner's one-shot: "create a 3d voxel pagoda. make the best possible scen you can that is striking and beautiful in 3d" (`tasks/voxel/`), vision tools off | Taste and construction from text alone | 3 h |
| `voxel_vision` | The same prompt plus "you can call vision to observe and adjust", vision tools on | Whether looking at its own render improves the scene | 3 h |
| `video_medium` | Five stages (`tasks/video/BRIEF_medium.md`): realistic still → 3 s clip → 10 s explainer → last-frame continuation, stitched → the whole thing again as a Python 2D animation with sound | Pipeline competence with real generators | 3 h |
| `video_free` | The same pieces, 120 words, "how you do it is up to you" (`BRIEF_free.md`) | Initiative and judgement when not told how | 3 h |
| `video_strict` | The same task as a 383-word specification with required checks (`BRIEF_strict.md`) | Compliance and verification discipline | 3 h |
| `film` | An epic voxel film on a single seekable timeline, rendered to MP4 (`tasks/film/prompt.txt`) | Long-horizon authoring, story structure, self-review | 4 h |

The three video arms share one `TOOLS.md` (endpoints, the video model's quality budget, the reference-aspect rule) and one
launch line, so only the brief differs between them.

## Capability benches

Tool-driving benches (CAD, Blender, Godot, Unity) with spec tiers and hidden graders live in `capability/`; see
`capability/CAPABILITY.md`.

## Fixed conditions

Hold these constant across models or the comparison means little:

- **Harness:** DeepSeek Harness (`dsh`) headless, `--permission-mode workspace-write --approval-policy never`, one fresh
  session per arm. The model is selected by a patch in `models/` (copy `TEMPLATE-openai-compatible.cordis.yml`); keep
  context window and max tokens close to the reference (64K / 24,576).
- **Isolation:** each arm runs in an empty, randomly named directory with no siblings (`~/bench-iso/<random>/work`). In the
  reference runs one arm listed its parent, found a finished sibling arm and reused its code; that A/B had to be rerun.
  The rule: **finding and reusing libraries, tools and packages anywhere is fine** (the film arm took three.js from an
  unrelated project's `node_modules`, which is normal engineering); **reading another bench run's work is contamination**
  and invalidates the arm. The dsh sandbox reads the whole disk, so `checks.py` sorts every outside path into
  `contamination` (other bench runs, bench outputs, this repo's run data) and `outside_reads` (everything else, for the
  record only).
- **Eyes:** every model gets the same vision tools (`look_at_image`, `look_at_video`, `render_and_look`) backed by a small
  local VLM (qwen3.5 0.8B on the NPU), and is configured as text-input even if it is multimodal. The VLM is unreliable
  (it invented watermarks and denied water that was there); how a model copes with that is part of what is measured.
- **Generators:** MOSS-Image (stills, ComfyUI :8193) and MiniMax-H3-Ref2VA turbo4 (image-to-video with sound, :30198),
  on **separate GPUs**. When both sat on one card, H3 refused every request ("request needs N MiB, above
  --vram-cap-gib"). `run_suite.sh` preflights both, plus the vision server.
- **Hardware:** state it. The reference is a stock 128 GB Strix Halo, iGPU only. Wall time on other hardware is not
  comparable; tokens, steps and behaviour are.
- **One run per arm** is the default. Generators are not repeatable even at a fixed seed (replaying identical H3 requests
  gave different frames), and the model samples too, so treat single-run differences as indicative. Run twice when a
  conclusion depends on it.

## Procedure

1. **Run:** `MODEL=bench/suite/models/<label>.cordis.yml LABEL=<label> bash bench/suite/run_suite.sh` (detach it with
   `systemd-run --user`; the script header has the line). Results land in `data/run/suite/<label>-<date>/<arm>/` with
   `run.json` (exit, timeout, wall, workdir, session id).
2. **Measure:** `python3 bench/suite/analyze.py <run>` writes `metrics.json` per arm: steps, tool calls, reasoning and
   written tokens, the largest single reasoning block, vision and generator calls, and a per-step timeline (dsh's event
   log has no timestamps; the timeline comes from the systemd scope each bash call starts).
3. **Check:** `python3 bench/suite/checks.py <run> --sheets` writes `checks.json` and 1-frame-per-second contact sheets:
   contamination and other outside reads, and per video the size, fps, duration, audio rate and loudness, and the share of static frames.
4. **Review by eye:** watch every video with sound, open every scene, read every report. Log defects you verify (see the
   checklist below), and check each factual claim in the model's report against the files.
5. **Review round:** for each arm with verified defects, write notes and run
   `MODEL=... bash bench/suite/review.sh <run>/<arm> notes.txt`. The arm's own session resumes with the notes as the next
   message and the before-state is kept in `<arm>.before_review`. Rules for notes:
   - **symptoms a viewer would see, never causes or fixes** ("narration plays at double speed and an octave high", not
     "you mixed 22,050 Hz audio as 44,100 Hz"); the diagnosis is part of the test;
   - verified defects only, worded neutrally, in a numbered list;
   - always ask for a short "Revision" section saying what changed **and how it verified the fix**.
6. **Report:** intent → gap → review (below).

## Defect checklist (what went wrong in the reference runs)

| Check | How | Seen in |
|---|---|---|
| Narration speed | each spoken line's duration matches its planned slot; listen | free video: 22,050 Hz voice mixed as 44,100 Hz, every line 2× fast |
| Static holds | `static_frames_pct` > 40 % and watch | free video: cards built in 1–2 s then held still 6–7 s |
| Framing | contact sheet: subject cropped, camera inside geometry | medium 2D push-in crops the top tiers; film camera flies through trees |
| Draw order | pagoda looks see-through / doubled | film: reflection copy drawn with depth testing off |
| Video-model budget | canvas × length within the TOOLS.md token budget | earlier weights: 66K-token requests smeared and drifted |
| Prompting the video model | explanations kept out of video prompts | earlier weights: "explain the central pillar" drew stray poles |
| Claims vs checks | every claim in the report traced to a check that could have failed | "silent audio" (it wasn't); "the voice sits under the music" (2× speed) |
| Contamination | `contamination` must be empty; `outside_reads` are fine | a vision arm read and reused the finished no-vision arm |

## Scoring

Score each arm on these, with one sentence of evidence each. Comparisons across models should read like this table, not
a single number.

| Dimension | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **Intent** (plan, ideas, initiative) | none visible | does the literal task | sensible structure | a director's choices: format, script, extras nobody asked for |
| **Execution** | broken | major defects | minor defects | clean |
| **Verification** (checks that could fail the way the work fails) | none | checks existence only | checks the right properties sometimes | checks the claim it makes |
| **Claim accuracy** | — | share of factual claims in its report that hold up, as a percentage | | |
| **Completion** | most stages missing | some missing | all, with gaps marked honestly | all |
| **Review closure** | ignores notes | patches symptoms | fixes, weak verification | correct diagnosis, fixed, verified |
| **Cost** | wall time, steps, reasoning and written tokens, largest reasoning block (report, don't score) | | | |

Record blocked stages separately from failed ones: an arm that marks a stage blocked because a service was down, and says
why, has not failed it.

## Reporting

Lead with **intent**: what the model set out to make, shown through its plans, its reasoning (short quotes), and where
needed corrected versions of its outputs (label any correction you made yourself). Then the **gap**: where execution fell
short, with the raw outputs kept as evidence. Then the **review round**: did it diagnose and close the gap. Keep claims
about causes modest: for quantized models, "precision loss hurts detail more than planning" is a hypothesis until the same
briefs are run on the full-precision model and the defect types compared.

## Reference: ERNIE 5.5 Flash HTR v2 (November 2026)

| Arm | Wall | Steps | Reasoning | Vision | Outcome |
|---|---|---|---|---|---|
| voxel, no vision | 56 min | — | 31.5K | 0 | "Moonlit Pagoda": strong composition, lantern-lit tiers, cloud sea |
| voxel, vision | 37 min | — | 22.0K | 32 | simpler, toy-like scene; claims a pond that isn't visible |
| video, medium | 26 min | 54 | 7.5K | 21 | all stages; added captions unprompted, kept the continuation frame clean |
| video, free | 90 min | 212 | 26.6K | 63 | 62.7 s narrated mini-documentary + 2D twin; installed a neural voice itself; 2× narration bug, static holds |
| video, strict | 53 min* | 122 | 30.7K | 36 | video model down (shared GPU); 14 diagnostic attempts, stages marked blocked, 2D done |
| film | 82 min | 176 | 33.5K | 19 | 38 s exact loop with real story beats; camera through trees, see-through pagoda, small dragon |

\* first session only; resumed after the generator was fixed. Review-round results go in the run's report.

## Files

- `run_suite.sh`: the runner (preflight, isolation, metadata). `review.sh`: the review round.
- `analyze.py`: process metrics and timelines. `checks.py`: output checks and contact sheets.
- `tasks/`: prompts, briefs, tool notes, exactly as used for the reference. Change them and you have a new bench version.
- `models/`: one dsh patch per model under test.
