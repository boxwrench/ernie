import bpy, sys, math, random, argparse
a = argparse.ArgumentParser(); a.add_argument('--tiers', type=int); a.add_argument('--seed', type=int, default=0)
a.add_argument('--out'); a.add_argument('--glb'); a.add_argument('--textured', action='store_true'); a = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
random.seed(a.seed); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
col = bpy.data.collections.new('Pagoda'); sc.collection.children.link(col)
z = 0; s = 4 * random.uniform(0.95, 1.05)
for i in range(a.tiers):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z + 0.5)); o = bpy.context.object; o.scale = (s, s, 1)
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); z += 1; s *= 0.85
bpy.ops.object.camera_add(); cam = bpy.context.object; cam.name = 'TurntableCam'; sc.camera = cam
bpy.ops.object.empty_add(location=(0, 0, z / 2)); pivot = bpy.context.object; cam.parent = pivot; cam.location = (15, 0, z / 2)
t = cam.constraints.new('TRACK_TO'); t.target = pivot
sc.frame_start, sc.frame_end, sc.render.fps = 1, 240, 24
pivot.rotation_euler = (0, 0, 0); pivot.keyframe_insert('rotation_euler', frame=1)
pivot.rotation_euler = (0, 0, 2 * math.pi * 239 / 240); pivot.keyframe_insert('rotation_euler', frame=240)
for fc in pivot.animation_data.action.fcurves if hasattr(pivot.animation_data.action, 'fcurves') else []:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
if a.textured:
    for i, o in enumerate(col.objects):
        m = bpy.data.materials.new(f'M{i}'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        n = nt.nodes.new('ShaderNodeTexNoise'); nt.links.new(n.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        if i == a.tiers - 1: b.inputs['Emission Color'].default_value = (1, .6, .2, 1); b.inputs['Emission Strength'].default_value = 5
        o.data.materials.append(m)
bpy.ops.wm.save_as_mainfile(filepath=a.out)
if a.glb:
    if a.textured:  # bake the procedural colour of tier 0 to an image and swap it in for export (minimal reference bake)
        bpy.ops.object.select_all(action='DESELECT'); o = col.objects[0]; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.mesh.uv_texture_add()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(); bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new('baked0', 512, 512); m = o.data.materials[0]; nt = m.node_tree
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
        nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        img.filepath_raw = a.glb + '.png'; img.file_format = 'PNG'; img.save()
    bpy.ops.export_scene.gltf(filepath=a.glb, export_format='GLB')
