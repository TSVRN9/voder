// Laser-cut cardboard panels, flat. Tabs glue into slots; the deck lifts off.
include <console.scad>

function range(t) = t[1] - t[0];

// x across, y front to back
module base_2d() {
  difference() {
    union() {
      square([W, D]);
      for (t = base_tabs_y) translate([-mat, t[0]]) square([W + 2 * mat, range(t)]);
    }
    for (t = lip_tabs_x) translate([t[0], lip_y0]) square([range(t), mat]);
    for (t = rail_tabs_x) translate([t[0], rail_y0]) square([range(t), mat]);
    for (p = base_holes()) translate(p) circle(d = m3_clear);
  }
}
function bolt_holes() = concat(
  [for (b = [0, 1], h = bed_holes()) [bank_x[b] + h[0], h[1]]],
  center_holes(),
  [for (p = wrist_holes()) [bank_x[0] + p[0], wrist_y + p[1]]]);
// plus the standoff grid for the Nano and DAC boards
function base_holes() = concat(bolt_holes(),
  [for (x = [12 : grid : W - 12], y = [rod_y + 20 : grid : rail_y0 - 8]) [x, y]]);

// y front to back, z up; one each side
module cheek_2d() {
  difference() {
    polygon([[0, -mat - skirt], [D, -mat - skirt], [D, cheek_top],
             [deck_y, deck_z0 + mat], [0, deck_z0 + mat]]);
    for (t = base_tabs_y) translate([t[0], -mat]) square([range(t), mat]);
    for (y = [lip_y0, rail_y0]) translate([y, side_tab_z[0]]) square([mat, range(side_tab_z)]);
    translate([rod_y, rod_z]) circle(d = rod + 0.2);
    // open notches the deck tabs drop into
    for (s = deck_tabs_s) translate([deck_y, deck_z0]) rotate(slope) translate([s[0], 0]) square([range(s), mat + 5]);
  }
}

// x across, s up the slope from the front edge
module deck_2d() {
  square([W, deck_len]);
  for (t = deck_tabs_s) translate([-mat, t[0]]) square([W + 2 * mat, range(t)]);
}

// x across, z up
module upright_2d(h, tabs) {
  square([W, h]);
  for (t = tabs) translate([t[0], -mat]) square([range(t), mat]);
  translate([-mat, side_tab_z[0]]) square([W + 2 * mat, range(side_tab_z)]);
}
module lip_2d() upright_2d(lip_h, lip_tabs_x);
module rail_2d() {
  difference() {
    upright_2d(rail_h, rail_tabs_x);
    translate([W / 2 - 40, 5]) square([80, rail_h]); // USB and pedal cables
    translate([W / 2 + 62, 11]) circle(d = jack_d);
    for (z = [7, 14]) translate([W / 2 - 52, z]) square([4, 2], center = true); // pedal cable tie
  }
}

// pedal frame: treadle X from 0 to tw, heel at Y = 0
pb_x = [-clr - cheek_t - 12, pot_x + 25];
module pedal_base_2d() {
  difference() {
    translate([pb_x[0], -10]) square([range(pb_x), tl + 20]);
    for (p = pedal_holes()) translate(p) circle(d = m3_clear);
    for (y = [hinge_at + 30, hinge_at + 60], dx = [-4, 4])
      translate([pot_x + dx, y]) square([2, 4], center = true); // cable ties
  }
}
function pedal_holes() = [for (x = [-clr - cheek_t / 2, tw + clr + cheek_t / 2], dy = [-14, 14]) [x, hinge_at + dy]];

// laser outlines: kerf eats kerf/2 from every edge
module cut() offset(delta = kerf / 2) children();
