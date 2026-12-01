"""Pattern: build in one script, save, then re-open the saved file and check it (don't trust the build script).
  blender -b --factory-startup --python-exit-code 1 -P bpy_build_verify.py -- out.blend"""
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]

# --- build ---
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5)); box = bpy.context.object; box.name = 'Box'
box.scale = (2, 2, 1); bpy.ops.object.transform_apply(scale=True)          # apply scale so dimensions are real
m = bpy.data.materials.new('Red'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.1, 0.1, 1); box.data.materials.append(m)
bpy.ops.object.camera_add(location=(6, -6, 4)); cam = bpy.context.object; cam.name = 'Cam'; sc.camera = cam
cam.rotation_euler = (Vector((0, 0, 0.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()   # aim at a point
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30)))
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
bpy.ops.wm.save_as_mainfile(filepath=out)

# --- verify: re-open the saved file and check values against the spec ---
bpy.ops.wm.open_mainfile(filepath=out)
b = bpy.data.objects['Box']; c = bpy.data.objects['Cam']
fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); want = (Vector((0, 0, 0.5)) - c.matrix_world.translation).normalized()
checks = {'box 2x2x1': all(abs(a - e) < 1e-4 for a, e in zip(b.dimensions, (2, 2, 1))),
          'camera aim < 0.5 deg': math.degrees(fwd.angle(want)) < 0.5,
          'scene camera': bpy.context.scene.camera == c}
for k, v in checks.items(): print(('PASS ' if v else 'FAIL ') + k)
sys.exit(0 if all(checks.values()) else 1)
