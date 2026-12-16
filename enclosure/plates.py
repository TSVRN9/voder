"""Pack every printed part, with its copies, into out/plates.3mf, one PrusaSlicer bed per plate."""
import re
import sys
import zipfile

bed = [float(v) for v in re.search(r"print_bed = \[(\d+), (\d+)\]", open("params.scad").read()).groups()]
# PrusaSlicer 2.9 multi-bed: bed 1 sits one bed + gap to the right of bed 0 (MultipleBeds::bed_gap)
stride = bed[0] + 100
m, g = 5, 6  # margin to the bed edge, gap between parts

keys = [f"key_{f}" for f in ("pinky", "ring", "middle", "index", "thumb") for _ in (0, 1)]
# plate: [(part, (x, y) of its lower-left corner, or None to follow the previous part in a row)]
plates = [
    [("treadle", (m, (bed[1] - 215) / 2)), ("wrist_bar", (112, m)), ("center_block", (112, m + 27 + g)),
     ("pedal_cheek_left", None), ("pedal_cheek_right", None)],
    [(k, (m, m) if i == 0 else None) for i, k in enumerate(keys)]
    + [("switch_bed", (m, 113)), ("switch_bed", None)],
]
# `python3 plates.py 2` writes just plate 2 to out/plate2.3mf
pick = [int(a) for a in sys.argv[1:]] or range(1, len(plates) + 1)
out = "out/plates.3mf" if len(sys.argv) == 1 else f"out/plate{''.join(sys.argv[1:])}.3mf"
plates = [plates[i - 1] for i in pick]
support = {"treadle"}  # support from the bed only, under the side axle


def load(name):
    pts = [tuple(map(float, l.split()[1:])) for l in open(f"out/{name}.stl") if l.lstrip().startswith("vertex")]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    ids, verts, tris = {}, [], []
    for i in range(0, len(pts), 3):
        t = []
        for p in pts[i:i + 3]:
            p = (p[0] - lo[0], p[1] - lo[1], p[2] - lo[2])
            if p not in ids:
                ids[p] = len(verts)
                verts.append(p)
            t.append(ids[p])
        tris.append(t)
    return verts, tris, [hi[i] - lo[i] for i in range(3)]


meshes = {n: load(n) for n in {p for plate in plates for p, _ in plate}}
items, boxes = [], []
for b, plate in enumerate(plates):
    x = y = 0
    for name, at in plate:
        size = meshes[name][2]
        x, y = at if at else (x + g, y)
        box = (x, y, x + size[0], y + size[1])
        assert box[0] >= 0 and box[1] >= 0 and box[2] <= bed[0] and box[3] <= bed[1], f"{name} is off plate {b + 1}"
        assert not any(o[0] == b and box[0] < o[3] and o[1] < box[2] and box[1] < o[4] and o[2] < box[3]
                       for o in boxes), f"{name} overlaps another part on plate {b + 1}"
        boxes.append((b,) + box)
        items.append((name, x + b * stride, y))
        x += size[0]

objs, cfg = [], []
for i, (name, x, y) in enumerate(items, 1):
    verts, tris, _ = meshes[name]
    v = "".join(f'<vertex x="{p[0] + x:.4f}" y="{p[1] + y:.4f}" z="{p[2]:.4f}"/>' for p in verts)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
    objs.append(f'<object id="{i}" type="model" name="{name}"><mesh><vertices>{v}</vertices>'
                f'<triangles>{t}</triangles></mesh></object>')
    extra = ('<metadata type="object" key="support_material" value="1"/>'
             '<metadata type="object" key="support_material_buildplate_only" value="1"/>') if name in support else ""
    cfg.append(f'<object id="{i}" instances_count="1"><metadata type="object" key="name" value="{name}"/>{extra}'
               f'<volume firstid="0" lastid="{len(tris) - 1}"><metadata type="volume" key="name" value="{name}"/>'
               f'</volume></object>')

model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
         'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
         'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">'
         '<metadata name="slic3rpe:Version3mf">1</metadata>'
         f'<resources>{"".join(objs)}</resources><build>'
         + "".join(f'<item objectid="{i}"/>' for i in range(1, len(items) + 1)) + "</build></model>")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", model)
    z.writestr("Metadata/Slic3r_PE_model.config", f'<?xml version="1.0" encoding="UTF-8"?>\n<config>{"".join(cfg)}</config>')
print(f"{out}: {len(items)} parts on {len(plates)} plates")
