/*
openGrid cubicle hanger. An upside-down U that sits over the cubicle panel's top edge.
Its front leg drops down in front of the openGrid board and has openConnect slots
facing the board.

How it works
  - The board hangs flat against the panel. The front leg covers the top 2 rows of the
    board, and its slots engage openConnect SYMMETRIC snaps pushed into those cells.
  - The slots are reversed ("Down"): the closed end of each slot is at the bottom.
    The board's weight pulls the snap heads DOWN into the closed ends, so gravity locks
    the hanger instead of pulling it off.
  - Insert those snaps rotated 180 deg from normal: the pointed (chamfered) end of the
    head points DOWN.

Assembly
  1. With the board flat on a table, push symmetric snaps (pointed end toward the
     BOTTOM of the board) into the cells under each hanger.
  2. Put the hanger on so the heads go into the wide entry part of the slots, then slide
     the hanger toward the top of the board (~10.6 mm) until the nubs click.
  3. Lift the board and lower the hangers over the panel top.

Layer lines: print on its side (default "print" view) so the U profile lies in
the layer plane - layers never run across the bends.

Uses openconnect_lib.scad (extracted from mitufy's openConnect, CC-BY 4.0) and BOSL2.

Export: `task hanger` in the project folder (see ../Taskfile.yml) writes
cubicle_hanger_fit_test and cubicle_hanger_print (.stl + .3mf).
*/

include <openconnect_lib.scad>

/* [Fit] */
// Measured thickness of the cubicle panel top edge (3/4" = 19.05 mm). Measure with calipers if you can.
panel_thickness = 19.05;
// Extra room around the panel so it slides on easily (fabric compresses a little)
panel_clearance = 1.2;
// openGrid Full thickness
board_thickness = 6.8;
// Gap between the board front and the leg's slotted face
board_clearance = 0.3;
// Board top edge sits this far below the panel top. Must be > 10.6 (slot travel) so the board clears the bridge while the hanger slides on.
board_top_gap = 12;

/* [Size] */
// Width in openGrid cells (28 mm each)
width_grids = 2;
// Rows of slots on the front leg
slot_rows = 2;
front_leg_thickness = 6;
bridge_thickness = 5;
back_leg_thickness = 4;
// How far the back leg reaches down the neighbour's side of the panel
back_leg_length = 30;
// Extra leg below the last slot row
front_leg_extra = 3;

/* [Output] */
// "print": on its side, ready to slice. "hung": as installed (for preview). "fit_test": thin slice of the U without slots, to check the panel fit fast.
view = "print"; //[print, hung, fit_test]
fit_test_width = 8;
slot_lock = "All"; //["All", "Staggered", "Corners", "None"]

/* [Hidden] */
$fa = 1;
$fs = 0.4;

slot_cfg = ocslot_cfg();
slot_depth = struct_val(slot_cfg, "total_height");

W = width_grids * OG_TILE_SIZE;
face_y = -(board_thickness + board_clearance);  // slotted face of the front leg (faces +Y = toward the board)
front_y = face_y - front_leg_thickness;           // outer face of the front leg
inner_back_y = panel_thickness + panel_clearance; // inner face of the back leg
back_y = inner_back_y + back_leg_thickness;
slot_top_z = -board_top_gap;
slot_bot_z = slot_top_z - slot_rows * OG_TILE_SIZE;
front_bot_z = slot_bot_z - front_leg_extra;

assert(front_leg_thickness - slot_depth >= 2.5, "front leg too thin behind the slots");
assert(board_top_gap > OCSLOT_MOVE_DISTANCE + OCSLOT_ONRAMP_CLEARANCE, "board_top_gap must exceed the slot travel");

// Side profile in the Y-Z plane. Y: + toward the neighbour, Z: up. Panel top at Z=0, panel front face at Y=0.
module profile_2d() {
  // Outer rounding must stay below half the thinnest member, or round2d erases it.
  r_out = min(1.5, back_leg_thickness / 2 - 0.2, bridge_thickness / 2 - 0.2);
  r_in = 1.5;
  round2d(or=r_out, ir=r_in) {
    // bridge
    translate([front_y, 0]) square([back_y - front_y, bridge_thickness]);
    // front leg
    translate([front_y, front_bot_z]) square([front_leg_thickness, bridge_thickness - front_bot_z]);
    // back leg
    translate([inner_back_y, -back_leg_length]) square([back_leg_thickness, back_leg_length + bridge_thickness]);
  }
}

module body(width) {
  // extrude along X, centered
  rotate([90, 0, 90]) linear_extrude(width, center=true) profile_2d();
}

module slots() {
  // Slot grid local frame: X = across, Y = up the wall, Z = out of the slot face.
  // yrot(180)*xrot(-90) maps local Z -> world +Y (toward the board) and local Y -> world +Z (up).
  translate([0, face_y, (slot_top_z + slot_bot_z) / 2])
    yrot(180) xrot(-90)
      openconnect_slot_grid(
        slot_cfg=slot_cfg, slot_type="slot",
        horizontal_grids=width_grids, vertical_grids=slot_rows,
        slot_slide_direction="Down",
        slot_lock_distribution=slot_lock, slot_lock_side="Left",
        excess_thickness=0.01, anchor=TOP
      );
}

module hanger() {
  difference() {
    body(W);
    slots();
  }
}

if (view == "hung") {
  hanger();
  // reference geometry (preview only)
  %color("tan") translate([-W, 0, -200]) cube([2 * W, panel_thickness, 200]);
  %color("dimgray") translate([-W, -board_thickness, -board_top_gap - 4 * OG_TILE_SIZE]) cube([2 * W, board_thickness, 4 * OG_TILE_SIZE]);
}
else if (view == "fit_test")
  translate([0, 0, fit_test_width / 2]) yrot(90) body(fit_test_width);
else
  // On its side: the U profile lies flat on the bed, the slots face sideways.
  translate([0, 0, W / 2]) yrot(90) hanger();
