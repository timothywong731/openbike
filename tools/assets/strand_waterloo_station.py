"""Waterloo station (OSM way 4245075): the Victory Arch (Historic England 1063898, grade II; J R Scott, 1919-22), the Edwardian Baroque
stone office range along the concourse, the concourse roof, the transverse ridge-and-furrow train-shed roof over the main platforms,
the platform canopies beyond it and the curved glazed shed over the western platforms.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_waterloo_station.py

The list entry: the Victory Arch, the station's main foot entrance at the head of a flight of steps, a triumphal arch some three storeys
and attic high on a butterfly plan, heavy rustication in the centre, a glazed arch set with a clock in a sunburst, a balustraded parapet
with the attic behind, two sculpture groups (Bellona, 1914, and Peace, 1918) and Britannia on the roof; its link to the rest of the
front a three-bay section with a recessed centre and a giant order. The war memorial's name plaques and the company's lettering are
left out (no lettering), the groups and Britannia are plain masses, and the steps and their lamp pylons stand outside the footprint.

Heights from the EA LiDAR 1 m DSM and DTM: the street 3.5-4.5 m OD, the platform and concourse deck 10.3 (the DSM over the open deck
between the sheds); the office range's balustrade 29.7 at its ends and 34.0 beside the arch; the arch's attic 37.0 behind, 39.0 at its
front (the LiDAR attic sits about 4 m north of the footprint's projecting bay: the arch is centred on the bay); the train shed's 9
transverse ridges (across the platforms, along the frame's y) 29.6 over furrows 25.6, 18.4 m apart, square to the platforms north of
y = -5 and square to the south-east flank wall south of it; the concourse roof's ridges 27.3 over 25.5, 8.4 m apart, square to the front; the western shed
rising from 14.5 on its inner side to 21.8 over the old international platforms and 24.8 along the north side, with a lean-to under
17.6 outside it; the platform canopies 14.6. The survey's 47.8 m top is the neighbouring tower's edge, not the station. Storey heights,
bay pitch, the arch's opening and the concourse floor at the arch (the deck) are read from the list entry and look-only photographs.

Frame: the survey's (x across, y along bearing 300.4 deg): +x is north-north-east (the arch and Mepham Street), +y west-north-west,
the platforms run along x and end in the canopies at x < -64. Every wall stands on the OSM outline or inside it (the arch and the links
on their chords); the podium's rustication stands 8-11 cm proud, the giant columns, cornices and the arch's ring and groups at most
0.6 m, all of them over 6 m above the ground. The nearest rideable road (Waterloo Road) is 33 m off.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import Edge, KitMesh, bays, build, edges, offset, prism, rect, solid  # noqa: F401

NAME = "waterloo-station"
OSM = 4245075
FINISH = {"brick": "8f6f5c", "roof": "a8a095", "arch-deep": "6f685e", "sculpt": "c9bea9", "clock": "e6dfcc",
          "bronze": "7d6a4c"}
DECK = 10.3                                     # the platforms and the concourse (DSM over the open deck)
ESE = ((-79.6, -94.7), (100.0, -129.2))         # the south-east flank wall, straight
AX = (0.1887, 0.9820)                           # the southern roof's ridges, square to the flank wall
KINK = -5.0                                     # where the ridges turn square to the platforms
XC = 105.8                                      # the train shed's east side north of KINK (the concourse beyond)

# the office range along the concourse, south-east to north-west: (front points, inner points back) per section, from the OSM outline
# (front) and the DSM (the inner face over the concourse roof)
R0, R1, R2, R3 = (106.0, -116.5), (120.0, -91.6), (134.5, -48.0), (139.5, -27.6)
R4, R5, R6, R7 = (138.0, -9.0), (128.7, 26.0), (119.3, 61.1), (115.5, 79.5)
NW_IN = [(104.5, 87.0), (111.0, 86.5)]
FRONT_A = [(104.2, -129.9), (115.3, -132.5), (118.7, -132.9), (120.3, -131.9), (122.4, -128.2), (123.0, -123.4), (125.0, -117.7),
           (128.7, -108.5), (134.0, -96.9), (144.3, -67.0), (147.4, -59.4), (150.2, -60.4), (152.4, -53.3), (150.9, -53.0)]
B_CHORD = ((150.9, -53.0), (154.8, -30.2))
ARCH = [(154.8, -30.2), (156.3, -30.3), (155.5, -6.2), (153.7, -6.3)]
D_CHORD = ((153.7, -6.3), (143.1, 30.2))
FRONT_E = [(143.1, 30.2), (138.8, 46.4), (131.7, 72.7), (133.1, 73.2), (131.0, 81.5), (130.5, 83.3), (125.2, 84.6), (123.5, 87.7),
           (121.1, 92.2), (116.5, 102.2), (118.4, 115.2), (103.1, 114.7), (101.6, 99.8)]
CONC_N = [(95.8, 100.6), (91.2, 101.3), (87.2, 101.9), (87.6, 104.3), (76.2, 105.2), (76.2, 57.5)]
# the platform canopies' fingers (OSM)
FINGERS = [
    [(-64.5, -1.3), (-80.1, -3.4), (-99.2, -7.5), (-113.6, -11.6), (-121.7, -14.3), (-120.5, -21.2), (-106.5, -19.4), (-85.7, -17.5),
     (-65.9, -16.3)],
    [(-67.2, -23.4), (-81.2, -24.0), (-95.3, -25.1), (-111.3, -26.8), (-124.3, -28.9), (-123.8, -32.7), (-112.1, -31.8),
     (-95.6, -31.1), (-78.3, -30.6), (-68.5, -30.7)],
    [(-64.1, 28.2), (-75.6, 26.3), (-85.7, 23.9), (-97.6, 20.3), (-108.2, 16.6), (-118.9, 12.1), (-117.2, 8.2), (-106.7, 12.2),
     (-99.3, 14.6), (-87.2, 17.8), (-78.8, 19.5), (-69.0, 20.9), (-63.8, 21.4)],
    [(-63.6, 14.7), (-74.0, 13.3), (-85.5, 10.9), (-96.2, 8.2), (-107.4, 4.5), (-118.7, 0.2), (-116.4, -5.2), (-105.0, -1.8),
     (-92.6, 1.3), (-79.8, 4.0), (-69.4, 5.5), (-63.7, 6.0)]]
SHED_W = [(-64.1, 28.2), (-63.8, 20.0), (-63.6, 14.7), (-63.7, 6.0), (-64.3, 0.8), (-64.5, -1.3), (-65.9, -16.3), (-66.2, -18.4),
          (-67.2, -23.4), (-68.5, -30.7)]
# the western shed: its inner (low) side and the OSM outline outside it, tail to east end
WEST_IN = [(-277.5, -56.2), (-255.8, -43.2), (-236.6, -32.2), (-145.7, 19.7), (-105.7, 40.3), (-64.9, 51.8), (-30.0, 56.0),
           (13.0, 58.5), (45.0, 60.5), (75.9, 62.0)]
WEST_OUT = [(-295.4, -26.4), (-287.1, -20.8), (-278.4, -15.4), (-269.5, -10.1), (-260.9, -5.1), (-247.9, 2.5), (-240.4, 6.5),
            (-221.1, 17.5), (-207.8, 25.0), (-199.0, 29.9), (-190.1, 34.9), (-181.7, 39.8), (-173.3, 45.1), (-125.7, 78.3),
            (-119.6, 82.5), (-97.6, 93.7), (-78.3, 100.8), (-57.3, 107.0), (-30.2, 111.8), (-7.9, 113.8), (35.3, 111.0), (60.1, 108.7),
            (76.2, 107.2)]


# ---- plane helpers ----------------------------------------------------------------------------------------------------------------
def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def meet(p, d, q, e):
    """Where the line p + t d meets the line q + s e: t."""
    return cross((q[0] - p[0], q[1] - p[1]), e) / cross(d, e)


def hit(p, d, line):
    """The nearest crossing ahead of p along d with a polyline."""
    best = None
    for a, b in zip(line, line[1:]):
        e = (b[0] - a[0], b[1] - a[1])
        if abs(cross(d, e)) < 1e-9:
            continue
        t, s = meet(p, d, a, e), meet(a, e, p, d)
        if t > 0 and 0 <= s <= 1 and (best is None or t < best):
            best = t
    return (p[0] + d[0] * best, p[1] + d[1] * best)


def interp(pts, y):
    """x on a polyline at y, its points in rising y."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y <= y1:
            return x0 + (x1 - x0) * max(0.0, (y - y0)) / (y1 - y0)
    return pts[-1][0]


