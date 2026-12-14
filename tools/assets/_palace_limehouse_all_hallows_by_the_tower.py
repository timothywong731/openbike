"""All Hallows by the Tower, Byward Street (Grade I, Historic England list entry 1064671; OSM osm-59213570).

The list entry: the City's oldest church, Saxon and medieval, its outer walls refaced in squared rubble in a C15 style; a plain west
tower of red brick of 1658-59 with a wooden modillion cornice; arcades, the centre of the east end, the roof and the steeple rebuilt
after the war to a new design by Seely and Paget (Lord Mottistone, rededicated 1957, the spire 1958): an elaborate copper-covered
steeple rising through a circular balustrade of Portland stone; a C19/C20 Gothic north porch and vestry; a C20 brick and stone
south-west wing. Look-only photographs (not traced, not measured): Wikimedia Commons "Southeastern View of All Hallows-by-the-Tower"
and "All Hallows by the Tower - North Porch & Vestry" (Geograph 7065880), both CC BY-SA.

Heights from palace_limehouse_survey.json and the EA 1 m DSM read across the plan. The DSM's building sits 3.25 m west of OSM's
outline (best overlap of the DSM over 5.5 m with the outline), so the DSM's parts are placed 3.25 m east, on the outline: the tower
6 m square on its north-west (the DSM's top, 47.36 m OD, sits on its steeple, so the vane's tip is the survey top); the nave's
copper-green roof ridged at 14.85 m over the ground along y = -1.75, between clerestory walls at y -7 and 3.25; the battlemented
aisles at 7.7; the south-west wing flat at 10.6; the porch and vestry range on the slanted west edge 11-12.7, the flat north range
9.6. Steeple stages from the photograph scaled between the nave ridge and the DSM top: the cornice 19.4, the balustrade 21-22, the
open lantern to 24.3, the ball finials 25.8, the upper stage and its cap to 28.7, the needle to 34.1, the weathercock to 35.0.
Built by palace_limehouse_landmarks.py.
"""
import math

INSCRIPTIONS = {}   # the list entry cites no inscription to letter
FINISH = {
    "ahbt-brick": "5f3a2f", "ahbt-brick-dress": "7a5040", "ahbt-nave-brick": "6a4639", "ahbt-rag": "a39a85",
    "ahbt-ashlar": "bfb39b", "ahbt-dress": "ddd3bd", "ahbt-copper": "7fb39c", "ahbt-copper-dark": "4e7d6c",
    "ahbt-roof": "8ea395", "ahbt-tile": "6e4236", "ahbt-wing": "5e4237", "ahbt-glass": "3a434b", "ahbt-dark": "2b2d30",
    "ahbt-cornice": "e6e0d2", "ahbt-door": "4a3527",
}

# Heights over the ground (p["ground"], 12.36 m OD)
AISLE, MERLON = 7.45, 8.4               # the aisles' wall top and their battlements
NAVE_EAVE, NAVE_RIDGE = 11.7, 14.85     # the clerestory walls and the nave's roof
NAVE_S, NAVE_N, NAVE_MID = -7.0, 3.25, -1.75
WING = 10.6                             # the south-west wing's flat roof
TOWER = (-17.0, 0.9, 3.0)               # centre x, y and half-width of the brick tower
CORNICE = 19.45                          # the tower's modillion cornice, the steeple's foot


