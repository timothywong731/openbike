"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "queen-elizabeth-gate"
OSM = "way 1267571368"
WALL = "steel"
OUTLINE_BNG = [(528322.09, 179981.11), (528342.58, 179959.38), (528343.08, 179959.85), (528322.59, 179981.59)]
TOPS = {"queen-elizabeth-gate": (23.55, "Estimated screen height above the Park Lane entrance. The DSM catches the trees.")}
FINISH = {"blue": "416282", "green": "4b8b7b", "gold": "d4a450", "iron": "424861", "silver": "dad4be"}


def build(p):
    from _memwest_kit import KitMesh, put
    gate = KitMesh()
    z = p["ground"]
    # Leave the mapped crossing through the open west leaf clear for the ride.
    for a, b in ((-14.9, -6.9), (-1.25, 14.8)):
        for end in (a, b):
            gate.lathe(end, 0, [(z - .48, .2), (z + .34, .18), (z + 3.47, .12), (z + 3.7, .04)], "iron", 8)
        gate.box((a + b) / 2, 0, z + .22, b - a, .12, .13, "iron")
        count = round((b - a) / .34)
        for i in range(1, count):
            x = a + (b - a) * i / count
            h = 2.8 + .44 * math.cos(.8 * x) + .19 * math.cos(2.4 * x)
            col = ("blue", "green", "gold", "iron")[i % 4]
            gate.beam((x, 0, z + .3), (x, 0, z + h), .044, col, 5)
            gate.beam((x, 0, z + h - .06), (x + .28, 0, z + h + .55), .1, col, 5, tip=.019)
        for k in range(2):
            def wave(x):
                return x, .065, z + 1.47 + k * .65 + .43 * math.sin(x * 1.3 + k)
            for i in range(count):
                gate.beam(wave(a + (b - a) * i / count), wave(a + (b - a) * (i + 1) / count), .053, ("gold", "green")[k], 5)
    # Opposed lion and unicorn in the central screen, drawn as open metalwork.
    for s, col in ((-1, "gold"), (1, "silver")):
        def pt(x, h):
            return 5.2 + s * x, -.14, z + h
        gate.beam(pt(1.95, 1.56), pt(1.14, 3.21), .35, col, 7, tip=.26)
        gate.beam(pt(1.25, 3.05), pt(.94, 3.82), .22, col, 7, tip=.3)
        gate.beam(pt(.99, 3.8), pt(.44, 3.58), .26, col, 7, tip=.14)
        gate.beam(pt(1.87, 1.74), pt(2.52, .48), .15, col, 6, tip=.09)
        gate.beam(pt(1.32, 2.91), pt(.16, 3.23), .13, col, 6, tip=.075)
        gate.beam(pt(1.9, 1.7), pt(2.8, 2.54), .095, col, 6, tip=.04)
        if s == 1:
            gate.beam(pt(.94, 3.89), pt(.23, 4.93), .1, "gold", 6, tip=.012)
        else:
            for i in range(7):
                t = i * .48
                gate.beam(pt(1, 3.72), pt(1 + .68 * math.sin(t), 3.72 + .72 * math.cos(t)), .14, col, 5, tip=.045)
    m = KitMesh()
    put(m, gate, math.radians(-46.7), 0, 0)
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
