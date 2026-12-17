# Build guide: `make guide` writes out/guide.pdf.
# Renders come from the scad files and numbers from their echoes, so the guide
# follows params.scad.
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from shots import render_all, scad_values

OUT = "out/guide"
os.makedirs(OUT, exist_ok=True)

# cut views of the nut pockets
NUTS = f"{OUT}/nuts.scad"
open(NUTS, "w").write("""include <../../console.scad>
color("steelblue") intersection() { center_block(); translate([mid_x + mid_w / 2, 0, -1]) cube([50, 400, 50]); }
""")

FRONT, BACK, LEFT, RIGHT = "55,0,25", "55,0,200", "60,0,300", "60,0,60"
PRINTS = ["key_pinky", "key_ring", "key_middle", "key_index", "key_thumb", "switch_bed",
          "center_block", "wrist_bar", "treadle", "pedal_cheek_left", "pedal_cheek_right"]
LASER = ["base", "cheek", "deck", "lip", "rail", "pedal_base"]
CON, PED, SEC = '"console"', '"pedal"', "true"
# name: (file, camera, size, defines). A 3-number camera is a view angle fitted
# to the part; a 7-number one is an exact camera.
SHOTS = {
    "hero": ("assembly.scad", FRONT, (1800, 1000), {}),
    "inside": ("assembly.scad", BACK, (1400, 1000), {"deck": "false", "show": CON}),
    "section": ("assembly.scad", "47,95,28,90,0,270,250", (1800, 700), {"section": SEC}),
    "key_rest": ("assembly.scad", "47,140,20,90,0,270,170", (1200, 700), {"section": SEC}),
    "key_pressed": ("assembly.scad", "47,140,20,90,0,270,170", (1200, 700),
                    {"section": SEC, "pressed": "true"}),
    "bed_top": ("export.scad", "55,0,25", (900, 600), {"part": '"switch_bed"'}),
    "bed_under": ("export.scad", "125,0,25", (900, 600), {"part": '"switch_bed"'}),
    "wrist_section": ("assembly.scad", "47,40,10,90,0,270,190", (1200, 700), {"section": SEC}),
    "wrist_profile": ("export.scad", "0,0,0", (1000, 600),
                      {"part": '"wrist_bar"', "--projection": "o"}),
    "pedal_axis": ("assembly.scad", "55,72,24,90,0,0,190", (1600, 600), {"section": SEC, "show": PED}),
    "pedal_left": ("assembly.scad", LEFT, (1200, 900), {"show": PED}),
    "pedal_right": ("assembly.scad", RIGHT, (1200, 900), {"show": PED}),
    "nuts": (NUTS, "60,0,300", (800, 700), {}),
    **{p: ("export.scad", "55,0,25", (700, 500), {"part": f'"{p}"'}) for p in PRINTS},
    **{p: ("export.scad", "0,0,0", (900, 600), {"part": f'"{p}"', "--projection": "o"})
       for p in LASER},
}


img = render_all(OUT, SHOTS)
v = scad_values(OUT, "rod_len", "mat", "W", "D", "key_click", "nub_travel", "key_tip_click_g", "wb_click_g",
                "wb_gap", "wb_t", "wb_stop", "heel_down", "toe_down", "rod", "flex_t",
                "key_angle", "deck_under(D)", "pot_slot", "rod_pull", "rod_stress", "m3_len", "pb_t")
console_w = round(v["W"] + 2 * v["mat"])
console_d = round(v["D"])
swing = round(v["heel_down"] + v["toe_down"])