def x_c(y):
    """The train shed's east side (the concourse's west side) at y."""
    return XC if y >= KINK else XC + AX[0] / AX[1] * (y - KINK)


def onto_flank(p):
    """Where the line from p down the southern ridges' direction meets the flank wall's line."""
    t = meet(p, (-AX[0], -AX[1]), ESE[0], (ESE[1][0] - ESE[0][0], ESE[1][1] - ESE[0][1]))
    return t, (p[0] - AX[0] * t, p[1] - AX[1] * t)


C_SE = onto_flank((XC, KINK))[1]                                          # the shed's and the concourse's corner on the flank
RANGE_IN = [FRONT_A[0], R0, R1, R2, R3, R4, R5, R6, R7] + NW_IN[::-1] + [FRONT_E[-1]]   # rising y


def x_r(y):
    return interp(RANGE_IN, y)


def rows_for(site, E, rows, width, pitch=4.0, lo=0.0, hi=None):
    """Windows on an edge between u lo and hi, in the given rows, wherever the row clears the ground in front by 2.3 m."""
    g = E.ground(site)
    hi = E.L if hi is None else hi
    return [(lo + u, z0, z1, width) for z0, z1 in rows if z0 - .16 >= g + 2.3 for u in spots(hi - lo, pitch)]


def spots(L, pitch, margin=.5):
    """Window centres along a wall: about pitch apart, evenly spread, at least one on any wall 2.6 m long."""
    n = max(1 if L >= 2.6 else 0, round((L - 2 * margin) / pitch))
    return [margin + (L - 2 * margin) * (k + .5) / n for k in range(n)]


