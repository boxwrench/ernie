Build a 2D platformer character controller in Godot 4 (GDScript) inside `game/` (create the project).

Contract (the grader depends on these exactly):
- Scene `res://player/Player.tscn`, root node a `CharacterBody2D` named `Player` with a `CollisionShape2D`
  (a 24 × 48 rectangle) and a visible sprite or polygon. The script is `res://player/player.gd`.
- Input actions `move_left`, `move_right` and `jump` exist in `project.godot` (arrows/A-D and Space).
- Physics runs at 60 ticks per second. Units are pixels; +y is down.

Feel spec:
- Run: maximum speed 300 px/s, acceleration 2400 px/s², deceleration 3000 px/s² when no direction is held.
  Air control is the same.
- Gravity 2400 px/s² while rising with jump held; 4800 px/s² when falling or when jump is released (variable jump
  height). Terminal fall speed 1000 px/s.
- Jump: initial upward speed 800 px/s. A held jump peaks about 133 px above the take-off point; a tap peaks much lower.
- Coyote time 0.10 s: a jump pressed within 0.10 s after walking off a ledge still works; later than that it doesn't.
- Jump buffer 0.10 s: a jump pressed up to 0.10 s before landing fires on landing; earlier than that it is dropped.
- No double jump.

Also make `res://main.tscn` (the main scene): a small test level with a floor, a ledge, and a platform where you can
feel all of the above.

Test your controller headlessly before you finish (Godot can run scripts with `--headless`). Write `README.md`: how
each rule is implemented, how you tested it, and the numbers you measured.
