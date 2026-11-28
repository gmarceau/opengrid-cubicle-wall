// Print plate of openGrid Full connectors (opengrid-connector.3mf), laid out in a grid.
// Build: `task connectors` in the project folder (see ../Taskfile.yml) -> connector_plate_70.stl + .3mf
// Insert tool: print connector-insert-tool.3mf as is.
// Connectors are scaled by `scale_pct` (openGrid guide: try 99.5 if they are too tight).
count = 70;
cols = 10;
pitch_x = 9;    // connector footprint ~5 x 9.9 mm (measured), gaps >= 2 mm
pitch_y = 14;
scale_pct = 100;

module connector() {
    // centre the part on its footprint, sitting on z=0 (as in the source file)
    scale(scale_pct / 100) import("opengrid-connector.3mf");
}

for (i = [0 : count - 1])
    translate([(i % cols) * pitch_x, floor(i / cols) * pitch_y, 0]) connector();