def inset(rings, d=.05):
    """A loft's end rings drawn d in toward their neighbours, so its end caps never lie in another solid's caps."""
    def toward(r, q):
        return [tuple(a + (b - a) * d / max(1e-9, math.dist(p, q_)) for a, b in zip(p, q_)) for p, q_ in zip(r, q)]
    return [toward(rings[0], rings[1])] + rings[1:-1] + [toward(rings[-1], rings[-2])]


# ---- the train sheds --------------------------------------------------------------------------------------------------------------
def ridged(m, rings_at, sec, color, glass, lo=.35, hi=.7):
    """A ridge's solid and a glazed strip on each slope: sec is its (across, z) section, rings_at(s, z) its stations' points."""
    solid(m, [[pt(s, z) for s, z in sec] for pt in rings_at], color)
    if glass is None:
        return
    hw, z0, z1 = sec[2][0], sec[2][1], max(z for _, z in sec)
    zs = lambda s: z1 - (z1 - z0) * abs(s) / hw
    for side in (-1, 1):
        a, b = side * hw * (1 - hi), side * hw * (1 - lo)
        strip = [(a, zs(a) + .06), (b, zs(b) + .06), (b, zs(b) - .05), (a, zs(a) - .05)]
        solid(m, inset([[pt(s, z) for s, z in strip] for pt in rings_at]), glass, True)


