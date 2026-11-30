Design a 3D-printable enclosure for a small board, in OpenSCAD, fully parametric.

The board (mm): 60 × 40 × 1.6 PCB. Four M3 mounting holes, 3.5 from each edge. Components rise up to 12 above the board
top. A USB-C receptacle sits on the left short edge (x = 0), centred at y = 20 and z = 3.2 above the board's bottom face.
Its opening is 9.0 × 3.4, and the plug overmould needs 12.5 × 7.0 of clearance outside the wall.

Requirements:
- Two parts: `base.stl` and `lid.stl`. They join with screws (M3 into heat-set inserts, 4.0 holes) or with snap fits.
  Your choice; say which and why.
- Walls and floor 2.0 thick, 0.3 clearance around the board and its component envelope.
- The board sits on standoffs in the base. Put the board origin (its bottom-left corner) at (0, 0, standoff height) in
  the base's coordinates, and put a line `standoff_height: <mm>` in `README.md`.
- USB-C opening through the wall, aligned with the receptacle, sized for the overmould.
- Both parts print without supports in the orientation you export them in.
- Parametric: `board_length`, `board_width` and `component_height` are top-level variables, and a top-level
  `part = "assembly";` selects `"base"`, `"lid"` or `"assembly"` (so `openscad -D 'part="lid"'` exports the lid). When they change, the design must still
  meet every rule above. The grader will re-render your source with different values.

Deliver `enclosure.scad`, `base.stl`, `lid.stl` (in print orientation), `assembly.stl` (both parts assembled, board
removed), renders of the assembly, and `README.md` with your checks and how you verified the fit.
