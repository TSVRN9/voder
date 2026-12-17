# Voder housing

A laser-cut cardboard console with printed keys and a wrist bar, plus a separate foot pedal for pitch. Everything is generated from OpenSCAD and driven by `params.scad`. Measure your cardboard and buttons, set them there, then:

```sh
make          # out/*.svg for the laser, out/*.stl for the printer
make check    # fails if any parts collide (keys pressed, pedal at both stops)
make views    # out/view_*.png
make sheets   # out/sheet*.svg: every cardboard panel packed onto laser-bed sheets, 0.01 mm cut lines
make plates   # out/plates.3mf: every printed part and copy, packed onto 2 PrusaSlicer beds
make guide    # out/guide.pdf: how each mechanism works
make instructions  # out/instructions.pdf: picture-book assembly, every part, screw and wire
```

`params.scad` also has `assert`s that fail the build if a change breaks something: a key that bottoms out before it clicks, an overstressed flexure, or a panel bigger than the bed (`laser_bed`, `print_bed`). Open `assembly.scad` in OpenSCAD to see the click weights it calculates for your settings.

## Parts

**Laser, single-wall corrugated cardboard, ~4 mm** (`mat`, measure it): `base`, `cheek` ×2, `deck`, `lip`, `rail`, `pedal_base` ×2 (glued together, flutes crossed). Panels are already grown by `kerf / 2`, so tabs fit their slots snugly. Put every sheet in with its flutes running left–right: `make sheets` turns each panel so its flutes run the stiff way (across the base and deck, up–down in the walls, crossed between the pedal base layers). Use low power with air assist, and stay with the laser: cardboard catches fire.

**Print, PETG, 0.2 mm layers.** Every STL is exported in its print orientation.

| part | qty | notes |
|---|---|---|
| `key_pinky`, `key_ring`, `key_middle`, `key_index`, `key_thumb` | 2 each | lying on its side |
| `switch_bed` | 2 | |
| `center_block` | 1 | |
| `wrist_bar` | 1 | stands on end; the 0.8 mm leaves need thin-wall printing (Arachne, the default in Prusa/Orca/Cura) |
| `treadle` | 1 | face down; support only under the side axle |
| `pedal_cheek_left`, `pedal_cheek_right` | 1 each | |

**Hardware**
- 11 × 6×6 tactile buttons (10 keys + wrist bar). Set `btn_h` to their height.
- 1/8" (3.175 mm) steel rod, cut to `rod_len` (231 mm): silver steel, drill rod or stainless. Not filament or aluminium, which would bend. Two M3 washers glued over the rod holes outside the cheeks, since cardboard alone wears oval.
- 10 kΩ linear (B) pot with a 6 mm knurled shaft and an M7 bushing (`pot_shaft`, `pot_bush`)
- M4×25 bolt, M4 nyloc nut, 1 washer
- 12 M3 nuts and 16 M3 fender washers (one under every bolt head on cardboard). The bolts go up through the cardboard into nuts held in the prints, so there are no threads in plastic. Console: 8 × M3×14 (`m3_len`). Pedal: 4 × M3×18.
- panel-mount 3.5 mm jack (6 mm hole)
- 4 M3×10 standoffs, 4 M3×10 and 4 M3×6 screws for the perfboard; 6 rubber feet for the pedal, at least 5 mm tall so it stands on them and not on the bolt heads
- Arduino Nano 33 BLE in female headers on a 5×7 cm perfboard, with the output filter: 1 kΩ, 10 kΩ, 47 kΩ, 1.5 kΩ, 10 nF, 1 nF, 10 µF
- 3-core cable (~1.5 m), a 3-pin Dupont plug and header, 3 zip ties, PVA or hot glue

## Wiring

On a 4-leg 6×6 button, diagonal legs are always the switch. A 2-leg button is just the switch. The seats have a slot each side, so either kind drops in.

| what | Nano pin | other side |
|---|---|---|
| keys 0–9, left pinky → right pinky (band 0 = 50 Hz … band 9 = 7.5 kHz) | D2–D11 | GND |
| wrist bar (pressed = hiss) | D12 | GND |
| pedal pot wiper | A1 | pot ends to 3V3 and GND |
| audio (PWM) | D13 | 1 kΩ, 10 nF to GND, 10 kΩ, 1 nF to GND, 10 µF, 47 kΩ / 1.5 kΩ divider, to the jack tip and ring |

The filter values are the ones `native/main.cpp` simulates. A0 is the demo button in `src/main.cpp`, so the pot is on A1, and the firmware doesn't read the pot yet.

Wires run through the channel under each row of button seats and out the ends.

## Assembly

`make instructions` writes the step-by-step picture book: parts, the hardware at 1:1, then eleven steps from gluing the shell to wiring the pedal, with the button and Nano wiring drawn out. In short: glue the shell (the deck stays loose); seat and wire the buttons in the prints; bolt the prints down; thread the keys onto the rod; mount the perfboard and jack; drop the deck on; then glue the two pedal base layers, bolt on the pedal cheeks, fit the treadle and its M4 friction bolt, then put a small blob of hot glue in the treadle's socket through the pot hole and push the pot in at once. Once it sets, and before tightening the pot nut, turn the pot's body so the pedal's swing sits mid-range on the pot.

## Tuning

Print one `key_middle`, one `switch_bed` and the `center_block` first, and try them on a length of rod.

- A key should click well before it bottoms out. If it doesn't, check `btn_h`. If it's too heavy, lower `flex_t`; if it's mushy, raise it.
- A key that's loose or tight on the rod: the hole is `rod + 0.3`, in `key()` in `console.scad`.
- Wrist bar too easy or too hard to press: `wb_t` (leaf thickness) or `wb_gap` (free travel).
- Pedal swing: `axis_h` and `hinge_at` (the asserts keep it between 20° and 30°).
