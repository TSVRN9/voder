// Everything in place, for checking fit. `pressed` shows every key and the
// wrist bar held down; `pedal` is the treadle angle (toe-up positive).
// `step` builds it up as in instructions.pdf: that step's parts in colour,
// pulled out along the way they go in, with a black arrow; earlier parts pale.
include <panels.scad>
include <pedal.scad>

pressed = false;
section = false;  // console: through a middle-finger key; pedal (show="pedal"): through the hinge
pedal = -toe_down;
deck = true;
step = 0;         // 0 = finished; 1-7 console, 8-11 pedal
show = "all";     // all, console, pedal
feet_h = 6;
CARD = "#d4a467"; PETG = "#3f8fd6"; KEY = "#f0c43c"; STEEL = "#8f9aa6"; BTN = "#3a3a3a"; PCB = "#2f9d62";

// a section keeps each part's own colour on its cut face
module cut_box() if (show == "pedal") translate([-60, hinge_at, -10]) cube([300, tl, 100]);
  else translate([key_x(2) + kw / 2, -10, -20]) cube([W, D + 20, 100]);
// Part of step n. In step n it is moved by `dir`, with an arrow from where it
// is to `at`, the point on it that lands first.
module part(n, col, dir = [0, 0, 0], at) if (step == 0 || n <= step) {
  now = step == n;
  c = step == 0 || now ? col : "#e2e2e2";
  translate(now ? dir : [0, 0, 0]) {
    if (section) color(c) intersection() { children(); cut_box(); }
    else color(c) children();
  }
  if (now && !is_undef(at) && norm(dir) > 0) arrow(at + dir * 0.85, at + dir * 0.12);
}
module arrow(from, to) color("black") {
  v = to - from;
  l = norm(v);
  translate(from) rotate([0, acos(v[2] / l), atan2(v[1], v[0])]) {
    cylinder(d = 1.6, h = l - 7, $fn = 12);
    translate([0, 0, l - 7]) cylinder(d1 = 6, d2 = 0, h = 7, $fn = 24);
  }
}

echo(str("key: clicks at ", round(key_click * 100) / 100, " of ", nub_travel, " mm, ~",
         round(key_tip_click_g), " g at the tip; flexure stress ", round(key_stress), " MPa"));
echo(str("key rod: ", round(rod_pull), " N pull and ", round(rod_stress), " MPa on a 2 kg jab"));
echo(str("wrist bar: clicks at ~", round(wb_click_g), " g; leaf stress ", round(wb_stress), " MPa"));
echo(str("pedal swing ", round(heel_down + toe_down), " deg; console ", W + 2 * mat, " x ", D,
         " mm; under the deck at the back ", round(deck_under(D)), " mm"));

module tactile(z) translate([-btn / 2, -btn / 2, z]) {
  cube([btn, btn, 3.5]);
  translate([btn / 2, btn / 2, 0]) cylinder(d = 3.5, h = btn_h);
}
// pointing up from z = 0 (the board's underside), head and fender washer below
module m3_bolt(len) {
  translate([0, 0, -1]) cylinder(d = 9, h = 1);
  translate([0, 0, -4]) cylinder(d = 5.5, h = 3);
  cylinder(d = 3, h = len - 1);
}
module m3_nut() cylinder(d = m3_nut[0] / cos(30), h = m3_nut[1], $fn = 6);

lift = [0, 0, 45];  // step 4: the prints come down onto the base
module prints() {
  for (b = [0, 1]) translate([bank_x[b], 0, 0]) switch_bed();
  center_block();
  translate([bank_x[0], wrist_y, 0]) wrist_bar();
}
module buttons() {
  for (i = [0:9]) translate([key_x(i) + kw / 2, rod_y - d_nub, bed_h - pocket]) tactile(0);
  translate([bank_x[0] + bank_w / 2, wrist_y + wb_u_btn, wb_arm - pocket]) tactile(0);
}
module well_nuts() for (p = concat([for (b = [0, 1], h = bed_holes()) [bank_x[b] + h[0], h[1]]], center_holes()))
  translate([p[0], p[1], nut_floor]) m3_nut();
