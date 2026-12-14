"""The Church of St Mary, King Street / High Street, Acton (Grade II, Historic England list entry 1189297; OSM osm-107288953).

The list entry: 1865 by Messrs Francis, the tower added in 1877; red brick with stone dressings; nave, chancel, north aisle and a
three-stage tower with diagonal buttresses and a castellated parapet, prominently sited in the centre of Acton. Look-only photographs
(not traced, not measured): Wikimedia Commons "Stmarysacton2.jpg" (Patche99z), "Acton St Marys 5731.jpg", "St marys church
acton.JPG" and Geograph 2767026 (CC BY-SA): the north aisle a row of steep cross gables, each over a tall two-light window, with
stone-capped buttresses between; the tower's buff stone bands, a clock face on each side over the nave roof, a pair of tall louvred
belfry lights in each face, a corbel table under the battlements and a slim stair turret at the south-east angle rising over them;
the stone-gabled porch beside the tower facing the market square. The stair turret is at the south-east angle per the photographs
(the Street View pier right of the south face, 5731's left-hand corner); the DSM's 1 m peaks hint at the north-east angle instead. Heights from ealing_survey.json and the EA 1 m DSM.

The plan is built in the church's own frame: u east along OSM's south edge (outline vertex 8 to 9), v north. The DSM read across it
(metres over the survey's 25.09 m ground): the tower 6.7 m square at the west end of the nave, its battlements at 27-28 and the
LiDAR top 28.67 (53.76 m OD) on the turret; the nave and chancel one roof, eaves about 8.4 and ridge 14.5; the north aisle its own
east-west ridge at 13.6 with the cross gables on its north side; a gabled block south-west of the tower (eaves 10, ridge 14); a
south chapel range and two short wings round an open court; a lean-to and single-storey ranges at 3-4 m to the south, and a low
vestry ridged north-south at the south-east. The route passes 18 m south, behind the High Street frontage: the rider sees the
tower over the roofs and, across the market square, the west front. Built by ealing_landmarks.py.
"""
import math

NAME = "st-mary-acton"
INSCRIPTIONS = []   # the list entry and the photographs show no carved or cast lettering; the clocks are drawn without numerals
PALETTE = {"stmaryacton-slate": "4f5259", "stmaryacton-brick": "9e5545"}   # the brick a duller red than the shared "brick" (ae513a), so it does not run orange in sun

# Heights over the ground (p["ground"], 25.09 m OD), from the DSM and the photographs
S1, S2, CORBEL, PARAPET, MERLON = 11.6, 17.6, 25.0, 26.4, 27.45   # the tower's bands, corbel table, parapet and battlements
NAVE_EAVE, NAVE_RIDGE = 8.4, 14.5
AISLE_EAVE, AISLE_RIDGE, CROSS_APEX = 9.2, 13.6, 13.2
SW_EAVE, SW_RIDGE = 10.0, 13.9                 # the gabled block south-west of the tower
CHAPEL_EAVE, CHAPEL_RIDGE, WING_APEX = 9.5, 13.5, 13.0
VESTRY_EAVE, VESTRY_RIDGE = 4.3, 8.0
LOW, LOWER, PORCH = 3.6, 2.9, 4.2


