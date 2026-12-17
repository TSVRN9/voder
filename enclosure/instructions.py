# Picture-book assembly instructions: `make instructions` writes out/instructions.pdf.
# Every picture is a render of assembly.scad (its `step`), turned into line art;
# sizes and counts come from params.scad.
import math

import numpy as np
from PIL import Image, ImageFilter
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from shots import render_all, scad_values

OUT = "out/instructions"
FRONT, BACK, LEFT, RIGHT, UNDER = "55,0,25", "50,0,200", "60,0,300", "60,0,60", "130,0,25"
LASER = ["base", "cheek", "deck", "lip", "rail", "pedal_base"]
PRINTS = ["key_pinky", "key_ring", "key_middle", "key_index", "key_thumb", "switch_bed",
          "center_block", "wrist_bar", "treadle", "pedal_cheek_left", "pedal_cheek_right"]
CON, PED = '"console"', '"pedal"'
CAM = {3: FRONT, 4: FRONT, 6: BACK, 11: RIGHT}
SHOTS = {
    "hero": ("assembly.scad", FRONT, (1800, 1200), {}),
    "under": ("assembly.scad", UNDER, (1500, 1000), {"step": 4, "show": CON}),
    **{f"step{n}": ("assembly.scad", CAM.get(n, FRONT if n < 8 else LEFT), (1500, 1000),
                    {"step": n, "show": CON if n < 8 else PED}) for n in range(1, 12)},
    **{p: ("export.scad", "0,0,0", (900, 600), {"part": f'"{p}"', "--projection": "o"}) for p in LASER},
    **{p: ("export.scad", "55,0,25", (700, 500), {"part": f'"{p}"'}) for p in PRINTS},
}


CARD, PETG = (212, 164, 103), (63, 143, 214)


def lineart(src, tint=None):
    """Flat colours from the render, softened, under black outlines; arrows stay black.
    `tint` recolours a render that has no colours of its own (the part exports)."""
    a = np.asarray(Image.open(src).convert("RGB")).astype(float)
    bg = np.abs(a - a[0, 0]).sum(-1) < 6
    gy, gx = np.gradient(a, axis=(0, 1))
    edge = (np.sqrt((gx ** 2 + gy ** 2).sum(-1)) > 18) | (a.max(-1) < 40)
    if tint:
        lum = a.mean(-1, keepdims=True) / 255
        a = np.clip(np.array(tint) * (0.45 + 0.75 * lum), 0, 255)
    out = 0.8 * a + 0.2 * 255
    out[bg] = 255
    mask = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    out[np.asarray(mask) > 0] = 0
    alpha = np.where(bg & (np.asarray(mask) == 0), 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([out, alpha]).astype(np.uint8), "RGBA")
    box = Image.fromarray(((~bg | edge) * 255).astype(np.uint8)).getbbox()
    if box:
        im = im.crop((max(box[0] - 12, 0), max(box[1] - 12, 0),
                      min(box[2] + 12, im.width), min(box[3] + 12, im.height)))
    path = src.replace(".png", "_line.png")
    im.save(path)
    return path


img = {k: lineart(p, CARD if k in LASER else PETG if k in PRINTS else None)
       for k, p in render_all(OUT, SHOTS).items()}
v = scad_values(OUT, "mat", "pb_t", "m3_len", "rod_len", "rod", "kw", "W", "D", "pitch",
                "bank_w", "mid_w", "wrist_y", "wb_u_btn", "rod_y", "d_nub", "lip_y0",
                *[f"key_x({i})" for i in range(10)], *[f"key_l({i})" for i in range(10)],
                "bank_x[0]", "bank_x[1]", "mid_x", "heel_down + toe_down", "nut_floor", "bed_h")

MM = 72 / 25.4
ACCENT, PAPER, STEEL_C, DARK = HexColor("#e8590c"), HexColor("#fbf5ec"), HexColor("#c5ced8"), HexColor("#3a3a3a")
CARD_C, CARD_L, PETG_C, PETG_L = HexColor("#d4a467"), HexColor("#f5ebdc"), HexColor("#3f8fd6"), HexColor("#e3eef9")
KEY_C, BRASS, NANO = HexColor("#f0c43c"), HexColor("#d9b54a"), HexColor("#1f7a8c")
RED, TEAL, SIG, AUDIO = HexColor("#d62828"), HexColor("#2a9d8f"), HexColor("#e9a800"), HexColor("#7b2cbf")
PW, PH = letter
M = 36
c = canvas.Canvas("out/instructions.pdf", pagesize=letter)
c.setTitle("Voder: assembly")
c.setLineJoin(1)


def font(size, bold=True):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)


def picture(name, x, y, w, h):
    c.drawImage(img[name], x, y, w, h, preserveAspectRatio=True, anchor="c", mask="auto")


def poly(pts, fill=0):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    c.drawPath(p, stroke=1, fill=fill)


def hexagon(x, y, af, fill=0):
    r = af / 2 / math.cos(math.pi / 6)
    poly([(x + r * math.cos(math.pi / 3 * k), y + r * math.sin(math.pi / 3 * k)) for k in range(6)], fill)


def box(x, y, w, h, fill=PAPER, stroke=black):
    c.setLineWidth(1.2)
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.roundRect(x, y, w, h, 8, fill=1)
    c.setStrokeColor(black)


# ---------------- hardware, drawn 1:1. Each draws with its bottom centre at (x, y).
def bolt(x, y, L, d=3, hd=5.5, hh=3):
    c.setLineWidth(0.6)
    c.setFillColor(STEEL_C)
    c.rect(x - d / 2 * MM, y, d * MM, L * MM, fill=1)
    for t in np.arange(0.6, L - 0.3, 0.6):
        c.line(x - d / 2 * MM, y + t * MM, x + d / 2 * MM, y + (t + 0.3) * MM)
    c.roundRect(x - hd / 2 * MM, y + L * MM, hd * MM, hh * MM, 1.5, fill=1)


