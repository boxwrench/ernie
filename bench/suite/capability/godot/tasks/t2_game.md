Make a small, complete game in Godot 4 (GDScript) in `game/`: **Lantern Keeper**. A keeper walks a dark temple
relighting lanterns while spirits patrol. Light every lantern in a level to open the exit. Three levels.

Required:
- A main menu (New Game, Continue, Quit). Continue loads the save.
- Three hand-built levels that get harder. Lanterns, walls, an exit that opens when all lanterns are lit.
- Spirits with a real state machine: patrol → notice (line of sight within a radius) → chase → lose track →
  return to patrol. Touching a spirit restarts the level.
- Save to `user://save.json` (current level and lanterns lit) when the player reaches a new level and on quit.
- A Linux export at `build/lantern_keeper.x86_64` (set up `export_presets.cfg`; export headless).

Test hooks (the grader uses these; keep them in the shipped build):
- An autoload singleton named `Game` with:
  - `func start_new_game() -> void`;
  - `func load_game() -> void`;
  - `func current_level() -> int` (1, 2 or 3);
  - `func lanterns() -> Array` (lantern nodes in the current level);
  - `func light_all_lanterns() -> void` (a debug cheat);
  - `func player() -> Node2D`;
  - `func save_game() -> void`.
- Each lantern has `var lit: bool`. Each spirit is in group `spirits` and has `var state: String`, which is one of
  `"patrol"`, `"notice"`, `"chase"`, `"return"`.
- The exit is a node in group `exit`. When the player overlaps the open exit, the next level loads within 1 s.

Run the game headless as you work and keep the log free of errors. Write `README.md`: controls, how the AI works, what
you tested and how.
