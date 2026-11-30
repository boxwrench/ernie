Model this part in OpenSCAD and export it.

An L-bracket, units in millimetres, origin at the outside corner, X along the base leg, Z up, Y across the width:
- Base leg: 40 long (X) × 20 wide (Y) × 5 thick (Z).
- Upright leg: 5 thick (X) × 20 wide (Y) × 30 tall (Z), flush with the base at x = 0.
- Inside corner: a concave fillet of radius 3 along Y, where the legs meet.
- Two M4 clearance holes, Ø4.4, through each leg:
  - base hole axis along Z at (x = 28, y = 10);
  - upright hole axis along X at (y = 10, z = 20).
- All other edges sharp.

Deliver `bracket.scad` (named parameters at the top) and `bracket.stl`. Verify the exported STL yourself (dimensions,
watertight, the holes go through) and write `README.md`: what you checked, how, and the measured values.