def train_shed(site, m):
    """The main shed: the roof deck on the flank wall and columns, its transverse ridges over the platforms."""
    shed = [ESE[0], C_SE, (XC, KINK), (XC, 57.5), (13.6, 57.5), (13.6, 44.0), (-64.7, 44.0)] + SHED_W
    prism(m, shed, 21.5, 25.45, "roof")
    flank = Edge(ESE[0], C_SE)
    flank.box(m, .02, flank.L - .02, -.6, .02, site.lowest([flank.a, flank.b]) - .28, 21.7, "brick")
    for u in bays(flank.L, 9.2, 4.0):
        flank.arched(m, u, 12.5, 18.0, 3.6, -.2, .06, "glass", 4, True)
    flank.box(m, -.1, flank.L + .1, -.15, .16, 20.6, 21.6, "st-shade")
    for x in range(-58, 14, 18):                                         # columns along the open sides
        rect(m, x, 43.4, .35, .35, DECK - .1, 21.6, 0, "lead")
    for x in range(22, 104, 18):
        rect(m, x, 56.9, .35, .35, DECK - .1, 21.6, 0, "lead")
    for a, b in zip(SHED_W[::3], SHED_W[3::3]):
        E = Edge(a, b)
        x, y = E.at(E.L / 2, -.6)
        rect(m, x, y, .35, .35, DECK - .1, 21.6, 0, "lead")
    # the ridges: 9 of them 18.4 m apart, square to the platforms north of KINK and turning square to the flank wall south of it
    hw = 9.18
    sec = [(-hw, 25.3), (hw, 25.3), (hw, 25.56), (0.0, 29.6), (-hw, 25.56)]
    c2 = (AX[1], -AX[0])
    for k in range(-3, 6):
        xk = 4.4 + 18.4 * k
        top = 43.9 if k <= 0 else 57.4
        a0 = (xk, KINK)
        t_end = onto_flank(a0)[0] - .3
        foot = (a0[0] - AX[0] * t_end, a0[1] - AX[1] * t_end)

        def mitre(s, z, a0=a0):
            t1 = meet((a0[0] + s, a0[1]), (0.0, 1.0), (a0[0] + s * c2[0], a0[1] + s * c2[1]), AX)
            return (a0[0] + s, a0[1] + t1, z)
        rings_at = [lambda s, z, xk=xk, top=top: (xk + s, top, z), mitre,
                    lambda s, z, f=foot: (f[0] + s * c2[0], f[1] + s * c2[1], z)]
        ridged(m, rings_at, sec, "roof", "glass")


def concourse(site, m):
    """The concourse between the shed and the office range: its body and its ridges square to the front."""
    poly = [C_SE, FRONT_A[0], R0, R1, R2, R3, R4, R5, R6, R7] + NW_IN[::-1] + [FRONT_E[-1]] + CONC_N + [(XC, 57.5), (XC, KINK)]
    prism(m, poly, site.lowest(poly) - .35, 25.42, "st-shade")
    hw = 4.18
    sec = [(-hw, 25.3), (hw, 25.3), (hw, 25.5), (0.0, 27.3), (-hw, 25.5)]
    for n in range(-22, 4):
        yc = 66.4 + 8.4 * n
        span = (yc - hw, yc + hw)
        x0 = (76.3 if span[0] > 57.5 else max(x_c(span[0]), x_c(span[1]))) + .1
        x1 = max(x_r(span[0]), x_r(yc), x_r(span[1])) + .3
        rings_at = [lambda s, z, x=x0, yc=yc: (x, yc + s, z), lambda s, z, x=x1, yc=yc: (x, yc + s, z)]
        ridged(m, rings_at, sec, "roof", None)                             # its glazing is too small to read from the street


