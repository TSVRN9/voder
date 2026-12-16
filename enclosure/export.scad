// One part per run, laid out for the printer or laser: see Makefile.
include <panels.scad>
include <pedal.scad>

part = "";

// keys lie on their side, wrist bar stands on its end, treadle face down
if (part == "base") cut() base_2d();
else if (part == "cheek") cut() cheek_2d();
else if (part == "deck") cut() deck_2d();
else if (part == "lip") cut() lip_2d();
else if (part == "rail") cut() rail_2d();
else if (part == "pedal_base") cut() pedal_base_2d();
else if (part == "switch_bed") switch_bed();
else if (part == "center_block") center_block();
else if (part == "wrist_bar") rotate([-90, 0, 0]) rotate([0, 0, -90]) wrist_bar();
else if (part == "treadle") rotate([180, 0, 0]) treadle();
else if (part == "pedal_cheek_left") pedal_cheek_left();
else if (part == "pedal_cheek_right") pedal_cheek_right();
else for (f = [0:4]) if (part == str("key_", finger[f])) rotate([0, -90, 0]) key(key_len + reach[f]);
