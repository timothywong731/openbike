"""The Church of St Mary, Cable Street, Shadwell (Historic England 1096892, grade II): F. and H. Francis, consecrated 1850, Kentish
ragstone, Early English; "southern tower and spire form a prominent landmark in this area and the church occupies a corner site".
Built here: the clerestoried nave under a steep slate roof with coped gables, lean-to north and south aisles of buttressed bays with
two-light windows, the gabled west bay of the south aisle with its three-light window, the lower chancel to the east, and the tower at
the east end of the south aisle, on the Cable Street front: three stages with angle buttresses, a roundel and a lancet in the middle
stage, paired louvred belfry lancets under hood moulds, a corbelled parapet with four octagonal pinnacles, and the octagonal stone
spire with two tiers of gabled lucarnes, two bands and a cross. The west front, seen down Cable Street from the west: the gabled nave
end with its doorway, a four-light window and a roundel between corner buttresses.
Sources: the list entry (britishlistedbuildings.co.uk mirror of 1096892), look-only Commons photographs "Shadwell, Church of St Mary,
Cable Street - geograph.org.uk - 7709486" and "St Mary's, Cable Street, Shadwell - geograph.org.uk - 7209084" (CC BY-SA 2.0), the OSM
outline (way 192357239) and the EA LiDAR 1 m DSM/DTM (OGL v3) over it. The DSM top (53.59 m OD) stands on the tower, at the outline's
south-east corner, so it is the spire's tip, not a neighbour or a tree: no TOPS; the cross ends 0.9 m over it (a 1 m grid under-samples
a thin tip). DSM heights (the OSM outline sits about 1 m east and 1.5 m south of the LiDAR's building): the nave's ridge 30-30.5 m OD,
the clerestory's eaves about 25, the aisles' lean-to roofs 19.5-21 either side, the chancel's ridge about 26.5 east of the nave, the
tower about 6 m square; the photographs put its parapet at 0.57 of the height to the tip, the belfry's string at 0.72 of the parapet.
Frame: +y is Cable Street (the front, OSM A-B), +x west. The church's axis runs along x: the chancel at -x, the tower at the south-east
corner (-x, +y). The street front stands 3.2-4.1 m from the route's centreline (y 13.3); the tower's buttresses, the outermost parts,
reach y 10.8, 2.5 m from it (the lane is 1.9).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, ccw, lathe, pointed, prism, rod, solid
from urban import KitMesh

FINISH = {"smc-rag": "b2a78e", "smc-dress": "d6cab0", "smc-spire": "a89f8b", "smc-roof": "7a675d", "smc-louvre": "4a433e",
          "smc-plinth": "9a907b", "smc-iron": "1c1b20"}
INSCRIPTIONS = {}

RAG, DRESS, SPIRE, ROOF, LOUVRE, PLINTH, IRON = "smc-rag", "smc-dress", "smc-spire", "smc-roof", "smc-louvre", "smc-plinth", "smc-iron"
PANE, DOOR = "window-dark", "wood-dark"

YS, YN = 4.4, -5.35          # the arcade lines: the aisles' inner sides (the nave's walls stand 0.3 beyond, buried in the aisles)
XT, YT = -9.8, 3.8           # the tower's west and north faces (before its 5 cm skin)
XE, XC = -10.6, -10.3        # the nave's east gable; the chancel's west end, buried in the nave
AISLE, LEAN = 19.6, 21.6     # the aisles' wall tops and the lean-to roofs' heads against the clerestory (DSM 19.5-21)
CLER, RIDGE = 25.2, 30.5     # the nave's eaves and ridge (DSM ridge 30-30.5, the survey's eaves 25.37)
CH_EAVES, CH_RIDGE = 22.0, 26.8   # the chancel (DSM about 26.5 at its ridge)
GA = 22.5                    # the south aisle's west gable: its ridge, under the clerestory's sills
TOP = 35.2                   # the tower's parapet
TIP = 53.8                   # the spire's stone tip; the finial and cross reach 54.45 (DSM top 53.59)
ROOF_T, ROOF_O = .28, .35    # the roofs' thickness and their eaves' overhang
BAYS = [-9.8 + 4.16 * j for j in range(6)]   # the aisles' bay lines; the last (11.0) is the west gabled bay's east side


def offset(pts, d):
    """A counter-clockwise outline grown d outward (mitred)."""
    out = []
    for i, q in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n1 = (q[1] - a[1], -(q[0] - a[0]))
        n2 = (b[1] - q[1], -(b[0] - q[0]))
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((q[0] + (n1[0] + n2[0]) * k, q[1] + (n1[1] + n2[1]) * k))
    return out


def rect(t0, t1, z0, z1):
    return [(t0, z0), (t1, z0), (t1, z1), (t0, z1)]


def arch(t0, t1, z0, zs, za, steps=4):
    return [(t0, z0), (t1, z0), (t1, zs)] + pointed(t0, t1, zs, za, steps)[::-1] + [(t0, zs)]


def disc(tc, zc, r, sides=12):
    return [(tc + r * math.cos(i * math.tau / sides), zc + r * math.sin(i * math.tau / sides)) for i in range(sides)]


def gable(lo, hi, ridge, eaves, over=0.0):
    """A symmetric gable's top line over lo..hi, the ridge at the middle, the eaves height where the walls stand (lo, hi), carried
    on over the overhang: [(u, z)] for the two eaves and the ridge."""
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    slope = (ridge - eaves) / half
    return [(lo - over, eaves - slope * over), (mid, ridge), (hi + over, eaves - slope * over)], slope, mid


def st_mary_cable_street(p):
    out = ccw([tuple(q) for q in p["outline"]])
    A, B, C, D, E, F = out          # front west, front east, east end north, the notch, back east, back west
    g, base = p["ground"], p["ground_min"] - .3
    m = KitMesh()
    k, kb = [0], [0]

    def foot():   # every part's own base, a few mm apart, so no two bottoms are coplanar
        k[0] += 1
        return base - .004 * k[0]

    def line(P, Q, axis):   # the outline edge PQ as a function of x (axis 0) or of y (axis 1)
        return lambda v: P[1 - axis] + (v - P[axis]) * (Q[1 - axis] - P[1 - axis]) / (Q[axis] - P[axis])

    yf, yb, yn = line(A, B, 0), line(E, F, 0), line(C, D, 0)     # the front, the back, the chancel's north wall: y at x
    xw, xe, xde = line(F, A, 1), line(B, C, 1), line(D, E, 1)    # the west end, the east end, the north aisle's east end: x at y

    def onface(c, d, nn, poly, s0, s1, color):
        """A (t, z) outline on a wall through c along d, outward nn, extruded from s0 to s1 off the wall (each part's hidden back
        1.5 mm deeper than the last, in a cycle of seven: overlapping parts are made one after another)."""
        kb[0] += 1
        s0 -= .0015 * (kb[0] % 7)
        solid(m, [[(c[0] + d[0] * t + nn[0] * s, c[1] + d[1] * t + nn[1] * s, z) for t, z in poly] for s in (s0, s1)], color)

    def wall(P, Q):
        """The wall from P to Q of a counter-clockwise outline: start, direction, outward normal."""
        length = math.dist(P, Q)
        d = ((Q[0] - P[0]) / length, (Q[1] - P[1]) / length)
        return P, d, (d[1], -d[0])

    def at(w, q):
        """The distance along wall w to the foot of point q."""
        c, d, _ = w
        return (q[0] - c[0]) * d[0] + (q[1] - c[1]) * d[1]

    def window(w, tc, wd, z0, zs, za, lights=2, s=0.0):
        """A pointed window: a dressed surround, dark glass, dressed mullions (s: the wall face's offset from w's line)."""
        onface(*w, arch(tc - wd / 2 - .16, tc + wd / 2 + .16, z0 - .18, zs, za + .16), s - .06, s + .05, DRESS)
        onface(*w, arch(tc - wd / 2, tc + wd / 2, z0, zs, za), s - .06, s + .08, PANE)
        for i in range(1, lights):
            t = tc - wd / 2 + wd * i / lights
            onface(*w, rect(t - .05, t + .05, z0 - .05, za - .3), s - .06, s + .1, DRESS)

    def buttress(w, tc, stages, s=0.0):
        """A stepped buttress: stages of (top, reach, half width), each with a sloped dressed weathering on top."""
        c, d, nn = w
        z0 = foot()
        for top, reach, half in stages:
            onface(*w, rect(tc - half, tc + half, z0, top), s - .1, s + reach, RAG)
            kb[0] += 1
            b0 = s - .1 - .0015 * (kb[0] % 7)
            sec = [(b0, top - .03), (s + reach + .04, top - .03), (s + reach + .04, top + .05), (b0, top + .05 + reach * .9)]
            solid(m, [[(c[0] + d[0] * t + nn[0] * a, c[1] + d[1] * t + nn[1] * a, z) for a, z in sec]
                      for t in (tc - half - .03, tc + half + .03)], DRESS)
            z0 = top - .3

    def cross(x, y, z, axis=(0.0, 1.0), h=1.1, r=.07):
        rod(m, (x, y, z - .3), (x, y, z + h), r, IRON)
        a = z + h * .62
        rod(m, (x - axis[0] * h * .32, y - axis[1] * h * .32, a), (x + axis[0] * h * .32, y + axis[1] * h * .32, a), r * .85, IRON)

    def along_x(sec, x_of):
        """The rings of a solid through the (y, z) section sec at both ends, x_of(end, y) giving each point's x (0 east, 1 west)."""
        return [[(x_of(end, y), y, z) for y, z in sec] for end in (0, 1)]

    def chevron(top, thick):
        """A roof slab under the gable top line top: its top surface, then its underside thick below."""
        return top + [(u, z - thick) for u, z in top[::-1]]

    # ---- the plinth: a chamfered course round the whole outline --------------------------------------------------------------
    prism(m, offset(out, .12), foot(), g + .35, PLINTH)
    solid(m, [[(x, y, z) for x, y in offset(out, r)] for r, z in ((.12, g + .33), (.03, g + .5))], PLINTH)

    # ---- the nave: walls to the clerestory, the gable tops inside the roof, coped gable ends ----------------------------------
    yS, yN = YS + .3, YN - .3
    top, kn, yc = gable(yN, yS, RIDGE, CLER, ROOF_O)
    wx = lambda y: xw(y) + .08                    # the nave's west front, 8 cm proud of the aisles' west ends
    stone = [(yN, foot()), (yS, foot()), (yS, CLER - .12), (yc, RIDGE - .12), (yN, CLER - .12)]
    solid(m, along_x(stone, lambda end, y: wx(y) if end else XE), RAG)
    solid(m, along_x(chevron(top, ROOF_T), lambda end, y: wx(y) - .2 if end else XE + .2), ROOF)
    cope = chevron([(u, z + .15) for u, z in gable(yN, yS, RIDGE, CLER, ROOF_O + .06)[0]], .55)   # its eaves clear of the roof's
    solid(m, along_x(cope, lambda end, y: XE + .45 if end else XE - .12), DRESS)
    solid(m, along_x(cope, lambda end, y: wx(y) + .12 if end else wx(y) - .45), DRESS)
    cross(wx(yc) + .02, yc, RIDGE + .15)
    cross(XE - .02, yc, RIDGE + .15)

    # the clerestory: two-light windows over the five aisle bays on both sides, and over the north aisle's west bay
    centres = [(BAYS[j] + BAYS[j + 1]) / 2 for j in range(5)]
    for w, xs in ((((0.0, yS), (-1.0, 0.0), (0.0, 1.0)), centres), (((0.0, yN), (1.0, 0.0), (0.0, -1.0)), centres + [13.2])):
        for xc in xs:
            window(w, at(w, (xc, w[0][1])), 1.25, LEAN + .45, CLER - 1.5, CLER - .62)

    # the west front: the doorway, a four-light window, a roundel in the gable, buttresses at its corners
    ww = wall((wx(yN), yN), (wx(yS), yS))
    tc = at(ww, (wx(yc), yc))
    onface(*ww, arch(tc - 1.2, tc + 1.2, g - .1, g + 2.5, g + 3.95), -.06, .12, DRESS)
    onface(*ww, arch(tc - .95, tc + .95, g + .3, g + 2.45, g + 3.6), -.06, .16, DOOR)
    window(ww, tc, 3.4, g + 5.4, CLER - 4.4, CLER - 1.5, 4)
    onface(*ww, disc(tc, RIDGE - 3.3, .78), -.06, .06, DRESS)
    onface(*ww, disc(tc, RIDGE - 3.3, .56), -.06, .09, PANE)
    for t in (.42, at(ww, (wx(yS), yS)) - .42):
        buttress(ww, t, [(g + 6.0, .75, .42), (CLER - 1.2, .5, .36)])

    # ---- the aisles: lean-to walls and roofs (their heads buried in the nave), buttressed bays of two-light windows ------------
    def lean_to(yo, yi, sign, roof_over=True, sink=0.0):
        """A lean-to's (y, z) sections, stone and roof, from its outer wall's line y = yo to the head yi buried in the nave (sign
        +1 south, -1 north); roof_over False keeps both 0.1 inside the wall (a filler), sink lowers them."""
        slope = (LEAN - AISLE) / abs(yi - yo)
        z = lambda y: AISLE + slope * abs(y - yo) - sink
        yr = yo + sign * ROOF_O if roof_over else yo - sign * .1
        ys, yw = yi - sign * .05, yo if roof_over else yr - sign * .05    # the stone's ends clear of the roof's
        st = [(yw, foot()), (ys, foot()), (ys, z(ys) - .12), (yw, z(yw) - .12)]
        rf = [(yr, z(yr)), (yi, z(yi)), (yi, z(yi) - ROOF_T), (yr, z(yr) - ROOF_T)]
        return st, rf

    # the south aisle: from inside the tower to the gabled west bay, then a filler through that bay under its roof
    yi_s = YS - .15
    st, rf = lean_to(yf(XT), yi_s, +1)
    st1, rf1 = lean_to(yf(11.15), yi_s, +1)
    solid(m, [[(XT, y, z) for y, z in st], [(11.15, y, z) for y, z in st1]], RAG)
    solid(m, [[(XT - .2, y, z) for y, z in rf], [(10.98, y, z) for y, z in lean_to(yf(10.98), yi_s, +1)[1]]], ROOF)
    fs0, fr0 = lean_to(yf(10.9), yi_s - .03, +1, False, .01)
    fs1, fr1 = lean_to(yf(13.3), yi_s - .03, +1, False, .01)
    solid(m, [[(10.9, y, z) for y, z in fs0], [(13.25, y, z) for y, z in fs1]], RAG)
    solid(m, [[(10.93, y, z) for y, z in fr0], [(13.3, y, z) for y, z in fr1]], ROOF)

    # the north aisle: from its own east end (OSM D-E) to the west end (F-A)
    yi_n = YN + .15
    st0, rf0 = lean_to(E[1], yi_n, -1)
    st1, rf1 = lean_to(F[1], yi_n, -1)
    solid(m, [[(xde(y), y, z) for y, z in st0], [(xw(y), y, z) for y, z in st1]], RAG)
    solid(m, [[(xde(y) - .2, y, z) for y, z in rf0], [(xw(y) + .22, y, z) for y, z in rf1]], ROOF)

    # the bays: buttresses on the bay lines, a two-light window in each bay
    front, back = wall(A, B), wall(E, F)
    for w, on in ((front, yf), (back, yb)):
        for x in BAYS[1:]:
            buttress(w, at(w, (x, on(x))), [(g + 4.0, .62, .34), (AISLE - .6, .42, .3)])
        for xc in centres + ([] if w is front else [13.2]):
            window(w, at(w, (xc, on(xc))), 1.45, g + 2.4, AISLE - 2.4, AISLE - 1.0)
    w = wall(D, E)
    window(w, at(w, ((D[0] + E[0]) / 2, (YN + E[1]) / 2)), .7, g + 2.6, AISLE - 2.3, AISLE - 1.1, 1)
    wwa = wall(F, A)
    for y in ((YN + F[1]) / 2, (YS + A[1]) / 2):
        window(wwa, at(wwa, (xw(y), y)), 1.3, g + 2.4, AISLE - 2.2, AISLE - 1.0)

    # ---- the south aisle's west bay: a cross gable to the street, a three-light window -------------------------------------
    x0 = BAYS[-1]
    x1f, x1b = A[0], xw(yi_s - .1)
    yb_g = yi_s - .1
    def bay_ring(y_of, x1, kind="stone"):
        gt, kg, xm = gable(x0, x1, GA, AISLE, ROOF_O)
        if kind == "stone":
            sec = [(x0, foot()), (x1, foot()), (x1, AISLE - .12), (xm, GA - .12), (x0, AISLE - .12)]
        elif kind == "roof":
            sec = chevron(gt, ROOF_T)
        else:
            sec = chevron([(u, z + .15) for u, z in gable(x0, x1, GA, AISLE, .12)[0]], .55)
        return [(x, y_of(x), z) for x, z in sec]
    gf = lambda x: yf(x) + .03       # the bay's front, 3 cm proud of the aisle's wall (which runs on into it)
    solid(m, [bay_ring(lambda x: yb_g, x1b), bay_ring(gf, x1f)], RAG)
    solid(m, [bay_ring(lambda x: yb_g + .1, x1b, kind="roof"), bay_ring(lambda x: gf(x) - .2, x1f, kind="roof")], ROOF)
    solid(m, [bay_ring(lambda x: gf(x) - .45, x1f, kind="cope"), bay_ring(lambda x: gf(x) + .12, x1f, kind="cope")], DRESS)
    xm = (x0 + x1f) / 2
    window(front, at(front, (xm, yf(xm))), 2.5, g + 2.0, AISLE - 1.6, GA - .95, 3, s=.03)
    cross(xm, gf(xm) + .02, GA + .2, axis=(1.0, 0.0), h=.8, r=.055)

    # ---- the chancel: lower, east of the nave, its east window to the corner ------------------------------------------------
    ys_c = YT + .1
    ctop, kc, ycc = gable(C[1], ys_c, CH_RIDGE, CH_EAVES, ROOF_O)
    def ch_sec(yn_end, kind):
        if kind == "stone":
            zn = CH_RIDGE - kc * (ycc - yn_end)
            return [(yn_end, foot()), (ys_c, foot()), (ys_c, CH_RIDGE - kc * (ys_c - ycc) - .12), (ycc, CH_RIDGE - .12), (yn_end, zn - .12)]
        if kind == "roof":
            return chevron(ctop, ROOF_T)
        return chevron([(u, z + .15) for u, z in gable(C[1], ys_c, CH_RIDGE, CH_EAVES, ROOF_O + .06)[0]], .55)
    yn_w = yn(XC)
    solid(m, [[(xe(y), y, z) for y, z in ch_sec(C[1], "stone")], [(XC, y, z) for y, z in ch_sec(yn_w, "stone")]], RAG)
    solid(m, [[(xe(y) + .2, y, z) for y, z in ch_sec(0, "roof")], [(XC + .1, y, z) for y, z in ch_sec(0, "roof")]], ROOF)
    solid(m, [[(xe(y) - .12, y, z) for y, z in ch_sec(0, "cope")], [(xe(y) + .45, y, z) for y, z in ch_sec(0, "cope")]], DRESS)
    cross(xe(ycc) - .02, ycc, CH_RIDGE + .15, h=.9, r=.06)
    east = wall(B, C)
    window(east, at(east, (xe(ycc), ycc)), 2.6, g + 3.2, CH_EAVES - 3.2, CH_EAVES + 1.6, 3)
    north = wall(C, D)
    for x in (-14.9, -12.5):
        window(north, at(north, (x, yn(x))), .7, g + 3.4, CH_EAVES - 2.8, CH_EAVES - 1.5, 1)

    # ---- the tower ----------------------------------------------------------------------------------------------------------
    tw = offset(ccw([(XT, yf(XT)), B, (xe(YT), YT), (XT, YT)]), .05)
    assert tw[1][1] > tw[2][1] and tw[0][0] > tw[1][0], tw          # south face 0-1, east 1-2, north 2-3, west 3-0
    cx, cy = sum(q[0] for q in tw) / 4, sum(q[1] for q in tw) / 4
    prism(m, tw, foot(), TOP - .3, RAG)
    for z, proud in ((g + 10.7, .1), (g + 17.0, .1)):                 # the string courses
        prism(m, offset(tw, proud), z, z + .25, DRESS)
    along_edges(m, tw, .55, .1, .2, .17, TOP - 1.75, TOP - 1.35, DRESS, margin=.35)   # the corbel table
    prism(m, offset(tw, .2), TOP - 1.36, TOP - 1.05, DRESS)
    prism(m, offset(tw, .1), TOP - .32, TOP, DRESS)                   # the parapet's coping
    faces = {"S": wall(tw[0], tw[1]), "E": wall(tw[1], tw[2]), "N": wall(tw[2], tw[3]), "W": wall(tw[3], tw[0])}
    span = {side: math.dist(*{"S": (tw[0], tw[1]), "E": (tw[1], tw[2]), "N": (tw[2], tw[3]), "W": (tw[3], tw[0])}[side])
            for side in faces}
    # angle buttresses where the tower stands clear: both faces at the south-east corner, the south face's west end, the east face's
    # north end; three stages to under the belfry
    stages = [(g + 6.4, .62, .46), (g + 12.2, .46, .42), (g + 16.8, .3, .38)]
    for side, t in (("S", .48), ("S", span["S"] - .48), ("E", .48), ("E", span["E"] - .48)):
        buttress(faces[side], t, stages)
    for side, w in faces.items():
        mid = span[side] / 2
        for t in (mid - .75, mid + .75):                                 # the belfry: paired louvred lancets under hood moulds
            onface(*w, arch(t - .52, t + .52, g + 17.45, g + 19.9, g + 21.1), -.06, .06, DRESS)
            onface(*w, arch(t - .38, t + .38, g + 17.6, g + 19.8, g + 20.8), -.06, .1, LOUVRE)
            for z in (g + 18.3, g + 19.0, g + 19.7):
                onface(*w, rect(t - .36, t + .36, z, z + .09), -.06, .14, DRESS)
        if side != "N":                                                  # the middle stage: a roundel and a small lancet
            onface(*w, disc(mid, g + 12.7, .62), -.06, .06, DRESS)
            onface(*w, disc(mid, g + 12.7, .42, 8), -.06, .09, PANE)
            onface(*w, arch(mid - .3, mid + .3, g + 14.6, g + 15.7, g + 16.2), -.06, .06, DRESS)
            onface(*w, arch(mid - .18, mid + .18, g + 14.75, g + 15.65, g + 16.0), -.06, .09, PANE)
        if side in "SE":                                                 # the lower stage: a tall lancet
            window(w, mid, .8, g + 3.2, g + 7.3, g + 8.2, 1)
    # the pinnacles at the corners
    for x, y in offset(tw, -.36):
        lathe(m, x, y, [(TOP - .6, .4), (TOP + 1.7, .4), (TOP + 1.7, .48), (TOP + 1.9, .48), (TOP + 1.9, .36), (TOP + 4.3, .03)], SPIRE)
    # the spire: an octagon with flats square to the frame, a short drum, two bands; two tiers of gabled lucarnes on its cardinal flats
    base_a, rise0 = 2.3, TOP + .5
    apo = lambda z: base_a * (TIP - z) / (TIP - rise0)
    vtx = lambda a: a / math.cos(math.pi / 8)
    levels = [(TOP - .5, vtx(base_a)), (rise0, vtx(base_a))]
    for f in (.4, .68):
        z = rise0 + (TIP - rise0) * f
        levels += [(z, vtx(apo(z))), (z, vtx(apo(z) + .1)), (z + .3, vtx(apo(z + .3) + .1)), (z + .3, vtx(apo(z + .3)))]
    levels.append((TIP, vtx(.035)))
    lathe(m, cx, cy, levels, SPIRE)
    for z0, z1, za, half, out_by in ((TOP + .7, TOP + 2.7, TOP + 3.6, .58, .35), (TOP + 9.2, TOP + 10.4, TOP + 11.0, .32, .2)):
        for nx, ny in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            w = ((cx, cy), (-ny, nx), (nx, ny))
            s1 = apo(z0) + out_by
            onface(*w, [(-half, z0), (half, z0), (half, z1), (0, za), (-half, z1)], apo(za) - .25, s1, SPIRE)
            onface(*w, arch(-half * .45, half * .45, z0 + .3, z1 - .2, z1 + .25 * half / .58), s1 - .06, s1 + .05, PANE)
    lathe(m, cx, cy, [(TIP - .3, .1), (TIP - .05, .17), (TIP + .1, .12), (TIP + .15, .04)], IRON)
    rod(m, (cx, cy, TIP), (cx, cy, TIP + .65), .045, IRON)
    rod(m, (cx - .22, cy, TIP + .45), (cx + .22, cy, TIP + .45), .04, IRON)
    return m


MODELS = {"st-mary-cable-street": st_mary_cable_street}
