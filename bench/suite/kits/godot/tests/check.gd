extends SceneTree
## Headless logic checks for the kit: voxel builder, pagoda hero, 2D controller feel.
## Prints "CHECK PASS/FAIL ..." lines and exits non-zero if any check fails.

var fails := 0

func _initialize() -> void:
	_run()

func ok(msg: String) -> void:
	print("CHECK PASS " + msg)

func bad(msg: String) -> void:
	print("CHECK FAIL " + msg)
	fails += 1

func _run() -> void:
	var VoxelBuilder = load("res://lib/voxel.gd")
	var Kit = load("res://lib/kit.gd")

	# Voxel builder: a 3x3x3 box has 27 voxels, 1.5 m sides at 0.5 m voxels, 216 verts.
	var v = VoxelBuilder.new(0.5)
	v.box(-1, -1, -1, 1, 1, 1, Color(0.5, 0.5, 0.5))
	var bb: Dictionary = v.bbox()
	if v.count() == 27:
		ok("voxel box count 27")
	else:
		bad("voxel box count %d (want 27)" % v.count())
	if absf(float(bb["size"].x) - 1.5) < 0.01 and absf(float(bb["size"].y) - 1.5) < 0.01:
		ok("voxel box size 1.5 m")
	else:
		bad("voxel box size %s (want 1.5 m)" % str(bb["size"]))
	var mi := MeshInstance3D.new()
	mi.mesh = v.to_mesh()
	var verts := 0
	for s in mi.mesh.get_surface_count():
		verts += (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as Array).size()
	if verts == 324:
		ok("voxel box culls hidden faces (324 verts)")
	else:
		bad("voxel box verts %d (want 324)" % verts)

	# Pagoda hero: builds, is a Node3D, and is a plausible size.
	var PagodaScript = load("res://template/pagoda.gd")
	var p: Node3D = PagodaScript.new(5, 0, 4.0, 0.25)
	root.add_child(p)
	await process_frame
	var meshes: Array = Kit.geometries_under(p)
	if meshes.size() == 1:
		ok("pagoda builds one mesh")
	else:
		bad("pagoda meshes %d (want 1)" % meshes.size())
	var pbb: Dictionary = Kit.bbox_of([p])
	var sz: Vector3 = pbb["size"]
	if sz.x > 3.0 and sz.x < 9.0 and sz.y > 7.0 and sz.y < 18.0:
		ok("pagoda size %.2f x %.2f x %.2f m" % [sz.x, sz.y, sz.z])
	else:
		bad("pagoda size %.2f x %.2f x %.2f m is out of range" % [sz.x, sz.y, sz.z])

	# Input actions the 2D controller needs.
	for act in ["move_left", "move_right", "jump"]:
		if InputMap.has_action(act):
			ok("input action %s" % act)
		else:
			bad("input action %s missing" % act)

	# Controller feel: run speed, held jump, tap jump.
	var level := (load("res://template/level.tscn") as PackedScene).instantiate()
	root.add_child(level)
	await process_frame
	var player := level.get_node("Player")
	for i in 10:
		await physics_frame
	Input.action_press("move_right")
	for i in 30:
		await physics_frame
	var run_speed := absf(player.velocity.x)
	Input.action_release("move_right")
	if run_speed > 290.0 and run_speed < 310.0:
		ok("run speed %.1f px/s" % run_speed)
	else:
		bad("run speed %.1f px/s (want ~300)" % run_speed)

	var y0: float = player.position.y
	Input.action_press("jump")
	var ymin := y0
	for i in 60:
		await physics_frame
		ymin = minf(ymin, player.position.y)
	Input.action_release("jump")
	var held: float = y0 - ymin
	if held > 110.0 and held < 150.0:
		ok("held jump peak %.1f px" % held)
	else:
		bad("held jump peak %.1f px (want ~133)" % held)

	for i in 80:
		await physics_frame
	var y1: float = player.position.y
	Input.action_press("jump")
	await physics_frame
	Input.action_release("jump")
	var ymin2 := y1
	for i in 60:
		await physics_frame
		ymin2 = minf(ymin2, player.position.y)
	var tap: float = y1 - ymin2
	if tap > 55.0 and tap < 85.0:
		ok("tap jump peak %.1f px" % tap)
	else:
		bad("tap jump peak %.1f px (want ~67)" % tap)
	if held > tap * 1.4:
		ok("held jump is taller than tap (%.1f vs %.1f)" % [held, tap])
	else:
		bad("held jump not clearly taller than tap (%.1f vs %.1f)" % [held, tap])

	print("CHECKS %d fail(s)" % fails)
	quit(1 if fails > 0 else 0)
