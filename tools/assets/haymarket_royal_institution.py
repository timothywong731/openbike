"""The Royal Institution, 21 Albemarle Street (house of 1756; Lewis Vulliamy's front, 1838; Historic England 1066521, grade I; OSM
way 128812567).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/haymarket_royal_institution.py

Vulliamy's rendered front to Albemarle Street, regularised to thirteen bays: a screen of fourteen giant engaged Corinthian columns on
low pedestals running through all three storeys, the sash windows of each storey between them, the plain central square-headed
doorway with its cornice on consoles, and over it all a deep crowning entablature with a projecting cornice and a blocking course;
a slate roof behind.

Built in the building's axis frame (u 34 degrees north of east, so the Albemarle Street front faces -u; v along the street; z metres
OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the pavement 21.2-21.7 m OD; the cornice and blocking course
36-38.4; the roof's ridge and chimneys 40-41.6. The survey's top (45.0) is the taller neighbour at the south end, so TOPS cites the
ridge. The front wall stands 80 cm inside the OSM outline so the half-columns, their pedestals and the cornice stay inside it. The
column and window sizes are stylised, after the list entry's description. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _haymarket_kit import (box, course, door, feat, gable_y, giant, grow, guard, plinth, rect, run, to_uv, turn,   # noqa: E402
                            window)
from city_landmarks import clip   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-institution"
INSCRIPTIONS = {}
TOPS = {"royal-institution": (41.4, "EA 1 m LiDAR DSM: the roof's ridge 40-41.6 m OD inside the outline; the survey's 45.0 m is "
                                    "the taller neighbour at the south end")}
FINISH = {"ri-render": "e4d8c0", "ri-shade": "cfc3aa", "ri-trim": "ede3cf", "ri-slate": "897f80"}
RENDER, SHADE, TRIM, SLATE = FINISH
TH = math.radians(34)
G = 21.45
FU = -8.3                      # the front wall
VC, P = -.45, 3.3              # the front's centre line and the columns' pitch
COLS = [VC + P * (k - 6.5) for k in range(14)]
ENT = 34.6                     # the capitals' top, under the entablature
W = math.pi


def build(p):
    m = KitMesh()
    ring = to_uv(p["outline"], TH)
    walls = clip(grow(ring, -.3), lambda q: q[0] - FU)
    plinth(m, ring, p["ground_min"] - .3, G + .2, SHADE)
    plinth(m, walls, G + .15, ENT + .02, RENDER)
    # the screen: fourteen giant engaged Corinthian columns on their pedestals
    for v in COLS:
        box(m, FU - .72, FU + .3, v - .74, v + .74, G + .18, G + 1.35, TRIM)
        box(m, FU - .77, FU + .24, v - .78, v + .78, G + 1.3, G + 1.5, TRIM)
        giant(m, FU - .02, v, G + 1.48, ENT, .62, RENDER, TRIM, 12)
    # the windows of three storeys between the columns, the central doorway
    for k in range(13):
        v = VC + P * (k - 6)
        if k == 6:
            door(m, (FU, v), W, 1.05, G + .25, 25.4, "square", TRIM)
            for a in (-.75, .75):                                                     # the consoles
                feat(m, (FU, v), W, rect(a - .14, a + .14, 25.0, 25.9), -.05, .36, TRIM)
            feat(m, (FU, v), W, rect(-.95, .95, 25.9, 26.25), -.05, .45, TRIM)
        else:
            window(m, (FU, v), W, 1.1, 22.9, 25.4, "square", TRIM, fw=.13, lights=2)
        window(m, (FU, v), W, 1.2, 26.8, 30.4, "square", TRIM, fw=.14, lights=2)
        window(m, (FU, v), W, 1.1, 31.5, 33.7, "square", TRIM, fw=.13, lights=2)
    # the deep crowning entablature right round the front: architrave, frieze, the projecting cornice, the blocking course
    for z0, z1, d, c in ((ENT - .02, 35.3, .66, TRIM), (35.25, 36.4, .58, RENDER), (36.35, 36.75, .7, TRIM), (36.7, 37.35, .8, TRIM),
                         (37.3, 38.1, .3, RENDER)):
        box(m, FU - d, FU + 1.0, COLS[0] - .9, COLS[-1] + .9, z0, z1, c)
    course(m, walls, ENT - .03, 38.05, .02, RENDER)
    # the slate roof and the chimney stacks
    gable_y(m, -21.9, 21.0, FU + .6, 9.0, 38.0, 41.4, SLATE, ov=-.2)
    for v in (-12.0, 12.0):
        box(m, -2.2, -.8, v - .6, v + .6, 39.0, 41.0, SHADE)
        box(m, -2.3, -.7, v - .7, v + .7, 40.95, 41.25, TRIM)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
