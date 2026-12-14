"""Harrods, Brompton Road (Historic England 1294346, II*): C.W. Stephens 1894-1905, Doulton terracotta over the whole block.

The list entry's Brompton Road elevation, bayed 2:4:3:3:3:4:2 with the nine-bay centre projecting: two lower storeys of display
windows, three-storey giant pilasters over them, a cornice and balustrade, then the copper fish-scale mansard attics (octagonal
cupolas at the corners) and, over the centre, the attic storey, the pediment over the three-bay arcade (its tympanum is the
Britannia relief) and the octagonal ribbed dome with its pedimented dormers, oculi and cupola. Hans Road, Hans Crescent and Basil
Street: banded walls between pilasters, grouped triple windows on bracketed sills, arched triple lights in the top storey. No lettering.

Look from Wikimedia Commons photographs (look-only, never traced): "London, Harrods -- 2016 -- 4605.jpg" (the Hans Crescent
corner: saturated orange-brown faience, verdigris only on the fish-scale mansards, terracotta cupolas and dome, grouped triple
windows, arched triple lights under the cornice), "Harrods (2965297958).jpg" (the dome: terracotta tiles and ribs, shell-pedimented
dormers, oculi; the low triangular pediment over the arcade) and "Harrods, London SW1 - geograph.org.uk - 1102343.jpg" (the
Brompton Road front at night: the bay rhythm, the canopies, the dome's outline).

Placed from the survey (OSM way 25739565, EA LiDAR 1 m): the front is OSM's Brompton Road edge (y 64-65 in the frame); the DSM's
dome (54.2 m OD) stands 9.6 m behind it at x -2.5, the bay grid is 5.6 m from there (23 bays from x -72.5 to 56.3: the list entry's
21 and two more at the Hans Road corner, where the DSM's west cupola rises to 44 m). Front cornice at the DSM's 29-30 m, the centre's
attic at 34-35 m, the pediment at 38-39 m, the roof behind at 33-36 m and the later roof storeys inside the block at 38 and 44 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, prism, rod, solid
from urban import KitMesh

FINISH = {
    "hr-terra": "b87452", "hr-terra-lit": "cf8d68", "hr-terra-deep": "8f5a42",   # orange-brown Doulton faience (photos)
    "hr-copper": "6e9f8b",                                                      # verdigris: the fish-scale mansards only
    "hr-awning": "2c4637", "hr-glass": "3f4f58", "hr-roof": "8b7f81",
}
GLASS = {"harrods"}
INSCRIPTIONS = {"harrods": []}
# 19000: a 145 x 150 m block, 350 m of side elevations in grouped triple windows and the 130 m Brompton Road front, all at hero-landmark
# facet size (the route rides the whole front at 8 m)
BUDGET = {"harrods": 19000}

FRONT = [(-74.665, 64.126), (-9.32, 65.082), (14.703, 65.19), (58.225, 64.161)]   # OSM's Brompton Road edge, west to east
BAY, X0, NBAYS = 5.6, -72.5, 23
CENTRE = range(8, 17)              # the projecting nine bays (x -27.7 to 22.7)
ARCADE = range(11, 14)             # the three under the pediment
PROJ = .8                          # the centre's projection
DOME = (-2.5, 55.5)                # the DSM's dome


def bx(i):
    return X0 + BAY * i


def front_at(x):
    """The front's point and unit tangent (west to east) at x."""
    for (ax, ay), (bx_, by) in zip(FRONT, FRONT[1:]):
        if x <= bx_ or (bx_, by) == FRONT[-1]:
            t = (x - ax) / (bx_ - ax)
            d = math.hypot(bx_ - ax, by - ay)
            return (x, ay + (by - ay) * t), ((bx_ - ax) / d, (by - ay) / d)


def place(o, t, u, v):
    """Frame point: u along t, v out (left of t)."""
    return (o[0] + t[0] * u - t[1] * v, o[1] + t[1] * u + t[0] * v)


def panel(m, o, t, section, v0, v1, color, sheen=False):
    """A section in (u, z) at frame (o, t), run out from v0 to v1."""
    solid(m, [[(*place(o, t, u, v), z) for u, z in section] for v in (v0, v1)], color, sheen)


def fbox(m, o, t, u0, u1, z0, z1, v0, v1, color, sheen=False):
    panel(m, o, t, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], v0, v1, color, sheen)


def arch(u0, u1, z0, zs, n=4):
    """A round-headed opening's outline in (u, z): sill z0, springing zs."""
    r, c = (u1 - u0) / 2, (u0 + u1) / 2
    return [(u0, z0), (u1, z0), (u1, zs)] + [(c + r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n))
                                             for k in range(1, n)] + [(u0, zs)]


