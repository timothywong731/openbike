"""The Dorchester, Park Lane (Owen Williams, then William Curtis Green, 1930-31; OSM way 26706894): the reinforced-concrete hotel
facing Hyde Park across Park Lane. Historic England list entry 1225963, "Dorchester Hotel", grade II
(OSM and facades.json carry no listing tag).

python tools/assets/build_assets.py westmin_the_dorchester

Survey (lm163_westmin_survey.json "the-dorchester", run with --route trafalgar-three-parks, bearing 231.1: +y faces south-west to
the ride, +x is north-west, so Park Lane's front is the outline's long run at y 32-34). The ground falls from 25 m OD on Deanery
Street to 22.7 on Park Lane, its lowest 22.0 (ground_min). EA LiDAR DSM on 4 m and 6 m grids (m OD):
- the eight-storey mass at 54.7-55.2: a slab 14 m deep (y 8-22) right across the plan, two short wings forward to Park Lane at its
  ends (x -34..-19 and 31..47), the north end following the outline's curve, and two rear wings (x -13..-3 down to y -36, at 52-55
  towards their end, and x 15..23 down to y -24);
- the set-back roof storey at 58.2-61.3 over the slab, the north wing and the north end, and over the south rear wing;
- the central block at x -10..-2, y 0..8, 63.3-64.5 (64.86 the DSM top);
- the low parts at 27-31 (the ground and first floors: 27-28 on the Deanery Street side, 30-31 between the wings and in the courts),
  and a block at 35.6-38.6 at the back (x 6..18, y -40..-28).
The higher DSM east of the outline (x 44-48, y -18..-50 in the frame) is Hyde Park Residence (osm-135706344), not modelled here.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used): white-painted concrete walls banded by
the long continuous balcony slabs of every floor, which wrap round the rounded ends of the wings; ribbon-like rows of windows between
them; a set-back roof storey under a green roof; the central block rising over the rest. Storey heights, the pier pitch, the radii
of the rounded ends and the green are stylised. No lettering, sign or name.

Lane rule: every block stands inside the outline; the balcony slabs project 0.35 m, only above the podium (30 m OD, 7 m up).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westmin import GLASS, feat, plinth, rect, run   # noqa: E402
from _millbank import at, prism   # noqa: E402

NAME = "the-dorchester"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"dc-wall": "ebe3cd", "dc-band": "f3eedf", "dc-base": "d9cfb8", "dc-green": "86a58c", "dc-roof": "a9a6ae"}
WALL, BAND, BASE, GREEN, ROOF = FINISH
PODIUM = 30.4                          # the first floor's top: the eight storeys start here
TOP = 55.0                             # the main parapet's line
STOREY = (TOP - PODIUM) / 8


def ccw(ring):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    return ring if a > 0 else ring[::-1]


def offset(ring, d):
    """A CCW ring moved d out (negative: in), each vertex along its mitre."""
    out, n = [], len(ring)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = ring[i - 1], ring[i], ring[(i + 1) % n]
        l1, l2 = math.hypot(x1 - x0, y1 - y0), math.hypot(x2 - x1, y2 - y1)
        n1 = ((y1 - y0) / l1, -(x1 - x0) / l1)
        n2 = ((y2 - y1) / l2, -(x2 - x1) / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((x1 + k * (n1[0] + n2[0]), y1 + k * (n1[1] + n2[1])))
    return out


def rounded(ring, radii, steps=5):
    """The ring with the corners named in radii ({index: r}) rounded: a quadratic curve through the corner's tangent points."""
    out = []
    for i, v in enumerate(ring):
        r = radii.get(i)
        if not r:
            out.append(v)
            continue
        p, q = ring[i - 1], ring[(i + 1) % len(ring)]
        lp, lq = math.hypot(p[0] - v[0], p[1] - v[1]), math.hypot(q[0] - v[0], q[1] - v[1])
        a = (v[0] + (p[0] - v[0]) * r / lp, v[1] + (p[1] - v[1]) * r / lp)
        b = (v[0] + (q[0] - v[0]) * r / lq, v[1] + (q[1] - v[1]) * r / lq)
        for k in range(steps + 1):
            t = k / steps
            out.append(tuple((1 - t) ** 2 * a[j] + 2 * t * (1 - t) * v[j] + t * t * b[j] for j in range(2)))
    return out


# the eight-storey mass: the slab, its two forward wings, the curved north end and the two rear wings (inside the outline)
MASS = ccw(rounded([
    (-19.0, 32.6), (-33.9, 32.6), (-35.3, 24.8), (-37.6, 17.1), (-41.1, 9.9), (-46.2, 2.7), (-40.0, -6.0), (-29.5, -6.0),
    (-29.5, 8.0), (-13.5, 8.0), (-13.5, -36.0), (-2.5, -36.0), (-2.5, 8.0), (15.0, 8.0), (15.0, -24.0), (23.5, -24.0),
    (23.5, 8.0), (36.5, 8.0), (40.8, 15.0), (42.6, 16.8), (46.6, 16.8), (46.6, 31.3), (31.0, 31.3), (31.0, 22.0), (-19.0, 22.0)],
    {0: 3.0, 5: 2.0, 6: 2.0, 10: 3.5, 11: 3.5, 14: 3.0, 15: 3.0, 20: 3.0, 21: 3.0, 22: 3.0}))
