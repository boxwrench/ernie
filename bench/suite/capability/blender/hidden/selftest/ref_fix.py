import bpy, sys
w = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.open_mainfile(filepath=w + '/broken.blend'); sc = bpy.context.scene; O = bpy.data.objects
sc.camera.data.clip_end = 100; O['Lantern'].hide_render = False
nt = bpy.data.materials['Wood'].node_tree
for n in [n for n in nt.nodes if n.type == 'TEX_IMAGE']: nt.nodes.remove(n)
for im in list(bpy.data.images): bpy.data.images.remove(im)
sc.render.resolution_percentage = 100; O['Sun'].data.energy = 2.5
bpy.data.materials['LanternPaper'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 8
bpy.ops.wm.save_as_mainfile(filepath=w + '/fixed.blend', copy=True)
sc.render.filepath = w + '/fixed.png'; sc.eevee.taa_render_samples = 4; bpy.ops.render.render(write_still=True)
