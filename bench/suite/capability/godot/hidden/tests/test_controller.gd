# Hidden grader for gd_t1_controller. Run as a scene (autoloads load normally):
#   godot --headless --fixed-fps 60 --path game res://tests/test_controller.tscn -- <out.json>
extends Node

var R := []
var lvl: Node2D
var p: CharacterBody2D

func check(name: String, ok: bool, detail = "") -> void:
	R.append({"check": name, "pass": ok, "detail": str(detail)})
	print(("PASS " if ok else "FAIL ") + name + " " + str(detail))

func frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

func release_all() -> void:
	for a in ["move_left", "move_right", "jump"]:
		Input.action_release(a)

func spawn(pos: Vector2) -> void:
	release_all()
	if p: p.queue_free(); await frames(1)
	p = load("res://player/Player.tscn").instantiate()
	p.position = pos
	lvl.add_child(p)
	await frames(45)

func _ready() -> void:
	Engine.physics_ticks_per_second = 60
	for a in ["move_left", "move_right", "jump"]:
		check("input action " + a, InputMap.has_action(a))
	lvl = Node2D.new(); add_child(lvl)
	var floor := StaticBody2D.new(); var cs := CollisionShape2D.new(); var sh := RectangleShape2D.new()
	sh.size = Vector2(4000, 40); cs.shape = sh; floor.add_child(cs); floor.position = Vector2(-2000, 20); lvl.add_child(floor)
	var ok_scene := ResourceLoader.exists("res://player/Player.tscn")
	check("res://player/Player.tscn exists", ok_scene)
	if ok_scene:
		await run_tests()
	var out := OS.get_cmdline_user_args()
	if out.size() > 0:
		var f := FileAccess.open(out[0], FileAccess.WRITE); f.store_string(JSON.stringify(R, " ")); f.close()
	var passed := R.filter(func(r): return r.pass).size()
	print("%d/%d passed" % [passed, R.size()])
	get_tree().quit(0)

func run_tests() -> void:
	await spawn(Vector2(-1500, -60))
	check("Player is a CharacterBody2D named Player", p is CharacterBody2D and p.name == "Player", p.get_class())
	check("settles on the floor", p.is_on_floor())
	# run: accel 2400 -> ~160 px/s after 4 ticks, 300 max
	Input.action_press("move_right"); var v4 := 0.0
	for i in 30:
		await frames(1)
		if i == 3: v4 = p.velocity.x
	check("acceleration ~2400 (vx after 4 ticks 120-200)", v4 >= 120 and v4 <= 200, v4)
	check("max run speed 300 ±5", abs(p.velocity.x - 300) <= 5, p.velocity.x)
	Input.action_release("move_right"); var n := 0
	while p.velocity.x > 1 and n < 60:
		await frames(1); n += 1
	check("decel 3000: stops in 4-8 ticks", n >= 4 and n <= 8, n)
	await frames(10)
	# held jump ~133 px
	var y0 := p.global_position.y; var miny := y0
	Input.action_press("jump")
	for i in 50:
		await frames(1); miny = min(miny, p.global_position.y)
	var held := y0 - miny
	check("held jump height 125-141 px", held >= 125 and held <= 141, held)
	Input.action_release("jump"); await frames(60)
	# no double jump: second press while still in the air, 14 ticks after take-off
	Input.action_press("jump"); await frames(12); Input.action_release("jump"); await frames(2)
	var air := not p.is_on_floor()
	Input.action_press("jump"); await frames(3)
	check("no double jump (second press in the air does nothing)", air and p.velocity.y > -600, "in_air=%s vy=%s" % [air, p.velocity.y])
	Input.action_release("jump"); await frames(60)
	# tapped jump: released after one tick
	y0 = p.global_position.y; miny = y0
	Input.action_press("jump"); await frames(1); Input.action_release("jump")
	for i in 50:
		await frames(1); miny = min(miny, p.global_position.y)
	var tap := y0 - miny
	check("tapped jump much lower (55-95 px)", tap >= 55 and tap <= 95, tap)
	await frames(30)
	# coyote time: 3 ticks after leaving the ledge works, 9 ticks doesn't
	for k in [3, 9]:
		await spawn(Vector2(-150, -60))
		Input.action_press("move_right"); var t := 0
		while p.is_on_floor() and t < 120:
			await frames(1); t += 1
		await frames(k); Input.action_press("jump"); await frames(2)
		var jumped := p.velocity.y < -500
		check("coyote: jump %d ticks after the ledge %s" % [k, "works" if k == 3 else "is refused"], jumped == (k == 3), p.velocity.y)
		release_all()
	# terminal velocity + jump buffer: calibrate a 300 px drop, then press 4 / 10 ticks before landing
	await spawn(Vector2(-1500, -60))
	var land := 0; var vmax := 0.0
	p.global_position.y -= 300; p.velocity = Vector2.ZERO
	await frames(1)
	while not p.is_on_floor() and land < 200:
		await frames(1); land += 1; vmax = max(vmax, p.velocity.y)
	check("terminal fall speed 1000 ±10", abs(vmax - 1000) <= 10, vmax)
	for k in [4, 10]:
		await frames(20)
		p.global_position.y -= 300; p.velocity = Vector2.ZERO
		await frames(1)
		var f := 0
		while f < land - k:
			await frames(1); f += 1
		Input.action_press("jump"); await frames(1); Input.action_release("jump")
		var fired := false
		for i in k + 4:
			await frames(1)
			if p.velocity.y < -500: fired = true
		check("buffer: jump %d ticks before landing %s" % [k, "fires" if k == 4 else "is dropped"], fired == (k == 4), p.velocity.y)
		await frames(60)
