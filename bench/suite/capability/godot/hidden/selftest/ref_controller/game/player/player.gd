extends CharacterBody2D
const MAX_SPEED := 300.0
const ACCEL := 2400.0
const DECEL := 3000.0
const G_UP := 2400.0
const G_DOWN := 4800.0
const JUMP_V := 800.0
const TERMINAL := 1000.0
const COYOTE := 0.10
const BUFFER := 0.10
var coyote_t := 0.0
var buffer_t := 0.0
var jumping := false

func _physics_process(delta: float) -> void:
	var dir := Input.get_axis("move_left", "move_right")
	if dir != 0.0:
		velocity.x = move_toward(velocity.x, dir * MAX_SPEED, ACCEL * delta)
	else:
		velocity.x = move_toward(velocity.x, 0.0, DECEL * delta)
	if is_on_floor():
		coyote_t = COYOTE; jumping = false
	else:
		coyote_t -= delta
	if Input.is_action_just_pressed("jump"):
		buffer_t = BUFFER
	else:
		buffer_t -= delta
	if buffer_t > 0.0 and coyote_t > 0.0 and not jumping:
		velocity.y = -JUMP_V; jumping = true; buffer_t = 0.0; coyote_t = 0.0
	var g := G_UP if (velocity.y < 0.0 and Input.is_action_pressed("jump")) else G_DOWN
	velocity.y = min(velocity.y + g * delta, TERMINAL)
	move_and_slide()
