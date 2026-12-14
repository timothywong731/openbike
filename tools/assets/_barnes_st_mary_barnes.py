"""St Mary's Church, Church Road, Barnes (Grade II*, Historic England list entry 1358083; OSM osm-462981981).

The list entry: a c1100-1150 church extended c1200, now the south aisle and the Langton Chapel (flint rubble, brick quoins and infill,
brick buttresses, tiled roofs; the chapel's east end three stepped lancets, a gable vesica and a stone cross; a south doorway in a
porch remodelled 1852); a late C15 west tower of three stages in red-brown brick with stone dressings, diagonal buttresses, a faceted
stair turret at the south-east angle, a louvred bell-chamber opening in each face and a plain parapet over a moulded band; a clock and
a sundial of 1794 on the south face; the C19 nave and north aisle burnt in 1978 and replaced by Edward Cullinan's larger nave (1984)
north of the old church. Look-only photographs (not traced, not measured): Wikimedia Commons "The Tower of St Mary's Church, Barnes",
"St Mary's Church, Barnes 12", Geograph 2406917, 6301104 and 6301109 (CC BY-SA). Heights from barnes_survey.json and the EA 1 m DSM.

The plan is built in the old church's own frame: u east along its south wall (outline vertex 20 to 21), v north; the tower, the old
range and the 1984 work are squared to it. The DSM, read across the plan: the old range's eaves 11.0 m OD on the south and its ridge
14.2 at mid-width; the tower's parapet 21-22 and the turret's top the survey's 23.63 (the DSM maximum sits on the turret, south of the
tower, where OSM's outline steps out for it); the 1984 nave a steep hipped roof to 18 over its middle, its wings and the link to the
old range ridged at about 13 with eaves at 9-10. Built by barnes_landmarks.py.
"""
import math

NAME = "st-mary-barnes"
INSCRIPTIONS = []   # the clock and sundial are drawn without numerals or mottoes; the list entry cites no inscription to letter
PALETTE = {"stmary-brick": "94533f", "stmary-flint": "8a8476", "stmary-newbrick": "8c6d60", "stmary-tile": "7f4436",
           "stmary-newtile": "6b4a42", "stmary-render": "e3ddcc", "stmary-dial": "2d5ea6"}   # the 1984 work a cooler brown

# Heights over the ground (p["ground"], 5.55 m OD), from the DSM and the photographs
OLD_EAVE, OLD_RIDGE = 5.45, 8.65          # the old range (south aisle and Langton Chapel)
LINK_EAVE, LINK_RIDGE = 3.45, 7.65        # the 1984 link between the old range and the new nave
WING_EAVE, WING_RIDGE = 3.95, 7.7         # the 1984 wings either side of the new nave
NAVE_EAVE, NAVE_RIDGE = 7.05, 12.55       # the 1984 nave's hipped roof
S1, S2, BAND, PARAPET = 6.9, 10.3, 14.5, 15.9   # the tower's string courses, the moulded band and the parapet's top