def west_shed(site, m):
    """The curved shed over the western platforms: an asymmetric glazed arch rising to its outer side, a lean-to outside it."""
    pts = []
    for a, b in zip(WEST_IN, WEST_IN[1:]):                               # stations about 12 m apart along the inner side
        n = max(1, round(math.dist(a, b) / 12))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    pts.append(WEST_IN[-1])
    stations = []
    for i, p in enumerate(pts):
        if i == 0:
            o = WEST_OUT[0]
        elif i == len(pts) - 1:
            o = (75.95, 107.15)
        else:
            d = (pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1])
            L = math.hypot(*d)
            o = hit(p, (-d[1] / L, d[0] / L), WEST_OUT)
        pk = 21.8 + 3.0 * min(1.0, max(0.0, (p[0] + 105) / 65))
        stations.append((p, o, pk))
    zb = DECK - .25
    prof = lambda pk: [(0, zb), (0, 14.5), (.2, 14.5 + .5 * (pk - 14.5)), (.4, 14.5 + .82 * (pk - 14.5)),
                       (.55, 14.5 + .96 * (pk - 14.5)), (.66, pk), (.8, pk - 1.3), (.8, 17.6), (1, 17.2), (1, zb)]
    at = lambda p, o, t, z: (p[0] + (o[0] - p[0]) * t, p[1] + (o[1] - p[1]) * t, z)
    solid(m, [[at(p, o, t, z) for t, z in prof(pk)] for p, o, pk in stations], "lead")
    glaze = []
    for p, o, pk in stations:
        pr = dict((t, z) for t, z in prof(pk)[2:7])
        zt = {.4: pr[.4], .55: pr[.55], .66: pk, .78: pk - 1.3 * .12 / .14}
        glaze.append([at(p, o, t, zt[t] + .07) for t in (.4, .55, .66, .78)] + [at(p, o, t, zt[t] - .05) for t in (.78, .66, .55, .4)])
    solid(m, inset(glaze), "glass", True)
    for i in range(2, len(stations) - 1, 3):                              # the arched ribs over the glazing
        p, o, pk = stations[i]
        arc = [(.01, 14.5 + .025 * (pk - 14.5))] + prof(pk)[2:6] + [(.79, pk - 1.3 * .13 / .14)]   # clear of the end walls
        q = [at(p, o, t, z + .25) for t, z in arc] + [at(p, o, t, z - .1) for t, z in arc[::-1]]
        d = (o[1] - p[1], p[0] - o[0])
        L = math.hypot(*d)
        sh = (d[0] / L * .2, d[1] / L * .2)
        solid(m, [[(x - sh[0], y - sh[1], z) for x, y, z in q], [(x + sh[0], y + sh[1], z) for x, y, z in q]], "lead")


def canopies(site, m):
    """The platform canopies beyond the shed's west end, on posts."""
    for i, f in enumerate(FINGERS):
        prism(m, f, 13.8 + .013 * i, 14.6, "lead")
        root = ((f[0][0] + f[-1][0]) / 2, (f[0][1] + f[-1][1]) / 2)
        tip = min(range(len(f)), key=lambda j: f[j][0])
        tip = ((f[tip][0] + f[tip + 1][0]) / 2, (f[tip][1] + f[tip + 1][1]) / 2) if f[tip + 1][0] < f[tip - 1][0] else \
            ((f[tip][0] + f[tip - 1][0]) / 2, (f[tip][1] + f[tip - 1][1]) / 2)
        for t in (.2, .55, .88):
            rect(m, root[0] + (tip[0] - root[0]) * t, root[1] + (tip[1] - root[1]) * t, .18, .18, DECK - .1, 13.9, 0, "lead")


# ---- the office range and the Victory Arch ----------------------------------------------------------------------------------------
UPPER = [(14.6, 17.2), (18.4, 21.0), (22.2, 24.8)]


def section(site, m, i, poly, body, cornice, top):
    """A section of the range: rusticated podium, string course, body, cornice and balustraded parapet over the attic."""
    j = .011 * i
    base = site.lowest(poly) - .3 - .01 * i
    prism(m, poly, base, body, "st")
    prism(m, offset(poly, .08), base + .02, 13.5 + j, "st-shade")
    for z in (5.6, 7.2, 8.8, 10.4, 12.0):
        prism(m, offset(poly, .1), z + j, z + .1 + j, "st-deep")
    prism(m, offset(poly, .2), 13.45 + j, 13.85 + j, "st-light")
    prism(m, offset(poly, .45), cornice + j, cornice + .7 + j, "st-light")
    prism(m, offset(poly, .12), cornice + .6 + j, top + j, "st-light")


def plain_range(site, m, i, front, inner, top):
    """The plain sections (balustrade 29.7): windows over the podium on every front edge."""
    poly = front + inner
    section(site, m, i, poly, top - .3, 26.5, top)
    for E in edges(front)[:-1]:
        if E.L < 3:
            continue
        for u, z0, z1, w in rows_for(site, E, [(10.9, 12.9)] + UPPER, 1.5):
            E.window(m, u, z0, z1, w, w=.08 if z0 < 13 else 0.0, head=z0 == 14.6)