module slot_nuts() for (p = wrist_holes()) translate([bank_x[0] + p[0], wrist_y + p[1], nut_floor]) m3_nut();

// a 5 x 7 cm perfboard on four standoffs in the grid, the Nano in headers on it, USB to the back
pcb = [70, 50, 1.6];
so_h = 10;
so_x = 12 + round((W / 2 - 12) / grid - 3) * grid;
so_y = rod_y + 20 + grid;
function standoffs() = [for (i = [0, 1], j = [0, 1]) [so_x + i * 6 * grid, so_y + j * 4 * grid]];
module board() translate([so_x + 3 * grid - pcb[0] / 2, so_y + 2 * grid - pcb[1] / 2, so_h]) {
  color(PCB) cube(pcb);
  translate([pcb[0] / 2 - 9, 2.5, pcb[2]]) {
    for (x = [0, 15.5]) color(BTN) cube([2.5, 45, 8.5]);
    translate([0, 0, 8.5]) color("teal") cube([18, 45, 1.6]);
    translate([5, 45 - 5, 10.1]) color(STEEL) cube([8, 6, 3]);
  }
}

module console() {
  if (step == 3) {
    // on the bench: buttons into the prints before they are bolted down
    color("#e2e2e2") prints();
    part(3, BTN, [0, 0, 25], [key_x(2) + kw / 2, rod_y - d_nub, bed_h - pocket]) buttons();
  } else {
    part(1, CARD) translate([0, 0, -mat]) linear_extrude(mat) base_2d();
    part(1, CARD, [0, 0, 45], [W / 2, lip_y0, 0])
      translate([0, lip_y0 + mat, 0]) rotate([90, 0, 0]) linear_extrude(mat) lip_2d();
    part(1, CARD, [0, 0, 45], [W / 2, rail_y0, 0])
      translate([0, rail_y0 + mat, 0]) rotate([90, 0, 0]) linear_extrude(mat) rail_2d();
    for (s = [-1, 1]) part(2, CARD, [s * 50, 0, 0], [s < 0 ? 0 : W, D / 2, 15])
      translate([s < 0 ? -mat : W, 0, 0]) rotate([90, 0, 90]) linear_extrude(mat) cheek_2d();
    if (deck) part(7, CARD, [0, 0, 60], [W / 2, (deck_y + D) / 2, deck_under((deck_y + D) / 2)])
      translate([0, deck_y, deck_z0]) rotate([slope, 0, 0]) linear_extrude(mat) deck_2d();
    part(5, STEEL, [-0.6 * rod_len, 0, 0], [-mat, rod_y, rod_z + 14])
      translate([-mat - 0.5, rod_y, rod_z]) rotate([0, 90, 0]) cylinder(d = rod, h = rod_len);
    for (s = [-1, 1]) part(5, STEEL, [s * 25, 0, 0])
      translate([s < 0 ? -mat - 0.5 : W + mat, rod_y, rod_z]) rotate([0, 90, 0])
        difference() { cylinder(d = 7, h = 0.5); cylinder(d = 3.2, h = 2, center = true); }
    part(6, STEEL, [0, 0, 35], [so_x, so_y, so_h])
      for (p = standoffs()) translate([p[0], p[1], 0]) cylinder(d = 5.5 / cos(30), h = so_h, $fn = 6);
    part(6, STEEL, [0, 0, -30]) for (p = standoffs()) translate([p[0], p[1], -mat]) m3_bolt(mat + 6);
    part(6, PCB, [0, 0, 70], [so_x + 3 * grid, so_y + 2 * grid, so_h]) board();
    part(6, BTN, [0, -35, 0], [W / 2 + 62, rail_y0, 25]) {
      translate([W / 2 + 62 - 5, rail_y0 - 12, 6]) cube([10, 12, 10]);
      translate([W / 2 + 62, rail_y0 - 0.01, 11]) rotate([-90, 0, 0]) {
        cylinder(d = 6, h = mat + 4);
        translate([0, 0, mat]) cylinder(d = 9, h = 2, $fn = 6);
      }
    }
    part(5, KEY) keys(pressed ? key_angle * 0.95 : 0);
    part(4, PETG, lift, [mid_x + mid_w / 2, rod_y - 40, 0]) prints();
    color(step > 4 ? "#e2e2e2" : BTN) translate(step == 4 ? lift : [0, 0, 0])
      if (step >= 3 || step == 0) buttons();
    part(4, BTN, lift + [0, 0, 30]) well_nuts();
    part(4, BTN, lift + [0, -30, 0]) slot_nuts();
    part(4, STEEL, [0, 0, -30], [bank_x[0] + bed_holes()[0][0], bed_holes()[0][1], -mat - 4])
      for (p = bolt_holes()) translate([p[0], p[1], -mat]) m3_bolt(m3_len);
  }
}

