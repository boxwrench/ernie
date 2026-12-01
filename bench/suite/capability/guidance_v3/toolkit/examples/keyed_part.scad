// Pattern: parameters at the top, one module per part, interfaces derived from shared values,
// clearance applied once, a `part` selector for export. Two stacking blocks with a square key.
//   openscad -o lower.stl -D 'part="lower"' keyed_part.scad
part = "assembly";            // "lower" | "upper" | "assembly"
size = 30; height = 12;       // block footprint and height (mm)
key = 8; key_h = 4;           // square key on top of the lower block
clr = 0.3;                    // printing clearance, applied to the socket only
$fn = 64;

module lower() {
  cube([size, size, height]);
  translate([(size - key) / 2, (size - key) / 2, height]) cube([key, key, key_h]);   // key
}
module upper() {
  difference() {
    cube([size, size, height]);
    s = key + 2 * clr;                                                           // socket = key + clearance
    translate([(size - s) / 2, (size - s) / 2, -0.01]) cube([s, s, key_h + clr + 0.01]);
  }
}
if (part == "lower") lower();
else if (part == "upper") upper();
else { lower(); translate([0, 0, height]) upper(); }   // assembled: upper sits on the lower block, key inside the socket
