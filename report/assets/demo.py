"""Writes demo.json, the opening of the demo song, from songs_short.h: python3 demo.py"""
import json, re
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "autoplay/songs"
frames = [
    (list(map(int, g.split(","))), int(v), int(p))
    for g, v, p in re.findall(r"\{\{([\d,]+)\},(\d+),(\d+)\}", (root / "songs_short.h").read_text())
]
# the first song ends where the 2 s (200 frames) of silence begins
end = next(i for i in range(len(frames)) if all(not any(f[0]) and f[1] == 255 for f in frames[i:i + 200]))
notes, beats = [], 0.0
for line in (root / "daisy_bell_fast.txt").read_text().splitlines():
    w = line.split()
    if w and not line.startswith("#") and w[0] not in ("tempo", "transpose"):
        if w[0] != "rest":
            notes.append((w[1], beats))
        beats += float(w[-1])
spb = 30  # tempo 200
lead = end - round(beats * spb)
assert 0 <= lead < 100, lead
first = [(n, lead + round(b * spb)) for n, b in notes[:4]]
stop = lead + 12 * spb  # "Dai-sy, Dai-sy"
Path(__file__).with_name("demo.json").write_text(json.dumps({"notes": first, "frames": frames[:stop]}))
print(lead, end, stop, first)
