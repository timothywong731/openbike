"""Chelsea Bridge (1934-37), the self-anchored suspension bridge the chelsea-bridge-knightsbridge ride crosses.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_chelsea_bridge.py   (or build_assets.py bridges_chelsea_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1393009 (Grade II): central span 107.3 m, side spans 52.4 m,
25 m wide; slender steel box-plate towers, hexagonal cables anchored in the deck's own girders; painted white with red trim and
greyish-blue balustrades; four entrance lamp standards and five lampposts a side crowned with gilt galleons. OSM way 257000703
(man_made=bridge: the deck from x -12 to +14 m, tower nodes at stations -61 and +46) and the EA 1 m DSM along OSM's centreline
(the towers' tops 16 m over the deck at stations -61 and +46, the cables meeting the stiffening girders' 1 m line near -106 and
+91, the deck's edges at x -10.5 and +15.5). Look-only: Wikimedia Commons and Geograph photographs of the bridge. Nothing is lettered:
the shields on the lamp standards are plain gilt.

Frame: bridges.SPANS["chelsea-bridge"] (origin, bearing 171.59: +y runs south), x across, z m OD. The deck is centred AXIS m off
the ridden centreline, between OSM's outline (+1) and the LiDAR girders (+2.4); its road surface is the ridden road (+0.06 m) all
the way across, so the ribbon (9 m) lies on it. Lane rule: the nearest static part, the west girder's cap, stands 5.9 m off the
centreline; towers, hangers and lamps stand outside the carriageway as on Albert Bridge.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import TOP, KitMesh, build, lathe, ridden, rod, solid, sweep

NAME = "chelsea-bridge"
# cb-red leans to crimson (hue 354): the rich finish reads a red under hue 50 as brick, and this is painted steel
FINISH = {"cb-white": "efece4", "cb-red": "bd2f3c", "cb-blue": "8196a8", "cb-steel": "a9b0b5", "cb-road": "6c6873",
          "cb-paving": "c7c1b5", "cb-granite": "a39e93", "cb-gilt": "d9a52a", "cb-glass": "e1bd82"}
AXIS = 1.5                       # the bridge's centre line, m across from the ridden centreline
Y0, Y1 = -131.0, 119.0           # deck ends: where the ground meets the road on the embankments
TOWERS = (-61.0, 46.3)           # LiDAR tower tops; 107.3 m apart as listed
ENDS = (-113.4, 98.7)            # the side spans' ends, 52.4 m out (the abutment faces)
ANCHORS = (-108.0, 93.0)         # where the cables meet the girders (LiDAR: -106, +91)
CABLE_X, SADDLE, SAG = 7.9, 14.0, 1.35   # the cable planes' half spacing; the cable's centre over the road at a tower and at mid span
LAMPS = (-100.0, -34.0, -7.4, 19.0, 84.0)   # five lampposts a side, clear of the towers
SIDES = (-1, 1)


def chelsea():
    m = KitMesh()
    road = ridden(NAME, {"chelsea-bridge"})
    st = np.linspace(Y0, Y1, 50)   # 5.1 m: the road bends under 1 mm between stations
    X = lambda s, a: AXIS + s * a

    def run(a0, a1, z0, z1, colour, inset, sides=SIDES, lo=Y0, hi=Y1):
        for s in sides:
            sweep(m, st, road, X(s, a0), X(s, a1), z0, z1, colour, lo, hi, inset)

    # Deck: the steel slab, the carriageway's surface, the stiffening girders and their red cap, the cantilevered footways, the
    # white edge beams and the greyish-blue balustrade.
    sweep(m, st, road, X(-1, 12.75), X(1, 12.75), -1.0, -.05, "cb-steel", Y0, Y1)
    sweep(m, st, road, X(-1, 7.6), X(1, 7.6), -.1, TOP, "cb-road", Y0, Y1, .03)
    run(7.5, 8.3, -1.9, 1.0, "cb-white", .1)
    run(7.44, 8.36, .94, 1.08, "cb-red", .06)
    run(8.25, 12.45, -.25, .16, "cb-paving", .13)
    run(12.4, 12.85, -.95, .3, "cb-white", .16)
    run(12.5, 12.72, 1.04, 1.15, "cb-blue", .2)
    run(12.56, 12.66, .6, .68, "cb-blue", .23)
    for s in SIDES:
        for y in np.linspace(Y0 + .6, Y1 - .6, 56):
            m.box(X(s, 12.61), y, road(y) + .2, .14, .12, .92, "cb-blue")

    # Piers under the towers (granite, pointed cutwaters up and down stream) and the abutments at the side spans' ends.
    for y in TOWERS:
        top = road(y) - .95
        plan = [(X(-1, 15.6), y), (X(-1, 13.4), y - 3.1), (X(1, 13.4), y - 3.1), (X(1, 15.6), y), (X(1, 13.4), y + 3.1), (X(-1, 13.4), y + 3.1)]
        solid(m, [[(u, v, z) for u, v in plan] for z in (0.5, top - 1.2)], "cb-granite")
        solid(m, [[(AXIS + (u - AXIS) * 1.04, y + (v - y) * 1.12, z) for u, v in plan] for z in (top - 1.25, top - .9)], "cb-granite")
        solid(m, [[(u, v, z) for u, v in plan] for z in (top - 1.1, top)], "cb-granite")
    for lo, hi in ((Y0 + .3, ENDS[0]), (ENDS[1], Y1 - .3)):
        sweep(m, np.linspace(lo, hi, 7), road, X(-1, 13.3), X(1, 13.3), lambda y: 2.0 - road(y), -.95, "cb-granite", lo, hi)

    # The towers: slender white box-plate pylons on red plinths, red collars and cornices, the cable saddle housing and a lamp crowned
    # by a gilt galleon.
    for y in TOWERS:
        z = road(y)
        for s in SIDES:
            u = X(s, CABLE_X)
            m.rectangular(u, y, [(z - .5, 1.9, 3.0), (z + 1.25, 1.9, 3.0)], "cb-red", .15)
            m.rectangular(u, y, [(z + 1.1, 1.6, 2.6), (z + 12.6, 1.15, 1.9)], "cb-white", .2)
            for k in range(1, 4):
                m.rectangular(u, y, [(z + 1.1 + 2.9 * k, 1.66 - .12 * k, 2.68 - .18 * k), (z + 1.35 + 2.9 * k, 1.66 - .12 * k, 2.68 - .18 * k)], "cb-red", .2)
            m.rectangular(u, y, [(z + 12.4, 1.45, 2.25), (z + 12.9, 1.45, 2.25)], "cb-red", .2)
            m.rectangular(u, y, [(z + 12.8, 1.3, 2.0), (z + 13.6, 1.5, 3.2), (z + 14.6, 1.5, 3.4)], "cb-white", .2)
            m.rectangular(u, y, [(z + 14.5, 1.75, 3.6), (z + 14.8, 1.75, 3.6)], "cb-red", .25)
            lathe(m, u, y, [(z + 14.7, .36), (z + 15.6, .22)], "cb-white", 8)
            lathe(m, u, y, [(z + 15.5, .42), (z + 16.2, .5)], "cb-glass", 8)
            lathe(m, u, y, [(z + 16.15, .6), (z + 16.45, .18)], "cb-red", 8)
            galleon(m, u, y, z + 16.4, .8)

    # Cables (red, hexagonal) in catenary between the saddles, down to the girders at the anchors; white hangers every 4.5 m.
    t0, t1 = TOWERS
    zs = {y: road(y) + SADDLE for y in TOWERS}
    mid = (t0 + t1) / 2
    def cable(y):
        if y <= t0:
            a, b, sag = ANCHORS[0], t0, 2.0
        elif y >= t1:
            a, b, sag = t1, ANCHORS[1], 2.0
        else:
            t = (y - t0) / (t1 - t0)
            low = road(mid) + SAG
            return zs[t0] + (zs[t1] - zs[t0]) * t - (zs[t0] + (zs[t1] - zs[t0]) * .5 - low) * 4 * t * (1 - t)
        za = road(a) + .85 if a in ANCHORS else zs[a]
        zb = road(b) + .85 if b in ANCHORS else zs[b]
        t = (y - a) / (b - a)
        return za + (zb - za) * t - sag * 4 * t * (1 - t)
    for s in SIDES:
        u = X(s, CABLE_X)
        for a, b, count in ((ANCHORS[0], t0, 12), (t0, t1, 30), (t1, ANCHORS[1], 12)):
            line = np.linspace(a, b, count + 1)
            for p, q in zip(line, line[1:]):
                rod(m, (u, p, cable(p)), (u, q, cable(q)), .2, "cb-red", 6)
        for y in np.arange(ANCHORS[0] + 4.5, ANCHORS[1] - 2, 4.5):
            if min(abs(y - t) for t in TOWERS) > 2.2 and cable(y) > road(y) + 1.7:
                rod(m, (u, y, cable(y)), (u, y, road(y) + .95), .05, "cb-white")

    # Lampposts on the balustrade: a white column, a swooping arm out over the footway with its lantern, a gilt galleon on top; and
    # at each entrance the two tall standards on pedestals, with gilt shields under their galleons.
    for s in SIDES:
        for y in LAMPS:
            z, u = road(y), X(s, 12.61)
            lathe(m, u, y, [(z + .2, .16), (z + .9, .12), (z + 5.6, .08)], "cb-white", 6)
            lathe(m, u, y, [(z + 5.5, .14), (z + 5.75, .1)], "cb-red", 6)
            arm = [(u - s * d, y, z + 5.3 + .9 * math.sin(math.pi * d / 1.5) - .25 * d) for d in (0, .4, .8, 1.2)]
            for p, q in zip(arm, arm[1:]):
                rod(m, p, q, .045, "cb-white", 4)
            lathe(m, arm[-1][0], y, [(arm[-1][2] - .55, .16), (arm[-1][2] + .05, .2)], "cb-glass", 6)
            galleon(m, u, y, z + 5.72, .45)
        for y in (ENDS[0] + 1.5, ENDS[1] - 1.5):
            z, u = road(y), X(s, 12.62)
            m.rectangular(u, y, [(z + .2, 1.1, 1.1), (z + 1.9, 1.0, 1.0)], "cb-white", .12)
            m.rectangular(u, y, [(z + 1.8, 1.2, 1.2), (z + 2.1, 1.2, 1.2)], "cb-red", .12)
            lathe(m, u, y, [(z + 2.0, .3), (z + 7.2, .18)], "cb-white", 8)
            lathe(m, u, y, [(z + 7.1, .55), (z + 7.3, .5)], "cb-red", 8)
            lathe(m, u, y, [(z + 7.25, .35), (z + 8.0, .45)], "cb-glass", 8)
            lathe(m, u, y, [(z + 7.95, .5), (z + 8.2, .15)], "cb-red", 8)
            for k in (-1, 1):
                m.box(u + k * .2, y, z + 8.1, .36, .1, .45, "cb-gilt")
            galleon(m, u, y, z + 8.5, .9)
    return m


def galleon(m, u, y, z, size):
    """A gilt galleon: a hull and three masts' sails, its keel along the bridge, standing from z."""
    m.rectangular(u, y, [(z - .12 * size, .14 * size, .3 * size), (z, .2 * size, .62 * size), (z + .14 * size, .26 * size, .8 * size)], "cb-gilt")
    for k, h in ((-.22, .4), (0, .5), (.22, .38)):
        m.rectangular(u, y + k * size, [(z + .1 * size, .3 * size, .04 * size), (z + (.14 + h) * size, .1 * size, .04 * size)], "cb-gilt")


if __name__ == "__main__":
    build(NAME, chelsea, FINISH)
