// Every size in mm. Console axes: X left -> right, Y front (player) -> back,
// Z up, base plate top at Z = 0. Measure your stock and buttons, change them
// here, and everything else follows.
$fn = 48;

// ---- stock and machines
mat = 4;                 // corrugated cardboard thickness: measure it (single-wall is 3-4.5)
kerf = 0.2;              // laser kerf: panels are grown by kerf/2; cardboard crushes, so err tight
pb_t = 2 * mat;          // pedal base: two layers glued with their flutes crossed
m3_len = mat + 10;       // console M3 bolts: board + fender washer + nut in the print; pedal adds pb_t - mat
laser_bed = [495, 279];
print_bed = [220, 220];
rod = 3.175;             // key pivot rod, 1/8": steel (silver steel, drill rod or stainless)
fit = 0.2;               // FDM holes print undersize (worse lying sideways): added to every printed hole and slot
rod_hole = rod + 0.3 + fit; // the rod must slide through all of them
m3_clear = 3.2 + fit;         // M3 bolts up through the base into steel nuts
m3_nut = [5.5, 2.4];     // across flats, thickness
nut_floor = 4;           // plastic under each nut

// ---- 6x6 tactile buttons
btn = 6;
btn_h = 5;               // body + stem height: measure (4.3, 5, 7 are common)
btn_travel = 0.25;
btn_force = 1.6;         // N (160 gf)
btn_legs = [6.5, 4.5];   // leg spacing, X by Y
pocket = 2;              // how deep the body sits in its seat
floor_t = 1.5;           // plastic between the seat and the wire channel under it
margin = 0.3;            // travel past the click before the hard stop

// ---- PETG
E = 2000;                // Young's modulus, N/mm^2
stress_max = 25;         // allowed flexure stress, N/mm^2 (PETG yields near 50)

// ---- keys
pitch = 19;
kw = 17;
kh = 8;
key_len = 75;                 // shortest key, pivot to tip
reach = [12, 6, 0, 6, 22];    // extra length, left hand pinky..thumb; right hand mirrors
finger = ["pinky", "ring", "middle", "index", "thumb"];
d_nub = 30;                   // pivot to button
d_stop = 60;                  // pivot to bottom-out ridge: far out, so a hard press lands on it, not the rod
flex_len = 16;                // flexure arm that presses the button
flex_t = 1.25;                // thicker = heavier keys
flex_gap = 1.6;
nub_h = 1.5;
nub_travel = 1.25;            // travel at the button when a key bottoms out
bed_h = 10;                   // switch bed top

// ---- wrist bar (parallelogram flexure, left wrist)
wb_post = 8;
wb_leaf = 40;
wb_pad = 20;
wb_t = 0.8;              // leaf thickness: thicker = heavier press
wb_gap = 1.5;            // free travel before the button
wb_arm = 6;              // floor plate holding the button
wb_lo = 12;              // lower leaf / pad bottom
wb_top = 24;             // upper leaf top
wb_rise = 3;             // pad stands above the leaves

// ---- console shell
mid_w = 30;              // between the hands
clr = 0.5;
skirt = 5;               // cheeks reach below the base to clear screw heads
lip_in = 3;              // front lip and rear rail inset from the cheek edges
lip_h = 20;
rail_h = 20;
slope = 10;              // deck tilt
behind = 95;             // room behind the pivot rod for the Nano and DAC
jack_d = 6.2;            // 3.5 mm jack panel hole
grid = 10.16;            // standoff grid, 0.4 in so perfboard holes line up

// ---- foot pedal
tw = 90;                 // treadle width
tl = 215;                // treadle length
tt = 8;
hinge_at = tl / 3;       // from the heel
axis_h = 21;             // hinge axis above the pedal base
hub_r = 9;
boss_d = 12;             // treadle stub axle on the pot side
cheek_t = 8;
cheek_len = 40;
m4_clear = 4.3 + fit;
nyloc = [7.2, 5];        // M4 nyloc: across flats, thickness
pot_shaft = [6, 15];     // knurled split shaft: diameter, length from mounting face
pot_bush = [7, 7];       // threaded bushing: diameter, length
pot_wall = 3;
socket_depth = 14;

// ================= derived
bank_w = 5 * pitch;
mid_x = clr + bank_w + clr;
bank_x = [clr, mid_x + mid_w + clr];
W = bank_x[1] + bank_w + clr;               // inner width
rod_len = W + 2 * mat + 1;                  // through both cheeks and a washer glued outside each
L_max = key_len + max(reach);
function key_x(i) = bank_x[floor(i / 5)] + (i % 5) * pitch;
function key_finger(i) = i < 5 ? i : 9 - i;
function key_l(i) = key_len + reach[key_finger(i)];

btn_top = bed_h - pocket + btn_h;
key_z0 = btn_top + nub_h + flex_t + flex_gap; // key underside at rest
rod_z = key_z0 + kh / 2;
key_top = key_z0 + kh;
stop_top = key_z0 - nub_travel * d_stop / d_nub;
key_angle = nub_travel / d_nub * 180 / PI;    // full press, degrees

lip_y0 = lip_in;
wrist_y = lip_y0 + mat + 1;
wb_depth = wb_post + wb_leaf + wb_pad;
rod_y = wrist_y + wb_depth + 3 + L_max;
deck_y = rod_y - 45;
D = rod_y + behind;                          // depth
rail_y0 = D - lip_in - mat;
deck_z0 = key_top + 1.5;                     // deck underside at its front edge
function deck_under(y) = deck_z0 + (y - deck_y) * tan(slope);
deck_len = (D - deck_y) / cos(slope);
cheek_top = deck_under(D) + mat;
bed_y = [rod_y - d_stop - 4, rod_y - 12];   // reaches back past the seats for its bolts

