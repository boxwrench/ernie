extends SceneTree
## Runner for tools/inspect.py. Headless: loads a scene, prints measurable checks.

var o := {}
var kit: GDScript
var scene: Node
var done := false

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
	if scene_path != "" and FileAccess.file_exists(scene_path):
		var ps: PackedScene = load(scene_path)
		if ps == null:
			print("INSPECT " + JSON.stringify({"error": "could not load scene: " + scene_path}))
			quit(1)
			return
		scene = ps.instantiate()
		root.add_child(scene)

func _process(_delta: float) -> bool:
	if done:
		return true
	done = true
	var out := {}
	if scene != null:
		var bb: Dictionary = kit.bbox_of([scene])
		var stats: Dictionary = kit.scene_stats(scene)
		var cams: Array = []
		for n in kit.walk(scene):
			if n is Camera3D:
				cams.append({"name": str(n.name), "loc": [n.position.x, n.position.y, n.position.z], "fov": n.fov})
			elif n is Camera2D:
				cams.append({"name": str(n.name), "loc": [n.position.x, n.position.y, 0.0], "fov": 0.0})
		out["scene"] = str(o.get("scene", ""))
		out["nodes"] = kit.walk(scene).size()
		out["counts"] = stats["counts"]
		out["meshes"] = stats["meshes"]
		out["overlaps"] = stats["overlaps"]
		out["size"] = [bb["size"].x, bb["size"].y, bb["size"].z]
		out["center"] = [bb["center"].x, bb["center"].y, bb["center"].z]
		out["cameras"] = cams
	var actions: Array = []
	for act in InputMap.get_actions():
		actions.append(str(act))
	out["input_actions"] = actions
	print("INSPECT " + JSON.stringify(out))
	quit()
	return true
