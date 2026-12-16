"""The statue of Winston Churchill, Parliament Square (Ivor Roberts-Jones, 1973; Historic England 1392374, grade II; OSM node
347142989, height 3.7). A node, not a chunk building: sited by heritage.json alone, replacing no footprint.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_churchill_statue.py

The list entry: a darkly patinated bronze statue, 12 ft (3.66 m), markedly over life size, of a powerful, stocky figure in a naval
greatcoat leaning informally on a stick, gazing towards the Houses of Parliament, on a roughly square white stone plinth 8 ft
(2.44 m) high with CHURCHILL carved along the top of its front. Here: a low step on a 3 m square about the node, the plinth and its
capping, and the figure, stylised and faceted (controller ruling R5, no image pipeline), its right hand on the stick. The plinth's
plan is not published: it is drawn 2.6 m square, to the statue's scale. The lettering is not modelled.

Heights: the square's grass at 5.35 m OD (EA 1 m LiDAR DTM); the DSM's cells miss the statue, so the top is cited (TOPS): 5.35 m OD
plus 2.44 m plus 3.66 m. Facing: bearing 110 degrees, toward the Palace of Westminster across the square (the list entry gives no
bearing). The lane rule: Great George Street's centreline runs 10.9 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, person, plinth, put, run   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "churchill-statue"
INSCRIPTIONS = {}
G = 5.35                   # the square's grass (DTM median)
TOPS = {"churchill-statue": (11.45, "Historic England list entry 1392374: the statue 12 ft (3.66 m) on a plinth 8 ft (2.44 m) "
                                    "high; the square at 5.35 m OD (EA LiDAR DTM); the DSM misses the statue")}
FINISH = {"wc-stone": "ddd6c8", "wc-shade": "c4bcae", "wc-bronze": "59504e"}
STONE, SHADE, BRONZE = FINISH
STREET = 5.4               # Great George Street's carriageway (the graph's road height)
FACE = math.radians(90 - 110)
H = 3.66


def churchill():
    """The figure facing +x, its feet at z 0: the greatcoat to below the knee, the right (-y) hand on the stick."""
    t = person(BRONZE, H, robe=False, arms=((.14, -.22, .36), (.02, .28, .5)))
    k = H / 1.8
    t.lathe(0, 0, [(.3 * k, .3 * k), (.64 * k, .28 * k)], BRONZE, 8)                    # the greatcoat's skirts
    t.beam((.14 * H, -.22 * H, .37 * H), (.2 * H, -.24 * H, .01), .035 * k, BRONZE, 5)   # the stick
    return t


def churchill_statue(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .1, G + .15, SHADE)                       # the step, on the plan
    m2 = KitMesh()
    box(m2, -1.3, 1.3, -1.3, 1.3, G + .13, G + 2.28, STONE)                              # the plinth
    box(m2, -1.36, 1.36, -1.36, 1.36, G + 2.26, G + 2.44, SHADE)                         # its capping
    box(m2, -.8, 1.05, -.95, .8, G + 2.42, G + 2.5, BRONZE)                             # the bronze's own base
    put(m2, churchill(), 0, -.1, 0, G + 2.49)
    put(m, m2, FACE)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, churchill_statue, FINISH)
