// Fit test for the openGrid Full tile connectors: one row per scale, a few connectors each.
// The tab at the start of each row has the scale in % on it. Test one row at a time straight
// off the bed (the connectors themselves aren't marked), then copy the size that fits into
// `scale_pct` in connector_plate.scad and run `task connectors`.
// Build: `task connector_scale_test` -> connector_scale_test.stl + .3mf
scales = [99.5, 99, 98.5, 98, 97.5, 97];
per_row = 4;
pitch_x = 9;    // connector is 5 x 9.92 x 2.2 mm
pitch_y = 14;
tab = [14, 9, 0.8];  // label tab, raised text on top
text_h = 0.6;

module connector(s) {
    scale(s / 100) import("opengrid-connector-single.stl");
}

for (r = [0 : len(scales) - 1]) translate([0, r * pitch_y, 0]) {
    // label tab, left of the row
    translate([-tab.x - 4, -tab.y / 2, 0]) {
        cube(tab);
        translate([tab.x / 2, tab.y / 2, tab.z])
            linear_extrude(text_h)
                text(str(scales[r]), size = 4.5, font = "Liberation Sans:style=Bold",
                     halign = "center", valign = "center");
    }
    for (i = [0 : per_row - 1]) translate([i * pitch_x, 0, 0]) connector(scales[r]);
}
