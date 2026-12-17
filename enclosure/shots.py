"""OpenSCAD renders and values for guide.py and instructions.py."""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

SCAD = ["openscad", "--hardwarnings", "--render", "--colorscheme=Tomorrow"]
FIT = ["--autocenter", "--viewall"]


def render(out, name, spec):
    """spec = (file, camera, (w, h), defines). A 3-number camera is a view angle
    fitted to the part; a 7-number one is an exact camera."""
    file, cam, (w, h), defs = spec
    args = SCAD + [f"--imgsize={w},{h}"]
    if cam.count(",") == 6:
        args += [f"--camera={cam}"]
    else:
        args += FIT + [f"--camera=0,0,0,{cam},0"]
    for k, v in defs.items():
        args += [f"{k}={v}"] if k.startswith("--") else ["-D", f"{k}={v}"]
    path = f"{out}/{name}.png"
    r = subprocess.run(args + ["-o", path, file], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{name}: {r.stderr}")
    return path


def render_all(out, shots):
    os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        return dict(zip(shots, pool.map(lambda n: render(out, n, shots[n]), shots)))


def scad_values(out, *names):
    """Values from params.scad (expressions allowed), so the text quotes the real dimensions."""
    os.makedirs(out, exist_ok=True)
    code = "include <../../params.scad>\n" + "".join(f'echo(str("{n}=", {n}));\n' for n in names)
    open(f"{out}/values.scad", "w").write(code)
    subprocess.run(["openscad", "-o", f"{out}/values.echo", "--export-format", "echo",
                    f"{out}/values.scad"], check=True, capture_output=True)
    found = dict(re.findall(r'ECHO: "(.+?)=(.*)"', open(f"{out}/values.echo").read()))
    return {n: float(found[n]) for n in names}
