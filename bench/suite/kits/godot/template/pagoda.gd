class_name Pagoda
extends Node3D
## Example hero/part: a parametric voxel pagoda (MIT). 1 unit = 1 m, Y up.
##
##   var p := Pagoda.new(5, 0, 4.0, 0.25)   # tiers, seed, base width (m), voxel edge (m)
##   add_child(p)
##
## The seed only changes proportions/ornament within +/-10%, so the same seed always
#  gives the same building. Each tier is body + balcony + stepped roof; the top gets a
#  finial. Check it alone with:  python3 tools/turntable.py template/main.tscn --node Pagoda

const VoxelBuilder = preload("res://lib/voxel.gd")
const Kit = preload("res://lib/kit.gd")

var tiers := 5
var seed_value := 0
var base_width := 4.0
var voxel := 0.25

func _init(tiers_ := 5, seed_ := 0, base_ := 4.0, voxel_ := 0.25) -> void:
	tiers = clampi(int(tiers_), 2, 9)
	seed_value = int(seed_)
	base_width = maxf(float(base_), 1.0)
	voxel = clampf(float(voxel_), 0.05, 1.0)
	_build()

func _build() -> void:
	var v := VoxelBuilder.new(voxel)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var wood := Color(0.45, 0.28, 0.14)
	var lacquer := Color(0.60, 0.10, 0.07)
	var roof := Color(0.18, 0.22, 0.28)
	var gold := Color(0.85, 0.68, 0.25)
	var vpx := 1.0 / voxel
	var w := int(round(base_width * 0.5 * vpx))
	var y := 0
	for i in tiers:
		var body_h := int(round(1.15 * vpx)) + rng.randi_range(-1, 1)
		var overhang := int(round(float(w) * rng.randf_range(0.35, 0.5)))
		var roof_h := int(round(float(body_h) * 0.7))
		v.box(-w, y, -w, w, y + body_h, w, wood)
		v.box(-w - overhang, y, -w - overhang, w + overhang, y + 1, w + overhang, lacquer)
		for k in range(roof_h):
			var inset := int(round(float(k) / float(maxi(roof_h - 1, 1)) * float(w + overhang)))
			var e := w + overhang - inset
			v.box(-e, y + body_h + k, -e, e, y + body_h + k, e, roof)
		if i == 0:
			var dw := int(round(float(w) * 0.3))
			var dh := int(round(float(body_h) * 0.6))
			v.carve(-dw, y, -w, dw, y + dh, -w + 1)
		y += body_h + roof_h
		w = int(round(float(w) * 0.86))
	var fr := maxi(int(round(0.12 * vpx)), 1)
	v.cylinder(0, y, 0, float(fr), maxi(int(round(0.5 * vpx)), 1), gold)
	v.sphere(0, y + maxi(int(round(0.5 * vpx)), 1), 0, float(fr), gold)
	var mi := MeshInstance3D.new()
	mi.name = "PagodaMesh"
	mi.mesh = v.to_mesh()
	mi.material_override = Kit.make_vertex_material()
	add_child(mi)
	var bb := v.bbox()
	print("PAGODA %d voxels, size %s" % [bb["count"], Kit.format_size(bb)])
