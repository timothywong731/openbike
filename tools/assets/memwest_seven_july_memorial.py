"""London park monuments. See content/landmarks/SOURCES.md for the plan, materials and estimated dimensions."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "seven-july-memorial"
OSM = "way 643041333"
WALL = "steel"
OUTLINE_BNG = [(528291.47, 180176.55), (528295.96, 180170.7), (528307.69, 180179.63), (528303.21, 180185.49)]
TOPS = {"seven-july-memorial": (26.12, "Royal Parks, Hyde Park monuments. Each pillar rises 3.5 m above the grass.")}
FINISH = {"steel": "acb3b7", "silver": "d0cebf", "pewter": "878c91"}


def build(p):
    from _memwest_kit import KitMesh, grade, obox
    m = KitMesh()
    a = math.radians(37.3)
    # The four groups follow the long axis of the memorial lawn.
    for offset, rows in ((-6.1, [2, 3, 2]), (-3.7, [2, 2, 2]), (-1.1, [5, 5, 6, 5, 5]), (4.6, [4, 5, 4])):
        for i, count in enumerate(rows):
            for j in range(count):
                u, v = offset + i * 1.08, (j - (count - 1) / 2) * 1.16
                x, y = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
                z = grade(p, x, y)
                obox(m, x, y, .085, .085, p["ground_min"] - .42, z + 3.5, a, ("steel", "silver", "pewter")[(i + j) % 3])
    assert len(m.verts) == 52 * 8
    # The common foundation stays below the lawn.
    obox(m, 0, 0, 7.3, 3.6, p['ground_min'] - .6, p['ground_min'] - .31, a, 'pewter')
    return m


if __name__ == "__main__":
    from _memwest_kit import run
    run(NAME, build, FINISH)
