extends SceneTree
## Runner for tools/turntable.py and tools/preview.py. Loads a scene, isolates one
## node (or the whole scene), renders N views (+ a black silhouette), prints RESULT.
## CPU only: the Python wrapper forces llvmpipe and gl_compatibility.

var o := {}
var kit: GDScript
var scene: Node
var target: Node3D
var panels: Array = []
var labels: Array = []
var step := 0
var waiting := 0
var current := {}
var center := Vector3.ZERO
var target_size := Vector3.ZERO
var radius := 1.0
var dist := 10.0
var size := 400
var out_dir := ""
var cam: Camera3D
var sun: DirectionalLight3D
var env_node: WorldEnvironment
var env: Environment
var black: StandardMaterial3D
var saved_overrides: Array = []
var margin := 1.2
var elev := 0.261799
var views := 4
var do_silhouette := true
var started := false

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var i := 0
	while i < args.size():
		var a := str(args[i])
		if a.begins_with("--"):
			var k := a.substr(2)
			if i + 1 < args.size() and not str(args[i + 1]).begins_with("--"):
				o[k] = args[i + 1]
				i += 2
			else:
				o[k] = true
				i += 1
		else:
			i += 1
	kit = load(str(o.get("kit-dir", "")) + "/lib/kit.gd")
	var scene_path := str(o.get("scene", ""))
	if scene_path == "" or not FileAccess.file_exists(scene_path):
		push_error("no such scene: " + scene_path)
		quit(1)
		return
	var ps: PackedScene = load(scene_path)
	if ps == null:
		push_error("could not load scene: " + scene_path)
		quit(1)
		return
	scene = ps.instantiate()
	root.add_child(scene)

func _process(_delta: float) -> bool:
	if not started:
		started = true
		if not _setup():
			return true
		_apply()
		waiting = 2
		return false
	if waiting > 0:
		waiting -= 1
		if waiting == 0:
			_capture()
		return false
	if step >= panels.size():
		_finish()
		return true
	_apply()
	waiting = 2
	return false

func _setup() -> bool:
	var node_name := str(o.get("node", ""))
	var group := str(o.get("group", ""))
	if node_name != "":
		target = kit.find_by_name(scene, node_name)
	elif group != "":
		var g: Array = kit.group_nodes(scene, group)
		if g.size() > 0:
			target = g[0]
	else:
		target = scene
	if target == null or not (target is Node3D):
		push_error("target node not found (node='%s' group='%s')" % [node_name, group])
		quit(1)
		return false
	kit.hide_except(root, target)
	paused = true
	var bb: Dictionary = kit.bbox_of([target])
	center = bb["center"]
	target_size = bb["size"]
	radius = maxf(float(bb["radius"]), 0.05)
	size = int(o.get("size", 400))
	margin = float(o.get("margin", 1.2))
	views = maxi(int(o.get("views", 4)), 1)
	do_silhouette = o.has("silhouette")
	dist = kit.fit_distance(radius, 50.0, 1.0, margin)
	elev = deg_to_rad(15.0)
	out_dir = str(o.get("out-dir", "."))
	DirAccess.make_dir_recursive_absolute(out_dir)
	for n in kit.walk(scene):
		if n is WorldEnvironment and n != target and not n.is_ancestor_of(target) and n.get_parent() != null:
			n.get_parent().remove_child(n)
	env_node = WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.32, 0.34, 0.38)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.65, 0.65, 0.7)
	env.ambient_light_energy = 0.7
	env_node.environment = env
	root.add_child(env_node)
	sun = DirectionalLight3D.new()
	sun.name = "__look_sun"
	sun.rotation_degrees = Vector3(-50, 35, 0)
	sun.light_energy = 2.5
	sun.shadow_enabled = true
	root.add_child(sun)
	cam = Camera3D.new()
	cam.name = "__look_cam"
	cam.fov = 50.0
	cam.near = 0.05
	cam.far = 1000.0
	root.add_child(cam)
	cam.current = true
	black = StandardMaterial3D.new()
	black.shading_mode = StandardMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color(0, 0, 0, 1)
	black.vertex_color_use_as_albedo = false
	labels = ["front", "side", "back", "other side"]
	for k in views:
		var az: float = TAU * float(k) / float(views)
		panels.append({"kind": "view", "az": az, "path": "%s/view_%d.png" % [out_dir, k]})
	if do_silhouette:
		labels.append("silhouette")
		panels.append({"kind": "silhouette", "az": 0.0, "path": out_dir + "/silhouette.png"})
	return true

func _apply() -> void:
	current = panels[step]
	var az: float = current.get("az", 0.0)
	cam.position = Vector3(center.x + dist * cos(elev) * sin(az),
			center.y + dist * sin(elev), center.z + dist * cos(elev) * cos(az))
	cam.look_at(center, Vector3.UP)
	if current["kind"] == "silhouette":
		_set_silhouette(true)

func _capture() -> void:
	var img := root.get_texture().get_image()
	img.save_png(current["path"])
	if current["kind"] == "silhouette":
		_set_silhouette(false)
	step += 1

func _set_silhouette(on: bool) -> void:
	if on:
		for gi in kit.geometries_under(target):
			saved_overrides.append([gi, (gi as GeometryInstance3D).material_override])
			(gi as GeometryInstance3D).material_override = black
		env.background_color = Color(1, 1, 1)
		env.ambient_light_energy = 0.0
		sun.visible = false
	else:
		for pair in saved_overrides:
			(pair[0] as GeometryInstance3D).material_override = pair[1]
		saved_overrides.clear()
		env.background_color = Color(0.32, 0.34, 0.38)
		env.ambient_light_energy = 0.7
		sun.visible = true

func _finish() -> void:
	var verts := 0
	for gi in kit.geometries_under(target):
		var m: Mesh = (gi as GeometryInstance3D).mesh
		if m == null:
			continue
		for s in m.get_surface_count():
			verts += (m.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as Array).size()
	var paths: Array = []
	for p in panels:
		paths.append(p["path"])
	print("RESULT " + JSON.stringify({
		"panels": paths,
		"labels": labels,
		"size": [target_size.x, target_size.y, target_size.z],
		"center": [center.x, center.y, center.z],
		"objects": kit.geometries_under(target).size(),
		"verts": verts,
		"dist": dist,
	}))
	quit()
