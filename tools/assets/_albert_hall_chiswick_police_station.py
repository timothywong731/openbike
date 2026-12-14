"""Chiswick Police Station (former), 209-211 Chiswick High Road (not listed; OSM osm-205748416, "Chiswick Police Station", 831 m2).

A Metropolitan Police station of the early 1970s, closed and sold for redevelopment since (a route walk in 2026 found it in
scaffolding; this models the building, not the scaffold). Four storeys under a flat roof, set back behind a forecourt car park on
the south side of the High Road: a ground storey of red brick with a strip of clerestory lights under the first-floor spandrel; three
upper floors of ribbon windows (white aluminium frames: a dark lower panel, a main light and frosted upper lights) between storey-high
red brick panels, on bands of pale grey concrete spandrel panels, under a deep grey parapet band. At the west end, the entrance bay:
wider glazing with three stacked board-marked concrete balcony fronts in relief, the blue lamp on its iron bracket over the blue-framed
entrance, and a full-height brick end bay over an open undercroft, with the station's name on the brick and two flagpoles before it.
At the east end, a lower stepped wing with railed roof terraces. Behind, a two-storey brick custody range runs south, and a plant
tower rises over the middle of the plan. The name and Metropolitan Police crest over the undercroft are left off: a plain POLICE
(the owner's direction) stands on the brick in their place. Proportions from look-only open photographs of 2004-2010, before the
closure (not traced or measured): Wikimedia Commons Chiswick_Police_Station_(geograph_3608046).jpg (2009, the front from the forecourt),
Chiswick_police_-_4849583439.jpg (2010, the front and the stepped east end), Chiswick_Police_Station_-_95501734.jpg and
_-_95502436.jpg (2004, the balcony fronts and the blue lamp) and Chiswick_Police_station_-_geograph.org.uk_-_823076.jpg (2008, the
entrance, lamp, end bay and undercroft). "Former police station, Chiswick High Road, London W4 (geograph 4576788)" is the Victorian
station of 1872 across the road (now a restaurant), not this building.

The plan is the OSM outline. Heights from the EA 1 m LiDAR DSM across the plan (albert_hall_survey.json; the DSM sits about 1.5 m west
and 1 m back of the outline, the usual offset, so its features are moved by that): the main block's flat roof at 19.4 m OD (the
survey's eaves); the plant tower at 25.0 (the survey's top: a flat 9 x 10 m block of cells, not a tree or a mast, so no TOP) with a
plant room at 22.0 before it; the east wing at 16.2 at the front and 13.3 behind; the custody range at 13.3 with a small plant house
at 16.0. Built by albert_hall_landmarks.py.
"""
import math

NAME = "chiswick-police-station"
INSCRIPTIONS = [("POLICE", "Owner's direction (W5 brief): plain POLICE where the station's name is lettered on the brick end bay "
                           "(geograph 823076); the blue lamp per the same photograph")]
PALETTE = {"cpol-brick": "8f4836", "cpol-panel": "a8a8a4", "cpol-concrete": "a39f98", "cpol-frame": "dddad3", "cpol-dark": "3e464f",
           "cpol-roof": "7a7374", "cpol-door": "2d4c98", "cpol-lamp": "26389a", "cpol-letter": "ece6d8",
           "cpol-louvre": "86807f"}

