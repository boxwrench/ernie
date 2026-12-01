# Blender 5.x API notes (names that changed from 2.8–4.x)

- Engines: `'BLENDER_EEVEE'` (EEVEE Next; `'BLENDER_EEVEE_NEXT'` was the 4.2–4.x name), `'CYCLES'`, `'BLENDER_WORKBENCH'`.
  EEVEE samples: `scene.eevee.taa_render_samples`.
- Principled BSDF inputs: `'Emission Color'` (not `'Emission'`), `'Emission Strength'`, `'Specular IOR Level'`,
  `'Transmission Weight'`, `'Coat Weight'`, `'Subsurface Weight'`.
- Import/export: `bpy.ops.wm.stl_import(filepath=...)`, `bpy.ops.wm.stl_export(...)`, `bpy.ops.wm.obj_import/obj_export`;
  glTF stays `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB')`.
- Actions are layered (slotted) since 4.4: `obj.animation_data.action.fcurves` may not exist; set keyframes with
  `obj.keyframe_insert(...)` and set interpolation through `bpy.context.preferences.edit.keyframe_new_interpolation_type`
  or by iterating the action's layers/strips/channelbags.
- Mesh auto smooth is a modifier ("Smooth by Angle"), not `mesh.use_auto_smooth`.
- Light `energy` is in watts for point/spot/area, W/m² ("strength") for sun.
- Headless: `blender -b --factory-startup --python-exit-code 1 -P script.py -- args` (the exit code makes script errors fail
  the command instead of exiting 0).
- Read back what you saved: re-open the `.blend` in a fresh `blender -b file.blend -P check.py` and inspect data, rather than
  trusting the build script.
