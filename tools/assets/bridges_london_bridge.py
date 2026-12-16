"""London Bridge (1967-73), the prestressed concrete box-girder bridge the south-bank-bank ride crosses, with its approach viaducts.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_london_bridge.py   (or build_assets.py bridges_london_bridge)

References (content/landmarks/SOURCES.md): OSM way 378493707 (man_made=bridge: the river bridge from station -140 to +141, x -11 to
+21 m), way 1092898595 (the span over Lower Thames Street, +176 to +207) and the London Bridge highway ways (the span over Tooley Street,
-193 to -168); the EA 1 m DSM across the deck (x -12.5 to +19.5: 32 m) and the DTM and the game's terrain under the approaches. Three
spans of prestressed concrete box girders on two slim river piers, the 104 m main span between them; a smooth pale-grey fascia whose
depth swells over the piers in a gentle curve; granite-coloured parapets; the steel barriers set along the kerbs in 2017. Look-only:
Wikimedia Commons and Geograph photographs of the bridge. Nothing is lettered.

Frame: bridges.SPANS["london-bridge"] (bearing 11.08: +y runs north), x across, z m OD. The deck is centred AXIS m east of the ridden
centreline: the ride takes OSM's western carriageway, the bridge's middle is 5 m east of it (OSM's outline, the DSM). Its road
surface is the ridden road (+0.06 m) all the way across. The model runs from the Duke Street Hill junction (-210) to where King William
Street meets the ground (+214), the whole stretch road_structures.MODELLED leaves without a generic deck. Lane rule: the nearest
static part, the western barrier, stands 5.9 m off the centreline; the eastern parapet starts 5 m north of Duke Street Hill.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import TOP, KitMesh, build, ridden, solid, sweep

NAME = "london-bridge"
FINISH = {"lb-concrete": "d6d4cc", "lb-soffit": "c3c0b7", "lb-pier": "bab6ac", "lb-granite": "a9a397", "lb-coping": "bdb7aa",
          "lb-wall": "a0998c", "lb-paving": "c8c2b6", "lb-road": "6c6873", "lb-steel": "9aa1a6"}
AXIS = 4.5                        # the bridge's middle, m east of the ridden centreline
Y0, Y1 = -210.0, 214.0            # Duke Street Hill's junction; King William Street at grade
ABUT = (-140.0, 141.0)            # the river bridge's abutments (OSM)
PIERS = (-51.5, 52.5)             # the main span, 104 m, centred between them
OPENINGS = ((-192.0, -169.0), (176.0, 207.0))   # the approaches' spans over Tooley Street and Lower Thames Street
EAST_FROM = -205.0                # the eastern parapet and barrier stop short of Duke Street Hill (its lane, 6 m south)
SIDES = (-1, 1)


def depth(y):
    """The box girders' depth under the road: 5.4 m over the piers, easing to 2 m at mid span and at the abutments."""
    a, b = PIERS
    if a <= y <= b:
        t = abs(y - (a + b) / 2) / ((b - a) / 2)
        return 1.9 + 3.5 * t ** 2.2
    pier, abut = (a, ABUT[0]) if y < a else (b, ABUT[1])
    t = max(0.0, 1 - abs(y - pier) / abs(abut - pier))
    return 2.0 + 3.4 * t ** 2.5


def london():
    m = KitMesh()
    road = ridden(NAME, {"london-bridge", "king-william-street-b"})
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, 50), ABUT, PIERS, np.linspace(PIERS[0], PIERS[1], 17),
                                   np.linspace(ABUT[0], PIERS[0], 11), np.linspace(PIERS[1], ABUT[1], 11)]))
    X = lambda s, a: AXIS + s * a
    river = lambda y: ABUT[0] <= y <= ABUT[1]
    fascia = lambda y: .25 - depth(y) if river(y) else -1.6

    def run(a0, a1, z0, z1, colour, inset, lo=Y0, hi=Y1):
        for s in SIDES:
            sweep(m, st, road, X(s, a0), X(s, a1), z0, z1, colour, EAST_FROM if s > 0 and lo == Y0 else lo, hi, inset)

    # Deck: the slab, the carriageway, the footways, the fascia, the granite parapets and their coping, and the kerbside barriers.
    sweep(m, st, road, X(-1, 15.4), X(1, 15.4), -1.5, -.05, "lb-soffit", Y0, Y1)
    sweep(m, st, road, X(-1, 10.3), X(1, 10.3), -.1, TOP, "lb-road", Y0, Y1, .03)
    # (the eastern footway, fascia, parapet and barrier start at EAST_FROM: south of it Duke Street Hill's lane runs over the corner)
    run(10.2, 15.45, -.2, .18, "lb-paving", .06)
    run(15.3, 16.0, fascia, .35, "lb-concrete", .09)
    run(15.35, 15.95, .3, 1.05, "lb-granite", .12)
    run(15.28, 16.04, 1.0, 1.15, "lb-coping", .15)
    run(10.45, 10.75, .95, 1.1, "lb-steel", .18)
    run(10.5, 10.7, .38, .48, "lb-steel", .21)
    for s in SIDES:
        for y in np.arange((EAST_FROM if s > 0 else Y0) + 1.5, Y1 - 1, 6.0):
            m.box(X(s, 10.6), y, road(y) + .1, .16, .16, .95, "lb-steel")

    # The box girders under the river spans: inclined webs from the slab down to the curved soffit.
    ys = [y for y in st if ABUT[0] - 1 <= y <= ABUT[1] + 1]
    solid(m, [[(X(-1, 14.6), y, road(y) - .5), (X(1, 14.6), y, road(y) - .5), (X(1, 13.2), y, road(y) - depth(y)),
               (X(-1, 13.2), y, road(y) - depth(y))] for y in ys], "lb-soffit")

    # Two slim river piers with pointed cutwaters, and the abutments.
    for y in PIERS:
        top = road(y) - depth(y) + .1
        plan = [(X(-1, 16.2), y), (X(-1, 13.6), y - 3.0), (X(1, 13.6), y - 3.0), (X(1, 16.2), y), (X(1, 13.6), y + 3.0), (X(-1, 13.6), y + 3.0)]
        solid(m, [[(AXIS + (u - AXIS) * k, y + (v - y) * k, z) for u, v in plan] for z, k in ((0.0, 1.0), (top - 1.5, .9), (top, .86))],
              "lb-pier")
    for y in ABUT:
        z = road(y)
        m.rectangular(X(0, 0), y, [(1.0, 33.0, 8.0), (z - 1.4, 33.0, 8.0)], "lb-wall")

    # The approach viaducts: granite-faced walls from the ground to the deck, open over Tooley Street and Lower Thames Street.
    walls = [(Y0 + .4, OPENINGS[0][0]), (OPENINGS[0][1], ABUT[0]), (ABUT[1], OPENINGS[1][0]), (OPENINGS[1][1], Y1 - .4)]
    for lo, hi in walls:
        sweep(m, np.linspace(lo, hi, max(2, int((hi - lo) / 6) + 1)), road, X(-1, 15.0), X(1, 15.0), lambda y: 3.5 - road(y), -1.4,
              "lb-wall", lo, hi)
        for y in (lo, hi):
            if Y0 + 1 < y < Y1 - 1 and y not in ABUT:
                for s in SIDES:
                    m.box(X(s, 15.1), y, 3.4, 1.2, 1.6, road(y) - 1.45 - 3.4, "lb-granite")
    return m


if __name__ == "__main__":
    build(NAME, london, FINISH)