def nut(x, y, af=5.5, ring=None):
    c.setLineWidth(0.6)
    cy = y + af / 2 / math.cos(math.pi / 6) * MM
    c.setFillColor(STEEL_C)
    hexagon(x, cy, af * MM, fill=1)
    if ring:
        c.setFillColor(ring)
        c.circle(x, cy, af * 0.4 * MM, fill=1)
    c.setFillColor(white)
    c.circle(x, cy, af * 0.3 * MM, fill=1)


def nyloc(x, y, af=7):
    nut(x, y, af, ring=PETG_C)  # the nylon insert


def washer(x, y, od, id_):
    c.setLineWidth(0.6)
    c.setFillColor(STEEL_C)
    c.circle(x, y + od / 2 * MM, od / 2 * MM, fill=1)
    c.setFillColor(white)
    c.circle(x, y + od / 2 * MM, id_ / 2 * MM, fill=1)


def button(x, y):
    c.setLineWidth(0.6)
    s = 6 * MM
    c.setFillColor(STEEL_C)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.rect(x + sx * 3.25 * MM - 0.4 * MM, y + s / 2 + sy * 2.25 * MM - 0.4 * MM,
                   0.8 * MM, 0.8 * MM, fill=1)
    c.setFillColor(DARK)
    c.rect(x - s / 2, y + 0.5 * MM, s, s - MM, fill=1)
    c.setFillColor(STEEL_C)
    c.circle(x, y + s / 2, 1.75 * MM, fill=1)


def pot(x, y):
    c.setLineWidth(0.6)
    c.setFillColor(STEEL_C)
    for dx in (-5, 0, 5):
        c.rect(x + dx * MM - 0.7 * MM, y, 1.4 * MM, 5 * MM, fill=1)
    c.rect(x - 8 * MM, y + 5 * MM, 16 * MM, 9 * MM, fill=1)
    c.rect(x - 3.5 * MM, y + 14 * MM, 7 * MM, 7 * MM, fill=1)
    c.rect(x - 3 * MM, y + 21 * MM, 6 * MM, 10 * MM, fill=1)
    c.line(x, y + 25 * MM, x, y + 31 * MM)  # the split in the knurled shaft


def jack(x, y):
    c.setLineWidth(0.6)
    c.setFillColor(DARK)
    c.rect(x - 5 * MM, y, 10 * MM, 12 * MM, fill=1)
    c.setFillColor(STEEL_C)
    c.rect(x - 3 * MM, y + 12 * MM, 6 * MM, 6 * MM, fill=1)
    c.rect(x - 4.5 * MM, y + 14 * MM, 9 * MM, 2 * MM, fill=1)


def foot(x, y):
    c.setLineWidth(0.6)
    c.setFillColor(DARK)
    c.circle(x, y + 5 * MM, 5 * MM, fill=1)
    c.setFillColor(HexColor("#666666"))
    c.circle(x, y + 5 * MM, 3 * MM, fill=1)


def standoff(x, y):
    c.setLineWidth(0.6)
    c.setFillColor(BRASS)
    c.rect(x - 2.75 * MM, y, 5.5 * MM, 10 * MM, fill=1)
    for dx in (-1.2, 1.2):
        c.line(x + dx * MM, y, x + dx * MM, y + 10 * MM)


def rod_icon(x, y):
    c.setLineWidth(0.6)
    c.setFillColor(STEEL_C)
    c.rect(x - 1.5 * MM, y, 3 * MM, 35 * MM, fill=1)
    c.setFillColor(white)
    c.rect(x - 3 * MM, y + 18 * MM, 6 * MM, 3 * MM, fill=1, stroke=0)
    c.line(x - 3 * MM, y + 18 * MM, x + 3 * MM, y + 19 * MM)
    c.line(x - 3 * MM, y + 20 * MM, x + 3 * MM, y + 21 * MM)
    font(7, False)
    c.setFillGray(0)
    c.drawCentredString(x, y - 10, f"{v['rod_len']:g} mm")


def ziptie(x, y):
    c.setLineWidth(0.6)
    c.setFillGray(1)
    c.rect(x - 1.2 * MM, y, 2.4 * MM, 30 * MM, fill=1)
    c.rect(x - 2.5 * MM, y + 30 * MM, 5 * MM, 4 * MM, fill=1)


# id: (drawing, args, height in mm, count, label)
m3, m3p, m3s = v["m3_len"], v["pb_t"] + 10, v["mat"] + 6
HW = {
    1: (bolt, (m3,), m3 + 3, 8, f"M3×{m3:g}"),
    2: (bolt, (m3p,), m3p + 3, 4, f"M3×{m3p:g}"),
    3: (bolt, (m3s,), m3s + 3, 4, f"M3×{m3s:g}"),
    4: (bolt, (6,), 9, 4, "M3×6"),
    5: (nut, (), 6.4, 12, "M3"),
    6: (washer, (9, 3.2), 9, 16, "M3 Ø9"),
    7: (washer, (7, 3.2), 7, 2, "M3"),
    8: (bolt, (25, 4, 7, 4), 29, 1, "M4×25"),
    9: (nyloc, (), 8.1, 1, "M4"),
    10: (washer, (9, 4.3), 9, 1, "M4"),
    11: (button, (), 6, 11, "6×6"),
    12: (pot, (), 31, 1, "10 kΩ B"),
    13: (jack, (), 18, 1, "3.5 mm"),
    14: (standoff, (), 10, 4, "M3×10"),
    15: (foot, (), 10, 6, ""),
    16: (rod_icon, (), 35, 1, f"Ø{v['rod']:g}"),
    17: (ziptie, (), 34, 3, ""),
}


