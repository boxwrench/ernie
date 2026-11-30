Build this scene in Blender 5.2 with a Python script run headless (`blender -b -P build.py`), save it as `scene.blend`
and render `render.png`. Units are metres, Z up. Names are exact.

- `Ground`: a plane 20 × 20 centred at the origin, material `Stone` (Principled BSDF, base colour (0.30, 0.30, 0.32),
  roughness 0.9).
- `Plinth`: a box 4 × 4 × 1 standing on the ground (centre (0, 0, 0.5)), with a Bevel modifier of width 0.05 and
  3 segments. Material `Stone`.
- Four pillars `Pillar_NE`, `Pillar_NW`, `Pillar_SE`, `Pillar_SW`: cylinders of radius 0.3 and height 3, 32 sides,
  standing on the plinth at (±1.5, ±1.5). NE is (+x, +y). Material `Lacquer`: base colour (0.55, 0.05, 0.04),
  roughness 0.35, metallic 0.
- `Roof`: a four-sided pyramid with base 6.4 × 6.4 (edges parallel to X and Y), 1.5 tall, its base resting on top of
  the pillars. Material `Lacquer`.
- `Sun`: a sun light, strength 3.0, angle 2°, pointing down and towards −X, −Y at 45° elevation.
- `Cam`: a camera at (9, −9, 5) with a 50 mm lens, aimed exactly at (0, 0, 2.5). It is the scene camera.
- World background colour (0.05, 0.07, 0.12), strength 1.
- Render: Cycles, 64 samples, 1280 × 720 at 100 %, saved to `render.png`.

Verify by re-opening `scene.blend` in a fresh headless Blender and checking the values against this list. Write
`README.md` with what you checked and the results.
