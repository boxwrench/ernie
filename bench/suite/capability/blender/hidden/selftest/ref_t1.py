import bpy, sys, math
from mathutils import Vector
w = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(n, c, r, m=0.0):
    x = bpy.data.materials.new(n); x.use_nodes = True; b = x.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m; return x
stone = mat('Stone', (0.30, 0.30, 0.32), 0.9); lac = mat('Lacquer', (0.55, 0.05, 0.04), 0.35)
bpy.ops.mesh.primitive_plane_add(size=20); o = bpy.context.object; o.name = 'Ground'; o.data.materials.append(stone)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5)); o = bpy.context.object; o.name = 'Plinth'; o.scale = (4, 4, 1)
bpy.ops.object.transform_apply(scale=True); m = o.modifiers.new('Bevel', 'BEVEL'); m.width = 0.05; m.segments = 3; o.data.materials.append(stone)
for n, (x, y) in {'NE': (1, 1), 'NW': (-1, 1), 'SE': (1, -1), 'SW': (-1, -1)}.items():
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.3, depth=3, location=(1.5 * x, 1.5 * y, 2.5)); o = bpy.context.object
    o.name = 'Pillar_' + n; o.data.materials.append(lac)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.2 * math.sqrt(2), depth=1.5, location=(0, 0, 4.75), rotation=(0, 0, math.pi / 4))
o = bpy.context.object; o.name = 'Roof'; o.data.materials.append(lac)
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.name = 'Sun'; s.data.energy = 3; s.data.angle = math.radians(2)
s.rotation_euler = Vector((0.5, 0.5, math.sqrt(0.5))).to_track_quat('Z', 'Y').to_euler()
bpy.ops.object.camera_add(location=(9, -9, 5)); c = bpy.context.object; c.name = 'Cam'; c.data.lens = 50; sc.camera = c
c.rotation_euler = (Vector((0, 0, 2.5)) - c.location).to_track_quat('-Z', 'Y').to_euler()
wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.05, 0.07, 0.12, 1); bg.inputs['Strength'].default_value = 1
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100
bpy.ops.wm.save_as_mainfile(filepath=w + '/scene.blend')
sc.cycles.samples = 4; sc.render.filepath = w + '/render.png'; bpy.ops.render.render(write_still=True)
