class_name VoxelBuilder
extends RefCounted
## Voxel model: integer grid, one edge length in metres, one colour per voxel.
## Hidden faces are not emitted. 1 world unit = 1 m.
##
##   var v := VoxelBuilder.new(0.5)          # 0.5 m voxels (edge length, NOT grid size)
##   v.box(-3, 0, -3, 3, 2, 3, Color(0.5, 0.4, 0.3))
##   var mi := MeshInstance3D.new()
##   mi.mesh = v.to_mesh()
##   mi.material_override = Kit.make_vertex_material()
##
## Coordinates are integer voxel indices in [-512, 511]; later writes win. Use to_mesh()
## for an ArrayMesh and MeshInstance3D.mesh. For an animated part, build it as its own
## model and move the MeshInstance3D.

const FACES := [
	[Vector3i(1, 0, 0), [Vector3(1, 0, 1), Vector3(1, 0, 0), Vector3(1, 1, 0), Vector3(1, 1, 1)]],
	[Vector3i(-1, 0, 0), [Vector3(0, 0, 0), Vector3(0, 0, 1), Vector3(0, 1, 1), Vector3(0, 1, 0)]],
	[Vector3i(0, 1, 0), [Vector3(0, 1, 1), Vector3(1, 1, 1), Vector3(1, 1, 0), Vector3(0, 1, 0)]],
	[Vector3i(0, -1, 0), [Vector3(0, 0, 0), Vector3(1, 0, 0), Vector3(1, 0, 1), Vector3(0, 0, 1)]],
	[Vector3i(0, 0, 1), [Vector3(0, 0, 1), Vector3(1, 0, 1), Vector3(1, 1, 1), Vector3(0, 1, 1)]],
	[Vector3i(0, 0, -1), [Vector3(1, 0, 0), Vector3(0, 0, 0), Vector3(0, 1, 0), Vector3(1, 1, 0)]],
]

var edge := 0.5
var _v := {}

func _init(edge_length := 0.5) -> void:
	if edge_length <= 0.0 or edge_length > 4.0:
		push_error("VoxelBuilder edge must be > 0 and <= 4 m (got %s); it is ONE voxel's edge, not the grid size" % edge_length)
		edge_length = clampf(edge_length, 0.05, 4.0)
	edge = edge_length

static func _key(x: int, y: int, z: int) -> int:
	return ((x + 512) << 20) | ((y + 512) << 10) | (z + 512)

func _decode(k: int) -> Vector3i:
	return Vector3i((k >> 20) - 512, ((k >> 10) & 1023) - 512, (k & 1023) - 512)

func put(x: int, y: int, z: int, color: Color) -> void:
	_v[_key(int(x), int(y), int(z))] = color

func remove(x: int, y: int, z: int) -> void:
	_v.erase(_key(int(x), int(y), int(z)))

func has(x: int, y: int, z: int) -> bool:
	return _v.has(_key(int(x), int(y), int(z)))

func get_color(x: int, y: int, z: int) -> Color:
	return _v.get(_key(int(x), int(y), int(z)), Color(0.5, 0.5, 0.5))

func box(x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, color: Color) -> void:
	for x in range(mini(x0, x1), maxi(x0, x1) + 1):
		for y in range(mini(y0, y1), maxi(y0, y1) + 1):
			for z in range(mini(z0, z1), maxi(z0, z1) + 1):
				put(x, y, z, color)

func carve(x0: int, y0: int, z0: int, x1: int, y1: int, z1: int) -> void:
	for x in range(mini(x0, x1), maxi(x0, x1) + 1):
		for y in range(mini(y0, y1), maxi(y0, y1) + 1):
			for z in range(mini(z0, z1), maxi(z0, z1) + 1):
				remove(x, y, z)

func cylinder(cx: int, cy: int, cz: int, r: float, h: int, color: Color, hollow := false) -> void:
	var R := int(ceil(r))
	for y in range(cy, cy + h):
		for dx in range(-R, R + 1):
			for dz in range(-R, R + 1):
				var d2 := float(dx * dx + dz * dz)
				if d2 <= r * r and (not hollow or d2 > (r - 1.0) * (r - 1.0)):
					put(cx + dx, y, cz + dz, color)

