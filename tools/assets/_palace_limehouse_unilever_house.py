"""Unilever House, 100 Victoria Embankment, Blackfriars (Historic England 1079108, II; OSM way 159590822). J. Lomax-Simpson with
Burnet, Tait and Lorne, 1930-32: a steel frame faced in Portland stone, "stripped classical", its main front following the curve of
the Embankment at the north end of Blackfriars Bridge. List entry and look-only CC photographs (content/landmarks/SOURCES.md): a
rusticated base of three storeys (square windows, round-arched ones in alternate bays on the second floor) that curves inward at the
middle to a central arched entrance with square-headed doors either side; free-standing unfluted Ionic columns through the next three
floors, the metal-framed windows recessed behind them; entablature and a strongly marked cornice; the attic storey over it, a parapet
pierced by windows; set-back storeys behind. Solid end bays close the colonnade; on the canted end faces, round plinths carry Sir
William Reid Dick's "Controlled Energy" groups (a horse held by a figure; in copyright, so mass only: a rough horse-and-figure block,
no modelling of the composition). No lettering: the company name is never modelled.

Survey frame (palace_limehouse_survey.json "unilever-house"): x across, y along bearing 145.2 deg, +y at the junction. The front
(OSM vertices 11-20) is an arc of a circle centred (25.00, -108.18), radius 141.06 (least squares, vertices within 0.45 m; the
2 m notch 15-16 is the entrance recess); the canted end faces carry the plinths' jogs (7-9 and 22-25). EA LiDAR DSM along radii
in from the front: the attic parapet 38.6-39 m, the set-back storeys 45.5-46 m from about 6 m in, plant to 48-49.3 m (the DSM top,
49.64); the rear wing 42-43 m, the back lobe 30-33 m. The DSM's front face sits about 4 m inside OSM's, and photographs from the
street and the bridge show nothing over the front's parapet but the roof garden's shrubs, so the set-back block stands 14 m behind the
front (out of sight from the junction), the garden in front of it. The pavement in front 7.8 m (DTM). Storey heights from the photographs scaled
to the DSM's parapet. Stone: cleaned Portland scaled for a landmark facing the sun (art bible section 2).
"""
import math

from city_landmarks import along_edges, box, clip, lathe, obox, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {"uh-stone": "d6cab3", "uh-shade": "c4b8a1", "uh-sculpt": "b9ae99", "uh-frame": "2e2f33", "uh-roof": "a49e94",
          "uh-planting": "5d7a34"}

C, R = (25.00, -108.18), 141.06       # the front's circle
G = 7.8                               # the pavement in front (DTM)
BASE_TOP = 22.0                       # top of the rusticated base, under the colonnade
CAP = 30.75                           # top of the Ionic capitals
ENT = (30.74, 32.4)                   # entablature
CORNICE = (32.35, 33.2)
ATTIC = (33.15, 38.35)
COPING = (38.3, 38.9)                 # the parapet's top: DSM 38.6-39 along the front
SETBACK = 45.6                        # set-back storeys (DSM 45.5-46)
REAR = 42.6                           # rear wing (DSM 42-43)
LOBE = 31.9                           # the back lobe (DSM 30-33)
COLUMNS = 16                          # the photographs: sixteen columns, fifteen bays, between the solid end bays
END = math.radians(2.6)               # each end bay's arc (6.4 m)
BASE_ROWS = ((9.3, 11.7), (13.5, 15.9), (17.6, 20.5))
COL_ROWS = ((22.6, 24.9), (25.6, 27.9), (28.6, 30.4))
SET_ROWS = ((39.4, 41.6), (42.6, 44.8))


def pol(th, r):
    return (C[0] + r * math.cos(th), C[1] + r * math.sin(th))


def ang(p):
    return math.atan2(p[1] - C[1], p[0] - C[0])


def at(th, r, u):
    """A point r out from the circle's centre along th, u along the tangent there (u grows with th)."""
    return (C[0] + r * math.cos(th) - u * math.sin(th), C[1] + r * math.sin(th) + u * math.cos(th))


def tbox(m, th, r0, r1, u0, u1, z0, z1, color, sheen=False):
    """A box in the tangent frame at th: r0-r1 out from the centre, u0-u1 along the tangent."""
    prism(m, [at(th, r0, u0), at(th, r1, u0), at(th, r1, u1), at(th, r0, u1)], z0, z1, color, sheen)


