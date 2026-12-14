"""The Orange Tree, 45 Kew Road, Richmond (OSM 432769894; not listed): the late-Victorian corner pub opposite the station, on the
corner of Kew Road and Clarence Street. Red brick banded in cream stone dressings ("streaky bacon") over a polished dark granite ground
floor of round-arched openings under a plain dark fascia (the real fascia's lettering is the operator's: left plain), two storeys of
paired sashes (scrolled pediments over the first floor's), a stone main cornice and blocking course; above it a slate roof with a
shaped Dutch gable on each street front, two dormers on Kew Road, and on the canted corner an octagonal turret carrying an open
belvedere under a small green copper dome. Chimney stacks on the party walls.
Proportions from look-only Commons photographs (content/landmarks/SOURCES.md once wired): the Kew Road front square-on and the corner
from Clarence Street. Heights from the survey: ground 7.07, DSM eaves 20.0, top 22.33 (the dome and the gables' finials).

Built in a local frame square to the building: u along the Kew Road front from the Clarence Street corner (outline vertex 0), w out of
the front (Kew Road at +w), z m OD; the outline is nearly rectangular in it (front 12.96 m, Clarence Street side 22.64 m). The
mesh is turned into the survey frame at the end.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, rod, slab_x, solid
from urban import KitMesh

FINISH = {
    "ot-brick": "cd673d", "ot-brick-plain": "a65a40", "ot-stone": "e2d6bf", "ot-granite": "36333a", "ot-fascia": "2a282d",
    "ot-slate": "897f80", "ot-copper": "8fac86", "ot-door": "5e3a26", "ot-pot": "b8704a",
}
GLASS = {"orange-tree"}
INSCRIPTIONS = {}

BASE = 6.8              # under ground_min 6.91
GROUND_TOP = 11.45      # top of the granite ground floor and its fascia
UPPER = 11.65           # the brick starts (over the ground floor's cornice)
PARAPET = 18.6          # the blocking course's top over the main cornice
STRIPE0, BRICK, STONE = UPPER, .40, .22   # banding: 0.4 m of brick, 0.22 m of cream stone, from UPPER
CORNER_GROUND, CORNER = .3, 1.0           # the corner's chamfer on the ground floor (keeps the outline vertex) and above
STREET = {0, 7, 8}      # chamfered outline's edges on the street: Clarence Street, Kew Road, the corner
TURRET = (1.5, -1.5, 1.56)                 # centre (u, w) and circumradius of the octagonal turret


def stone_at(z):
    return (z - STRIPE0) % (BRICK + STONE) >= BRICK - 1e-6


def bands(z0, z1):
    """Ring heights from z0 to z1 at every brick/stone change."""
    zs, k = [z0], math.floor((z0 - STRIPE0) / (BRICK + STONE))
    while True:
        for off in (BRICK, BRICK + STONE):
            z = STRIPE0 + k * (BRICK + STONE) + off
            if z0 + .02 < z < z1 - .02:
                zs.append(z)
        if STRIPE0 + k * (BRICK + STONE) > z1:
            break
        k += 1
    return sorted(zs + [z1])


def band_color(za, zb):
    return "ot-stone" if stone_at((za + zb) / 2) else "ot-brick"


def banded(m, rings, gap_colors, bottom, top):
    """A closed solid through rings (solid()), one colour per gap between rings (all its faces) and per cap."""
    colors = [bottom] + [c for c in gap_colors for _ in rings[0]] + [top]
    solid(m, rings, colors)


def offset(poly, ds):
    """A counter-clockwise polygon with each edge i moved out by ds[i] (mitred)."""
    n, out = len(poly), []
    for i in range(n):
        p, a, b = poly[i], poly[i - 1], poly[(i + 1) % n]
        t1 = ((p[0] - a[0]), (p[1] - a[1]))
        t2 = ((b[0] - p[0]), (b[1] - p[1]))
        l1, l2 = math.hypot(*t1), math.hypot(*t2)
        t1, t2 = (t1[0] / l1, t1[1] / l1), (t2[0] / l2, t2[1] / l2)
        n1, n2 = (t1[1], -t1[0]), (t2[1], -t2[0])
        d1, d2 = ds[i - 1], ds[i]
        p1 = (p[0] + n1[0] * d1, p[1] + n1[1] * d1)
        p2 = (p[0] + n2[0] * d2, p[1] + n2[1] * d2)
        cross = t1[0] * t2[1] - t1[1] * t2[0]
        if abs(cross) < 1e-6:
            out.append(p2)
            continue
        s = ((p2[0] - p1[0]) * t2[1] - (p2[1] - p1[1]) * t2[0]) / cross
        out.append((p1[0] + t1[0] * s, p1[1] + t1[1] * s))
    return out


def ring(m, poly, z0, z1, color, ds, top=None):
    pts = offset(poly, ds)
    m.profile([[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], [color] * (len(pts) + 1) + [top or color])


def raked(m, pts, u0, u1, bottom):
    """A side wall carried up over the roof, brick, under a raking stone coping: pts (w, top) from the front back."""
    slab_x(m, [(pts[0][0], bottom), (pts[-1][0], bottom)] + pts[::-1], u0, u1, "ot-brick-plain")
    (w0, z0), (w1, z1) = pts[0], pts[-1]
    edge = [(w0 + .05, z0 + (z0 - pts[1][1]) / (w0 - pts[1][0]) * .05)] + pts[1:-1] + [(w1 - .05, z1 - (pts[-2][1] - z1) / (pts[-2][0] - w1) * .05)]
    slab_x(m, [(w, z - .12) for w, z in edge] + [(w, z + .1) for w, z in edge[::-1]], u0 - .06, u1 + .06, "ot-stone")


# ---- facade parts: f(s, z, d) maps along-face s, height z, out-of-face d to a local point --------------------------------------

def face(a, b):
    """A face along a counter-clockwise edge a -> b: s from a, d outward (right of the edge)."""
    L = math.dist(a, b)
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    return lambda s, z, d: (a[0] + s * t[0] + d * t[1], a[1] + s * t[1] - d * t[0], z)


def sect(m, f, pts, d0, d1, color, sheen=False):
    solid(m, [[f(s, z, d0) for s, z in pts], [f(s, z, d1) for s, z in pts]], color, sheen)


def rect(s0, s1, z0, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


def arched(sc, hw, z0, zs, rise, n=10):
    return [(sc - hw, z0), (sc + hw, z0)] + [(sc + hw * math.cos(math.pi * i / n), zs + rise * math.sin(math.pi * i / n))
                                             for i in range(n + 1)]


def window(m, f, sc, z0, z1, n=2, pw=.8, d=0.0, sill=True):
    """White sash frame, n lights each in two sashes (dark glass), a stone sill."""
    gap = .12
    w = n * pw + (n - 1) * gap
    sect(m, f, rect(sc - w / 2 - .1, sc + w / 2 + .1, z0 - .08, z1 + .08), d - .05, d + .05, "white")
    zm = (z0 + z1) / 2
    for i in range(n):
        s0 = sc - w / 2 + i * (pw + gap)
        for a, b in ((z0, zm - .03), (zm + .03, z1)):
            sect(m, f, rect(s0, s0 + pw, a, b), d - .03, d + .08, "window-dark", True)
    if sill:
        sect(m, f, rect(sc - w / 2 - .2, sc + w / 2 + .2, z0 - .22, z0 - .06), d - .07, d + .14, "ot-stone")
    return w


def pediment(m, f, sc, w, z):
    """A pedimented stone hood over a window (the first floor's scrolled pediments, as a gable)."""
    h = w / 2 + .25
    sect(m, f, [(sc - h, z), (sc + h, z), (sc + h, z + .15), (sc, z + .6), (sc - h, z + .15)], -.06, .2, "ot-stone")


def opening(m, f, sc, hw, door=False):
    """A ground-floor round-arched opening in the granite: a cream arch head, dark glazing, a wooden door below."""
    zs, rise = 9.85, min(hw, .7)
    sect(m, f, arched(sc, hw + .15, zs - .15, zs, rise + .15), -.06, .04, "ot-stone")
    sect(m, f, arched(sc, hw, 7.0 if door else 7.45, zs, rise), -.04, .08, "window-dark", True)
    if door:
        sect(m, f, rect(sc - hw + .06, sc + hw - .06, 6.97, 9.55), -.02, .11, "ot-door")


def gable(m, f, sc, z0=18.3, d0=-.35, d1=.06):
    """A shaped Dutch gable, banded like the walls: straight to 19.95, a hollow shoulder, a round shoulder, a stepped top and a ball
    finial; small obelisk pinnacles on the shoulders."""
    def hw(z):
        if z <= 19.95:
            return 1.75
        if z <= 20.5:
            return 1.75 - .55 * math.sqrt(max(0.0, 1 - ((z - 20.5) / .55) ** 2))
        if z <= 20.95:
            return 1.2
        if z <= 21.5:
            return .65 + .55 * math.sqrt(max(0.0, 1 - ((z - 20.95) / .55) ** 2))
        if z <= 21.8:
            return .65
        return .65 - (z - 21.8) / .25 * .53
    zs = set(bands(z0, 21.8)) | {19.95, 20.5, 20.95, 21.5, 21.8, 22.05}
    zs |= {19.95 + .55 * (1 - math.cos(math.pi / 2 * i / 4)) for i in range(1, 4)}   # denser where the hollow turns fastest
    zs |= {20.95 + .55 * math.sin(math.pi / 2 * i / 4) for i in range(1, 4)}
    zs = sorted(zs)
    rings = [[f(sc + u * hw(z), z, d) for u, d in ((-1, d0), (1, d0), (1, d1), (-1, d1))] for z in zs]
    colors = ["ot-stone" if za >= 21.5 - 1e-6 else band_color(za, zb) for za, zb in zip(zs, zs[1:])]
    banded(m, rings, colors, "ot-brick", "ot-stone")
    dm = (d0 + d1) / 2
    x, y, _ = f(sc, 22.0, dm)
    lathe(m, x, y, [(22.0, .1), (22.1, .14), (22.2, .18), (22.3, .14), (22.37, .05)], "ot-stone")
    for u in (-1, 1):
        for s, zb in ((1.52, 19.9), (.98, 20.9)):
            x, y, _ = f(sc + u * s, zb, dm)
            lathe(m, x, y, [(zb, .13), (zb + .25, .13), (zb + .3, .09), (zb + .7, .02)], "ot-stone", sides=4)


def dormer(m, f, sc, pedimented):
    zs = bands(18.4, 20.35)
    rings = [[f(sc + s, z, d) for s, d in ((-1.15, -3.4), (1.15, -3.4), (1.15, -.1), (-1.15, -.1))] for z in zs]
    banded(m, rings, [band_color(a, b) for a, b in zip(zs, zs[1:])], "ot-brick", "ot-stone")
    sect(m, f, rect(sc - 1.3, sc + 1.3, 20.32, 20.47), -3.5, 0.0, "ot-stone")
    if pedimented:
        sect(m, f, [(sc - 1.25, 20.45), (sc + 1.25, 20.45), (sc, 20.95)], -.4, -.04, "ot-stone")
    window(m, f, sc, 18.85, 20.05, d=-.1, sill=False)


def turret(m):
    """Octagonal turret over the canted corner: a banded storey with three windows, a cornice, an open belvedere of eight posts, an
    entablature and an octagonal copper dome with a finial."""
    cu, cw, r = TURRET
    ph = math.pi / 8
    zs = bands(17.62, 20.0)
    rings = [[(cu + r * math.cos(ph + k * math.pi / 4), cw + r * math.sin(ph + k * math.pi / 4), z) for k in range(8)] for z in zs]
    banded(m, rings, [band_color(a, b) for a, b in zip(zs, zs[1:])], "ot-brick", "ot-stone")
    lathe(m, cu, cw, [(19.98, r + .05), (20.12, r + .22), (20.3, r + .22)], "ot-stone")
    for k in range(8):
        a = ph + k * math.pi / 4
        x, y = cu + (r - .12) * math.cos(a), cw + (r - .12) * math.sin(a)
        rod(m, (x, y, 20.26), (x, y, 21.34), .07, "white")
    lathe(m, cu, cw, [(21.3, r + .02), (21.45, r + .14), (21.6, r + .14)], "ot-stone")
    lathe(m, cu, cw, [(21.58, 1.5), (21.8, 1.42), (22.0, 1.2), (22.15, .9), (22.27, .5), (22.32, .15)], "ot-copper")
    lathe(m, cu, cw, [(22.3, .06), (22.45, .06), (22.5, .1), (22.55, .02)], "ot-stone", sides=4)
    for k in (2, 3, 4):   # the faces to Kew Road, the corner and Clarence Street
        a, b = (ph + (k - 1) * math.pi / 4, ph + k * math.pi / 4)
        fa = face((cu + r * math.cos(a), cw + r * math.sin(a)), (cu + r * math.cos(b), cw + r * math.sin(b)))
        window(m, fa, r * math.sin(math.pi / 8), 18.8, 19.85, n=1, pw=.62, sill=False)


def build(p):
    m = KitMesh()
    o = p["outline"]
    cx, cy = o[0]
    ang = math.atan2(o[7][1] - cy, o[7][0] - cx)
    c, s = math.cos(ang), math.sin(ang)
    local = [((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c) for x, y in o]

    def chamfered(k):
        a = local[0]
        side = (a[0] + (local[1][0] - a[0]) * k / math.dist(a, local[1]), a[1] + (local[1][1] - a[1]) * k / math.dist(a, local[1]))
        front = (a[0] + (local[7][0] - a[0]) * k / math.dist(a, local[7]), a[1] + (local[7][1] - a[1]) * k / math.dist(a, local[7]))
        return [side] + local[1:] + [front]

    low, high = chamfered(CORNER_GROUND), chamfered(CORNER)
    edges = len(high)

    # the block: granite ground floor, then brick banded in stone on the street fronts (plain brick on party and back walls)
    levels = [(BASE, low), (GROUND_TOP, low)] + [(z, high) for z in bands(UPPER, PARAPET)]
    rings = [[(x, y, z) for x, y in poly] for z, poly in levels]
    colors = [("ot-granite" if i in STREET else "ot-brick-plain") for i in range(edges)]
    colors += [("ot-brick" if i in STREET else "ot-brick-plain") for i in range(edges)]
    for (za, _), (zb, _) in zip(levels[2:], levels[3:]):
        colors += [(band_color(za, zb) if i in STREET else "ot-brick-plain") for i in range(edges)]
    m.profile(rings, ["ot-granite"] + colors + ["ot-slate"])

    street = lambda big, small=.02: [big if i in STREET else small for i in range(edges)]
    ring(m, low, 10.85, 11.42, "ot-fascia", street(.07))                  # the fascia, left plain
    ring(m, low, 11.38, 11.62, "ot-fascia", street(.22, .035))                  # and its cornice
    ring(m, high, 14.86, 14.98, "ot-stone", street(.05))                  # second floor's sill course
    ring(m, high, 17.42, 17.62, "ot-stone", street(.16, .03))                  # main cornice: bed mould
    ring(m, high, 17.6, 17.92, "ot-stone", street(.4, .045))                    # and corona
    ring(m, high, 18.56, 18.72, "ot-stone", [.08] * edges, top="ot-slate")                # blocking course coping

    front = lambda s_, z, d: (s_, d, z)                                   # Kew Road front: s = u from the corner
    side = face(local[0], local[1])                                       # Clarence Street side: s from the corner
    corner = face(high[-1], high[0])

    # ground floor: arched openings in the granite
    for sc, hw, door in ((1.65, .7, True), (3.75, .75, False), (5.85, .75, False), (8.9, 1.1, False), (11.75, .7, True)):
        opening(m, front, sc, hw, door)
    for i in range(8):
        opening(m, side, 2.9 + i * 2.6, .8, i == 7)

    # first and second floors
    for sc in (4.25, 7.7, 11.3):
        w = window(m, front, sc, 12.05, 13.9)
        pediment(m, front, sc, w, 14.08)
        window(m, front, sc, 15.45, 17.1)
    for i in range(9):
        sc = 2.3 + i * 2.4
        window(m, side, sc, 12.05, 13.9, n=1, pw=.95)
        sect(m, side, rect(sc - .75, sc + .75, 14.06, 14.22), -.06, .16, "ot-stone")   # hood
        window(m, side, sc, 15.45, 17.1, n=1, pw=.95)
    cl = math.dist(high[-1], high[0])
    window(m, corner, cl / 2, 12.05, 13.9, n=1, pw=.75)
    pediment(m, corner, cl / 2, .75, 14.08)
    window(m, corner, cl / 2, 15.45, 17.1, n=1, pw=.75)
    for a, b in (((2.5, .05, 11.6), (2.5, .05, 17.45)), ((9.5, .05, 11.6), (9.5, .05, 17.45))):
        rod(m, a, b, .06, "iron")                                         # downpipes
    rod(m, side(8.3, 11.6, .05), side(8.3, 17.45, .05), .06, "iron")

    # roof: slate, a ridge across the front block 4.6 m back, the long back slope down to the parapet 17 m back
    slab_x(m, [(-.6, 18.45), (-.6, 18.62), (-4.6, 21.2), (-7.0, 19.6), (-7.0, 18.45)], .25, 12.05, "ot-slate")
    slab_x(m, [(-4.6, 18.42), (-4.6, 21.15), (-17.0, 18.62), (-17.0, 18.42)], .28, 9.45, "ot-slate")
    # raking stone copings of the side walls over the roof
    raked(m, [(-.5, 18.92), (-4.6, 21.5), (-17.2, 18.88)], 0.0, .45, 18.48)
    raked(m, [(-.3, 18.92), (-4.6, 21.5), (-7.1, 19.83)], 11.85, 12.3, 18.39)
    raked(m, [(-6.9, 20.98), (-17.2, 18.88)], 9.3, 9.75, 18.36)
    # chimney stacks on the party walls, stone capped, with pots
    for u0, u1, w0, w1, top in ((11.5, 12.4, -5.6, -3.6, 22.0), (8.9, 9.8, -13.4, -11.8, 20.9)):
        solid(m, [[(x, y, z) for x, y in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))] for z in (18.5, top)], "ot-brick-plain")
        solid(m, [[(x, y, z) for x, y in ((u0 - .1, w0 - .1), (u1 + .1, w0 - .1), (u1 + .1, w1 + .1), (u0 - .1, w1 + .1))]
                  for z in (top - .05, top + .15)], "ot-stone")
        for k in range(3):
            lathe(m, (u0 + u1) / 2, w0 + (w1 - w0) * (k + .5) / 3, [(top + .12, .14), (top + .42, .11), (top + .45, .14)], "ot-pot", sides=6)

    # attic: the shaped gables, two dormers on Kew Road (a railed balcony at the corner one), the turret
    gable(m, front, 7.7)
    window(m, front, 7.7, 18.85, 20.05, d=.06, sill=False)
    gable(m, side, 5.0)
    window(m, side, 5.0, 18.85, 20.05, d=.06, sill=False)
    dormer(m, front, 4.25, False)
    sect(m, front, rect(3.2, 5.3, 18.68, 19.2), .0, .04, "iron")
    dormer(m, front, 11.3, True)
    turret(m)

    m.verts = [(cx + u * c - w * s, cy + u * s + w * c, z) for u, w, z in m.verts]
    return m


MODELS = {"orange-tree": build}