DX, DY = 1.5, 1.0          # the DSM's features moved onto the outline
X_WING = 15.0 + DX         # the east wing's west side (frame x)
Y_STEP = 8.5 + DY          # where the east wing steps down from 16.2 to 13.3 m OD
UNDER = 3.1                # the upper floors' underside over the ground: the undercroft's soffit
BANDS = (4.0, 6.85, 9.7)   # the window bands' sills over the ground (2.85 m storeys)
GLAZED = 1.75              # a band's glazing: dark panel, main light, upper lights


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, lathe, prism
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    g, base, eave, top = p["ground"], p["ground_min"] - .25, p["eaves"], p["top"]
    v = [tuple(q) for q in p["outline"]]
    zbs = [g + b for b in BANDS]

    def cut(a, b, x):
        t = (x - a[0]) / (b[0] - a[0])
        return x, a[1] + t * (b[1] - a[1])

    def cut_y(a, b, y):
        t = (y - a[1]) / (b[1] - a[1])
        return a[0] + t * (b[0] - a[0]), y

    def frame(a, b):
        """Local coordinates along a wall (civic.wall): the world point at (x, y) and the local x of a world point."""
        w = math.dist(a, b)
        c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        return w, (lambda x, y: (mx + c * x - s * y, my + s * x + c * y)), (lambda q: (q[0] - mx) * c + (q[1] - my) * s)

    def window(x, ww, z, y=0.0, h=GLAZED):
        """A ribbon-window unit: white frame, a dark lower panel, a transom under the upper lights, a mullion if wide."""
        opening(m, x, y, z, ww, h, "glass", trim="cpol-frame")
        box(m, x - ww / 2 + .14, x + ww / 2 - .14, y - .09, y - .03, z + .14, z + .4, "cpol-dark")
        box(m, x - ww / 2 + .14, x + ww / 2 - .14, y - .09, y - .04, z + h - .5, z + h - .44, "cpol-frame")
        if ww > 1.7:
            box(m, x - .03, x + .03, y - .1, y - .05, z + .4, z + h - .14, "cpol-frame")

    def bands(x0, x1, zs, n, y=0.0, skip=lambda x0, x1, z: False, brick_first=True, first=1.0):
        """n windows between n + 1 (or n - 1) storey-high brick panels across x0..x1, on each band in zs; the first panel first
        times as wide as the others."""
        nb = n + 1 if brick_first else n - 1
        share = nb - 1 + first if brick_first else nb
        ww = min(2.0, (x1 - x0) / (n + .6 * share))
        bw = (x1 - x0 - n * ww) / share if nb else 0
        x = x0
        for k in range(n + nb):
            is_brick = (k % 2 == 0) == brick_first
            u = (bw * (first if k == 0 else 1)) if is_brick else ww
            for z in zs:
                if skip(x, x + u, z):
                    continue
                if is_brick:
                    box(m, x, x + u, y - .1, y + .06, z - .5, z + GLAZED, "cpol-brick")
                else:
                    window(x + u / 2, u - .04, z, y)
            x += u

    def railing(a, b, z, inset=.12):
        """Steel balustrade along a roof edge a-b (counter-clockwise), set in from it."""
        with wall(m, a, b) as w:
            n = max(2, int((w - .3) / .25))
            for k in range(n + 1):
                x = -w / 2 + .15 + (w - .3) * k / n
                box(m, x - .0125, x + .0125, inset - .0125, inset + .0125, z - .02, z + 1.0, "iron")
            box(m, -w / 2 + .1, w / 2 - .1, inset - .03, inset + .03, z + .98, z + 1.04, "iron")
            box(m, -w / 2 + .1, w / 2 - .1, inset - .02, inset + .02, z + .12, z + .16, "iron")

    # ---- the plan: the main block over a ground storey with the undercroft cut out of its west end, the east wing, the custody
    # range behind, the plant tower and plant room ----
    PR, PF = cut(v[1], v[10], X_WING + .1), cut(v[11], v[0], X_WING + .1)       # the main block's east side
    WR, WF = cut(v[1], v[10], X_WING), cut(v[11], v[0], X_WING)                 # the east wing's west side, inside the main block
    fw, fpt, flx = frame(v[11], v[0])                                           # the front: x from east (-) to west (+)
    XW, XE = fw / 2, flx(PF)
    XEND = XW - 4.0                                                             # the brick end bay over the undercroft
    XENT = XW - 10.5                                                            # the entrance bay
    n1, n2 = fpt(XEND, 0), fpt(XEND, 2.5)
    # the undercroft's back wall meets the west side 2.5 m in from the front
    fx, fy = (v[0][0] - v[11][0]) / fw, (v[0][1] - v[11][1]) / fw
    ex, ey = v[1][0] - v[0][0], v[1][1] - v[0][1]
    t = ((v[0][0] - n2[0]) * ey - (v[0][1] - n2[1]) * ex) / (fx * ey - fy * ex)
    n3 = (n2[0] + fx * t, n2[1] + fy * t)

    ground = offset([v[1], v[10], v[11], n1, n2, n3], [.04, .04, .04, 0, 0, .04])
    prism(m, ground, base, g + UNDER + .05, "cpol-panel")
    main = [v[0], v[1], PR, PF]
    prism(m, main, g + UNDER, eave, "cpol-panel")
    prism(m, offset(main, [.35] * 4), eave - .12, eave + .03, "cpol-roof")
    ring_hi = [(X_WING, Y_STEP - .1), cut_y(v[10], v[11], Y_STEP - .1), v[11], WF]
    ring_lo = [WR, v[10], cut_y(v[10], v[11], Y_STEP + .1), (X_WING, Y_STEP + .1)]
    hi, lo = g + 9.44, g + 6.54          # 16.2 and 13.3 m OD
    prism(m, offset(ring_hi, [0, 0, .03, 0]), g + UNDER - .02, hi, "cpol-panel")
    prism(m, offset(ring_hi, [.2] * 4), hi - .1, hi + .04, "cpol-roof")
    prism(m, offset(ring_lo, [.03, .03, 0, 0]), g + UNDER - .04, lo, "cpol-panel")
    prism(m, offset(ring_lo, [.2] * 4), lo - .1, lo + .04, "cpol-roof")
    custody = [v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[2]]
    prism(m, custody, base + .01, g + 6.54, "cpol-brick")
    prism(m, offset(custody, [.25] * 8), g + 6.46, g + 6.62, "cpol-roof")
    box(m, -5.0, -2.0, -25.0, -21.6, g + 6.3, 16.0, "cpol-panel")                     # the plant house on the custody range
    # the plant tower and the plant room before it
    box(m, -7.5, 1.2, -2.0, 8.0, g + 6.3, top - .15, "cpol-panel")
    box(m, -7.55, 1.25, -2.05, 8.05, top - .2, top, "cpol-roof")
    box(m, -7.3, .9, 7.9, 12.5, eave - .3, 22.0, "cpol-panel")
    box(m, -7.35, .95, 12.45, 12.55, 21.75, 22.05, "cpol-roof")
    box(m, -7.0, .7, 7.95, 8.08, 22.5, 24.4, "cpol-louvre")                             # louvres over the plant room
    box(m, 1.15, 1.28, -1.5, 7.5, 22.5, 24.4, "cpol-louvre")

    # ---- the front ----
    with wall(m, v[11], v[0]) as w:
        # upper floors: brick panels and windows on the three bands; the east wing's two
        bands(XE, XENT, zbs, 5, first=2.25)
        box(m, -XW - .04, -XW + 1.15, -.07, .05, zbs[0] - .5, zbs[1] + GLAZED, "cpol-brick")
        window((-XW + 1.2 + XE) / 2, XE - (-XW + 1.2) - .12, zbs[0], .03)
        # the open stair's landing on the second floor: a dark opening behind a railing
        x0, x1, z = -XW + 1.2, XE - .06, zbs[1]
        box(m, x0, x1, -.02, .08, z - .5, z + GLAZED + .2, "cpol-dark")
        k = max(2, int((x1 - x0 - .1) / .2))
        for i in range(k + 1):
            x = x0 + .05 + (x1 - x0 - .1) * i / k
            box(m, x - .0125, x + .0125, -.16, -.135, z - .52, z + .5, "iron")
        box(m, x0 + .02, x1 - .02, -.18, -.12, z + .48, z + .54, "iron")
        box(m, x0 + .02, x1 - .02, -.17, -.13, z - .4, z - .36, "iron")
        # the entrance bay: three units on each band, a sculpted concrete balcony front over each centre unit
        for z in zbs:
            cx = XENT + 2.98
            window(XENT + .83, 1.45, z)
            window(cx, 2.7, z)
            window(XENT + 5.43, 1.95, z)
            box(m, cx - 1.45, cx + 1.45, -.5, .05, z - .53, z + .43, "cpol-concrete")
            for x0, x1, z0, z1 in ((-1.4, -.95, -.5, .4), (-.65, -.4, -.05, .4), (-.1, .55, -.5, .4), (.7, .95, -.5, .05),
                                   (1.0, 1.4, -.5, .4)):
                box(m, cx + x0, cx + x1, -.9, -.45, z + z0, z + z1, "cpol-concrete")
        # the brick end bay, over the undercroft, wrapping the corner: a storey-high panel on each floor, the spandrel bands
        # crossing it; POLICE where the station's name is lettered
        for z0, z1 in ((g + UNDER - .05, zbs[0] + GLAZED), (zbs[1] - .5, zbs[1] + GLAZED), (zbs[2] - .5, eave - .02)):
            box(m, XEND, XW + .06, -.1, .05, z0, z1, "cpol-brick")
        inscription(m, "POLICE", 3.2, -.1, g + 3.8, "cpol-letter", x=XEND + 2.0, font="sans", cap=.42)
        box(m, XW - .5, XW - .03, .03, .5, base + .02, g + UNDER + .02, "cpol-brick")      # the corner pier
        opening(m, XEND + 1.6, 2.5, g + .02, 2.6, 2.7, "cpol-dark", trim="cpol-frame")     # the undercroft's glazed back
        for x in (XEND + .9, XEND + 3.0):                                                 # the flagpoles
            lathe(m, x, -1.6, [(base + .02, .12), (g + .25, .12), (g + .3, .07), (g + 11.0, .045)], "white", 6)
            lathe(m, x, -1.6, [(g + 10.98, .05), (g + 11.08, .08), (g + 11.2, .03)], "gilt", 6)
        # ground storey: a brick base under a strip of clerestory lights; the entrance's blue-framed screen; a side door
        for x0, x1 in ((-XW - .04, -1.45), (.25, XENT)):
            box(m, x0, x1, -.02, .1, base + .02, g + 2.4, "cpol-brick")
        opening(m, -.6, .04, g + .02, 1.5, 2.3, "cpol-dark", trim="cpol-frame")
        x = -XW + .55
        while x < XENT + 3.8:
            opening(m, x, .04, g + 2.45, .85, .6, "glass", trim="cpol-frame")
            x += 1.05
        dx = XENT + 5.43
        opening(m, dx, .04, g + .02, 1.95, 3.0, "glass", trim="cpol-door")
        box(m, dx - .03, dx + .03, -.09, .0, g + .1, g + 2.9, "cpol-door")
        box(m, dx - .85, dx + .85, -.09, .0, g + 2.27, g + 2.33, "cpol-door")
        # the blue lamp over the entrance: an iron wall bracket, a square lantern widening upward, its roof and finial
        lz, ly = g + 3.75, -.62
        box(m, dx - .08, dx + .08, -.06, .02, lz + .3, lz + .78, "iron")
        box(m, dx - .025, dx + .025, ly + .05, -.02, lz + .61, lz + .67, "iron")
        lathe(m, dx, ly, [(lz - .1, .1), (lz, .15)], "iron", 4)
        lathe(m, dx, ly, [(lz - .02, .14), (lz + .52, .22)], "cpol-lamp", 4)
        lathe(m, dx, ly, [(lz + .5, .27), (lz + .58, .27), (lz + .76, .1)], "iron", 4)
        lathe(m, dx, ly, [(lz + .74, .06), (lz + .92, .04), (lz + .96, .07), (lz + 1.02, .01)], "iron", 4)

    # ---- the west side: brick over the undercroft and the ground storey behind it ----
    with wall(m, v[0], v[1]) as w:
        box(m, -w / 2 - .06, w / 2 + .12, -.08, .03, g + UNDER - .06, eave - .03, "cpol-brick")
        for z in zbs:
            for x in (-1.0, 3.5):
                window(x, 1.3, z, -.08)
        box(m, -w / 2 + 2.7, w / 2, -.02, .1, base + .02, g + 2.4, "cpol-brick")
        for x in (0.0, 2.0, 4.0):
            opening(m, x, .04, g + 2.45, .85, .6, "glass", trim="cpol-frame")

    # ---- the back of the main block, over the custody range; the east wing's back; the yard's doors ----
    rw, rpt, rlx = frame(v[1], v[10])
    core = (rlx((-7.6, 0)), rlx((1.3, 0)))
    custody_x = (rlx(v[2]) - .1, rlx(v[9]) + .2)
    with wall(m, v[1], v[10]) as w:
        hidden = lambda x0, x1, z: (x1 > core[0] and x0 < core[1]) or (z < g + 6 and x1 > custody_x[0] and x0 < custody_x[1])
        bands(-w / 2 - .07, rlx(PR), zbs, 7, skip=hidden)
        window(rlx(WR) + 1.45, 1.6, zbs[0], .03)
        door = rlx((9.0, 0))
        opening(m, door, .04, g + .02, 3.4, 3.0, "cpol-dark", trim="cpol-panel")
        for x in (custody_x[1] + 1.5, door + 3.0, door + 5.0, door + 7.0):
            opening(m, x, .04, g + 1.0, 1.2, 1.4, "glass", trim="cpol-frame")

    # ---- the east wing's end: windows over a brick base, railed roof terraces ----
    with wall(m, v[10], v[11]) as w:
        step = -w / 2 + math.dist(v[10], cut_y(v[10], v[11], Y_STEP))
        bands(-w / 2 + .3, w / 2 - .3, zbs[:1], 4, brick_first=False)
        bands(step + .3, w / 2 - .3, zbs[1:2], 2, brick_first=False)
        box(m, -w / 2, w / 2 + .04, -.02, .1, base + .02, g + 2.4, "cpol-brick")
        x = -w / 2 + .6
        while x < w / 2 - .4:
            opening(m, x, .04, g + 2.45, .85, .6, "glass", trim="cpol-frame")
            x += 1.05
    railing(cut_y(v[10], v[11], Y_STEP + .1), v[11], hi)
    railing(v[11], WF, hi)
    railing(WR, v[10], lo)
    railing(v[10], cut_y(v[10], v[11], Y_STEP - .1), lo)

    # ---- the custody range: two floors of windows in brick ----
    for a, b in ((v[4], v[5]), (v[5], v[6]), (v[6], v[7])):
        with wall(m, a, b) as w:
            n = int((w - 1.0) / 3.0)
            for k in range(n):
                x = -w / 2 + .5 + (w - 1.0) * (k + .5) / n
                opening(m, x, 0, g + .9, 1.2, 1.5, "glass", trim="cpol-panel")
                opening(m, x, 0, g + 3.9, 1.2, 1.5, "glass", trim="cpol-panel")
    return m