def build(p):
    from civic import opening, wall
    from city_landmarks import box, obox, pointed, prism, rod, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base, top = p["ground"], p["ground_min"] - .25, p["top"]
    ring = [tuple(q) for q in p["outline"]]
    o, e = ring[8], ring[9]
    d = ((e[0] - o[0]) / math.dist(o, e), (e[1] - o[1]) / math.dist(o, e))   # u: east, along the south edge
    n = (-d[1], d[0])                                                          # v: north

    def P(u, v):
        return (o[0] + u * d[0] + v * n[0], o[1] + u * d[1] + v * n[1])

    def uv(q):
        return ((q[0] - o[0]) * d[0] + (q[1] - o[1]) * d[1], (q[0] - o[0]) * n[0] + (q[1] - o[1]) * n[1])

    def angle(du, dv):
        return math.atan2(du * d[1] + dv * n[1], du * d[0] + dv * n[0])

    def quad(u0, u1, v0, v1, z0, z1, c):
        prism(m, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], z0, z1, c)

    def run(along, section, a0, a1, c, section1=None):
        """A (across, z) section run along u (or v) from a0 to a1; section1, if given, is the section at a1 (a skewed run)."""
        at = (lambda a, b: P(a, b)) if along == "u" else (lambda a, b: P(b, a))
        solid(m, [[(*at(a, b), z) for b, z in s] for a, s in ((a0, section), (a1, section1 or section))], c)

    def gable(along, a0, a1, b0, b1, eave, ridge, wallc, mid=None, oh=.35, end=.3, drop=.3, tile="stmaryacton-slate", b1end=None):
        """A pitched roof over a rectangle, its ridge along u (or v) from a0 to a1 at mid, its eaves at b0 and b1 (b1end: b1 at a1,
        for a skewed wall; the whole section is then sheared across by b1end - b1 from a0 to a1, so every face stays flat): the gables in wallc sunk drop into the walls below, two slate slopes overhanging, the second 2 cm higher
        at the ridge so the two share no edge."""
        mid = (b0 + b1) / 2 if mid is None else mid
        shift = (lambda s: s) if b1end is None else (lambda s: [(b + b1end - b1, z) for b, z in s])
        sec = lambda c1: [(b0 + .02, eave - drop), (c1 - .02, eave - drop), (c1 - .02, eave), (mid, ridge - .05), (b0 + .02, eave)]
        run(along, sec(b1), a0 - .04, a1 + .04, wallc, shift(sec(b1)))
        k = (ridge - eave) / ((b1 - b0) / 2)
        for side in (0, 1):
            def slope(c1, side=side):
                b, s = (b0, -1) if side == 0 else (c1, 1)
                low = (b + s * oh, eave - .05 - oh * k)
                q = .02 * side
                return [low, (mid, ridge - .1 - q), (mid, ridge + .13 + q), (low[0], low[1] + .23)]
            run(along, slope(b1), a0 - end, a1 + end, tile, shift(slope(b1)))

    def lancet(x, z, width, h, color="glass", trim="caen", n=4):
        """civic.opening's projected surround and recessed face (wall coordinates) under a two-centred pointed head."""
        r = width / 2

        def course(dd, depth):
            a, za = r - dd, z + h - dd
            zs = za - 1.3 * a
            pts = [(x - a, z + dd), (x + a, z + dd), (x + a, zs)] + pointed(x - a, x + a, zs, za, n)[::-1] + [(x - a, zs)]
            return [(u, -depth, v) for u, v in pts]
        rings = [course(0, -.09), course(0, .14), course(min(.16, r * .19), .055)]
        m.profile(rings, [trim] * (2 * len(rings[0]) + 1) + [color])

    def two_light(x, z, width, h):
        """A tall two-light window: the pointed surround, a stone mullion and a small circle in the head."""
        lancet(x, z, width, h)
        box(m, x - .06, x + .06, -.1, -.03, z + .1, z + h - width * .55, "caen")
        rod(m, (x, -.02, z + h - width * .42), (x, -.12, z + h - width * .42), width * .17, "caen", 8)

    def wheel(x, z, r):
        rod(m, (x, .05, z), (x, -.1, z), r, "caen", 16)
        rod(m, (x, .0, z), (x, -.14, z), r * .78, "glass", 16)
        for i in range(4):
            q = i * math.pi / 4
            rod(m, (x - r * .74 * math.cos(q), -.15, z - r * .74 * math.sin(q)),
                (x + r * .74 * math.cos(q), -.15, z + r * .74 * math.sin(q)), .04, "caen")

    def clock(x, z, r=.82):
        rod(m, (x, .05, z), (x, -.12, z), r * 1.18, "caen", 16)
        rod(m, (x, .0, z), (x, -.17, z), r, "white", 16)
        for i in range(12):
            q = i * math.pi / 6
            box(m, x + .82 * r * math.sin(q) - .035, x + .82 * r * math.sin(q) + .035, -.2, -.16,
                z + .82 * r * math.cos(q) - .07, z + .82 * r * math.cos(q) + .07, "black")
        rod(m, (x, -.2, z), (x - .3 * r, -.2, z + .45 * r), .035, "black")
        rod(m, (x, -.215, z), (x + .55 * r, -.215, z + .3 * r), .03, "black")

    def louvred(x, z, w, h):
        lancet(x, z, w, h, "soot")
        k = 1
        while z + .3 + k * .42 < z + h - w * .6:
            box(m, x - w / 2 + .14, x + w / 2 - .14, -.12, -.05, z + k * .42 - .03, z + k * .42 + .03, "caen")
            k += 1

    # ---- the tower: three stages in red brick, buff stone bands, the corbel table and battlements --------------------------------
    tw, te, ts, tn = uv(ring[3])[0], 8.65, 16.6, uv(ring[3])[1]   # its west face on OSM's (vertex 3), the DSM's square
    quad(tw - .14, te + .1, ts - .14, tn + .14, base - .04, g + .6, "caen")
    quad(tw, te, ts, tn, base, g + CORBEL, "stmaryacton-brick")
    for z, out in ((4.6, .06), (S1, .1), (S2, .12)):
        quad(tw - out, te + out, ts - out, tn + out, g + z - .14, g + z + .14, "caen")
    quad(tw - .22, te + .22, ts - .22, tn + .22, g + CORBEL - .05, g + CORBEL + .4, "caen")
    quad(tw - .18, te + .18, ts - .18, tn + .18, g + CORBEL + .35, g + PARAPET, "stmaryacton-brick")
    quad(tw - .26, te + .26, ts - .26, tn + .26, g + PARAPET - .02, g + PARAPET + .14, "caen")
    for k in range(6):                           # corbels under the table
        f = (k + .5) / 6
        for x0, x1, y0, y1 in ((tw + f * (te - tw) - .12, tw + f * (te - tw) + .12, ts - .16, ts + .05),
                               (tw + f * (te - tw) - .12, tw + f * (te - tw) + .12, tn - .05, tn + .16),
                               (tw - .16, tw + .05, ts + f * (tn - ts) - .12, ts + f * (tn - ts) + .12),
                               (te - .05, te + .16, ts + f * (tn - ts) - .12, ts + f * (tn - ts) + .12)):
            quad(x0, x1, y0, y1, g + CORBEL - .45, g + CORBEL - .03, "caen")
    mw, t = .78, .38                             # the merlons: five a side, the corners shared, stone-capped
    for k in range(5):
        f = k / 4
        cu, cv = tw - .2 + f * (te - tw + .4), ts - .2 + f * (tn - ts + .4)
        sides = [(cu - mw / 2, cu + mw / 2, ts - .2, ts - .2 + t), (cu - mw / 2, cu + mw / 2, tn + .2 - t, tn + .2)]
        if 0 < k < 4:                            # the corners once, from the north and south faces
            sides += [(tw - .2, tw - .2 + t, cv - mw / 2, cv + mw / 2), (te + .2 - t, te + .2, cv - mw / 2, cv + mw / 2)]
        for u0, u1, v0, v1 in sides:
            u0, u1 = max(u0, tw - .2), min(u1, te + .2)
            v0, v1 = max(v0, ts - .2), min(v1, tn + .2)
            quad(u0, u1, v0, v1, g + PARAPET + .12, g + MERLON - .12, "stmaryacton-brick")
            quad(u0 - .04, u1 + .04, v0 - .04, v1 + .04, g + MERLON - .14, g + MERLON, "caen")
    quad(tw + .3, te - .3, ts + .3, tn - .3, g + PARAPET + .1, g + PARAPET + .2, "lead")

    for cu, cv, dv in ((tw, ts, -1), (tw, tn, 1)):   # diagonal buttresses at the west angles, in three offsets
        a = angle(-1, dv)
        for c, half, wide, z0, z1 in ((.55, .75, .38, base - .02, g + 5.0), (.42, .62, .32, g + 5.05, g + 10.6),
                                      (.3, .5, .26, g + 10.65, g + 16.2)):
            x, y = P(cu - c * .7071, cv + dv * c * .7071)
            obox(m, x, y, half, wide, z0, z1, a, "stmaryacton-brick")
            obox(m, x, y, half + .06, wide + .06, z1 - .06, z1 + .14, a, "caen")

    faces = {"w": (P(tw, tn), P(tw, ts)), "s": (P(tw, ts), P(te, ts)), "e": (P(te, ts), P(te, tn)), "n": (P(te, tn), P(tw, tn))}
    for side, (a, b) in faces.items():
        with wall(m, a, b):
            for x in (-.62, .62):                # the belfry: a pair of tall louvred lights on a stone sill
                louvred(x, g + S2 + 1.0, .82, 5.0)
            box(m, -1.3, 1.3, -.12, .02, g + S2 + .72, g + S2 + .86, "caen")
            clock(0, g + 15.9)
            if side == "w":                      # the west door into the square and a two-light window over it
                lancet(0, g + .55, 1.9, 3.9, "umber")
                two_light(0, g + 5.6, 1.7, 4.8)
            if side == "s":
                two_light(0, g + 5.6, 1.7, 4.8)
            if side in ("w", "s"):               # the small clock-stage light on the faces the square sees
                lancet(0, g + 12.3, .5, 1.6, "soot")

    # ---- the stair turret at the south-east angle, over the battlements to the LiDAR top -----------------------------------------
    cu, cv, h = te - .05, ts + .35, .8
    quad(cu - h, cu + h, cv - h, cv + h, base - .08, g + MERLON + .25, "stmaryacton-brick")
    for z in (S1, S2):
        quad(cu - h - .06, cu + h + .06, cv - h - .06, cv + h + .06, g + z - .12, g + z + .12, "caen")
    quad(cu - h - .1, cu + h + .1, cv - h - .1, cv + h + .1, g + MERLON + .2, g + MERLON + .42, "caen")
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        u0, v0 = sorted((cu + su * h, cu + su * (h - .55))), sorted((cv + sv * h, cv + sv * (h - .55)))
        quad(*u0, *v0, g + MERLON + .4, top - .12, "stmaryacton-brick")
        quad(u0[0] - .03, u0[1] + .03, v0[0] - .03, v0[1] + .03, top - .14, top, "caen")
    quad(cu - h + .1, cu + h - .1, cv - h + .1, cv + h - .1, g + MERLON + .37, g + MERLON + .5, "lead")
    for z in (7.5, 13.0, 20.5):             # slit lights on its south face
        quad(cu - .08, cu + .08, cv - h - .04, cv - h + .02, g + z, g + z + .8, "black")

    # ---- the nave and chancel: one slate roof from the tower to the east gable -----------------------------------------------------
    nave = [(te - .02, 15.64), uv(ring[12]), uv(ring[13]), uv(ring[14]), uv(ring[15]), (te - .02, 25.45)]
    prism(m, [P(*q) for q in nave], base, g + NAVE_EAVE, "stmaryacton-brick")
    ue = (uv(ring[13])[0] + uv(ring[14])[0]) / 2
    gable("u", te, ue - .02, 15.64, 25.4, g + NAVE_EAVE, g + NAVE_RIDGE, "stmaryacton-brick")
    with wall(m, ring[13], ring[14]):            # the east window, four lights, and the gable cross
        lancet(0, g + 2.4, 3.4, 7.6)
        for x in (-.82, 0, .82):
            box(m, x - .06, x + .06, -.1, -.03, g + 2.5, g + 7.8, "caen")
        rod(m, (0, -.03, g + 8.6), (0, -.11, g + 8.6), .55, "caen", 8)
        box(m, -.08, .08, -.38, -.22, g + NAVE_RIDGE - .1, g + NAVE_RIDGE + 1.0, "caen")
        box(m, -.32, .32, -.4, -.2, g + NAVE_RIDGE + .5, g + NAVE_RIDGE + .66, "caen")
    with wall(m, ring[14], ring[15]):            # the chancel's north side
        for x in (-1.4, 1.4):
            lancet(x, g + 2.6, .75, 3.6)

    # ---- the north aisle: its own ridge, a cross gable over each bay, buttresses between ---------------------------------------
    w0, w1 = uv(ring[1]), uv(ring[0])            # the north wall, west to east (skewed 1.4 m on OSM)
    vn = lambda u: w0[1] + (u - w0[0]) * (w1[1] - w0[1]) / (w1[0] - w0[0])
    ua = uv(ring[2])[0]
    aisle = [(ua, tn + .03), (te + .02, tn + .03), (te + .02, 25.0), (39.75, 25.0), w1, w0]
    prism(m, [P(*q) for q in aisle], base - .02, g + AISLE_EAVE, "stmaryacton-brick")
    gable("u", ua, 38.9, 25.3, w0[1], g + AISLE_EAVE, g + AISLE_RIDGE, "stmaryacton-brick", mid=28.25, b1end=w1[1] - .02)
    quad(ua + .06, te, tn + .08, 25.4, g + AISLE_EAVE - .2, g + AISLE_EAVE + .3, "stmaryacton-brick")   # behind the tower's north face
    bays = [(5.7, 9.9), (9.9, 14.1), (14.1, 18.3), (18.3, 22.5), (22.5, 26.7), (26.7, 32.1)]
    with wall(m, ring[0], ring[1]) as wl:
        wx = lambda u: (w0[0] + w1[0]) / 2 - u   # wall x (west along the wall) of an aisle u, near enough on the 2.4 degree skew
        for u0, u1 in bays:
            c, wide = (u0 + u1) / 2, u1 - u0 > 5
            two_light(wx(c), g + 2.5, 2.3 if wide else 1.7, 7.4 if wide else 7.0)
        for u in [b[0] for b in bays] + [bays[-1][1], 35.5]:   # buttresses, stone set-offs
            x = wx(u)
            box(m, x - .32, x + .32, -.72, .05, base - .02, g + 3.2, "stmaryacton-brick")
            box(m, x - .36, x + .36, -.78, .03, g + 3.15, g + 3.35, "caen")
            box(m, x - .28, x + .28, -.45, .04, g + 3.3, g + 6.6, "stmaryacton-brick")
            box(m, x - .32, x + .32, -.51, .05, g + 6.55, g + 6.75, "caen")
        for x in (wx(33.7), wx(37.3)):           # the vestry's small lights at the east end
            lancet(x, g + 2.4, .6, 2.6)
    with wall(m, ring[15], ring[0]):             # the aisle's east end
        two_light(0, g + 2.6, 1.6, 5.6)
    for u0, u1 in bays:
        apex = CROSS_APEX + (.4 if u1 - u0 > 5 else 0)
        gable("v", 28.6, vn((u0 + u1) / 2) - .3, u0 + .08, u1 - .08, g + AISLE_EAVE, g + apex, "stmaryacton-brick", oh=.25, end=.3, drop=.25)
        with wall(m, ring[0], ring[1]):          # its gable face in the (skewed) wall's own plane, 4 cm proud, stone-coped
            x, hw = wx((u0 + u1) / 2), (u1 - u0) / 2 - .1
            slab_y(m, [(x - hw, g + AISLE_EAVE - .35), (x + hw, g + AISLE_EAVE - .35), (x + hw, g + AISLE_EAVE), (x, g + apex - .05),
                       (x - hw, g + AISLE_EAVE)], -.04, .5, "stmaryacton-brick")
            for s in (-1, 1):
                rod(m, (x + s * (hw + .12), -.08, g + AISLE_EAVE - .08), (x, -.08, g + apex + .1), .13, "caen")
            box(m, x - .08, x + .08, -.2, -.02, g + apex + .1, g + apex + .9, "caen")   # a stone cross on each apex
            box(m, x - .3, x + .3, -.19, -.03, g + apex + .45, g + apex + .6, "caen")
    with wall(m, ring[1], ring[2]):              # the aisle's west gable to the square: a door, two lights, a wheel window
        lancet(-1.0, g + .1, 1.5, 3.1, "umber")
        for x in (-3.0, 1.0):
            two_light(x, g + 3.4, 1.3, 4.6)
        wheel(-1.0, g + 10.8, .8)

    # ---- the west porch to the square, beside the tower --------------------------------------------------------------------------
    pu0, pv0, pv1 = tw + .03, uv(ring[4])[1], ts + .02
    quad(pu0, te - .02, pv0, pv1, base - .06, g + PORCH, "stmaryacton-brick")
    gable("u", pu0, te - .05, pv0, pv1, g + PORCH, g + PORCH + 1.9, "caen", oh=.15, end=.1, drop=.25)
    with wall(m, ring[3], ring[4]):              # its doorway, on the square
        lancet((uv(ring[3])[1] + pv0) / 2 - (pv0 + pv1) / 2, g + .1, 1.6, 3.2, "umber")

    # ---- the gabled block south-west of the tower, facing the square ----------------------------------------------------------
    sv1 = uv(ring[6])[1]
    quad(0, 13.0, 0, sv1, base, g + SW_EAVE, "stmaryacton-brick")
    gable("u", 0, 13.0, 0, sv1, g + SW_EAVE, g + SW_RIDGE, "stmaryacton-brick")
    for z in (3.2, 6.6):
        quad(-.04, 13.04, -.04, sv1 + .04, g + z - .1, g + z + .1, "caen")
    with wall(m, ring[7], ring[8]):
        lancet(-1.4, g + .1, 1.3, 2.8, "umber")
        lancet(1.4, g + .9, 1.0, 2.2)
        for x in (-1.5, 0, 1.5):
            lancet(x, g + 3.8, .8, 2.4)
        two_light(0, g + 7.0, 1.6, 4.4)
    with wall(m, ring[8], ring[9]):              # its south side over the yards
        for x in [-20.9 + 2.2 * k for k in range(1, 6)]:
            lancet(x, g + 4.4, .8, 2.0)

    # ---- the south chapel range and its two wings round the open court ------------------------------------------------------------
    quad(24.5, 36.0, 12.2, 15.7, base - .03, g + CHAPEL_EAVE, "stmaryacton-brick")
    gable("u", 24.5, 36.0, 12.2, 15.64, g + CHAPEL_EAVE, g + CHAPEL_RIDGE, "stmaryacton-brick", oh=.3)
    for u0, u1 in ((24.5, 27.5), (33.0, 36.0)):
        quad(u0, u1, 8.2, 12.3, base - .07, g + CHAPEL_EAVE - .02, "stmaryacton-brick")
        gable("v", 8.2, 12.6, u0, u1, g + CHAPEL_EAVE, g + WING_APEX, "stmaryacton-brick", oh=.25, end=.25)
        with wall(m, P(u0, 8.2), P(u1, 8.2)):
            lancet(0, g + 2.4, 1.1, 5.2)

    # ---- the lean-to, the single-storey ranges and the vestry ---------------------------------------------------------------------
    solid(m, [[(*P(u, v), z) for v, z in ((12.3, base - .05), (15.7, base - .05), (15.7, g + 7.9), (12.3, g + 4.95))] for u in (te + .02, 24.52)],
          "stmaryacton-brick")
    run("u", [(12.2, g + 4.85), (15.6, g + 7.75), (15.6, g + 7.95), (12.2, g + 5.05)], te, 24.5, "stmaryacton-slate")
    quad(uv(ring[6])[0], 24.48, sv1 - .13, 12.4, base - .03, g + LOWER, "stmaryacton-brick")
    quad(12.9, uv(ring[9])[0], 0, 7.5, base - .01, g + LOW, "stmaryacton-brick")
    quad(12.86, uv(ring[9])[0] + .04, -.04, 7.54, g + LOW - .02, g + LOW + .16, "caen")
    with wall(m, ring[8], ring[9]):
        for x in [-6.4 + 3.2 * k for k in range(9)]:   # generic: nine lights at a 3.2 m pitch along the low range's south side, u 14.5-40.1 (no photo shows it)
            box(m, x - .6, x + .6, -.06, .02, g + 1.0, g + 2.6, "glass")
    vu0, vu1, vv0 = 37.0, uv(ring[11])[0], uv(ring[10])[1]   # its west wall at the DSM's edge (3.7-4 m readings at u 36.9), its ridge 8 at u ~41
    prism(m, [P(vu0, vv0), P(*uv(ring[10])), P(vu1, vv0), P(vu1, 15.7), P(vu0, 15.7)], base - .04, g + VESTRY_EAVE, "stmaryacton-brick")   # through vertex 10
    gable("v", vv0, 15.7, vu0, vu1, g + VESTRY_EAVE, g + VESTRY_RIDGE, "stmaryacton-brick", oh=.25, end=.25)
    with wall(m, ring[11], ring[12]):            # its east side
        for x in (-2.6, 2.6):
            lancet(x, g + 1.0, .9, 2.4)
    return m
