# Godot 4 notes

API changes from Godot 3: `CharacterBody2D/3D` (not KinematicBody); `velocity` is a property and `move_and_slide()` takes no
arguments; `await` (not `yield`); `@export`, `@onready`; `Input.get_axis("left","right")`; signals `signal_name.connect(callable)`;
`instantiate()` (not `instance()`); `FileAccess` / `DirAccess` (not File/Directory); `Time` (not OS.get_ticks_msec for dates).

Headless test pattern (runs the real scene, simulates input, writes results):

```gdscript
# res://tests/test_x.gd, scene res://tests/test_x.tscn with a Node root using this script
extends Node
var R := []
func check(n: String, ok: bool, d = "") -> void:
	R.append({"check": n, "pass": ok, "detail": str(d)}); print(("PASS " if ok else "FAIL ") + n + " " + str(d))
func frames(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _ready() -> void:
	var p = load("res://player/Player.tscn").instantiate(); add_child(p); await frames(30)
	Input.action_press("move_right"); await frames(20); check("runs right", p.velocity.x > 0, p.velocity.x)
	Input.action_release("move_right")
	get_tree().quit(0 if R.all(func(r): return r.pass) else 1)
```

Run: `godot --headless --fixed-fps 60 --path game res://tests/test_x.tscn` (`--fixed-fps` makes physics deterministic and
faster than real time). Run the scene once with `--import` first in a new project. Scenes that call `change_scene_to_file`
free the current scene, so a test node that must survive should not be the current scene.

Export: needs export templates for the exact version (`~/.local/share/godot/export_templates/<version>/`) and an
`export_presets.cfg`; then `godot --headless --path game --export-release "Linux" ../build/game.x86_64`.