def tslab(m, th, r0, r1, section, color, sheen=False):
    """A section in the tangent frame's u-z, run from r0 to r1 out from the centre."""
    solid(m, [[(*at(th, r, u), z) for u, z in section] for r in (r0, r1)], color, sheen)


def arched(u0, u1, z0, zs, n=6):
    h = (u1 - u0) / 2
    return [(u0, z0), (u1, z0)] + [(u0 + h + h * math.cos(math.pi * k / n), zs + h * math.sin(math.pi * k / n)) for k in range(n + 1)]


def ring(r0, r1, zs, n=6):
    """A round arch's surround in u-z: radii r0 to r1 about (0, zs)."""
    return ([(r1 * math.cos(math.pi * k / n), zs + r1 * math.sin(math.pi * k / n)) for k in range(n + 1)]
            + [(r0 * math.cos(math.pi * k / n), zs + r0 * math.sin(math.pi * k / n)) for k in range(n, -1, -1)])


def tangents(poly, a0, a1, r, step=math.radians(1.5)):
    """The polygon cut back to tangents of the circle at radius r, every step from a0 to a1."""
    n = max(1, round((a1 - a0) / step))
    for k in range(n + 1):
        th = a0 + (a1 - a0) * k / n
        poly = clip(poly, lambda q, th=th: r - ((q[0] - C[0]) * math.cos(th) + (q[1] - C[1]) * math.sin(th)))
    return poly


