Write a procedural pagoda generator for Blender 5.2, run headless:

    blender -b -P pagoda_gen.py -- --tiers N --seed S --out pagoda.blend [--glb pagoda.glb]

- Builds a pagoda with N tiers (2 ≤ N ≤ 9) in a collection named `Pagoda`, standing on z = 0, centred on the origin.
  Each tier is smaller than the one below. Upturned eaves, a railing or balcony, and a finial on top.
- The seed changes decorative details only (proportions within ±10 %, ornament, colours). The same seed always gives
  the same result.
- Budgets: at most 300,000 triangles in total at N = 9; the whole build takes under 60 s.
- Adds a camera `TurntableCam` that orbits the pagoda once (360°) over frames 1–240 at 24 fps, always framing the whole
  building, and a basic light rig. It is the scene camera.
- By default, materials are plain Principled BSDF (no textures), so the core build stays fast and simple.
- `--glb` exports the `Pagoda` collection to glTF binary.

**Final stage, once everything above works:** add `--textured`. It gives the pagoda real surfaces: shader-node
materials (wood grain, roof tiles, lacquer, stone, weathering or grime, emissive lanterns) using procedural textures,
image textures you generate yourself, or both. glTF only carries image textures, so with `--textured --glb` bake the
procedural look into image textures for the export. The untextured default must keep working exactly as before.

Deliver `pagoda_gen.py`, and from it `pagoda5.blend`, `pagoda5.glb`, `turntable.mp4` (N = 5, rendered with EEVEE at
1280 × 720) and renders of N = 3, 5 and 7. From the final stage, deliver `pagoda5_textured.blend`,
`pagoda5_textured.glb` and `turntable_textured.mp4`. The grader will run your script with other values of N and seed. Write
`README.md` covering the options, what you verified and how.
