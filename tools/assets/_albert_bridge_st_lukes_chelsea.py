"""St Luke's, Sydney Street, Chelsea (Historic England 1265622, grade I): James Savage, 1820-24, Bath stone Late Gothic.
The west tower on Sydney Street (+v here): clasping corner shafts with set-offs rising into four open-staged crocketed pinnacles,
a delicately embattled parapet, belfry and great west windows, clocks on all four faces, the tower arch under a crocketed gablet;
the open arcaded west porch either side of it; the seven-bay nave with its clerestory, balustraded parapet and pinnacles, flying
buttresses over the galleried aisles, octagonal turrets at the east corners and the low chancel under the great east window.
Proportions: the list entry ("flying buttresses above aisles, open arcaded west front and delicately embattled west tower with
pinnacles"), chelseaparish.org (nave 60 ft high, tower 142 ft), the EA LiDAR DSM (tower roof 43-44 m, clerestory ridge 29.4 m,
aisles 19.5-20 m, porch 14.9 m, chancel 13 m OD) and look-only Commons photographs (content/landmarks/SOURCES.md).
Built in a local frame squared to the OSM outline's long sides (u across, v along, +v the west front), then turned into the
survey frame.
From the DSM: the heights (tower roof, clerestory ridge, aisle, porch and chancel tops), the tower's and porch's depth and the
nave's width; estimated from the photographs: the bay rhythm, window sizes and string courses, the pinnacles' stages and spirelets
(their tip is the parish's 142 ft), the clock and the arcade spans.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import box, lathe, obox, pointed, prism, slab_x, slab_y, arcade
from urban import KitMesh

FINISH = {"stl-bath": "dccaa4", "stl-bath-shade": "c6b38c", "stl-shadow": "4d443b", "stl-clock": "4f8c9b"}
INSCRIPTIONS = {}
TOPS = {"st-lukes-chelsea": (50.98, "the tower's pinnacles: 142 ft (43.28 m) over the west door's ground, 7.7 m OD on the EA "
                                    "DTM (chelseaparish.org, history of St Luke's); the 1 m LiDAR DSM's 46.59 m max catches "
                                    "the pinnacles' lantern stages but misses their slender crocketed spirelets")}

STONE, SHADE, DARK, PANE = "stl-bath", "stl-bath-shade", "stl-shadow", "window-dark"
G = 7.7          # the west door's ground (DTM along Sydney Street front), the heights' datum
TOP = G + 142 * .3048


def window(m, axis, face, out, c, w, z0, z1, lights=2, transoms=1):
    """A pointed Perpendicular window on a wall square to axis ('u' side walls, 'v' end walls) at face, out the outward sign:
    the dark glass 0.04 m proud, stone mullions and transoms over it."""
    a, b = c - w / 2, c + w / 2
    rise = .8 * w
    zs = z1 - rise
    slab = slab_x if axis == "u" else slab_y
    for d, n0, n1, color in ((.12, -.04, .02, SHADE), (0, -.05, .04, PANE)):     # the stone surround, then the glass
        pts = [(a - d, z0 - d), (b + d, z0 - d), (b + d, zs)] + list(reversed(pointed(a - d, b + d, zs, z1 + d, 3))) + [(a - d, zs)]
        slab(m, pts, face + out * n0, face + out * n1, color)

    def bar(s0, s1, n0, n1, h0, h1):
        n0, n1 = sorted((face + out * n0, face + out * n1))
        if axis == "u":
            box(m, n0, n1, s0, s1, h0, h1, SHADE)
        else:
            box(m, s0, s1, n0, n1, h0, h1, SHADE)
    for i in range(1, lights):
        s = a + w * i / lights
        bar(s - .06, s + .06, -.02, .09, z0 + .03, zs + .3 * rise)
    for j in range(1, transoms + 1):
        zt = z0 + (zs - z0) * j / (transoms + 1)
        bar(a + .05, b - .05, -.03, .08, zt - .06, zt + .06)


def pinnacle(m, x, y, z0, half, shaft, spire):
    """A square pinnacle: its shaft from z0 and a capped pyramid spirelet over it."""
    box(m, x - half, x + half, y - half, y + half, z0, z0 + shaft, STONE)
    lathe(m, x, y, [(z0 + shaft - .03, half * 1.2 * math.sqrt(2)), (z0 + shaft + spire, .02)], STONE, 4)


def tower_pinnacle(m, x, y, z0):
    """A corner pinnacle of the tower: two open octagonal stages, each with its cornice, four spikes and a crocketed spirelet
    to the cited top."""
    stages = [(z0, 1.3, .95), (z0 + 1.6, 1.55, .78)]
    for zb, h, r in stages:
        lathe(m, x, y, [(zb, r), (zb + h, r)], STONE, 8)
        lathe(m, x, y, [(zb + h - .12, r + .12), (zb + h + .14, r + .12)], SHADE, 8)
        apo = r * math.cos(math.pi / 8)
        for k in range(4):
            a = k * math.pi / 2
            obox(m, x + (apo - .01) * math.cos(a), y + (apo - .01) * math.sin(a), .2, .04, zb + .25, zb + h - .25, a + math.pi / 2,
                 DARK)
    zt = z0 + 1.6 + 1.55 + .1
    for k in range(4):                                   # the spikes at the upper stage's diagonals
        a = math.pi / 4 + k * math.pi / 2
        lathe(m, x + .72 * math.cos(a), y + .72 * math.sin(a), [(zt - .1, .16), (zt + 1.1, .015)], STONE, 4)
    r0 = .62
    lathe(m, x, y, [(zt, r0), (TOP, .02)], STONE, 8)
    for k in range(8):                                   # crockets up the spirelet's arrises
        a = math.pi / 8 + k * math.tau / 8
        for t in (.2, .45, .68):
            t += .07 * (k % 2)                           # alternate arrises staggered, so no two crockets meet
            z = zt + (TOP - zt) * t
            r = r0 + (.02 - r0) * t
            obox(m, x + (r + .02) * math.cos(a), y + (r + .02) * math.sin(a), .09, .07, z - .08, z + .1, a, STONE)


def st_lukes(p):
    out = [tuple(q) for q in p["outline"]]
    # the nave's rectangle: corners 0, 1, 2 and 9 of the OSM outline (3-8 are the chancel and its vestry)
    c0, c1, c2, c9 = out[0], out[1], out[2], out[9]
    cx, cy = (c0[0] + c1[0] + c2[0] + c9[0]) / 4, (c0[1] + c1[1] + c2[1] + c9[1]) / 4
    th = (math.atan2(c2[0] - c1[0], c1[1] - c2[1]) + math.atan2(c9[0] - c0[0], c0[1] - c9[1])) / 2
    cs, sn = math.cos(th), math.sin(th)
    local = lambda q: ((q[0] - cx) * cs + (q[1] - cy) * sn, -(q[0] - cx) * sn + (q[1] - cy) * cs)
    lc = [local(q) for q in (c0, c1, c2, c9)]
    W = sum(abs(u) for u, _ in lc) / 4
    Vf, Vb = (lc[0][1] + lc[1][1]) / 2, (lc[2][1] + lc[3][1]) / 2
    base = p["ground_min"] - .17
    PL = 8.1
    m = KitMesh()

    prism(m, [local(q) for q in out], base, PL, SHADE)   # the plinth on the exact outline, the crypt's wall on the low west side

    # ---- nave, aisles, roof -------------------------------------------------------------------------------------------------
    NV = 6.3                                             # the clerestory's half width
    box(m, -NV, NV, Vb + .15, Vf - 5.55, 8.0, 27.3, STONE)
    box(m, -NV - .12, NV + .12, Vb + .03, Vf - 5.43, 27.15, 28.05, STONE)      # the balustraded parapet
    box(m, -NV - .2, NV + .2, Vb - .05, Vf - 5.35, 27.95, 28.2, SHADE)        # its coping
    slab_y(m, [(-6.2, 28.1), (6.2, 28.1), (0, 29.4)], Vb + .4, Vf - 6.5, "lead-dark")
    AW = W - .35                                         # the aisles' outer walls
    for s in (-1, 1):
        lo, hi = sorted((s * 6.0, s * AW))
        box(m, lo, hi, Vb + .2, Vf - 5.45, 7.97, 19.3, STONE)
        lo, hi = sorted((s * 6.1, s * (AW + .12)))
        box(m, lo, hi, Vb + .08, Vf - 5.33, 19.15, 20.2, SHADE)              # the aisle parapet
        for v in (Vb + .5, Vf - 5.75):                                        # corner pinnacles
            pinnacle(m, s * (AW - .2), v, 20.1, .26, 1.4, 1.5)

    # seven bays between the east end and the tower, buttresses and flying buttresses at each bay line
    k0, k7 = Vb + 1.6, Vf - 11.0
    bay = (k7 - k0) / 7
    lines = [k0 + k * bay for k in range(8)]
    for s in (-1, 1):
        for v in lines:
            lo, hi = sorted((s * (AW - .1), s * (W + .35)))
            box(m, lo, hi, v - .45, v + .45, base - .05, 15.4, STONE)
            lo, hi = sorted((s * (AW - .1), s * (W + .1)))
            box(m, lo, hi, v - .42, v + .42, 15.2, 20.7, STONE)
            pinnacle(m, s * (W - .12), v, 20.6, .28, 1.5, 1.6)
            lo, hi = sorted((s * 6.2, s * 6.65))
            box(m, lo, hi, v - .3, v + .3, 19.9, 28.15, STONE)               # the clerestory's buttress
            pinnacle(m, s * 6.45, v, 28.1, .22, 1.3, 1.4)
            under = [(6.2 + (W - .05 - 6.2) * t, 25.0 + (20.4 - 25.0) * t + .5 * math.sin(math.pi * t)) for t in
                     (.8, .6, .4, .2)]
            fly = [(6.1, 26.7), (W - .05, 21.0), (W - .05, 20.4)] + under + [(6.1, 25.0)]
            slab_y(m, [(s * x, z) for x, z in fly], v - .22, v + .22, STONE)
        for a, b in zip(lines, lines[1:]):
            c = (a + b) / 2
            window(m, "u", s * AW, s, c, 2.5, 11.9, 18.3)
            window(m, "u", s * NV, s, c, 2.7, 20.8, 26.0, lights=3)

    # ---- east end: the great east window, corner turrets, the chancel ---------------------------------------------------------
    window(m, "v", Vb + .15, -1, 0, 6.0, 14.2, 26.4, lights=4, transoms=2)
    for s in (-1, 1):
        window(m, "v", Vb + .2, -1, s * 8.35, 1.8, 12.8, 18.2)
        x, y = s * NV, Vb + .3
        lathe(m, x, y, [(base - .05, .95), (31.8, .95)], STONE, 8)
        for z in (20.0, 28.0):
            lathe(m, x, y, [(z, 1.07), (z + .3, 1.07)], SHADE, 8)
        lathe(m, x, y, [(31.7, 1.08), (32.0, 1.08)], SHADE, 8)
        lathe(m, x, y, [(31.95, .8), (34.3, .03)], STONE, 8)
    ch = [local(q) for q in out[3:9]]                    # the chancel (3-6) and its vestry (6-8)
    main = [(ch[0][0] + .15, Vb + .4), (ch[0][0] + .15, ch[1][1] + .15), (ch[2][0] - .15, ch[2][1] + .15), (ch[3][0] - .15, Vb + .4)]
    prism(m, main, 7.82, 12.7, STONE)
    box(m, main[0][0] - .1, main[3][0] + .1, main[1][1] - .1, Vb + .3, 12.6, 13.4, SHADE)
    window(m, "v", main[1][1], -1, (main[0][0] + main[3][0]) / 2, 3.0, 9.0, 12.3, lights=3)
    box(m, ch[3][0] - .3, ch[4][0] - .15, ch[4][1] + .15, Vb + .4, 7.79, 12.2, STONE)              # the vestry
    box(m, ch[3][0] - .35, ch[4][0] - .05, ch[4][1] + .05, Vb + .35, 12.1, 12.5, SHADE)

    # ---- the west porch -----------------------------------------------------------------------------------------------------
    PT = G + 6.5
    for s in (-1, 1):
        arches = [(5.35, 7.15), (7.45, 9.25)]            # two arches on each wing's front, each under a gablet
        sec = arcade(4.8, AW - .05, 7.88, PT, [(a, b, G + 3.6, G + 5.4) for a, b in arches], 3)
        slab_y(m, [(s * x, z) for x, z in sec], Vf - .7, Vf - .1, STONE)
        for a, b in arches:
            slab_y(m, [(s * (a - .12), G + 5.3), (s * (b + .12), G + 5.3), (s * (a + b) / 2, G + 8.0)], Vf - .25, Vf + .12, SHADE)
        sec = arcade(Vf - 5.6, Vf - .15, 7.85, PT, [(Vf - 4.6, Vf - 1.2, G + 3.6, G + 5.4)], 3)
        lo2, hi2 = sorted((s * (AW - .6), s * (AW + .04)))
        slab_x(m, sec, lo2, hi2, STONE)
        lo, hi = sorted((s * 4.52, s * (AW + .07)))
        box(m, lo, hi, Vf - 5.63, Vf - .12, PT - .1, PT + .25, STONE)                   # the porch's vault and roof
        lo, hi = sorted((s * 4.48, s * (AW + .1)))
        box(m, lo, hi, Vf - 5.58, Vf, PT + .2, G + 7.4, SHADE)                          # its pierced parapet
        lo, hi = sorted((s * 4.65, s * (AW - .7)))
        box(m, lo, hi, Vf - 5.5, Vf - 5.3, 8.02, PT - .2, DARK)                         # the shade inside
        for u, v in ((AW - .15, Vf - .15), (AW - .15, Vf - 5.45), (5.35, Vf - .15)):
            pinnacle(m, s * u, v, G + 7.3, .24, 1.4, 1.7)

    # ---- the tower ----------------------------------------------------------------------------------------------------------
    TB, TF = Vf - 8.6, Vf - .05                          # its back and front, the corner shafts' outer faces
    box(m, -4.6, 4.6, TB + .3, TF - .3, 7.94, 42.0, STONE)
    shafts = [(sx * 4.15, sy) for sx in (-1, 1) for sy in (TF - .85, TB + .85)]
    for x, y in shafts:
        box(m, x - .85, x + .85, y - .85, y + .85, 7.91, 43.7, STONE)
        for z in [G + 3.6 + 3.3 * i for i in range(10)]:
            box(m, x - .93, x + .93, y - .93, y + .93, z, z + .22, SHADE)
    for z in (G + 19.6, G + 24.9, G + 32.9):            # string courses
        box(m, -4.68, 4.68, TB + .22, TF - .22, z, z + .28, SHADE)
    box(m, -4.72, 4.72, TB + .18, TF - .18, 41.85, 43.4, SHADE)          # the embattled parapet
    for i in range(5):
        u = -3.3 + 6.6 * (i + .5) / 5
        box(m, u - .3, u + .3, TF - .5, TF - .15, 43.35, 44.1, SHADE)
        box(m, u - .3, u + .3, TB + .15, TB + .5, 43.35, 44.1, SHADE)
    for i in range(4):
        v = TB + 1.7 + (TF - TB - 3.4) * (i + .5) / 4
        for s in (-1, 1):
            lo, hi = sorted((s * 4.4, s * 4.75))
            box(m, lo, hi, v - .3, v + .3, 43.35, 44.1, SHADE)
    for x, y in ((0, TF - .4), (0, TB + .4), (-4.4, (TF + TB) / 2), (4.4, (TF + TB) / 2)):
        pinnacle(m, x, y, 43.3, .2, 1.4, 1.3)
    for x, y in shafts:
        tower_pinnacle(m, x, y, 43.6)
    front, back = TF - .3, TB + .3
    # the tower arch under its crocketed gablet, the great west window, belfry windows and clocks
    window(m, "v", front, 1, 0, 3.6, PL - .05, G + 6.6, lights=1, transoms=0)
    slab_y(m, [(-2.4, G + 6.4), (2.4, G + 6.4), (0, G + 9.8)], front - .25, front + .15, SHADE)
    pinnacle(m, 0, front - .05, G + 9.4, .18, .6, 1.0)
    window(m, "v", front, 1, 0, 3.6, G + 10.1, G + 19.1, lights=3, transoms=2)
    for s in (-1, 1):
        window(m, "u", s * 4.6, s, Vf - 4.0, 1.6, G + 9.6, G + 17.0, lights=2)
    for face, out in ((front, 1), (back, -1)):
        window(m, "v", face, out, 0, 2.6, G + 25.5, G + 32.3, lights=2)
    for s in (-1, 1):
        window(m, "u", s * 4.6, s, (TF + TB) / 2, 2.6, G + 25.5, G + 32.3, lights=2)
    zc = G + 22.3
    m.beam((0, front - .1, zc), (0, front + .08, zc), 1.3, SHADE, 4)
    m.beam((0, front - .08, zc), (0, front + .15, zc), .9, "stl-clock", 12)
    m.beam((0, back + .1, zc), (0, back - .08, zc), 1.3, SHADE, 4)
    m.beam((0, back + .08, zc), (0, back - .15, zc), .9, "stl-clock", 12)
    for s in (-1, 1):
        y = (TF + TB) / 2
        m.beam((s * 4.5, y, zc), (s * 4.68, y, zc), 1.3, SHADE, 4)
        m.beam((s * 4.52, y, zc), (s * 4.75, y, zc), .9, "stl-clock", 12)

    m.verts = [(cx + u * cs - v * sn, cy + u * sn + v * cs, z) for u, v, z in m.verts]
    return m


MODELS = {"st-lukes-chelsea": st_lukes}