wb_btn_top = wb_arm - pocket + btn_h;
wb_nub = wb_lo - (wb_btn_top + wb_gap);
wb_stop = wb_gap + btn_travel + margin;
wb_u_btn = wb_post + wb_leaf + wb_pad / 2;

base_tabs_y = [[25, 55], [D / 2 - 15, D / 2 + 15], [D - 55, D - 25]];
lip_tabs_x = [[W / 4 - 15, W / 4 + 15], [3 * W / 4 - 15, 3 * W / 4 + 15]];
rail_tabs_x = [[15, 45], [W - 45, W - 15]];
side_tab_z = [5, 15];
deck_tabs_s = [[15, 35], [deck_len - 35, deck_len - 15]];

pot_slot = pot_bush[1] - pot_wall + 0.5;     // room for the pot nut
pot_x = tw + clr + cheek_t + pot_slot + pot_wall; // pot mounting face
heel_down = asin(axis_h / hinge_at);
toe_down = asin(axis_h / (tl - hinge_at));

// ================= physics
// cantilever k = E w t^3 / 4L^3, stress = 6 F L / (w t^2)
k_key = E * kw * pow(flex_t, 3) / (4 * pow(flex_len, 3));
key_click = btn_travel + btn_force / k_key;            // nub travel at the click
key_stress = 6 * k_key * (nub_travel - btn_travel) * flex_len / (kw * flex_t * flex_t);
key_tip_click_g = btn_force * d_nub / key_len / 9.81 * 1000;
// a 2 kg jab on the longest key, bottomed out, levers it over the stop ridge and
// pulls up on the rod mid-span between its supports: stress = M / (pi d^3 / 32)
rod_pull = 20 * (L_max / d_stop - 1);
rod_stress = rod_pull * (bank_w + 2 * clr) / 4 / (PI * pow(rod, 3) / 32);
// two fixed-guided leaves: k = 2 E w t^3 / L^3, stress = 3 E t d / L^2
k_wb = 2 * E * bank_w * pow(wb_t, 3) / pow(wb_leaf, 3);
wb_click_g = (k_wb * (wb_gap + btn_travel) + btn_force) / 9.81 * 1000;
wb_stress = 3 * E * wb_t * wb_stop / (wb_leaf * wb_leaf);

// M3 nut dropped into a hex well from the top surface at height `top`.
module nut_well(top) {
  translate([0, 0, -1]) cylinder(d = m3_clear, h = top + 2);
  translate([0, 0, nut_floor]) cylinder(d = m3_nut[0] / cos(30) + 0.4, h = top, $fn = 6);
}
// M3 nut slid in sideways through a slot opening toward `dir` ([x, y]).
module nut_slot(dir) {
  translate([0, 0, -1]) cylinder(d = m3_clear, h = nut_floor + m3_nut[1] + 5);
  hull() for (t = [0, 30]) translate([dir[0] * t, dir[1] * t, nut_floor])
    rotate(atan2(dir[1], dir[0])) cylinder(d = m3_nut[0] / cos(30) + 0.4, h = m3_nut[1] + 0.3, $fn = 6);
}

function fits(size, bed) = (size[0] <= bed[0] && size[1] <= bed[1]) ||
                           (size[0] <= bed[1] && size[1] <= bed[0]);

assert(key_click < nub_travel - margin, str("keys bottom out before they click (", key_click, " mm): thinner flex_t or more nub_travel"));
assert(key_stress < stress_max, str("key flexure overstressed: ", key_stress));
assert(d_nub - flex_len > kh / 2 + 3, "flexure root runs into the pivot");
assert(stop_top > bed_h + 1, "stop ridge lower than the switch bed");
assert(d_stop < key_len - 5, "stop ridge must sit under every key");
assert(rod_stress < 200, str("a hard press bends the key rod (", round(rod_stress), " MPa): move d_stop out or use a thicker rod"));
assert(wb_nub > 0.5, str("wrist nub too short (", wb_nub, "): raise wb_lo"));
assert(wb_lo - wb_arm > wb_stop + 1, "wrist lower leaf hits the floor plate");
assert(wb_stress < stress_max, str("wrist leaves overstressed: ", wb_stress));
assert(pot_shaft[1] - pot_wall - pot_slot >= 5, "pot shaft too short to reach the treadle socket");
assert(pot_shaft[1] - pot_wall - pot_slot <= socket_depth, "pot shaft bottoms out in the socket: cut it or deepen socket_depth");
assert(heel_down + toe_down > 20 && heel_down + toe_down < 30, str("pedal swing ", heel_down + toe_down, " deg"));
assert(axis_h - hub_r > 3, "treadle hub drags on the pedal base");
for (p = [[W + 2 * mat, D], [D, cheek_top + mat + skirt], [W + 2 * mat, deck_len]])
  assert(fits(p, laser_bed), str("panel ", p, " is bigger than the laser bed"));
for (p = [[L_max + kh, kh * 3], [bank_w, bed_y[1] - bed_y[0]], [wb_depth, wb_top + wb_rise],
          [tl, tw + clr + cheek_t]])
  assert(fits(p, print_bed), str("print ", p, " is bigger than the print bed"));
