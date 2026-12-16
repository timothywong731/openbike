"""Hungerford's lattice trusses around the existing railways.json tracks and girders.
The deck datum and outer truss positions are EA 1 m DSM sections. See content/landmarks/SOURCES.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh
from _bridges_river import build, pier

NAME = "hungerford-bridge"
FINISH = {"hf-iron": "56565a", "hf-edge": "77797c", "hf-masonry": "967464", "hf-stone": "ada599"}
PIERS = (-117, -65, -13, 39, 91, 143)


def hungerford():
    m = KitMesh()
    # Leave the rails, ballast and signals to the railway layer.
    m.box(2.4, 0, 11.09, 30.8, 320, .78, "hf-iron")
    for x in (-12.7, 2.3, 17.5):
        for h in (12.22, 16.02):
            m.box(x, 0, h - .24, .55, 319.9, .48, "hf-edge")
        for a, b in zip((-160, *PIERS), (*PIERS, 160)):
            count = 2 * round((b - a) / 8)
            for i in range(count):
                y = a + i * (b - a) / count
                z = 12.22 if i % 2 == 0 else 16.02
                m.beam((x, y, z), (x, y + (b - a) / count, 28.24 - z), .19, "hf-iron", 4)
            m.box(x, a + .2, 12.30, .48, .54, 3.64, "hf-iron")
    for y in PIERS:
        pier(m, y, 2.3, -13.6, 18.5, 1.8, 1.7, 7.6, "hf-masonry", .45)
        pier(m, y, 2.1, -13.45, 18.35, 1.9, 7.5, 8, "hf-stone")
        for x in (-11.6, -4.7, 2.4, 9.5, 16.4):
            m.lathe(x, y, [(7.9, 1.28), (10.84, 1.06), (11.24, 1.29)], "hf-iron", 10)
    return m


if __name__ == "__main__":
    build(NAME, hungerford, FINISH)
