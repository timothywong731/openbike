"""Burlington House, Piccadilly (OSM way 3848545): the whole quadrangle, home of the Royal Academy and the Learned Societies.
Historic England 1389279 (II*), "The Learned Societies, Forecourt Buildings to Burlington House": R. R. Banks and C. Barry (with
E. M. Barry), 1867-73, grand Italianate in Portland ashlar, rusticated ground storey, slate roofs; three storeys with a four-storey
centrepiece; Piccadilly front of seven bays either side of the three-bay entrance, it and the end bays breaking forward, a
two-storey bay to the right (east); the central arch rises through two storeys between single-storey pedestrian arches; the
first storey has an engaged Ionic order with the entablature breaking forward over each column and pedimented windows over
balustraded aprons, the second storey eared windows between pilasters; the centrepiece's third storey is a tripartite window set
back behind an Ionic screen, its fourth three round-arched windows flanked by single arched ones; a parapet balustrade between
piers carrying elongated vases; railings on a stone parapet wall to the basement area. The ranges form three sides of the
courtyard and are treated the same with less enrichment. Historic England 1226676 (II*), the Royal Academy: the old house on
the north side of the courtyard, a seven-bay rusticated arcade (portico) in front, an engaged Ionic principal storey with
alternating pediments, and Smirke's upper storey (1872-4) of round-arched alcoves with statues of artists between engaged pink
granite Corinthian columns, under a balustraded parapet; Smirke's top-lit main galleries behind (stock and red brick).

Survey frame (albert_bridge_survey.json "burlington-house"): x across (+x west-south-west), y along bearing 145 deg, +y at
Piccadilly. The OSM outline is one ring round the whole complex (no hole for the courtyard); the EA LiDAR (1 m DSM) gives the
courtyard (19.4-20.2 m OD, x -12..22.5, y -4..46.5), the Piccadilly range (y 47.5 to the front), the centrepiece (x -1.5..14.5,
43.2-44.8 m OD), the ranges' balustrades at 37-38.5 m, the east end's lower bay (34-35 m), the house (roof 42 m, 44.7 m at its
back), the portico (25-28 m) and the galleries (36-40 m, lanterns to 46 m). The OSM front runs 1.6-3.3 m in front of the
LiDAR's face: the basement area with its railings, built here as such. Bay rhythm and storey heights from the list entries and
look-only Commons photographs: "Burlington House, Piccadilly - DSC04252.jpg", "Piccadilly Burlington House.jpg" (the Piccadilly
front), "Burlington House, Piccadilly, London-9932398144.jpg" (the entrance range from the courtyard), "Burlington
House-Courtyard.jpg" (the house). The arches through the centrepiece are open to the courtyard. No lettering: the portico's
panel carries the Academy's name, an operator name. The model's top, 46.65 m, is the centrepiece's vase finials (2 m tall,
0.6 m across at most), which the 1 m DSM does not resolve: its top is 45.99 m, over the main galleries' lantern.
"""
import math

from city_landmarks import arcade, ccw, clip, lathe, pointed, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {"burlington-paving": "d4bfa2", "burlington-stock": "b89c74", "burlington-granite": "b78f86",
          "burlington-niche": "a89c8a"}
# The detailed Piccadilly range (columns, pedimented windows, vase-topped balustrade), the four-storey centrepiece with its open
# arches and the area railings, on top of a plan that must fill the whole quadrangle (OSM way 3848545 has no courtyard hole:
# 72 x 131 m of ranges, house and galleries), exceed 15000 triangles.
BUDGET = {"burlington-house": 22000}

