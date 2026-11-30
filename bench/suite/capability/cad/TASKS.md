# CAD

Engine: **OpenSCAD** (CSG, code-first, which suits an LLM). Optional second engine: **CadQuery** (B-rep, exact fillets,
STEP export). **SolidCraft** gets added when the owner shares the project link. Every task asks for the source *and*
exported meshes, so the grader never has to trust the source.

Grader: `hidden/check_cad.py` (needs `trimesh`, `numpy`, `manifold3d` or `rtree`). It checks watertightness, bounding box,
volume against an analytic reference, probe rays for holes and cut-outs, and a support-free overhang estimate.

| Arm | Task | Pass means |
|---|---|---|
| `cad_t1_bracket` | `tasks/t1_bracket.md`: an L-bracket from a dimensioned spec | manifold; bbox and volume within tolerance; both holes and the fillet present |
| `cad_t2_enclosure` | `tasks/t2_enclosure.md`: a two-part enclosure for a given board, fully parametric | parts clear the board envelope; USB-C cut-out aligned; walls ≥ 1.9 mm; still valid when the grader changes the board size |
| `cad_t3_pagoda` | `tasks/t3_pagoda.md`: a printable, stackable five-tier pagoda | per part: manifold, fits the build plate, support-free; assembled height ≤ 120 mm; judged on look |

What separates models here: holding the coordinate frame in its head, honouring clearances, and whether it measures its
own STL (bbox, manifold) or only looks at renders.
