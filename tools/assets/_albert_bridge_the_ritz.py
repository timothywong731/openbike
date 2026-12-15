"""The Ritz, Piccadilly (Historic England 1226499, II*; OSM way 26706806). Mewes and Davis, 1906: a steel frame clad in Norwegian
granite on the ground storey and Portland stone above, a green slate mansard roof. Piccadilly front of fifteen bays (Mewes and
Davis's Piccadilly elevation, Academy Architecture 1906, plate XXV): an open arcade of round arches over the pavement, three stone
storeys and an attic under two cornices, a balustrade, then the steep mansard with two tiers of dormers; three pavilions of three
bays (the corners and the centre) carry taller pyramidal roofs, copper over slate, copper ribs on the hips, copper lions on the
corner pavilions. The Green Park front is five bays under one hipped roof with a big pedimented dormer in its middle.

Survey frame (albert_bridge_survey.json "the-ritz"): x across, y along bearing 320.1 deg, +y at Piccadilly. The OSM outline's north
edge is the face of the upper storeys over the arcade; the arcade's piers stand on it and its passage runs 4.3 m in behind them, all
inside the outline (Piccadilly's centreline is 12-14 m out). Heights from the EA LiDAR: Piccadilly pavement 18.9 m OD, the main
mansard's top 52.8 m (DSM 52-53 over the block), the pavilion roofs 54.3 m and the chimney caps 56.2 m (DSM top 55.4 m). The
DSM keeps a low roof (25-29 m) over the court in the south side and 35-36 m over the south end of the Green Park wing.
Storey heights are scaled from the Piccadilly elevation to the DSM. No lettering (the hotel's name is a brand).
"""
import math

from city_landmarks import arcade, ccw, clip, inside, lathe, obox, prism, rod, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {"ritz-copper": "79a48f", "ritz-granite": "a19f99"}

G0 = 18.85                       # Piccadilly pavement at the arcade (DTM 18.7-19.1)
BAY = 15                         # bays along Piccadilly
DEPTH = 13.5                     # pavilion depth behind the Piccadilly face
PASSAGE = 4.3                    # the arcade's back wall behind the face
ARCH_HALF, SPRING, APEX = 1.55, 22.6, 24.15
FLOORS = [(26.3, 29.2), (30.3, 33.0), (34.0, 36.3), (38.6, 41.2)]
MANSARD = (42.45, .8, 52.8, 4.2)                     # foot z, inset; top z, inset
PAV = [(42.3, .6), (51.95, 2.912), (51.85, 2.88), (54.3, 4.8)]   # lower stage (slate) to 51.95, upper (copper) from 51.85


def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def uw(f, p):
    dx, dy = p[0] - f[0], p[1] - f[1]
    return dx * f[2] + dy * f[3], dx * f[4] + dy * f[5]


def lbox(m, f, u0, u1, w0, w1, z0, z1, color):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color)


def lslab(m, f, section, w0, w1, color):
    """A section in the frame's u-z run from w0 to w1 inward."""
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color)


def off(poly, d):
    """A counter-clockwise polygon offset outward by d (inward when negative), mitred."""
    out = []
    for i, p1 in enumerate(poly):
        p0, p2 = poly[i - 1], poly[(i + 1) % len(poly)]
        e1 = frame(p0, p1)
        e2 = frame(p1, p2)
        a = (p1[0] - e1[4] * d, p1[1] - e1[5] * d)
        b = (p1[0] - e2[4] * d, p1[1] - e2[5] * d)
        cross = e1[2] * e2[3] - e1[3] * e2[2]
        if abs(cross) < 1e-9:
            out.append(a)
            continue
        s = ((b[0] - a[0]) * e2[3] - (b[1] - a[1]) * e2[2]) / cross
        out.append((a[0] + s * e1[2], a[1] + s * e1[3]))
    return out


def meet(l1, l2):
    (p1, d1), (p2, d2) = l1, l2
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    s = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / cross
    return (p1[0] + s * d1[0], p1[1] + s * d1[1])


def line(f, u, w, along=True):
    """The line through frame point (u, w), along the frame's edge or (along=False) across it."""
    return pt(f, u, w), ((f[2], f[3]) if along else (f[4], f[5]))


