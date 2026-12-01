"""Standard views of an arm's deliverables for the look round (no grader knowledge, just pictures).
  blender -b --factory-startup -P render_views.py -- <armdir> cad|blend <out_dir>
cad:   every *.stl in the arm folder, each from three angles (front-left, back-right, top), neutral grey on white.
blend: the delivered .blend files through their own scene camera (1 frame, or 4 frames across an animation)."""
import bpy, sys, os, glob, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; arm, mode, out = a[0], a[1], a[2]; os.makedirs(out, exist_ok=True)

def eevee(sc, x=960, y=720):
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = x, y, 100
    sc.render.image_settings.file_format = 'PNG'

def cad():
    for f in sorted(glob.glob(os.path.join(arm, '*.stl'))):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; eevee(sc)
        bpy.ops.wm.stl_import(filepath=f); o = bpy.context.selected_objects[0]
        m = bpy.data.materials.new('grey'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.45, 0.62, 1)
        o.data.materials.append(m)
        pts = [o.matrix_world @ v.co for v in o.data.vertices]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        c = (lo + hi) / 2; r = max((hi - lo).length / 2, 1e-3)
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.92, 0.92, 0.9, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
        bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
        bpy.ops.object.light_add(type='SUN', rotation=(math.radians(-60), 0, math.radians(-120))); bpy.context.object.data.energy = 1.2
        bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
        for name, d in (('front-left', Vector((-1.3, -1, 0.7))), ('back-right', Vector((1.1, 1, 0.6))), ('top', Vector((0.01, -0.01, 1)))):
            cam.location = c + d.normalized() * r * 4.2; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(out, f'{os.path.splitext(os.path.basename(f))[0]}__{name}.png'); bpy.ops.render.render(write_still=True)

def blend():
    for f in sorted(glob.glob(os.path.join(arm, '*.blend'))):
        if os.path.basename(f) == 'broken.blend': continue
        bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene
        if not sc.camera: continue
        x, y = sc.render.resolution_x, sc.render.resolution_y; s = min(1.0, 960 / max(1, x))
        eng = sc.render.engine; sc.render.resolution_percentage = int(100 * s)
        if eng == 'CYCLES': sc.cycles.samples = min(sc.cycles.samples, 32)
        animated = any(o.animation_data and o.animation_data.action for o in bpy.data.objects)
        frames = [sc.frame_start] if (not animated or sc.frame_end - sc.frame_start < 2) else [round(sc.frame_start + k * (sc.frame_end - sc.frame_start) / 3) for k in range(4)]
        for fr in frames:
            sc.frame_set(fr); sc.render.filepath = os.path.join(out, f'{os.path.splitext(os.path.basename(f))[0]}__frame{fr:04d}.png')
            sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)

{'cad': cad, 'blend': blend}[mode]()
