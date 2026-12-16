// Everything in place, for checking fit. `pressed` shows every key and the
// wrist bar held down; `pedal` is the treadle angle (toe-up positive).
// `step` builds it up as in the assembly guide, new parts in orange.
include <panels.scad>
include <pedal.scad>

pressed = false;
section = false;  // console: through a middle-finger key; pedal (show="pedal"): through the hinge
pedal = -toe_down;
deck = true;
step = 0;         // 0 = finished; 1-4 console, 5-7 pedal
show = "all";     // all, console, pedal

// a section keeps each part's own colour on its cut face
module cut_box() if (show == "pedal") translate([-60, hinge_at, -10]) cube([300, tl, 100]);
  else translate([key_x(2) + kw / 2, -10, -20]) cube([W, D + 20, 100]);
module part(n, col) if (step == 0 || n <= step) {
  c = step == n ? "orange" : col;
  if (section) color(c) intersection() { children(); color(c) cut_box(); }
  else color(c) children();
}

echo(str("key: clicks at ", round(key_click * 100) / 100, " of ", nub_travel, " mm, ~",
         round(key_tip_click_g), " g at the tip; flexure stress ", round(key_stress), " MPa"));
echo(str("key rod: ", round(rod_pull), " N pull and ", round(rod_stress), " MPa on a 2 kg jab"));
echo(str("wrist bar: clicks at ~", round(wb_click_g), " g; leaf stress ", round(wb_stress), " MPa"));
echo(str("pedal swing ", round(heel_down + toe_down), " deg; console ", W + 2 * mat, " x ", D,
         " mm; under the deck at the back ", round(deck_under(D)), " mm"));

module tactile(z) color("dimgray") translate([-btn / 2, -btn / 2, z]) {
  cube([btn, btn, 3.5]);
  translate([btn / 2, btn / 2, 0]) cylinder(d = 3.5, h = btn_h);
}

module console() {
  part(1, "burlywood") {
    translate([0, 0, -mat]) linear_extrude(mat) base_2d();
    for (x = [-mat, W]) translate([x, 0, 0]) rotate([90, 0, 90]) linear_extrude(mat) cheek_2d();
    translate([0, lip_y0 + mat, 0]) rotate([90, 0, 0]) linear_extrude(mat) lip_2d();
    translate([0, rail_y0 + mat, 0]) rotate([90, 0, 0]) linear_extrude(mat) rail_2d();
  }
  if (deck) part(4, "burlywood") translate([0, deck_y, deck_z0]) rotate([slope, 0, 0]) linear_extrude(mat) deck_2d();
  part(3, "silver") translate([-mat, rod_y, rod_z]) rotate([0, 90, 0]) cylinder(d = rod, h = W + 2 * mat);
  part(3, "ivory") keys(pressed ? key_angle * 0.95 : 0);
  part(2, "dimgray") {
    for (i = [0:9]) translate([key_x(i) + kw / 2, rod_y - d_nub, bed_h - pocket]) tactile(0);
    translate([bank_x[0] + bank_w / 2, wrist_y + wb_u_btn, wb_arm - pocket]) tactile(0);
  }
  part(2, "steelblue") {
    for (b = [0, 1]) translate([bank_x[b], 0, 0]) switch_bed();
    center_block();
  }
  part(2, "seagreen") translate([bank_x[0], wrist_y, 0]) wrist_bar();
}

module pedal_unit() {
  part(5, "burlywood") translate([0, 0, -mat]) linear_extrude(mat) pedal_base_2d();
  part(5, "steelblue") { pedal_cheek_left(); pedal_cheek_right(); }
  part(6, "seagreen") translate([0, hinge_at, axis_h]) rotate([pedal, 0, 0]) treadle();
  part(6, "silver") translate([-clr - cheek_t, hinge_at, axis_h]) rotate([0, -90, 0]) {
    cylinder(d = 9, h = 1);                       // washer
    translate([0, 0, 1]) cylinder(d = 7, h = 4, $fn = 6); // bolt head
    translate([0, 0, -cheek_t - clr - 12]) cylinder(d = 4, h = cheek_t + clr + 12); // shank
  }
  part(6, "dimgray") translate([6, hinge_at, axis_h]) rotate([0, 90, 0])
    cylinder(d = nyloc[0] / cos(30), h = nyloc[1], $fn = 6); // nyloc in the hub
  part(7, "dimgray") translate([pot_x, hinge_at, axis_h]) rotate([0, 90, 0]) {
    cylinder(d = 16, h = 9);                      // body
    translate([0, 0, -pot_wall - pot_slot + 0.5]) cylinder(d = pot_bush[0], h = pot_wall + pot_slot - 0.5); // bushing
    translate([0, 0, -pot_slot + 0.5]) cylinder(d = 11, h = 2, $fn = 6); // nut
    translate([0, 0, -pot_shaft[2]]) cylinder(d = pot_shaft[0], h = pot_shaft[2]); // shaft
  }
}

if (section) {
  if (show == "pedal") pedal_unit(); else console();
} else {
  if (show != "pedal") console();
  if (show == "pedal") pedal_unit();
  if (show == "all") translate([W + 80, 0, -skirt]) pedal_unit();
}
