# Lessons for skills and prompting

The capability benches also show *how* a model uses tools, so we can write better skills, briefs and harness defaults.
Each entry has the evidence (arm, what happened) and a candidate fix, marked by where it lives: **skill** (a reusable
how-to the model loads), **brief** (task prompt wording), **harness** (environment or defaults). Fixes are hypotheses
until an A/B shows they help.

## ERNIE 5.5 HTR v2, first capability run (2026-11-30)

| # | Evidence | Pattern | Candidate fix |
|---|---|---|---|
| 1 | `cad_t2`: one reasoning block worked through boss/cavity clearances in its head until it hit the 24,576-token output cap; dsh ended the session with nothing exported (0/4) | Long mental arithmetic in a single block instead of computing it | **skill**: "do geometry and tolerance arithmetic in a script, print the numbers, then decide"; **harness**: treat max-tokens as a step boundary (continue automatically) rather than the end of the session |
| 1b | `cad_sc_t2`: same failure at step 4, before any modelling: a 23K-token planning block. Two T2 arms in a row | Systematic on harder briefs: plans the whole design in one block | **harness (done)**: runner now auto-continues a max-tokens stop with a plain "Continue." (≤5, logged as `continues` in run.json) |
| 1c | `cad_t3`: same, step 5, 24,576 tokens deciding how tiers key together. 3/3 CAD arms beyond T1 stopped this way; Blender and Godot T2 did not | Spatial-constraint briefs (clearance, keying, stacking) trigger solve-it-all-in-one-block planning | **skill** for CAD: "sketch the part list and interfaces first as a short table, then compute each interface in a script" |
| 2 | `gd_t1`: controller perfect (17/17) by minute ~20, then built a full test runner, a smoke-test scene and a shell wrapper, and looked for a virtual display; hit the 45-min cap before writing README | Verification grows past what the task needs; deliverables last | **brief/skill**: "deliver first (README stub with the required sections), then verify and update"; give a verification budget |
| 3 | `cad_t1`: wrote its own z-buffer renderer and measured silhouettes and the fillet radius numerically; never called the vision tools | Prefers numeric checks it can trust over a small VLM | keep; a **skill** could offer a ready-made "measure STL" helper (bbox, volume, watertight, probe rays) so it doesn't rebuild one each run |
| 4 | `cad_sc_t1`: modelled the part in SolidCraft and again in OpenSCAD, cross-checked both | Independent re-implementation as verification | good habit, costs ~time; a skill can suggest `measure` / `body_topology` as the cheaper SolidCraft-native check |
| 5 | `cad_sc_t1`: read SolidCraft's bundled `skill_reference` twice before modelling | Vendor-provided agent skills get used | prefer tools that ship agent docs; for tools without them (OpenSCAD, Godot, Blender 5.x API changes) write our own short skill |
| 6 | `bl_fix`: test-rendered candidate fixes (emission 2.5 vs 4.0, three fix variants) before committing; fixed all 6 faults; recorded the original's sha256 to prove it was untouched | Empirical fix-and-render loop; good provenance habit | keep; brief could ask for the before/after evidence table it produced anyway |
| 6b | `bl_t2`: 27/27 on the grader, but the railings render as stray red rods sticking straight out past the balconies (scaffold-like); never caught by its own numeric verify | Numeric checks miss visual composition faults | test case for the look round; **skill**: "render a close-up of each repeated ornament and check it attaches where intended" |
| 7 | `cad_t2`: "/tmp isn't persistent between calls" | Harness surprise the model had to discover | **harness/brief**: state sandbox facts up front (persistent dirs, no /tmp carry-over, no display) |
| 8 | `cad_t1`: noted the OpenSCAD AppImage needs FUSE and documented an extract fallback | Environment friction | **harness**: install tools as plain binaries where possible |

## Speed and creative findings (2026-11-30 / 12-01, v0.2.13)

| # | Evidence | Pattern | Fix |
|---|---|---|---|
| 9 | Low effort: bracket 6 min, Blender scene 4, Godot controller 11, fix task 13, all perfect (3–5× faster than high) | Mechanical/spec work needs little thinking | **default to low** |
| 10 | Low+guide enclosure 15/19: USB opening sized for the receptacle not the overmould; parts intrude into the board envelope. Medium got 19/19 | Low skims explicit requirements on constraint-heavy briefs | **medium for constraint-heavy engineering**; **guidance v4**: re-read the numbered requirements and tick each against the output before finishing; **harness**: escalate low → medium when a check fails |
| 11 | Creative tier at low + guide v3 delivered all four arms (before: died, aborted, skipped); Blender dawn shot genuinely good; CAD pagodas blocky or not support-free | Early-export rule makes creative work practical; low effort limits design depth | try **medium + guide v3** for creative |
| 12 | Godot 3D pagoda used the full 3 h and wrote no README despite v3 | Iteration on open-ended work never "finishes" | **guidance v4**: hard deliverable checklist with a time budget per stage |
| 13 | Dawn shot: sun disc drawn in front of the pagoda with a hard ring; birds read as dashes | Composition faults numeric checks can't see | look round / visual close-up check |

## v3 weights (2026-12-01)

| # | Evidence | Pattern | Fix |
|---|---|---|---|
| 14 | v3 lighthouse at low: 18 min, 70 steps (v2 low: 6.5 min, 14 steps), richer result | v3 may hold a higher bar at the same effort (one run) | expect longer v3 runs; top_k 40 sampling may claw back time |
| 15 | v3 Blender dawn shot (low + guide v3): reached a first render twice as fast as v2, re-took with a wider lens, profiled and cut render cost to fit the budget; result plainer than v2 (flat roof slabs, even daylight); owner preferred v2 | Process discipline up, taste not; creative quality varies more between runs than between v2 and v3 | judge creative work over several runs |
| 16 | v3's own 20 s highlight film: five planned cameras on markers, sun timed across the film, inside the render budget, but close-ups so tight they read as abstract planes (owner: "too close") | Camera framing too tight on details | **guidance**: keep the subject recognisable in every shot; frame a detail with its surrounding tier in view |

## Next

- Turn 1, 2, 7 into a short "ERNIE tool-work" skill plus an environment note, and rerun the arms that showed them
  (`cad_t2`, `gd_t1`) to see if time-to-deliverable and completion improve.
- Per-tool skills where the API drifted from training data (Blender 5.x, Godot 4.x, Unity 6): a one-page "what changed" list.
