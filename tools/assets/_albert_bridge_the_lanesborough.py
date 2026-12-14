"""The Lanesborough, Hyde Park Corner (former St George's Hospital, William Wilkins 1827-29; Historic England 1277491, II*).
Painted stucco Greek Revival: a rusticated ground storey, two main storeys under a dentil cornice and the 1859 attic under a
second cornice, a low slate roof behind the parapet. The east front to Hyde Park Corner is 13 bays with a double-width centre: a
tetrastyle portico of square Doric piers over the projecting ground storey, the frieze lettered ST GEORGE'S HOSPITAL under a
pediment, a balustrade over it, and the two end bays either side advanced with Doric pilasters. The Knightsbridge front has a
pilastered central projection and Holden's single-storey Portland stone porch (OSM's 5 m nib on it).

Built in a local frame square to the east front (lx along it towards Knightsbridge, ly inward, so the east front faces -ly
like a fascia), then turned into the survey frame. Heights from the survey (parapet at the DSM's front edge, 35-36 m OD; roof
37 m; chimney stacks to the DSM top) and storey proportions from the photographs (content/landmarks/SOURCES.md).
"""
import math

from city_landmarks import ccw, prism, slab_y, solid
from _lettering import inscription
from urban import KitMesh

GLASS = {"the-lanesborough"}
FINISH = {"lanes-stucco": "eadcc1", "lanes-shade": "ded0b6", "lanes-slate": "897f80"}   # art bible: stucco (Nash), cavity, slate
INSCRIPTIONS = {"the-lanesborough": [("ST GEORGE'S HOSPITAL", "Historic England list entry 1277491: the portico frieze")]}

G = 14.6                        # datum: the east and Knightsbridge fronts' pavement (DTM 13.1-15.6 m OD)
STRING, CORNICE, TOP = G + 5.6, G + 15.6, 35.2
ROWS = {"ground": (G + 1.6, G + 4.3), "first": (G + 7.0, G + 10.4), "second": (G + 11.6, G + 14.2), "attic": (G + 16.9, G + 18.9)}
PITCH = 4.12                    # the east front's bay: 13 bays and a double centre in 56.4 m


def grow(pts, d):
    """A counter-clockwise polygon offset d outward (mitred; the outline turns only at right angles)."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n = []
        for u, v in ((a, p), (p, b)):
            length = math.dist(u, v)
            n.append(((v[1] - u[1]) / length, (u[0] - v[0]) / length))
        k = d / (1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
        out.append((p[0] + (n[0][0] + n[1][0]) * k, p[1] + (n[0][1] + n[1][1]) * k))
    return out


def ob(m, a, b, t, half, o0, o1, z0, z1, color, sheen=False):
    """A box on the wall a->b (outward to its right): centred t m along it, half wide, from o0 to o1 m out from the line."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    nx, ny = dy, -dx
    cx, cy = a[0] + dx * t, a[1] + dy * t
    prism(m, [(cx + dx * s + nx * o, cy + dy * s + ny * o) for s, o in ((-half, o0), (half, o0), (half, o1), (-half, o1))],
          z0, z1, color, sheen)


def bays(m, a, b, n, rows, base=0.0, hoods=("ground", "first"), lo=0.0, hi=None):
    """n windows per row along a->b between lo and hi m, on a wall face base m out from the line, the named rows hooded."""
    hi = math.dist(a, b) if hi is None else hi
    for j in range(n):
        t = lo + (hi - lo) * (j + .5) / n
        for row in rows:
            z0, z1 = ROWS[row]
            proud = base + (.1 if row == "ground" else .04)   # the ground storey's rustication stands 0.06 m out
            ob(m, a, b, t, .65, proud - .25, proud, z0, z1, "window-dark", sheen=True)
            if row in hoods:
                ob(m, a, b, t, 1.0, base - .1, base + .24, z1 + .12, z1 + .4, "lanes-stucco")


def pilasters(m, a, b, ts, base=0.0):
    for t in ts:
        ob(m, a, b, t, .38, base - .1, base + .22, STRING + .18, CORNICE - .3, "lanes-stucco")