def offset(poly, d):
    """A counter-clockwise polygon moved d outward (mitred)."""
    out = []
    for i, p in enumerate(poly):
        a, b = poly[i - 1], poly[(i + 1) % len(poly)]
        n1 = (p[1] - a[1], a[0] - p[0])
        n2 = (b[1] - p[1], p[0] - b[0])
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / max(.3, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    return out


def inward(a, b, d):
    """>= 0 at least d inside a counter-clockwise edge a-b's line."""
    l = math.dist(a, b)
    return lambda q: ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / l - d


def sculpture(m, centre, nrm, z0):
    """A plain round plinth's group as mass only: a rough block, a horse's body, legs, neck and head, a figure at its side."""
    k = 1.3                                                   # the groups stand about 4.5 m high (photographs)
    t = (-nrm[1] * k, nrm[0] * k)
    nrm = (nrm[0] * k, nrm[1] * k)
    p = lambda u, w: (centre[0] + u * t[0] + w * nrm[0], centre[1] + u * t[1] + w * nrm[1])
    a = math.atan2(t[1], t[0])
    obox(m, *p(0, .1), 1.55 * k, .8 * k, z0 - .05, z0 + .45 * k, a, "uh-sculpt")   # the rough rock under the group
    for u in (-.95, .85):
        for w in (-.25, .4):
            m.beam((*p(u, w), z0 + .4 * k), (*p(u * .9, w * .8), z0 + 1.9 * k), .14 * k, "uh-sculpt", 4)
    obox(m, *p(-.05, .08), 1.25 * k, .42 * k, z0 + 1.8 * k, z0 + 2.85 * k, a, "uh-sculpt")              # the body
    m.beam((*p(1.0, .08), z0 + 2.6 * k), (*p(1.55, .15), z0 + 3.75 * k), .3 * k, "uh-sculpt", 5)    # the neck, raised
    obox(m, *p(1.75, .2), .45 * k, .22 * k, z0 + 3.45 * k, z0 + 4.05 * k, a + .5, "uh-sculpt")          # the head
    lathe(m, *p(-.4, .85), [(z0 + .4 * k, .34 * k), (z0 + 2.1 * k, .3 * k), (z0 + 2.9 * k, .26 * k), (z0 + 3.1 * k, .14 * k)], "uh-sculpt", 6)   # the figure
    lathe(m, *p(-.4, .85), [(z0 + 3.05 * k, .14 * k), (z0 + 3.15 * k, .2 * k), (z0 + 3.5 * k, .16 * k)], "uh-sculpt", 6)
    m.beam((*p(-.3, .8), z0 + 2.7 * k), (*p(.6, .3), z0 + 2.95 * k), .1 * k, "uh-sculpt", 4)       # the arm to the bridle


def unilever(p):
    m = KitMesh()
    P = [tuple(v) for v in p["outline"]]
    base = p["ground_min"] - .3
    a11, a20 = ang(P[11]), ang(P[20])
    arc = lambda a0, a1, n: [pol(a0 + (a1 - a0) * k / n, R) for k in range(1, n)]
    front = [P[11]] + arc(a11, a20, 26) + [P[20]]
    a14, a17 = ang(P[14]), ang(P[17])
    notch = [P[11]] + arc(a11, a14, 11) + [pol(a14, R), P[15], P[16], pol(a17, R)] + arc(a17, a20, 11) + [P[20]]
    ends = lambda curve: P[:7] + [P[10]] + curve + [P[21], P[26]]              # the plinths' jogs left to the plinths
    low = ends(notch) + P[27:]                                                 # the ground storey, with the entrance recess
    high = ends(front) + P[27:]
    U = ends(front) + P[27:30]                                                 # the main block over the base, without the back lobe
    lobe = P[29:] + [P[0]]

    # The base: a plinth course on the outline itself (every corner down to the ground), the rusticated storeys over it, channelled
    # joints as shallow bands, the base's cornice
    prism(m, P, base, 8.45, "uh-shade")
    prism(m, offset(low, .2), base + .02, 8.6, "uh-shade")
    prism(m, low, 8.5, 12.58, "uh-stone")
    prism(m, high, 12.6, BASE_TOP, "uh-stone")
    for z in (9.9, 11.3, 12.45, 14.4, 15.8, 16.95, 18.9, 20.3):
        prism(m, offset(low if z < 12.4 else high, .05), z, z + (.3 if z in (12.45, 16.95) else .12), "uh-shade")
    prism(m, offset(high, .35), 21.55, 22.05, "uh-shade")

    # Over the base: the recessed wall behind the colonnade (tangents at bay middles), the solid end bays, the back lobe
    ca, cb = a11 + END, a20 - END
    cols = [ca + (cb - ca) * k / (COLUMNS - 1) for k in range(COLUMNS)]
    mids = [(x + y) / 2 for x, y in zip(cols, cols[1:])]
    core = offset(U, -.05)
    for th in mids:
        core = clip(core, lambda q, th=th: R - 1.7 - ((q[0] - C[0]) * math.cos(th) + (q[1] - C[1]) * math.sin(th)))
    prism(m, core, 21.9, 33.18, "uh-stone")
    for a0, a1 in ((a11 - .002, ca + .004), (cb - .004, a20 + .002)):
        n = 4
        prism(m, [pol(a0 + (a1 - a0) * k / n, R - .25) for k in range(n + 1)] + [pol(a1 - (a1 - a0) * k / n, R - 2.2) for k in range(n + 1)],
              21.95, 33.16, "uh-stone")
    prism(m, offset(lobe, -.05), 21.9, LOBE, "uh-stone")

    # Entablature, cornice, attic and its coping round the whole block; the front cut to the colonnade's face
    U1 = tangents(U, a11, a20, R - .32)
    prism(m, offset(U1, .12), *ENT, "uh-stone")
    prism(m, offset(U1, .5), CORNICE[0], 32.66, "uh-shade")
    prism(m, offset(U1, .95), 32.64, CORNICE[1], "uh-stone")
    prism(m, offset(U1, -.1), *ATTIC, "uh-stone")
    prism(m, offset(U1, .2), *COPING, "uh-shade")

    # The set-back storeys, the rear wing, plant on the roof (the DSM top)
    S = tangents(U, a11 - .03, a20 + .03, R - 14.0, math.radians(3))   # photographs: nothing over the front's parapet from the street
    for a, b in ((P[0], P[1]), (P[4], P[5]), (P[27], P[28]), (P[21], P[26]), (P[6], P[10])):
        S = clip(S, inward(a, b, 4.0))
    S = clip(S, lambda q: q[1] + 40)
    front_s, rear_s = clip(S, lambda q: q[1] + 14), clip(S, lambda q: -14 - q[1])
    prism(m, front_s, 38.2, SETBACK, "uh-stone")
    prism(m, rear_s, 38.25, REAR, "uh-stone")
    box(m, -2.5, 4.5, 11.0, 17.0, SETBACK - .1, 49.4, "uh-roof")
    box(m, 29.5, 34.5, 4.0, 9.0, SETBACK - .1, 48.4, "uh-roof")
    box(m, -24.0, -19.0, -2.0, 3.0, SETBACK - .1, 47.9, "uh-roof")
    # The roof garden behind the front's parapet (photographs): planters and shrubs over the coping
    prism(m, [pol(a11 + .01 + (a20 - a11 - .02) * k / 16, R - 1.0) for k in range(17)] + [pol(a20 - .01 - (a20 - a11 - .02) * k / 16, R - 9.0) for k in range(17)],
          COPING[1] - .05, 39.5, "uh-planting")
    for k in range(11):
        x, y = pol(a11 + .03 + (a20 - a11 - .06) * k / 10, R - (3.5 if k % 2 else 6.5))
        lathe(m, x, y, [(39.45, 1.2), (40.3, 1.5), (41.2 + .3 * (k % 3), .4)], "leaf-core", 6)
    for poly in (front_s, rear_s):
        for z0, z1 in SET_ROWS:
            if poly is rear_s and z1 > REAR:
                continue
            along_edges(m, poly, 4.0, .8, .3, .08, z0, z1, "window-dark", min_edge=3.0, margin=1.0, keep=lambda mid, n: abs(mid[1] + 14) > .01)

    # The colonnade: plinths, shafts, capitals; behind, three storeys of metal-framed windows in each bay
    for th in cols:
        x, y = pol(th, R - .85)
        obox(m, x, y, .66, .66, BASE_TOP - .03, 22.35, th, "uh-shade")
        lathe(m, x, y, [(22.3, .6), (22.55, .6), (22.55, .5), (29.95, .44), (30.15, .48)], "uh-stone", 12)
        obox(m, x, y, .82, .42, 30.05, 30.5, th + math.pi / 2, "uh-stone")                # the volutes' block
        obox(m, x, y, .7, .7, 30.45, CAP, th, "uh-shade")                                  # abacus
    for th in mids:
        half = R * (cols[1] - cols[0]) / 2 - .75
        for z0, z1 in COL_ROWS:
            tbox(m, th, R - 1.78, R - 1.52, -half, half, z0, z1, "window-dark", True)
            tbox(m, th, R - 1.58, R - 1.48, -half + .03, half - .03, z1 - .75, z1 - .67, "uh-frame")
        for u in (-half / 3, half / 3):                     # the metal frames' mullions run through the three storeys
            tbox(m, th, R - 1.56, R - 1.45, u - .06, u + .06, COL_ROWS[0][0] - .02, COL_ROWS[-1][1] + .02, "uh-frame")

    # The base along the front: windows in every bay, round-arched on the second floor in alternate bays; the central arched entrance in
    # the recess, square-headed doors either side
    for i, th in enumerate(mids):
        for j, (z0, z1) in enumerate(BASE_ROWS):
            if j == 0 and a14 - .01 < th < a17 + .01:      # over the entrance recess
                continue
            if j == 2 and i % 2 == 0:
                tslab(m, th, R - .2, R + .1, arched(-1.0, 1.0, z0 - .4, z1 - .4), "window-dark", True)
                tslab(m, th, R - .25, R + .16, ring(.98, 1.25, z1 - .4), "uh-shade")
            else:
                tbox(m, th, R - .2, R + .1, -.85, .85, z0, z1, "window-dark", True)
    q0, q1 = P[16], P[15]                                                      # the recess's back wall
    t = ((q1[0] - q0[0]) / math.dist(q0, q1), (q1[1] - q0[1]) / math.dist(q0, q1))
    o = (t[1], -t[0])
    wall = lambda u, w: (q0[0] + u * t[0] + w * o[0], q0[1] + u * t[1] + w * o[1])
    L = math.dist(q0, q1)
    for u, sec in ((L / 2, arched(-1.6, 1.6, G - .1, G + 3.0)), (L / 2 - 4.2, [(-.8, G - .1), (.8, G - .1), (.8, G + 2.9), (-.8, G + 2.9)]),
                   (L / 2 + 4.2, [(-.8, G - .1), (.8, G - .1), (.8, G + 2.9), (-.8, G + 2.9)])):
        solid(m, [[(*wall(u + a, w), z) for a, z in sec] for w in (-.27, .12)], "window-dark", True)
    solid(m, [[(*wall(L / 2 + a, w), z) for a, z in ring(1.58, 1.85, G + 3.0)] for w in (-.33, .2)], "uh-shade")

    # The end bays: a stack of narrow windows on each; urns on the attic over them
    for a0, a1 in ((a11, ca), (cb, a20)):
        th = (a0 + a1) / 2
        for z0, z1 in BASE_ROWS:
            tbox(m, th, R - .2, R + .1, -.55, .55, z0, z1, "window-dark", True)
        for z0, z1 in COL_ROWS:
            tbox(m, th, R - .32, R - .17, -.55, .55, z0, z1, "window-dark", True)
        tbox(m, th, R - .5, R - .34, -.55, .55, 34.0, 37.2, "window-dark", True)
        n = 3
        prism(m, [pol(a0 + (a1 - a0) * k / n, R - .1) for k in range(n + 1)] + [pol(a1 - (a1 - a0) * k / n, R - 6.0) for k in range(n + 1)],
              COPING[0] + .05, 40.1, "uh-stone")                                  # the end bay's raised parapet
        prism(m, [pol(a0 + (a1 - a0) * k / n, R + .1) for k in range(n + 1)] + [pol(a1 - (a1 - a0) * k / n, R - 6.2) for k in range(n + 1)],
              40.05, 40.45, "uh-shade")
        for f in (.25, .75):
            x, y = pol(a0 + (a1 - a0) * f, R - .9)
            lathe(m, x, y, [(40.4, .5), (40.7, .5), (40.7, .28), (41.0, .42), (41.8, .5), (42.1, .28), (42.4, .08)], "uh-stone", 8)

    # The attic storey's windows, one over each bay
    for th in mids:
        tbox(m, th, R - .5, R - .34, -1.5, 1.5, 33.8, 37.6, "window-dark", True)
        tbox(m, th, R - .37, R - .3, -1.47, 1.47, 34.95, 35.1, "uh-frame")

    # The canted end faces: round plinths carrying the sculpture groups, a window either side
    for a, b in ((P[21], P[26]), (P[6], P[10])):
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        o = (t[1], -t[0])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        lathe(m, *mid, [(base + .04, 2.0), (18.3, 2.0)], "uh-stone", 12)
        lathe(m, *mid, [(18.25, 2.08), (18.6, 2.08), (18.6, 2.35), (19.0, 2.35)], "uh-shade", 12)
        sculpture(m, (mid[0] + o[0] * .6, mid[1] + o[1] * .6), o, 19.0)
        for u in (.9, L - .9):
            c = (a[0] + t[0] * u + o[0] * .05, a[1] + t[1] * u + o[1] * .05)
            for z0, z1 in BASE_ROWS + COL_ROWS + ((34.0, 37.2),):
                obox(m, *c, .45, .15, z0, z1, math.atan2(t[1], t[0]), "window-dark")

    # The flanks and back: windows on the base, the floors behind the colonnade's level, the attic
    curve = lambda mid, n: math.dist(mid, C) > R - 2.5 or abs(ang(mid) - (a11 + a20) / 2) < (a20 - a11) / 2 - .01 and math.dist(mid, C) > R - 8
    flank = lambda mid, n: not curve(mid, n) and math.dist(mid, ((P[21][0] + P[26][0]) / 2, (P[21][1] + P[26][1]) / 2)) > 4 \
        and math.dist(mid, ((P[6][0] + P[10][0]) / 2, (P[6][1] + P[10][1]) / 2)) > 4
    for z0, z1 in BASE_ROWS:
        along_edges(m, high, 4.0, .75, .3, .08, z0, z1, "window-dark", min_edge=3.0, margin=1.0, keep=flank)
    z0, z1 = COL_ROWS[0][0], COL_ROWS[-1][1]               # tall windows between square piers through the colonnade's floors
    along_edges(m, offset(U, -.05), 4.0, 1.0, .3, .08, z0, z1, "window-dark", min_edge=3.0, margin=1.0,
                keep=lambda mid, n: flank(mid, n) and math.dist(mid, ((P[29][0] + P[0][0]) / 2, (P[29][1] + P[0][1]) / 2)) > 1)
    along_edges(m, offset(lobe, -.05), 4.0, 1.0, .3, .08, z0, z1, "window-dark", min_edge=3.0, margin=1.0,
                keep=lambda mid, n: math.dist(mid, ((P[29][0] + P[0][0]) / 2, (P[29][1] + P[0][1]) / 2)) > 1)
    along_edges(m, offset(U1, -.1), 4.0, 1.0, .3, .08, 33.8, 37.6, "window-dark", min_edge=3.0, margin=1.0, keep=flank)
    return m


MODELS = {"unilever-house": unilever}