AREA, PAVE, COURT = 17.6, 19.1, 19.35          # basement area floor, Piccadilly pavement, courtyard (LiDAR 19.1, 19.4-20.2)
W_FWD, W_FACE, W_BACK = 1.8, 2.4, 16.0         # centrepiece and end pavilions, the range's face, its courtyard face (from OSM)
C, HALF, PAV = 31.5, 8.0, 3.5                  # centrepiece centre and half-width along the front, end pavilion width
T0, T1 = C - HALF, C + HALF
P = (T0 - PAV) / 7                             # seven bays either side
E2 = T1 + 7 * P + PAV                          # the two-storey east bay beyond
BAND = (25.4, 25.9)                            # storey band over the rusticated ground storey
ENT = (31.3, 32.7)                             # the first storey's entablature
TOP = 36.4                                     # walls under the main cornice (36.4-37.2) and balustrade (37.2-38.15)
TOWER = 42.6                                   # centrepiece walls; cornice, balustrade 44.15, vases to 46.2
RAIL_PITCH = 1.2
E = .03                                        # runs of mouldings stop short of the walls' ends: no coplanar end faces


def xe(y):                                     # the courtyard's east face, splaying slightly towards the house
    return -15.2 + (y + 4) * 2.9 / 50


def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # w: left of a -> b, into the building


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def uw(f, p):
    dx, dy = p[0] - f[0], p[1] - f[1]
    return dx * f[2] + dy * f[3], dx * f[4] + dy * f[5]


def off(poly, d):
    """A counter-clockwise polygon offset outward by d (inward when negative), mitred."""
    out = []
    for i, p1 in enumerate(poly):
        p0, p2 = poly[i - 1], poly[(i + 1) % len(poly)]
        e1, e2 = frame(p0, p1), frame(p1, p2)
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


def lbox(m, f, u0, u1, w0, w1, z0, z1, color):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color)


def lslab(m, f, section, w0, w1, color):
    """A section in the frame's u-z, run from w0 to w1 inward."""
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color)


def along(m, f, u0, u1, section, color):
    """A section in the frame's w-z (a cornice, a roof), run along the face from u0 to u1."""
    solid(m, [[(*pt(f, u, w), z) for w, z in section] for u in (u0, u1)], color)


def tidy(poly):
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > .02:
            out.append(p)
    return out[:-1] if math.dist(out[0], out[-1]) <= .02 else out


def arch(c, half, z0, zs, n=4):
    """An arched window or niche in u-z: sill at z0, springing at zs, round head."""
    return [(c - half, z0), (c + half, z0), (c + half, zs)] + pointed(c - half, c + half, zs, zs + half, n)[::-1] + [(c - half, zs)]


def archband(c, ri, ro, zs, n=6):
    return ([(c - ro, zs)] + pointed(c - ro, c + ro, zs, zs + ro, n) + [(c + ro, zs), (c + ri, zs)]
            + pointed(c - ri, c + ri, zs, zs + ri, n)[::-1] + [(c - ri, zs)])


def window(m, f, c, hw, z0, z1, hood=None, full=True):
    lbox(m, f, c - hw, c + hw, -.03, .1, z0, z1, "window-dark")
    if full:
        for a, b in ((c - hw - .16, c - hw), (c + hw, c + hw + .16)):
            lbox(m, f, a, b, -.1, .1, z0 - .02, z1 + .02, "portland")
        if hood != "lintel":
            lbox(m, f, c - hw - .24, c + hw + .24, -.16, .1, z0 - .22, z0 - .02, "portland")
    if hood in ("cornice", "pediment", "segment"):
        lbox(m, f, c - hw - .32, c + hw + .32, -.3, .1, z1 + .02, z1 + .24, "portland")
        if hood != "cornice":
            rise = .8 if hood == "pediment" else .42
            lslab(m, f, [(c - hw - .4, z1 + .24), (c + hw + .4, z1 + .24), (c, z1 + .24 + rise)], -.28, .1, "portland")
    elif hood == "lintel":
        lbox(m, f, c - hw - .22, c + hw + .22, -.13, .1, z1 + .02, z1 + .22, "portland")


def vase(m, f, u, w, z, scale=1.0):
    x, y = pt(f, u, w)
    lathe(m, x, y, [(z, .2 * scale), (z + .3 * scale, .28 * scale), (z + .75 * scale, .3 * scale), (z + 1.3 * scale, .14 * scale),
                    (z + 2.0 * scale, .03)], "portland", 6)