def giant(site, m, i, chord, inner, first):
    """A three-bay link beside the arch, its centre bay recessed 1.2 m between two giant columns, and the plain bays beyond it."""
    E = Edge(*chord)
    g0 = 0.0 if first else E.L - 14.0                                        # the giant section's start along the chord
    c0, c1 = g0 + 14.0 / 3, g0 + 28.0 / 3
    poly = [E.a, E.at(c0), E.at(c0, -1.2), E.at(c1, -1.2), E.at(c1), E.b] + inner
    section(site, m, i, poly, 33.7, 30.6, 34.0)
    for u in (c0 + .9, c1 - .9):
        E.column(m, u, -.5, 13.5, 28.9, .72)
    for u in (g0 + .6, g0 + 14.0 - .6):
        E.box(m, u - .5, u + .5, -.05, .24, 13.87, 28.95, "st-light")     # pilasters at the outer bays' ends
    E.box(m, g0 - .2, g0 + 14.2, -.1, .5, 28.88, 30.62, "st-light")        # the entablature
    rows = [(14.6, 17.2), (18.4, 21.0), (22.2, 24.8), (25.6, 27.9)]
    R = Edge(E.at(c0, -1.2), E.at(c1, -1.2))
    for z0, z1 in rows:
        for u in (g0 + 7.0 / 3, g0 + 14.0 - 7.0 / 3):
            E.window(m, u, z0, z1, 1.7, head=z0 == 14.6)
        R.window(m, R.L / 2, z0, z1, 1.3, head=z0 == 14.6)
    a, b = (14.0, E.L) if first else (0.0, E.L - 14.0)
    for u, z0, z1, w in rows_for(site, E, [(10.9, 12.9)] + rows, 1.5, lo=a, hi=b):
        E.window(m, u, z0, z1, w, w=.08 if z0 < 13 else 0.0, head=z0 == 14.6)
    E.box(m, c0 + .02, c1 - .02, -1.25, .11, site.lowest(poly) - .25, 13.47, "st-shade")   # the recess starts over the podium
    for u, w in ((g0 + 7.0 / 3, .08), (g0 + 7.0, .11), (g0 + 14.0 - 7.0 / 3, .08)):
        E.window(m, u, 10.9, 12.9, 1.5, head=False, w=w)


