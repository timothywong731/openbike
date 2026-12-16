"""Kew Bridge (1903), Sir John Wolfe Barry and Cuthbert Brereton's granite bridge the richmond and acton-kew-bridge rides cross.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_kew_bridge.py   (or build_assets.py bridges_kew_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1193845 (Grade II), read on britishlistedbuildings.co.uk: granite,
three elliptical arches over the river with rusticated voussoirs and a series of small arches under the long approaches, a bracketed
cornice under the parapet, and cartouches with the arms of Surrey and Middlesex in the spandrels either side of the centre arch;
Wikipedia's article: 360 m long, the centre arch 41 m, a 17 m roadway between 2.9 m pavements, Kemnay granite. OSM way 576806537
(man_made=bridge) and way 4004743 (the road); the EA 1 m DSM (the parapets at x -8 and +9.3, the cutwaters' tops) and DTM (the
river's banks at stations -60 and +64, the hollow north approach, the filled south one).
The cartouches are plain shields; nothing is lettered.

Frame: bridges.SPANS["kew-bridge"] (bearing -2.36: +y runs north to Brentford), x across, z m OD. The ride keeps the middle of the
road; the road surface is the ridden road (+0.06 m) all the way across, from Kew Green to the Kew Bridge Road junction. Lane rule: the
nearest static parts, the kerbs, stand 5 m off the ride.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import TOP, KitMesh, arch, build, ridden, solid, sweep, vault

NAME = "kew-bridge"
FINISH = {"kb-granite": "b3ada3", "kb-shade": "a29c92", "kb-dark": "958f86", "kb-road": "6c6873", "kb-paving": "c8c2b6"}
AXIS, HALF = .65, 9.1             # the bridge's middle (m east of the SPANS axis, DSM parapets) and its spandrel face
Y0, Y1 = -179.0, 128.0            # Kew Green; the Kew Bridge Road junction, both at grade
ABUT = (-62.9, 61.9)              # the river abutments: 35.4, 40.5 and 35.4 m arches between 7 m piers
PIERS = (-24.25, 23.25)
PIER = 3.5
SPRING = 3.2                      # the arches spring at about high water
NORTH = [(62.4 + 10 * i, 70.4 + 10 * i) for i in range(6)]   # the north approach's six land arches over the Brentford bank
SOUTH = [(-82.0, -74.0), (-72.4, -64.4)]                     # two over the Kew towpath; the rest of the south approach is fill
SIDES = (-1, 1)


def kew():
    m = KitMesh()
    road = ridden(NAME, {"kew-bridge"})
    river = [(ABUT[0], PIERS[0] - PIER + .2), (PIERS[0] + PIER - .2, PIERS[1] - PIER + .2), (PIERS[1] + PIER - .2, ABUT[1])]
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, 45), [a for r in river for a in r], ABUT]))
    X = lambda s, u: AXIS + s * u

    def run(u0, u1, z0, z1, colour, inset, lo=Y0, hi=Y1):
        for s in SIDES:
            sweep(m, st, road, X(s, u0), X(s, u1), z0, z1, colour, lo, hi, inset)

    # Deck: the slab, the carriageway, the pavements, the solid granite parapet and coping, the cornice on its brackets.
    sweep(m, st, road, X(-1, HALF + .05), X(1, HALF + .05), -1.2, -.05, "kb-granite", Y0, Y1)
    sweep(m, st, road, X(-1, 6.0), X(1, 6.0), -.1, TOP, "kb-road", Y0, Y1, .03)
    run(5.9, 8.8, -.2, .18, "kb-paving", .06)
    run(8.7, 9.25, .1, 1.1, "kb-granite", .09)
    run(8.62, 9.33, 1.05, 1.24, "kb-shade", .12)
    run(9.0, 9.5, -.75, -.4, "kb-shade", .15)
    for s in SIDES:
        for y in np.arange(ABUT[0] + 1.5, ABUT[1] - 1.0, 2.6):
            m.box(X(s, 9.27), y, road(y) - 1.15, .4, .34, .45, "kb-shade")

    # The three elliptical river arches: granite barrels, the rusticated voussoirs proud on each face (alternate stones deeper).
    for a, b in river:
        soffit = arch(a, b, SPRING, road((a + b) / 2) - 1.45, elliptic=True)
        vault(m, np.linspace(a, b, 19), soffit, lambda y: road(y) - .6, X(-1, HALF), X(1, HALF), "kb-granite", flat=True)
        voussoirs(m, soffit, a, b, 21, X)
    # The cartouches: plain shields in the spandrels either side of the centre arch.
    for y in (PIERS[0] + 5.0, PIERS[1] - 5.0):
        for s in SIDES:
            z = road(y) - 2.6
            shield = [(-.8, .9), (.8, .9), (.8, -.2), (0, -1.0), (-.8, -.2)]
            solid(m, [[(X(s, HALF + d), y + p, z + q) for p, q in shield] for d in (-.05, .18)], "kb-shade")

    # The piers: pointed cutwaters up and down stream, capped at the springing.
    for y in PIERS:
        plan = lambda k: [(X(-1, HALF + 3.2 * k), y), (X(-1, HALF), y - PIER * k), (X(1, HALF), y - PIER * k), (X(1, HALF + 3.2 * k), y),
                          (X(1, HALF), y + PIER * k), (X(-1, HALF), y + PIER * k)]
        solid(m, [[(u, v, z) for u, v in plan(k)] for z, k in ((.3, 1), (SPRING + 2.6, 1), (SPRING + 3.6, .55))], "kb-dark")
        m.rectangular(AXIS, y, [(SPRING + 2.4, 2 * HALF - .1, 2 * PIER - .1), (road(y) - .7, 2 * HALF - .1, 2 * PIER - .1)], "kb-granite")

    # The approaches: the small land arches (the north bank's six, the Kew towpath's two) between granite piers, and the walled fill
    # of the rest of the south approach.
    for bays, ground in ((NORTH, 4.6), (SOUTH, 4.2)):
        for a, b in bays:
            soffit = arch(a, b, ground + 1.4, min(ground + 4.2, road((a + b) / 2) - 1.4), elliptic=True)
            vault(m, np.linspace(a, b, 11), soffit, lambda y: road(y) - .6, X(-1, HALF), X(1, HALF), "kb-granite", flat=True)
            voussoirs(m, soffit, a, b, 9, X, depth=.7)
        for a, b in zip([bays[0][0] - 2.0] + [q for _, q in bays], [p for p, _ in bays] + [bays[-1][1] + 2.0]):
            if b - a < 4:
                m.rectangular(AXIS, (a + b) / 2, [(ground - .6, 2 * HALF - .1, b - a + .4), (road((a + b) / 2) - .7, 2 * HALF - .1, b - a + .4)],
                              "kb-granite")
    for lo, hi in ((Y0 + .3, SOUTH[0][0] - 1.8), (NORTH[-1][1] + .5, Y1 - .3)):
        sweep(m, np.linspace(lo, hi, max(2, int((hi - lo) / 12) + 1)), road, X(-1, HALF - .02), X(1, HALF - .02), lambda y: 3.5 - road(y), -.9,
              "kb-granite", lo, hi)
    return m


def voussoirs(m, soffit, a, b, n, X, depth=1.0):
    """The arch ring on each face: n rusticated voussoirs, alternate stones deeper, wider and a little proud of their neighbours."""
    edges = np.linspace(a, b, n + 1)
    for s in SIDES:
        for i, (p, q) in enumerate(zip(edges, edges[1:])):
            deep = i % 2 == 0
            k = .03 if deep else 0.0
            ys = np.linspace(p - k, q + k, 3)
            vault(m, ys, lambda y: soffit(y) - .06 - k, lambda y: soffit(y) + depth * (1.35 if deep else 1.0), X(s, HALF - .2 - k),
                  X(s, HALF + .12 + k), "kb-shade" if deep else "kb-granite")


if __name__ == "__main__":
    build(NAME, kew, FINISH)