def balustrade(m, f, u0, u1, z, piers=(), vases=False):
    lbox(m, f, u0 + E, u1 - E, -.12, .35, z, z + .2, "portland")
    lbox(m, f, u0 + E, u1 - E, -.02, .25, z + .2, z + .72, "portland-shade")
    lbox(m, f, u0 + E, u1 - E, -.14, .37, z + .72, z + .92, "portland")
    for u in piers:
        lbox(m, f, u - .28, u + .28, -.2, .42, z + .02, z + 1.02, "portland")
        if vases:
            vase(m, f, u, .11, z + 1.02)


def cornice(m, f, u0, u1, z, deep=.7):
    along(m, f, u0 + E, u1 - E, [(.05, z), (-.1, z), (-.1, z + .3), (-deep + .05, z + .62), (-deep, z + .8), (.05, z + .8)], "portland")


def entablature(m, f, u0, u1, z0=ENT[0], z1=ENT[1]):
    along(m, f, u0 + E, u1 - E, [(.05, z0), (-.1, z0), (-.1, z1 - .5), (-.45, z1 - .25), (-.5, z1), (.05, z1)], "portland")


def band(m, f, u0, u1, z0=BAND[0], z1=BAND[1]):
    lbox(m, f, u0 + E, u1 - E, -.18, .05, z0, z1, "portland")


def rustication(m, f, u0, u1, z0, z1, cuts=()):
    z = z0 + 1.15
    u0, u1 = u0 + E, u1 - E
    while z < z1 - .3:
        spans, a = [], u0
        for c0, c1 in sorted(cuts):
            if c0 > a:
                spans.append((a, c0))
            a = max(a, c1)
        spans.append((a, u1))
        for a, b in spans:
            if b - a > .2:
                lbox(m, f, a, b, -.02, .05, z, z + .09, "portland-shade")
        z += 1.05


def column(m, f, u, z0, z1, r=.3, color="portland"):
    x, y = pt(f, u, -.05)
    lathe(m, x, y, [(z0, r + .08), (z0 + .3, r), (z1 - .4, r * .9), (z1, r + .12)], color, 8)


def range_front(m, f, u0, u1, n, ends=(True, True), vases=True, top=TOP, storeys=3):
    """A run of the Piccadilly front: rusticated ground storey, an engaged Ionic first storey over balustraded aprons, eared
    second-storey windows between pilasters, entablatures, main cornice and the balustrade with its vases over the columns."""
    pitch = (u1 - u0) / n
    cs = [u0 + pitch * (k + .5) for k in range(n)]
    cols = [u0 + pitch * k for k in range(n + 1)]
    cols[0] += .35 if ends[0] else 0
    cols[-1] -= .35 if ends[1] else 0
    rustication(m, f, u0, u1, PAVE, BAND[0])
    band(m, f, u0, u1, BAND[0], BAND[1])
    for c in cs:
        window(m, f, c, .62, 20.6, 24.0, "cornice")
        lbox(m, f, c - .82, c + .82, -.12, .1, 26.0, 26.76, "portland-shade")
        window(m, f, c, .62, 27.0, 30.3, "pediment")
        if storeys == 3:
            window(m, f, c, .55, 33.4, 35.8, "lintel")
    for u in cols:
        column(m, f, u, BAND[1], ENT[0])
        lbox(m, f, u - .42, u + .42, -.44, -.08, ENT[0] - .02, ENT[1] + .08, "portland")      # entablature breaking forward
        if storeys == 3:
            lbox(m, f, u - .25, u + .25, -.08, .05, ENT[1] + .08, top + .1, "portland")              # second-storey pilasters
    entablature(m, f, u0, u1)
    if storeys == 3:
        cornice(m, f, u0, u1, top)
        balustrade(m, f, u0, u1, top + .8, cols, vases)
    return cols


