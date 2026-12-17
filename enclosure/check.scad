// Collision check: each `pair` must render empty. Run `make check`.
include <panels.scad>
include <pedal.scad>

pair = 0;
press = key_angle * 0.95;   // just short of touching the stop

module cheeks() for (x = [-mat, W]) translate([x, 0, 0]) rotate([90, 0, 90]) linear_extrude(mat) cheek_2d();
module deck() translate([0, deck_y, deck_z0]) rotate([slope, 0, 0]) linear_extrude(mat) deck_2d();
module beds() for (b = [0, 1]) translate([bank_x[b], 0, 0]) switch_bed();
module wrist() translate([bank_x[0], wrist_y, 0]) wrist_bar();
module treadle_at(a) translate([0, hinge_at, axis_h]) rotate([a, 0, 0]) treadle();
module pedal_cheeks() { pedal_cheek_left(); pedal_cheek_right(); }
module pedal_base() translate([0, 0, -pb_t]) linear_extrude(pb_t) pedal_base_2d();

if (pair == 0) intersection() { keys(0); beds(); }
if (pair == 1) intersection() { keys(press); beds(); }
if (pair == 2) intersection() { keys(press); union() { center_block(); cheeks(); wrist(); } }
if (pair == 3) intersection() { keys(0); deck(); }
if (pair == 4) for (i = [0:8]) intersection() {   // neighbouring keys
  translate([key_x(i), rod_y, 0]) key(key_l(i));
  translate([key_x(i + 1), rod_y, 0]) key(key_l(i + 1));
}
if (pair == 5) intersection() { union() { beds(); center_block(); wrist(); } cheeks(); }
if (pair == 6) intersection() { treadle_at(-toe_down * 0.98); union() { pedal_cheeks(); pedal_base(); } }
if (pair == 7) intersection() { treadle_at(heel_down * 0.98); union() { pedal_cheeks(); pedal_base(); } }
