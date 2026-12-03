# Starter kits: lessons from ERNIE runs

## Blender, pretty pagoda (2026-12-02, low effort, Blender kit, rich brief, 90 min cap)
66 min. Best Blender pagoda so far: curved upturned eaves with cover tiles, railings and lanterns on five tiers, a stone
stair cut into the hill, pines, layered ridges for aerial perspective, sunset gradient sky. Built its own 665-line
`build.py` (did not copy the template's flat floating roofs).

| # | Evidence | Pattern | Fix |
|---|---|---|---|
| 1 | Black void triangles at the hill base in the still and orbit | Ground mesh/terrain edge left open; no check catches holes in the frame | render tool: warn on large pure-black regions in a frame |
| 2 | "Orbit" barely moves over 5 s | Camera move too small to read; no motion check for renders | `render.py --estimate` could report camera travel (degrees/metres) |
| 3 | Sun disc is a flat orange plate; mist compositor pass greyed the sky (abandoned) | Fought exposure/glare for several renders, all judged by eye | add an exposure/histogram readout to the render tool |
| 4 | Walls cream, not the red lacquer the brief asked for | Colour drift unnoticed | same histogram/colour readout |
| 5 | Good self-critique in README (stair buried then fixed; sun behind camera) | Honest reporting | keep |
