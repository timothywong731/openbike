"""Golden Jubilee footbridges flanking Hungerford. The OSM walks run either side of the railway survey axis.
The decks follow levels.json and the six mast pairs share the railway's pier stations. See content/landmarks/SOURCES.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh
from _bridges_river import build
from bridges_river_hungerford_bridge import PIERS

NAME = "golden-jubilee-bridges"
FINISH = {"gj-white": "efeee4", "gj-tray": "b6bdc2", "gj-wire": "dddeda", "gj-pier": "968e82"}


def jubilee():
    m = KitMesh()
    for side, x, a, b in ((-1, -21, -132, 193), (1, 28.5, -131, 189)):
        mid, length = (a + b) / 2, b - a
        m.box(x, mid, 11.28, 4.7, length, .72, "gj-tray")
        for edge in (x - 2.32, x + 2.32):
            m.box(edge, mid, 10.9, .2, length - .1, 1.22, "gj-white")
            m.box(edge, mid, 13.08, .12, length - .2, .13, "gj-white")
            for y in range(a + 1, b, 3):
                m.box(edge, y, 11.98, .075, .085, 1.18, "gj-tray")
        for y in PIERS:
            base = x - side * 4.7
            m.lathe(base, y, [(1.8, 1.08), (9.9, .87), (10.5, 1.12)], "gj-pier", 10)
            m.box(x - side * 2.2, y, 10.31, 10.2, 1.15, 1.04, "gj-white")
            tip = (x + side * .6, y, 34.0)
            m.beam((base, y, 10.42), tip, .61, "gj-white", 10, tip=.18)
            for direction in (-1, 1):
                for i in range(1, 7):
                    anchor = y + direction * (4 * i - .3)
                    if a < anchor < b:
                        m.beam((tip[0] - side * .06 * i, y, tip[2] - .27 * i),
                               (x + side * 2.32, anchor, 11.83), .062, "gj-wire", 4)
            m.beam((base - side * 4.1, y, 10.74), (tip[0], y, 33.9), .1, "gj-wire", 5)
    return m


if __name__ == "__main__":
    build(NAME, jubilee, FINISH)
