"""Build the Fix arm's broken.blend: blender -b -P make_broken.py -- <out.blend>
A dusk watch-tower scene, built correctly and then broken in six planted ways (see FAULTS in check_blender.py)."""
import bpy, sys, math
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, rough=0.6, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 8.0
    return m

def box(name, loc, dims, m):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.scale = [d / 2 for d in dims]; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); return o

grass = mat('Grass', (0.12, 0.2, 0.06), 0.95)
wood = mat('Wood', (0.35, 0.2, 0.1), 0.7)
paper = mat('LanternPaper', (1.0, 0.6, 0.25), 0.5, emit=(1.0, 0.55, 0.2))
bpy.ops.mesh.primitive_uv_sphere_add(radius=12, location=(0, 0, -10.5)); hill = bpy.context.object; hill.name = 'Hill'
hill.data.materials.append(grass)
for i, (x, y) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    box(f'Leg{i}', (x, y, 3), (0.25, 0.25, 6), wood)
tower = box('Tower', (0, 0, 6.2), (2.6, 2.6, 0.4), wood)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.4, depth=1.4, location=(0, 0, 7.8), rotation=(0, 0, math.pi / 4))
roof = bpy.context.object; roof.name = 'Roof'; roof.data.materials.append(wood)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(0.9, -0.9, 6.7)); lan = bpy.context.object; lan.name = 'Lantern'
lan.data.materials.append(paper)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(80), 0, math.radians(-40))); sun = bpy.context.object; sun.name = 'Sun'
sun.data.energy = 2.5; sun.data.color = (1.0, 0.7, 0.45)
bpy.ops.object.camera_add(location=(14, -14, 7)); cam = bpy.context.object; cam.name = 'Cam'; sc.camera = cam
t = cam.constraints.new('TRACK_TO'); bpy.ops.object.empty_add(location=(0, 0, 4.2)); tgt = bpy.context.object; tgt.name = 'CamTarget'; t.target = tgt
w = bpy.data.worlds.new('Dusk'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.25, 0.15, 0.2, 1)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080

# ---- planted faults ----
cam.data.clip_end = 5.0                                   # 1 camera clips everything beyond 5 m (tower is ~20 m away)
lan.hide_render = True                                    # 2 lantern hidden from renders
nt = wood.node_tree; img = nt.nodes.new('ShaderNodeTexImage')  # 3 missing texture -> magenta
img.image = bpy.data.images.new('wood_diffuse', 8, 8); img.image.source = 'FILE'; img.image.filepath = '//textures/wood_diffuse.png'
nt.links.new(img.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
sc.render.resolution_percentage = 25                      # 4 renders at 480x270
sun.data.energy = 0.0                                     # 5 sun switched off
paper.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.0  # 6 lantern doesn't glow
bpy.ops.wm.save_as_mainfile(filepath=out)
print('wrote', out)
