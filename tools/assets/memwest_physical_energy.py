"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "physical-energy"
OSM = "node 5354727053"
WALL = "granite"
OUTLINE_BNG = [(526523.3, 180218.4), (526526.3, 180218.4), (526526.3, 180223.4), (526523.3, 180223.4)]
TOPS = {"physical-energy": (29.7, "Estimated from an oversized bronze horse and rider on a two-metre plinth.")}
FINISH = {"plinth": "a39889", "bronze": "46534b", "rim": "7b736b"}


def build(p):
    from _memwest_kit import KitMesh, horse, put, rider
    m = KitMesh()
    z = p["ground"]
    m.box(0, 0, p["ground_min"] - .2, 3, 5, .61, "rim")
    m.rectangular(0, 0, [(z + .24, 2.7, 4.7), (z + .53, 2.4, 4.42), (z + 1.87, 2.4, 4.42),
                         (z + 2.04, 2.68, 4.7)], "plinth")
    m.box(0, 0, z + 2, 1.6, 4.1, .17, "bronze")
    group = horse("bronze", gait="rear")
    rider(group, "bronze", hat=None, seat_z=1.8, right=[(.21, 0, 2.3), (.48, .2, 2.47), (.04, .15, 2.59)])
    put(m, group, math.pi, 0, 0, z + 2.15, 1.69)
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
