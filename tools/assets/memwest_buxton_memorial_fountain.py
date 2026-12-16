"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "buxton-memorial-fountain"
OSM = "node 381106509"
WALL = "limestone"
OUTLINE_BNG = [(530275.15, 179132.2), (530274.49, 179133.79), (530272.9, 179134.45), (530271.31, 179133.79), (530270.65, 179132.2), (530271.31, 179130.61), (530272.9, 179129.95), (530274.49, 179130.61)]
TOPS = {"buxton-memorial-fountain": (16.15, "Estimated spire height from the proportions of the octagonal Gothic pavilion.")}
FINISH = {"stone": "e1ccb0", "shaft": "965748", "basin": "847679", "teal": "346974", "gold": "daa350", "blue": "415484"}


def build(p):
    from _memwest_kit import KitMesh
    m = KitMesh()
    g = p["ground"]
    m.lathe(0, 0, [(p["ground_min"] - .29, 2.25), (g + .17, 2.25), (g + .19, 2.1), (g + .34, 2.1)], "stone", 8)
    m.lathe(0, 0, [(g + .32, .39), (g + 1.8, .19), (g + 2.17, .03)], "shaft", 8)
    for i in range(4):
        t = i * math.pi / 2
        m.lathe(.63 * math.cos(t), .63 * math.sin(t), [(g + .3, .18), (g + .89, .14), (g + 1.18, .41),
                                                        (g + 1.28, .42)], "basin", 10)
    for i in range(8):
        def at(u, h, r=1.77):
            t = (i + u) * math.pi / 4
            return r * math.cos(t), r * math.sin(t), g + h
        x, y, _ = at(0, 0)
        m.lathe(x, y, [(g + .31, .26), (g + .84, .26), (g + .99, .16), (g + 3.1, .16),
                       (g + 3.23, .25), (g + 3.4, .25)], "shaft", 8)
        for side in (-1, 1):
            t = .5 + .5 * side
            m.beam(at(t, 3.31, 1.77 + side * .025), at(.5 + .37 * side, 3.93), .155, "stone", 6)
            m.beam(at(.5 + .37 * side, 3.9), at(.5, 4.54), .15, "stone", 6)
        m.beam(at(0, 3.32, 1.91), at(0, 5.78, 1.91), .1, "stone", 8, tip=.045)
        m.beam(at(0, 4.89, 2.02), at(0, 10.37, .22), .056, "gold", 5)
    m.lathe(0, 0, [(g + 4.38, 1.9), (g + 4.69, 2.05), (g + 4.87, 2.06)], "stone", 8)
    for i in range(8):
        h, r = 4.84 + i * .69, 2.02 - i * .225
        m.lathe(0, 0, [(g + h, r), (g + h + .71, r - .24)], ("blue", "teal", "shaft", "teal")[i % 4], 8)
    m.lathe(0, 0, [(g + 10.3, .14), (g + 10.78, .09), (g + 10.99, .22), (g + 11.6, .015)], "gold", 8)
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
