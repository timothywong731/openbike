"""Hammersmith Police Station, 226 Shepherd's Bush Road (Grade II, Historic England list entry 1362076; OSM osm-976661502).

The list entry: 1939 by Donald McMorran (Farquharson and McMorran) for the Metropolitan Police. Pink narrow brick on a concrete frame,
Portland stone and a Cornish granite plinth; three storeys and a basement; a five-bay front with a central entrance; rusticated
quoins; ground-floor metal casements under voussoirs in the slightly rusticated granite storey; first-floor windows in architrave
surrounds over a sill band; second-floor windows over the piers with keystones and blind recesses over; two blue lamps on iron
brackets; a pyramidal metal roof under a single tall stack of brick and Portland stone; a square-panelled porte cochere with a niche
over it to the access road and stable yard; stock-brick side and rear ranges with sashes under gauged brick heads, round two
courtyards. The carved coat of arms over the door is left off (civic crests stay off): a plain stone panel stands in its place.
Proportions from the list entry and look-only Wikimedia Commons photographs (Hammersmith_Police_Station_01.JPG, _05.JPG and
Hammersmith_Police_Station,_31_August_2020.jpg; not traced or measured).

Heights from the EA 1 m LiDAR (barnes_survey.json and the DSM across the plan): the front range's eaves at 17.4 m OD (the DSM's
front edge), its hip rising to 19.45; the porte cochere bay at the south end (x 9.3-13.4) 8 m high; the middle and rear ranges
flat at about 16.9; a flat stair block at the back at 19.78 (the survey's top). The DSM's front wall is 2.95 m behind the OSM
outline's front edge: that strip is the basement area behind the railings, so the front wall stands back and the area, kerb and
railings fill the outline. The stack is not in the DSM (its cells read as roof); it is set from the photographs, about 3.8 m over the
ridge (about 1.6 times its width over the eaves line in photograph 01), hence TOP. Built by barnes_landmarks.py.
"""
NAME = "hammersmith-police-station"
INSCRIPTIONS = [("POLICE", "Owner's direction (W5 brief): plain POLICE; blue lamps per NHLE 1362076")]
TOP = (23.3, "the tall brick-and-Portland-stone stack the list entry calls crucial to the composition stands about 3.8 m over the "
             "ridge in the Commons photographs; the EA DSM misses it, its 19.78 m top is the flat rear stair block")
PALETTE = {"hps-brick": "9e6c55", "hps-brick-shade": "855a48", "hps-granite": "d2d0c9", "hps-stock": "a99a7c",
           "hps-roof": "8b9095", "hps-blue": "26389a"}

SETBACK = 2.95        # the front wall behind the outline's front edge (the basement area)
XP = 9.3              # the main block's south end; the porte cochere bay beyond it
EAVES = 13.1          # over the ground: 17.41 m OD, the DSM's front edge
RIDGE = 19.45         # m OD, the DSM's hip
BAY = 3.7             # the five bays' pitch, from the photographs


