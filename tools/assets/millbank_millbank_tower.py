"""Millbank Tower, 21-24 Millbank (Ronald Ward and Partners, 1960-63, built as the Vickers Tower; Historic England list entry
1242617, grade II) with its podium (OSM ways 24553530, the tower, and 111633682, the podium round its foot).

python tools/assets/build_assets.py millbank_millbank_tower

Survey (lm162_millbank_survey.json "millbank-tower", bearing 104.5: +y faces Millbank and the river). The list entry describes "a
31-storey tower on a 2-storey podium on columns": the tower is "four-sided with curved sides, two concave and two convex", glass
curtain walling with projecting stainless steel mullions, "opaque panels of blue glass below windows and black panels to narrow
storey bands"; the podium's two storeys are curtain walling between two horizontal concrete bands. The tower's OSM outline gives
its corners and the depth of each curve (concave 3.5-4 m on the long faces, convex 4.5 m on the ends); the model's sides are arcs
through them. EA LiDAR DSM on a 2 m grid (m OD; the ground 3.9, its lowest 3.4): the tower's roof edge at 116, the plant floor at
121 and the lift room to 124.8, the DSM top; the podium at 16, and a higher block over its south-east part at 22. Storey heights
(3.4 m from 16 m) and the mullion rhythm are stylised. The listing's 8-storey curved block to the north (OSM way 112916771) is a
separate footprint and is not part of this model. No lettering.

Lane rule: everything stands inside the outline; Millbank, Thorney Street and John Islip Street run outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _millbank import at, prism, run   # noqa: E402
from _southbank import offset   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "millbank-tower"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"mt-glass": "2c3640", "mt-blue": "3f5670", "mt-band": "2a2b30", "mt-steel": "b4b8bc", "mt-concrete": "c9c4ba",
          "mt-plant": "8f9294"}
GLASS, BLUE, BAND, STEEL, CONCRETE, PLANT = (("mt-glass", True), ("mt-blue", False), ("mt-band", False), ("mt-steel", False),
                                             ("mt-concrete", False), ("mt-plant", False))
# the tower: corners A B C D (CCW) and the outline's middle point of each side (concave on AB and CD, convex on BC and DA)
CORNERS = [(-28.3, -20.4), (0.8, -20.5), (-0.3, 14.1), (-30.2, 13.1)]
MIDDLES = [(-14.1, -17.1), (4.7, -2.6), (-14.3, 9.8), (-33.8, -2.6)]
HIGH = [(31.6, 12.0), (14.2, 12.0), (14.2, 7.0), (16.2, 6.0), (16.2, 2.0), (20.2, -9.0), (24.2, -7.0), (27.0, -7.0), (32.2, -3.7),
        (35.2, -1.7), (35.2, 4.0), (32.9, 4.8)]                 # the higher block over the podium (DSM 22), CCW
F0, LOW, PODIUM, HIGH_TOP = 4.2, 7.8, 15.8, 22.0             # plinth, pilotis' head, podium roof, the higher block's roof
ROOF, PLANT_TOP, LIFT_TOP = 116.0, 121.0, 124.6
LIFT = (-12.0, -3.0)


def tower_ring(per_side=10, shrink=.985):
    """The diabolo plan: quadratic arcs through each side's corners and middle point, shrunk a little about its centre."""
    pts = []
    for k in range(4):
        a, b, mid = CORNERS[k], CORNERS[(k + 1) % 4], MIDDLES[k]
        c = (2 * mid[0] - (a[0] + b[0]) / 2, 2 * mid[1] - (a[1] + b[1]) / 2)
        for j in range(per_side):
            t = j / per_side
            pts.append(tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * c[i] + t * t * b[i] for i in (0, 1)))
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return [(cx + (x - cx) * shrink, cy + (y - cy) * shrink) for x, y in pts]