def lanesborough(p):
    m = KitMesh()
    raw = [tuple(q) for q in p["outline"]]
    a, b = raw[18], raw[23]                                   # the east front's corners
    span = math.dist(a, b)
    X = ((b[0] - a[0]) / span, (b[1] - a[1]) / span)
    Y = (-X[1], X[0])
    O = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    P = [((x - O[0]) * X[0] + (y - O[1]) * X[1], (x - O[0]) * Y[0] + (y - O[1]) * Y[1]) for x, y in raw]
    assert ccw(P) == P
    base = p["ground_min"] - .4
    # Single storey: the Knightsbridge porch (26-29) and, on the south return, the wing beyond 31 m out (the DSM is 5-11 m there)
    cut = (P[14][0], P[17][1] + .1)
    body = P[:15] + [cut] + P[17:27] + P[29:]
    prism(m, body, base, TOP, "lanes-stucco")

    # Horizontal lines round the whole block: channelled rustication, the string course, the dentil cornice over its shaded
    # bed mould, the attic cornice
    z = 12.0
    while z + .54 <= STRING - .2:
        prism(m, grow(body, .06), z, z + .54, "lanes-stucco")
        z += .62
    prism(m, grow(body, .18), STRING - .2, STRING + .25, "lanes-stucco")
    prism(m, grow(body, .3), CORNICE - .3, CORNICE + .05, "lanes-shade")
    prism(m, grow(body, .55), CORNICE, CORNICE + .6, "lanes-stucco")
    prism(m, grow(body, .4), TOP - .6, TOP - .2, "lanes-stucco")

    # The low slate roof behind the parapet (the DSM's 37 m OD over the block), clear of the portico's notch
    solid(m, [[(x, y, z) for x, y in r] for r, z in
              (([(-27.0, 3.6), (26.4, 3.6), (26.4, 47.6), (-27.0, 47.6)], TOP - .1),
               ([(-24.0, 6.6), (23.4, 6.6), (23.4, 44.6), (-24.0, 44.6)], 37.2))], "lanes-slate")
    for x, y, w, d in ((23.0, 18.0, 1.0, 2.6), (23.0, 24.0, 1.0, 2.6), (23.0, 32.0, 1.0, 2.6), (-2.0, 19.0, 2.6, 1.0),
                       (-17.0, 26.0, 1.0, 2.6), (-17.0, 32.0, 1.0, 2.6)):   # the stacks the DSM finds at 39.5-39.9 m OD
        prism(m, [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], TOP - .2, 39.3,
              "lanes-stucco")
        prism(m, [(x - w / 2 - .12, y - d / 2 - .12), (x + w / 2 + .12, y - d / 2 - .12), (x + w / 2 + .12, y + d / 2 + .12),
                  (x - w / 2 - .12, y + d / 2 + .12)], 39.25, 39.65, "lanes-stucco")

    # East front: six bays either side of the portico, the outer two advanced 0.3 m above the ground storey with pilasters,
    # paired blocks on their parapets
    s1, s2 = (P[18], P[19]), (P[22], P[23])
    for (u, v), out in ((s1, 0), (s2, 1)):
        length = math.dist(u, v)
        pav = 2 * length / 6
        lo, hi = (0, pav) if out == 0 else (length - pav, length)
        ob(m, u, v, (lo + hi) / 2 + (-.15 if out == 0 else .15), pav / 2 + .15, -.3, .25, STRING + .1, TOP + .1, "lanes-stucco")
        bays(m, u, v, 2, ("first", "second", "attic"), .25, lo=lo, hi=hi)
        bays(m, u, v, 2, ("ground",), lo=lo, hi=hi)
        bays(m, u, v, 4, ROWS, lo=pav if out == 0 else 0, hi=length if out == 0 else length - pav)
        pilasters(m, u, v, (lo + .45, (lo + hi) / 2, hi - .45), .25)
        for t in (lo + .9, hi - .9):
            ob(m, u, v, t, .8, -.9, .2, TOP - .15, TOP + 1.6, "lanes-stucco")

    # The portico: the ground storey brought forward under a terrace, four square Doric piers, the lettered entablature, the
    # pediment, the balustrade over the notch behind it
    c, w = .45, 4.4
    front = (-15.0, -.9), (15.0, -.9)                          # a line along the portico's front, for the boxes on it
    prism(m, [(c - w, -.9), (c + w, -.9), (c + w, 3.3), (c - w, 3.3)], base + .05, STRING + .3, "lanes-stucco")
    prism(m, [(c - w - .15, -1.05), (c + w + .15, -1.05), (c + w + .15, 3.2), (c - w - .15, 3.2)], STRING + .2, STRING + .5,
          "lanes-stucco")
    z = 12.0
    while z + .54 <= STRING - .2:
        ob(m, *front, 15.0 + c, w + .06, -.06, .1, z, z + .54, "lanes-stucco")
        z += .62
    ob(m, *front, 15.0 + c, .85, -.1, .14, G - .6, G + 3.2, "window-dark", sheen=True)          # the old entrance
    ob(m, *front, 15.0 + c, 1.25, -.12, .25, G + 3.2, G + 3.6, "lanes-stucco")
    for dx in (-3.0, -1.0, 1.0, 3.0):
        x = c + dx * 1.2
        prism(m, [(x - .5, -.8), (x + .5, -.8), (x + .5, .2), (x - .5, .2)], STRING + .4, CORNICE - 1.7, "lanes-stucco")
        prism(m, [(x - .62, -.92), (x + .62, -.92), (x + .62, .32), (x - .62, .32)], STRING + .45, STRING + .8, "lanes-stucco")
        prism(m, [(x - .66, -.98), (x + .66, -.98), (x + .66, .36), (x - .66, .36)], CORNICE - 1.95, CORNICE - 1.58,
              "lanes-stucco")
    prism(m, [(c - 6.0, -.95), (c + 6.0, -.95), (c + 6.0, 3.25), (c - 6.0, 3.25)], CORNICE - 1.6, CORNICE - .95, "lanes-stucco")
    prism(m, [(c - 5.9, -.85), (c + 5.9, -.85), (c + 5.9, 3.15), (c - 5.9, 3.15)], CORNICE - .96, CORNICE + .01, "lanes-stucco")
    prism(m, [(c - 6.4, -1.25), (c + 6.4, -1.25), (c + 6.4, 3.35), (c - 6.4, 3.35)], CORNICE - .05, CORNICE + .7, "lanes-stucco")
    inscription(m, "ST GEORGE'S HOSPITAL", 10.6, -.85, CORNICE - .48, "slate", x=c)
    top = CORNICE + .7
    slab_y(m, [(c - 6.4, top - .01), (c + 6.4, top - .01), (c, top + 2.5)], -1.2, 3.2, "lanes-stucco")
    slab_y(m, [(c - 5.6, top + .25), (c + 5.6, top + .25), (c, top + 2.0)], -1.26, -1.15, "lanes-shade")
    ends = (P[19][0] - .1, P[22][0] + .1)
    prism(m, [(ends[0], -.05), (ends[1], -.05), (ends[1], .5), (ends[0], .5)], TOP - 1.3, TOP - 1.0, "lanes-stucco")
    prism(m, [(ends[0], -.1), (ends[1], -.1), (ends[1], .55), (ends[0], .55)], TOP - .35, TOP - .05, "lanes-stucco")
    for k in range(14):
        x = ends[0] + (ends[1] - ends[0]) * (k + .5) / 14
        prism(m, [(x - .11, .1), (x + .11, .1), (x + .11, .35), (x - .11, .35)], TOP - 1.05, TOP - .3, "lanes-stucco")
    bays(m, P[20], P[21], 3, ("first", "second"), hoods=("first",))

    # Knightsbridge front: four bays either end with a pilastered end bay, the central projection's three (the double centre
    # over the porch), Holden's porch
    north = [(P[23], P[24], 4), (P[31], P[0], 4)]
    for u, v, n in north:
        bays(m, u, v, n, ROWS)
    length = math.dist(P[23], P[24])
    pilasters(m, P[23], P[24], (.45, length / 4))
    length = math.dist(P[31], P[0])
    pilasters(m, P[31], P[0], (length * 3 / 4, length - .45))
    for t in (length - 4.4, length - .9):
        ob(m, P[31], P[0], t, .8, -.9, .2, TOP - .15, TOP + 1.6, "lanes-stucco")
    for u, v in ((P[25], P[26]), (P[29], P[30])):
        bays(m, u, v, 1, ROWS)
        pilasters(m, u, v, (.45, math.dist(u, v) - .45))
    bays(m, P[26], P[29], 1, ("first", "second", "attic"), hoods=("first",))
    porch = [(P[26][0] - 1.0, P[26][1]), P[27], P[28], (P[29][0] - 1.0, P[29][1])]
    floor = G + 1.1                                            # the porch's step over Knightsbridge's pavement (15.1-15.6 m OD)
    prism(m, porch, base + .05, floor, "portland")
    face = (P[27], P[28])
    for t, r in ((.5, .5), (1.85, .33), (math.dist(*face) - 1.85, .33), (math.dist(*face) - .5, .5)):
        ob(m, *face, t, r, -.95 - r, -.95 + r, floor - .1, G + 5.05, "portland")
    prism(m, grow(porch, .12), G + 5.0, G + 6.0, "portland")
    prism(m, porch, G + 5.9, G + 6.9, "portland")
    ob(m, *face, math.dist(*face) / 2, 1.0, -2.6, -2.4, floor - .05, G + 4.0, "window-dark", sheen=True)   # the door in the porch

    wing = [(cut[0] + .5, P[14][1]), P[15], P[16], (cut[0] + .5, P[16][1])]
    prism(m, wing, base + .05, G + 4.4, "lanes-stucco")
    prism(m, grow(wing, .15), G + 4.2, G + 4.6, "lanes-stucco")
    prism(m, wing, G + 4.5, G + 5.3, "lanes-stucco")
    bays(m, P[15], P[16], 2, ("ground",), hoods=())

    # The south returns: windows on every wall that faces south or east (the west walls are party walls and the back)
    done = {P[i] for i in (18, 20, 22, 23, 31, 24, 25, 26, 29)}
    for i in range(len(body)):
        u, v = body[i], body[(i + 1) % len(body)]
        length = math.dist(u, v)
        if u in done or length < 3.0 or (v[0] - u[0]) / length < -.5:   # skip the west-facing edges (normal +ly)
            continue
        bays(m, u, v, max(1, round(length / PITCH)), ROWS)

    # Into the survey frame
    m.verts = [(O[0] + x * X[0] + y * Y[0], O[1] + x * X[1] + y * Y[1], z) for x, y, z in m.verts]
    return m


MODELS = {"the-lanesborough": lanesborough}