def tag(x, y, n):
    """Hardware number in a small box."""
    font(7)
    w = c.stringWidth(str(n), "Helvetica-Bold", 7) + 6
    c.setLineWidth(0.5)
    c.setFillGray(1)
    c.rect(x - w / 2, y, w, 10, fill=1)
    c.setFillGray(0)
    c.drawCentredString(x, y + 2.5, str(n))


def callout(items, x_right, y_top):
    """Hardware for this step: each item 1:1 above ×count and its number. Returns its height."""
    col = [max(HW[n][2] * MM, 0) for n, _ in items]
    widths = [max(32, 9 * MM if HW[n][0] in (washer, foot) else 22) for n, _ in items]
    h = max(col) + 44
    w = sum(widths) + 16
    x = x_right - w
    box(x, y_top - h, w, h, HexColor("#fff1e6"), ACCENT)
    cx = x + 8
    for (n, k), cw in zip(items, widths):
        draw, args, *_ = HW[n]
        c.setStrokeGray(0)
        c.setFillGray(0)
        draw(cx + cw / 2, y_top - h + 30, *args)
        c.setFillGray(0)
        font(11)
        c.drawCentredString(cx + cw / 2, y_top - h + 16, f"{k}×")
        tag(cx + cw / 2, y_top - h + 3, n)
        cx += cw
    return h


# ---------------- tools, as pictograms in an s × s box from (x, y)
def tool(name, x, y, s=40, label=""):
    c.setLineWidth(1)
    c.setStrokeGray(0)
    c.setFillGray(1)
    u = s / 10
    if name == "hexkey":
        p = c.beginPath()
        p.moveTo(x + 2 * u, y + 8 * u)
        p.lineTo(x + 2 * u, y + 2 * u)
        p.lineTo(x + 8 * u, y + 2 * u)
        c.setLineWidth(u * 0.9)
        c.setStrokeColor(DARK)
        c.drawPath(p)
    elif name == "spanner":
        c.setStrokeColor(HexColor("#7d8794"))
        c.setLineWidth(u * 1.3)
        c.line(x + 1.5 * u, y + 1.5 * u, x + 6 * u, y + 6 * u)
        p = c.beginPath()  # open jaw, facing away from the handle
        p.arc(x + 5.6 * u, y + 5.6 * u, x + 9.4 * u, y + 9.4 * u, 90, 270)
        c.drawPath(p)
    elif name == "iron":
        c.setFillColor(RED)
        c.roundRect(x + 1 * u, y + 1 * u, 5 * u, 1.6 * u, 0.8 * u, fill=1)
        c.line(x + 6 * u, y + 1.8 * u, x + 9.5 * u, y + 1.8 * u)
        p = c.beginPath()
        p.moveTo(x + 1 * u, y + 1.8 * u)
        p.curveTo(x, y + 5 * u, x + 3 * u, y + 7 * u, x + 1 * u, y + 9.5 * u)
        c.drawPath(p)
    elif name in ("glue", "noglue"):
        c.roundRect(x + 3 * u, y + 1 * u, 4 * u, 5.5 * u, 0.6 * u, fill=1)
        c.setFillColor(ACCENT)
        poly([(x + 3.8 * u, y + 6.5 * u), (x + 6.2 * u, y + 6.5 * u), (x + 5 * u, y + 9 * u)], fill=1)
        c.setFillColor(HexColor("#f2e8c9"))
        c.circle(x + 8 * u, y + 7.5 * u, 0.5 * u, fill=1)
        c.circle(x + 8.5 * u, y + 5.8 * u, 0.4 * u, fill=1)
        if name == "noglue":
            c.setStrokeColor(RED)
            c.setLineWidth(u * 0.7)
            c.line(x + 0.5 * u, y + 0.5 * u, x + 9.5 * u, y + 9.5 * u)
            c.line(x + 0.5 * u, y + 9.5 * u, x + 9.5 * u, y + 0.5 * u)
    elif name == "cutters":
        c.setStrokeColor(RED)
        c.setLineWidth(u * 0.7)
        c.line(x + 1 * u, y + 1 * u, x + 7 * u, y + 8 * u)
        c.line(x + 4 * u, y + 0.5 * u, x + 5.5 * u, y + 8.5 * u)
        c.setLineWidth(1)
        c.setStrokeColor(DARK)
        c.circle(x + 6.3 * u, y + 8.5 * u, 1.3 * u)
    elif name == "meter":
        c.setFillColor(KEY_C)
        c.roundRect(x + 2 * u, y + 1 * u, 6 * u, 8 * u, u, fill=1)
        c.setFillColor(HexColor("#d9f2e6"))
        c.rect(x + 3 * u, y + 6 * u, 4 * u, 2 * u, fill=1)
        c.circle(x + 5 * u, y + 3.5 * u, 1.3 * u)
    elif name == "laptop":
        c.setFillColor(HexColor("#bfe3ff"))
        c.rect(x + 2 * u, y + 3.5 * u, 6 * u, 4.5 * u, fill=1)
        c.setFillColor(STEEL_C)
        poly([(x + 1 * u, y + 2.5 * u), (x + 9 * u, y + 2.5 * u), (x + 9.5 * u, y + 1.5 * u),
              (x + 0.5 * u, y + 1.5 * u)], fill=1)
    c.setStrokeColor(black)
    if label:
        font(8)
        c.setFillGray(0)
        c.drawCentredString(x + s / 2, y - 9, label)


