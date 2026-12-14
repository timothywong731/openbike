"""The Campanile, Royal Botanic Gardens Kew (Historic England 1251642, II; Decimus Burton, built by Grissell 1847): the Palm
House boilers' chimney and water tower, seen over the Kew Road wall. A square, slightly tapering stock-brick shaft, each face
three tall recessed panels between pilasters under red round-arched heads; a red corbel table and coping; an open octagonal
belfry (the list entry's "octagonal upper stage") with a round-arched opening in red on each face, its own corbel band and
cornice; a low copper roof with a small lantern and knob.

Survey (richmond_survey.json, OSM 118583562 and EA LiDAR): ground 6.85, ground_min 6.67, eaves 33.98 (the belfry cornice),
top 35.79 (the knob). Stage heights read from look-only photographs (Wikimedia Commons "Kew Campanile 2025-07-30.jpg",
CC BY 4.0, and "Kew Gardens campanile in afternoon.jpg", CC BY-SA 3.0), scaled to the survey's ground and top.
"""
import math

from city_landmarks import arcade, lathe, pointed, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {
    "kew-camp-stock": "e2bf6c",        # yellow stock brick (art bible stock #eabe5e, a touch paler and greyer, as Kew's)
    "kew-camp-stock-shade": "d6b466",  # the same in the panels' recess (cavity 0.88)
    "kew-camp-red": "c8643c",          # red brick dressings (art bible red brick #cd673d)
    "kew-camp-void": "2f2b2d",         # the belfry's open interior, window slits
    "kew-camp-copper": "79a290",       # verdigris roof
}

REC = .14                     # the panels' recess behind the pilasters
Z0, Z1, KT = 7.7, 27.7, .95   # the shaft's taper: full outline at Z0, 95% at Z1
CORNER, PIL = .42, .26        # corner pier and intermediate pilaster widths on a face
APEX = 26.2                   # the panels' arch apex
OCT = 1.70                    # belfry wall apothem (outer face)
OCT_IN = 1.45                 # its inner face
TAN8 = math.tan(math.pi / 8)


def k(z):
    return 1 + (KT - 1) * min(1.0, max(0.0, (z - Z0) / (Z1 - Z0)))


def octagon(m, levels, color):
    """lathe() with (z, apothem) levels: flats square to the frame's axes."""
    lathe(m, 0, 0, [(z, a / math.cos(math.pi / 8)) for z, a in levels], color)


