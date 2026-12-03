// Printable five-tier pagoda, millimetres (MIT). Tiers stack and key together
// without glue. Matches the shape of tasks/t3_pagoda: separate printable parts,
// assembled height <= 120 mm, footprint <= 80 x 80 mm, no feature under 0.8 mm.
//   openscad template/pagoda.scad -o pagoda_assembly.stl
//   openscad -D 'part="tier"' -D 'tier_num=3' template/pagoda.scad -o tier3.stl
//   python3 tools/turntable.py template/pagoda.scad
//   .venv/bin/python tools/check.py pagoda_assembly.stl --parts 7

part = "assembly";   // "base", "tier", "finial", "assembly"
tier_num = 1;        // 1..tiers, used when part == "tier"
tiers = 5;

base_w = 76;
base_h = 6;
top_w = 30;          // body width of the top tier
body_h = 8;
roof_h = 10;         // steep enough that the roof prints without supports
eave = 5;            // roof overhang, each side
slab_t = 1.6;        // balcony slab
rail_h = 4;
rail_t = 1.2;
key_d = 8;
key_h = 3;
wall = 1.6;

include <../lib/kit.scad>

tier_h = slab_t + body_h + roof_h - 1.0;   // roof top; parts overlap to union

function tier_w(i) = (base_w - 2 * eave) - i * ((base_w - 2 * eave) - top_w) / (tiers - 1);

module railing(w) {
    r = w / 2 + eave - rail_t / 2;
    for (sx = [-1, 1]) {
        translate([sx * r, 0, slab_t + rail_h - rail_t / 2])
            cube([rail_t, w + 2 * eave, rail_t], center = true);
        translate([0, sx * r, slab_t + rail_h - rail_t / 2])
            cube([w + 2 * eave, rail_t, rail_t], center = true);
        for (sy = [-1, 1])
            translate([sx * r, sy * r, slab_t + rail_h / 2])
                cube([rail_t, rail_t, rail_h], center = true);
    }
}

module tier(i) {
    w = tier_w(i);
    wt = (i < tiers - 1) ? tier_w(i + 1) : 12;
    sw = w + 2 * eave;
    difference() {
        union() {
            translate([-sw / 2, -sw / 2, 0])
                cube([sw, sw, slab_t]);
            translate([0, 0, slab_t - 0.5 + body_h / 2])
                difference() {
                    cube([w, w, body_h], center = true);
                    cube([w - 2 * wall, w - 2 * wall, body_h + 2], center = true);
                }
            translate([0, 0, slab_t + body_h - 1.0])
                hull() {
                    cube([sw, sw, 0.2], center = true);
                    translate([0, 0, roof_h])
                        cube([wt, wt, 0.2], center = true);
                }
            for (sx = [-1, 1]) {
                translate([sx * (w / 2 + eave / 2), 0, slab_t + body_h - 0.6])
                    cube([eave, 1.2, 1.2], center = true);
                translate([0, sx * (w / 2 + eave / 2), slab_t + body_h - 0.6])
                    cube([1.2, eave, 1.2], center = true);
            }
            railing(w);
            translate([0, 0, slab_t + body_h + roof_h - 1.5])
                stack_key(key_d, key_h);
        }
        stack_socket(key_d + 0.4, key_h + 0.4);
    }
}

module base() {
    union() {
        translate([-base_w / 2, -base_w / 2, 0])
            cube([base_w, base_w, base_h]);
        translate([0, 0, base_h - 0.5])
            stack_key(key_d, key_h);
    }
}

module finial() {
    difference() {
        union() {
            cylinder(d = 10, h = 6, $fn = 24);
            translate([0, 0, 6])
                cylinder(d1 = 6, d2 = 2, h = 6, $fn = 24);
            translate([0, 0, 12])
                sphere(d = 3, $fn = 16);
        }
        stack_socket(key_d + 0.4, key_h + 0.4);
    }
}

if (part == "base") {
    base();
} else if (part == "finial") {
    finial();
} else if (part == "tier") {
    tier(tier_num - 1);
} else {
    base();
    for (i = [0 : tiers - 1])
        translate([0, 0, base_h + i * tier_h])
            tier(i);
    translate([0, 0, base_h + tiers * tier_h])
        finial();
}
