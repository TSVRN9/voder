"""Pack every laser panel, with its copies, onto laser-bed-sized sheets: out/sheet1.svg, ...
Cut lines are 0.01 mm hairlines. Panels come from `make` (already grown by kerf / 2).
Every sheet goes in with its flutes running left-right; each panel is turned so its
flutes run the stiff way: along the span for the base and deck, up-down in the walls,
and crossed between the two pedal base layers."""
import re

bed = [float(v) for v in re.search(r"laser_bed = \[(\d+), (\d+)\]", open("params.scad").read()).groups()]
# per copy: turn it 90 degrees on the sheet? (panel x is across the console, y is up or back)
TURN = {"base": [False], "cheek": [True, True], "deck": [False], "lip": [True], "rail": [True],
        "pedal_base": [False, True]}
m, g = 3, 3  # margin to the bed edge, gap between panels

parts = []
for name, turns in TURN.items():
    svg = open(f"out/{name}.svg").read()
    x0, y0, w, h = map(float, re.search(r'viewBox="([^"]+)"', svg).group(1).split())
    paths = re.findall(r'<path d="([^"]+)"', svg)
    parts += [(name, (x0, y0, w, h), paths, rot) for rot in turns]

# first fit, biggest first
parts.sort(key=lambda p: -p[1][2] * p[1][3])
sheets = []  # each: list of shelves [y, height, x_next, placed]
for name, (x0, y0, w, h), paths, rot in parts:
    pw, ph = (h, w) if rot else (w, h)
    assert pw <= bed[0] - 2 * m and ph <= bed[1] - 2 * m, f"{name} ({pw} x {ph}) is bigger than the laser bed"
    for shelves in sheets:
        # a sheet's last shelf may grow taller, up to the bed's edge
        shelf = next((s for s in shelves if s[2] + pw <= bed[0] - m and
                      (ph <= s[1] or (s is shelves[-1] and s[0] + ph <= bed[1] - m))), None)
        if shelf:
            shelf[1] = max(shelf[1], ph)
        if shelf is None and shelves[-1][0] + shelves[-1][1] + g + ph <= bed[1] - m:
            shelf = [shelves[-1][0] + shelves[-1][1] + g, ph, m, []]
            shelves.append(shelf)
        if shelf:
            break
    else:
        shelf = [m, ph, m, []]
        sheets.append([shelf])
    X, Y = shelf[2], shelf[0]
    # OpenSCAD's coordinates sit inside its viewBox; move that box's corner to (X, Y)
    t = f"translate({X + y0 + h:.3f},{Y - x0:.3f}) rotate(90)" if rot else f"translate({X - x0:.3f},{Y - y0:.3f})"
    shelf[3].append((name, t, paths, (X, Y, X + pw, Y + ph)))
    shelf[2] = X + pw + g

for i, shelves in enumerate(sheets, 1):
    placed = [p for s in shelves for p in s[3]]
    for a in placed:  # self-check: on the bed, nothing overlapping
        bx = a[3]
        assert bx[0] >= 0 and bx[1] >= 0 and bx[2] <= bed[0] and bx[3] <= bed[1], f"{a[0]} is off sheet {i}"
        assert not any(b is not a and bx[0] < b[3][2] and b[3][0] < bx[2] and bx[1] < b[3][3] and b[3][1] < bx[3]
                       for b in placed), f"{a[0]} overlaps another panel on sheet {i}"
    body = "".join(f'<g id="{name}" transform="{t}">' +
                   "".join(f'<path d="{d}" stroke="black" fill="none" stroke-width="0.01"/>' for d in paths) +
                   "</g>\n" for name, t, paths, _ in placed)
    open(f"out/sheet{i}.svg", "w").write(
        '<?xml version="1.0" standalone="no"?>\n'
        f'<svg width="{bed[0]:g}mm" height="{bed[1]:g}mm" viewBox="0 0 {bed[0]:g} {bed[1]:g}" '
        f'xmlns="http://www.w3.org/2000/svg" version="1.1">\n{body}</svg>\n')
    print(f"out/sheet{i}.svg: {', '.join(p[0] for p in placed)}")
