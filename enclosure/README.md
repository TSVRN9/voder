# Voder housing

A laser-cut console with printed keys and a wrist bar, plus a separate foot pedal for pitch. Everything is generated from OpenSCAD and driven by `params.scad`. Measure your sheet thickness and buttons, set them there, then:

```sh
make          # out/*.svg for the laser, out/*.stl for the printer
make check    # fails if any parts collide (keys pressed, pedal at both stops)
make views    # out/view_*.png
make plates   # out/plates.3mf: every printed part and copy, packed onto 2 PrusaSlicer beds
make guide    # out/guide.pdf: build guide with how each mechanism works
```

`params.scad` also has `assert`s that fail the build if a change breaks something: a key that bottoms out before it clicks, an overstressed flexure, or a panel bigger than the bed (`laser_bed`, `print_bed`). Open `assembly.scad` in OpenSCAD to see the click weights it calculates for your settings.

## Parts

**Laser, 3 mm (1/8") birch plywood** (`mat`, measure it): `base`, `cheek` ×2, `deck`, `lip`, `rail`, `pedal_base`. Panels are already grown by `kerf / 2`, so tabs fit their slots snugly.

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
- 3 mm steel rod, cut to 228 mm: silver steel, drill rod or stainless. Not filament or aluminium, which would bend.
- 10 kΩ linear (B) pot with a 6 mm D-shaft and an M7 bushing (`pot_shaft`, `pot_bush`)
- M4×25 bolt, M4 nyloc nut, 2 washers
- 12 × M3 bolts, 12 × M3 nuts and 12 washers (wide fender washers on cardboard). The bolts go up through the base into nuts held in the prints, so there are no threads in plastic. Console: M3×12. Pedal: 8 mm longer than its base board is thick.
- panel-mount 3.5 mm jack (6 mm hole)
- M3 standoffs for your boards, 4 rubber feet for the pedal, at least 5 mm tall so it stands on them and not on the bolt heads
- 3-core cable (~1.5 m), a 3-pin Dupont plug, 3 zip ties, wood glue

## Wiring

On a 4-leg 6×6 button, diagonal legs are always the switch. A 2-leg button is just the switch. The seats have a slot each side, so either kind drops in.

| what | Nano pin | other side |
|---|---|---|
| keys 0–9, left pinky → right pinky (band 0 = 50 Hz … band 9 = 7.5 kHz) | D2–D11 | GND |
| wrist bar (pressed = hiss) | D12 | GND |
| pedal pot wiper | A0 | pot ends to 3V3 and GND |
| DAC output | | 3.5 mm jack |

Wires run through the channel under each row of button seats and out the ends.

## Assembly

1. Glue the base, cheeks, lip and rail: tabs go into slots. Don't glue the deck; it lifts off.
2. Seat the buttons and solder their wires. Drop M3 nuts into the hex wells on top of the switch beds and centre block. Slide two nuts into the slots in the front of the wrist bar's post. Then bolt all of them down from under the base with M3×12s, a washer under each head.
3. Push the rod through one cheek. Thread the left keys onto it pinky → thumb, then the centre block, then the right keys thumb → pinky, with every boss facing right. Then push it out through the other cheek. A dab of glue outside each cheek holds the rod.
4. Mount the Nano and DAC on standoffs on the hole grid, with the USB port facing the open back. Put the jack in the rail.
5. **Pedal:** slide M3 nuts into the slots in the ends of both cheeks and bolt the cheeks to the pedal base from underneath. Slide the treadle's side axle into the right cheek, then put the M4 bolt and a washer through the left cheek into the nyloc nut dropped into the treadle. Tighten it until the pedal stays wherever you leave it. Push the pot's bushing through the right cheek's thin outer wall, with its nut in the slot and its shaft in the treadle's socket. Before tightening the nut, turn the pot's body so the pedal's swing sits mid-range on the pot. Zip-tie the cable through the two pairs of slots next to the pot on the pedal base and the pair in the rail.
6. **Calibrate the pedal:** run `PLATFORMIO_BUILD_FLAGS=-DPEDAL_CAL pio run` and watch the serial monitor while you rock the pedal stop to stop. Put the two readings into `pedalLow` / `pedalHigh` in `src/main.cpp`. Swap them if pitch goes the wrong way.

## Tuning

Print one `key_middle`, one `switch_bed` and the `center_block` first, and try them on a length of rod.

- A key should click well before it bottoms out. If it doesn't, check `btn_h`. If it's too heavy, lower `flex_t`; if it's mushy, raise it.
- A key that's loose or tight on the rod: the hole is `rod + 0.3`, in `key()` in `console.scad`.
- Wrist bar too easy or too hard to press: `wb_t` (leaf thickness) or `wb_gap` (free travel).
- Pedal swing: `axis_h` and `hinge_at` (the asserts keep it between 20° and 30°).