# the roof storey's plans: over the slab and the north wing, over the north end, over the south rear wing
ROOFS = ((ccw([(-33.0, 9.0), (27.0, 9.0), (27.0, 16.5), (-19.5, 16.5), (-19.5, 28.5), (-30.8, 28.5), (-32.4, 20.0)]), 58.6),
         (ccw([(-39.0, -3.0), (-30.0, -3.0), (-30.0, 9.6), (-37.2, 9.6), (-39.6, 4.0)]), 59.2),
         (ccw([(16.0, -20.5), (22.5, -20.5), (22.5, 9.6), (16.0, 9.6)]), 58.2))
CENTRAL = (-10.5, -2.8, -1.0, 8.5, 63.2)


def podium_back(outline):
    """The outline's part west of x 27 (the first floor stands there; the Deanery Street side is one storey)."""
    out = []
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if x0 <= 27:
            out.append((x0, y0))
        if (x0 - 27) * (x1 - 27) < 0:
            out.append((27.0, y0 + (y1 - y0) * (27 - x0) / (x1 - x0)))
    return ccw(out)


def ring_solid(m, ring, z0, z1, color, glass=False):
    n = len(m.finishes)
    plinth(m, ring, z0, z1, GLASS if glass else color)
    if glass:
        m.finishes[n:] = [(GLASS, True)] * (len(m.finishes) - n)


def piers(m, ring, z0, z1, pitch=3.4):
    """Slim piers between the windows up every wall of the ring, standing 0.1 m proud."""
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 2.6:
            continue
        ang = math.atan2(-(x1 - x0), y1 - y0)                     # the outward normal of a CCW ring's edge
        k = max(1, round(length / pitch))
        for j in range(1, k):
            t = j / k
            feat(m, (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), ang, rect(-.22, .22, z0, z1), -.1, .1, WALL)


def build(p):
    from city_landmarks import box
    m = __import__("urban").KitMesh()
    G = p["ground_min"]
    outline = ccw([tuple(v) for v in p["outline"]])
    # the ground floor: a base course on the outline, the glazed shopfront row set back in it, the cornice
    plinth(m, outline, G - .3, 25.6, BASE)
    ring_solid(m, offset(outline, -.24), 25.5, 27.5, None, glass=True)
    plinth(m, offset(outline, -.25), 25.4, 28.0, WALL)
    plinth(m, outline, 27.9, 28.3, BAND)
    # the first floor west of Deanery Street, the low back block
    back = offset(podium_back(outline), -.3)
    plinth(m, back, 27.6, PODIUM, WALL)
    ring_solid(m, offset(back, .012), 28.7, 29.9, None, glass=True)
    plinth(m, offset(back, .15), PODIUM - .25, PODIUM + .1, BAND)
    box(m, 6.0, 18.0, -40.0, -28.0, 27.7, 38.0, WALL)
    box(m, 5.9, 18.1, -40.1, -27.9, 37.7, 38.25, BAND)
    # the eight storeys: walls, a row of windows on every floor, the piers between them and the balcony slabs between the floors
    plinth(m, MASS, PODIUM - .05, TOP, WALL)
    for k in range(8):
        z = PODIUM + k * STOREY
        ring_solid(m, offset(MASS, .012), z + .55, z + 2.35, None, glass=True)
        if k:
            plinth(m, offset(MASS, .35), z - .11, z + .13, BAND)
    piers(m, MASS, PODIUM + .2, TOP - .3)
    plinth(m, offset(MASS, .2), TOP - .45, TOP + .35, BAND)        # the parapet band
    # the roof storey: green mansard slopes set back from the parapet, a flat roof over them
    for i, (plan, top) in enumerate(ROOFS):
        prism(m, [at(offset(plan, -.4), TOP + .2 - .03 * i), at(offset(plan, -.4), TOP + 1.0), at(offset(plan, -1.6), top)],
              [(GREEN, False)] * 2, (ROOF, False), (ROOF, False))
    # the central block over the entrance hall, rising over the roof storey, its own green cap
    x0, x1, y0, y1, top = CENTRAL
    box(m, x0, x1, y0, y1, TOP - .3, top, WALL)
    for z in (56.1, 59.2):
        n = len(m.finishes)
        box(m, x0 - .012, x1 + .012, y0 - .012, y1 + .012, z, z + 1.8, GLASS)
        m.finishes[n:] = [(GLASS, True)] * (len(m.finishes) - n)
        box(m, x0 - .25, x1 + .25, y0 - .25, y1 + .25, z - .35, z - .12, BAND)
    plan = ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    prism(m, [at(offset(plan, .15), top - .1), at(offset(plan, .15), top + .2), at(offset(plan, -1.4), top + 1.1)],
          [(BAND, False), (GREEN, False)], (ROOF, False), (ROOF, False))
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
