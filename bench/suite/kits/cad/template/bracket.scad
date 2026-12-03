// L-bracket, millimetres. Origin at the outside corner: X along the base leg,
// Z up, Y across the width. Named parameters at the top (matches tasks/t1_bracket).
//   openscad template/bracket.scad -o bracket.stl
//   python3 tools/turntable.py template/bracket.scad
//   .venv/bin/python tools/check.py bracket.stl --expect 40x20x30 --expect-volume 6386.6
//
// Base leg: 40 (X) x 20 (Y) x 5 (Z).  Upright: 5 (X) x 20 (Y) x 30 (Z), flush
// with the base at x = 0.  Concave fillet radius 3 along Y at the inside corner.
// Two M4 clearance holes, dia 4.4, through each leg.

base_l    = 40;      // base leg length (X)
base_w    = 20;      // width (Y)
base_t    = 5;       // base thickness (Z)
up_t      = 5;       // upright thickness (X)
up_h      = 30;      // upright height (Z)
fillet_r  = 3;       // concave fillet radius at the inside corner
hole_d    = 4.4;     // M4 clearance hole diameter
base_hole = [28, 10]; // base hole centre (x, y), axis along Z
up_hole   = [10, 20]; // upright hole centre (y, z), axis along X

$fa = 1;
$fs = 0.4;

// Material added at the inside corner: the square [0,r]x[0,r] minus the quarter
// disc of radius r centred at (r, r), so the arc is tangent to both legs.
module fillet_wedge(r, w) {
    difference() {
        cube([r, w, r]);
        translate([r, w / 2, r])
            rotate([90, 0, 0])
                cylinder(r = r, h = w + 2, center = true);
    }
}

module bracket(base_l = 40, base_w = 20, base_t = 5, up_t = 5, up_h = 30,
               fillet_r = 3, hole_d = 4.4, base_hole = [28, 10],
               up_hole = [10, 20]) {
    difference() {
        union() {
            translate([base_l / 2, base_w / 2, base_t / 2])
                cube([base_l, base_w, base_t], center = true);
            translate([up_t / 2, base_w / 2, up_h / 2])
                cube([up_t, base_w, up_h], center = true);
            translate([up_t, 0, base_t])
                fillet_wedge(fillet_r, base_w);
        }
        translate([base_hole[0], base_hole[1], -1])
            cylinder(d = hole_d, h = base_t + 2, center = false);
        translate([-1, up_hole[0], up_hole[1]])
            rotate([0, 90, 0])
                cylinder(d = hole_d, h = up_t + 2, center = false);
    }
}

bracket(base_l, base_w, base_t, up_t, up_h, fillet_r, hole_d, base_hole, up_hole);
