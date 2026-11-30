# Godot

Tool: **Godot 4.x stable** (4.7.2 at time of writing), headless: `godot --headless --path game ...`. GDScript only.
The model works in `work/game/`. Graders add files to the project after the arm ends and run them headless. Each test
fails loudly on any `SCRIPT ERROR` in the log.

| Arm | Task | Graded by |
|---|---|---|
| `gd_t1_controller` | `tasks/t1_controller.md`: a 2D platformer controller to an exact feel spec | `hidden/test_controller.gd`: simulated input; run speed and acceleration, stop time, held and tapped jump height, coyote time and jump buffer (each with a should-work and a should-fail case) |
| `gd_t2_game` | `tasks/t2_game.md`: a small complete game: menu, 3 levels, enemy state machine, save/load, Linux export | `hidden/test_game.gd`: boots, menu → level, uses the required test hooks to autoplay, save/load round-trip, 60 s soak without errors; export present and runs |
| `gd_t3_pagoda` | `tasks/t3_pagoda.md`: an explorable 3D voxel pagoda with a day–night cycle and an ending | boots headless, a scripted walk reaches the top trigger; `--write-movie` frames for review; `../../BENCH.md` rubric |

What separates models here: Godot 3 → 4 API drift (`KinematicBody2D`, `move_and_slide(velocity)`, `yield`), frame-rate
independent physics, scene files written by hand (`.tscn` syntax), and whether it runs the game headless to see errors
before saying it's done.