def kew_campanile(p):
    m = KitMesh()
    out = p["outline"]
    cx, cy = sum(x for x, _ in out) / len(out), sum(y for _, y in out) / len(out)
    ang = math.atan2(out[1][1] - out[0][1], out[1][0] - out[0][0])
    ca, sa = math.cos(ang), math.sin(ang)
    us = [(x - cx) * ca + (y - cy) * sa for x, y in out]
    vs = [-(x - cx) * sa + (y - cy) * ca for x, y in out]
    hu, hv = (max(us) - min(us)) / 2, (max(vs) - min(vs)) / 2

    def ring(pts, z):
        return [(k(z) * x, k(z) * y, z) for x, y in pts]

    def shaft(pts, z0, z1, color):   # a vertical piece that tapers with the shaft
        solid(m, [ring(pts, z0), ring(pts, z1)], color)

    def rect(a, b):
        return [(-a, -b), (a, -b), (a, b), (-a, b)]

    # each face: outward normal n, along t, its depth H and half width W
    faces = [((1, 0), (0, 1), hu, hv), ((0, 1), (-1, 0), hv, hu), ((-1, 0), (0, -1), hu, hv), ((0, -1), (1, 0), hv, hu)]

    def on_face(f, section, d0, d1, color):
        """A section in (s across the face, z) run from depth d0 to d1, tapering with the shaft."""
        (nx, ny), (tx, ty), _, _ = f
        solid(m, [[(k(z) * (d * nx + s * tx), k(z) * (d * ny + s * ty), z) for s, z in section] for d in (d0, d1)], color)

    # plinth: down past the lowest ground, a chamfered coping tucked under the shaft
    g = p["ground_min"] - .3
    solid(m, [[(x, y, z) for x, y in rect(hu + a, hv + a)] for z, a in ((g, .06), (7.75, .06), (7.9, -.06))], "kew-camp-stock")

    # shaft: recessed core, corner piers, pilasters
    shaft(rect(hu - REC, hv - REC), Z0 - .08, Z1 + .08, "kew-camp-stock-shade")   # hidden caps staggered: no coplanar pairs
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1, y0, y1 = sx * (hu - CORNER), sx * hu, sy * (hv - CORNER), sy * hv
            shaft([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], Z0, Z1 + .04, "kew-camp-stock")
    for f in faces:
        (nx, ny), (tx, ty), H, W = f
        panel = (2 * W - 2 * CORNER - 2 * PIL) / 3
        r = panel / 2
        edges = []
        s = -W + CORNER
        for i in range(3):
            edges.append((s, s + panel))
            s += panel + PIL
            if i < 2:
                a, b, d0 = s - PIL, s, H - REC - .05
                shaft([(d * nx + q * tx, d * ny + q * ty) for d, q in ((d0, a), (H, a), (H, b), (d0, b))], Z0 + .03, Z1 + .02, "kew-camp-stock")
        for a, b in edges:
            zs = APEX - r
            # the wall over the panel's round head, just behind the pilasters' face
            c, ro, ri = (a + b) / 2, r + .12, r - .1   # the arch's legs overhang the recess, as the bold red heads do
            rs = ri + .02
            on_face(f, [(a - .01, zs)] + pointed(c - rs, c + rs, zs, zs + rs, 4) + [(b + .01, zs), (b + .01, Z1), (a - .01, Z1)],
                    H - REC - .03, H - .015, "kew-camp-stock")
            arch = [(c + ro * math.cos(math.pi * i / 8), zs + ro * math.sin(math.pi * i / 8)) for i in range(9)]
            arch += [(c + ri * math.cos(math.pi * i / 8), zs + ri * math.sin(math.pi * i / 8)) for i in range(8, -1, -1)]
            on_face(f, arch, H - .03, H + .03, "kew-camp-red")
        # window slits: one high in the middle panel of every face, one low on the two long sides' faces
        for w0, w1 in ((20.8, 22.0),) + (((8.9, 9.9),) if ny == 0 else ()):
            slit = [(-.17, w0), (.17, w0), (.17, w1 - .17)] + pointed(-.17, .17, w1 - .17, w1, 3)[::-1] + [(-.17, w1 - .17)]
            on_face(f, slit, H - REC - .02, H - REC + .03, "kew-camp-void")

    # corbel table, frieze and coping at the shaft's head
    tu, tv = KT * hu, KT * hv
    for f in faces:
        (nx, ny), (tx, ty), H, W = f
        n = 9
        for i in range(n):
            q = KT * (-W + .25 + (2 * W - .5) * i / (n - 1))
            d = KT * H
            pts = [(dd * nx + qq * tx, dd * ny + qq * ty) for dd, qq in ((d - .1, q - .11), (d + .15, q - .11), (d + .15, q + .11), (d - .1, q + .11))]
            solid(m, [[(x, y, z) for x, y in pts] for z in (Z1 - .45, Z1 + .05)], "kew-camp-red")
    solid(m, [[(x, y, z) for x, y in rect(tu + .18, tv + .18)] for z in (Z1 - .05, Z1 + .72)], "kew-camp-red")
    solid(m, [[(x, y, z) for x, y in rect(tu + a, tv + a)] for z, a in ((Z1 + .7, .17), (Z1 + .88, .34), (Z1 + 1.1, .34))], "stone-dark")

    # belfry: base course, the void inside, eight walls each with a round-arched opening under a red arch
    octagon(m, [(28.75, 1.77), (29.4, 1.77)], "kew-camp-stock")
    octagon(m, [(29.3, 1.50), (33.25, 1.50)], "kew-camp-void")
    hw = OCT * TAN8 * .995                 # a 7 mm slot at each corner keeps the walls' mitred ends apart
    zs, ra = 32.2, .40
    for i in range(8):
        t = i * math.pi / 4
        nx, ny, tx, ty = math.cos(t), math.sin(t), -math.sin(t), math.cos(t)

        def wall(section, d0, d1, color):
            solid(m, [[(d * nx + s * d / OCT * tx, d * ny + s * d / OCT * ty, z) for s, z in section] for d in (d0, d1)], color)

        wall(arcade(-hw, hw, 29.35, 33.2, [(-ra, ra, zs, zs + ra)], 4), OCT_IN, OCT, "kew-camp-stock")
        ro, ri = .56, ra + .01
        arch = [(ro * math.cos(math.pi * j / 8), zs + ro * math.sin(math.pi * j / 8)) for j in range(9)]
        arch += [(ri * math.cos(math.pi * j / 8), zs + ri * math.sin(math.pi * j / 8)) for j in range(8, -1, -1)]
        wall(arch, OCT - .02, OCT + .04, "kew-camp-red")
        for q in (-.44, 0, .44):
            wall([(q - .06, 32.92), (q + .06, 32.92), (q + .06, 33.17), (q - .06, 33.17)], 1.63, 1.77, "kew-camp-red")
    octagon(m, [(33.15, 1.80), (33.6, 1.80)], "kew-camp-red")
    octagon(m, [(33.58, 1.78), (33.75, 2.03), (33.95, 2.03)], "stone-dark")

    # low copper roof, lantern, knob
    octagon(m, [(33.93, 1.98), (34.85, .4)], "kew-camp-copper")
    octagon(m, [(34.75, .3), (35.25, .3)], "lead")
    octagon(m, [(35.23, .38), (35.33, .38), (35.6, .12)], "kew-camp-copper")
    octagon(m, [(35.57, .13), (35.68, .13), (35.79, .04)], "lead")

    m.verts = [(cx + x * ca - y * sa, cy + x * sa + y * ca, z) for x, y, z in m.verts]
    return m


MODELS = {"kew-campanile": kew_campanile}