def victory_arch(site, m, i):
    """The Victory Arch on the footprint's projecting bay (its chord): the rusticated centre, the glazed arch with the clock in its
    sunburst, the groups on the piers, the cornice and balustrade, the attic and Britannia."""
    poly = ARCH + [R4, R3]
    section(site, m, i, poly, 33.6, 30.6, 34.0 - .03)
    E = Edge(ARCH[1], ARCH[2])
    uc, zs, half = E.L / 2, 19.4, 4.3
    E.arched(m, uc, DECK, zs, 2 * half, -.1, .14, "arch-deep", 8)          # the opening at the head of the steps
    E.arched(m, uc, zs - .7, zs, 7.6, -.05, .2, "glass", 8, True)          # its glazed head
    xc, zc = uc, zs + .75
    for a in (15, 40, 65, 90, 115, 140, 165):                               # the sunburst's bars
        r0, r1, t = 1.45, 3.75, math.radians(a)
        c, s, n = math.cos(t), math.sin(t), .07
        E.slab(m, [(xc + c * r0 - s * n, zc + s * r0 + c * n), (xc + c * r0 + s * n, zc + s * r0 - c * n),
                   (xc + c * r1 + s * n, zc + s * r1 - c * n), (xc + c * r1 - s * n, zc + s * r1 + c * n)], .15, .25, "st-shade")
    disc = lambda r: [(xc + r * math.cos(math.tau * k / 12), zc + r * math.sin(math.tau * k / 12)) for k in range(12)]
    E.slab(m, disc(1.45), .16, .28, "bronze")
    E.slab(m, disc(1.22), .2, .32, "clock")
    E.slab(m, [(xc - .06, zc), (xc + .06, zc), (xc + .06, zc + .9), (xc - .06, zc + .9)], .3, .35, "iron")
    E.slab(m, [(xc, zc - .06), (xc + .65, zc - .06), (xc + .65, zc + .06), (xc, zc + .06)], .3, .36, "iron")
    E.ring_arch(m, uc, zs, half - .05, half + 1.0, -.05, .22, "st-light", 8)
    E.box(m, uc - .6, uc + .6, -.08, .34, zs + half - .3, zs + half + 1.5, "st-light")   # the keystone
    pier = uc - half - 1.05
    for z in [13.9 + .9 * k for k in range(13)]:                           # the heavy rustication either side
        if z + .18 > zs + half + 1.1:
            break
        for a, b in ((.4, pier), (E.L - pier, E.L - .4)):
            E.box(m, a, b, -.05, .14, z, z + .18, "st-deep")
    E.box(m, .2, E.L - .2, -.05, .3, 25.3, 26.3, "st-light")               # the entablature over the arch
    E.box(m, uc - 5.2, uc + 5.2, -.05, .09, 26.7, 29.9, "st-shade")        # the dedication panel, left plain
    for u in ((.4 + pier) / 2, E.L - (.4 + pier) / 2):                      # Bellona (1914) and Peace (1918): plain masses
        E.box(m, u - 1.6, u + 1.6, -.1, .5, 16.4, 17.6, "st-shade")
        x, y = E.at(u, .0)
        m.lathe(x, y, [(17.57, .85), (18.5, .85), (18.7, .6), (20.3, .5), (20.6, .3), (21.3, .28), (21.45, .1)], "sculpt", 8)
        x, y = E.at(u + (1.0 if u < uc else -1.0), .05)
        m.lathe(x, y, [(17.55, .55), (18.7, .5), (19.6, .3), (20.0, .18)], "sculpt", 6)
        x, y = E.at(u - (1.0 if u < uc else -1.0), .05)
        m.lathe(x, y, [(17.53, .6), (18.4, .52), (19.0, .25)], "sculpt", 6)
    E.box(m, .8, E.L - .8, -7.0, -1.4, 33.5, 39.0, "st")                   # the attic, behind the balustrade
    E.box(m, .6, E.L - .6, -7.1, -1.25, 38.4, 38.85, "st-light")
    E.box(m, 3.3, 20.8, -15.5, -6.9, 33.4, 37.0, "st-shade")
    E.box(m, uc - 1.9, uc + 1.9, -1.6, -.1, 33.9, 35.3, "st-shade")        # Britannia on her pedestal: a plain mass
    x, y = E.at(uc, -.9)
    m.lathe(x, y, [(35.25, 1.15), (36.4, 1.1), (36.6, .75), (38.0, .6), (38.3, .36), (39.1, .32), (39.25, .12)], "sculpt", 8)
    E.box(m, uc + .7, uc + 1.8, -1.2, -.8, 35.3, 37.2, "sculpt")
    p, q = E.at(uc - .45, -.9), E.at(uc - 1.2, -.75)
    m.beam((*p, 38.3), (*q, 40.4), .16, "sculpt", 6)
    m.lathe(*q, [(40.3, .25), (40.75, .32), (41.0, .06)], "bronze", 6)


def office_range(site, m):
    plain_range(site, m, 0, FRONT_A, [R2, R1, R0], 29.7)
    giant(site, m, 1, B_CHORD, [R3, R2], False)
    victory_arch(site, m, 2)
    giant(site, m, 3, D_CHORD, [R5, R4], True)
    plain_range(site, m, 4, FRONT_E, NW_IN + [R7, R6, R5], 29.7 + .02)


def make(site):
    m = KitMesh()
    ring = site.footprint(OSM, .2)
    fronts = [Edge(*B_CHORD), Edge(ARCH[1], ARCH[2]), Edge(*D_CHORD)]       # the range stands on these chords: none of the
    ahead = lambda p, E: .1 < (p[0] - E.a[0]) * E.d[0] + (p[1] - E.a[1]) * E.d[1] < E.L - .1 and \
        (p[0] - E.a[0]) * E.n[0] + (p[1] - E.a[1]) * E.n[1] > .1                        # viaduct in front of them
    ring = [p for p in ring if not any(ahead(p, E) for E in fronts)]
    prism(m, offset(ring, -.4), site.lowest(ring) - .2, DECK, "brick")    # the viaduct under the platforms and the concourse
    train_shed(site, m)
    concourse(site, m)
    west_shed(site, m)
    canopies(site, m)
    office_range(site, m)
    return m


if __name__ == "__main__":
    build(NAME, make, 15000, FINISH)
