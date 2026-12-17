// Printed console parts, modelled where they sit in the console.
include <params.scad>

// Seat for a 6x6 button, origin at the seat centre on the surface it is cut
// into. The wire channel under it runs along X for `len` either way.
module button_seat(len) {
  translate([-(btn + 0.3 + fit) / 2, -(btn + 0.3 + fit) / 2, -pocket]) cube([btn + 0.3 + fit, btn + 0.3 + fit, pocket + 1]);
  // a slot each side, so 4-leg and 2-leg (middle of the side) buttons both drop in
  for (sx = [-1, 1])
    translate([sx * btn_legs[0] / 2 - (1.4 + fit) / 2, -btn_legs[1] / 2 - 0.8, -pocket - floor_t - 1])
      cube([1.4 + fit, btn_legs[1] + 1.6, floor_t + 1.1]); // legs have a kink in them
  translate([-len, -4.5, -pocket - floor_t - 30]) cube([2 * len, 9, 30]);
}

// One key lever, pivot at the origin, tip toward -Y, X from 0 to pitch.
// The thin arm under it presses the button and soaks up the overtravel.
module key(L) {
  root = d_nub - flex_len;
  zb = key_z0 - flex_gap - flex_t;
  difference() {
    union() {
      rotate([90, 0, 90]) linear_extrude(kw) {
        offset(r = 1.5) offset(delta = -1.5) hull() {
          translate([0, rod_z]) circle(r = kh / 2);
          translate([-L, key_z0]) square([L, kh]);
        }
        translate([-root, zb]) square([3, key_z0 - zb + 0.01]);
        translate([-d_nub - 1.5, zb]) square([d_nub + 1.5 - root, flex_t]);
        hull() {
          translate([-d_nub, btn_top + 1.2]) circle(r = 1.2);
          translate([-d_nub - 1.2, zb]) square([2.4, 0.01]);
        }
      }
      // boss on the +X face spaces the keys along the rod
      translate([kw - 0.01, 0, rod_z]) rotate([0, 90, 0]) cylinder(r = kh / 2 + 0.5, h = pitch - 0.3 - kw + 0.01);
    }
    translate([-1, 0, rod_z]) rotate([0, 90, 0]) cylinder(d = rod_hole, h = pitch + 2);
  }
}

// One per hand, X from the bank's left edge.
module switch_bed() {
  difference() {
    union() {
      translate([0, bed_y[0], 0]) cube([bank_w, bed_y[1] - bed_y[0], bed_h]);
      translate([0, rod_y - d_stop - 1.5, 0]) cube([bank_w, 3, stop_top]);
    }
    for (i = [0:4]) translate([i * pitch + kw / 2, rod_y - d_nub, bed_h]) button_seat(2 * bank_w);
    for (p = bed_holes()) translate([p[0], p[1], 0]) nut_well(bed_h);
  }
}
function bed_holes() = [for (x = [8, bank_w - 8]) [x, rod_y - 17]];

// Holds the rod between the hands.
module center_block() {
  difference() {
    translate([mid_x, rod_y - 15, 0]) cube([mid_w, 30, rod_z + 6]);
    translate([mid_x - 1, rod_y, rod_z]) rotate([0, 90, 0]) cylinder(d = rod_hole, h = mid_w + 2);
    for (p = center_holes()) translate([p[0], p[1], 0]) nut_well(rod_z + 6);
  }
}
// either side of the rod, which runs through the block
function center_holes() = [[mid_x + mid_w / 2, rod_y - 9.5], [mid_x + mid_w / 2, rod_y + 9.5]];

// Wrist bar: a pad on two thin leaves that flex straight down onto a button.
// X along the bar, Y from its front face.
module wrist_bar() {
  difference() {
    rotate([90, 0, 90]) linear_extrude(bank_w) {
      square([wb_post, wb_top]);
      square([wb_depth, wb_arm]);
      translate([wb_post + wb_leaf, wb_lo]) square([wb_pad, wb_top + wb_rise - wb_lo]);
      translate([wb_post - 0.01, wb_top - wb_t]) square([wb_leaf + 0.02, wb_t]);
      translate([wb_post - 0.01, wb_lo]) square([wb_leaf + 0.02, wb_t]);
      translate([wb_u_btn - 1.5, wb_lo - wb_nub]) square([3, wb_nub + 0.01]);
      // hard stops either side of the button
      for (u = [wb_post + wb_leaf, wb_depth - 3])
        translate([u, wb_arm - 0.01]) square([3, wb_lo - wb_stop - wb_arm + 0.01]);
    }
    translate([bank_w / 2, wb_u_btn, wb_arm]) button_seat(bank_w);
    for (p = wrist_holes()) translate([p[0], p[1], 0]) nut_slot([0, -1]); // nuts slide in from the front
  }
}
function wrist_holes() = [for (x = [10, bank_w - 10]) [x, wb_post / 2]];

// All ten keys on the rod, tilted `a` degrees (pressed is positive).
module keys(a = 0) for (i = [0:9])
  translate([key_x(i), rod_y, rod_z]) rotate([a, 0, 0]) translate([0, 0, -rod_z]) key(key_l(i));
