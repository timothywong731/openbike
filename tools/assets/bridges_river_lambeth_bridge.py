"""Lambeth Bridge (1929-32, Sir George Humphreys with Sir Reginald Blomfield), seen from Millbank and the Lambeth Bridge roundabout on
chelsea-bridge-westminster. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_lambeth_bridge.py   (or build_assets.py bridges_river_lambeth_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1393007 (Grade II; the text read on britishlistedbuildings.co.uk,
which mirrors the list): five shallow steel arches of nine ribs, 236.5 m overall, a 50.3 m centre span, 45.4 m intermediate and
38.1 m shore spans; piers of reinforced concrete cased in polished Cornish granite, each with the LCC arms and two granite arms curving
down to the cutwaters; cast-iron balustrades on steel lattice pylons, single lights on black lattice supports along them, double lamps
on granite uprights over each pier; painted predominantly red; an obelisk topped by a stone pine cone at each end. OSM ways 201619353,
1070252761, 119724182, 1358467398 (the carriageway), 378460901 and 683608887 (footways), 1227359387, 1417638424 and 1409636119 (the
cycle tracks); the EA 1 m DSM along the centreline (lm164_bridges_river_survey.json: the crown 11.6 m OD, the ends 7.6 m where the deck
meets the banks). Nothing is lettered: the arms are a plain shield.

Frame: the survey's (site, bearing 278: +y runs west, from the Lambeth bank to Millbank), x across, z m OD. Lane rule: Millbank, the
nearest ridden road, crosses the axis 156 m west of the site, 30 m past the model's end.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, TOP, lathe, rod, sweep
from _bridges_river import SIDES, build, load, pier, rib

NAME = "lambeth-bridge"
FINISH = {"lb-red": "b3303a", "lb-red-shade": "952833", "lb-granite": "a39e93", "lb-road": "6c6873", "lb-paving": "c7c1b5",
          "lb-iron": "1c1b20", "lb-glass": "e1bd82", "lb-stone": "d8cfb8", "lb-shield": "c9c0ad"}
SPANS = (38.1, 45.4, 50.3, 45.4, 38.1)   # listed
PIER_W = (236.5 - sum(SPANS)) / 4         # 4.8 m: the piers take the rest of the 236.5 m
Y0, Y1 = -125.0, 127.0                    # the deck's ends, where the DSM meets the DTM on the banks
HALF = 9.0                                # the deck's half width (OSM's footways 7.5-8 m off the axis)
SPRING = 6.0                              # the arches' springing over the river (3.7 m OD)


def piers():
    """The four piers' centre stations and the abutment faces, the spans laid out from the -y abutment."""
    y = -(sum(SPANS) + 4 * PIER_W) / 2
    faces, centres = [y], []
    for k, s in enumerate(SPANS):
        y += s
        if k < 4:
            centres.append(y + PIER_W / 2)
            y += PIER_W
    return centres, (faces[0], y)


