"""Italian Gardens. Four basin rosettes, the round central fountain and the Tazza on the Long Water.
The sites and waterlines are the bounds centres and heights in london_p1/chunks/1053_361/world.json.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import export
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

NAME = "italian-gardens-fountains"
SITE = (526710.8, 180646.2)
BASINS = [(526695.7, 180662.04, 16.24), (526719.6, 180666.03, 16.15), (526701.7, 180625.96, 16.26),
          (526725.74, 180630.11, 16.31), (526710.79, 180646.15, 16.383), (526718.18, 180601.46, 15.39)]


def fountains():
    m = KitMesh()
    for e, n, water in BASINS:
        x, y = e - SITE[0], n - SITE[1]
        tazza = n < 180605
        z = water + (1.7 if tazza else .48)
        m.lathe(x, y, [(water - .88, 1.27), (water + .16, 1.27), (water + .23, .79),
                       (z - .09, .53), (z + .34, 1.55), (z + .48, 1.6)], "stone", 16)
        m.lathe(x, y, [(z + .46, 1.43), (z + .51, 1.43)], "pool", 16)
        for i in range(12):
            a = math.tau * i / 12
            c, s = math.cos(a), math.sin(a)
            m.beam((x + .42 * c, y + .42 * s, z + .48), (x + 1.6 * c, y + 1.6 * s, z + .56),
                   .17, "marble", 6, tip=.09)
        m.lathe(x, y, [(z + .45, .45), (z + .9, .18), (z + 1.14, .31), (z + 1.27, .16)], "marble", 10)
    return m


if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    for k, rgb in (("stone", "d5c9b3"), ("marble", "ece7dc"), ("pool", "71acb2")):
        COLORS[k] = tuple(linear(int(rgb[i:i + 2], 16) / 255) for i in (0, 2, 4))
    export(NAME, fountains(), 5000, 0)
