"""Brompton Oratory, the Church of the Immaculate Heart of Mary, Brompton Road (Historic England 1358123, grade II*, listed 1969;
the survey's "II" is wrong). Herbert Gribble, 1880-84, Italian Baroque in Portland stone; the dome George Sherrin, 1895-96, its
lantern E. A. Rickards.
Built: the west front to Brompton Road (a two-storey frontispiece over the full-width lower storey: a recessed portico of four
pairs of Corinthian columns under a balustraded terrace between solid end bays with niches; the upper storey's paired engaged
columns, arched window, niches and side scrolls under a pediment, the attic behind it with its pinnacles and the statue of Our Lady
on a shouldered pedestal), the nave, transepts and chancel under low slate roofs with arched clerestory windows, the side chapels
filling the OSM outline under a parapet, the low apse, and the crossing dome: a square base, a drum with paired pilasters and oculi,
a stilted lead dome with ribs, the lantern with its columns, ogee cupola, gilt ball and cross.
Heights from the EA LiDAR DSM (lower storey 22 m OD, nave and transepts 33-36.9 m, the statue 43.6 m, the dome's crown 61.9 m;
ground 8.2 m), widths and bay rhythm from look-only Commons photographs (content/landmarks/SOURCES.md): Brompton_Oratory-2.jpg,
"Brompton Oratory viewed from the V&A.jpg", "Brompton Oratory.jpg", geograph 7978580 and 745982.
Built in a local frame on the church's axis (u across, +u to the east side; v along the axis, v = 0 the west front's face, +v
toward Brompton Road), then turned into the survey frame: the axis lies 10.8 degrees off the frame's y (the OSM front edge).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, box, clip, lathe, obox, prism, slab_x, slab_y, solid
from urban import KitMesh

FINISH = {"oratory-niche": "a89d8a", "oratory-door": "4a3a2e"}
INSCRIPTIONS = {"brompton-oratory": []}

STONE, SHADE, NICHE, DOOR, DARK = "portland", "portland-shade", "oratory-niche", "oratory-door", "window-dark"
ROOF, LEAD, RIB, GILT = "slate", "lead", "lead-dark", "gilt"
AX = -1.0                     # the nave's, front's and dome's axis, u (DSM: the nave's ridge and the frontispiece's statue)
DOME = (AX, -50.5)            # the crossing (DSM: the dome's crown at u -1, v -50.5)
FOOT = 5.6                    # under the lowest ground round the outline (ground_min 5.88 m OD, east of the transept)


def frame(p):
    """The front edge's mid point (survey frame) and the axis's unit vector, pointing out of the front (the OSM edge's normal)."""
    (x1, y1), (x2, y2) = p["outline"][-2], p["outline"][-1]
    length = math.hypot(x2 - x1, y2 - y1)
    assert 35 < length < 45, length   # the west front along Brompton Road: 39.9 m
    return ((x1 + x2) / 2, (y1 + y2) / 2), ((y2 - y1) / length, -(x2 - x1) / length)   # right of a counter-clockwise edge


def to_local(pts, f, a):
    c = (a[1], -a[0])
    return [((x - f[0]) * c[0] + (y - f[1]) * c[1], (x - f[0]) * a[0] + (y - f[1]) * a[1]) for x, y in pts]


def grow(pts, d):
    """A counter-clockwise polygon pushed out by d (mitred, the mitre capped at 2.5 d)."""
    out = []
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[(i + 1) % n]
        l1, l2 = math.hypot(x1 - x0, y1 - y0), math.hypot(x2 - x1, y2 - y1)
        n1 = ((y1 - y0) / l1, -(x1 - x0) / l1)
        n2 = ((y2 - y1) / l2, -(x2 - x1) / l2)
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        mx, my = (n1[0] + n2[0]) / max(k, 1e-6) * d, (n1[1] + n2[1]) / max(k, 1e-6) * d
        s = math.hypot(mx, my)
        if s > 2.5 * d:
            mx, my = mx / s * 2.5 * d, my / s * 2.5 * d
        out.append((x1 + mx, y1 + my))
    return out


def arched(c, w, z0, zs, n=6):
    """An arch-headed opening's section: c centre, w wide, from z0, springing at zs (a semicircle over it)."""
    r = w / 2
    return [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def half_lathe(m, cu, cv, levels, color, n=8):
    """The back half (v < cv) of a lathe: rings at (z, radius)."""
    solid(m, [[(cu + r * math.cos(math.pi + math.pi * i / n), cv + r * math.sin(math.pi + math.pi * i / n), z) for i in range(n + 1)]
              for z, r in levels], color)


def pinnacle(m, u, v, z0, z1, top, w=.45):
    """A square pedestal from z0 to z1, its cap and a four-sided spire to top."""
    box(m, u - w, u + w, v - w, v + w, z0, z1, STONE)
    box(m, u - w - .12, u + w + .12, v - w - .12, v + w + .12, z1 - .05, z1 + .22, SHADE)
    h = top - z1
    lathe(m, u, v, [(z1 + .17, w * .8), (z1 + .45 * h, w * .66), (z1 + .45 * h, w * .9), (z1 + .6 * h, w * .9), (z1 + .7 * h, w * .5),
                    (top, .03)], STONE, 4)


def front(m):
    """The west front's lower storey: end bays, outer bays, the recessed portico, its steps, entablature and terrace balustrade."""
    for u0, u1 in ((-19.96, -12.9), (11.3, 19.96)):                                   # the solid end bays, to the parapet
        box(m, u0, u1, -3.6, 0.0, FOOT, 22.1, STONE)
        box(m, u0 - (.14 if u0 < 0 else .1), u1 + (.1 if u1 < 0 else .14), -3.7, .12, 22.0, 22.4, SHADE)
        c = (u0 + u1) / 2
        slab_y(m, arched(c, 1.3, 12.3, 15.0), -.15, .06, NICHE)                        # the niche
        box(m, c - 1.5, c + 1.5, -.1, .1, 16.6, 17.8, SHADE)                           # the relief panel over it
        for z in (11.0, 16.0):                                                         # string courses
            box(m, u0 - .04, u1 + .04, -.1, .09, z, z + .25, SHADE)
    for u0, u1, w in ((-13.0, -10.15, -11.6), (8.15, 11.4, 9.8)):                      # the outer bays, a pedimented window each
        box(m, u0, u1, -3.5, -.08, FOOT + .05, 19.4, STONE)
        box(m, w - .6, w + .6, -.2, -.02, 11.4, 14.8, DARK)
        slab_y(m, [(w - .85, 15.0), (w + .85, 15.0), (w, 15.6)], -.25, .05, SHADE)
    for i, (d, z) in enumerate(((0.0, 8.55), (-.35, 8.9), (-.7, 9.25))):               # the steps up into the portico
        box(m, -10.35 + .05 * i, 8.35 - .05 * i, -3.3 + .05 * i, d, FOOT + .1 + .02 * i, z, SHADE)
    box(m, AX - 1.3, AX + 1.3, -3.1, -2.92, 9.25, 13.6, DOOR)                          # the west door, its lintel and pediment
    box(m, AX - 1.6, AX + 1.6, -3.15, -2.85, 13.6, 13.9, SHADE)
    slab_y(m, [(AX - 1.9, 13.85), (AX + 1.9, 13.85), (AX, 15.0)], -3.2, -2.75, SHADE)
    for s in (-1, 1):
        c = AX + 5.7 * s
        slab_y(m, arched(c, 1.2, 9.25, 12.0), -3.1, -2.93, DOOR)
        box(m, c - 1.3, c + 1.3, -3.1, -2.9, 16.2, 17.4, SHADE)
    pairs = [AX + s * d for d in (2.95, 8.45) for s in (-1, 1)]
    for c in pairs:                                                                    # four pairs of Corinthian columns
        box(m, c - .95, c + .95, -1.55, -.25, 8.5, 10.9, STONE)
        for du in (-.5, .5):
            lathe(m, c + du, -.9, [(10.85, .48), (11.15, .48), (11.15, .43), (17.3, .38), (17.55, .44), (18.05, .48)], STONE, 12)
    box(m, -20.1, 20.1, -3.4, .1, 18.0, 19.65, STONE)                                  # the entablature across the whole front
    box(m, -20.3, 20.3, -3.45, .35, 19.6, 20.1, SHADE)
    box(m, -12.95, 11.35, -.75, .05, 20.05, 20.4, STONE)                               # the terrace balustrade
    box(m, -12.95, 11.35, -.8, .1, 21.05, 21.4, STONE)
    dies = [-12.4, 10.8] + pairs
    for c in dies:
        box(m, c - .45, c + .45, -.85, .12, 20.0, 21.5, STONE)
    u = -12.9
    while u < 11.3:
        if all(abs(u - c) > .6 for c in dies):
            m.beam((u, -.35, 20.35), (u, -.35, 21.1), .11, STONE, 4)
        u += .42
    return pairs


def frontispiece(m):
    """The upper storey: engaged columns, window, niches, scrolls, the pediment and its pinnacles, the attic and Our Lady."""
    box(m, -10.1, 8.1, -6.6, -3.2, 21.0, 29.7, STONE)
    for d in (2.9, 7.7):
        for s in (-1, 1):
            c = AX + s * d
            box(m, c - 1.0, c + 1.0, -3.9, -2.6, 21.1, 22.05, STONE)
            for du in (-.5, .5):
                lathe(m, c + du, -3.2, [(22.0, .42), (29.0, .37), (29.4, .48), (29.65, .48)], STONE, 12)
    box(m, -10.45, 8.45, -6.6, -2.85, 29.6, 30.4, STONE)                               # the entablature and cornice
    box(m, -10.6, 8.6, -6.65, -2.75, 30.35, 30.8, SHADE)
    slab_y(m, arched(AX, 2.7, 22.9, 27.0), -3.3, -3.08, DARK)                          # the arched window, its balcony
    box(m, AX - 1.8, AX + 1.8, -3.6, -2.75, 21.95, 22.75, STONE)
    for s in (-1, 1):
        c = AX + 5.3 * s
        slab_y(m, arched(c, 1.1, 23.8, 27.0), -3.3, -3.1, NICHE)
        box(m, c - .9, c + .9, -3.3, -3.05, 28.1, 28.9, SHADE)
    for s in (-1, 1):                                                                  # the side scrolls
        q = lambda u: AX + s * (u - AX)
        curve = [(-12.3 + 2.2 * math.sin(math.pi / 2 * i / 8), 28.0 - 6.3 * math.cos(math.pi / 2 * i / 8)) for i in range(9)]
        section = [(-9.9, 21.05), (-12.3, 21.05)] + curve + [(-9.9, 28.0)]
        slab_y(m, [(q(u), z) for u, z in section], -5.4, -3.5, STONE)
        m.beam((q(-11.75), -3.45, 22.25), (q(-11.75), -5.45, 22.25), .55, SHADE, 8)
    slab_y(m, [(-10.3, 30.7), (8.3, 30.7), (AX, 36.2)], -6.4, -3.25, STONE)           # the pediment
    slope = 5.5 / 9.3
    for s in (-1, 1):
        q = lambda u: AX + s * (u - AX)
        z = lambda u: 30.75 + (u + 10.65) * slope
        slab_y(m, [(q(-10.65), 30.75), (q(-.85), z(-.85)), (q(-.85), z(-.85) + .45), (q(-10.65), 31.2)], -3.45, -2.8, SHADE)
        pinnacle(m, AX + 7.7 * s, -4.45, 31.6, 33.4, 36.6, .55)
    box(m, AX - 1.5, AX + 1.5, -3.4, -3.05, 31.4, 33.4, SHADE)                         # the cartouche
    box(m, AX - 3.45, AX + 3.45, -7.4, -3.7, 33.4, 37.25, STONE)                       # the attic
    box(m, AX - 3.65, AX + 3.65, -7.6, -3.5, 37.2, 37.6, SHADE)
    for s in (-1, 1):
        pinnacle(m, AX + 3.2 * s, -5.55, 37.55, 38.6, 40.0, .4)
    right = [(.9 - 1.15 * math.sin(math.pi / 2 * i / 6), 38.8 - 1.25 * math.cos(math.pi / 2 * i / 6)) for i in range(7)]
    slab_y(m, right + [(-2 - u, z) for u, z in right[::-1]], -6.25, -4.85, STONE)        # the shouldered pedestal
    box(m, AX - .72, AX + .72, -6.3, -4.8, 38.75, 40.0, STONE)
    box(m, AX - .88, AX + .88, -6.45, -4.65, 39.95, 40.3, SHADE)
    lathe(m, AX, -5.55, [(40.25, .45), (40.5, .42), (41.6, .34), (42.3, .27), (42.5, .2)], STONE, 8)   # Our Lady
    lathe(m, AX, -5.55, [(42.45, .09), (42.6, .14), (42.85, .13), (43.05, .03)], STONE, 8)


def church(m, plan):
    """The chapels (the outline under its parapet), the nave and chancel, transepts, apse."""
    mid = clip(clip(plan, lambda p: -3.0 - p[1]), lambda p: p[1] + 80.0)
    prism(m, mid, FOOT - .05, 22.0, STONE)
    prism(m, grow(mid, .3), 20.6, 21.3, SHADE)
    # a string course and blind niches: the side chapels are top-lit (list entry), their walls pilastered and niched
    prism(m, clip(grow(mid, .08), lambda p: -3.3 - p[1]), 10.4, 10.75, SHADE)
    along_edges(m, mid, 7.0, .8, .2, .05, 11.4, 16.4, NICHE, min_edge=4.0, keep=lambda c, n: -78 < c[1] < -5)
    back = clip(plan, lambda p: -80.0 - p[1])
    prism(m, back, FOOT + .02, 15.8, STONE)
    prism(m, grow(back, .25), 15.2, 15.75, SHADE)
    half_lathe(m, AX, -80.0, [(15.7, 8.6), (20.6, .5)], ROOF, 8)
    box(m, -10.0, 8.0, -80.6, -5.5, 20.9, 33.2, STONE)                                 # the nave and chancel
    box(m, -10.35, 8.35, -80.9, -5.6, 32.9, 33.55, SHADE)
    slab_y(m, [(AX - 8.75, 33.5), (AX + 8.75, 33.5), (AX, 36.4)], -80.85, -5.9, ROOF)
    for v0, v1 in ((-41.0, -6.5), (-80.75, -60.0)):                                   # the parapets (DSM: 34.3 m at the eaves)
        for u0, u1 in ((-10.3, -9.8), (7.8, 8.3)):
            box(m, u0, u1, v0, v1, 33.45, 34.3, SHADE)
    for v0, v1 in ((-41.45, -41.0), (-60.0, -59.55)):
        for u0, u1 in ((-20.3, -9.9), (7.9, 20.1)):
            box(m, u0, u1, v0, v1, 33.5, 34.35, SHADE)
    box(m, -20.0, 19.8, -59.7, -41.3, 20.85, 33.25, STONE)                              # the transepts
    box(m, -20.35, 20.15, -60.05, -40.95, 32.95, 33.65, SHADE)
    slab_x(m, [(-40.9, 33.6), (-60.1, 33.6), (DOME[1], 36.95)], -20.45, 20.25, ROOF)
    for v in (-12.3, -23.9, -35.5, -65.0, -75.3):                                      # the clerestory's arched windows
        slab_x(m, [(v + du, z) for du, z in arched(0, 3.6, 23.3, 29.3)], -10.06, -9.85, DARK)
        slab_x(m, [(v + du, z) for du, z in arched(0, 3.6, 23.3, 29.3)], 7.85, 8.06, DARK)
    for u0, u1 in ((-20.06, -19.85), (19.65, 19.86)):
        slab_x(m, [(DOME[1] + du, z) for du, z in arched(0, 4.4, 23.5, 29.0)], u0, u1, DARK)


def dome(m):
    """The square base over the crossing, the drum, the ribbed lead dome and Rickards's lantern."""
    cu, cv = DOME
    box(m, cu - 8.95, cu + 8.95, cv - 8.95, cv + 8.95, 33.0, 35.6, STONE)
    box(m, cu - 9.2, cu + 9.2, cv - 9.2, cv + 9.2, 35.5, 35.9, SHADE)
    lathe(m, cu, cv, [(35.85, 8.75), (36.4, 8.75), (36.4, 8.4), (41.6, 8.4), (41.6, 8.9), (42.3, 8.9), (42.3, 8.05), (43.1, 8.05),
                      (43.1, 7.85)], STONE, 24)
    for k in range(8):
        a = math.radians(45 * k)                                                       # an oculus on each eighth facet
        d = (math.cos(a), math.sin(a))
        m.beam((cu + 8.15 * d[0], cv + 8.15 * d[1], 39.0), (cu + 8.36 * d[0], cv + 8.36 * d[1], 39.0), 1.25, SHADE, 10)
        m.beam((cu + 8.25 * d[0], cv + 8.25 * d[1], 39.0), (cu + 8.42 * d[0], cv + 8.42 * d[1], 39.0), .95, DARK, 10)
        for da in (-4, 4):                                                             # paired pilasters between them
            b = math.radians(45 * k + 22.5 + da)
            obox(m, cu + 8.45 * math.cos(b), cv + 8.45 * math.sin(b), .3, .2, 36.4, 41.65, b + math.pi / 2, STONE)
    a0, b0, z0 = 7.85, 9.6, 43.05                                                      # the stilted dome: a half ellipse
    ts = [0, 12, 24, 36, 48, 58, 66, 72]
    lathe(m, cu, cv, [(z0 - .05, a0)] + [(z0 + b0 * math.sin(math.radians(t)), a0 * math.cos(math.radians(t))) for t in ts], LEAD, 24)
    for k in range(8):                                                                 # eight ribs on the dome's vertices
        a = math.radians(7.5 + 45 * k)
        d, tg = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        prof = []
        for t in ts[:-1] + [70]:
            t = math.radians(t)
            n = (math.cos(t) / a0, math.sin(t) / b0)
            ln = math.hypot(*n)
            prof.append((a0 * math.cos(t), z0 + b0 * math.sin(t), n[0] / ln, n[1] / ln))
        band = [(r - .08 * nr, z - .08 * nz) for r, z, nr, nz in prof] + [(r + .22 * nr, z + .22 * nz) for r, z, nr, nz in prof[::-1]]
        solid(m, [[(cu + r * d[0] + s * tg[0], cv + r * d[1] + s * tg[1], z) for r, z in band] for s in (-.16, .16)], RIB)
    lathe(m, cu, cv, [(51.85, 3.0), (52.6, 3.0), (52.6, 2.5), (52.75, 2.5)], STONE, 16)
    lathe(m, cu, cv, [(52.7, 2.05), (56.4, 2.05), (56.4, 2.5), (57.0, 2.5), (57.0, 2.1)], STONE, 8)
    lathe(m, cu, cv, [(56.95, 2.1), (57.6, 1.9), (58.4, 1.3), (59.0, .75), (59.45, .45)], LEAD, 8)
    lathe(m, cu, cv, [(59.4, .42), (60.0, .3), (60.35, .42), (60.7, .2)], STONE, 8)
    lathe(m, cu, cv, [(60.65, .18), (60.9, .48), (61.4, .48), (61.65, .16)], GILT, 8)
    m.beam((cu, cv, 61.6), (cu, cv, 63.0), .08, GILT, 4)
    m.beam((cu - .35, cv, 62.55), (cu + .35, cv, 62.55), .07, GILT, 4)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)                                                # the lantern's columns and brackets
        lathe(m, cu + 2.2 * math.cos(a), cv + 2.2 * math.sin(a), [(52.7, .17), (56.45, .17)], STONE, 6)
        m.beam((cu + 2.9 * math.cos(a), cv + 2.9 * math.sin(a), 52.6), (cu + 2.3 * math.cos(a), cv + 2.3 * math.sin(a), 54.0), .2, STONE, 4)
        b = math.radians(45 * k)                                                       # its windows on the flats
        obox(m, cu + 1.85 * math.cos(b), cv + 1.85 * math.sin(b), .42, .08, 53.3, 55.9, b + math.pi / 2, DARK)


def brompton_oratory(p):
    f, a = frame(p)
    c = (a[1], -a[0])
    plan = to_local([tuple(q) for q in p["outline"]], f, a)
    m = KitMesh()
    front(m)
    frontispiece(m)
    church(m, plan)
    dome(m)
    m.verts = [(f[0] + u * c[0] + v * a[0], f[1] + u * c[1] + v * a[1], z) for u, v, z in m.verts]
    return m


MODELS = {"brompton-oratory": brompton_oratory}
