"""Blackfriars Bridge (1869, widened 1907-10), the five iron arches the blackfriars ride crosses.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_blackfriars_bridge.py   (or build_assets.py bridges_blackfriars_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1064717 (Grade II), read on britishlistedbuildings.co.uk: five
shallow segmental iron arches, grey granite abutments, piers with squat engaged columns, carved Portland stone capitals and bases, a
Gothic granite balustrade; Wikipedia's article: 281 m long, widened to 32 m, five wrought-iron arches, the pulpit-shaped ends, the
girders' rosettes. OSM way 123464163 (man_made=bridge) and the bridge's highway ways; the EA
1 m DSM (the deck's edges at x -8.7 and +25.8, the pulpit refuges over the piers at stations -91, -31, +31 and +91, the river walls at
-141 and +140) and DTM (the Blackfriars underpass under the north span).
Painted red and white; nothing is lettered.

Frame: bridges.SPANS["blackfriars-bridge"] (bearing 0: +y runs north), x across, z m OD. The ride takes the west cycle track, 8.6 m
west of the bridge's middle (AXIS); its road surface is the ridden road (+0.06 m) all the way across. At the north end the ride swings
west onto the Embankment, so the deck widens west under it from station 116 and the west footway and parapet stop at 98. Lane rule:
the nearest static parts, the west kerb and parapet, stand 4.4 m and 8.7 m off the ride.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import TOP, KitMesh, arch, build, lathe, ridden, solid, sweep, vault

NAME = "blackfriars-bridge"
# the red leans to crimson (as Chelsea Bridge's): the rich finish reads a red under hue 50 as brick, and this is painted iron
FINISH = {"bf-red": "b82a36", "bf-white": "ece8de", "bf-granite": "a39e93", "bf-column": "a0564e", "bf-portland": "ebddc4",
          "bf-gilt": "d9a52a", "bf-road": "6c6873", "bf-paving": "c8c2b6", "bf-soffit": "b9b4aa"}
AXIS, HALF = 8.55, 17.25          # the bridge's middle (m east of the SPANS axis) and its outer face (34.5 m over the refuges' bases)
Y0, Y1 = -157.0, 140.0            # the south abutment's back at Blackfriars Road; the north abutment past the underpass
ENDS = (-141.0, 140.0)            # the abutments' faces (the river walls): 281 m
PIERS = (-91.0, -31.0, 31.0, 91.0)   # the refuges over the piers (DSM)
PIER = 3.3                        # the piers' half thickness: spans of 47, 53 and 55 m
WEST_END, WIDEN = 98.0, 116.0     # the west footway and parapet stop; the deck widens west under the ride's turn
SPRING = 4.6                      # the ribs spring from the piers 1.5 m over the water
RIBS = (-11.0, -4.0, 4.0, 11.0)   # the inner arch ribs (seen from under the bridge); the outer ribs carry the faces
SIDES = (-1, 1)


def blackfriars():
    m = KitMesh()
    road = ridden(NAME, {"blackfriars-bridge"}, half=16)
    bays = [ENDS[0]] + [p + s * (PIER - .2) for p in PIERS for s in (-1, 1)] + [ENDS[1]]   # the ribs run 0.2 m into the piers
    spans = list(zip(bays[::2], bays[1::2]))
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, 50), bays, [WEST_END, WIDEN]]))
    west = lambda y: AXIS - HALF - max(0.0, y - WIDEN) * .2   # 4.8 m wider at the north abutment
    X = lambda s, u: AXIS + s * u
    gaps = [Y0] + [p + k * 3.2 for p in PIERS for k in (-1, 1)]   # the parapet's runs, broken by the refuges

    def run(u0, u1, z0, z1, colour, inset):
        for s in SIDES:
            for lo, hi in zip(gaps[::2], gaps[1::2] + [Y1 if s > 0 else WEST_END]):
                sweep(m, st, road, X(s, u0), X(s, u1), z0, z1, colour, lo, hi, inset)

    # Deck: the slab, the carriageway and cycle tracks, the footways, the red fascia girders, and the parapets: red iron over the
    # spans on a granite plinth.
    sweep(m, st, road, west, X(1, HALF), -1.3, -.05, "bf-soffit", Y0, Y1)
    sweep(m, st, road, lambda y: west(y) + .3, X(1, 13.0), -.1, TOP, "bf-road", Y0, Y1, .03)
    for s in SIDES:
        sweep(m, st, road, X(s, 12.9), X(s, 16.9), -.2, .18, "bf-paving", Y0, Y1 if s > 0 else WEST_END + .4, .06)
        sweep(m, st, road, X(s, 16.95), X(s, 17.3), -1.45, -.3, "bf-red", ENDS[0] + .5, ENDS[1] - .5, .09)
    run(16.7, 17.2, .1, .35, "bf-granite", .12)
    run(16.85, 16.97, .3, 1.02, "bf-red", .15)
    run(16.78, 17.04, .98, 1.12, "bf-red", .18)
    for s in SIDES:
        for y in np.arange(Y0 + 18.0, (Y1 if s > 0 else WEST_END) - 1.0, 6.0):
            if min(abs(y - p) for p in PIERS) > 4.5:
                m.box(X(s, 16.91), y, road(y) + .32, .32, .2, .9, "bf-red")

    # The five arches: red iron ribs under the deck, the outer ribs' faces with white spandrel plates and red posts, gilt rosettes.
    for a, b in spans:
        soffit = arch(a, b, SPRING, road((a + b) / 2) - 2.0)
        ys = np.linspace(a, b, 17)
        for u in RIBS:
            vault(m, ys[::2], soffit, lambda y: soffit(y) + 1.1, X(1, u - .35), X(1, u + .35), "bf-red")
        for s in SIDES:
            vault(m, ys, soffit, lambda y: soffit(y) + 1.05, X(s, 16.2), X(s, 17.05), "bf-red")
            # the white spandrel plates, from each springing to where the rib meets the girder (their tops straight, under it)
            meet = next(y for y in np.linspace(a, (a + b) / 2, 60) if soffit(y) + 1.05 > road(y) - 1.4)
            for lo, hi in ((a, meet), (a + b - meet, b)):
                vault(m, np.linspace(lo, hi, 9), lambda y: soffit(y) + 1.0, lambda y: road(y) - 1.25, X(s, 16.35), X(s, 16.65), "bf-white",
                      flat=True)
            for y in np.arange(a + 1.5, b - 1.0, 4.2):
                if road(y) - 1.3 - soffit(y) - 1.0 > .4:
                    sweep(m, [y - .14, y + .14], lambda _: 0.0, X(s, 16.6), X(s, 16.8), lambda v: soffit(v) + .9,
                          lambda v: road(v) - 1.28, "bf-red", y - .14, y + .14)
            for y in np.linspace(a + 3, b - 3, 8):
                rosette(m, X(s, 17.3), y, road(y) - .82, s)

    # Piers: granite, pointed cutwaters up and down stream, a squat red granite column on each nose under a carved Portland capital,
    # carrying the pulpit refuge: a half-octagon bay off the footway with its granite balustrade.
    for y in PIERS:
        plan = [(X(-1, HALF + 4.8), y), (X(-1, HALF + .5), y - PIER), (X(1, HALF + .5), y - PIER), (X(1, HALF + 4.8), y),
                (X(1, HALF + .5), y + PIER), (X(-1, HALF + .5), y + PIER)]
        solid(m, [[(u, v, z) for u, v in plan] for z in (.5, SPRING + .5)], "bf-granite")
        m.rectangular(AXIS, y, [(SPRING + .4, 2 * HALF - .9, 2 * PIER - .2), (road(y) - 1.2, 2 * HALF - .9, 2 * PIER - .2)], "bf-granite")
        for s in SIDES:
            u = X(s, HALF + 2.6)
            lathe(m, u, y, [(SPRING + .45, 1.55), (SPRING + .8, 1.55), (SPRING + .85, 1.3), (road(y) - 3.4, 1.3)], "bf-column", 8)
            m.rectangular(u, y, [(road(y) - 3.45, 3.0, 3.0), (road(y) - 2.6, 3.6, 3.6), (road(y) - 2.3, 3.6, 3.6)], "bf-portland")
            refuge(m, road(y), y, s)

    # The abutments: grey granite faces down to the river walls, south and north.
    for lo, hi in ((Y0 + .3, ENDS[0] + .4), (ENDS[1] - .4, Y1 - .3)):
        sweep(m, np.linspace(lo, hi, 4), road, lambda y: west(y) + .1, X(1, HALF - .1), lambda y: 2.5 - road(y), -1.2, "bf-granite", lo, hi)
    return m


def rosette(m, x, y, z, s):
    """A gilt rosette on the fascia girder: a short six-sided boss facing out of the bridge."""
    ring = lambda d, r: [(x + s * d, y + r * math.cos(a), z + r * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    solid(m, [ring(-.05, .34), ring(.1, .22)], "bf-gilt")


def refuge(m, z, y, s):
    """The pulpit refuge over a pier: a half-octagon bay off the footway, its floor 2 cm under the paving, and its granite balustrade
    (solid: the Gothic tracery is not drawn) round the bay."""
    ring = [(HALF - 1.0, -3.0), (HALF + 2.44, -2.12), (HALF + 3.45, 0.0), (HALF + 2.44, 2.12), (HALF - 1.0, 3.0)]
    solid(m, [[(AXIS + s * a, y + b, h) for a, b in ring] for h in (z - 2.35, z + .16)], "bf-granite")
    wall = [(HALF - .3, -3.0)] + ring[1:-1] + [(HALF - .3, 3.0)]
    for (a0, b0), (a1, b1) in zip(wall, wall[1:]):
        ang, half = math.atan2(b1 - b0, s * (a1 - a0)), math.hypot(a1 - a0, b1 - b0) / 2 + .15
        cx, cy, k, sn = AXIS + s * (a0 + a1) / 2, y + (b0 + b1) / 2, math.cos(ang), math.sin(ang)
        quad = [(cx + p * k - q * sn, cy + p * sn + q * k) for p, q in ((-half, -.18), (half, -.18), (half, .18), (-half, .18))]
        solid(m, [[(px, py, h) for px, py in quad] for h in (z + .1, z + 1.12)], "bf-granite")


if __name__ == "__main__":
    build(NAME, blackfriars, FINISH)
