// Foot pedal: a treadle on a friction hinge turning a pot. The M4 bolt and
// nyloc nut on the left set how stiffly it holds where you leave it.
// Pedal frame: treadle X from 0 to tw, heel at Y = 0, pedal base top at Z = 0.
include <params.scad>

module d_shaft() intersection() {
  circle(d = pot_shaft[0] + 0.25);
  translate([-pot_shaft[0], -pot_shaft[0]]) square([pot_shaft[1] + 0.15 + pot_shaft[0] / 2, 2 * pot_shaft[0]]);
}

// Treadle with the hinge axis at the origin and its underside on Z = 0.
module treadle() {
  boss_end = tw + clr + cheek_t;
  nut_x = 6;
  difference() {
    union() {
      translate([0, -hinge_at, 0]) cube([tw, tl, tt]);
      intersection() {
        rotate([0, 90, 0]) cylinder(r = hub_r, h = tw);
        translate([0, -hub_r, -hub_r]) cube([tw, 2 * hub_r, hub_r + tt]);
      }
      translate([tw - 0.01, 0, 0]) rotate([0, 90, 0]) cylinder(d = boss_d, h = boss_end - tw + 0.01);
    }
    for (y = [-hinge_at + 15 : 12 : tl - hinge_at - 10]) translate([-1, y, tt - 1]) cube([tw + 2, 2, 2]);
    // M4 bolt, nyloc nut dropped in from below
    translate([-1, 0, 0]) rotate([0, 90, 0]) cylinder(d = m4_clear, h = nut_x + nyloc[1] + 10);
    translate([nut_x, 0, 0]) rotate([0, 90, 0]) cylinder(d = nyloc[0] / cos(30) + 0.3, h = nyloc[1] + 0.4, $fn = 6);
    translate([nut_x, -nyloc[0] / 2 - 0.15, -hub_r - 1]) cube([nyloc[1] + 0.4, nyloc[0] + 0.3, hub_r + 1]);
    // pot D-shaft, flat facing down
    translate([boss_end - socket_depth, 0, 0]) rotate([0, 90, 0]) linear_extrude(socket_depth + 1) d_shaft();
  }
}

module pedal_cheek_left() {
  x0 = -clr - cheek_t;
  difference() {
    translate([x0, hinge_at - cheek_len / 2, 0]) cube([cheek_t, cheek_len, axis_h + 13]);
    translate([x0 - 1, hinge_at, axis_h]) rotate([0, 90, 0]) cylinder(d = m4_clear, h = cheek_t + 2);
    for (dy = [-14, 14]) translate([x0 + cheek_t / 2, hinge_at + dy, 0]) nut_slot([0, sign(dy)]);
  }
}

// Bearing for the treadle's stub axle, then a slot for the pot nut, then a
// thin wall the pot bolts to.
module pedal_cheek_right() {
  x0 = tw + clr;
  difference() {
    translate([x0, hinge_at - cheek_len / 2, 0]) cube([cheek_t + pot_slot + pot_wall, cheek_len, axis_h + 13]);
    translate([x0 + cheek_t, hinge_at - cheek_len / 2 - 1, 6]) cube([pot_slot, cheek_len + 2, axis_h + 20]);
    translate([x0 - 1, hinge_at, axis_h]) rotate([0, 90, 0]) cylinder(d = boss_d + 0.4, h = cheek_t + 2);
    translate([x0 + cheek_t + pot_slot - 1, hinge_at, axis_h]) rotate([0, 90, 0]) cylinder(d = pot_bush[0] + 0.4, h = pot_wall + 2);
    for (dy = [-14, 14]) translate([x0 + cheek_t / 2, hinge_at + dy, 0]) nut_slot([0, sign(dy)]);
  }
}
