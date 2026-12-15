"""The Red Lion and Pineapple, 281 High Street, Acton (OSM 1580241909; not listed): the red brick corner pub at Acton High Street
and Gunnersbury Lane. A single-storey painted pub front wraps the rounded corner and runs down both streets: cream pilasters, a
royal blue dado band, big windows with arched glazing bars, double doors on the corner, a dark fascia (left plain: the real one
carries the operator's lettering) under a red cornice. Over the corner bay a brick parapet with a central pier (the real pier
carries a lion figure, the pub's sign in the round: left off, like any sign picture). Behind it the red brick first floor turns
the corner in three planes: a central front under a steep gable with a stone-crossed oculus, flanked by two tall chimneys, and
two angled returns; the street ranges carry slate roofs ending in parapet gables with kneelers over the returns. Plain hanging sign
boards on brackets at the two outer corners of the returns.
Proportions from look-only Commons photographs (Red Lion and Pineapple, Acton, W3 (4462904803); geograph 4399775, 4399774,
6297669). Heights from the survey: ground 26.17 (ground_min 25.88), DSM eaves 33.39, top 37.95 (the chimneys and the gable).

Built in the survey frame (x across, y along the bearing, z m OD); the outline is counter-clockwise: vertices 0-4 the party and
back walls, edge 5 Gunnersbury Lane, 6-10 the rounded corner, edge 11 Acton High Street.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _richmond_orange_tree import arched, face, offset, rect, ring, sect
from city_landmarks import lathe, obox, rod, solid
from urban import KitMesh

FINISH = {
    "rl-brick": "c8603b", "rl-brick-dark": "a14c36", "rl-stone": "e4d8bf", "rl-cream": "e9dfb6", "rl-blue": "2a4590",
    "rl-navy": "1f2236", "rl-red": "8e2a2c", "rl-slate": "7d7274", "rl-flat": "6a6264", "rl-pot": "b8704a", "rl-door": "ebe7dc",
}
GLASS = {"red-lion-and-pineapple"}
INSCRIPTIONS = {}

BASE = 25.75                 # under ground_min 25.88
DADO = 27.1                  # top of the blue dado band
FASCIA0, FASCIA1 = 29.7, 30.3
CORNICE = 30.55              # the red cornice's top; the corner bay's flat roof under it
PARAPET = 31.4               # the corner bay's brick parapet
EAVES = 34.0                 # the street ranges' eaves (DSM 60th pct 33.39 takes in the flat back roofs)
RIDGE = 37.0                 # the street ranges' ridges (35 degree slopes)
APEX = 37.6                  # the corner gable's apex
STACK = 37.45                # chimney stacks' tops, pots to 37.95
DEPTH = 8.5                  # the street ranges' depth under their pitched roofs
SETBACK = 2.2                # the first floor's corner front behind the bay's curve at vertices 7 and 10
STREET = {5, 6, 7, 8, 9, 10, 11}
CURVE = range(6, 12)         # outline vertices of the rounded corner


def convex(m, pts, faces, color):
    """A convex solid from its vertices and faces, each face wound to face away from the centroid."""
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    out = []
    for f in faces:
        a, b, d = (pts[i] for i in f[:3])
        u, v = [b[i] - a[i] for i in range(3)], [d[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        out.append(f if sum(n[i] * (a[i] - c[i]) for i in range(3)) > 0 else f[::-1])
    m.add(pts, out, color)


def roof(m, f, s0, s1, hip0, hip1):
    """A slate roof along a street face (f, from s0 to s1), DEPTH deep, hipped or gabled at each end."""
    o, z0 = .3, EAVES - .12
    a, b = s0 - (o if hip0 else 0), s1 + (o if hip1 else 0)      # a gabled end stops inside its parapet gable
    e = [f(a, z0, o), f(b, z0, o), f(b, z0, -DEPTH - .1), f(a, z0, -DEPTH - .1)]
    r = [f(s0 + DEPTH / 2 if hip0 else a, RIDGE, -DEPTH / 2), f(s1 - DEPTH / 2 if hip1 else b, RIDGE, -DEPTH / 2)]
    convex(m, e + r, [(0, 1, 2, 3), (0, 1, 5, 4), (3, 2, 5, 4), (0, 3, 4), (1, 2, 5)], "rl-slate")


def gable_end(m, f, s, kneeler):
    """A brick parapet gable across a street range at s, with a stone coping (kneelers at its feet over the returns)."""
    wall = [(.05, EAVES - .25), (.05, EAVES + .3), (-DEPTH / 2, RIDGE + .35), (-DEPTH - .05, EAVES + .3), (-DEPTH - .05, EAVES - .25)]
    solid(m, [[f(s + t, z, d) for d, z in wall] for t in (-.22, .22)], "rl-brick")
    k = .5 if kneeler else .3
    cope = [(.15, EAVES + .2), (.15, EAVES + k), (-DEPTH / 2, RIDGE + .55), (-DEPTH - .15, EAVES + k), (-DEPTH - .15, EAVES + .2),
            (-DEPTH / 2, RIDGE + .25)]
    solid(m, [[f(s + t, z, d) for d, z in cope] for t in (-.3, .3)], "rl-stone")


def sash(m, f, sc, z0, z1, w=1.05):
    """A white two-sash window: a white frame with four dark panes standing proud of it, a stone sill, a rubbed brick head and key.
    (Every part keeps its own faces' planes: overlapping parts never share one.)"""
    sect(m, f, rect(sc - w / 2 - .08, sc + w / 2 + .08, z0 - .08, z1 + .08), -.04, .04, "white")
    zm, pw = (z0 + z1) / 2, (w - .06) / 2
    for a in (sc - w / 2, sc + .03):
        for c, e in ((z0, zm - .04), (zm + .04, z1)):
            sect(m, f, rect(a, a + pw, c, e), -.03, .07, "window-dark", True)
    sect(m, f, rect(sc - w / 2 - .14, sc + w / 2 + .14, z0 - .2, z0 - .05), -.05, .12, "rl-stone")
    sect(m, f, arched(sc, w / 2 + .14, z1 + .08, z1 + .1, .2, 6), -.045, .035, "rl-brick-dark")
    sect(m, f, [(sc - .13, z1 + .12), (sc + .13, z1 + .12), (sc + .17, z1 + .42), (sc - .17, z1 + .42)], -.035, .09, "rl-stone")


def shop_window(m, f, s0, s1):
    """A big pub window over the dado: a white frame, dark glass proud of it in a big light and a top light over the transom, and
    an arched glazing bar over the big light."""
    z0, z1 = DADO + .05, FASCIA0 - .1
    zt = z0 + (z1 - z0) * .74
    sect(m, f, rect(s0, s1, z0, z1), -.04, .04, "white")
    sect(m, f, rect(s0 + .1, s1 - .1, z0 + .12, zt - .05), -.03, .07, "window-dark", True)
    sect(m, f, rect(s0 + .1, s1 - .1, zt + .05, z1 - .1), -.03, .07, "window-dark", True)
    sc, hw, n = (s0 + s1) / 2, (s1 - s0) / 2 - .12, 8
    rise, top = min(.6, hw * .45), zt - .09
    outer = [(sc + hw * math.cos(math.pi * i / n), top - rise + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inner = [(sc + (hw - .07) * math.cos(math.pi * i / n), top - rise + (rise - .07) * math.sin(math.pi * i / n))
             for i in range(n + 1)]
    sect(m, f, outer + inner[::-1], -.025, .09, "white")


def door(m, f, sc):
    """Glazed double doors under a fanlight, the glass proud of the painted frame."""
    sect(m, f, rect(sc - .85, sc + .85, BASE + .05, FASCIA0 - .1), -.045, .04, "rl-door")
    for a, b, c, e in ((sc - .74, sc - .07, DADO - .5, 29.0), (sc + .07, sc + .74, DADO - .5, 29.0), (sc - .74, sc + .74, 29.12, 29.5)):
        sect(m, f, rect(a, b, c, e), -.03, .07, "window-dark", True)


def frontage(m, f, s0, s1, kinds):
    """The painted pub front along one face from s0 to s1: bays between pilasters, each a window ('w') or a door ('d')."""
    step = (s1 - s0) / len(kinds)
    for i, kind in enumerate(kinds):
        a, b = s0 + i * step + .3, s0 + (i + 1) * step - .3
        if kind == "d":
            sc = (a + b) / 2
            door(m, f, sc)
            for c, e in ((a, sc - .9), (sc + .9, b)):
                if e - c > .1:
                    sect(m, f, rect(c, e, BASE + .05, DADO), -.02, .05, "rl-blue")
        else:
            sect(m, f, rect(a, b, BASE + .05, DADO), -.02, .05, "rl-blue")
            shop_window(m, f, a, b)
        if 0 < i:
            pilaster(m, f, s0 + i * step)


def pilaster(m, f, s):
    sect(m, f, rect(s - .27, s + .27, BASE + .05, DADO), -.025, .14, "rl-blue")
    sect(m, f, rect(s - .25, s + .25, DADO, FASCIA0 - .25), -.03, .12, "rl-cream")
    sect(m, f, rect(s - .32, s + .32, FASCIA0 - .25, FASCIA0), -.035, .17, "rl-cream")


def corner_pilaster(m, a, p, b):
    """A pilaster on the painted front's vertex p (between edges a->p and p->b), square to the bisector."""
    t1 = math.atan2(p[1] - a[1], p[0] - a[0])
    t2 = math.atan2(b[1] - p[1], b[0] - p[0])
    ang = t1 + math.atan2(math.sin(t2 - t1), math.cos(t2 - t1)) / 2
    for z0, z1, w, d, c in ((BASE + .05, DADO, .29, .17, "rl-blue"), (DADO, FASCIA0 - .25, .27, .15, "rl-cream"),
                            (FASCIA0 - .25, FASCIA0, .34, .2, "rl-cream")):
        obox(m, p[0], p[1], w, d, z0, z1, ang, c)


def chimney(m, x, y, ang):
    obox(m, x, y, .55, .45, EAVES - 1.0, STACK - .3, ang, "rl-brick")
    obox(m, x, y, .68, .58, STACK - .3, STACK - .12, ang, "rl-brick-dark")      # oversailing courses
    obox(m, x, y, .6, .5, STACK - .12, STACK, ang, "rl-brick")
    for k in (-1, 1):
        lathe(m, x + k * .27 * math.cos(ang), y + k * .27 * math.sin(ang),
              [(STACK - .02, .15), (STACK + .35, .12), (STACK + .42, .16), (STACK + .5, .14)], "rl-pot", sides=6)


def hanging_sign(m, p, out):
    """An iron bracket out of a corner at p along the unit vector out, a plain board on two eyes under it."""
    ux, uy = out
    z = 33.15
    rod(m, (p[0] - ux * .1, p[1] - uy * .1, z), (p[0] + ux * 1.35, p[1] + uy * 1.35, z), .04, "iron")
    rod(m, (p[0] - ux * .1, p[1] - uy * .1, z - .7), (p[0] + ux * .9, p[1] + uy * .9, z - .02), .03, "iron")
    for s in (.5, 1.15):
        rod(m, (p[0] + ux * s, p[1] + uy * s, z - .02), (p[0] + ux * s, p[1] + uy * s, z - .25), .015, "iron")
    cx, cy, ang = p[0] + ux * .82, p[1] + uy * .82, math.atan2(uy, ux)
    obox(m, cx, cy, .46, .03, z - 1.5, z - .24, ang, "rl-cream")
    obox(m, cx, cy, .4, .045, z - 1.44, z - .3, ang, "rl-navy")


def build(p):
    m = KitMesh()
    o = [tuple(v) for v in p["outline"]]
    n = len(o)

    # the corner front of the first floor: vertices 7 and 10 moved SETBACK in, square to the chord of the curve
    (ax, ay), (bx, by) = o[6], o[11]
    L = math.hypot(bx - ax, by - ay)
    nx, ny = (by - ay) / L, -(bx - ax) / L              # outward, right of the counter-clockwise chord
    p7 = (o[7][0] - nx * SETBACK, o[7][1] - ny * SETBACK)
    p10 = (o[10][0] - nx * SETBACK, o[10][1] - ny * SETBACK)
    upper = o[:7] + [p7, p10, o[11]]                    # edges 0-4 back, 5 Gunnersbury Lane, 6 return, 7 front, 8 return, 9 High St
    up_street = {5, 6, 7, 8, 9}

    # ground storey: the painted pub front 0.15 proud on the streets, brick on the party and back walls
    ground = offset(o, [.15 if i in STREET else 0.0 for i in range(n)])
    m.profile([[(x, y, z) for x, y in ground] for z in (BASE, CORNICE - .05)],
              ["rl-brick"] + [("rl-cream" if i in STREET else "rl-brick") for i in range(n)] + ["rl-flat"])
    ring(m, ground, FASCIA0, FASCIA1 - .02, "rl-navy", [.06 if i in STREET else -.05 for i in range(n)])
    ring(m, ground, FASCIA1, CORNICE, "rl-red", [.2 if i in STREET else -.06 for i in range(n)], top="rl-flat")

    # the first floor, brick, the back walls a touch in from the ground storey's
    up = offset(upper, [0.0 if i in up_street else -.03 for i in range(len(upper))])
    m.profile([[(x, y, z) for x, y in up] for z in (CORNICE - .1, EAVES)], ["rl-brick"] * (len(up) + 1) + ["rl-flat"])
    ring(m, up, EAVES - .3, EAVES + .06, "rl-stone", [.12] * len(up), top="rl-flat")     # eaves course; the flat back roofs
    ring(m, up, CORNICE - .12, CORNICE + .08, "rl-brick-dark", [.05 if i in up_street else -.08 for i in range(len(up))])

    # the corner bay's parapet over the curve, a pier at its middle
    outer, inner = offset(o, [.1] * n), offset(o, [-.22] * n)
    bay = [outer[i] for i in CURVE] + [inner[i] for i in reversed(CURVE)]
    solid(m, [[(x, y, z) for x, y in bay] for z in (CORNICE - .08, PARAPET)], "rl-brick")
    cope_o, cope_i = offset(o, [.16] * n), offset(o, [-.28] * n)
    cope = [cope_o[i] for i in CURVE] + [cope_i[i] for i in reversed(CURVE)]
    solid(m, [[(x, y, z) for x, y in cope] for z in (PARAPET, PARAPET + .14)], "rl-red")
    mx, my = (o[8][0] + o[9][0]) / 2, (o[8][1] + o[9][1]) / 2
    ang = math.atan2(o[9][1] - o[8][1], o[9][0] - o[8][0])
    obox(m, mx - nx * .1, my - ny * .1, .95, .35, CORNICE - .05, PARAPET + .55, ang, "rl-brick")
    obox(m, mx - nx * .1, my - ny * .1, 1.05, .43, PARAPET + .55, PARAPET + .7, ang, "rl-red")

    # the pub front: bays round the corner (doors on its middle) and down both streets
    faces = {i: face(ground[i], ground[(i + 1) % n]) for i in STREET}
    lens = {i: math.dist(ground[i], ground[(i + 1) % n]) for i in STREET}
    plan = {5: "wwwdw", 6: "ww", 7: "w", 8: "d", 9: "w", 10: "ww", 11: "wdwwww"}
    for i, kinds in plan.items():
        frontage(m, faces[i], 0.0, lens[i], kinds)
    for i in range(5, 13):
        corner_pilaster(m, ground[(i - 1) % n], ground[i % n], ground[(i + 1) % n])

    # first-floor windows
    uf = {i: face(up[i], up[(i + 1) % len(up)]) for i in up_street}
    ul = {i: math.dist(up[i], up[(i + 1) % len(up)]) for i in up_street}
    w0, w1 = 31.55, 33.25
    for i, count in ((5, 5), (9, 6)):
        for k in range(count):
            sash(m, uf[i], ul[i] * (k + .5) / count, w0, w1)
    for i in (6, 8):
        sash(m, uf[i], ul[i] / 2, w0, w1)
    W = ul[7]
    fc = uf[7]
    for s in (W * .3, W * .7):
        sash(m, fc, s, w0, w1, w=.95)

    # roofs: the street ranges, gabled over the returns and hipped at their far ends; the corner block's steep front gable
    roof(m, uf[5], 0.0, ul[5], True, False)
    gable_end(m, uf[5], ul[5], True)
    roof(m, uf[9], 0.0, ul[9], False, True)
    gable_end(m, uf[9], 0.0, True)
    z0, back = EAVES - .15, -9.5                                          # the corner block's roof, hipped at its back
    convex(m, [fc(-.3, z0, -.6), fc(W + .3, z0, -.6), fc(W + .3, z0, back), fc(-.3, z0, back), fc(W / 2, APEX - .25, -.6),
               fc(W / 2, APEX - .25, back + W / 2 + .3)], [(0, 1, 2, 3), (0, 3, 5, 4), (1, 2, 5, 4), (0, 1, 4), (3, 2, 5)], "rl-slate")
    sect(m, fc, [(0, EAVES - .25), (W, EAVES - .25), (W, EAVES + .05), (W / 2, APEX - .1), (0, EAVES + .05)], -.65, .03, "rl-brick")
    sect(m, fc, [(-.15, EAVES - .05), (.35, EAVES - .05), (W / 2, APEX - .3), (W - .35, EAVES - .05), (W + .15, EAVES - .05),
                 (W + .15, EAVES + .25), (W / 2, APEX + .1), (-.15, EAVES + .25)], -.55, .1, "rl-stone")

    # the gable's oculus: rubbed brick surround, a white frame and cross bars over dark glass, a stone cross of keys
    zc, sc = 35.35, W / 2
    circle = lambda r, k=16: [(sc + r * math.cos(math.tau * i / k), zc + r * math.sin(math.tau * i / k)) for i in range(k)]
    sect(m, fc, circle(1.0), -.01, .07, "rl-brick-dark")
    sect(m, fc, circle(.78), -.02, .1, "white")
    sect(m, fc, circle(.66), -.03, .12, "window-dark", True)
    sect(m, fc, rect(sc - .66, sc + .66, zc - .04, zc + .04), -.04, .16, "white")
    sect(m, fc, rect(sc - .04, sc + .04, zc - .66, zc + .66), -.045, .165, "white")
    for a, b, c, e in ((sc - 1.55, sc - .85, zc - .16, zc + .16), (sc + .85, sc + 1.55, zc - .16, zc + .16),
                       (sc - .2, sc + .2, zc + .82, zc + 1.25), (sc - .15, sc + .15, zc - 1.3, zc - .82)):
        sect(m, fc, rect(a, b, c, e), -.05, .18, "rl-stone")
    for s in (sc - 2.0, sc + 2.0):                                            # the stone vent blocks either side
        sect(m, fc, rect(s - .28, s + .28, 34.6, 34.95), -.05, .2, "rl-stone")

    # the paired chimneys flanking the gable, just behind the corner front
    fa = math.atan2(p10[1] - p7[1], p10[0] - p7[0])
    for s in (-.75, W + .75):
        x, y, _ = fc(s, 0, -.9)
        chimney(m, x, y, fa)

    # plain hanging sign boards at the returns' outer corners
    for i in (6, 9):
        a, b, c = upper[i - 1], upper[i], upper[(i + 1) % len(upper)]
        e1 = math.atan2(b[1] - a[1], b[0] - a[0])
        e2 = math.atan2(c[1] - b[1], c[0] - b[0])
        bis = e1 + math.atan2(math.sin(e2 - e1), math.cos(e2 - e1)) / 2 - math.pi / 2
        hanging_sign(m, b, (math.cos(bis), math.sin(bis)))
    return m


MODELS = {"red-lion-and-pineapple": build}