func cone(cx: int, cy: int, cz: int, r: float, h: int, color: Color) -> void:
	for i in range(h):
		var ri: float = r * (1.0 - float(i) / float(maxi(h - 1, 1)))
		cylinder(cx, cy + i, cz, maxf(ri, 0.5), 1, color)

func sphere(cx: int, cy: int, cz: int, r: float, color: Color, sy := 1.0) -> void:
	var R := int(ceil(r))
	var RY := int(ceil(r * sy))
	for dx in range(-R, R + 1):
		for dy in range(-RY, RY + 1):
			for dz in range(-R, R + 1):
				if float(dx * dx) + float(dy * dy) / (sy * sy) + float(dz * dz) <= r * r:
					put(cx + dx, cy + dy, cz + dz, color)

func line(a: Vector3, b: Vector3, color: Color, thickness := 0) -> void:
	var n: int = maxi(1, maxi(absi(int(b.x - a.x)), maxi(absi(int(b.y - a.y)), absi(int(b.z - a.z)))))
	for i in range(n + 1):
		var x: int = int(round(a.x + (b.x - a.x) * float(i) / float(n)))
		var y: int = int(round(a.y + (b.y - a.y) * float(i) / float(n)))
		var z: int = int(round(a.z + (b.z - a.z) * float(i) / float(n)))
		if thickness > 0:
			box(x - thickness, y - thickness, z - thickness, x + thickness, y + thickness, z + thickness, color)
		else:
			put(x, y, z, color)

func mirror_x(cx := 0) -> void:
	for k in _v.keys():
		var p := _decode(k)
		put(2 * cx - p.x, p.y, p.z, _v[k])

func mirror_z(cz := 0) -> void:
	for k in _v.keys():
		var p := _decode(k)
		put(p.x, p.y, 2 * cz - p.z, _v[k])

func rotate_copies(n: int, cx := 0, cz := 0) -> void:
	var src := _v.duplicate()
	for i in range(1, n):
		var a: float = TAU * float(i) / float(n)
		var ca := cos(a)
		var sa := sin(a)
		for k in src:
			var p := _decode(k)
			var dx: float = float(p.x - cx)
			var dz: float = float(p.z - cz)
			put(int(round(cx + dx * ca - dz * sa)), p.y, int(round(cz + dx * sa + dz * ca)), src[k])

func count() -> int:
	return _v.size()

func bbox() -> Dictionary:
	if _v.is_empty():
		return {"center": Vector3.ZERO, "size": Vector3.ZERO, "radius": 0.0, "count": 0}
	var mn := Vector3i(1 << 30, 1 << 30, 1 << 30)
	var mx := Vector3i(-(1 << 30), -(1 << 30), -(1 << 30))
	for k in _v:
		var p := _decode(k)
		mn = Vector3i(mini(mn.x, p.x), mini(mn.y, p.y), mini(mn.z, p.z))
		mx = Vector3i(maxi(mx.x, p.x), maxi(mx.y, p.y), maxi(mx.z, p.z))
	var lo := Vector3(mn) * edge - Vector3(edge, edge, edge) * 0.5
	var hi := Vector3(mx) * edge + Vector3(edge, edge, edge) * 0.5
	var size := hi - lo
	return {"center": (hi + lo) * 0.5, "size": size, "radius": size.length() * 0.5, "count": _v.size()}

func to_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := Vector3(edge, edge, edge) * 0.5
	for k in _v:
		var p := _decode(k)
		var c: Color = _v[k]
		for f in FACES:
			var d: Vector3i = f[0]
			if _v.has(_key(p.x + d.x, p.y + d.y, p.z + d.z)):
				continue
			var quad: Array = f[1]
			for t in [[0, 1, 2], [0, 2, 3]]:
				for idx in t:
					var q: Vector3 = quad[idx]
					st.set_color(c)
					st.add_vertex(Vector3(p.x + q.x, p.y + q.y, p.z + q.z) * edge - half)
	st.generate_normals()
	return st.commit()