def pavilion(m, f, u0, u1):
    """An end bay breaking forward: pilaster order, the window's lion-mask apron and the panel above it."""
    c = (u0 + u1) / 2
    lbox(m, f, u0, u1, 0, .6, AREA - .3, TOP, "portland")
    rustication(m, f, u0, u1, PAVE, BAND[0])
    band(m, f, u0, u1, BAND[0], BAND[1])
    window(m, f, c, .72, 20.6, 24.0, "cornice")
    window(m, f, c, .72, 27.0, 30.3, "cornice")
    lbox(m, f, c - .9, c + .9, -.12, .1, 26.0, 26.76, "portland-shade")
    lbox(m, f, c - .3, c + .3, -.32, -.1, 26.1, 26.65, "portland")                            # lion mask
    lbox(m, f, c - .8, c + .8, -.08, .1, 30.62, 31.22, "portland-shade")                      # mermaid panel
    window(m, f, c, .62, 33.4, 35.8, "lintel")
    for u in (u0 + .3, u1 - .3):
        lbox(m, f, u - .28, u + .28, -.12, .05, BAND[1], ENT[0], "portland")
        lbox(m, f, u - .25, u + .25, -.08, .05, ENT[1] + .08, TOP + .1, "portland")
    entablature(m, f, u0, u1)
    cornice(m, f, u0, u1, TOP)
    balustrade(m, f, u0, u1, TOP + .8, (u0 + .3, u1 - .3), True)


def tower_face(m, f, front=True):
    """The centrepiece's face, u 0-16 about its centre 8, face at w 0: the arch through two storeys between pedestrian arches,
    first-storey windows over them, the third storey's Ionic screen, the fourth's round-arched windows."""
    if front:
        rustication(m, f, 0, 16, PAVE, BAND[0], [(4.5, 11.5), (1.3, 4.1), (11.9, 14.7)])
    for a, b in ((0, 4.5), (11.5, 16)):
        band(m, f, a, b, BAND[0], BAND[1])
    lslab(m, f, archband(8, 2.92, 3.4, 26.4), -.14, .05, "portland")
    for a, b in ((4.6, 5.08), (10.92, 11.4)):
        lbox(m, f, a, b, -.14, .04, PAVE + .01, 26.45, "portland")
    lbox(m, f, 7.6, 8.4, -.3, .04, 28.95, 30.2, "portland")                                    # scrolled keystone
    for c in (2.7, 13.3):
        lslab(m, f, archband(c, .92, 1.35, 22.6, 4), -.1, .05, "portland-shade")              # vermiculated voussoirs
        lbox(m, f, c - .2, c + .2, -.2, .04, 23.3, 24.1, "portland")                          # mask keystone
        window(m, f, c, .62, 27.0, 30.3, "pediment")
        window(m, f, c, .58, 33.4, 35.8, "lintel")
        lslab(m, f, arch(c, .62, 38.3, 40.6), -.04, .1, "window-dark")
        lbox(m, f, c - .8, c + .8, -.14, .1, 38.06, 38.28, "portland")
    for u in (.35, 4.25, 11.75, 15.65):
        lbox(m, f, u - .3, u + .3, -.14, .05, BAND[1], ENT[0], "portland")
        lbox(m, f, u - .3, u + .3, -.14, .05, ENT[1] + .02, TOP + .1, "portland")
        lbox(m, f, u - .3, u + .3, -.16, .05, TOP + .8, TOWER + .1, "portland")
    entablature(m, f, 0, 16)
    lbox(m, f, 5.6, 10.4, -.03, .1, 33.2, 36.0, "window-dark")                               # tripartite window behind the screen
    if front:
        for u in (5.75, 7.25, 8.75, 10.25):
            column(m, f, u, ENT[1], TOP, .2)
    cornice(m, f, 0, 16, TOP)
    for c in (6.0, 8.0, 10.0):
        lslab(m, f, arch(c, .72, 38.3, 40.6), -.04, .1, "window-dark")
    for u in (5.0, 7.0, 9.0, 11.0):
        lbox(m, f, u - .14, u + .14, -.1, .05, TOP + .85, 41.6, "portland")
    balustrade(m, f, 4.9, 11.1, TOP + .8, (5.2, 10.8))


