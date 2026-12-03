// lib/kit.scad - small OpenSCAD helpers for the ERNIE cad kit (MIT).
// One unit is one millimetre. Pair with BOSL2 (include <BOSL2/std.scad>) for
// gears, threads, attachments and rounding; this file covers the boring holes,
// standoffs and stack keys that every mechanical part needs.

MM = 1;

// Through hole along Z at (x, y), long enough to subtract cleanly.
module thru_hole(d, x = 0, y = 0, h = 100) {
    translate([x, y, -h / 2])
        cylinder(d = d, h = h, center = false);
}

// Clearance hole along Z with a counterbore (for a socket head) cut from `top`.
module counterbore_hole(d, cb_d, cb_h, x = 0, y = 0, top = 0, h = 100) {
    thru_hole(d, x, y, h);
    translate([x, y, top - cb_h])
        cylinder(d = cb_d, h = cb_h + 1, center = false);
}

// Hex nut trap (across-flats `af`) cut down from `top`.
module hex_trap(af, h, x = 0, y = 0, top = 0) {
    translate([x, y, top - h])
        cylinder(d = af / cos(30), h = h + 1, center = false, $fn = 6);
}

// Hollow standoff: outer `od`, inner `id`, height `h`, base at z = 0.
module standoff(od, id, h, x = 0, y = 0) {
    difference() {
        translate([x, y, 0])
            cylinder(d = od, h = h, center = false);
        translate([x, y, -1])
            cylinder(d = id, h = h + 2, center = false);
    }
}

// Keyed stack: a tapered pin on the bottom of a part plus a matching socket on
// the next part, so printed tiers self-align without glue. `z` is the part base.
module stack_key(d, h, x = 0, y = 0, z = 0) {
    translate([x, y, z])
        cylinder(d1 = d, d2 = d * 0.8, h = h, center = false, $fn = 24);
}

module stack_socket(d, h, x = 0, y = 0, z = 0) {
    translate([x, y, z - 1])
        cylinder(d1 = d * 0.8, d2 = d, h = h + 1, center = false, $fn = 24);
}