def curtain(m, ring, z0, z1, top, storey=3.4, first=None):
    """A curtain wall from z0 to z1: per storey a black band, a blue spandrel and a window band; then the top cap's finish."""
    rings, segs, z = [at(ring, z0)], [], first if first is not None else z0
    if z > z0:
        rings.append(at(ring, z))
        segs.append(GLASS)
    while z + storey <= z1 + .01:
        rings += [at(ring, z + .3), at(ring, z + 1.1), at(ring, z + storey)]
        segs += [BAND, BLUE, GLASS]
        z += storey
    if z < z1 - .05:
        rings.append(at(ring, z1))
        segs.append(BAND)
    prism(m, rings, segs, BAND, top)


def fins(m, ring, z0, z1, depth=.32, half=.07):
    """Stainless steel mullions standing proud at every vertex and every edge's middle."""
    n = len(ring)
    pts = [p for i in range(n) for p in (ring[i], ((ring[i][0] + ring[(i + 1) % n][0]) / 2, (ring[i][1] + ring[(i + 1) % n][1]) / 2))]
    cx, cy = sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n
    for x, y in pts:
        d = math.hypot(x - cx, y - cy)
        ox, oy = (x - cx) / d, (y - cy) / d
        tx, ty = -oy, ox
        quad = [(x + ox * a + tx * b, y + oy * a + ty * b) for a, b in ((-.05, -half), (depth, -half), (depth, half), (-.05, half))]
        prism(m, [at(quad, z0), at(quad, z1)], [STEEL], STEEL, STEEL)


def build(p):
    m = KitMesh()
    outline = [tuple(q) for q in p["outline"]]
    G = p["ground_min"]
    prism(m, [at(outline, G - .3), at(outline, F0)], [CONCRETE], CONCRETE, CONCRETE)          # the base meets the lowest ground
    # the podium: a glazed hall between the columns, then two storeys of curtain walling between two concrete bands
    hall, upper = offset(outline, 3.0), offset(outline, .3)
    prism(m, [at(hall, F0 - .05), at(hall, LOW + .05)], [GLASS], BAND, BAND)
    for i, a in enumerate(upper):
        b = upper[(i + 1) % len(upper)]
        length = math.dist(a, b)
        n = max(1, int(length // 6.5))
        nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length      # inward
        for j in range(n + 1 if i else n):
            t = (j + .5) / (n + 1) if length > 4 else .5
            x, y = a[0] + (b[0] - a[0]) * t + nx * .9, a[1] + (b[1] - a[1]) * t + ny * .9
            m.beam((x, y, F0 - .04), (x, y, LOW + .02), .32, "mt-concrete", 8)
    prism(m, [at(upper, LOW), at(upper, LOW + .8), at(upper, PODIUM - .8), at(upper, PODIUM)], [CONCRETE, GLASS, CONCRETE],
          CONCRETE, ("mt-plant", False))
    high = HIGH
    curtain(m, high, PODIUM - .1, HIGH_TOP - .6, BAND)
    prism(m, [at(high, HIGH_TOP - .62), at(high, HIGH_TOP)], [CONCRETE], CONCRETE, PLANT)
    # the tower: the curtain wall from the podium to the roof edge, its mullions, the plant floor and the lift room
    ring = tower_ring()
    curtain(m, ring, F0 - .08, ROOF, BAND, first=PODIUM + .2)
    fins(m, ring, PODIUM + .05, ROOF + .3)
    prism(m, [at(ring, ROOF - .05), at(offset(ring, -.12), ROOF - .05), at(offset(ring, -.12), ROOF + .6)], [STEEL, STEEL], STEEL, PLANT)
    plant = offset(ring, 3.2)
    prism(m, [at(plant, ROOF + .5), at(plant, PLANT_TOP - .4), at(plant, PLANT_TOP)], [("mt-band", False), STEEL], BAND, PLANT)
    x, y = LIFT
    lift = [(x - 3.0, y - 2.5), (x + 3.0, y - 2.5), (x + 3.0, y + 2.5), (x - 3.0, y + 2.5)]
    prism(m, [at(lift, PLANT_TOP - .1), at(lift, LIFT_TOP)], [PLANT], PLANT, PLANT)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