def plain_front(m, f, u0, u1, n, skip=None, top=TOP, trim=0.0):
    """A courtyard face: the same storeys with less enrichment."""
    pitch = (u1 - u0) / n
    for k in range(n):
        c = u0 + pitch * (k + .5)
        if skip and skip[0] - .8 < c < skip[1] + .8:
            continue
        window(m, f, c, .6, 20.9, 23.6, None, False)
        window(m, f, c, .6, 27.0, 30.3, "pediment" if k % 2 else "segment", False)
        window(m, f, c, .55, 33.4, 35.8, None, False)
    spans = [(u0 + trim, skip[0]), (skip[1], u1 - trim)] if skip else [(u0 + trim, u1 - trim)]
    for a, b in spans:
        band(m, f, a, b, BAND[0], BAND[1])
        entablature(m, f, a, b)
        cornice(m, f, a, b, top, .6)
        balustrade(m, f, a, b, top + .8, (a + .3, b - .3))


def statue(m, f, u, z):
    x, y = pt(f, u, -.32)
    lathe(m, x, y, [(z, .36), (z + .3, .25), (z + 1.4, .28), (z + 2.0, .23), (z + 2.1, .11), (z + 2.5, .13), (z + 2.6, .05)],
          "portland", 6)


def railing(m, f, u0, u1, z):
    """Spear-headed area railings on a stone parapet wall, in the frame's u-z, 0.05-0.4 m inside the face."""
    lbox(m, f, u0, u1, .05, .45, z - 2.2, z, "portland")
    n = max(1, int((u1 - u0) / RAIL_PITCH))
    sec = [(u0 + .05, z - .05), (u1 - .05, z - .05), (u1 - .05, z + .1)]
    for k in range(n, 0, -1):
        b = u0 + (u1 - u0) * k / n - .1
        sec += [(b, z + .1), (b, z + 1.0), (b - .04, z + 1.12), (b - .08, z + 1.0), (b - .08, z + .1)]
    sec.append((u0 + .05, z + .1))
    lslab(m, f, sec, .2, .26, "iron")


