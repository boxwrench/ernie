extends Node3D
## Example scene: a voxel pagoda on a stone plinth at dawn, with a day-night cycle.
## Builds itself in _ready(); 1 unit = 1 m, Y up. MIT.

const Kit = preload("res://lib/kit.gd")
const VoxelBuilder = preload("res://lib/voxel.gd")
const PagodaScript = preload("res://template/pagoda.gd")

var sun: DirectionalLight3D
var env: Environment
var lanterns: Array = []
var t := 0.0

func _ready() -> void:
	var stone := _textured("stone_floor_diff_1k.jpg", "stone_floor_rough_1k.jpg", 10.0)
	var wood := _textured("wood_floor_diff_1k.jpg", "wood_floor_rough_1k.jpg", 2.0)
	var roof := _textured("roof_tiles_diff_1k.jpg", "roof_tiles_rough_1k.jpg", 3.0)
	var stone_plain := Kit.make_material(Color(0.42, 0.42, 0.44), 0.9)
	var grass := Kit.make_material(Color(0.30, 0.42, 0.22), 0.95)

	var ground := Kit.add_ground(80.0, grass)
	add_child(ground)
	add_child(Kit.add_box("Plinth", Vector3(7.0, 0.6, 7.0), Vector3(0, 0.3, 0), stone))
	add_child(Kit.add_box("PlinthCap", Vector3(7.6, 0.2, 7.6), Vector3(0, 0.7, 0), stone_plain))

	var pagoda := PagodaScript.new(5, 0, 4.0, 0.25)
	pagoda.name = "Pagoda"
	pagoda.position = Vector3(0, 0.8, 0)
	add_child(pagoda)

	for i in 6:
		var ang := TAU * float(i) / 6.0
		var r := 9.0 + 2.0 * float(i % 2)
		var tree := _tree(i)
		tree.position = Vector3(cos(ang) * r, 0.0, sin(ang) * r)
		add_child(tree)
	for i in 8:
		var ang := TAU * float(i) / 8.0
		var l := _lantern()
		l.position = Vector3(cos(ang) * 5.5, 1.0, sin(ang) * 5.5)
		add_child(l)
		lanterns.append(l)

	var world := WorldEnvironment.new()
	world.name = "World"
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var hdr := load("res://lib/assets/hdri/qwantani_dawn_puresky_1k.hdr")
	if hdr:
		var pan := PanoramaSkyMaterial.new()
		pan.panorama = hdr
		sky.sky_material = pan
	else:
		var proc := ProceduralSkyMaterial.new()
		proc.sky_top_color = Color(0.25, 0.42, 0.68)
		proc.sky_horizon_color = Color(0.85, 0.62, 0.42)
		sky.sky_material = proc
	env.background_sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	world.environment = env
	add_child(world)

	sun = Kit.add_sun("Sun", 3.0, Vector3(-55, 35, 0), Color(1.0, 0.86, 0.68))
	add_child(sun)
	var cam := Kit.add_camera("Cam", Vector3(11.5, 7.0, 13.5), Vector3(0, 4.2, 0), 50.0)
	add_child(cam)
	cam.current = true

	var bb := Kit.bbox_of([pagoda])
	print("SCENE pagoda %s, %d meshes, %d nodes" % [Kit.format_size(bb), Kit.scene_stats(self)["meshes"], Kit.walk(self).size()])

func _textured(diff: String, rough: String, scale: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var d := load("res://lib/assets/textures/" + diff)
	if d:
		m.albedo_texture = d
		m.uv1_scale = Vector3(scale, scale, scale)
		var r := load("res://lib/assets/textures/" + rough)
		if r:
			m.roughness_texture = r
	else:
		m.albedo_color = Color(0.5, 0.5, 0.5)
	m.roughness = 0.9
	return m

func _tree(i: int) -> MeshInstance3D:
	var v := VoxelBuilder.new(0.35)
	v.box(-1, 0, -1, 1, 5, 1, Color(0.35, 0.22, 0.12))
	v.sphere(0, 7, 0, 4.0, Color(0.20, 0.38, 0.18))
	v.sphere(2, 6, 1, 2.5, Color(0.25, 0.44, 0.20))
	v.sphere(-2, 6, -1, 2.5, Color(0.18, 0.34, 0.16))
	var mi := MeshInstance3D.new()
	mi.name = "Tree%d" % i
	mi.mesh = v.to_mesh()
	mi.material_override = Kit.make_vertex_material()
	return mi

func _lantern() -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(0.35, 0.5, 0.35)
	mi.mesh = b
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.2, 0.15, 0.1)
	m.emission_enabled = true
	m.emission = Color(1.0, 0.55, 0.18)
	m.emission_energy_multiplier = 0.3
	mi.material_override = m
	return mi

func _process(delta: float) -> void:
	t += delta
	var a := TAU * t / 60.0
	sun.rotation_degrees = Vector3(-60.0 + 45.0 * sin(a), 30.0 * cos(a), 0.0)
	var day := 0.5 + 0.5 * sin(a)
	sun.light_energy = 0.12 + 2.6 * day
	env.ambient_light_energy = 0.12 + 0.55 * day
	for l in lanterns:
		var m: StandardMaterial3D = (l as MeshInstance3D).material_override
		m.emission_energy_multiplier = 0.15 + 2.6 * (1.0 - day)
