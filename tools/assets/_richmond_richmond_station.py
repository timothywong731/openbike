"""Richmond station, the Quadrant and Kew Road (not listed): the Southern Railway's 1937 rebuilding by J. R. Scott (OSM way
165333328: the station building, its shop ranges and the platform buildings behind, one outline).

Read from the Quadrant: the Portland stone booking hall, a raised centre bay of three tall windows between square piers (the clock
in the middle one) under a hood, three small windows over it, the word STATION and a reeded parapet; the cantilevered banded canopy
over the black-faced entrance; the two flagpoles leaning out from their finned brackets; three-storey wings either side with shops
under a fascia. To the north-west along the Quadrant a two-storey shop range on the sawtooth frontage; to the north-east along Kew
Road a four-storey white block with ribbon windows over shops under a deep fascia; behind, the flat concourse roofs and the long
single-storey platform buildings along the cutting.

Heights from the EA 1 m LiDAR DSM over the outline (survey frame): wings 19.3 m OD, the booking hall's centre 20.4, the Kew Road
block 20.05 with a plant housing to 23.2 (x 27-34, y 21-26), the Quadrant shop range 16.7, the link west of the hall 14.0, the
concourse behind the hall 12.3, the platform buildings 9.6. Pavements (DSM): the forecourt 8.6, the Quadrant shops 9.4, Kew Road
7.2. The DTM under the outline runs down to the cutting (4.0-4.8), so everything stands on one podium from ground_min.
The survey top (26.64) is the edge of the taller block west of the outline (DSM 29-30 m OD at x -50..-38): TOPS cites 23.2.
Bay rhythm from look-only photographs (Wikimedia Commons: Frontage to Richmond station, geograph 8396544; Richmond Station entrance
after restoration; Richmond station in 2024 04; Richmond Station London). No operator name, roundel or logo: STATION only.
"""
import math

from city_landmarks import prism
from urban import KitMesh
from _lettering import inscription

GS, GW, GK = 8.6, 9.4, 7.2                 # pavements: the forecourt, the Quadrant shop range, Kew Road
DECK, WING, HALL = 9.6, 19.3, 20.4          # platform buildings / podium, the wings, the booking hall's centre
KEW, PLANT, WEST, LINK, CONC = 20.05, 23.2, 16.7, 14.0, 12.3


def wall(a, b):
    """A frame on a counter-clockwise outline edge a -> b: (u, v) -> (x, y), u along the wall from b towards a (so +u is to the
    left of someone facing the wall), v outward, origin mid-edge."""
    n = math.dist(a, b)
    ux, uy = (a[0] - b[0]) / n, (a[1] - b[1]) / n
    ox, oy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    return lambda u, v: (ox + u * ux - v * uy, oy + u * uy + v * ux)


def fbox(m, at, u0, u1, v0, v1, z0, z1, color, sheen=False):
    prism(m, [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], z0, z1, color, sheen)


