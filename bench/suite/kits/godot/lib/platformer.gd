class_name PlatformerController
extends CharacterBody2D
## Reference 2D platformer controller (Godot 4, GDScript). 1 unit = 1 px, +y is down.
## Feel spec (matches the kit's 2D task): run 300 px/s, accel 2400, decel 3000,
## gravity 2400 rising with jump held / 4800 falling or jump released, terminal 1000,
## jump 800 (held peak ~133 px, tap ~67 px), coyote 0.10 s, jump buffer 0.10 s,
## no double jump. Input actions: move_left, move_right, jump.

@export var max_speed := 300.0
@export var accel := 2400.0
@export var decel := 3000.0
@export var gravity_rising := 2400.0
@export var gravity_falling := 4800.0
@export var terminal_velocity := 1000.0
@export var jump_speed := 800.0
@export var coyote_time := 0.10
@export var jump_buffer_time := 0.10

var _coyote := 0.0
var _buffer := 0.0

func _physics_process(delta: float) -> void:
	var dir := Input.get_axis("move_left", "move_right")
	var target := dir * max_speed
	var rate := accel if absf(target) > 0.01 else decel
	velocity.x = move_toward(velocity.x, target, rate * delta)

	var jump_held := Input.is_action_pressed("jump")
	var g := gravity_falling
	if velocity.y < 0.0 and jump_held:
		g = gravity_rising
	velocity.y = minf(velocity.y + g * delta, terminal_velocity)

	if is_on_floor():
		_coyote = coyote_time
	else:
		_coyote = maxf(_coyote - delta, 0.0)
	if Input.is_action_just_pressed("jump"):
		_buffer = jump_buffer_time
	else:
		_buffer = maxf(_buffer - delta, 0.0)
	if _buffer > 0.0 and _coyote > 0.0:
		velocity.y = -jump_speed
		_buffer = 0.0
		_coyote = 0.0
	move_and_slide()
