"""Borough Market, Southwark (OSM way 82770861; the Floral Hall portico is Historic England 1392690, grade II; the market itself is
not listed).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_borough_market.py

The market's Victorian iron and glass sheds: open sides on slender cast-iron columns, a deep eaves fascia, and rows of glazed
clerestories under ridged roofs. On the Stoney Street edge, the Floral Hall portico (E. M. Barry's cast iron and glass front, 1860,
from Covent Garden, re-erected here in 2004): two storeys in three bays, the centre one double, tall round-headed windows, the
sunburst fanlight over the centre and a gabled parapet, painted silver. On the passage from Southwark Street, a cream and green
gateway in the manner of the 1932 Art Deco entrance, its lettering left out.

Built in the market's frame: u along its long north edge (14 degrees south of east), v north, z metres OD, then turned into the
survey frame. Heights from the EA 1 m LiDAR: the ground 5.2-6 m OD, the sheds' eaves about 14 and their ridges 15-19, the
portico 20-21 at the west end. The sheds' layout (one direction of ridges), column pitch and the gateway's position and design are
guesses; the portico follows the list entry, stylised.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import GLASS, feat, gable_x, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, inside, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "borough-market"
FINISH = {"bm-iron": "4f7d5e", "bm-roof": "7d8a82", "bm-fascia": "6f8f78", "bm-silver": "c3c6c8", "bm-cream": "e6dcc0",
          "bm-base": "a9a296"}
IRON, ROOF, FASCIA, SILVER, CREAM, BASE = FINISH
TH = math.radians(-14.0)
G0 = 5.6
EAVE = 13.0                 # the fascia's foot: the columns' tops
FLORAL = ((-48.1, 21.96), (-36.35, 4.48))      # the Stoney Street edge (survey frame)
GATE = ((35.1, -29.45), (46.61, -21.49))       # the edge on the passage from Southwark Street


def spans(poly, v):
    """The u intervals where the line at v lies inside the polygon."""
    xs = []
    for (u0, v0), (u1, v1) in zip(poly, poly[1:] + poly[:1]):
        if (v0 > v) != (v1 > v):
            xs.append(u0 + (v - v0) * (u1 - u0) / (v1 - v0))
    xs.sort()
    return list(zip(xs[::2], xs[1::2]))


def edge_frame(a, b):
    """An outline edge (in the uv frame) as a wall: its midpoint, outward normal angle and length (the ring is anticlockwise)."""
    d = (b[0] - a[0], b[1] - a[1])
    L = math.hypot(*d)
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.atan2(-d[0], d[1]), L


def edge(ring, p, q):
    """The ring's edge between the vertices nearest p and q, in the ring's (anticlockwise) order."""
    i, j = (min(range(len(ring)), key=lambda k: math.dist(ring[k], r)) for r in (p, q))
    return (ring[i], ring[j]) if (i + 1) % len(ring) == j else (ring[j], ring[i])


def local(o, ang):
    c, s = math.cos(ang), math.sin(ang)
    return lambda a, n, z: (o[0] + n * c - a * s, o[1] + n * s + a * c, z)


def floral_hall(m, o, ang):
    """The portico: a silver iron screen of four piers, two storeys of round-headed windows, the sunburst and the gable."""
    P = local(o, ang)
    feat(m, o, ang, rect(-8.0, 8.0, G0 - .1, 18.0), -1.3, -.4, SILVER)                      # the glazed screen's frame
    piers = [(-8.0, -7.2), (-4.0, -3.2), (3.2, 4.0), (7.2, 8.0)]
    for a0, a1 in piers:
        feat(m, o, ang, rect(a0, a1, G0 - .1, 18.0), -.45, .05, SILVER)
        feat(m, o, ang, rect(a0 - .1, a1 + .1, G0 - .13, G0 + .6), -.42, .12, SILVER)     # their bases
    feat(m, o, ang, rect(-8.3, 8.3, 12.5, 13.9), -1.35, .15, SILVER)                       # the entablature over the ground storey
    feat(m, o, ang, rect(-8.4, 8.4, 18.0, 18.7), -1.4, .2, SILVER)                         # the cornice
    feat(m, o, ang, [(-8.2, 18.7), (8.2, 18.7), (0, 21.0)], -1.3, -.05, SILVER)            # the gabled parapet
    feat(m, o, ang, [(-7.4, 18.85), (7.4, 18.85), (0, 20.7)], -.05, .05, SILVER)
    wall = (o[0] + -.4 * math.cos(ang), o[1] + -.4 * math.sin(ang))
    for a, w in ((-5.6, 2.4), (-1.6, 2.6), (1.6, 2.6), (5.6, 2.4)):                        # the ground storey's tall windows
        c, s = math.cos(ang), math.sin(ang)
        window(m, (wall[0] - a * s, wall[1] + a * c), ang, w, G0 + .9, 12.2, "round", SILVER, fw=.14, proud=.2, depth=.2)
    for a in (-5.6, 5.6):
        window(m, (wall[0] - a * s, wall[1] + a * c), ang, 2.3, 14.3, 17.5, "round", SILVER, fw=.14, proud=.2, depth=.2)
    window(m, wall, ang, 5.6, 14.3, 17.7, "round", SILVER, fw=.2, proud=.2, depth=.2, sill=False)   # the sunburst fanlight
    zc = 17.7 - 2.8
    for k in range(1, 8):                                                                    # its radial bars
        t = math.pi * k / 8
        m.beam(P(.02 * math.cos(t), -.3, zc + .02 * math.sin(t)), P(2.86 * math.cos(t), -.3, zc + 2.86 * math.sin(t)),
               .035, SILVER, 4)
    m.beam(P(-2.86, -.3, zc), P(2.86, -.3, zc), .05, SILVER, 4)


def gateway(m, o, ang):
    """The Southwark Street gateway: cream piers and a stepped fascia, green ironwork in its head."""
    for a0, a1 in ((-6.2, -4.9), (4.9, 6.2)):
        feat(m, o, ang, rect(a0, a1, G0 - .1, 12.4), -1.0, .1, CREAM)
        feat(m, o, ang, rect(a0 + .25, a1 - .25, 12.4, 13.2), -.8, .05, CREAM)
    feat(m, o, ang, rect(-4.9, 4.9, 10.2, 12.4), -1.0, .02, CREAM)
    feat(m, o, ang, [(-3.6, 12.4), (3.6, 12.4), (3.6, 13.6), (2.2, 13.6), (2.2, 14.3), (-2.2, 14.3), (-2.2, 13.6), (-3.6, 13.6)],
         -.9, .02, CREAM)
    for k in range(9):                                                                       # the green grille's bars
        a = -4.0 + k
        feat(m, o, ang, rect(a - .04, a + .04, 8.0, 10.2), -.55, -.45, IRON)
    feat(m, o, ang, rect(-4.9, 4.9, 7.9, 8.05), -.6, -.4, IRON)
    for a in (-5.55, 5.55):
        feat(m, o, ang, rect(a - .3, a + .3, 9.6, 10.4), .1, .16, IRON)                    # green panels on the piers


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    ring = to_uv(p["outline"], TH)
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    plinth(m, ring, G - .3, G0, BASE)                                                     # the base meets the lowest ground (5.2)
    plinth(m, ring, EAVE, EAVE + .7, FASCIA)                                               # the eaves fascia and flat roof
    fo, fang, _ = edge_frame(*edge(ring, *to_uv(FLORAL, TH)))
    go, gang, _ = edge_frame(*edge(ring, *to_uv(GATE, TH)))
    # the columns: along the edges 0.3 m in, then a 9 m grid within, clear of the portico and the gateway
    cols = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        k = max(1, round(L / 4.5))
        for j in range(k + 1):
            t = .5 + (L - 1.0) * j / k
            q = (a[0] + d[0] * t - d[1] * .3, a[1] + d[1] * t + d[0] * .3)
            if all(math.dist(q, c) > 2.0 for c in cols):                                   # one column at a corner
                cols.append(q)
    for u in range(-45, 48, 9):
        for v in range(-36, 30, 9):
            q = (u + .5, v + .5)
            if inside(q, ring) and all(math.dist(q, c) > 3.0 for c in cols):
                cols.append(q)
    for q in cols:
        if math.dist(q, fo) < 9.0 or math.dist(q, go) < 7.0 or not inside(q, ring):
            continue
        lathe(m, q[0], q[1], [(G0 - .05, .26), (G0 + .4, .26), (G0 + .4, .14), (EAVE - .9, .12), (EAVE - .5, .2), (EAVE + .05, .2)],
              IRON, 8)
    # the sheds' clerestories and ridged roofs, in strips along u kept inside the outline
    vs = [v for _, v in ring]
    v = min(vs) + 1.2
    while v + 6.0 < max(vs) - 1.0:
        v1 = v + 7.6
        for a0, a1 in spans(ring, v + 3.8):
            lo, hi = a0, a1
            for vv in (v, v1):
                for b0, b1 in spans(ring, vv):
                    if b0 < (a0 + a1) / 2 < b1:
                        lo, hi = max(lo, b0), min(hi, b1)
            lo, hi = lo + 1.2, hi - 1.2
            if hi - lo < 5.0 or math.dist(((lo + hi) / 2, v + 3.8), fo) < 6.0:
                continue
            box(m, lo, hi, v, v1, EAVE + .6, EAVE + 1.7, GLASS, True)
            gable_x(m, lo - .2, hi + .2, v, v1, EAVE + 1.7, EAVE + 4.0, ROOF)
            vm = v + 3.8                                                                     # the ridge's glazed louvre
            box(m, lo + .6, hi - .6, vm - .9, vm + .9, EAVE + 3.6, EAVE + 4.5, GLASS, True)
            gable_x(m, lo + .5, hi - .5, vm - .9, vm + .9, EAVE + 4.5, EAVE + 5.0, ROOF, ov=.15)
        v = v1 + 1.2
    floral_hall(m, fo, fang)
    gateway(m, go, gang)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