def badge(n):
    """The step number, white on the accent colour. Returns its width."""
    font(40)
    w = c.stringWidth(str(n), "Helvetica-Bold", 40) + 22
    c.setFillColor(ACCENT)
    c.roundRect(M, PH - M - 52, w, 52, 10, fill=1, stroke=0)
    c.setFillColor(white)
    c.drawCentredString(M + w / 2, PH - M - 41, str(n))
    c.setFillColor(black)
    return w


def header(n, tools=(), callout_items=()):
    """Step number top left, tools beside it, hardware top right. Returns the y the picture may reach."""
    bw = badge(n)
    for i, t in enumerate(tools):
        name, label = t if isinstance(t, tuple) else (t, "")
        tool(name, M + bw + 16 + i * 50, PH - M - 46, 40, label)
    h = callout(callout_items, PW - M, PH - M) if callout_items else 50
    return PH - M - max(h, 60) - 10


def step_page(n, shot, tools=(), items=(), inset=None, inset_h=0):
    top = header(n, tools, items)
    bottom = M + (inset_h + 14 if inset else 0)
    picture(shot, M, bottom, PW - 2 * M, top - bottom)
    if inset:
        box(M, M, PW - 2 * M, inset_h)
        inset(M, M, PW - 2 * M, inset_h)
    c.showPage()


def flag(x, y, text, left=False, col=None):
    """A wire label tag pointing at (x, y), tinted like its wire."""
    font(7)
    w = c.stringWidth(text, "Helvetica-Bold", 7) + 8
    c.setLineWidth(0.6)
    c.setFillColor(col or wire_col(text), alpha=0.3)
    x0 = x - w - 5 if left else x + 5
    poly([(x, y), (x0 + (w if left else 0), y + 5), (x0 + (0 if left else w), y + 5),
          (x0 + (0 if left else w), y - 5), (x0 + (w if left else 0), y - 5)], fill=1)
    c.setFillColor(black, alpha=1)
    c.drawCentredString(x0 + w / 2, y - 2.5, text)


# ---------------- schematic bits
def resistor(x0, y0, x1, y1, label):
    """Along a horizontal or vertical wire from (x0, y0) to (x1, y1)."""
    L = math.hypot(x1 - x0, y1 - y0)
    c.saveState()
    c.translate(x0, y0)
    c.rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)))
    c.setLineWidth(0.8)
    c.line(0, 0, L / 2 - 12, 0)
    c.line(L / 2 + 12, 0, L, 0)
    c.setFillColor(HexColor("#e9d8a6"))
    c.rect(L / 2 - 12, -4, 24, 8, fill=1)
    c.restoreState()
    font(7, False)
    c.setFillGray(0)
    if y0 == y1:
        c.drawCentredString((x0 + x1) / 2, y0 + 7, label)
    else:
        c.drawString(x0 + 7, (y0 + y1) / 2 - 2, label)


def capacitor(x0, y0, x1, y1, label):
    L = math.hypot(x1 - x0, y1 - y0)
    c.saveState()
    c.translate(x0, y0)
    c.rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)))
    c.setLineWidth(0.8)
    c.line(0, 0, L / 2 - 2.5, 0)
    c.line(L / 2 + 2.5, 0, L, 0)
    c.setLineWidth(1.6)
    for d in (-2.5, 2.5):
        c.line(L / 2 + d, -7, L / 2 + d, 7)
    c.restoreState()
    font(7, False)
    c.setFillGray(0)
    if y0 == y1:
        c.drawCentredString((x0 + x1) / 2, y0 + 10, label)
    else:
        c.drawString(x0 + 10, (y0 + y1) / 2 - 2, label)


def ground(x, y):
    c.setLineWidth(0.8)
    for i, w in enumerate((8, 5, 2)):
        c.line(x - w, y - i * 2.5, x + w, y - i * 2.5)


def dot(x, y):
    c.setFillGray(0)
    c.circle(x, y, 1.6, fill=1)


def wire_col(name):
    name = name.split()[0]
    return {"GND": black, "3V3": RED, "A1": TEAL, "D13": AUDIO}.get(name, SIG if name.startswith("D") else black)


def wire(*pts, col=black):
    c.setLineWidth(1.4 if col is not black else 0.8)
    c.setStrokeColor(col)
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    c.drawPath(p)
    c.setStrokeColor(black)


# ================= pages
LEFT_PINS = [f"D{2 + i}" for i in range(5)]
RIGHT_PINS = [f"D{7 + i}" for i in range(5)]
FINGER_ID = "GHIJK"  # part letters, pinky .. thumb

# cover
c.setFillColor(ACCENT)
c.rect(0, PH - M - 82, PW, 100, fill=1, stroke=0)
font(64)
c.setFillColor(white)
c.drawString(M, PH - M - 60, "VODER")
c.setFillColor(black)
picture("hero", M, M + 40, PW - 2 * M, PH - 2 * M - 120)
c.showPage()

# tools
tools = [("hexkey", "2.5"), ("spanner", "7"), ("iron", ""), ("glue", ""), ("cutters", ""),
         ("meter", ""), ("laptop", "USB")]