def cut(a, b, x):
    """The point at x on the line through a and b."""
    t = (x - a[0]) / (b[0] - a[0])
    return x, a[1] + t * (b[1] - a[1])


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, rod, solid
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    eave = g + EAVES
    v = [tuple(q) for q in p["outline"]]

    # The plan: the front range (main block and the porte cochere bay), the middle and rear ranges, a bay on the access-road side,
    # the low stables south of the rear range and the rear stair block
    BL, _, FR, FL = offset([v[1], v[14], v[15], v[0]], [0, 0, SETBACK, 0])
    BP, FP = cut(v[1], v[14], XP), cut(FL, FR, XP)
    main = [BL, BP, FP, FL]
    porch = [BP, v[14], FR, FP]
    middle = [v[2], (-10.198, -10.9), (9.498, -9.198), (8.989, 6.9)]
    rear = [v[8], v[9], cut(v[9], v[10], 10.0), cut(v[11], v[8], 10.0)]
    stables = [cut(v[9], v[10], 9.9), v[10], v[11], cut(v[11], v[8], 9.9)]
    bay = [v[4], v[5], v[6], v[3]]

    def casement(x, y, z, w, h, rows=(.25, .5, .72)):
        """White glazing bars over a window's glass: a mullion and transoms."""
        box(m, x - .03, x + .03, y - .17, y - .1, z + .1, z + h - .1, "white")
        for k in rows:
            box(m, x - w / 2 + .1, x + w / 2 - .1, y - .16, y - .11, z + h * k - .03, z + h * k + .03, "white")

    def sash(x, z, w, h, y=0.0):
        """A side or rear sash under a gauged red-brick head."""
        opening(m, x, y, z, w, h, "glass", trim="white")
        box(m, x - .03, x + .03, y - .1, y - .04, z + .05, z + h - .05, "white")
        box(m, x - w / 2 - .12, x + w / 2 + .12, y - .06, y + .05, z + h, z + h + .3, "brick")

    # ---- the front range: granite storey, pink brick to the eaves, sill band, a hipped metal roof ----
    prism(m, offset(main, [-.1] * 4), base, g + 5.1, "hps-granite")
    prism(m, main, base + .02, eave - .1, "hps-brick")
    prism(m, offset(main, [-.08] * 4), g + 5.75, g + 5.9, "portland")
    prism(m, offset(main, [-.38] * 4), eave - .25, eave + .05, "hps-roof")
    solid(m, [[(x, y, z) for x, y in r] for r, z in ((offset(main, [-.35] * 4), eave), (offset(main, [3.5] * 4), RIDGE))],
          "hps-roof")

    with wall(m, FP, FL) as w:
        half = w / 2
        # the granite storey's rustication: proud courses with channelled joints
        for k in range(8):
            z0, z1 = g + k * .68 + .03, min(g + (k + 1) * .68 - .03, g + 5.07)
            box(m, -half - .04, half + .04, -.13, -.07, z0, z1, "hps-granite")
        # rusticated quoins at both corners, long and short in turn
        for k in range(16):
            z0 = g + 5.15 + k * .48
            for s in (-1, 1):
                a, b = (.9, .5) if (k + (s > 0)) % 2 else (.5, .9)
                x0, x1 = (half - a, half + .05) if s > 0 else (-half - .05, -half + a)
                box(m, x0, x1, -.05, b, z0, z0 + .42, "portland")
        for i in range(-2, 3):
            x = i * BAY
            # first floor: tall casements in architrave surrounds under a cornice
            box(m, x - .95, x + .95, -.07, .05, g + 5.85, g + 9.35, "portland")
            opening(m, x, -.07, g + 6.0, 1.35, 3.15, "glass", trim="portland")
            casement(x, -.07, g + 6.0, 1.35, 3.15)
            box(m, x - 1.12, x + 1.12, -.3, .04, g + 9.3, g + 9.5, "portland")
            if i:
                # ground floor: casements under granite voussoirs
                opening(m, x, -.13, g + 1.6, 1.3, 2.3, "glass", trim="hps-granite")
                casement(x, -.13, g + 1.6, 1.3, 2.3, (.33, .66))
                opening(m, x, -.13, g - .55, 1.0, .85, "glass", trim="hps-granite")
                box(m, x - .03, x + .03, -.23, -.17, g - .5, g + .25, "white")
                box(m, x - .85, x + .85, -.2, -.06, g + 3.92, g + 4.4, "portland")
                box(m, x - .17, x + .17, -.24, -.04, g + 3.95, g + 4.5, "portland")
                # second floor: over the piers, keystones and blind recesses over
                u = x - .5 * BAY * (1 if i > 0 else -1)
                opening(m, u, 0, g + 10.55, 1.15, 1.35, "glass", trim="portland")
                casement(u, 0, g + 10.55, 1.15, 1.35, (.5,))
                box(m, u - .16, u + .16, -.16, .05, g + 11.75, g + 12.35, "portland")
                box(m, u - .72, u + .72, -.02, .05, g + 12.3, g + 12.85, "hps-brick-shade")
        # the central entrance: a stone doorcase, POLICE on its frieze, a plain stone panel (no crest) above
        opening(m, 0, -.3, g + .5, 1.5, 3.0, "wood-dark", trim="portland")
        for s in (-1, 1):
            box(m, min(s * .75, s * 1.15), max(s * .75, s * 1.15), -.3, -.05, g + .5, g + 4.0, "portland")
        box(m, -1.6, 1.6, -.42, -.06, g + 3.95, g + 4.08, "portland")
        box(m, -1.45, 1.45, -.3, -.04, g + 4.0, g + 4.52, "portland")
        inscription(m, "POLICE", 2.8, -.3, g + 4.27, "iron", cap=.32)
        box(m, -.7, .7, -.25, .05, g + 4.5, g + 5.5, "portland")
        # the two blue lamps on iron brackets
        for s in (-1, 1):
            x, z, y = s * 1.5 * BAY, g + 4.25, -1.05
            box(m, x - .03, x + .03, y + .2, -.08, z - .03, z + .03, "iron")
            rod(m, (x, -.12, z - .55), (x, y + .35, z - .02), .025, "iron")
            lathe(m, x, y, [(z - .48, .1), (z - .4, .14)], "iron", 4)
            lathe(m, x, y, [(z - .42, .12), (z - .36, .17), (z + .08, .23)], "hps-blue", 4)
            lathe(m, x, y, [(z + .06, .27), (z + .14, .27), (z + .3, .09)], "iron", 4)
            lathe(m, x, y, [(z + .28, .07), (z + .45, .09)], "iron", 4)
        # the basement area: a sunken floor, the kerb wall and railings on the outline's front, steps to the door
        box(m, -half + .02, half - .02, -SETBACK + .35, -.1, base + .04, g - 1.2, "stone-dark")
        for x0, x1 in ((-half + .02, -1.8), (1.8, half + .05)):
            box(m, x0, x1, -SETBACK, -SETBACK + .35, base + .05, g + .45, "hps-granite")
            n = int((x1 - x0) / .25)
            for k in range(n + 1):
                x = x0 + .1 + (x1 - x0 - .2) * k / n
                box(m, x - .0125, x + .0125, -SETBACK + .16, -SETBACK + .19, g + .4, g + 1.42, "iron")
            box(m, x0 + .05, x1 - .05, -SETBACK + .13, -SETBACK + .22, g + 1.4, g + 1.46, "iron")
            box(m, x0 + .05, x1 - .05, -SETBACK + .15, -SETBACK + .2, g + .6, g + .65, "iron")
        for x0, x1 in ((-half + .03, -half + .32), (half - .3, half + .03)):
            box(m, x0, x1, -SETBACK + .3, -.08, base + .06, g + .45, "hps-granite")
        box(m, -1.55, 1.55, -1.2, -.12, g - 1.3, g + .5, "stone")
        for k in range(4):
            hw = 1.6 + .05 * k
            box(m, -hw, hw, -1.2 - (SETBACK - 1.2) * (k + 1) / 4, -1.0 + .03 * k, g - 1.25 - .02 * k, g + .4 - .1 * k, "stone")

    # the front range's north end, toward the access road: windows on three floors
    with wall(m, FL, BL) as w:
        for x in (-1.8, 1.8):
            opening(m, x, -.1, g + 1.6, 1.2, 2.3, "glass", trim="hps-granite")
            opening(m, x, 0, g + 6.0, 1.2, 2.8, "glass", trim="portland")
            opening(m, x, 0, g + 10.55, 1.1, 1.35, "glass", trim="portland")

    # the stack on the hip: a Portland stone base, brick, a stone cap
    cx = sum(q[0] for q in main) / 4
    cy = sum(q[1] for q in main) / 4
    top = TOP[0]
    box(m, cx - 1.1, cx + 1.1, cy - .65, cy + .65, RIDGE - 1.2, RIDGE + .9, "portland")
    box(m, cx - 1.0, cx + 1.0, cy - .55, cy + .55, RIDGE + .85, top - .3, "hps-brick")
    box(m, cx - 1.15, cx + 1.15, cy - .7, cy + .7, top - .35, top, "portland")

    # ---- the porte cochere bay: stone piers either side of the passage to the stable yard, brick over, a niche ----
    piers = ([BP, cut(BP, v[14], XP + .45), cut(FP, FR, XP + .45), FP],
             [cut(BP, v[14], v[14][0] - .45), v[14], FR, cut(FP, FR, FR[0] - .45)])
    for i, pier in enumerate(piers):
        prism(m, pier, base + .03 + .01 * i, g + 4.3, "portland")
    prism(m, porch, g + 4.2, g + 7.85, "hps-brick")
    prism(m, offset(porch, [-.02, -.06, -.06, -.02]), g + 7.8, g + 8.05, "portland")
    with wall(m, FR, FP) as w:
        box(m, -w / 2 - .02, w / 2 + .02, -.1, .05, g + 4.25, g + 4.95, "portland")
        for x in (-.8, 0, .8):
            box(m, x - .25, x + .25, -.14, -.05, g + 4.35, g + 4.85, "stone-dark")
        opening(m, 0, 0, g + 5.4, 1.0, 1.9, "stone-dark", arch=6, trim="portland")
    prism(m, [FP, FR, v[15], cut(v[15], v[0], XP)], base + .05, g - .03, "stone")
    a, b = XP + .46, v[14][0] - .46
    passage = [cut(v[13], v[14], a), cut(v[13], v[14], b), cut(FP, FR, FR[0] - .46), cut(FP, FR, a)]
    prism(m, offset(passage, [-.15, 0, .02, 0]), g - .3, g + .08, "stone")
    prism(m, [v[12], v[11], v[14], v[13]], g - .32, g + .05, "stone")
    prism(m, offset(passage, [0, 0, .02, 0]), g + 4.08, g + 4.22, "portland")
    for u in (.27, .73):
        for t in (.15, .38, .62, .85):
            (x0, y0), (x1, y1), (x2, y2), (x3, y3) = passage
            x = (1 - t) * ((1 - u) * x3 + u * x2) + t * ((1 - u) * x0 + u * x1)
            y = (1 - t) * ((1 - u) * y3 + u * y2) + t * ((1 - u) * y0 + u * y1)
            box(m, x - .55, x + .55, y - .6, y + .6, g + 4.02, g + 4.1, "stone-dark")

    # ---- the stock-brick ranges behind: flat roofs behind stone copings, sashes toward the access road and the yard ----
    for ring, z, color, d in ((middle, g + 12.7, "hps-stock", .04), (rear, g + 12.5, "hps-stock", .06),
                              (bay, g + 5.5, "hps-stock", .08), (stables, g + 4.5, "hps-stock", .1)):
        prism(m, ring, base + d, z, color)
        prism(m, offset(ring, [-.05] * 4), z - .15, z + .08, "portland")
    box(m, -9.6, -6.4, -16.85, -10.55, g + 12.0, 19.6, "hps-stock")
    box(m, -9.65, -6.35, -16.9, -10.5, 19.55, p["top"], "portland")

    with wall(m, middle[0], middle[1]) as w:          # the middle range toward the access road
        for x in (-7.2, -4.6, -2.0, 2.2, 4.8, 7.4):
            if not 0 < x < 6.0:
                sash(x, g + 1.2, 1.1, 1.8)
            sash(x, g + 5.6, 1.1, 1.9)
            sash(x, g + 9.4, 1.1, 1.9)
    with wall(m, middle[2], middle[3]) as w:          # and toward the stable yard
        for x in (-6.0, -3.0, 0.0, 3.0, 6.0):
            for z in (1.2, 5.6, 9.4):
                sash(x, g + z, 1.1, 1.8)
    with wall(m, bay[0], bay[1]) as w:                # the single-storey bay toward the access road
        for x in (-1.8, 0.0, 1.8):
            sash(x, g + 1.4, 1.0, 1.9)
    with wall(m, rear[0], rear[1]) as w:
        for x in (-1.5, 1.5):
            for z in (1.2, 5.6, 9.4):
                sash(x, g + z, 1.1, 1.8)
    with wall(m, stables[2], stables[3]) as w:        # the stables' doors on the yard
        for x in (-1.2, 1.2):
            opening(m, x, 0, g + .05, 1.4, 2.6, "wood-dark", trim="hps-brick")
    return m
