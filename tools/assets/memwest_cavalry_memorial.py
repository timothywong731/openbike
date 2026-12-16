"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "cavalry-memorial"
OSM = "node 2688373746"
WALL = "limestone"
OUTLINE_BNG = [(528117.4, 180024.6), (528122.4, 180024.6), (528122.4, 180027.6), (528117.4, 180027.6)]
TOPS = {"cavalry-memorial": (25.3, "Estimated from the mounted group and stepped base in Historic England 1278118.")}
FINISH = {"stone": "d4c9b0", "shade": "aa9f90", "bronze": "47544d", "frieze": "626858"}


def build(p):
    from _memwest_kit import KitMesh, horse, put, rider
    m = KitMesh()
    z = p["ground"]
    m.box(0, 0, p["ground_min"] - .25, 5, 3, .77, "shade")
    m.rectangular(0, 0, [(z + .25, 4.75, 2.8), (z + .48, 4.75, 2.8), (z + .7, 4.36, 2.38),
                         (z + 1.9, 4.36, 2.38), (z + 2, 4.53, 2.54)], "stone")
    m.box(0, 0, z + 1.95, 4.35, 2.27, .57, "bronze")
    for i in range(-5, 6):
        for s in (-1, 1):
            m.beam((i * .37 - .12, s * 1.135, z + 2.21), (i * .37 + .11, s * 1.135, z + 2.28), .095, "frieze", 5)
            m.beam((i * .37 + .08, s * 1.14, z + 2.27), (i * .37 + .14, s * 1.14, z + 2.4), .052, "frieze", 5)
    # Coiled dragon and the helmeted rider.
    m.lathe(0, -.26, [(z + 2.44, .53), (z + 2.73, .42), (z + 2.83, .21)], "bronze", 9)
    m.beam((.19, -.3, z + 2.6), (1.3, -.64, z + 2.83), .22, "bronze", 7, tip=.09)
    m.beam((1.28, -.63, z + 2.81), (1.56, -.62, z + 2.68), .14, "bronze", 5, tip=.07)
    group = horse("bronze", gait="climb")
    rider(group, "bronze", hat="helm", cloak=True, right=[(.19, 0, 2.05), (.42, .05, 2.22), (.39, .16, 2.53)])
    group.beam((.39, .16, 2.49), (.39, .35, 3.1), .035, "bronze", 4, tip=.009)
    put(m, group, -math.pi / 2, -.13, .15, z + 2.51, 1.2)
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