def build(p):
    from civic import opening, wall
    from city_landmarks import box, ccw, clip, inside, lathe, obox, pointed, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    O = ccw([tuple(q) for q in p["outline"]])
    V = [tuple(q) for q in p["outline"]]     # as surveyed (counter-clockwise): V0 south-east ... V8 south

    def grow(pts, d):
        """The polygon offset outward by d (mitred), counter-clockwise in and out."""
        out = []
        for i, b in enumerate(pts):
            a, c = pts[i - 1], pts[(i + 1) % len(pts)]
            n1 = ((b[1] - a[1]) / math.dist(a, b), -(b[0] - a[0]) / math.dist(a, b))
            n2 = ((c[1] - b[1]) / math.dist(b, c), -(c[0] - b[0]) / math.dist(b, c))
            k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
            out.append((b[0] + (n1[0] + n2[0]) * k, b[1] + (n1[1] + n2[1]) * k))
        return out

    def capped(pts, z0, z1, side, top):
        """A prism with its sides in one finish and its top in another."""
        rings = [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]]
        m.profile(rings, [side] * (len(pts) + 1) + [top])

    def along(a, b, q):
        """q's distance along a wall from a to b, from the wall's midpoint (civic.wall's x)."""
        w = math.dist(a, b)
        return ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / w - w / 2

    def perp(x, z, w, h, lights, trim="ahbt-dress"):
        """A Perpendicular window in wall coordinates: a moulded pointed surround, the glass, mullions and a transom."""
        r = w / 2
        rise = 1.35 * r

        def course(dd, depth):
            a, za = r - dd, z + h - dd
            zs = za - rise * a / r
            pts = [(x - a, z + dd), (x + a, z + dd), (x + a, zs)] + pointed(x - a, x + a, zs, za, 4)[::-1] + [(x - a, zs)]
            return [(u, -depth, v) for u, v in pts]
        rings = [course(0, -.09), course(0, .14), course(min(.16, r * .19), .055)]
        m.profile(rings, [trim] * (2 * len(rings[0]) + 1) + ["ahbt-glass"])
        zs = z + h - rise
        for k in range(1, lights):
            u = x - r + w * k / lights
            box(m, u - .05, u + .05, -.1, -.03, z + .1, zs + .35 * rise, trim)
        box(m, x - r + .16, x + r - .16, -.09, -.04, z + h * .48, z + h * .48 + .1, trim)

    # ---- the plinth and the aisles: squared ragstone rubble, a flat leaded roof inside battlements -------------------------------
    prism(m, grow(O, .06), base, g + .45, "stone-dark")
    capped(O, base + .1, g + AISLE, "ahbt-rag", "lead")

    # The taller ranges on the outline, each 3 cm proud of the aisle walls it stands on.
    sw = grow(clip(clip(O, lambda q: -6.5 - q[0]), lambda q: -5.0 - q[1]), .03)                  # the south-west wing
    bay = grow(clip(clip(clip(O, lambda q: q[0] + 6.4), lambda q: -4.0 - q[0]), lambda q: -9.5 - q[1]), .03)   # the stone bay
    north = grow(clip(clip(clip(O, lambda q: q[0] + 12.9), lambda q: -1.4 - q[0]), lambda q: q[1] - 9.0), .03)  # north range
    tx, ty, th = TOWER
    tower = [(tx - th, ty - th), (tx + th, ty - th), (tx + th, ty + th), (tx - th, ty + th)]

    # The porch and vestry range along the slanted west edge (V4 to V5): u along it to the north-north-east, v into the church.
    V4, V5 = V[4], V[5]
    L = math.dist(V4, V5)
    d = ((V4[0] - V5[0]) / L, (V4[1] - V5[1]) / L)
    n = (d[1], -d[0])

    def UV(u, v):
        return (V5[0] + u * d[0] + v * n[0], V5[1] + u * d[1] + v * n[1])

    G0, G1, GV = L - 8.2, L, 9.0            # the gabled porch and vestry: its gable on the west edge
    R0, R1, RV = 6.0, G0 + .05, 7.0         # the lower range between it and the tower
    gable_ring = [UV(G0, 0), UV(G0, GV), UV(G1, GV), UV(G1, 0)]
    range_ring = [UV(R0, 0), UV(R0, RV), UV(R1, RV), UV(R1, 0)]
    nave_e = lambda y: V[0][0] + (y - V[0][1]) * (V[1][0] - V[0][0]) / (V[1][1] - V[0][1])   # the east wall (V0 to V1)
    tall = [sw, bay, north, tower, gable_ring, range_ring]

    def battlements(a, b):
        """Merlons on a parapet over a stone string course along the aisle wall from a to b, in runs clear of the taller ranges and
        the nave's gable."""
        w = math.dist(a, b)
        t, o = ((b[0] - a[0]) / w, (b[1] - a[1]) / w), ((b[1] - a[1]) / w, -(b[0] - a[0]) / w)
        ang = math.atan2(t[1], t[0])
        k = int(w // 1.3)
        step = w / k

        def at(s, off):
            return a[0] + t[0] * s - o[0] * off, a[1] + t[1] * s - o[1] * off

        keep = []
        for j in range(k):
            c = at((j + .5) * step, .3)
            keep.append(not (any(inside(c, poly) for poly in tall) or (a == V[0] and NAVE_S - .4 < c[1] < NAVE_N + .4)))
        j = 0
        while j < k:
            if not keep[j]:
                j += 1
                continue
            j1 = j
            while j1 + 1 < k and keep[j1 + 1]:
                j1 += 1
            s0, s1 = j * step + (.08 if j else .45), (j1 + 1) * step - (.08 if j1 < k - 1 else -.04)   # past the corner at the end
            half = (s1 - s0) / 2
            obox(m, *at((s0 + s1) / 2, -.04), half, .05, g + AISLE - .35, g + AISLE - .15, ang, "ahbt-dress")
            obox(m, *at((s0 + s1) / 2, .12), half, .25, g + AISLE - .05, g + AISLE + .25, ang, "ahbt-dress")
            for jj in range(j + (j % 2 == 0), j1 + 1, 2):   # odd slots: a crenel at each wall's first corner
                c = at((jj + .5) * step, .12)
                obox(m, *c, .38, .2, g + AISLE + .2, g + MERLON, ang, "ahbt-rag")
                obox(m, *c, .43, .23, g + MERLON, g + MERLON + .1, ang, "ahbt-dress")
            j = j1 + 1
    for i in range(len(V)):
        battlements(V[i], V[(i + 1) % len(V)])

    def buttress(a, b, x):
        with wall(m, a, b):
            box(m, x - .35, x + .35, -.75, .1, base + .24, g + 3.6, "ahbt-rag")
            box(m, x - .4, x + .4, -.8, .1, g + 3.6, g + 3.8, "ahbt-dress")
            box(m, x - .3, x + .3, -.45, .1, g + 3.8, g + 6.4, "ahbt-rag")
            box(m, x - .35, x + .35, -.5, .1, g + 6.4, g + 6.6, "ahbt-dress")

    # The north aisle on Byward Street (V1 to V2) and the south aisle (V8 to V0, V7 to V8): Perpendicular windows, buttresses.
    for a, b, ts, gaps in ((V[1], V[2], (.08, .27, .46, .65, .84), (.175, .365, .555, .745)),
                           (V[8], V[0], (.12, .37, .62, .87), (.245, .495, .745)),
                           (V[7], V[8], (.84,), ())):
        w = math.dist(a, b)
        with wall(m, a, b):
            for t in ts:
                perp((t - .5) * w, g + 2.3, 2.9, 4.3, 4)
        for t in gaps:
            buttress(a, b, (t - .5) * w)

    # ---- the east end (V0 to V1): the aisles' east windows and the nave's, under the parapet gable and its cross -------------------
    with wall(m, V[0], V[1]):
        for y, wd, lights in ((-10.6, 2.6, 3), (NAVE_MID, 3.8, 5), (6.0, 2.6, 3)):
            perp(along(V[0], V[1], (nave_e(y), y)), g + 2.0, wd, 4.9 if lights == 5 else 4.4, lights)

    # ---- the nave: brick clerestory walls under a low copper-green roof, a parapet gable to the east -----------------------------
    xw = tx + th - .3
    section = [(NAVE_S, g + 7.2), (NAVE_N, g + 7.2), (NAVE_N, g + NAVE_EAVE), (NAVE_MID, g + NAVE_RIDGE - .05), (NAVE_S, g + NAVE_EAVE)]
    solid(m, [[(xw, y, z) for y, z in section], [(nave_e(y) + .03, y, z) for y, z in section]], "ahbt-nave-brick")
    for b, s in ((NAVE_N, 1), (NAVE_S, -1)):
        k = (NAVE_RIDGE - NAVE_EAVE) / abs(b - NAVE_MID)
        low = (b + s * .35, g + NAVE_EAVE - .05 - .35 * k)
        q = .02 * (s > 0)
        sec = [low, (NAVE_MID, g + NAVE_RIDGE - .1 - q), (NAVE_MID, g + NAVE_RIDGE + .13 + q), (low[0], low[1] + .23)]
        solid(m, [[(xw - .2, y, z) for y, z in sec], [(nave_e(y) - .3, y, z) for y, z in sec]], "ahbt-roof")
        top = (nave_e(NAVE_MID) - .1, NAVE_MID, g + NAVE_RIDGE + .12)
        rod(m, (nave_e(b) - .1, b, g + NAVE_EAVE - .05), top, .2, "ahbt-dress")
    ex = nave_e(NAVE_MID) - .1
    box(m, ex - .1, ex + .1, NAVE_MID - .1, NAVE_MID + .1, g + NAVE_RIDGE, g + NAVE_RIDGE + 1.5, "ahbt-dress")
    box(m, ex - .08, ex + .08, NAVE_MID - .45, NAVE_MID + .45, g + NAVE_RIDGE + .9, g + NAVE_RIDGE + 1.1, "ahbt-dress")
    ea, eb = (nave_e(NAVE_S) + .03, NAVE_S), (nave_e(NAVE_N) + .03, NAVE_N)
    with wall(m, ea, eb):
        perp(along(ea, eb, (nave_e(NAVE_MID), NAVE_MID)), g + 8.1, 3.2, 3.9, 5)

    # ---- the south-west wing (brick, stone dressings) and the stone bay beside the south aisle ---------------------------------
    capped(sw, base + .12, g + WING, "ahbt-wing", "lead")
    prism(m, grow(sw, .05), g + WING - .2, g + WING + .1, "ahbt-dress")
    a, b = V[6], V[7]
    w = math.dist(a, b)
    with wall(m, a, b):
        for t in (.2, .4, .6, .8):
            for z, h in ((1.0, 2.1), (5.4, 2.3)):
                opening(m, (t - .5) * w, -.03, g + z, 1.3, h, "ahbt-glass", trim="ahbt-dress")
    capped(bay, base + .14, g + 9.0, "ahbt-ashlar", "lead")
    for i, (a, b) in enumerate(zip(bay, bay[1:] + bay[:1])):
        w = math.dist(a, b)
        if w < 1.5:
            continue
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        o = ((b[1] - a[1]) / w, -(b[0] - a[0]) / w)
        for j in range(int(w // 1.2)):
            s = (j + .5) * w / int(w // 1.2)
            obox(m, a[0] + (b[0] - a[0]) * s / w - o[0] * .15, a[1] + (b[1] - a[1]) * s / w - o[1] * .15, .3, .18, g + 9.0 - .05,
                 g + 9.6, ang, "ahbt-ashlar")

    # ---- the north range: ashlar and rubble, two storeys, a parapet -----------------------------------------------------------
    capped(north, base + .16, g + 9.6, "ahbt-rag", "lead")
    prism(m, grow(north, .06), g + 9.45, g + 9.75, "ahbt-dress")
    with wall(m, V[3], V[4]):                # its front on Byward Street
        w = math.dist(V[3], V[4])
        for x in (-w / 2 + 1.6, -w / 2 + 4.2, -w / 2 + 6.8):
            perp(x, g + 1.2, 1.5, 2.4, 2)
            perp(x, g + 5.3, 1.5, 2.6, 2)
    with wall(m, V[2], V[3]):
        perp(0, g + 5.3, 1.5, 2.6, 2)

    # ---- the porch and vestry: ashlar, its west gable with a Perpendicular window, the porch door at the north corner ------------
    def range_solid(u0, u1, v0, v1, eave, ridge, across, color, foot):
        """Walls from the base to a gable: across True runs the ridge along v (gables at u0, u1), else along u (gables at v0, v1)."""
        if across:
            sec = [(u0, foot), (u1, foot), (u1, eave), ((u0 + u1) / 2, ridge - .05), (u0, eave)]
            solid(m, [[(*UV(u, v), z) for u, z in sec] for v in (v0, v1)], color)
        else:
            sec = [(v0, foot), (v1, foot), (v1, eave), ((v0 + v1) / 2, ridge - .05), (v0, eave)]
            solid(m, [[(*UV(u, v), z) for v, z in sec] for u in (u0, u1)], color)

    def range_roof(u0, u1, v0, v1, eave, ridge, across, oh=.3, end=(.3, .3)):
        b0, b1, a0, a1 = (u0, u1, v0, v1) if across else (v0, v1, u0, u1)
        mid = (b0 + b1) / 2
        for bb in (b0, b1):
            s = 1 if bb > mid else -1
            k = (ridge - eave) / abs(bb - mid)
            low = (bb + s * oh, eave - .05 - oh * k)
            q = .02 * (s > 0)
            sec = [low, (mid, ridge - .1 - q), (mid, ridge + .13 + q), (low[0], low[1] + .23)]
            at = (lambda bv, av: UV(bv, av)) if across else (lambda bv, av: UV(av, bv))
            solid(m, [[(*at(bv, av), z) for bv, z in sec] for av in (a0 - end[0], a1 + end[1])], "ahbt-tile")

    ge, gr = g + 8.8, g + 12.7
    range_solid(G0, G1, -.04, GV, ge, gr, True, "ahbt-ashlar", base + .18)
    range_roof(G0, G1, -.04, GV, ge, gr, True, oh=.25, end=(-.35, .3))
    gm = (G0 + G1) / 2
    for u in (G0, G1):                       # the west gable's coping and kneelers
        rod(m, (*UV(u, -.12), ge - .1), (*UV(gm, -.12), gr + .2), .2, "ahbt-dress")
        q = UV(u + (.25 if u == G0 else -.25), -.12)
        obox(m, *q, .35, .3, ge - .45, ge + .05, math.atan2(d[1], d[0]), "ahbt-dress")
    with wall(m, UV(G1, -.04), UV(G0, -.04)) as w:
        perp(0, g + 4.9, 3.0, 3.4, 4)                       # the upper window
        perp(.9, g + 1.0, 2.6, 2.5, 4)                      # the lower window
        perp(-w / 2 + .85, base + .3, 1.05, g + 2.6 - base, 1, trim="ahbt-dress")   # the porch door at the north corner
        box(m, -w / 2 + .45, -w / 2 + 1.25, -.12, -.06, base + .32, g + 2.0, "ahbt-door")
        box(m, -w / 2 + .05, w / 2 - .05, -.12, .05, g + 4.55, g + 4.72, "ahbt-dress")   # the string course

    # ---- the lower range between the porch and the tower: rubble walls, a tiled roof, a brick chimney --------------------------
    re_, rr = g + 8.0, g + 11.0
    range_solid(R0, R1, -.02, RV, re_, rr, False, "ahbt-rag", base + .2)
    range_roof(R0, R1, -.02, RV, re_, rr, False, end=(-.05, -.1))
    with wall(m, UV(R1, -.02), UV(R0, -.02)) as w:
        for x in (-w / 4, w / 4):
            opening(m, x, 0, g + 1.3, 1.0, 1.9, "ahbt-glass", trim="ahbt-dress")
            opening(m, x, 0, g + 4.9, 1.0, 1.8, "ahbt-glass", trim="ahbt-dress")
    cx, cy = UV((R0 + R1) / 2 + 1.0, RV / 2 + .9)
    obox(m, cx, cy, .55, .4, g + 8.5, rr + 1.4, math.atan2(d[1], d[0]), "ahbt-brick")
    obox(m, cx, cy, .62, .47, rr + 1.4, rr + 1.6, math.atan2(d[1], d[0]), "ahbt-dress")

    # ---- the tower: plain red brick, a stone band, louvred round-arched belfry lights, the modillion cornice -----------------------
    prism(m, grow(tower, .12), base - .05, g + .5, "ahbt-dress")
    prism(m, tower, base + .22, g + CORNICE - .7, "ahbt-brick")
    prism(m, grow(tower, .06), g + 14.2, g + 14.42, "ahbt-dress")
    prism(m, grow(tower, .06), g + CORNICE - .7, g + CORNICE - .45, "ahbt-cornice")
    prism(m, grow(tower, .45), g + CORNICE - .3, g + CORNICE - .05, "ahbt-cornice")
    prism(m, grow(tower, .38), g + CORNICE - .05, g + CORNICE, "ahbt-cornice")
    prism(m, grow(tower, .2), g + CORNICE - .45, g + CORNICE - .3, "ahbt-cornice")
    for i, (a, b) in enumerate(zip(tower, tower[1:] + tower[:1])):
        with wall(m, a, b) as w:
            for j in range(13):                                 # modillions under the corona
                x = -w / 2 + .3 + (w - .6) * j / 12
                box(m, x - .07, x + .07, -.42, -.18, g + CORNICE - .44, g + CORNICE - .31, "ahbt-cornice")
            opening(m, 0, 0, g + 15.0, 1.3, 2.8, "ahbt-dark", arch=6, trim="ahbt-brick-dress")
            for k in range(1, 6):
                box(m, -.5, .5, -.13, -.04, g + 15.0 + k * .38, g + 15.0 + k * .38 + .06, "ahbt-brick-dress")
            if i != 1:                                          # not on the east face, behind the nave roof
                opening(m, 0, 0, g + 9.8, .8, 1.6, "ahbt-dark", arch=6, trim="ahbt-brick-dress")
            if i == 3:                                          # the west doorway
                opening(m, 0, 0, base + .3, 1.5, g + 3.2 - base, "ahbt-door", arch=6, trim="ahbt-dress")

    # ---- the steeple: copper over the cornice, the Portland balustrade, the open lantern, ball finials, the needle and vane --------
    c0 = g + CORNICE
    lathe(m, tx, ty, [(c0 - .08, 2.55), (c0 + .45, 2.3), (c0 + 1.15, 2.08), (c0 + 1.62, 2.02)], "ahbt-copper", 16)
    lathe(m, tx, ty, [(c0 + 1.55, 2.12), (c0 + 1.8, 2.12)], "ahbt-dress", 16)               # the balustrade's plinth
    for k in range(24):
        q = k * math.tau / 24
        x, y = tx + 2.0 * math.cos(q), ty + 2.0 * math.sin(q)
        lathe(m, x, y, [(c0 + 1.78, .07), (c0 + 2.0, .1), (c0 + 2.25, .06), (c0 + 2.47, .07)], "ahbt-dress", 4)
    lathe(m, tx, ty, [(c0 + 2.45, 2.14), (c0 + 2.68, 2.14)], "ahbt-dress", 16)              # its rail
    lathe(m, tx, ty, [(c0 + 1.58, 1.15), (c0 + 4.95, 1.15)], "ahbt-copper-dark", 16)        # the lantern's dark core
    lathe(m, tx, ty, [(c0 + 1.6, 1.62), (c0 + 2.66, 1.62)], "ahbt-copper", 16)             # its base within the balustrade
    for k in range(8):                                                                     # eight piers between the openings
        q = (k + .5) * math.tau / 8
        x, y = tx + 1.4 * math.cos(q), ty + 1.4 * math.sin(q)
        obox(m, x, y, .2, .26, c0 + 2.6, c0 + 4.85, q + math.pi / 2, "ahbt-copper")
        x, y = tx + 1.3 * math.cos(q - math.pi / 8), ty + 1.3 * math.sin(q - math.pi / 8)  # the arch heads over the openings
        obox(m, x, y, .3, .14, c0 + 4.35, c0 + 4.82, q - math.pi / 8 + math.pi / 2, "ahbt-copper")
    lathe(m, tx, ty, [(c0 + 4.8, 1.68), (c0 + 5.1, 1.68), (c0 + 5.2, 1.9), (c0 + 5.45, 1.9)], "ahbt-copper", 16)
    for k in range(4):                                                                     # the four ball finials
        q = (k + .5) * math.tau / 4
        x, y = tx + 1.6 * math.cos(q), ty + 1.6 * math.sin(q)
        lathe(m, x, y, [(c0 + 5.38, .17), (c0 + 5.85, .14), (c0 + 5.9, .06)], "ahbt-copper", 4)
        lathe(m, x, y, [(c0 + 5.88, .05), (c0 + 5.95, .2), (c0 + 6.15, .26), (c0 + 6.35, .2), (c0 + 6.43, .04)], "gilt", 8)
    lathe(m, tx, ty, [(c0 + 5.4, 1.55), (c0 + 5.85, 1.25), (c0 + 6.05, 1.02), (c0 + 7.45, 1.0), (c0 + 7.5, 1.14),
                      (c0 + 7.72, 1.14), (c0 + 7.75, 1.0), (c0 + 8.05, .94), (c0 + 8.45, .7), (c0 + 8.85, .5), (c0 + 9.05, .43),
                      (c0 + 9.1, .5), (c0 + 9.3, .5), (c0 + 9.35, .4), (c0 + 14.65, .05)], "ahbt-copper", 12)
    for k in range(4):                                                                     # the upper stage's small openings
        q = k * math.tau / 4
        x, y = tx + .99 * math.cos(q), ty + .99 * math.sin(q)
        obox(m, x, y, .03, .22, c0 + 6.35, c0 + 7.2, q, "ahbt-copper-dark")
    top = p["top"]
    lathe(m, tx, ty, [(c0 + 14.55, .04), (c0 + 14.62, .14), (c0 + 14.8, .17), (c0 + 14.98, .13), (c0 + 15.05, .03)], "gilt", 8)
    rod(m, (tx, ty, c0 + 15.0), (tx, ty, top), .03, "gilt", 6)
    obox(m, tx + .1, ty, .42, .02, top - .5, top - .3, 0, "gilt")                        # the weathercock
    obox(m, tx - .3, ty, .1, .012, top - .45, top - .1, 0, "gilt")
    return m


MODELS = {"all-hallows-by-the-tower": build}
