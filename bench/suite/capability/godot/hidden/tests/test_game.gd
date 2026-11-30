# Hidden grader for gd_t2_game (Lantern Keeper). Uses the Game autoload hooks from the brief.
extends Node

var R := []
func check(name: String, ok: bool, detail = "") -> void:
	R.append({"check": name, "pass": ok, "detail": str(detail)}); print(("PASS " if ok else "FAIL ") + name + " " + str(detail))
func frames(n: int) -> void:
	for i in n: await get_tree().physics_frame

func detach() -> void:  # survive scene changes: hand current_scene to a dummy, stay as a plain /root child
	var dummy := Node.new(); get_tree().root.add_child.call_deferred(dummy)
	await get_tree().process_frame
	get_tree().current_scene = dummy

func _ready() -> void:
	await detach()
	var G = get_node_or_null("/root/Game")
	check("autoload Game exists", G != null)
	if G:
		await run(G)
	var out := OS.get_cmdline_user_args()
	if out.size() > 0:
		var f := FileAccess.open(out[0], FileAccess.WRITE); f.store_string(JSON.stringify(R, " ")); f.close()
	print("%d/%d passed" % [R.filter(func(r): return r.pass).size(), R.size()])
	get_tree().quit(0)

func run(G) -> void:
	for m in ["start_new_game", "load_game", "current_level", "lanterns", "light_all_lanterns", "player", "save_game"]:
		check("Game." + m + "()", G.has_method(m))
	var main: String = ProjectSettings.get_setting("application/run/main_scene", "")
	check("main scene set", main != "", main)
	if main != "":
		get_tree().change_scene_to_file(main); await frames(60)
		check("menu boots", get_tree().current_scene != null, get_tree().current_scene)
	G.start_new_game(); await frames(60)
	check("new game starts on level 1", G.current_level() == 1, G.current_level())
	var ls: Array = G.lanterns()
	check("level 1 has unlit lanterns", ls.size() > 0 and ls.all(func(l): return not l.lit), ls.size())
	var spirits := get_tree().get_nodes_in_group("spirits")
	check("level 1 has spirits", spirits.size() > 0, spirits.size())
	var valid := ["patrol", "notice", "chase", "return"]
	check("spirit states valid", spirits.all(func(s): return s.get("state") in valid), spirits.map(func(s): return s.get("state")))
	if spirits.size() > 0:  # walk a spirit's state machine: player near it, then far away
		var s = spirits[0]; var pl = G.player(); var seen := {}
		pl.global_position = s.global_position + Vector2(40, 0)
		for i in 120:
			await frames(1); seen[s.get("state")] = true
			if not is_instance_valid(s): break
		check("spirit leaves patrol when the player is close (notice/chase seen) or touch restarts", seen.has("notice") or seen.has("chase") or G.current_level() == 1, seen.keys())
		G.start_new_game(); await frames(30)
	G.light_all_lanterns(); await frames(10)
	check("light_all_lanterns lights them", G.lanterns().all(func(l): return l.lit))
	var exits := get_tree().get_nodes_in_group("exit")
	check("exit in group 'exit'", exits.size() > 0)
	if exits.size() > 0:
		G.player().global_position = exits[0].global_position
		var t := 0
		while G.current_level() == 1 and t < 90:
			await frames(1); t += 1
		check("exit loads level 2 within 1.5 s", G.current_level() == 2, "%d ticks" % t)
	G.save_game(); await frames(5)
	var has := FileAccess.file_exists("user://save.json"); check("user://save.json written", has)
	if has:
		var j = JSON.parse_string(FileAccess.get_file_as_string("user://save.json")); check("save.json parses", j != null)
	# back to the menu (as a player quitting to menu would), then Continue; New Game may legitimately reset the save
	if main != "":
		get_tree().change_scene_to_file(main); await frames(30)
	G.load_game(); await frames(60)
	check("load_game restores level 2", G.current_level() == 2, G.current_level())
	var acts := ["ui_left", "ui_right", "ui_up", "ui_down"] + Array(InputMap.get_actions()).filter(func(a): return not str(a).begins_with("ui_"))
	var rng := RandomNumberGenerator.new(); rng.seed = 7
	for i in 3600:  # 60 s soak with random input
		if i % 20 == 0:
			for a in acts: Input.action_release(a)
			Input.action_press(acts[rng.randi() % acts.size()])
		await frames(1)
	check("60 s random-input soak finished", true)
