"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "speke-monument"
OSM = "node 158685115"
WALL = "granite"
OUTLINE_BNG = [(526457.7, 180466.7), (526461.5, 180466.7), (526461.5, 180470.5), (526457.7, 180470.5)]
TOPS = {"speke-monument": (34.3, "Estimated 11 m including the pedestal. The narrow obelisk is missing from the DSM.")}
FINISH = {"red": "995f52", "step": "ad887b", "dark": "744c45", "panel": "b07766"}


def build(p):
    from _memwest_kit import KitMesh
    m = KitMesh()
    z = p["ground"]
    for i, w in enumerate((3.8, 3.37, 2.92)):
        m.box(0, 0, p["ground_min"] - .25 + .04 * i, w, w, .56 + i * .17, "step")
    m.rectangular(0, 0, [(z + h, w, w) for h, w in ((.57, 2.54), (.87, 2.54), (1.1, 2.1), (2.6, 2.1),
                                                     (2.8, 2.38), (3, 2.38), (3.15, 2.02))], "dark")
    for s in (-1, 1):
        m.box(0, s * 1.05, z + 1.27, 1.53, .05, 1.1, "panel")
        m.box(s * 1.05, 0, z + 1.27, .05, 1.53, 1.1, "panel")
    m.rectangular(0, 0, [(z + 3.1, 1.56, 1.56), (z + 10.1, .84, .84), (z + 10.95, .04, .04)], "red")
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