ss = getSampleStyleSheet()
H1, H2, H3, P = ss["Title"], ss["Heading2"], ss["Heading3"], ss["BodyText"]
SMALL = ss["BodyText"].clone("small", fontSize=8, leading=10, alignment=1)
TD = ss["BodyText"].clone("td", fontSize=9, leading=11)
CAP = ss["BodyText"].clone("cap", fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
PAGE_W, PAGE_H = landscape(letter)
M = 0.5 * inch
FULL_W = PAGE_W - 2 * M
BODY_H = PAGE_H - 2 * M


def pic(name, width, height=None):
    iw, ih = ImageReader(img[name]).getSize()
    h = width * ih / iw
    if height and h > height:
        width, h = height * iw / ih, height
    return Image(img[name], width, h)


def table(rows, widths, header=True):
    rows = [[Paragraph(f"<b>{c}</b>" if header and i == 0 else c, TD) for c in r]
            for i, r in enumerate(rows)]
    t = Table(rows, colWidths=widths)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("FONTSIZE", (0, 0), (-1, -1), 9)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def side(left, right, split=0.58):
    """Two columns: usually pictures on the left, text on the right."""
    t = Table([[left, right]], colWidths=[FULL_W * split, FULL_W * (1 - split)])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def bullets(lines):
    return [Paragraph(f"• {l}", P) for l in lines]


def grid(names, cols, cell_w, labels):
    cells = [[pic(n, cell_w - 6, 1.6 * inch), Paragraph(labels[n], SMALL)] for n in names]
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    rows[-1] += [""] * (cols - len(rows[-1]))
    t = Table(rows, colWidths=[cell_w] * cols)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return t


story = [
    Paragraph("Voder housing: build guide", H1),
    pic("hero", FULL_W, 4.4 * inch),
    Paragraph(f"A {console_w} × {console_d} mm console with ten finger keys and a wrist bar, "
              f"plus a foot pedal for pitch. The shell is laser-cut corrugated cardboard; every "
              f"moving part is printed.", P),
    Paragraph("Contents: materials and tools · parts · how each mechanism works (keys, switch "
              "beds, wrist bar, pedal, shell and fasteners) · tuning. The step-by-step build is "
              "in instructions.pdf.", P),
    PageBreak(),

    # ---------------- materials
    Paragraph("Materials and tools", H2),
    table([["", "use", "notes"],
           ["Sheet", f"{v['mat']:g} mm single-wall corrugated cardboard",
            "Flat, unprinted box board, not crushed or creased. Measure it and set mat in "
            "params.scad: single-wall is 3–4.5 mm. make sheets lays the panels out on three "
            "laser-bed-sized sheets, each turned so its flutes run the stiff way when every "
            "sheet goes in with its flutes left–right."],
           ["Filament", "PETG",
            "PLA is too brittle for the key arms and wrist bar leaves, which flex every press. "
            "0.2 mm layers, 3–4 walls, 25–30% infill."],
           ["Glue", "PVA (white glue) or hot glue", "for the tab-and-slot shell, the two pedal "
            "base layers and the rod washers; masking tape to hold the shell while PVA sets"],
           ["Tools", "", "soldering iron, 2.5 mm hex key or screwdriver for the M3s, 7 mm "
            "spanner for the M4 nyloc, pliers or a rotary tool to cut the rod, tweezers for "
            "nuts, multimeter (handy for the wiring)"]],
          [0.9 * inch, 2.2 * inch, FULL_W - 3.1 * inch]),
    Spacer(1, 10),
    Paragraph("Hardware", H3),
    table([["qty", "part", "note"],
           ["11", "6×6 tactile button", "10 keys + wrist bar; set btn_h to their height"],
           ["1", f"{v['rod']:g} mm steel rod, {v['rod_len']:g} mm", "silver steel, drill rod or stainless; not filament or aluminium"],
           ["1", "10 kΩ linear (B) pot", "6 mm D-shaft, M7 bushing, with its nut"],
           ["1 + 1 + 1", "M4×25 bolt, M4 nyloc nut, washer", "pedal friction hinge"],
           ["8 + 4", f"M3×{v['m3_len']:g} and M3×{v['pb_t'] + 10:g} bolts", "console; pedal"],
           ["12 + 16", "M3 nuts, M3 fender washers", "a wide washer under every bolt head on cardboard"],
           ["2", "M3 washers", "glued over the rod holes outside the cheeks: cardboard alone wears oval"],
           ["1", "panel-mount 3.5 mm jack", "6 mm hole in the rear rail"],
           ["4 + 4 + 4", f"M3×10 standoffs, M3×{v['mat'] + 6:g} and M3×6 screws", "the perfboard on the grid"],
           ["6", "rubber feet", "5 mm+ tall, under the pedal"],
           ["", "Arduino Nano 33 BLE, 5×7 cm perfboard, female headers, the output filter "
                "(see instructions.pdf), 3-core cable ~1.5 m, 3-pin Dupont plug and header, "
                "3 zip ties, hookup wire", ""]],
          [0.8 * inch, 3.4 * inch, FULL_W - 4.2 * inch]),
    PageBreak(),

    # ---------------- parts
    Paragraph(f"Laser-cut panels ({v['mat']:g} mm corrugated cardboard)", H2),
    grid(LASER, 3, FULL_W / 3, {"base": "base ×1", "cheek": "cheek ×2", "deck": "deck ×1",
                                 "lip": "front lip ×1", "rail": "rear rail ×1",
                                 "pedal_base": "pedal base ×2, glued"}),
    Paragraph("The SVGs in out/ are already grown by half the kerf, so tabs fit their slots "
              "snugly. Cut a cheek and the rail first and test a tab: if it's loose or tight, "
              "adjust kerf in params.scad. Use low power and air assist, and stay with the "
              "laser: cardboard catches fire.", P),
    PageBreak(),

    Paragraph("Printed parts (PETG), shown in print orientation", H2),
    grid(PRINTS, 4, FULL_W / 4, {**{p: f"{p} ×2" for p in PRINTS[:6]},
                                  **{p: f"{p} ×1" for p in PRINTS[6:]}}),
    Paragraph("The STLs are exported ready to print. Keys lie on their side. The wrist bar "
              "stands on end, and its thin leaves need your slicer's thin-wall mode (Arachne, "
              "the default in Prusa, Orca and Cura). The treadle prints face down, with support "
              "only under the side axle. Nothing else needs support.", P),
    PageBreak(),

    # ---------------- how it works
    Paragraph("How it works: the keys", H2),
    side([pic("key_rest", FULL_W * 0.56, 2.9 * inch), Paragraph("At rest", CAP),
          pic("key_pressed", FULL_W * 0.56, 2.9 * inch), Paragraph("Fully pressed", CAP)],
         bullets([
             "Each key is a lever pivoting on the steel rod at its back end. Your finger "
             "presses the front.",
             "A 6×6 tactile button only moves 0.25 mm, which would feel like pressing a table. "
             "So the key doesn't press the button directly. A thin arm under the key, "
             f"{v['flex_t']:g} mm thick, carries a bump that rests on the button.",
             f"Pressing the key pushes the arm down. The button clicks after "
             f"{v['key_click']:.2f} mm of travel at the button, which is about "
             f"{v['key_tip_click_g']:.0f} g at the fingertip. "
             f"The arm then bends for the rest of the travel, up to {v['nub_travel']:g} mm, "
             "until the key lands on the stop ridge.",
             "That gives the key real travel and a clean click, and the stop ridge stops you "
             "crushing the button however hard you press.",
             "The ridge sits well forward, under your finger, so a hard press goes into the "
             "ridge instead of levering the key against the rod. A 2 kg jab puts "
             f"{v['rod_pull']:.0f} N on the rod, which is {v['rod_stress']:.0f} MPa in 3 mm "
             "steel, well under the point where it would start to bend.",
             "The key returns on the button's own spring and the arm unbending. Gravity keeps "
             "it resting on the button.",
             "The rod passes through every key. Each key has a small boss on its right side, "
             "so the keys space themselves along the rod without washers."])),
    PageBreak(),

    Paragraph("How it works: the switch beds", H2),
    side([Table([[pic("bed_top", FULL_W * 0.28), pic("bed_under", FULL_W * 0.28)],
                 [Paragraph("Top: button seats, stop ridge, nut wells", CAP),
                  Paragraph("Underneath: the wire channel", CAP)]])],
         bullets([
             "One bed per hand holds the five buttons exactly under the keys' bumps, so they "
             "always line up.",
             "Each button drops into a square seat, its legs dropped through the two slots in "
             "the floor. The slots take 4-leg and 2-leg buttons.",
             "The legs come out into a channel along the underside, where you solder the wires. "
             "The wires leave from the ends of the bed.",
             "The raised ridge across the front is the stop the keys land on.",
             "Two M3 nuts drop into hex wells on top. Bolts come up through the base into "
             "them."])),
    Spacer(1, 10),
    Paragraph("Wiring", H3),
    table([["what", "Nano pin", "other side"],
           ["keys 0–9, left pinky → right pinky (band 0 = 50 Hz … band 9 = 7.5 kHz)",
            "D2–D11", "GND"],
           ["wrist bar (pressed = hiss)", "D12", "GND"],
           ["pedal pot wiper", "A1", "pot ends to 3V3 and GND"],
           ["audio (PWM)", "D13", "through the RC filter to the 3.5 mm jack"]],
          [FULL_W - 3.6 * inch, 1.2 * inch, 2.4 * inch]),
    Paragraph("A 4-leg 6×6 button has two pairs of legs that are always connected. Two legs "
              "diagonal from each other are always the switch, so solder to a diagonal pair. "
              "A 2-leg button is just the switch, so solder to both legs. "
              "The Nano's internal pull-ups are used, so no resistors are needed.", P),
    PageBreak(),

    Paragraph("How it works: the wrist bar", H2),
    side([pic("wrist_section", FULL_W * 0.56, 3.3 * inch), Paragraph("Section, as installed", CAP),
          pic("wrist_profile", FULL_W * 0.4, 2 * inch), Paragraph("Its profile, as printed", CAP)],
         bullets([
             "On the original Voder the operator's wrist switched the sound between buzz "
             "(voiced) and hiss (unvoiced). Here, pressing the bar switches to hiss.",
             "The pad sits on two thin, flat leaves, one above the other, both fixed to a post "
             "at the front. Together they form a parallelogram, so the pad moves straight down "
             "instead of tipping.",
             f"The leaves are {v['wb_t']:g} mm thick and act as the spring. The pad moves "
             f"{v['wb_gap']:g} mm before its bump reaches the button, so it takes about "
             f"{v['wb_click_g']:.0f} g to click. A resting wrist doesn't switch it; a "
             "deliberate press does.",
             "Two ridges on the floor plate stop the pad just past the click, so the leaves are "
             "never bent far.",
             "The whole bar is one print, with no hinge and no spring to buy.",
             "Two M3 nuts slide into slots in the front of the post. Bolts come up through the "
             "base into them."])),
    PageBreak(),

    Paragraph("How it works: the foot pedal", H2),
    pic("pedal_axis", FULL_W, 3 * inch),
    Paragraph("Cut through the hinge, seen from the toe. Left: the M4 bolt and the nyloc nut in "
              "the treadle's hub. Right: the treadle's axle turning in the right cheek, and the "
              "pot's shaft in a socket in the axle.", CAP),
    Spacer(1, 6),
    side(Table([[pic("pedal_left", FULL_W * 0.27), pic("pedal_right", FULL_W * 0.27)]]),
         bullets([
             "The treadle rocks on a hinge a third of the way from the heel. It swings "
             f"{swing}°, and its heel and toe landing on the base are the two stops.",
             "Friction holds it wherever you leave it. The M4 bolt clamps the left cheek "
             "against the treadle's hub. Tighter means stiffer.",
             "Your weight goes into the bolt and the right-hand axle, never the pot. The pot's "
             "D-shaped shaft just sits in a matching socket in the axle and turns with it.",
             f"{swing}° is only about a tenth of the pot's range, so the firmware has to "
             "map the two stop readings onto the pitch range, not the pot's full sweep."]),
         split=0.58),
    PageBreak(),

    Paragraph("How it works: the shell and fasteners", H2),
    side([pic("inside", FULL_W * 0.56, 4 * inch), Paragraph("Deck off, from the back", CAP)],
         bullets([
             "The base, both cheeks, the front lip and the rear rail glue together with tabs in "
             "slots, so the cardboard ends up a stiff box. The cheeks hang 5 mm below the base, "
             "so bolt heads underneath clear the table.",
             "The deck isn't glued. Its tabs drop into notches on top of the cheeks, so it "
             "lifts off for access.",
             f"The back is open, with {v['deck_under(D)']:.0f} mm of headroom under the deck. "
             "The Nano sits in headers on a perfboard, on standoffs on the hole grid, which is "
             "on a 0.4\" pitch so perfboard holes line up with it. USB and the pedal cable leave through the notch "
             "in the rear rail.",
             "No screw threads into plastic or cardboard. Every M3 bolt comes up through the "
             "cardboard, a fender washer under its head, into a steel nut held in the print: "
             "dropped into a hex well, or slid into a slot."])),
    pic("nuts", FULL_W * 0.3, 1.9 * inch),
    Paragraph("The centre block cut open: a nut well either side of the rod hole.", CAP),
    PageBreak(),
]

story += [
    Paragraph("Tuning: test print first", H2),
    Paragraph("Before printing everything, print one key_middle, one switch_bed and the "
              "center_block, and try them on a length of rod with real buttons. Change "
              "params.scad, run <font face='Courier'>make</font> and <font face='Courier'>make "
              "check</font>, and reprint. The build refuses settings that would break the "
              "mechanism.", P),
    table([["if", "change in params.scad"],
           ["a key doesn't click before it bottoms out", "measure the buttons and set btn_h"],
           ["keys too heavy / too mushy", f"flex_t down / up (now {v['flex_t']:g} mm)"],
           ["key loose or tight on the rod", "the hole is rod + 0.3 mm, in key() in console.scad"],
           ["wrist bar too easy / too hard to press",
            f"wb_gap or wb_t (now {v['wb_gap']:g} mm gap, {v['wb_t']:g} mm leaves)"],
           ["tabs loose or tight", "mat (measure the cardboard), then kerf"],
           ["nuts won't go in / fall out", "nut_well and nut_slot in params.scad"],
           ["pedal too stiff / floppy", "the M4 bolt, no reprint needed"],
           ["panels don't fit your laser or printer", "laser_bed, print_bed"]],
          [FULL_W * 0.45, FULL_W * 0.55]),
]

SimpleDocTemplate("out/guide.pdf", pagesize=landscape(letter), leftMargin=M, rightMargin=M,
                  topMargin=M, bottomMargin=M, title="Voder housing: build guide").build(story)
print("wrote out/guide.pdf")
