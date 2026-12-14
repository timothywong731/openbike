"""St Mary the Virgin, Putney (Historic England 1065519, grade II*), at the Putney end of Putney Bridge.
The 15th-century west tower: coursed ragstone with limestone ashlar dressings to its diagonal buttresses, three stages divided by
string courses, an embattled parapet, a stair turret in the north-east corner rising above it with its own battlements, paired
louvred belfry lights in square hood moulds, blue clock dials on the west and south faces of the middle stage (the sundial under
the south one), and the arched west doorway under a deep Perpendicular window. E. Lapidge's 1836 body behind it: yellow stock
brick with Bath stone dressings, straight parapets, buttressed bays of tall pointed windows, a shallow slate roof over the nave
(rebuilt after the 1973 fire), a lower flat-roofed block to the east, the glazed cafe annex to the south-west.
Sources: the list entry (britishlistedbuildings.co.uk mirror), look-only Commons photographs (content/landmarks/SOURCES.md), the OSM
outline and the EA LiDAR: the tower's merlons 25.3-25.5 m OD over the DTM's 6.25 at its foot, the turret 27.8 (the DSM top), the
nave's parapet 14.6 with its ridge 16.9 on the tower's axis, the south-west block 13.7, the east block 10.2.
The church's axis is turned about 13 degrees from the survey frame: the tower and the nave are built in a local frame (u north
across the axis, v west along it, origin at the middle of the tower's west plinth, OSM's vertices 2 and 3).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import clip, pointed, prism, rod, solid
from urban import KitMesh

FINISH = {"smp-rag": "9f9787", "smp-ashlar": "dfd3b6", "smp-brick": "d9c389", "smp-slate": "86797b", "smp-dial": "3a78c4",
          "smp-louvre": "3f3a36", "smp-mullion": "8f8d88"}
INSCRIPTIONS = {}

RAG, ASHLAR, BRICK, SLATE, DIAL = "smp-rag", "smp-ashlar", "smp-brick", "smp-slate", "smp-dial"
PANE, LOUVRE, GILT, DOOR, MULLION = "window-dark", "smp-louvre", "gilt", "wood-dark", "smp-mullion"

GT = 6.25                # the DTM at the tower's foot
TU, V0, V1 = 3.05, -.3, -6.0   # the tower's body: +-TU across, its west face at V0, its east face at V1 (DSM: 5.5-6 m square)
MERLON, CRENEL = 25.5, 24.6    # the battlements' top and the crenels' floor (DSM 25.3-25.5)
TURRET = 27.8                   # the stair turret's merlons (the DSM top)
PARAPET, PARAPET_SW, PARAPET_E, RIDGE = 14.6, 13.7, 10.2, 16.9
# Survey-frame lines between the nave block, the east block (y < CUT_E) and the south-west one (x < CUT_SW), and their heights, all
# from the EA LiDAR 1 m DSM (OGL v3) sampled over the OSM outline: the nave's parapet reads 14.5-14.6 m OD, the east block's flat roof
# 10.2 m (y -11 to -16), the south-west block's flat roof 13.6-14.1 m (x -18 to -9). The south-west block is the glazed cafe annex
# against the church's south-west brick corner (Commons "Church of St Mary the Virgin, Putney, London 03").
CUT_E, CUT_SW = -10.5, -8.85


def offset(pts, d):
    """A counter-clockwise outline grown d outward (mitred)."""
    out = []
    for i, q in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n1 = [(q[1] - a[1]), -(q[0] - a[0])]
        n2 = [(b[1] - q[1]), -(b[0] - q[0])]
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((q[0] + (n1[0] + n2[0]) * k, q[1] + (n1[1] + n2[1]) * k))
    return out


def st_mary_putney(p):
    out = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .3
    g = p["ground"]
    m = KitMesh()
    k, kb = [0], [0]

    def foot():   # every part's own base, a few mm apart, so no two bottoms are coplanar
        k[0] += 1
        return base - .004 * k[0]

    # the local frame: origin mid-way along the tower's west plinth, n north across the axis, w west along it
    (ax, ay), (bx, by) = out[2], out[3]
    span = math.hypot(bx - ax, by - ay)
    n = ((ax - bx) / span, (ay - by) / span)
    w = (-n[1], n[0])
    ox, oy = (ax + bx) / 2, (ay + by) / 2

    def L(u, v):
        return (ox + u * n[0] + v * w[0], oy + u * n[1] + v * w[1])

    def lprism(pts, z0, z1, color):
        prism(m, [L(u, v) for u, v in pts], z0, z1, color)

    def lbox(u0, u1, v0, v1, z0, z1, color):
        lprism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, color)

    def onface(c, d, nn, poly, s0, s1, color):
        """A (t, z) outline on a wall through c (frame), along d, outward nn, extruded from s0 to s1 off the wall (each part's
        hidden back 1.5 mm deeper than the last, in a cycle of seven: overlapping parts are made one after another)."""
        kb[0] += 1
        s0 -= .0015 * (kb[0] % 7)
        solid(m, [[(c[0] + d[0] * t + nn[0] * s, c[1] + d[1] * t + nn[1] * s, z) for t, z in poly] for s in (s0, s1)], color)

    def lface(side):
        """A tower face: its centre (frame), along and outward (frame), its half width."""
        cu, cv, nu, nv, half = {"W": (0, V0, 0, 1, TU), "E": (0, V1, 0, -1, TU), "N": (TU, (V0 + V1) / 2, 1, 0, (V0 - V1) / 2),
                                "S": (-TU, (V0 + V1) / 2, -1, 0, (V0 - V1) / 2)}[side]
        vec = lambda du, dv: (du * n[0] + dv * w[0], du * n[1] + dv * w[1])
        return L(cu, cv), vec(nv, -nu), vec(nu, nv), half

    def rect(t0, t1, z0, z1):
        return [(t0, z0), (t1, z0), (t1, z1), (t0, z1)]

    def arch(t0, t1, z0, zs, za, steps=4):
        return [(t0, z0), (t1, z0), (t1, zs)] + pointed(t0, t1, zs, za, steps)[::-1] + [(t0, zs)]

    def disc(tc, zc, r, sides=16):
        return [(tc + r * math.cos(i * math.tau / sides), zc + r * math.sin(i * math.tau / sides)) for i in range(sides)]

    def window(c, d, nn, tc, wd, z0, zs, za, lights=2):
        """A pointed window: an ashlar surround, dark glass, ashlar mullions."""
        onface(c, d, nn, arch(tc - wd / 2 - .18, tc + wd / 2 + .18, z0 - .2, zs, za + .2), -.06, .05, ASHLAR)
        onface(c, d, nn, arch(tc - wd / 2, tc + wd / 2, z0, zs, za), -.06, .08, PANE)
        for i in range(1, lights):
            t = tc - wd / 2 + wd * i / lights
            onface(c, d, nn, rect(t - .05, t + .05, z0 - .06, za - .25), -.06, .1, ASHLAR)

    # ---- the body: the outline without the tower's projection (OSM 2-3), split at the DSM's roof heights ----------------------------
    body = out[:2] + out[4:]
    north = clip(body, lambda q: q[1] - CUT_E)
    blocks = [(clip(north, lambda q: q[0] - CUT_SW), PARAPET), (clip(north, lambda q: CUT_SW - q[0]), PARAPET_SW),
              (clip(body, lambda q: CUT_E - q[1]), PARAPET_E)]
    for pts, top in blocks[::2]:
        prism(m, pts, foot(), top - .35, BRICK)
        prism(m, offset(pts, .06), top - .37, top, ASHLAR)                     # the stone coping, a little proud

    def inner(a, b):   # an edge on a cut between blocks, or under the tower
        on_cut = lambda q: abs(q[1] - CUT_E) < 1e-6 or abs(q[0] - CUT_SW) < 1e-6
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        rel = (mid[0] - ox, mid[1] - oy)
        u, v = rel[0] * n[0] + rel[1] * n[1], rel[0] * w[0] + rel[1] * w[1]
        return (on_cut(a) and on_cut(b)) or (abs(u) < 3.5 and -6.5 < v < .2)

    for pts, top in blocks[:1]:
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            length = math.dist(a, b)
            upper = abs(a[1] - CUT_E) < 1e-6 and abs(b[1] - CUT_E) < 1e-6    # the nave's east wall over the east block's roof
            if length < 2.8 or (inner(a, b) and not upper):
                continue
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            nn = (d[1], -d[0])
            z0, zs, low = (PARAPET_E + .5, PARAPET_E + 2.0, PARAPET_E - .1) if upper else (g + 1.6, g + 4.7, None)
            bays = max(1, round(length / 4.6))
            wd = min(2.3, length / bays - 1.1)                                # four-light Perpendicular where the bay allows
            for j in range(bays):
                window(a, d, nn, length * (j + .5) / bays, wd, z0, zs, top - .95, 4 if wd >= 2.0 else 2)
            for j in range(1, bays):                                           # buttresses between the bays
                t = length * j / bays
                onface(a, d, nn, rect(t - .35, t + .35, low or foot(), top - .5), -.1, .55, BRICK)
                onface(a, d, nn, [(t - .3, top - .55), (t + .3, top - .55), (t + .3, top + .1), (t, top + .35), (t - .3, top + .1)],
                       -.1, .5, ASHLAR)

    # the east block: square-headed windows in ashlar surrounds
    pts = blocks[2][0]
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        length = math.dist(a, b)
        if length < 2.4 or inner(a, b):
            continue
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        nn = (d[1], -d[0])
        bays = max(1, round(length / 3.2))
        for j in range(bays):
            tc = length * (j + .5) / bays
            onface(a, d, nn, rect(tc - .75, tc + .75, 7.7, 9.7), -.06, .05, ASHLAR)
            onface(a, d, nn, rect(tc - .6, tc + .6, 7.85, 9.55), -.06, .08, PANE)

    # ---- the glazed annex: two storeys of dark curtain glazing between grey mullions, a floor band, a flat overhanging roof and a
    # canopy over its longest face
    sw = blocks[1][0]
    prism(m, sw, foot(), PARAPET_SW - .3, PANE, True)
    prism(m, offset(sw, .35), PARAPET_SW - .32, PARAPET_SW, MULLION)
    prism(m, offset(sw, .05), g + 3.3, g + 3.6, MULLION)
    edges = []
    for i, a in enumerate(sw):
        b = sw[(i + 1) % len(sw)]
        length = math.dist(a, b)
        if length < .5 or inner(a, b):
            continue
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        nn = (d[1], -d[0])
        edges.append((length, a, d, nn))
        posts = max(1, round((length - .2) / 1.5))
        for j in range(1, posts + 1):                                          # each corner's post from the edge ending there
            t = .1 + (length - .2) * j / posts
            onface(a, d, nn, rect(t - .06, t + .06, foot(), PARAPET_SW - .31), -.06, .09, MULLION)
    length, a, d, nn = max(edges)
    onface(a, d, nn, rect(.6, length - .6, g + 3.22, g + 3.42), -.1, 1.8, MULLION)

    # ---- the nave roof: shallow slate, its ridge on the tower's axis, hipped at the east end ----------------------------------
    sec = lambda v, zr: [(*L(-4.6, v), PARAPET - .15), (*L(4.6, v), PARAPET - .15), (*L(0, v), zr)]
    solid(m, [sec(-5.8, RIDGE), sec(-27.0, RIDGE), sec(-29.6, PARAPET - .05)], SLATE)

    # ---- the tower ----------------------------------------------------------------------------------------------------------
    lbox(-3.4, 3.4, -6.3, 0, foot(), GT + .55, ASHLAR)                            # the plinth (OSM's 2 and 3)
    lbox(-TU, TU, V1, V0, foot(), CRENEL, RAG)
    for z, h, proud in ((GT + 8.8, .28, .12), (GT + 13.75, .28, .12), (GT + 17.1, .36, .2)):     # string courses
        lbox(-TU - proud, TU + proud, V1 - proud, V0 + proud, z, z + h, ASHLAR)
    # the battlements: a block at each corner (not the turret's), two merlons between on each face
    for cu, cv in ((-1, 1), (1, 1), (-1, -1)):
        u = cu * (TU + .06)
        v = V0 + .06 if cv > 0 else V1 - .06
        lbox(min(u, u - cu * 1.01), max(u, u - cu * 1.01), min(v, v - cv * 1.01), max(v, v - cv * 1.01), CRENEL - .12, MERLON, RAG)
    for side in "WENS":
        c, d, nn, half = lface(side)
        step = (2 * half - 1.9 - 1.7) / 3
        for sgn in (-1, 1):
            t = sgn * (half - .95 - step - .425)
            onface(c, d, nn, rect(t - .425, t + .425, CRENEL - .12, MERLON), -.45, .06, RAG)
        # the belfry: paired louvred lights in a square hood
        onface(c, d, nn, rect(-.95, .95, GT + 14.2, GT + 16.7), -.05, .07, ASHLAR)
        for t in (-.36, .36):
            onface(c, d, nn, arch(t - .26, t + .26, GT + 14.45, GT + 15.9, GT + 16.35, 3), -.05, .1, LOUVRE)
    # the diagonal buttresses at the west corners, in three set-back stages
    for cu in (-1, 1):
        corner = L(cu * TU, V0)
        diag = L(cu * (TU + .7071), V0 + .7071)
        dx, dy = diag[0] - corner[0], diag[1] - corner[1]
        ang = math.atan2(dy, dx)
        for z1, reach, half in ((GT + 4.8, 1.15, .5), (GT + 9.2, .8, .42), (GT + 13.5, .45, .34)):   # to the belfry string
            back = .5 + .05 * reach        # inside the tower, each stage's end in its own plane
            mid = (reach - back) / 2
            c = (corner[0] + dx * mid, corner[1] + dy * mid)
            cs, sn = math.cos(ang), math.sin(ang)
            along = (reach + back) / 2
            prism(m, [(c[0] + a * cs - b * sn, c[1] + a * sn + b * cs) for a, b in ((-along, -half), (along, -half), (along, half),
                                                                                       (-along, half))], foot(), z1, ASHLAR)
    # the stair turret in the north-east corner, above the battlements with its own
    t0u, t1u, t0v, t1v = 1.45, TU + .26, V1 - .26, V1 + 1.52   # proud of the top string (.2)
    lbox(t0u, t1u, t0v, t1v, foot(), TURRET - .85, RAG)
    lbox(t0u - .1, t1u + .1, t0v - .1, t1v + .1, TURRET - 1.3, TURRET - 1.0, ASHLAR)
    for cu in (t0u - .04, t1u + .04 - .62):
        for cv in (t0v - .04, t1v + .04 - .62):
            lbox(cu, cu + .62, cv, cv + .62, TURRET - .97, TURRET, RAG)
    # the west front: the doorway under the deep Perpendicular window, the clock
    c, d, nn, _ = lface("W")
    onface(c, d, nn, arch(-1.05, 1.05, GT + .45, GT + 2.4, GT + 3.6), -.06, .05, ASHLAR)
    onface(c, d, nn, arch(-.8, .8, GT + .5, GT + 2.3, GT + 3.35), -.06, .09, DOOR)
    window(c, d, nn, 0, 2.5, GT + 4.3, GT + 6.6, GT + 8.0, 4)
    # the clocks (west and south) and the sundial under the south one; a small light on the north
    for side in "WS":
        c, d, nn, _ = lface(side)
        onface(c, d, nn, disc(0, GT + 11.0, 1.12), -.05, .06, ASHLAR)
        onface(c, d, nn, disc(0, GT + 11.0, .98), -.05, .09, DIAL)
        top = (c[0] + nn[0] * .11, c[1] + nn[1] * .11)
        rod(m, (*top, GT + 11.0), (top[0] + d[0] * .05, top[1] + d[1] * .05, GT + 11.62), .045, GILT)
        rod(m, (*top, GT + 11.0), (top[0] + d[0] * .48, top[1] + d[1] * .48, GT + 11.0), .045, GILT)
    c, d, nn, _ = lface("S")
    onface(c, d, nn, rect(-1.1, 1.1, GT + 6.55, GT + 8.5), -.05, .07, DIAL)
    face = (c[0] + nn[0] * .07, c[1] + nn[1] * .07)
    rod(m, (*face, GT + 8.3), (face[0] + nn[0] * .75, face[1] + nn[1] * .75, GT + 7.5), .035, GILT)          # the gnomon
    c, d, nn, _ = lface("N")
    window(c, d, nn, .4, .55, GT + 10.2, GT + 11.2, GT + 11.6, 1)
    return m


MODELS = {"st-mary-putney": st_mary_putney}
