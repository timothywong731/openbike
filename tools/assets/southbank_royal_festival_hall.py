"""The Royal Festival Hall, South Bank (LCC Architect's Department: Robert Matthew, Leslie Martin, Peter Moro; 1949-51, river front
refaced 1962-65; Grade I, NHLE 1249756): a long glazed river front in a Portland stone frame, under the auditorium's curved copper roof.

python tools/assets/build_assets.py southbank_royal_festival_hall

Survey (lm162_southbank_survey.json, OSM way 5987419). The plan is built in a frame turned 57.5 degrees from east (u along the river
front's ends, v towards the river), the bearing of the outline's south-west and north-east sides. EA LiDAR DSM on a 3 m grid in that
frame: the body's flat roof at 27 m OD over the whole outline (the ground 3.6-5.9), two plant rooms at 29 over the river front's
corners, and over the middle (u -17..17.5, v -31..27.5) the auditorium's roof, curved across u from 33-34 at its sides to 37.3, the
DSM top, along its whole length. Floor heights, the stone frame's pier rhythm, the copper's verdigris and the glazing are stylised
(content/landmarks/SOURCES.md): the river front is glass between slim stone mullions, the other fronts are stone piers with glazing
between, the floors are stone bands. No lettering: the hall's name on its front is left out.

Lane rule: the walls and piers stand on the simplified outline (0.6 m); only the floor bands, from 8.6 m OD (4.3 m over the lowest
outside ground) and the parapet stand 0.25 m proud. Belvedere Road runs 12 m and more from the south-east front.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack, turn

NAME = "royal-festival-hall"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"rfh-stone": "d8cbb3", "rfh-pier": "e2d6bf", "rfh-band": "cdbfa6", "rfh-drum": "cbbea6", "rfh-copper": "4f9a86",
           "rfh-copper-dark": "3f7e6d", "rfh-roof": "a39c92", "rfh-glass": "33414e"}
UV = turn(57.5)
STONE, PIER, BAND, GLASS = ("rfh-stone", False), ("rfh-pier", False), ("rfh-band", False), ("rfh-glass", True)
FLOORS = (8.6, 13.0, 17.4, 21.8)   # the floor bands' tops, m OD
PARAPET, ROOF = 26.2, 27.0         # the parapet's foot and the flat roof (DSM 27)
DRUM = (-17.3, 17.8, -31.0, 27.5)  # the auditorium's walls over the roof, u0 u1 v0 v1
SPRING, APEX = 33.4, 37.3          # the copper roof's springing and crown (DSM 33-34 at the sides, 37.3)
PLANT = ([(-32.0, 29.5), (-27.0, 29.5), (-27.0, 37.3), (-32.0, 37.3)], [(28.0, 31.0), (33.0, 31.0), (33.0, 37.0), (28.0, 37.0)])


def simplify(ring, tol):
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def box(m, pts, z0, z1, finish, cap=None):
    """A prism over a CCW quad (any convex CCW polygon)."""
    stack(m, [at(pts, z0), at(pts, z1)], [finish], cap or finish, cap or finish)


def piers(m, ring, river, z0, z1):
    """Stone piers on the outline: slim mullions 3 m apart on the river front, broad piers 4.5 m apart elsewhere, none within
    1.2 m of a corner (corner blocks close those)."""
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-d[1], d[0])
        on_river = (-inward[0] * river[0] - inward[1] * river[1]) > .8
        pitch, width, depth = (3.0, .35, .75) if on_river else (4.5, 1.7, .8)
        usable = length - 2.4 - width
        if usable < pitch * .5:
            continue
        n = int(usable // pitch) + 1
        for k in range(n):
            c = 1.2 + width / 2 + (usable - (n - 1) * pitch) / 2 + k * pitch
            p = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
            box(m, [p(c - width / 2, 0), p(c + width / 2, 0), p(c + width / 2, depth), p(c - width / 2, depth)], z0, z1, PIER)
    for i, q in enumerate(ring):   # corner blocks at the convex corners
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        if (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0]) <= 0:
            continue
        da, db = math.dist(a, q), math.dist(q, b)
        back = (q[0] - (q[0] - a[0]) / da * 1.1, q[1] - (q[1] - a[1]) / da * 1.1)
        on = (q[0] + (b[0] - q[0]) / db * 1.1, q[1] + (b[1] - q[1]) / db * 1.1)
        inner = offset([a, q, b], 1.0)[1]
        box(m, [back, q, on, inner], z0 + .011, z1 - .013, STONE)


def build(p):
    from city_landmarks import solid
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    ring = simplify([tuple(q) for q in p["outline"]], .6)
    assert area(ring) > 0
    river = UV(0, 1)
    stack(m, [at(offset(ring, .45), foot), at(offset(ring, .45), PARAPET + .1)], [GLASS], STONE, STONE)   # the glazed body
    stack(m, [at(offset(ring, .3), foot - .02), at(offset(ring, .3), foot + .9)], [BAND], BAND, BAND)      # the plinth
    piers(m, ring, river, foot + .03, PARAPET + .05)
    proud = offset(ring, -.25)
    for z in FLOORS:
        stack(m, [at(proud, z - .55), at(proud, z)], [BAND], BAND, BAND)
    stack(m, [at(proud, PARAPET), at(proud, PARAPET + .12), at(offset(ring, -.12), PARAPET + .12), at(offset(ring, -.12), ROOF)],
          [BAND, BAND, STONE], BAND, ("rfh-roof", False))
    for poly in PLANT:
        box(m, [UV(u, v) for u, v in poly], ROOF - .3, 29.0, STONE, ("rfh-roof", False))
    # The auditorium: stone walls over the roof, the curved copper roof across u, its axis along v.
    u0, u1, v0, v1 = DRUM
    box(m, [UV(u0, v0), UV(u1, v0), UV(u1, v1), UV(u0, v1)], ROOF - .4, SPRING, ("rfh-drum", False), ("rfh-roof", False))
    half, rise = (u1 - u0) / 2 + .25, APEX - SPRING
    r = (half * half + rise * rise) / (2 * rise)
    mid = (u0 + u1) / 2
    arc = [(mid + r * math.sin(t), SPRING - (r - rise) + r * math.cos(t))
           for t in (math.asin(half / r) * (1 - 2 * k / 14) for k in range(15))]
    section = [(arc[0][0], SPRING - .25)] + arc + [(arc[-1][0], SPRING - .25)]
    ends = [[(*UV(u, v), z) for u, z in section] for v in (v0 - .25, v1 + .25)]
    solid(m, ends, "rfh-copper")
    # copper standing seams across the roof every 3 m: thin ribs over the arc
    for k in range(1, int((v1 - v0) // 3)):
        v = v0 + k * (v1 - v0) / int((v1 - v0) // 3)
        loop = [(u, z + .08) for u, z in arc[1:-1]] + [(u, z - .05) for u, z in reversed(arc[1:-1])]
        solid(m, [[(*UV(u, w), z) for u, z in loop] for w in (v - .07, v + .07)], "rfh-copper-dark")
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE)
