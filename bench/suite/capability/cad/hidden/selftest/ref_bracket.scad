$fn = 96; r = 3; d = 4.4;
difference() {
  union() {
    cube([40, 20, 5]); cube([5, 20, 30]);
    translate([5, 0, 5]) difference() { cube([r, 20, r]); translate([r, -1, r]) rotate([-90, 0, 0]) cylinder(r = r, h = 22); }
  }
  translate([28, 10, -1]) cylinder(d = d, h = 7);
  translate([-1, 10, 20]) rotate([0, 90, 0]) cylinder(d = d, h = 7);
}
