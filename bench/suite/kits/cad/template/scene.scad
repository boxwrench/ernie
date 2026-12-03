// Example scene: the bracket bolted to a base plate (millimetres, MIT).
// Two parts (plate + bracket) plus a bolt and a hex nut, as one assembly.
//   openscad template/scene.scad -o assembly.stl
//   python3 tools/turntable.py template/scene.scad
//   python3 tools/render.py template/scene.scad --imgsize 800x600 --out scene.png
//
// The plate is the XY plane, z = 0 at its bottom. The bracket sits on top at
// (bracket_x, bracket_y, plate_t). The bolt passes through the bracket's base
// hole into a nut trap in the plate.

use <bracket.scad>
include <../lib/kit.scad>

plate_l = 60;
plate_w = 40;
plate_t = 5;
bracket_x = 8;
bracket_y = 8;
bolt_d = 4.0;
nut_af = 7.5;    // M4 hex nut, across flats
nut_h = 3.2;

// bracket parameters (use <...> imports modules, not variables)
b_base_l = 40; b_base_w = 20; b_base_t = 5; b_up_t = 5; b_up_h = 30;
b_fillet_r = 3; b_hole_d = 4.4; b_base_hole = [28, 10]; b_up_hole = [10, 20];

// bracket base-hole position in plate coordinates
hole_x = bracket_x + b_base_hole[0];
hole_y = bracket_y + b_base_hole[1];

difference() {
    cube([plate_l, plate_w, plate_t]);
    translate([hole_x, hole_y, -1])
        cylinder(d = bolt_d, h = plate_t + 2, center = false);
    hex_trap(nut_af, nut_h, hole_x, hole_y, top = plate_t);
}

translate([bracket_x, bracket_y, plate_t])
    bracket(b_base_l, b_base_w, b_base_t, b_up_t, b_up_h, b_fillet_r, b_hole_d,
            b_base_hole, b_up_hole);

// bolt: head on top of the bracket, shaft through the plate
translate([hole_x, hole_y, plate_t + b_base_t - 1])
    cylinder(d = 7, h = 3, center = false, $fn = 24);
translate([hole_x, hole_y, plate_t - nut_h - 1])
    cylinder(d = bolt_d, h = b_base_t + nut_h + 2, center = false, $fn = 24);

// hex nut seated in the trap
translate([hole_x, hole_y, plate_t - nut_h])
    cylinder(d = nut_af / cos(30), h = nut_h, center = false, $fn = 6);