def dm(z):   # the main mansard's inset from the face at height z
    return MANSARD[1] + (z - MANSARD[0]) * (MANSARD[3] - MANSARD[1]) / (MANSARD[2] - MANSARD[0])


def dp(z):   # a pavilion's lower stage
    return PAV[0][1] + (z - PAV[0][0]) * (PAV[1][1] - PAV[0][1]) / (PAV[1][0] - PAV[0][0])


def lion(m, x, y, z, ang, color):
    """A couchant lion facing ang on a low plinth, 1.3 m long, 1 m high; parts staggered so no two faces are coplanar."""
    c, s = math.cos(ang), math.sin(ang)
    for fwd, along, across, z0, z1 in ((0, .65, .35, 0, .2), (-.1, .5, .22, .15, .62), (-.42, .2, .26, .12, .72),
                                       (.42, .2, .26, .45, 1.0), (.66, .08, .13, .6, .82), (.33, .1, .2, .14, .5),
                                       (.5, .12, .17, .17, .32)):
        obox(m, x + fwd * c, y + fwd * s, along, across, z + z0, z + z1, ang, color)


def the_ritz(p):
    m = KitMesh()
    out = ccw([tuple(v) for v in p["outline"]])
    A, W, S1, S2, S3, E = out
    base = p["ground_min"] - .3
    N = frame(E, A)                          # Piccadilly face, u from the Arlington Street corner west to Green Park
    L = N[6]
    WF = frame(A, W)                         # Green Park face
    EF = frame(S3, E)                        # Arlington Street face
    wn = lambda q: uw(N, q)[1]
    un = lambda q: uw(N, q)[0]

    # The main block, less the court on the south side (DSM 25-29 m) and the Green Park wing's south end (35-36 m)
    wy = A[1] + (W[1] - A[1]) * (A[1] + 7.5) / (A[1] - W[1])
    wx = A[0] + (W[0] - A[0]) * (A[1] + 7.5) / (A[1] - W[1])
    main = ccw([A, (wx, -7.5), (-17.0, -7.5), (-17.0, -3.5), (9.5, -3.5), S1, S2, S3, E])
    assert abs(wy + 7.5) < 1e-6

    # Ground storey: granite behind the arcade, the court's low roof, the wing's south end
    prism(m, clip(out, lambda q: wn(q) - PASSAGE), base, 25.35, "ritz-granite")
    court = clip(clip(off(out, -.05), lambda q: q[0] + 17.3), lambda q: -3.2 - q[1])
    court = clip(court, lambda q: (q[1] - S1[1]) * (9.5 - S1[0]) - (q[0] - S1[0]) * (-3.5 - S1[1]) + .3 * math.dist(S1, (9.5, -3.5)))
    prism(m, court, 25.28, 27.0, "ritz-granite")
    wing_x = A[0] + (W[0] - A[0]) * (A[1] + 6.5) / (A[1] - W[1])
    p1 = (-17.0, W[1] + (S1[1] - W[1]) * (-17.0 - W[0]) / (S1[0] - W[0]))
    prism(m, off(ccw([(wing_x, -6.5), W, p1, (-17.0, -6.5)]), -.06), 25.3, 36.0, "portland")

    # The arcade along Piccadilly: fifteen round arches, the passage open at the Green Park end, shut at Arlington Street
    centres = [L * (i + .5) / BAY for i in range(BAY)]
    lslab(m, N, arcade(0, L, 18.3, 25.3, [(c - ARCH_HALF, c + ARCH_HALF, SPRING, APEX) for c in centres], 6), -.15, .9, "ritz-granite")
    lslab(m, WF, arcade(.2, 4.45, 18.25, 25.25, [(1.1, 4.0, SPRING, SPRING + 1.45)], 6), -.15, .9, "ritz-granite")
    prism(m, clip(clip(out, lambda q: 1.2 - un(q)), lambda q: PASSAGE - wn(q)), 18.35, 25.2, "ritz-granite")
    for c in centres:
        lbox(m, N, c - .28, c + .28, -.27, .0, APEX - .2, APEX + .6, "portland")       # keystone heads
        lbox(m, N, c - 1.3, c + 1.3, PASSAGE - .08, PASSAGE + .08, 18.3, 22.9, "window-dark")   # shop fronts at the back
    for k in range(1, 5):                                                               # Green Park ground storey
        c = WF[6] * (k + .5) / 5
        lbox(m, WF, c - 1.1, c + 1.1, -.05, .15, 19.9, 23.6, "window-dark")
    for k in range(9):                                                                  # Arlington Street ground storey
        c = EF[6] * (k + .5) / 9
        lbox(m, EF, c - 1.0, c + 1.0, -.05, .15, 19.7, 23.4, "window-dark")

    # Stone storeys, string course, two cornices
    prism(m, off(main, -.03), 25.0, 37.1, "portland")
    prism(m, off(main, .25), 25.1, 25.6, "portland-shade")
    solid(m, [[(*q, z) for q in off(main, d)] for d, z in ((.05, 36.7), (.65, 37.15), (.65, 37.75))], "portland")
    prism(m, off(main, -.03), 37.7, 42.1, "portland")
    solid(m, [[(*q, z) for q in off(main, d)] for d, z in ((0, 41.9), (.38, 42.15), (.38, 42.55))], "portland")

    # Pavilions: the two corners and the centre of the Piccadilly front, each three bays; the Green Park one runs the whole wing
    third = L / 5
    back_nw = frame((wx, -7.5), (-17.0, -7.5))

    def pav_ring(kind, d):
        front = line(N, 0, d)
        if kind == "ne":
            side, inner, back = line(EF, 0, d), line(N, third - d, 0, False), line(N, 0, DEPTH - d)
            return [meet(front, side), meet(front, inner), meet(back, inner), meet(back, side)]
        if kind == "c":
            a, b, back = line(N, 2 * third + d, 0, False), line(N, 3 * third - d, 0, False), line(N, 0, DEPTH - d)
            return [meet(front, a), meet(front, b), meet(back, b), meet(back, a)]
        side, inner, back = line(WF, 0, d), line(N, L - third + d, 0, False), line(back_nw, 0, d)
        return [meet(front, inner), meet(front, side), meet(back, side), meet(back, inner)]

    pavs = {k: [pav_ring(k, d) for _, d in PAV] for k in ("ne", "c", "nw")}
    for k, rings in pavs.items():
        (z0, _), (z1, _), (z2, _), (z3, _) = PAV
        r0, r1, r2, r3 = rings
        solid(m, [[(*q, z0) for q in r0], [(*q, z1) for q in r1]], "slate")
        solid(m, [[(*q, z2) for q in r2], [(*q, z3) for q in r3]], "ritz-copper")
        for j in range(4):
            rod(m, (*r0[j], z0), (*r1[j], z1), .1, "ritz-copper", 6)
            rod(m, (*r2[j], z2), (*r3[j], z3), .1, "ritz-copper", 6)
        cx, cy = sum(q[0] for q in r3) / 4, sum(q[1] for q in r3) / 4
        lathe(m, cx, cy, [(z3 - .1, .35), (z3 + .4, .35), (z3 + .4, .2), (z3 + 1.0, .05)], "ritz-copper", 6)
        if k != "c":                                   # the corner pavilions' copper lions, facing out from the roof's corners
            for q in r3:
                a = math.atan2(q[1] - cy, q[0] - cx)
                lion(m, q[0] - .5 * math.cos(a), q[1] - .5 * math.sin(a), z3 - .1, a, "ritz-copper")
    under_pav = lambda q: any(inside(q, rings[0]) for rings in pavs.values())

    # The main mansard, its copper hips and cresting
    foot, top = off(main, -MANSARD[1]), off(main, -MANSARD[3])
    solid(m, [[(*q, MANSARD[0]) for q in foot], [(*q, MANSARD[2]) for q in top]], "slate")
    for a, b in zip(foot, top):
        if not under_pav(b):
            rod(m, (*a, MANSARD[0]), (*b, MANSARD[2]), .1, "ritz-copper", 6)
    for i, a in enumerate(top):
        f = frame(a, top[(i + 1) % len(top)])
        dz = .012 * (i % 3)
        lbox(m, f, 0, f[6], -.06, .12, 52.75 + dz, 53.05 + dz, "ritz-copper")

    # Windows, iron balconettes, balustrade and dormers, edge by edge (main's edges: 0 Green Park, 7 Arlington Street, 8 Piccadilly)
    bays = {0: 5, 1: 4, 2: 1, 3: 5, 4: 2, 5: 1, 6: 5, 7: 9, 8: BAY}
    floors = {1: FLOORS[3:], 2: [], 3: FLOORS[1:], 4: FLOORS[1:], 5: FLOORS[1:]}
    street = (0, 7, 8)
    for i, a in enumerate(main):
        f = frame(a, main[(i + 1) % len(main)])
        n = bays[i]
        cs = [f[6] * (k + .5) / n for k in range(n)]
        for c in cs:
            for z0, z1 in floors.get(i, FLOORS):
                lbox(m, f, c - .85, c + .85, -.04, .2, z0, z1, "window-dark")
                if i in street and z0 < 37:
                    lbox(m, f, c - .98, c + .98, -.14, .0, z0 - .1, z0 + .62, "iron")
        dz = .012 * (i % 3)
        lbox(m, f, 0, f[6], -.05, .4, 42.5 + dz, 42.8 + dz, "portland")
        lbox(m, f, .2, f[6] - .2, .12, .3, 42.75 + dz, 43.4 + dz, "portland-shade")   # ends inside the piers
        lbox(m, f, 0, f[6], -.08, .43, 43.35 + dz, 43.6 + dz, "portland")
        for k in range(n + 1):
            u = f[6] * k / n
            lbox(m, f, u - .25, u + .25, -.1, .45, 42.48 + dz, 43.75 + dz, "portland")
        if i not in street:
            continue
        for k, c in enumerate(cs):
            pav = under_pav(pt(f, c, 1.5))
            if i == 0 and k == 2:                    # the Green Park front's big pedimented dormer
                lbox(m, f, c - 1.6, c + 1.6, .62, 4.0, 43.45, 47.9, "portland")
                lbox(m, f, c - 1.0, c + 1.0, .57, .9, 43.8, 47.4, "window-dark")
                lslab(m, f, [(c - 1.85, 47.8), (c + 1.85, 47.8), (c, 49.2)], .56, 3.9, "ritz-copper")
                continue
            lbox(m, f, c - .8, c + .8, .62, 3.6, 43.45 + dz, 46.3 + dz, "portland")      # dz: corner dormers of two faces meet
            lbox(m, f, c - .5, c + .5, .57, .87, 43.75 + dz, 45.95 + dz, "window-dark")
            lslab(m, f, [(c - .95, 46.2 + dz), (c + .95, 46.2 + dz), (c, 47.05 + dz)], .56, 3.5, "ritz-copper")
            f2 = (dp if pav else dm)(48.4) - .25
            lbox(m, f, c - .45, c + .45, f2, f2 + 2.2, 48.4 + dz, 49.95 + dz, "portland")
            lbox(m, f, c - .28, c + .28, f2 - .05, f2 + .2, 48.6 + dz, 49.7 + dz, "window-dark")
            lslab(m, f, [(c - .6, 49.85 + dz), (c + .6, 49.85 + dz), (c, 50.5 + dz)], f2 - .06, f2 + 2.1, "ritz-copper")

    # Channelled pilaster strips framing the pavilions on the Piccadilly front
    for u in (.45, third, 2 * third, 3 * third, 4 * third, L - .45):
        lbox(m, N, u - .45, u + .45, -.15, .1, 25.55, 36.9, "portland-shade")

    # Chimney stacks: the links' ends on the main roof, the Green Park pavilion's ridge, Arlington Street
    stacks = [(N, u, 6.0, 9.0, 52.3, 55.9) for u in (16.4, 26.6, 45.2, 55.4)]
    stacks += [(WF, u, 5.6, 8.6, 53.2, 55.9) for u in (6.0, 20.5)]
    stacks += [(EF, u, 6.0, 8.5, 52.3, 55.9) for u in (10.0, 21.0)]
    for f, u, w0, w1, z0, z1 in stacks:
        lbox(m, f, u - .9, u + .9, w0, w1, z0, z1, "portland")
        lbox(m, f, u - 1.05, u + 1.05, w0 - .15, w1 + .15, z1 - .05, z1 + .3, "portland-shade")
    return m


MODELS = {"the-ritz": the_ritz}