def lambeth():
    m = KitMesh()
    p, road, ground = load(NAME)
    centres, (a0, a1) = piers()
    river = p["river"]
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, 46), [a0, a1], centres]))

    def run(x0, x1, z0, z1, colour, inset, lo=Y0, hi=Y1):
        for s in SIDES:
            sweep(m, st, road, s * x0, s * x1, z0, z1, colour, lo, hi, inset)

    # Deck: the slab, the carriageway, the footways, the red fascia and the cast-iron balustrade (rails, standards, a lattice pylon
    # every 12 m carrying a single light on a black lattice support).
    sweep(m, st, road, -HALF + .3, HALF - .3, -1.0, -.05, "lb-red-shade", Y0, Y1)
    sweep(m, st, road, -6.0, 6.0, -.1, TOP, "lb-road", Y0, Y1, .03)
    run(5.9, 8.75, -.2, .18, "lb-paving", .06)
    run(8.6, 9.05, -1.25, .25, "lb-red", .09)
    run(8.7, 8.92, .22, .34, "lb-red", .12)
    run(8.68, 8.94, 1.02, 1.16, "lb-red", .15)
    run(8.74, 8.88, .62, .7, "lb-red", .18)
    for s in SIDES:
        for y in np.arange(Y0 + 1.2, Y1 - 1, 2.5):
            m.box(s * 8.81, y, road(y) + .3, .07, .07, .76, "lb-red")
        for y in np.arange(Y0 + 6, Y1 - 3, 12.0):
            if min(abs(y - c) for c in centres) > 5:
                z = road(y)
                m.box(s * 8.81, y, z + .05, .3, .5, 1.17, "lb-red")
                rod(m, (s * 8.81, y, z + 1.15), (s * 8.81, y, z + 4.2), .07, "lb-iron")
                lathe(m, s * 8.81, y, [(z + 4.1, .12), (z + 4.25, .2)], "lb-iron", 6)
                lathe(m, s * 8.81, y, [(z + 4.2, .18), (z + 4.75, .22)], "lb-glass", 6)
                lathe(m, s * 8.81, y, [(z + 4.7, .26), (z + 4.95, .04)], "lb-iron", 6)

    # The arches: a red barrel of the nine ribs under each span, the outer ribs deeper, and the open spandrels' red standards.
    ends = [a0] + [c + k * PIER_W / 2 for c in centres for k in (-1, 1)] + [a1]
    for lo, hi in zip(ends[::2], ends[1::2]):
        mid = (lo + hi) / 2
        crown = road(mid) - 1.5
        rib(m, -HALF + .6, HALF - .6, lo - .1, hi + .1, SPRING, crown, .7, "lb-red-shade")
        for s in SIDES:
            rib(m, s * (HALF - .7), s * (HALF - .05), lo - .05, hi + .05, SPRING, crown - .1, 1.1, "lb-red")
            w, h = (hi - lo) / 2, crown - .1 - SPRING
            r = (w * w + h * h) / (2 * h)
            for y in np.arange(lo + 2.4, hi - 2.2, 3.0):
                ext = crown - .1 - r + (r * r - (y - mid) ** 2) ** .5 + 1.0
                if road(y) - 1.0 - ext > .25:
                    m.box(s * (HALF - .38), y, ext - .05, .22, .22, road(y) - 1.0 - ext + .1, "lb-red")

    # The piers: polished granite with pointed cutwaters, a cap at the springing, the pier rising between the arches to the deck with
    # a plain shield (the LCC arms) on each face, and the double lamps on granite uprights over it.
    for y in centres:
        pier(m, y, PIER_W / 2, -HALF + 1.2, HALF - 1.2, 3.2, river - 1.0, SPRING - .3, "lb-granite", .15)
        pier(m, y, PIER_W / 2 + .2, -HALF + 1.0, HALF - 1.0, 3.4, SPRING - .35, SPRING, "lb-granite")
        m.rectangular(0, y, [(SPRING - .05, 2 * HALF + .3, PIER_W - .3), (road(y) - .95, 2 * HALF + .3, PIER_W - .3)], "lb-granite")
        for s in SIDES:
            m.box(s * (HALF + .2), y, (SPRING + road(y)) / 2 - 1.1, .12, 1.3, 1.5, "lb-shield")
            z = road(y)
            m.rectangular(s * (HALF + .45), y, [(z - .9, 1.0, 1.4), (z + 2.0, .8, 1.1)], "lb-granite")
            m.rectangular(s * (HALF + .45), y, [(z + 1.95, 1.0, 1.3), (z + 2.2, 1.0, 1.3)], "lb-granite")
            rod(m, (s * (HALF + .45), y, z + 2.15), (s * (HALF + .45), y, z + 4.6), .09, "lb-iron")
            for k in (-1, 1):
                rod(m, (s * (HALF + .45), y, z + 4.3), (s * (HALF + .45), y + k * .7, z + 4.5), .05, "lb-iron")
                lathe(m, s * (HALF + .45), y + k * .7, [(z + 4.25, .17), (z + 4.8, .22)], "lb-glass", 6)
                lathe(m, s * (HALF + .45), y + k * .7, [(z + 4.75, .27), (z + 5.0, .04)], "lb-iron", 6)

    # The abutments and approach walls down to the banks, and the four obelisks with their stone pine cones.
    for lo, hi in ((Y0 + .2, a0 + .3), (a1 - .3, Y1 - .2)):
        sweep(m, np.linspace(lo, hi, 5), road, -HALF + .2, HALF - .2, lambda y: min(ground(y), SPRING) - .6 - road(y), -.95,
              "lb-granite", lo, hi)
    for y in (a0 - 3.0, a1 + 3.0):
        z = road(y)
        for s in SIDES:
            x = s * (HALF + .9)
            m.rectangular(x, y, [(min(ground(y), z) - .8, 2.0, 2.0), (z + 1.4, 2.0, 2.0)], "lb-granite")
            m.rectangular(x, y, [(z + 1.35, 2.3, 2.3), (z + 1.75, 2.3, 2.3)], "lb-granite")
            m.rectangular(x, y, [(z + 1.7, 1.25, 1.25), (z + 8.2, .8, .8)], "lb-stone")
            m.rectangular(x, y, [(z + 8.15, 1.0, 1.0), (z + 8.45, 1.0, 1.0)], "lb-stone")
            lathe(m, x, y, [(z + 8.4, .22), (z + 8.6, .42), (z + 9.0, .5), (z + 9.45, .4), (z + 9.8, .2), (z + 10.0, .04)], "lb-stone", 8)
    return m


if __name__ == "__main__":
    build(NAME, lambeth, FINISH)
