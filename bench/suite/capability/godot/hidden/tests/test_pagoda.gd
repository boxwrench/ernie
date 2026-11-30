# Hidden grader for gd_t3_pagoda: boots the main scene, checks hooks, puts the player on the top trigger, waits for reached_top.
# Traversal (can you actually walk up?) is judged by the reviewer from a play-through, not here.
extends Node
var R := []
func check(name: String, ok: bool, detail = "") -> void:
	R.append({"check": name, "pass": ok, "detail": str(detail)}); print(("PASS " if ok else "FAIL ") + name + " " + str(detail))
func frames(n: int) -> void:
	for i in n: await get_tree().physics_frame
var fired := false
func detach() -> void:  # survive scene changes: hand current_scene to a dummy, stay as a plain /root child
	var dummy := Node.new(); get_tree().root.add_child.call_deferred(dummy)
	await get_tree().process_frame
	get_tree().current_scene = dummy

func _ready() -> void:
	await detach()
	var G = get_node_or_null("/root/Game"); check("autoload Game exists", G != null)
	var main: String = ProjectSettings.get_setting("application/run/main_scene", "")
	if G and main != "":
		get_tree().change_scene_to_file(main); await frames(120)
		check("main scene boots", get_tree().current_scene != null)
		check("Game.reached_top signal", G.has_signal("reached_top"))
		var top = get_tree().root.find_child("Top", true, false)
		check("Marker3D Top exists", top is Marker3D)
		var pl = G.player() if G.has_method("player") else null
		check("Game.player() is Node3D", pl is Node3D)
		if top is Marker3D and pl is Node3D and G.has_signal("reached_top"):
			G.reached_top.connect(func(): fired = true)
			var bottom: float = pl.global_position.y
			check("Top is well above the start (> 8 m)", top.global_position.y - bottom > 8, top.global_position.y - bottom)
			pl.global_position = top.global_position + Vector3(0, 0.5, 0)
			for i in 180:
				await frames(1)
				if fired: break
			check("reached_top fires at the top", fired)
	var out := OS.get_cmdline_user_args()
	if out.size() > 0:
		var f := FileAccess.open(out[0], FileAccess.WRITE); f.store_string(JSON.stringify(R, " ")); f.close()
	print("%d/%d passed" % [R.filter(func(r): return r.pass).size(), R.size()])
	get_tree().quit(0)