def edges(m, poly, keep, z0, z1, proud, color, sheen=False, pitch=None, half=None, margin=.3):
    """Boxes on a counter-clockwise polygon's kept edges, their backs 0.1 m (and a tenth of proud) into the wall, so boxes of
    different depth never share a back plane, fronts proud: one per edge (a band) or, with pitch, half-width openings pitch apart.
    margin None: a band run on past both corners by proud and 1 cm, so it fills a convex corner and no end lies in a wall."""
    back = -.1 - proud / 10
    margin = -(proud + .01) if margin is None else margin
    for i, (a, b) in enumerate(zip(poly, poly[1:] + poly[:1])):
        # neighbours' boxes cross at the corners: their tops and bottoms 2-4 mm apart, so none are coplanar
        dz = .004 * (i % 2) + .002 * (i == len(poly) - 1)
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        nx, ny = dy, -dx
        usable = length - 2 * margin
        if usable < (2 * half if pitch else .5) or not keep(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (nx, ny)):
            continue
        if pitch is None:
            spans = [(margin, length - margin)]
        else:
            k = max(1, int(usable // pitch))
            spans = [(margin + usable * (j + .5) / k - half, margin + usable * (j + .5) / k + half) for j in range(k)]
        for t0, t1 in spans:
            prism(m, [(a[0] + dx * t + nx * v, a[1] + dy * t + ny * v) for t, v in ((t0, back), (t1, back), (t1, proud), (t0, proud))],
                  z0 - dz, z1 + dz, color, sheen)


def on(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def station(p):
    m = KitMesh()
    P = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .15
    # One podium over the whole outline from under the cutting's ground to the platform buildings' roofs; every block stands on it
    # (bottoms 2-10 mm over DECK, each its own: stacked without shared edges or overlapping walls) or, inside it, overlaps a
    # neighbour by 0.1 m so no two walls are coplanar.
    prism(m, P, base, DECK, "portland")
    edges(m, P, lambda mid, n: mid[1] < -18, DECK - .6, DECK + .05, .06, "white", margin=None)   # the platform canopies' valance

    hall = [(-17.157, 7.5), (18.83, 7.5), P[22], P[30], P[31]]
    prism(m, hall, DECK + .002, WING, "portland")
    prism(m, [(-21.6, -.9), (18.0, -.9), (18.0, 7.6), (-21.6, 7.6)], DECK + .004, CONC, "portland-shade")   # the concourse behind
    corner = on(P[32], P[33], -21.5)
    west = [(-38.11, -1.0), (-21.5, -1.0), corner] + P[33:40]
    link = [(-21.5, 4.0), (-17.06, 4.0), P[31], P[32], corner]
    kew = [(18.85, 15.345), P[23], P[24], (55.5, 18.1)] + P[25:31]
    prism(m, west, DECK + .006, WEST, "portland-shade")
    prism(m, link, DECK + .008, LINK, "portland-shade")
    prism(m, kew, DECK + .01, KEW, "white")
    prism(m, [(27, 21), (34, 21), (34, 26), (27, 26)], KEW - .1, PLANT, "portland-shade")

    # The Quadrant's shop range and the link: shopfronts, a deep fascia, first-floor windows, a coping
    front = lambda mid, n: n[1] > .8
    for poly, top, k in ((west, WEST, 0), (link, LINK, .02)):   # k: the two fascias meet on one line, 2 cm apart in depth
        edges(m, poly, front, GW + .2, GW + 2.9, .05, "window-dark", True, pitch=4.2, half=1.7, margin=.4)
        edges(m, poly, lambda mid, n: n[1] > .3, GW + 3.0, GW + 3.8, .3 + k, "slate", margin=None)
        edges(m, poly, lambda mid, n: n[1] > .3, top - .25, top + .12, .12 + k, "portland", margin=None)
    edges(m, west, front, GW + 4.6, GW + 6.2, .05, "window-dark", True, pitch=2.6, half=.65, margin=.5)

    # Kew Road: shopfront glass between piers under a deep fascia, three ribbon windows, a coping
    street = lambda mid, n: mid[0] > 19.5 and n[1] > .4
    out = lambda mid, n: mid[0] > 19.5
    edges(m, kew, street, GK + .2, GK + 2.95, .05, "window-dark", True)
    edges(m, kew, street, GK, GK + 3.05, .12, "white", pitch=4.5, half=.25, margin=.2)
    edges(m, kew, street, GK + 3.0, GK + 4.1, .4, "slate")
    for z in (12.0, 14.7, 17.4):
        edges(m, kew, out, z, z + 1.3, .04, "window-dark", True, margin=.5)
    edges(m, kew, out, KEW - .3, KEW + .1, .1, "white", margin=None)

    # The booking hall's front, in a frame on the outline's front edge (u along it, +u towards Kew Road, v out into the forecourt)
    at = wall(P[30], P[31])
    edges(m, hall, lambda mid, n: n[0] < -.9, GS + 7.4, GS + 9.2, .05, "window-dark", True, pitch=3.0, half=.85, margin=1.0)
    fbox(m, at, -8, 8, -11, .4, GS - .5, HALL, "portland")                                   # the raised centre bay
    fbox(m, at, -8.1, 8.1, -11.1, .6, HALL - .1, HALL + .12, "portland-shade")             # its coping
    fbox(m, at, -18.05, 18.05, -.1, .04, GS - .4, GS + .35, "ink")                          # black plinth
    fbox(m, at, -8.05, 8.05, .3, .5, GS - .45, GS + 3.5, "ink")                             # black-faced entrance
    for u in (-5.4, -1.8, 1.8, 5.4):
        fbox(m, at, u - 1.2, u + 1.2, .45, .56, GS, GS + 2.8, "window-dark", True)          # the doors
    for s in (-1, 1):
        lo, hi = sorted((s * 8.4, s * 17.7))
        fbox(m, at, lo, hi, -.1, .06, GS + .37, GS + 2.9, "window-dark", True)              # the wings' shopfronts
        lo, hi = sorted((s * 8.2, s * 18.0))
        fbox(m, at, lo, hi, -.1, .2, GS + 2.95, GS + 3.4, "slate")                          # their fascia
        lo, hi = sorted((s * 7.9, s * 18.15))
        fbox(m, at, lo, hi, -.3, .15, WING - .12, WING + .1, "portland-shade")              # the wings' coping
        for k in range(3):
            c = s * (9.4 + 8.7 * (k + .5) / 3)   # clear of the flagpole brackets
            for z in (GS + 4.4, GS + 7.4):
                fbox(m, at, c - .95, c + .95, -.1, .06, z, z + 1.8, "window-dark", True)
    # The canopy: three bands with rounded front corners, over the entrance and a little past the bay
    for i, (z0, z1, color) in enumerate(((GS + 3.45, GS + 3.72, "rs-bronze"), (GS + 3.71, GS + 3.86, "ink"),
                                          (GS + 3.85, GS + 4.05, "rs-bronze"))):
        w, d, r = 9.3 - .06 * i, 2.3 - .06 * i, 1.0
        arc = [(w - r + r * math.cos(a), d - r + r * math.sin(a)) for a in (math.pi / 2 * j / 4 for j in range(5))]
        plan = [(-w, -.1 - .02 * i), (w, -.1 - .02 * i)] + arc + [(-u, v) for u, v in reversed(arc)]
        prism(m, [at(u, v) for u, v in plan], z0, z1, color)
    # Three tall windows between four piers, the clock in the middle one; the hood; three small windows; the lettering; the reeds
    for c in (-4.95, 0, 4.95):
        fbox(m, at, c - 1.95, c + 1.95, .3, .46, GS + 4.02, GS + 8.62, "window-dark", True)
        for z in (GS + 5.0, GS + 6.0, GS + 7.0, GS + 8.0):
            fbox(m, at, c - 1.9, c + 1.9, .44, .5, z, z + .06, "portland-shade")
        for u in (c - .65, c + .65):
            fbox(m, at, u - .03, u + .03, .43, .52, GS + 4.05, GS + 8.55, "portland-shade")
        fbox(m, at, c - 1.5, c + 1.5, .3, .46, GS + 9.1, GS + 10.2, "window-dark", True)
    for u, w in ((-7.4, .55), (-2.475, .625), (2.475, .625), (7.4, .55)):
        fbox(m, at, u - w, u + w, .28, .75, GS + 3.98, GS + 8.64, "portland")
    fbox(m, at, -8.3, 8.3, .25, 1.2, GS + 8.6, GS + 9.0, "portland-shade")
    cz = GS + 6.4
    fbox(m, at, -.95, .95, .38, .55, cz - .95, cz + .95, "ink")
    fbox(m, at, -.82, .82, .42, .6, cz - .82, cz + .82, "white")
    for du, dz in ((0, .68), (.68, 0), (0, -.68), (-.68, 0)):
        fbox(m, at, du - .05, du + .05, .56, .63, cz + dz - .1, cz + dz + .1, "ink")
    for du, dz in ((0, .58), (.36, -.2)):
        m.beam((*at(0, .62), cz), (*at(du, .62), cz + dz), .035, "ink", 4)
    start = len(m.verts)
    inscription(m, "STATION", 7.5, -.42, GS + 10.55, "ink", font="sans", cap=.62)
    m.verts[start:] = [(*at(-x, -y), z) for x, y, z in m.verts[start:]]   # turned to face the forecourt
    for i in range(31):
        u = -7.5 + .5 * i
        fbox(m, at, u - .11, u + .11, .38, .52, GS + 10.95, GS + 11.7, "portland-shade")
    # The flagpoles, leaning out of finned brackets on the wings either side of the bay
    for s in (-1, 1):
        for z in (GS + 4.7, GS + 5.1, GS + 5.5):
            fbox(m, at, s * 8.75 - .15, s * 8.75 + .15, -.1, .95, z, z + .08, "white")
        m.beam((*at(s * 8.75, .15), GS + 3.9), (*at(s * 9.3, 3.0), GS + 12.6), .07, "white", 6)
    return m


MODELS = {"richmond-station": station}
INSCRIPTIONS = {"richmond-station": [("STATION", "generic word: the booking hall's 1937 lettering with the place name left off "
                                                 "(owner direction 2026-12-14)")]}
GLASS = {"richmond-station"}
FINISH = {"rs-bronze": "7a5236"}
TOPS = {"richmond-station": (23.2, "EA 1 m LiDAR DSM: the plant housing on the Kew Road block (23.1-23.2 m OD at x 27-34, "
                                   "y 21-26); the survey top 26.64 is the edge of the taller block west of the outline (DSM 29-30 m OD)")}