for i, (t, label) in enumerate(tools):
    tool(t, M + 20 + (i % 4) * 135, PH - M - 140 - (i // 4) * 150, 100, label)
c.showPage()

# parts: cardboard and prints
LASER_N = {"base": ("A", 1), "cheek": ("B", 2), "deck": ("C", 1), "lip": ("D", 1),
           "rail": ("E", 1), "pedal_base": ("F", 2)}
PRINT_N = {**{f"key_{f}": (FINGER_ID[i], 2) for i, f in
              enumerate(["pinky", "ring", "middle", "index", "thumb"])},
           "switch_bed": ("L", 2), "center_block": ("M", 1), "wrist_bar": ("N", 1),
           "treadle": ("O", 1), "pedal_cheek_left": ("P", 1), "pedal_cheek_right": ("Q", 1)}


def parts_grid(names, ids, cols, y_top, cell_h):
    cw = (PW - 2 * M) / cols
    for i, n in enumerate(names):
        x = M + (i % cols) * cw
        y = y_top - (i // cols + 1) * cell_h
        picture(n, x + 6, y + 22, cw - 12, cell_h - 30)
        letter_, k = ids[n]
        font(12)
        c.setFillGray(0)
        c.drawRightString(x + cw / 2 - 4, y + 6, f"{k}×")
        c.setFillColor(CARD_C if n in LASER else PETG_C)
        c.roundRect(x + cw / 2 + 2, y + 2, 18, 16, 3, fill=1, stroke=0)
        c.setFillColor(white)
        c.drawCentredString(x + cw / 2 + 11, y + 6, letter_)


box(M, PH / 2 + 6, PW - 2 * M, PH / 2 - M - 6, CARD_L, CARD_C)
box(M, M - 10, PW - 2 * M, PH / 2 - M + 6, PETG_L, PETG_C)
parts_grid(LASER, LASER_N, 3, PH - M - 10, (PH / 2 - M - 26) / 2)
parts_grid(PRINTS, PRINT_N, 4, PH / 2 - 10, (PH / 2 - M - 20) / 3)
c.showPage()

# hardware at 1:1
font(14)
c.drawString(M, PH - M - 14, "1:1")
c.setLineWidth(0.6)
c.line(M + 30, PH - M - 10, M + 30 + 10 * MM, PH - M - 10)
for x in (M + 30, M + 30 + 10 * MM):
    c.line(x, PH - M - 13, x, PH - M - 7)
font(7, False)
c.drawCentredString(M + 30 + 5 * MM, PH - M - 22, "10 mm")
cols, cw, row_h = 6, (PW - 2 * M) / 6, 150
for i, (n, (draw, args, hgt, k, label)) in enumerate(HW.items()):
    x = M + (i % cols) * cw + cw / 2
    y = PH - M - 60 - (i // cols + 1) * row_h
    c.setStrokeGray(0)
    draw(x, y + 46, *args)
    c.setFillGray(0)
    font(14)
    c.drawCentredString(x, y + 24, f"{k}×")
    font(7, False)
    c.drawCentredString(x, y + 14, label)
    tag(x, y, n)
c.showPage()

# electronics parts
rows = [("Arduino Nano 33 BLE", 1), ("perfboard 5 × 7 cm", 1), ("female header, 15 pin", 2),
        ("pin header, 3 pin + 3-pin Dupont plug", 1), ("1 kΩ", 1), ("10 kΩ", 1), ("47 kΩ", 1),
        ("1.5 kΩ", 1), ("10 nF", 1), ("1 nF", 1), ("10 µF", 1),
        ("3-core cable, 1.5 m", 1), ("hookup wire", "")]
y = PH - M - 40
for name, k in rows:
    font(12)
    c.drawRightString(M + 40, y, f"{k}×" if k else "")
    font(12, False)
    c.drawString(M + 52, y, name)
    if name.endswith("Ω"):
        resistor(M + 200, y + 4, M + 260, y + 4, "")
    elif name.endswith("F"):
        capacitor(M + 200, y + 4, M + 260, y + 4, "")
    y -= 26
c.showPage()

# ---- 1-2 shell
step_page(1, "step1", ["glue"])
step_page(2, "step2", ["glue"])


# ---- 3 buttons into the prints, wired
def bed_wiring(x, y, w, h):
    """Both switch beds and the wrist bar from above: which leg goes where."""
    s = 2.2  # pt per mm
    y0 = y + h - 40
    groups = [("L", v["bank_x[0]"], LEFT_PINS), ("L", v["bank_x[1]"], RIGHT_PINS)]
    xs = x + (w - v["W"] * s) / 2
    for gi, (lid, bx, pins) in enumerate(groups):
        c.setLineWidth(0.8)
        c.setFillColor(PETG_L)
        c.rect(xs + bx * s, y0 - 12 * s, v["bank_w"] * s, 24 * s, fill=1)
        font(9)
        c.setFillGray(0)
        c.drawString(xs + bx * s + 3, y0 + 12 * s - 11, lid)
        gnd = []
        for k, pin in enumerate(pins):
            cx = xs + (v[f"key_x({gi * 5 + k})"] + v["kw"] / 2) * s
            # button seen from above: legs at the corners, the diagonal pair used
            push_button(cx, y0, s)
            legs = [(cx - 3.25 * s, y0 + 2.25 * s), (cx + 3.25 * s, y0 - 2.25 * s)]
            for lx, ly in legs:
                dot(lx, ly)
            wire(legs[0], (legs[0][0], y0 + 9 * s))
            gnd.append((legs[0][0], y0 + 9 * s))
            wire(legs[1], (legs[1][0], y0 - 9 - k * 9 - 10), col=SIG)
            flag(legs[1][0], y0 - 9 - k * 9 - 10, pin)
        wire(*gnd)
        flag(gnd[-1][0] + 4, gnd[-1][1], "GND")
        wire(gnd[-1], (gnd[-1][0] + 4, gnd[-1][1]))
    c.setFillColor(black)
    # wrist bar button, front left
    wx = xs + (v["bank_x[0]"] + v["bank_w"] / 2) * s
    wy = y + 40
    c.setLineWidth(0.8)
    c.setFillColor(PETG_L)
    c.rect(xs + v["bank_x[0]"] * s, wy - 9 * s, v["bank_w"] * s, 18 * s, fill=1)
    c.setFillColor(black)
    font(9)
    c.drawString(xs + v["bank_x[0]"] * s + 3, wy + 9 * s - 11, "N")
    push_button(wx, wy, s)
    a, b = (wx - 3.25 * s, wy + 2.25 * s), (wx + 3.25 * s, wy - 2.25 * s)
    dot(*a)
    dot(*b)
    wire(a, (a[0] - 30, a[1]))
    flag(a[0] - 30, a[1], "GND", left=True)
    wire(b, (b[0] + 30, b[1]), col=SIG)
    flag(b[0] + 30, b[1], "D12")
    # a 2-leg button uses both its legs
    bx, by = x + w - 70, y + 40
    push_button(bx, by, s)
    for sx in (-1, 1):
        dot(bx + sx * 3.25 * s, by)
    tool_ok(bx + 26, by - 8)


def tool_ok(x, y):
    wire((x, y + 6), (x + 5, y + 1), (x + 14, y + 12), col=TEAL)


def push_button(x, y, s):
    """A 6x6 button seen from above, s points per mm."""
    c.setLineWidth(0.6)
    c.setFillColor(DARK)
    c.rect(x - 3 * s, y - 3 * s, 6 * s, 6 * s, fill=1)
    c.setFillColor(STEEL_C)
    c.circle(x, y, 1.75 * s, fill=1)
    c.setFillColor(black)


step_page(3, "step3", ["iron", "meter"], [(11, 11)], bed_wiring, 250)


# ---- 4 prints onto the base
def joint(cx, base, layers, L, block_h, slot=False):
    """Cut through one bolt joint, 3:1: the bolt goes up through the cardboard (and
    its fender washer) into a steel nut held in the print, so the nut carries the
    thread. `base` is the y of the bolt head's underside."""
    k = 3 * MM
    t = v["mat"]
    top = base + (3 + 1 + layers * t) * k   # cardboard top = print underside
    z = lambda mm: top + mm * k
    hw = 13  # half width of what's drawn, mm
    c.setLineWidth(0.7)
    for i in range(layers):  # corrugated: two liners and the flute between
        lo = z(-(i + 1) * t)
        for x0, x1 in ((-hw, -m3_clear / 2), (m3_clear / 2, hw)):
            c.setFillColor(CARD_C)
            c.rect(cx + x0 * k, lo, (x1 - x0) * k, t * k, fill=1)
            c.setStrokeColor(HexColor("#8a6534"))
            p = c.beginPath()
            if i % 2 == 0:  # flutes cut along: a wave
                p.moveTo(cx + x0 * k, lo + 0.5 * k)
                n = int((x1 - x0) / 1.6)
                for j in range(n):
                    xa = cx + (x0 + (j + 0.5) * (x1 - x0) / n) * k
                    p.curveTo(xa - 0.4 * k, lo + (0.5 if j % 2 else t - 0.5) * k,
                              xa + 0.4 * k, lo + (0.5 if j % 2 else t - 0.5) * k,
                              cx + (x0 + (j + 1) * (x1 - x0) / n) * k, lo + (t - 0.5 if j % 2 else 0.5) * k)
                c.drawPath(p)
            else:  # flutes cut across: a row of arches
                for xa in np.arange(x0 + 1.2, x1 - 0.6, 2.4):
                    c.ellipse(cx + (xa - 0.9) * k, lo + 0.6 * k, cx + (xa + 0.9) * k, lo + (t - 0.6) * k)
            c.setStrokeColor(black)
    # the print, with the clearance hole and the nut's pocket (a well from the top, or a slot from the side)
    nf, nt = v["nut_floor"], 2.4
    af = 5.5 / math.cos(math.pi / 6) + 0.4
    c.setFillColor(PETG_C)
    c.rect(cx - 11 * k, z(0), 22 * k, block_h * k, fill=1)
    c.setFillColor(white)
    c.rect(cx - m3_clear / 2 * k, z(0), m3_clear * k, block_h * k if not slot else (nf + nt + 5) * k, fill=1)
    if slot:
        c.rect(cx - af / 2 * k, z(nf), (11 + af / 2) * k, (nt + 0.3) * k, fill=1)
    else:
        c.rect(cx - af / 2 * k, z(nf), af * k, (block_h - nf) * k, fill=1)
    # nut, then the bolt through it
    c.setFillColor(STEEL_C)
    c.rect(cx - 6.35 / 2 * k, z(nf), 6.35 * k, nt * k, fill=1)
    shank0 = base + 4 * k
    c.rect(cx - 1.5 * k, shank0, 3 * k, (L - 1) * k, fill=1)
    c.setLineWidth(0.4)
    for tt in np.arange(0.5, L - 1, 0.5):
        c.line(cx - 1.5 * k, shank0 + tt * k, cx + 1.5 * k, shank0 + (tt + 0.25) * k)
    c.setLineWidth(0.7)
    c.rect(cx - 4.5 * k, base + 3 * k, 9 * k, 1 * k, fill=1)       # fender washer
    c.roundRect(cx - 2.75 * k, base, 5.5 * k, 3 * k, 3, fill=1)    # head
    # where the nut goes in, and the hex key turning the bolt
    c.setStrokeColor(ACCENT)
    c.setFillColor(ACCENT)
    if slot:
        ax, ay = cx + 11 * k + 26, z(nf + nt / 2)
        c.setLineWidth(2)
        c.line(ax, ay, ax - 18, ay)
        poly([(ax - 18, ay + 4), (ax - 26, ay), (ax - 18, ay - 4)], fill=1)
    else:
        ax, ay = cx, z(block_h) + 30
        c.setLineWidth(2)
        c.line(ax, ay, ax, ay - 18)
        poly([(ax - 4, ay - 18), (ax, ay - 26), (ax + 4, ay - 18)], fill=1)
    c.setLineWidth(1.6)
    p = c.beginPath()
    p.arc(cx - 16, base - 22, cx + 16, base - 2, 200, 140)
    c.drawPath(p)
    poly([(cx + 14, base - 6), (cx + 19, base - 13), (cx + 10, base - 13)], fill=1)
    c.setStrokeColor(black)
    c.setFillColor(black)
    # seen from above: the nut can't turn in its hex pocket
    hx_, hy_ = cx + 15 * k, z(block_h) - 20
    c.setFillColor(PETG_C)
    hexagon(hx_, hy_, 22, fill=1)
    c.setFillColor(STEEL_C)
    hexagon(hx_, hy_, 16, fill=1)
    c.setFillColor(white)
    c.circle(hx_, hy_, 4, fill=1)
    tool_ok(hx_ + 18, hy_ - 6)


m3_clear = 3.3


def under_view(x, y, w, h):
    picture("under", x + 6, y + 6, w * 0.5 - 12, h - 12)
    joint(x + w * 0.66, y + 36, 1, v["m3_len"], v["bed_h"])


step_page(4, "step4", [("hexkey", "2.5")], [(5, 8), (6, 8), (1, 8)], under_view, 260)


# ---- 5 rod and keys
def key_order(x, y, w, h):
    s = (w - 40) / v["W"]
    x0 = x + 20
    yr = y + h - 30  # the rod
    for i in range(10):
        kx = x0 + v[f"key_x({i})"] * s
        L = v[f"key_l({i})"] * (h - 46) / max(v[f"key_l({j})"] for j in range(10))
        c.setLineWidth(0.8)
        c.setFillColor(KEY_C)
        c.rect(kx, yr - L, v["kw"] * s, L, fill=1)
        c.rect(kx + v["kw"] * s, yr - 4, (v["pitch"] - v["kw"]) * s, 8, fill=1)  # boss, right side
        f = i if i < 5 else 9 - i
        font(11)
        c.setFillGray(0)
        c.drawCentredString(kx + v["kw"] * s / 2, yr - L + 6, FINGER_ID[f])
    mx = x0 + v["mid_x"] * s
    c.setFillColor(PETG_C)
    c.rect(mx, yr - 12, v["mid_w"] * s, 24, fill=1)
    font(11)
    c.setFillGray(0)
    c.setFillColor(white)
    c.drawCentredString(mx + v["mid_w"] * s / 2, yr + 3, "M")
    c.setFillColor(black)
    c.setLineWidth(2.5)
    c.setStrokeColor(HexColor("#7d8794"))
    c.line(x0 - 14, yr, x0 + v["W"] * s + 14, yr)
    c.setStrokeColor(black)
    c.setLineWidth(2.4)
    wire((x0 - 4, yr + 14), (x0 + 60, yr + 14))
    poly([(x0 + 60, yr + 18), (x0 + 68, yr + 14), (x0 + 60, yr + 10)], fill=1)


step_page(5, "step5", ["cutters", "glue"], [(16, 1), (7, 2)], key_order, 200)

# ---- 6 board, standoffs, jack
step_page(6, "step6", [("hexkey", "2.5"), "iron"], [(14, 4), (3, 4), (6, 4), (4, 4), (13, 1)])

# ---- wiring: the perfboard
tool("iron", M + badge(6) + 16, PH - M - 46, 40)
# Nano, top view, USB at the top
nx, ny, pitch = PW / 2 - 40, PH - M - 120, 15.5
left = ["D13", "3V3", "AREF", "A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "+5V", "RST", "GND", "VIN"]
right = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2", "GND", "RST", "RX0", "TX1"]
c.setLineWidth(1)
c.setFillColor(NANO)
c.rect(nx, ny - 15 * pitch, 80, 15 * pitch + 14, fill=1)
c.setFillColor(STEEL_C)
c.rect(nx + 26, ny + 4, 28, 16, fill=1)  # USB
font(8)
c.setFillColor(white)
c.drawCentredString(nx + 40, ny - 8 * pitch, "NANO")
c.drawCentredString(nx + 40, ny - 8 * pitch - 10, "33 BLE")
pin = {}
for i, (a, b) in enumerate(zip(left, right)):
    yy = ny - i * pitch
    for name, px, side in ((a, nx + 8, -1), (b, nx + 72, 1)):
        c.setFillColor(BRASS)
        c.circle(px, yy, 2.5, fill=1)
        c.setFillColor(white)
        font(6.5, False)
        c.drawString(px + 6 if side < 0 else px - 6 - c.stringWidth(name, "Helvetica", 6.5), yy - 2, name)
        pin.setdefault(name, (px, yy, side))
used = {f"D{n}": f"D{n}" for n in range(2, 13)}
for name in used:
    px, py, _ = pin[name]
    dot(px, py)
    wire((px, py), (nx + 80 + 40, py), col=SIG)
    flag(nx + 80 + 40, py, name)
# right GND: the three button GND wires; left GND: ground
rg = (nx + 72, ny - 11 * pitch)
dot(*rg)
wire(rg, (nx + 80 + 40, rg[1]))
flag(nx + 80 + 40, rg[1], "GND ×3")
lg = (nx + 8, ny - 13 * pitch)
dot(*lg)
wire(lg, (nx - 20, lg[1]), (nx - 20, lg[1] - 12))
ground(nx - 20, lg[1] - 12)
# pedal header: 3V3, A1, GND
hx, hy = nx - 150, ny - 60
for k, name in enumerate(["3V3", "A1", "GND"]):
    py = hy - k * 16
    c.setLineWidth(0.8)
    c.setFillColor(DARK)
    c.rect(hx - 5, py - 5, 10, 10, fill=1)
    c.setFillColor(BRASS)
    c.circle(hx, py, 1.6, fill=1)
    font(6.5, False)
    c.setFillGray(0)
    c.drawRightString(hx - 8, py + 6, name)
    if name == "GND":
        wire((hx, py), (hx - 25, py), (hx - 25, py - 20))
        ground(hx - 25, py - 20)
    else:
        px, ppy, _ = pin[name]
        dot(px, ppy)
        wire((hx, py), (hx + 50 + k * 8, py), (hx + 50 + k * 8, ppy), (px, ppy), col=wire_col(name))
tag(hx, hy + 12, 12)
# output filter: D13 -> 1k -> 10n -> 10k -> 1n -> 10u -> 47k/1.5k -> jack
fx, fy = M + 20, ny - 15 * pitch - 120
d13 = pin["D13"]
dot(d13[0], d13[1])
wire((d13[0], d13[1]), (nx - 12, d13[1]), (nx - 12, ny + 30), (fx, ny + 30), (fx, fy), col=AUDIO)
xs = [fx, fx + 80, fx + 160, fx + 240, fx + 330, fx + 420]
resistor(xs[0], fy, xs[1], fy, "1 kΩ")
resistor(xs[1], fy, xs[2], fy, "10 kΩ")
capacitor(xs[2], fy, xs[3], fy, "10 µF")
resistor(xs[3], fy, xs[4], fy, "47 kΩ")
wire((xs[4], fy), (xs[5], fy), col=AUDIO)
for xx, part_, lab in ((xs[1], capacitor, "10 nF"), (xs[2], capacitor, "1 nF"), (xs[4], resistor, "1.5 kΩ")):
    dot(xx, fy)
    part_(xx, fy, xx, fy - 60, lab)
    ground(xx, fy - 60)
# jack: tip and ring together, sleeve to ground
jx = xs[5]
c.setLineWidth(1)
c.setFillColor(DARK)
c.rect(jx, fy - 30, 40, 50, fill=1)
font(7, False)
c.setFillColor(white)
c.drawString(jx + 4, fy + 8, "T")
c.drawString(jx + 4, fy - 2, "R")
c.drawString(jx + 4, fy - 22, "S")
wire((jx, fy + 10), (jx - 8, fy + 10), (jx - 8, fy), col=AUDIO)
wire((jx, fy), (jx - 8, fy), col=AUDIO)
wire((jx, fy - 20), (jx - 10, fy - 20), (jx - 10, fy - 60))
ground(jx - 10, fy - 60)
tag(jx + 20, fy + 26, 13)
c.showPage()

# ---- 7 deck: no glue
step_page(7, "step7", ["noglue"])


# ---- 8 pedal base: two layers, flutes crossed
def flutes(x, y, w, h):
    for k, (dx, dy, horiz) in enumerate(((0, 0, True), (60, 30, False))):
        bx, by, bw, bh = x + w / 2 - 120 + dx, y + 30 + dy, 180, 110
        c.setLineWidth(1)
        c.setFillColor(CARD_C)
        c.rect(bx, by, bw, bh, fill=1)
        c.setStrokeColor(HexColor("#8a6534"))
        c.setLineWidth(0.6)
        if horiz:
            for t in range(8, int(bh), 8):
                c.line(bx, by + t, bx + 30, by + t)
        else:
            for t in range(8, int(bw), 8):
                c.line(bx + t, by + bh - 30, bx + t, by + bh)
        c.setStrokeColor(black)
    tool("glue", x + 30, y + h / 2 - 20, 40)


step_page(8, "step8", ["glue"], (), flutes, 190)
step_page(9, "step9", [("hexkey", "2.5")], [(5, 4), (6, 4), (2, 4), (15, 6)],
          lambda x, y, w, h: joint(x + w * 0.42, y + 30, 2, v["pb_t"] + 10, 12, slot=True), 270)
step_page(10, "step10", [("spanner", "7"), ("hexkey", "3")], [(9, 1), (10, 1), (8, 1)])


# ---- 11 pot and cable
def pot_wiring(x, y, w, h):
    # the pot from behind, lugs down
    px, py = x + 90, y + h / 2 + 10
    c.setLineWidth(1)
    c.setFillColor(STEEL_C)
    c.circle(px, py, 40, fill=1)
    for k, name in enumerate(["GND", "A1", "3V3"]):
        lx = px + (k - 1) * 26
        c.setFillColor(STEEL_C)
        c.rect(lx - 4, py - 62, 8, 22, fill=1)
        wire((lx, py - 62), (lx, py - 75 - k * 12), (x + 220, py - 75 - k * 12), col=wire_col(name))
        flag(x + 220, py - 75 - k * 12, name)
    # its sweep, with the pedal's swing turned to the middle of it
    dx, dy, r = x + w - 120, y + h / 2, 60
    c.setLineWidth(1)
    p = c.beginPath()
    p.arc(dx - r, dy - r, dx + r, dy + r, -60, 300)
    c.drawPath(p)
    sw = v["heel_down + toe_down"]
    c.setFillColor(ACCENT)
    p = c.beginPath()
    p.moveTo(dx, dy)
    p.arcTo(dx - r, dy - r, dx + r, dy + r, 90 - sw / 2, sw)
    p.close()
    c.drawPath(p, fill=1)
    tool_ok(dx - 7, dy - 30)
    for k in range(3):
        ziptie(x + 300 + k * 18, y + 30)


step_page(11, "step11", [("spanner", ""), "iron", "glue"], [(12, 1), (17, 3)], pot_wiring, 220)

# done: plug in
picture("hero", M, M + 120, PW - 2 * M, PH - 2 * M - 120)
tool("laptop", M + 40, M + 20, 70, "USB")
c.setFont("Courier", 12)
c.drawString(M + 140, M + 50, "pio run")
c.showPage()
c.save()
print("wrote out/instructions.pdf")