def segment(u0, u1, z0, rise, n=6, lift=0.0):
    """A segmental pediment's outline (u, z): base z0, crown rise over it, its arc lifted by lift."""
    half = (u1 - u0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    c = (u0 + u1) / 2
    a = math.asin(half / r)
    return [(c + (r + lift) * math.sin(-a + 2 * a * k / n), z0 - (r - rise) + (r + lift) * math.cos(-a + 2 * a * k / n))
            for k in range(n + 1)]


def band(x0, x1, v0, v1):
    """The front's plan between x0 and x1, from v0 to v1 out of it."""
    xs = [x0] + [p[0] for p in FRONT if x0 < p[0] < x1] + [x1]
    out, back = [], []
    for x in xs:
        o, t = front_at(x)
        out.append(place(o, t, 0, v1))
        back.append(place(o, t, 0, v0))
    return out + back[::-1]


def offset(pts, d):
    """A counter-clockwise polygon moved d out (negative: in), mitred."""
    n = len(pts)
    out = []
    for i in range(n):
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        normals = []
        for (x1, y1), (x2, y2) in ((a, p), (p, b)):
            length = math.hypot(x2 - x1, y2 - y1)
            normals.append(((y2 - y1) / length, -(x2 - x1) / length))
        nx, ny = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        k = nx * normals[0][0] + ny * normals[0][1]
        out.append((p[0] + nx * d / k, p[1] + ny * d / k))
    return out


def cupola(m, x, y, z0, r, drum, cap):
    """An octagonal terracotta cupola: drum with arched openings, a cap drawn up to a point, a pointed finial."""
    lathe(m, x, y, [(z0, r * 1.12), (z0 + .5, r * 1.12)], "hr-terra-lit", 8)
    lathe(m, x, y, [(z0 + .45, r), (z0 + drum, r)], "hr-terra", 8)
    a = r * math.cos(math.pi / 8)
    for k in range(4):
        ang = k * math.pi / 2
        t = (math.sin(ang), -math.cos(ang))
        o = (x + a * math.cos(ang), y + a * math.sin(ang))
        panel(m, o, t, arch(-r * .25, r * .25, z0 + drum * .3, z0 + drum * .72, 3), -.1, .06, "hr-glass", True)
    z1 = z0 + drum
    lathe(m, x, y, [(z1 - .05, r * 1.15), (z1 + .35, r * 1.15)], "hr-terra-lit", 8)
    lathe(m, x, y, [(z1 + .3, r), (z1 + cap * .35, r * .9), (z1 + cap * .7, r * .45), (z1 + cap, r * .1)], "hr-terra-deep", 8)
    m.beam((x, y, z1 + cap - .1), (x, y, z1 + cap + max(.6, r * .5)), max(.05, r * .045), "gilt", 4, tip=.008)


def harrods(p):
    m = KitMesh()
    outline = [tuple(q) for q in p["outline"]]
    g, base = p["ground"], p["ground_min"] - .3

    # ---- the block: the whole outline to the cornice, string courses and cornice all round --------------------------------------
    prism(m, outline, base, 30.0, "hr-terra")
    prism(m, offset(outline, .3), 17.8, 18.5, "hr-terra-lit")                                # over the two display storeys
    for z in (13.45, 21.6, 24.6):                                                            # the banding between the storeys
        prism(m, offset(outline, .12), z, z + .22, "hr-terra-lit")
    prism(m, offset(outline, .2), 27.9, 28.55, "hr-terra-deep")                              # frieze
    solid(m, [[(*q, z) for q in offset(outline, d)] for z, d in ((28.5, .25), (28.95, .75), (29.35, .75))], "hr-terra-lit")
    prism(m, offset(outline, .1), 29.3, 30.3, "hr-terra-lit")                                 # balustrade
    # the top storey behind the balustrade (a mansard, grey; copper at the corners below), the roof plant and later roof storeys
    roof = [(66.0, -50.7), (69.9, -42.4), (57.8, 64.2), (-73.5, 64.1), (-60.5, -18.3), (-51.1, -47.7), (-41.5, -60.6),
            (-13.9, -82.8), (37.2, -63.1)]   # the outline less its chamfers, so it offsets cleanly
    solid(m, [[(*q, z) for q in offset(roof, d)] for z, d in ((30.2, -1.6), (33.6, -3.4), (33.9, -3.4))], "hr-roof")
    prism(m, offset(roof, -9.0), 33.8, 35.4, "hr-roof")
    prism(m, [(-22, -50), (44, -50), (44, 6), (-22, 6)], 35.3, 38.6, "hr-roof")
    prism(m, [(-3, -48), (24, -48), (24, -31), (-3, -31)], 38.5, 44.3, "hr-roof")

    # ---- Brompton Road: the centre projects, rising to its attic storey ---------------------------------------------------------
    c0, c1 = bx(CENTRE[0]), bx(CENTRE[-1] + 1)
    prism(m, band(c0, c1, -7.0, PROJ), base + .1, 34.0, "hr-terra")
    prism(m, band(c0 - .4, c1 + .4, PROJ - 1.0, PROJ + .42), 17.9, 18.6, "hr-terra-lit")
    prism(m, band(c0 - .3, c1 + .3, PROJ - 1.0, PROJ + .25), 28.0, 28.65, "hr-terra-deep")
    prism(m, band(c0 - .8, c1 + .8, PROJ - 1.0, PROJ + .8), 28.6, 29.45, "hr-terra-lit")
    prism(m, band(c0 - .2, c1 + .2, PROJ - 1.0, PROJ + .15), 29.4, 30.4, "hr-terra-lit")
    prism(m, band(c0 - .7, c1 + .7, -7.6, PROJ + .7), 33.9, 34.6, "hr-terra-lit")
    prism(m, band(c0 - .15, c1 + .15, -7.0, PROJ + .1), 34.55, 35.4, "hr-terra-lit")

    for i in range(NBAYS):
        u_mid = bx(i) + BAY / 2
        o, t = front_at(u_mid)
        v = PROJ if i in CENTRE else 0.0
        half = BAY / 2
        # piers between the display windows, the windows, the dark green canopies over the ground floor
        edge = i == NBAYS - 1 or i + 1 == CENTRE[0] or i == CENTRE[-1]   # the bay before the front steps in or out
        for u in (-half, half) if edge else (-half,):
            fbox(m, o, t, u - .28, u + .28, base + .3, 17.85, v - .3, v + .22, "hr-terra-lit")
        fbox(m, o, t, -half + .75, half - .75, g + .55, g + 4.0, v - .2, v + .05, "hr-glass", True)
        panel(m, o, t, [(-half + .6, g + 4.25), (half - .6, g + 4.25), (half - .6, g + 4.55), (-half + .6, g + 4.55)],
              v - .1, v + .25, "hr-terra-deep")
        solid(m, [[(*place(o, t, u, vv), z) for vv, z in ((v, g + 4.85), (v + 1.5, g + 4.1), (v + 1.5, g + 3.9), (v, g + 4.5))]
                  for u in (-half + .65, half - .65)], "hr-awning")
        panel(m, o, t, arch(-half + .95, half - .95, g + 5.3, g + 6.4, 6), v - .2, v + .05, "hr-glass", True)
        fbox(m, o, t, -.09, .09, g + 5.35, g + 7.6, v - .1, v + .1, "hr-terra-lit")     # the first floor's mullion
        # three storeys under the giant pilasters: triple sashes, or the arcade under the pediment
        if i in ARCADE:
            panel(m, o, t, arch(-half + 1.0, half - 1.0, 18.9, 25.6, 5), v - .3, v + .05, "hr-glass", True)
            panel(m, o, t, [(-half + .8, 18.6), (half - .8, 18.6), (half - .8, 19.2), (-half + .8, 19.2)], v - .1, v + .3,
                  "hr-terra-lit")   # balcony sill
        else:
            fbox(m, o, t, -half + .5, half - .5, 18.65, 27.2, v - .3, v + .02, "hr-terra-deep")   # the bay between the pilasters
            for z in (19.0, 21.95, 24.9):
                fbox(m, o, t, -half + .85, half - .85, z, z + 2.4, v - .2, v + .05, "hr-glass", True)
                for u in (-.65, .65):
                    fbox(m, o, t, u - .08, u + .08, z + .03, z + 2.5, v - .1, v + .1, "hr-terra-lit")
                fbox(m, o, t, -half + .75, half - .75, z - .25, z + .05, v - .1, v + .18, "hr-terra-lit")
        for u in (-half, half) if edge else (-half,):
            w = .45
            fbox(m, o, t, u - w, u + w, 18.5, 27.4, v - .3, v + .35, "hr-terra")                 # giant pilaster
            fbox(m, o, t, u - .62, u + .62, 27.35, 27.95, v - .3, v + .5, "hr-terra-lit")      # its capital
        if i in CENTRE:   # the attic storey's windows and pilaster strips and, on the wings, dormers in the mansard
            fbox(m, o, t, -half + 1.2, half - 1.2, 31.0, 33.2, v - .2, v + .05, "hr-glass", True)
            for u in (-half, half) if i == CENTRE[-1] else (-half,):
                fbox(m, o, t, u - .3, u + .3, 30.35, 33.95, v - .3, v + .2, "hr-terra-lit")
        elif not (i <= 3 or i >= 21):
            dz, dv = 30.05, -1.6 - .55     # on the mansard's slope (1.8 m in over 3.4 m)
            panel(m, o, t, [(-1.0, dz), (1.0, dz), (1.0, 32.6)] + segment(1.0, -1.0, 32.6, .55, 3)[1:-1] + [(-1.0, 32.6)],
                  dv - 1.2, dv + .5, "hr-terra")
            fbox(m, o, t, -.6, .6, dz + .5, 32.2, dv + .2, dv + .55, "hr-glass", True)

    # ---- Hans Road, Hans Crescent, Basil Street: pilasters, grouped triple windows on sills, arched triple lights at the top --------
    for a, b in zip(outline, outline[1:] + outline[:1]):
        length = math.dist(a, b)
        t = ((a[0] - b[0]) / length, (a[1] - b[1]) / length)          # reversed, so the frame's v points out of the block
        if length < 6.0 or ((a[1] + b[1]) / 2 > 60 and t[0] > .9):   # the chamfers and the front (built above)
            continue
        k = max(1, int((length - 2.0) // 6.6))
        w = (length - 2.0) / k
        for j in range(k):
            s = 1.0 + w * (j + .5)
            o = (a[0] + (b[0] - a[0]) * s / length, a[1] + (b[1] - a[1]) * s / length)
            for u in (-w / 2, w / 2) if j == k - 1 else (-w / 2,):
                fbox(m, o, t, u - .4, u + .4, 18.45, 27.5, -.3, .28, "hr-terra")
            fbox(m, o, t, -2.4, 2.4, g + .6, g + 4.0, -.2, .05, "hr-glass", True)
            for z0, z1, sill in ((14.5, 17.0, False), (19.1, 21.4, True), (22.0, 24.3, True)):
                fbox(m, o, t, -2.1, 2.1, z0, z1, -.2, .05, "hr-glass", True)
                if sill:   # the triple lights' mullions and bracketed sill (the first floor is one broad light)
                    for u in (-.7, .7):
                        fbox(m, o, t, u - .08, u + .08, z0 + .03, z1 + .1, -.1, .1, "hr-terra-lit")
                    fbox(m, o, t, -2.3, 2.3, z0 - .25, z0 + .05, -.1, .2, "hr-terra-lit")
            for c in (-1.45, 0.0, 1.45):
                panel(m, o, t, arch(c - .55, c + .55, 24.95, 26.6, 3), -.2, .05, "hr-glass", True)

    # ---- the pediment over the arcade, the corner turrets on the centre's balustrade -------------------------------------------
    a0, a1 = bx(ARCADE[0]), bx(ARCADE[-1] + 1)
    o, t = front_at((a0 + a1) / 2)
    hw = (a1 - a0) / 2 + .2
    panel(m, o, t, [(-hw, 35.3), (hw, 35.3), (0, 38.0)], PROJ - 1.5, PROJ + .2, "hr-terra-deep")   # the tympanum (Britannia's relief)
    panel(m, o, t, [(-hw - .5, 35.2), (0, 38.45), (hw + .5, 35.2), (hw - .3, 35.2), (0, 37.85), (-hw + .3, 35.2)], PROJ - 1.4,
          PROJ + .55, "hr-terra-lit")   # the raking cornice
    for x in (c0 + .2, c1 - .2):
        o, t = front_at(x)
        cx, cy = place(o, t, 0, PROJ - .6)
        cupola(m, cx, cy, 35.3, .7, 2.3, 2.0)

    # ---- the corner pavilions: copper mansards with segmental dormers, octagonal cupolas -----------------------------------------
    for (x0, x1), (cx, top) in (((-72.6, bx(4)), (bx(1), 42.6)), ((bx(21), 56.6), (bx(22), 39.0))):
        o0, t0 = front_at(x0)
        o1, t1 = front_at(x1)
        ring = lambda vf, vb: [place(o0, t0, 0, vf), place(o1, t1, 0, vf), place(o1, t1, 0, vb), place(o0, t0, 0, vb)]
        solid(m, [[(*q, z) for q in r] for z, r in ((30.15, ring(-.3, -12.0)), (34.6, [(q[0], q[1]) for q in
              [place(o0, t0, 1.6, -2.0), place(o1, t1, -1.6, -2.0), place(o1, t1, -1.6, -10.4), place(o0, t0, 1.6, -10.4)]]),
              (35.0, [place(o0, t0, 1.6, -2.0), place(o1, t1, -1.6, -2.0), place(o1, t1, -1.6, -10.4), place(o0, t0, 1.6, -10.4)]))],
              "hr-copper")
        for k in range(int((x1 - x0) // BAY)):
            o, t = front_at(x0 + BAY * (k + .5) + ((x1 - x0) % BAY) / 2)
            panel(m, o, t, [(-1.1, 30.05), (1.1, 30.05), (1.1, 33.2)] + segment(1.1, -1.1, 33.2, .6, 3)[1:-1] + [(-1.1, 33.2)],
                  -2.6, -.75, "hr-terra")
            fbox(m, o, t, -.65, .65, 30.8, 32.8, -1.0, -.7, "hr-glass", True)
        o, t = front_at(cx)
        px, py = place(o, t, 0, -6.0)
        drum = top - 35.0
        cupola(m, px, py, 34.9, 1.9 if top > 39 else 1.3, drum * .5, drum * .5)

    # ---- the dome: octagonal drum with arched lights, ribbed dome, cupola ------------------------------------------------------
    x, y = DOME
    lathe(m, x, y, [(33.5, 6.6), (36.0, 6.6)], "hr-terra", 8)
    lathe(m, x, y, [(35.9, 7.1), (36.5, 7.1)], "hr-terra-lit", 8)
    lathe(m, x, y, [(36.4, 6.0), (43.6, 6.0)], "hr-terra", 8)
    ap = 6.0 * math.cos(math.pi / 8)
    for k in range(8):
        ang = k * math.pi / 4
        t = (math.sin(ang), -math.cos(ang))
        o = (x + ap * math.cos(ang), y + ap * math.sin(ang))
        panel(m, o, t, arch(-.9, .9, 38.0, 41.6, 3), -.1, .08, "hr-glass", True)
        rod(m, (x + 6.05 * math.cos(ang + math.pi / 8), y + 6.05 * math.sin(ang + math.pi / 8), 36.45),
            (x + 6.05 * math.cos(ang + math.pi / 8), y + 6.05 * math.sin(ang + math.pi / 8), 43.55), .32, "hr-terra-lit")
    lathe(m, x, y, [(43.5, 6.6), (44.3, 6.6)], "hr-terra-lit", 8)
    prof = [(44.2, 6.2), (46.4, 5.8), (48.3, 4.7), (49.8, 3.1), (50.7, 1.7)]
    lathe(m, x, y, prof, "hr-terra-deep", 8)              # terracotta tiles (photo), not copper
    for k in range(8):                                   # terracotta ribs on the dome's angles
        ang = k * math.pi / 4 + math.pi / 8
        pts = [(x + (r + .12) * math.cos(ang), y + (r + .12) * math.sin(ang), z) for z, r in prof]
        for a, b in zip(pts, pts[1:]):
            rod(m, a, b, .22, "hr-terra-lit")
    for k in range(4):                                   # pedimented dormers on the dome's cardinal faces
        ang = k * math.pi / 2
        t = (math.sin(ang), -math.cos(ang))
        o = (x + 5.15 * math.cos(ang), y + 5.15 * math.sin(ang))
        panel(m, o, t, [(-.8, 44.25), (.8, 44.25), (.8, 46.2)] + segment(.8, -.8, 46.2, .45, 3)[1:-1] + [(-.8, 46.2)],
              -1.0, 1.3, "hr-terra")
        fbox(m, o, t, -.45, .45, 44.8, 45.9, 1.15, 1.36, "hr-glass", True)
    for k in range(4):                                   # the oculi in cartouches on the diagonal faces
        ang = k * math.pi / 2 + math.pi / 4
        t = (math.sin(ang), -math.cos(ang))
        o = (x + 4.4 * math.cos(ang), y + 4.4 * math.sin(ang))
        ring = lambda r: [(r * math.cos(i * math.tau / 6), 48.2 + r * math.sin(i * math.tau / 6)) for i in range(6)]
        panel(m, o, t, ring(.6), -.9, .45, "hr-terra-lit")
        panel(m, o, t, ring(.36), .3, .52, "hr-glass", True)
    cupola(m, x, y, 50.5, 1.3, 1.9, 1.6)                  # lantern 50.5-54.0, finial to 54.65
    return m


MODELS = {"harrods": harrods}
