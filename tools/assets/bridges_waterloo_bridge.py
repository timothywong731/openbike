"""Waterloo Bridge (1939-45), Sir Giles Gilbert Scott's reinforced-concrete bridge the inner-circle ride crosses, with its south approach.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_waterloo_bridge.py   (or build_assets.py bridges_waterloo_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1275000 (Grade II*), read on britishlistedbuildings.co.uk: a
closed-spandrel multiple-arch bridge 24 m wide, three 75 m spans between two of 72 m, on four hollow piers 35 m long and 5 m wide faced
in granite; segmental arches on boat-shaped cutwaters with faceted, broached buttresses at the springs; the springers, spandrels and
parapet clad in Portland stone, minimally detailed, a chamfer on the arches and a ribbed band on the parapet. OSM way 208169532
(man_made=bridge), the four bridge:support=pier ways 1256346290-3 (the piers' stations -227.5, -150.1, -73.2 and +3.6) and the South Bank
steps (ways 66535223, 66535226, 151764570); the EA 1 m DSM (the deck's edges, skewed 1.2 degrees off the SPANS bearing: its middle runs
from x +0.2 at station -200 to -4 at 0) and DTM (the Embankment under the north span, the South Bank under the approach). Nothing is
lettered.

Frame: bridges.SPANS["waterloo-bridge"] (bearing 150.67: +y runs south-south-east), x across, z m OD. The bridge's middle is mid(y);
its road surface is the ridden road (+0.06 m) all the way across, from the north abutment to where the approach meets the ground near
Waterloo Road. Lane rule: the ride keeps 6.4 to 2.4 m west of the east kerb's face (u +8.6) as it drifts across the deck; nothing
else stands within the carriageway.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import TOP, KitMesh, arch, build, ridden, solid, sweep, vault

NAME = "waterloo-bridge"
FINISH = {"wb-stone": "ebddc4", "wb-shade": "ddcfb5", "wb-soffit": "cfc3ab", "wb-granite": "a9a397", "wb-road": "6c6873",
          "wb-paving": "c8c2b6"}
mid = lambda y: -4.2 - .0215 * y   # the deck's middle, m across from the SPANS axis (DSM edges)
HALF = 12.25                       # the deck's outer face, off its middle (24.5 m: 24 m listed, the DSM's edges)
Y0, Y1 = -305.5, 278.0             # the north abutment's back (Brettenham House stands north of it); the approach at grade
NORTH, SOUTH = -302.0, 78.1        # the abutments' faces: 72 m end spans
PIERS = (-227.5, -150.1, -73.2, 3.6)   # OSM's pier centres; 5 m thick, 35 m long
SPRING = 5.6                       # the arches spring from the broached buttresses, 2.5 m over the water
APPROACH = (98.0, 118.0, 138.0, 158.0, 178.0, 198.0, 218.0, 238.0)   # the south approach's pier pairs
SIDES = (-1, 1)


def waterloo():
    m = KitMesh()
    road = ridden(NAME, {"waterloo-bridge"})
    bays = [NORTH] + [p + s * 2.3 for p in PIERS for s in (-1, 1)] + [SOUTH]   # the barrels run 0.2 m into the piers
    spans = list(zip(bays[::2], bays[1::2]))
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, 60), bays]))   # 10 m: the road bends under 2 cm between stations
    X = lambda s, u: (lambda y: mid(y) + s * u)

    def run(u0, u1, z0, z1, colour, inset, lo=Y0, hi=Y1):
        for s in SIDES:
            sweep(m, st, road, X(s, u0), X(s, u1), z0, z1, colour, lo, hi, inset)

    # Deck: the slab, the carriageway, the footways, the Portland parapet and coping, and the ribbed band along the fascia.
    sweep(m, st, road, X(-1, HALF), X(1, HALF), -1.3, -.05, "wb-stone", Y0, Y1)
    sweep(m, st, road, X(-1, 8.6), X(1, 8.6), -.1, TOP, "wb-road", Y0, Y1, .03)
    run(8.5, 11.9, -.2, .18, "wb-paving", .06)
    run(11.8, 12.3, .1, 1.05, "wb-stone", .09)
    run(11.72, 12.38, 1.0, 1.18, "wb-shade", .12)
    run(12.2, 12.42, -.95, -.7, "wb-shade", .15)

    # The five segmental arches: Portland barrels from the soffit up into the slab, a chamfered ring proud along each face.
    for a, b in spans:
        soffit = arch(a, b, SPRING, road((a + b) / 2) - 1.75)
        ys = np.linspace(a, b, 17)
        vault(m, ys, soffit, lambda y: road(y) - .6, X(-1, 11.95), X(1, 11.95), "wb-soffit", flat=True)
        for s in SIDES:
            vault(m, np.linspace(a - .1, b + .1, 17), lambda y: soffit(y) - .12, lambda y: soffit(y) + .75, X(s, 11.75), X(s, 12.1),
                  "wb-stone")   # its ends run into the piers, off the barrel's end planes

    # The four piers: granite, boat-shaped cutwaters up and down stream, broached up to the arches' springs.
    for y in PIERS:
        c = mid(y)
        plan = lambda k, w: [(c - 17.5 * k, y), (c - 14.5 * k, y - w), (c + 14.5 * k, y - w), (c + 17.5 * k, y),
                             (c + 14.5 * k, y + w), (c - 14.5 * k, y + w)]
        solid(m, [[(u, v, z) for u, v in plan(k, w)] for z, k, w in ((.5, 1, 2.5), (SPRING - .6, 1, 2.5), (SPRING + 1.4, .8, 2.5))],
              "wb-granite")
        solid(m, [[(u, v, z) for u, v in plan(k, w)] for z, k, w in ((SPRING + 1.3, .8, 2.6), (SPRING + 3.2, .72, 1.4))], "wb-stone")
        m.rectangular(c, y, [(SPRING + 3.0, 23.6, 4.9), (road(y) - .7, 23.6, 4.9)], "wb-stone")   # the spandrel over the pier

    # The abutments: Portland faces down to the Embankment (north) and the Queen's Walk (south).
    for lo, hi, ground in ((Y0 + .2, NORTH + .4, 4.0), (SOUTH - .4, SOUTH + 8.0, 4.6)):
        sweep(m, np.linspace(lo, hi, 3), road, X(-1, 12.1), X(1, 12.1), lambda y, g=ground: g - road(y), -1.2, "wb-stone", lo, hi)

    # The south approach over the South Bank: the slab on pairs of Portland-clad piers down to the ground.
    for y in APPROACH:
        for s in SIDES:
            m.box(mid(y) + s * 7.5, y, 3.0, 2.4, 1.6, road(y) - 1.25 - 3.0, "wb-stone")

    # The steps down to the South Bank: a stone flight each side of the south abutment, from the footway to the Queen's Walk,
    # behind a plain parapet.
    for s in SIDES:
        steps(m, road, s, 12.45, 15.0, SOUTH + 16.0, SOUTH - 2.0, 5.0)
    return m


def steps(m, road, s, u0, u1, top, foot, ground, rise=.36):
    """A stone flight outside the deck from the footway at station top down to the ground at station foot, with its outer parapet.
    Each step is its own block; alternate blocks sit 1 cm narrower and 5 cm deeper, so no two faces share a plane."""
    z0 = road(top) + .18
    n = max(2, round((z0 - ground) / rise))
    run, rise = (foot - top) / n, (z0 - ground) / n
    for i in range(n):
        a, b = sorted((top + run * i, top + run * (i + 1) + .03 * np.sign(run)))
        k = .01 * (i % 2)
        u = [mid((a + b) / 2) + s * v for v in (u0 + k, u1 - .3 - k)]
        solid(m, [[(min(u), a, z), (max(u), a, z), (max(u), b, z), (min(u), b, z)] for z in (ground - .3 - .05 * (i % 2), z0 - rise * i)],
              "wb-stone")
    solid(m, [[(mid(y) + s * u, y, z) for u, z in ((u1 - .32, ground), (u1, ground), (u1, h), (u1 - .32, h))]
              for y, h in ((foot, ground + 1.1), (top, z0 + 1.0))], "wb-shade")


if __name__ == "__main__":
    build(NAME, waterloo, FINISH)
