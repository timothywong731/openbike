"""One Hyde Park, 100 Knightsbridge (Rogers Stirk Harbour + Partners, 2007-11; not listed; OSM way 154306055), from open data.

python tools/assets/build_assets.py west2_one_hyde_park

OSM maps the four pavilions as one way; the EA LiDAR DSM splits them. Each pavilion's plan is the part of the OSM outline under one of
the DSM's four roof plateaus (median roof 50.8, 57.4, 50.8 and 44.2 m OD from west to east; the ground at 11.0 m OD), found by banding
the DSM inside the outline at 40-47.5, 47.5-54.5 and 54.5-62 m, and the plant rectangle on each roof is its plan's minimum rectangle
scaled to 45%. Built here: a pale stone base and a glazed shopfront storey round the whole OSM outline under a bronze band; above it the
four pavilions in glass with bronze floor edges and close-set vertical bronze fins (standing for the pre-patinated copper-alloy
cladding), a bronze parapet and the roof plant. The storey heights, the fin pitch and the colours are estimated; the glazed lift and
stair towers between and at the ends of the pavilions are left out (the DSM shows no clear sign of them). No names or lettering.

Lane rule: below 2.3 m over the street everything stands on or inside the OSM outline (guard()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges   # noqa: E402
from _west2_kit import glass, guard, plinth, ringband, run   # noqa: E402
from _tower import ccw, grow   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "one-hyde-park"
INSCRIPTIONS = {}
FINISH = {"oh-stone": "cfc6b5", "oh-bronze": "8f6e50", "oh-fin": "9d7b5a", "oh-roof": "8f9294"}
STONE, BRONZE, FIN, ROOF = FINISH
G = 11.04                                    # the ground in Knightsbridge (the site falls to 10.5 at its lowest)
PODIUM = G + 4.6                             # the shopfront storey's top
FLOOR = 3.4
PAVILIONS = [   # (roof m OD, CCW outline in the survey frame (slivers opened out by 0.8 m), roof plant rectangle)
    (50.8, [(-59.31, 22.25), (-55.94, 21.3), (-54.32, 25.16), (-52.36, 24.27), (-53.63, 21.16), (-54.83, 20.4), (-55.98, 2.84), (-54.03, 0.03), (-51.09, -0.84), (-47.12, -3.55), (-33.93, 11.53), (-33.75, 16.55), (-30.29, 22.27), (-28.72, 23.55), (-27.46, 43.16), (-36.21, 46.9), (-49.73, 32.04), (-49.5, 31.14), (-51.03, 27.32), (-52.99, 28.21), (-51.37, 32.09), (-54.8, 32.99)],
     [(-33.89, 30.76), (-42.96, 9.84), (-54.39, 14.79), (-45.32, 35.71)]),
    (57.4, [(-30.86, 15.74), (-31.93, 13.36), (-27.39, 11.11), (-26.17, 13.52), (-25.08, 12.96), (-26.89, 9.44), (-27.97, 8.62), (-30.23, -9.92), (-28.62, -11.54), (-26.16, -11.99), (-21.41, -16.07), (-6.85, -2.08), (-7.05, -0.69), (-5.11, 2.72), (-2.8, 1.33), (-1.35, 4.03), (-3.88, 5.53), (-1.95, 9.06), (-1.09, 9.5), (1.7, 29.7), (-0.38, 30.93), (-1.15, 32.29), (-7.17, 35.01), (-22.04, 20.51), (-21.81, 19.49), (-23.55, 15.97), (-25.68, 17.14), (-23.38, 22.45), (-26.0, 23.7), (-28.55, 18.51), (-31.29, 19.8), (-33.11, 16.84)],
     [(-1.27, 10.83), (-19.14, -2.19), (-28.66, 10.88), (-10.79, 23.9)]),
    (50.8, [(-0.22, -0.18), (1.44, -1.11), (-0.65, -4.76), (-1.68, -5.19), (-5.72, -25.12), (-4.31, -27.08), (-1.51, -28.03), (0.32, -30.28), (3.59, -31.07), (19.36, -17.55), (19.2, -16.3), (21.45, -12.73), (22.58, -13.52), (21.2, -15.75), (25.46, -18.48), (26.91, -16.28), (27.85, -16.93), (25.99, -19.71), (28.49, -19.29), (30.18, -17.7), (30.51, -14.72), (27.67, -12.91), (29.62, -9.55), (26.83, -8.29), (24.95, -11.16), (22.93, -9.89), (24.9, -6.63), (25.98, -6.16), (29.82, 14.62), (29.21, 15.93), (21.39, 20.39), (4.82, 5.89), (4.92, 4.85), (2.98, 1.62), (0.46, 3.07)],
     [(5.52, -16.32), (10.35, 7.48), (25.22, 4.47), (20.39, -19.33)]),
    (44.2, [(30.29, -18.27), (28.52, -19.72), (25.77, -20.04), (24.48, -20.94), (19.07, -41.16), (19.46, -42.26), (27.59, -47.32), (45.05, -34.78), (44.86, -33.36), (47.44, -29.9), (49.21, -30.88), (47.84, -32.85), (50.77, -32.31), (52.37, -30.9), (53.02, -28.97), (52.66, -26.04), (51.28, -28.08), (49.51, -26.79), (52.12, -24.2), (57.71, -2.05), (49.62, 3.46), (31.34, -10.36), (31.05, -16.43)],
     [(28.11, -29.92), (41.51, -9.24), (52.4, -16.29), (38.99, -36.97)]),
]


def inside(pt, ring):
    """Point in polygon (even-odd)."""
    x, y, hit = pt[0], pt[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def build(p):
    m = KitMesh()
    out = ccw([tuple(q) for q in p["outline"]])
    plinth(m, out, p["ground_min"] - .3, G + .4, STONE)
    glass(m, grow(out, -.25), G + .3, PODIUM)
    plinth(m, out, PODIUM - .05, PODIUM + .75, BRONZE)
    for k, (top, ring, plant) in enumerate(PAVILIONS):
        others = [r for j, (_, r, _) in enumerate(PAVILIONS) if j != k]
        glass(m, ring, PODIUM + .7, top - 1.0)
        z = PODIUM + .75 + FLOOR
        while z < top - 2.5:
            ringband(m, ring, .12, z - .2, z + .2, BRONZE)
            z += FLOOR
        open_side = lambda mid, n: not any(inside((mid[0] + 3 * n[0], mid[1] + 3 * n[1]), r) for r in others)
        along_edges(m, ring, 1.5, .1, .3, .38, PODIUM + .75, top - 1.0, FIN, min_edge=2.5, margin=.5, keep=open_side)
        ringband(m, ring, .2, top - 1.0, top, BRONZE)
        plinth(m, ring, top - .95, top - .35, ROOF)                             # inside the parapet
        plinth(m, ccw(plant), top - .4, top + 2.6, ROOF)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