module pedal_unit() {
  for (k = [0, 1]) part(8, CARD, [0, 0, -k * 40], k ? [tw / 2, -10, -2 * mat] : undef)
    translate([0, 0, -mat * (k + 1)]) linear_extrude(mat) pedal_base_2d();
  part(9, PETG, [0, 0, 40], [tw + clr + cheek_t / 2, hinge_at, 0]) { pedal_cheek_left(); pedal_cheek_right(); }
  for (p = pedal_holes()) part(9, STEEL, [0, sign(p[1] - hinge_at) * 30, 40])
    translate([p[0], p[1], nut_floor]) m3_nut();
  part(9, STEEL, [0, 0, -30], [-clr - cheek_t / 2, hinge_at - 14, -pb_t - 4])
    for (p = pedal_holes()) translate([p[0], p[1], -pb_t]) m3_bolt(pb_t + 10);
  part(9, BTN, [0, 0, -30])
    for (p = concat([for (x = [pb_x[0] + 10, pb_x[1] - 10], y = [0, tl]) [x, y]],
                    [for (x = [-clr - cheek_t / 2, tw + clr + cheek_t / 2]) [x, hinge_at]]))
      translate([p[0], p[1], -pb_t - feet_h]) cylinder(d = 10, h = feet_h);
  t_dir = [-30, 0, 55];
  part(10, PETG, t_dir, [tw + 10, hinge_at, axis_h])
    translate([0, hinge_at, axis_h]) rotate([pedal, 0, 0]) treadle();
  part(10, BTN, t_dir + [0, 0, -35])
    translate([6, hinge_at, axis_h]) rotate([0, 90, 0]) cylinder(d = nyloc[0] / cos(30), h = nyloc[1], $fn = 6);
  part(10, STEEL, [-40, 0, 0], [-clr - cheek_t, hinge_at, axis_h])
    translate([-clr - cheek_t, hinge_at, axis_h]) rotate([0, -90, 0]) {
      cylinder(d = 9, h = 1);                       // washer
      translate([0, 0, 1]) cylinder(d = 7, h = 4, $fn = 6); // bolt head
      translate([0, 0, -cheek_t - clr - 12]) cylinder(d = 4, h = cheek_t + clr + 12); // shank
    }
  part(11, BTN, [45, 0, 0], [pot_x, hinge_at, axis_h + 12])
    translate([pot_x, hinge_at, axis_h]) rotate([0, 90, 0]) {
      cylinder(d = 16, h = 9);                      // body
      translate([0, 0, -pot_wall - pot_slot + 0.5]) cylinder(d = pot_bush[0], h = pot_wall + pot_slot - 0.5); // bushing
      translate([0, 0, -pot_shaft[2]]) cylinder(d = pot_shaft[0], h = pot_shaft[2]); // shaft
      for (a = [-30, 0, 30]) rotate(a) translate([-1.5, 8, 4]) cube([3, 8, 0.6]); // lugs
    }
  part(11, BTN, [0, 0, 40]) translate([pot_x - pot_slot + 0.5, hinge_at, axis_h]) rotate([0, 90, 0])
    cylinder(d = 11, h = 2, $fn = 6); // pot nut, dropped into its slot
}

if (section) {
  if (show == "pedal") pedal_unit(); else console();
} else {
  if (show != "pedal") console();
  if (show == "pedal") pedal_unit();
  if (show == "all") translate([W + 80, 0, pb_t + feet_h - mat - skirt]) pedal_unit();
}
