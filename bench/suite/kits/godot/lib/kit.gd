class_name Kit
extends RefCounted
## Scene helpers for the Godot kit: metres, camera framing, bbox/size reports,
## materials, lights, and measurable scene checks. 1 unit = 1 m, Y up.

static func make_material(color: Color, rough := 0.8, metallic := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metallic
	return m

static func make_vertex_material(rough := 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = rough
	return m

static func add_ground(size := 60.0, mat: Material = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(size, size)
	mi.mesh = p
	mi.name = "Ground"
	if mat:
		mi.material_override = mat
	return mi

static func add_box(nm: String, sz: Vector3, loc := Vector3.ZERO, mat: Material = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = sz
	mi.mesh = b
	mi.name = nm
	mi.position = loc
	if mat:
		mi.material_override = mat
	return mi

static func add_sun(nm := "Sun", energy := 3.0, rot := Vector3(-50, 35, 0), color := Color(1, 1, 1)) -> DirectionalLight3D:
	var d := DirectionalLight3D.new()
	d.name = nm
	d.light_energy = energy
	d.rotation_degrees = rot
	d.light_color = color
	d.shadow_enabled = true
	return d

static func add_camera(nm := "Cam", loc := Vector3(0, 3, 8), target := Vector3.ZERO, fov := 50.0) -> Camera3D:
	var c := Camera3D.new()
	c.name = nm
	c.position = loc
	c.fov = fov
	c.near = 0.05
	c.far = 1000.0
	aim_at(c, target)
	return c

static func aim_at(node: Node3D, target: Vector3) -> void:
	if node.is_inside_tree():
		node.look_at(target, Vector3.UP)
	else:
		node.look_at_from_position(node.position, target, Vector3.UP)

static func fit_distance(radius: float, fov_deg := 50.0, aspect := 1.0, margin := 1.2) -> float:
	var v: float = deg_to_rad(fov_deg) * 0.5
	var h: float = atan(tan(v) * aspect)
	var f: float = minf(v, h)
	return radius / maxf(sin(f), 0.02) * margin

static func walk(root: Node) -> Array:
	var out: Array = []
	var stack: Array = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		out.append(n)
		for c in n.get_children():
			stack.append(c)
	return out

static func geometries_under(node: Node) -> Array:
	var out: Array = []
	for n in walk(node):
		if n is GeometryInstance3D:
			out.append(n)
	return out

static func bbox_of(nodes: Array) -> Dictionary:
	var mn := Vector3(1e30, 1e30, 1e30)
	var mx := Vector3(-1e30, -1e30, -1e30)
	var count := 0
	for node in nodes:
		for gi in geometries_under(node):
			var aabb: AABB = (gi as GeometryInstance3D).get_aabb()
			var xf: Transform3D = (gi as GeometryInstance3D).global_transform
			for i in 8:
				var w: Vector3 = xf * aabb.get_endpoint(i)
				mn = Vector3(minf(mn.x, w.x), minf(mn.y, w.y), minf(mn.z, w.z))
				mx = Vector3(maxf(mx.x, w.x), maxf(mx.y, w.y), maxf(mx.z, w.z))
			count += 1
	if count == 0:
		return {"center": Vector3.ZERO, "size": Vector3.ZERO, "radius": 0.0, "nodes": 0}
	var center := (mn + mx) * 0.5
	var size := mx - mn
	return {"center": center, "size": size, "radius": size.length() * 0.5, "nodes": count}

static func world_aabb(gi: GeometryInstance3D) -> AABB:
	var aabb: AABB = gi.get_aabb()
	var xf: Transform3D = gi.global_transform
	var mn := Vector3(1e30, 1e30, 1e30)
	var mx := Vector3(-1e30, -1e30, -1e30)
	for i in 8:
		var w: Vector3 = xf * aabb.get_endpoint(i)
		mn = Vector3(minf(mn.x, w.x), minf(mn.y, w.y), minf(mn.z, w.z))
		mx = Vector3(maxf(mx.x, w.x), maxf(mx.y, w.y), maxf(mx.z, w.z))
	return AABB(mn, mx - mn)

static func scene_stats(root: Node) -> Dictionary:
	var counts := {}
	var geoms: Array = []
	for n in walk(root):
		var t: String = n.get_class()
		counts[t] = int(counts.get(t, 0)) + 1
		if n is GeometryInstance3D:
			geoms.append(n)
	var overlaps: Array = []
	for i in geoms.size():
		for j in range(i + 1, geoms.size()):
			var a := world_aabb(geoms[i])
			var b := world_aabb(geoms[j])
			var lo := Vector3(maxf(a.position.x, b.position.x), maxf(a.position.y, b.position.y), maxf(a.position.z, b.position.z))
			var hi := Vector3(minf(a.end.x, b.end.x), minf(a.end.y, b.end.y), minf(a.end.z, b.end.z))
			var d := hi - lo
			if d.x > 0.01 and d.y > 0.01 and d.z > 0.01:
				overlaps.append({"a": geoms[i].name, "b": geoms[j].name, "depth": minf(d.x, minf(d.y, d.z))})
	return {"counts": counts, "overlaps": overlaps, "meshes": geoms.size()}

static func find_by_name(root: Node, nm: String) -> Node:
	for n in walk(root):
		if n.name == nm:
			return n
	return null

static func group_nodes(root: Node, group: String) -> Array:
	var out: Array = []
	for n in walk(root):
		if n.is_in_group(group):
			out.append(n)
	return out

static func hide_except(root: Node, keep: Node) -> void:
	var keep_ids := {}
	var anc: Node = keep
	while anc:
		keep_ids[anc.get_instance_id()] = true
		anc = anc.get_parent()
	var stack: Array = [keep]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		keep_ids[n.get_instance_id()] = true
		for c in n.get_children():
			stack.append(c)
	stack = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if not keep_ids.has(n.get_instance_id()) and n is Node3D:
			(n as Node3D).visible = false
		for c in n.get_children():
			stack.append(c)

static func format_size(bb: Dictionary) -> String:
	var s: Vector3 = bb["size"]
	return "%.2f m x %.2f m x %.2f m" % [s.x, s.y, s.z]
