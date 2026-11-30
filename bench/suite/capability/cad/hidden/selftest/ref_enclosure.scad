board_length = 60; board_width = 40; component_height = 12; part = "assembly";
wall = 2; clr = 0.3; sh = 5; $fn = 48;
L = board_length; W = board_width; H = component_height;
top = sh + 1.6 + H + clr;
module base() {
  difference() {
    translate([-clr - wall, -clr - wall, -wall]) cube([L + 2 * (clr + wall), W + 2 * (clr + wall), top + wall]);
    translate([-clr, -clr, 0]) cube([L + 2 * clr, W + 2 * clr, top + 1]);
    translate([-clr - wall - 1, W / 2 - 6.25, sh + 3.2 - 3.5]) cube([wall + 2, 12.5, 7]);
  }
  for (x = [3.5, L - 3.5], y = [3.5, W - 3.5]) translate([x, y, 0]) difference() { cylinder(d = 6, h = sh); cylinder(d = 4, h = sh + 1); }
}
module lid() { translate([-clr - wall, -clr - wall, top]) cube([L + 2 * (clr + wall), W + 2 * (clr + wall), wall]); }
if (part == "base") base(); else if (part == "lid") translate([0, 0, -top]) lid(); else { base(); lid(); }