def burlington_house(p):
    m = KitMesh()
    out = tidy(ccw([tuple(v) for v in p["outline"]]))
    base = p["ground_min"] - .3
    A, B = tuple(p["outline"][6]), tuple(p["outline"][8])      # the Piccadilly front's ends: west (37.4, 59.5), east
    K = tuple(p["outline"][7])                                      # and its kink
    F = frame(A, B)
    L = F[6]
    wF = lambda q: uw(F, q)[1]
    uF = lambda q: uw(F, q)[0]

    feet = iter(base - .004 * k for k in range(40))      # pieces meet edge to edge: each its own foot, no shared edges

    def part(poly, z1, color, roof=None):
        poly = tidy(poly)
        prism(m, poly, next(feet), z1, color)
        if roof:                                         # a flat lead or slate roof inside the parapet
            prism(m, off(poly, -.3), z1 - .02, z1 + .2, roof)

    # ---- plan: pieces that tile the outline, each from below the lowest ground ------------------------------------------
    front = clip(out, lambda q: W_BACK - wF(q))
    back = clip(out, lambda q: wF(q) - W_BACK)
    strip = clip(front, lambda q: W_FACE - wF(q))
    body = clip(front, lambda q: wF(q) - W_FACE)
    part(clip(strip, lambda q: T0 - uF(q)), AREA, "portland-shade")
    part(clip(strip, lambda q: uF(q) - T1), AREA, "portland-shade")
    part(clip(clip(clip(front, lambda q: uF(q) - T0), lambda q: T1 - uF(q)), lambda q: W_FWD - wF(q)), PAVE - .02, "burlington-paving")
    part(clip(body, lambda q: T0 - uF(q)), TOP, "portland")
    part(clip(clip(body, lambda q: uF(q) - T1), lambda q: E2 - uF(q)), TOP, "portland")
    part(clip(body, lambda q: uF(q) - E2), ENT[1], "portland")

    north = clip(back, lambda q: q[1] + 4)
    part(clip(clip(north, lambda q: 22.5 - q[0]), lambda q: q[0] - xe(q[1])), COURT, "burlington-paving")
    part(clip(north, lambda q: q[0] - 22.5), TOP + .05, "portland")
    east = clip(north, lambda q: xe(q[1]) - q[0])
    part(clip(east, lambda q: q[0] - xe(q[1]) + 11.5), TOP + .05, "portland")
    part(clip(east, lambda q: xe(q[1]) - 11.5 - q[0]), 31.0, "burlington-stock", "slate")
    rear = clip(clip(out, lambda q: -4 - q[1]), lambda q: q[1] + 30)
    part(clip(rear, lambda q: q[0] - 19.5), 37.0, "burlington-stock")      # x 19.5: clear of the light well cut in from the west
    part(clip(rear, lambda q: -15.2 - q[0]), 32.5, "burlington-stock", "slate")
    part([(-7, -30), (14, -30), (14, -8.5), (-7, -8.5)], 40.2, "portland", "lead-dark")                   # the house
    for x0, x1 in ((-15.2, -7), (14, 19.5)):
        part([(x0, -30), (x1, -30), (x1, -4), (x0, -4)], 38.4, "portland", "lead-dark")                   # its wings, set forward
    part(clip(out, lambda q: -30 - q[1]), 37.5, "burlington-stock", "lead-dark")                          # the galleries

    # ---- the centrepiece: arches open through to the courtyard -------------------------------------------------------------
    Tf = frame(pt(F, T0, W_FWD), pt(F, T1, W_FWD))
    depth = W_BACK - W_FWD
    lbox(m, Tf, .05, 15.95, 0, depth, next(feet), PAVE, "burlington-paving")
    lslab(m, Tf, arcade(0, 16, PAVE, TOWER, [(1.8, 3.6, 22.6, 23.5), (5.1, 10.9, 26.4, 29.3), (12.4, 14.2, 22.6, 23.5)], 6),
          0, depth, "portland")
    tower_face(m, Tf)
    tower_face(m, frame(pt(F, T1, W_BACK), pt(F, T0, W_BACK)), front=False)
    for f in (frame(pt(F, T0, W_BACK), pt(F, T0, W_FWD)), frame(pt(F, T1, W_FWD), pt(F, T1, W_BACK))):   # the returns
        for k in range(3):
            c = depth * (k + .5) / 3
            lslab(m, f, arch(c, .7, 38.6, 40.7), -.03, .1, "portland-shade")
    ring = lambda d: [pt(F, T0 - d, W_FWD - d), pt(F, T1 + d, W_FWD - d), pt(F, T1 + d, W_BACK + d), pt(F, T0 - d, W_BACK + d)]
    solid(m, [[(*q, z) for q in ring(d)] for d, z in ((-.05, TOWER), (.1, TOWER), (.1, TOWER + .25), (.6, TOWER + .5),
                                                     (.65, TOWER + .6))], "portland")
    prism(m, ring(.05), TOWER + .6, TOWER + .8, "portland")
    prism(m, ring(-.1), TOWER + .8, TOWER + 1.35, "portland-shade")
    prism(m, ring(.08), TOWER + 1.35, TOWER + 1.55, "portland")
    for u, w in ((.4, .4), (4.25, .4), (11.75, .4), (15.6, .4), (.4, depth - .4), (15.6, depth - .4)):
        lathe(m, *pt(Tf, u, w), [(TOWER + 1.55, .42), (TOWER + 2.05, .42)], "portland", 4)
        vase(m, Tf, u, w, TOWER + 2.05)

    # ---- the Piccadilly front ---------------------------------------------------------------------------------------------
    Ff = frame(pt(F, 0, W_FACE), pt(F, L, W_FACE))
    Fp = frame(pt(F, 0, W_FWD), pt(F, L, W_FWD))
    pavilion(m, Fp, 0, PAV)
    range_front(m, Ff, PAV, T0, 7)
    range_front(m, Ff, T1, T1 + 7 * P, 7)
    pavilion(m, Fp, E2 - PAV, E2)
    # the two-storey east bay: a vermiculated arched entrance, a tripartite pedimented window, balustraded parapet
    c2 = (E2 + L) / 2
    rustication(m, Ff, E2, L - .2, PAVE, BAND[0], [(c2 - 1.6, c2 + 1.6)])
    band(m, Ff, E2, L - .2, BAND[0], BAND[1])
    lslab(m, Ff, arch(c2, 1.1, PAVE, 22.9), -.03, .1, "window-dark")
    lslab(m, Ff, archband(c2, 1.12, 1.6, 22.9, 4), -.12, .05, "portland-shade")
    lbox(m, Ff, c2 - 1.6, c2 - 1.12, -.12, .04, PAVE, 22.95, "portland-shade")
    lbox(m, Ff, c2 + 1.12, c2 + 1.6, -.12, .04, PAVE, 22.95, "portland-shade")
    window(m, Ff, c2, 1.5, 27.0, 30.3, "pediment")
    lbox(m, Ff, c2 - 1.7, c2 + 1.7, -.12, .1, 26.0, 26.76, "portland-shade")
    lbox(m, Ff, c2 - 1.2, c2 + 1.2, -2.2, .02, AREA - .1, PAVE, "burlington-paving")          # its landing over the area
    entablature(m, Ff, E2, L - .2)
    balustrade(m, Ff, E2, L - .2, ENT[1], (E2 + .3, c2, L - .5))
    # the area: railings on a parapet wall along the outline's two front edges, the gateway left open
    for a, b in ((A, K), (K, B)):
        f = frame(a, b)
        ua, ub = uw(f, pt(F, T0 - .1, 0))[0], uw(f, pt(F, T1 + .1, 0))[0]
        for s0, s1 in ((0, min(ua, f[6])), (max(ub, 0), f[6])):
            if s1 - s0 > 1:
                railing(m, f, s0 + .05, s1 - .05, PAVE + .45)

    # the west side over Burlington Arcade: the return of the Piccadilly range and the west range's outer face
    wedge = tuple(p["outline"][5])
    west_end = meet((wedge, (A[0] - wedge[0], A[1] - wedge[1])), (pt(F, 0, W_FWD), (F[2], F[3])))
    for a, b, n, tail in ((tuple(p["outline"][4]), wedge, 13, 0.0), (wedge, west_end, 3, .8)):
        f = frame(a, b)
        for k in range(n):
            c = f[6] * (k + .5) / n
            window(m, f, c, .55, 27.2, 30.2, "cornice", False)
            window(m, f, c, .5, 33.4, 35.6, None, False)
        cornice(m, f, .4, f[6] - tail, TOP, .6)
        balustrade(m, f, .4, f[6] - tail, TOP + .8, (.7, f[6] - tail - .3))

    # ---- roofs: slate behind the balustrades ------------------------------------------------------------------------------
    along(m, F, .4, E2 - .4, [(W_FACE + .5, TOP), (W_BACK - .5, TOP), ((W_FACE + W_BACK) / 2, 38.45)], "slate")

    # ---- the courtyard faces ------------------------------------------------------------------------------------------------
    fw = meet((pt(F, 0, W_BACK), (F[2], F[3])), ((22.5, 0), (0, 1)))
    fe = meet((pt(F, 0, W_BACK), (F[2], F[3])), ((xe(0), 0), (2.9, 50)))
    bw, be = (22.5, -4.0), (xe(-4), -4.0)
    Fc = frame(fe, fw)
    skip = sorted(uw(Fc, pt(F, u, W_BACK))[0] for u in (T0, T1))
    plain_front(m, Fc, 0, Fc[6], 10, skip, trim=.65)          # clear of the side ranges' mouldings at the corners
    for f in (frame(fw, bw), frame(be, fe)):
        plain_front(m, f, 0, f[6], 14)
        along(m, f, .4, f[6] - .4, [(.5, TOP), (11.0, TOP), (5.75, 38.3)], "slate")

    # ---- the house: portico, Ionic principal storey, Smirke's alcoves with statues, wings set forward -----------------------
    Pf = frame((14, -4), (-7, -4))
    lbox(m, Pf, .05, 20.95, 0, 4.5, next(feet), COURT + .02, "burlington-paving")
    arches = [(1.5 + 3 * k - .95, 1.5 + 3 * k + .95, 22.6, 23.55) for k in range(7)]
    lslab(m, Pf, arcade(0, 21, COURT + .02, 25.8, arches, 4), 0, 4.5, "portland")
    for k in range(7):
        lbox(m, Pf, 1.5 + 3 * k - .18, 1.5 + 3 * k + .18, -.18, .05, 23.3, 24.2, "portland")   # mask keystones
    cornice(m, Pf, 0, 21, 25.8, .45)
    balustrade(m, Pf, 0, 21, 26.6, [.3, 7.5, 13.5, 20.7])
    lbox(m, Pf, 8.6, 12.4, -.16, .05, 26.85, 27.4, "portland-shade")                          # its blank central panel

    Hc = frame((14, -8.5), (-7, -8.5))
    for k in (2, 3, 4):
        lbox(m, Hc, 1.5 + 3 * k - .75, 1.5 + 3 * k + .75, -.03, .1, COURT, 22.4, "window-dark")   # doors behind the arcade
    band(m, Hc, 0, 21, 25.8, 26.3)
    for k in range(7):
        c = 1.5 + 3 * k
        window(m, Hc, c, .6, 27.2, 30.4, "pediment" if k % 2 == 0 else "segment")
        lslab(m, Hc, arch(c, .78, 33.6, 37.6), -.03, .1, "burlington-niche")
        statue(m, Hc, c, 33.7)
    for k in range(8):
        u = min(max(3 * k, .35), 20.65)
        column(m, Hc, u, 26.3, 31.0)
        column(m, Hc, u, 32.3, 39.9, .3, "burlington-granite")
    entablature(m, Hc, 0, 21, 31.0, 32.3)
    cornice(m, Hc, 0, 21, 40.2)
    balustrade(m, Hc, 0, 21, 41.0, [.3, 6, 15, 20.7])
    for f in (frame((19.5, -4), (14, -4)), frame((-7, -4), (-15.2, -4))):
        c = f[6] / 2
        rustication(m, f, 0, f[6], COURT, BAND[0])
        window(m, f, c, .62, 20.9, 23.6, "cornice")
        band(m, f, 0, f[6], 25.8, 26.3)
        window(m, f, c, 1.0, 27.2, 30.4, "segment")
        for u in (.35, f[6] - .35):
            lbox(m, f, u - .3, u + .3, -.12, .05, 26.3, 37.9, "portland")
        lbox(m, f, c - 1.7, c + 1.7, -.03, .1, 33.0, 37.2, "window-dark")                     # the pink granite loggia
        for u in (c - .85, c + .85):
            column(m, f, u, 32.6, 37.6, .22, "burlington-granite")
        cornice(m, f, 0, f[6], 38.4)
        balustrade(m, f, 0, f[6], 39.2, (.3, f[6] - .3))

    # ---- roof lanterns: the house's back and the top-lit galleries ----------------------------------------------------------
    for x0, x1, y0, y1, z0, z1, z2, inset in ((-5, 12, -29.5, -23.5, 40.1, 43.0, 44.7, 2.5),
                                             (-4, 8, -51, -41, 37.4, 42.0, 45.8, 4.5),
                                             (-21, -6, -52, -38, 37.4, 38.3, 39.6, 1.5),
                                             (10, 33, -50, -42, 37.4, 38.3, 40.0, 2.0)):
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        ri = [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]
        prism(m, r, z0, z1, "lead-dark")
        solid(m, [[(*q, z1 - .02) for q in r], [(*q, z2) for q in ri]], "lead")
    return m


MODELS = {"burlington-house": burlington_house}