def build(p):
    from civic import edges, opening, wall
    from city_landmarks import box, lathe, obox, pointed, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    g, base, top = p["ground"], p["ground_min"] - .25, p["top"]
    ring = [tuple(q) for q in p["outline"]]
    o, e = ring[20], ring[21]
    d = ((e[0] - o[0]) / math.dist(o, e), (e[1] - o[1]) / math.dist(o, e))   # u: east, along the old south wall
    n = (-d[1], d[0])                                                          # v: north

    def P(u, v):
        return (o[0] + u * d[0] + v * n[0], o[1] + u * d[1] + v * n[1])

    def uv(q):
        return ((q[0] - o[0]) * d[0] + (q[1] - o[1]) * d[1], (q[0] - o[0]) * n[0] + (q[1] - o[1]) * n[1])

    def angle(du, dv):
        return math.atan2(du * d[1] + dv * n[1], du * d[0] + dv * n[0])

    def quad(u0, u1, v0, v1, z0, z1, c):
        prism(m, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], z0, z1, c)

    def run(along, section, a0, a1, c):
        """A (across, z) section run along u (or v) from a0 to a1."""
        at = (lambda a, b: P(a, b)) if along == "u" else (lambda a, b: P(b, a))
        solid(m, [[(*at(a, b), z) for b, z in section] for a in (a0, a1)], c)

    def gable(along, a0, a1, b0, b1, eave, ridge, wallc, mid=None, oh=.35, end=.3, drop=0, tile="stmary-tile"):
        """A pitched roof over a rectangle, its ridge along u (or v) from a0 to a1 at mid, its eaves at b0 and b1: the gables in
        wallc over the eaves, two tiled slopes overhanging, their undersides 5 cm inside the gables' slopes. drop sinks the gables
        into walls on the same rectangle (2 cm inside their sides, 4 cm proud of their ends), so no edge is shared."""
        mid = (b0 + b1) / 2 if mid is None else mid
        if drop:
            run(along, [(b0 + .02, eave - drop), (b1 - .02, eave - drop), (b1 - .02, eave), (mid, ridge - .05), (b0 + .02, eave)],
                a0 - .04, a1 + .04, wallc)
        else:
            run(along, [(b0, eave), (b1, eave), (mid, ridge - .05)], a0, a1, wallc)
        for b in (b0, b1):
            s = 1 if b > mid else -1
            k = (ridge - eave) / abs(b - mid)
            low = (b + s * oh, eave - .05 - oh * k)
            q = .02 * (s > 0)                  # the second slope 2 cm higher at the ridge, so the two share no edge there
            run(along, [low, (mid, ridge - .1 - q), (mid, ridge + .13 + q), (low[0], low[1] + .23)], a0 - end, a1 + end, tile)

    def pointed_opening(x, z, width, h, color, n=4):
        """civic.opening's projected surround and recessed face (wall coordinates), under a two-centred pointed head whose rise
        is 1.3 times its half-span."""
        r = width / 2

        def course(dd, depth):
            a, za = r - dd, z + h - dd
            zs = za - 1.3 * a
            pts = [(x - a, z + dd), (x + a, z + dd), (x + a, zs)] + pointed(x - a, x + a, zs, za, n)[::-1] + [(x - a, zs)]
            return [(u, -depth, v) for u, v in pts]
        rings = [course(0, -.09), course(0, .14), course(min(.16, r * .19), .055)]
        m.profile(rings, ["caen"] * (2 * len(rings[0]) + 1) + [color])

    def windows(a, b, xs, z, w, h, arch=6, mullion=False, pointy=False):
        with wall(m, a, b):
            for x in xs:
                if pointy:
                    pointed_opening(x, z, w, h, "glass")
                else:
                    opening(m, x, 0, z, w, h, "glass", arch=arch, trim="caen")
                if mullion:
                    box(m, x - .05, x + .05, -.1, -.03, z + .1, z + h - w / 2, "caen")

    tw, ts = uv(ring[18])               # the tower's south-west corner
    te, tn = uv(ring[16])[0], uv(ring[17])[1]
    ue = (uv(ring[21])[0] + uv(ring[0])[0]) / 2   # the Langton Chapel's east gable
    vn = uv(ring[0])[1]                  # the old range's north wall
    ub = uv(ring[1])[0]                  # the link's east wall

    # ---- the old range: flint rubble with a brick upper wall, a steep tiled roof, the porch -----------------------------------
    quad(te, ue, 0, vn, base, g + OLD_EAVE, "stmary-flint")
    quad(te - .02, ue + .02, -.02, vn + .02, g + 3.4, g + OLD_EAVE - .03, "stmary-brick")   # the brick upper wall, 2 cm proud
    gable("u", te, ue, 0, vn, g + OLD_EAVE, g + OLD_RIDGE, "stmary-flint", drop=.3)
    um = (te + ue) / 2
    windows(P(te, 0), P(ue, 0), [5.6 - um, 13.6 - um], g + 1.1, 1.5, 2.9, mullion=True, pointy=True)   # two-lights
    windows(P(te, 0), P(ue, 0), [18.8 - um, 21.9 - um], g + 1.8, .6, 2.0)                     # the chapel's lancets
    windows(P(ue, vn), P(ub, vn), [-(21.0 - (ue + ub) / 2)], g + 1.8, .6, 2.0)                  # its north side
    with wall(m, P(ue, 0), P(ue, vn)):   # the east end: three stepped lancets, the gable vesica, the cross on the apex
        for x, h in ((-1.05, 2.4), (0, 3.0), (1.05, 2.4)):
            opening(m, x, 0, g + 1.9, .55, h, "glass", arch=4, trim="caen")
        opening(m, 0, 0, g + 6.6, .5, 1.0, "glass", arch=4, trim="caen")
        box(m, -.07, .07, -.37, -.23, g + OLD_RIDGE - .1, g + OLD_RIDGE + .95, "caen")
        box(m, -.28, .28, -.39, -.21, g + OLD_RIDGE + .5, g + OLD_RIDGE + .64, "caen")
    pu = 9.0                              # the south porch, rendered, its doorway pointed
    quad(pu - 1.4, pu + 1.4, -2.7, .1, base - .02, g + 2.5, "stmary-render")
    gable("v", -2.7, .1, pu - 1.4, pu + 1.4, g + 2.5, g + 4.3, "stmary-render", oh=.25, end=.25, drop=.3)
    with wall(m, P(pu - 1.4, -2.7), P(pu + 1.4, -2.7)):
        pointed_opening(0, g, 1.15, 2.35, "umber")

    # ---- the 1984 work: the link, the wings and the tall hipped nave --------------------------------------------------------
    nudge = lambda q: (q[0] + n[0] * .02, q[1] + n[1] * .02)   # 2 cm into the north block: no shared edge
    link = [P(te, vn), P(ub, vn), nudge(ring[2]), nudge(ring[15])]
    prism(m, link, base - .02, g + LINK_EAVE, "stmary-newbrick")
    gable("v", 4.4, 16.2, te, ub, g + LINK_EAVE, g + LINK_RIDGE, "stmary-newbrick", tile="stmary-newtile")
    windows(ring[15], P(te, vn), [-2.0, 2.0], g + .9, 1.0, 2.1)
    north = ring[2:16]
    prism(m, north, base, g + WING_EAVE, "stmary-newbrick")
    for i, (a, b) in edges(north):
        w = math.dist(a, b)
        if i < len(north) - 1 and w > 5:
            k = int((w - 1) // 3.5)
            windows(a, b, [-w / 2 + w * (j + .5) / k for j in range(k)], g + 1.0, 1.0, 2.0)
    gable("u", (uv(ring[13])[0] + uv(ring[14])[0]) / 2, 5.9, 14.6, 24.45, g + WING_EAVE, g + WING_RIDGE, "stmary-newbrick",
          tile="stmary-newtile")
    gable("u", 13.0, uv(ring[7])[0], 14.3, 23.0, g + WING_EAVE, g + WING_RIDGE - .1, "stmary-newbrick", mid=17.0,
          tile="stmary-newtile")
    quad(5.9, 13.0, 15.5, 24.3, g + WING_EAVE - .2, g + NAVE_EAVE, "stmary-newbrick")
    oh, uc = .35, 9.45
    rings = [[(*P(u, v), z) for u, v in ((5.9 - oh, 15.5 - oh), (13.0 + oh, 15.5 - oh), (13.0 + oh, 24.3 + oh), (5.9 - oh, 24.3 + oh))]
             for z in (g + NAVE_EAVE - .35, g + NAVE_EAVE - .12)]
    rings.append([(*P(u, v), g + NAVE_RIDGE) for u, v in ((uc - .1, 19.3), (uc + .1, 19.3), (uc + .1, 21.6), (uc - .1, 21.6))])
    solid(m, rings, "stmary-newtile")

    # ---- the tower: three stages, string courses, quoins, diagonal buttresses, the parapet ----------------------------------
    quad(tw - .12, te - .05, ts - .12, tn + .12, base - .04, g + .5, "caen")
    quad(tw, te, ts, tn, base, g + PARAPET, "stmary-brick")
    for z, out in ((S1, .1), (S2, .1), (BAND, .14)):
        quad(tw - out, te + out, ts - out, tn + out, g + z - .13, g + z + .13, "caen")
    quad(tw - .07, te + .07, ts - .07, tn + .07, g + PARAPET - .05, g + PARAPET + .15, "caen")
    quad(tw + .3, te - .3, ts + .3, tn - .3, g + PARAPET + .1, g + PARAPET + .17, "lead")   # the leaded roof inside the parapet

    def quoins(cu, cv, su, sv, z0, z1, h=.32):
        """Alternating long and short dressings up a corner (cu, cv); su, sv point from the corner into the wall."""
        k, z = 0, z0
        while z + h <= z1:
            a, b = (.55, .3) if k % 2 else (.3, .55)
            quad(*sorted((cu - su * .035, cu + su * a)), *sorted((cv - sv * .035, cv + sv * b)), z, z + h, "caen")
            k, z = k + 1, z + h
    for cu, cv, su, sv, z0 in ((tw, ts, 1, 1, 6.5), (tw, tn, 1, -1, 6.5), (te, tn, -1, -1, OLD_RIDGE)):
        quoins(cu, cv, su, sv, g + z0, g + PARAPET - .05)
    for cu, cv, dv in ((tw, ts, -1), (tw, tn, 1)):   # the diagonal buttresses at the west angles, in two offsets
        a = angle(-1, dv)
        for c, half, wide, z0, z1 in ((.45, .7, .3, base - .02, g + 3.2), (.3, .55, .25, g + 3.25, g + 6.4)):
            x, y = P(cu - c * .7071, cv + dv * c * .7071)
            obox(m, x, y, half, wide, z0, z1, a, "stmary-brick")
            obox(m, x, y, half + .06, wide + .05, z1 - .05, z1 + .15, a, "caen")

    with wall(m, P(tw, ts), P(te, ts)):   # the south face: the sundial and the clock (no numerals), a bell opening
        x = -1.0 - (tw + te) / 2           # on the bell opening's axis
        box(m, x - .6, x + .6, -.06, .02, g + 4.6, g + 6.1, "stmary-dial")
        rod(m, (x, -.02, g + 5.9), (x, -.55, g + 5.35), .03, "gold")
        zc, r = g + 8.6, .72
        rod(m, (x, .1, zc), (x, -.16, zc), r * 1.1, "gold", 16)
        rod(m, (x, .05, zc), (x, -.2, zc), r, "stmary-dial", 16)
        for i in range(12):
            q = i * math.pi / 6
            box(m, x + .82 * r * math.sin(q) - .04, x + .82 * r * math.sin(q) + .04, -.235, -.19,
                zc + .82 * r * math.cos(q) - .06, zc + .82 * r * math.cos(q) + .06, "gold")
        rod(m, (x, -.22, zc), (x - .33 * r, -.22, zc + .2 * r), .035, "gold")
        rod(m, (x, -.235, zc), (x + .4 * r, -.235, zc + .55 * r), .03, "gold")
    faces = [(P(tw, ts), P(te, ts), -1.0 - (tw + te) / 2), (P(tw, tn), P(tw, ts), 0), (P(te, tn), P(tw, tn), 0),
             (P(te, ts), P(te, tn), 0)]
    for i, (a, b, x) in enumerate(faces):     # a louvred bell-chamber opening in each face
        with wall(m, a, b):
            opening(m, x, 0, g + 11.4, .8, 1.75, "soot", trim="caen")
            for k in range(1, 5):
                box(m, x - .31, x + .31, -.12, -.05, g + 11.4 + k * .34 - .03, g + 11.4 + k * .34 + .03, "stone-dark")
            if i in (1, 2):                    # small lights to the clock stage
                opening(m, x, 0, g + 8.2, .45, .6, "soot", trim="caen")
            if i == 1:                         # the west window
                opening(m, 0, 0, g + 2.2, 1.1, 2.6, "glass", arch=6, trim="caen")
                box(m, -.05, .05, -.1, -.03, g + 2.3, g + 4.25, "caen")

    # ---- the faceted stair turret at the south-east angle, rising over the parapet ------------------------------------------
    tu, tv, R = te - .95, ts - .4, .95
    quad(uv(ring[19])[0], te, 0, ts - .12, base - .04, g + .45, "caen")   # its footing, out to the outline

    def octagon(r):
        return [P(tu + r * math.cos(math.pi / 8 + k * math.pi / 4), tv + r * math.sin(math.pi / 8 + k * math.pi / 4))
                for k in range(8)]
    prism(m, octagon(R), base - .06, top - .75, "stmary-brick")
    prism(m, octagon(R + .12), top - .9, top - .6, "caen")
    prism(m, octagon(R + .04), top - .65, top - .2, "stmary-brick")
    prism(m, octagon(R + .12), top - .22, top, "caen")
    for k in (0, 4, 5, 6, 7):                 # stone dressings up its outer angles
        q = math.pi / 8 + k * math.pi / 4
        x, y = P(tu + R * math.cos(q), tv + R * math.sin(q))
        a = angle(-math.sin(q), math.cos(q))
        z, j = g + .5, 0
        while z + .36 <= top - .95:
            obox(m, x, y, .19 if j % 2 else .15, .035, z, z + .36, a, "caen")
            z, j = z + .36, j + 1
    f = R * math.cos(math.pi / 8)
    for z in (3.0, 7.4, 11.8):                # slit lights on its south facet
        quad(tu - .08, tu + .08, tv - f - .04, tv - f + .03, g + z, g + z + .65, "black")
    x, y = P(tu, tv)
    rod(m, (x, y, top - .05), (x, y, top + 1.1), .035, "gold", 6)   # the weathervane
    obox(m, x, y, .45, .025, top + .8, top + .88, angle(1, 0), "gold")   # the vane's arrow, its tail and a ball under it
    x2, y2 = P(tu - .36, tv)
    obox(m, x2, y2, .1, .02, top + .7, top + .98, angle(1, 0), "gold")
    lathe(m, x, y, [(top + .4, .03), (top + .45, .09), (top + .55, .09), (top + .6, .03)], "gold", 8)
    return m
