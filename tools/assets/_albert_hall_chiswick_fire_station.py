"""The former Chiswick Fire Station, 197 Chiswick High Road (not listed; OSM osm-205748412, "No 197 Chiswick Fire Station", 514 m2,
now a restaurant).

A late-Victorian fire station of 1891: red brick with stone dressings, three storeys under two Dutch (shaped) gables to
the street, the small one over the left bay and the big one over the middle and right bays, and a tall clock tower at the west end.
The ground storey is painted stone: three round-arched engine bays and an arched door on the left, under a plain stone fascia.
First-floor windows in stone architraves under triangular pediments; in the gables a two-light and a four-light window, the big one
under a carved hood. The tower: a two-storey arched opening (glazed today) in a stone
archivolt, a stage of paired round-headed windows on every face, a cornice, and a clock stage with a shaped gable on each face and a clock
on the front and both sides, corner pinnacles with balls and a slate pyramid behind. Proportions from look-only Wikimedia Commons photographs (not traced or
measured): No_197_Chiswick_Fire_Station,_Chiswick,_W4.jpg (the tower's stages and the gables), Old_Fire_Station,_Chiswick_High_Road,
_January_2021.jpg (the front square on: bays, fascia, engine-bay arches) and Chiswick_Fire_Station_(former)_-_geograph.org.uk_-_6615452.jpg
(the whole front from across the road), Old_fire_station_building,_Chiswick_High_Road,_London_W4_-_geograph.org.uk_-_4576653.jpg
(from the east: the gable-ended roof along the street, the tower's clock stage) and Top_of_Clock_Tower,_Old_Fire_Station,_Chiswick.jpg.

The plan is the OSM outline (the road graph shares it; the DSM puts the building about 1.5 m west and 2 m back of it, the usual
offset). Heights from the EA 1 m LiDAR DSM across the plan (albert_hall_survey.json): the street range 9.6 m deep under a slate roof
whose ridge runs along the street at 20.2 m OD, its eaves about 17.6 front and back; the tower's roof at 23.6 (the DSM's highest
cell; the survey's "top", 23.14, is a percentile over it), its gable finial over that, hence TOP; a flat one-storey range behind at
11.2 m OD, stepping down to about 9.6 at the back. Omitted: the restaurant's awnings and signs and its lettering on the fascia (the 2015
photograph shows the fascia carrying an earlier tenant's name, so nothing on it is historic), the phone boxes in front, the rear
range's openings (not seen from the road). Built by albert_hall_landmarks.py.
"""
import math

NAME = "chiswick-fire-station"
INSCRIPTIONS = []   # the fascia's CHISWICK FIRE STATION is the restaurant's: a 2015 photograph (geograph 4576653) shows the same
#                     fascia lettered with an earlier tenant's name, so no historic inscription survives on it; it is left plain
TOP = (23.9, "the tower's clock-stage gable finial stands about 0.3 m over its slate pyramid, the DSM's highest cell (23.6 m OD); "
             "the survey's 23.14 is a percentile over the tower")
PALETTE = {"cfs-brick": "a94a33", "cfs-slate": "6f6668", "cfs-paint": "ebe3d3"}

TW, TD = 3.0, 3.0          # the tower's width along the street and depth
DEPTH = 9.6                # the street range's depth
EAVE, RIDGE = 10.97, 13.55 # over the ground: the parapet's top and the ridge (20.2 m OD)
BAYS = (-3.4, -0.35, 2.7)  # the engine bays and the first-floor windows, along the front (+ is the viewer's right, west)
LEFT, BIG = (-3.4, 1.45, 12.9), (1.25, 2.4, 14.1)   # the gables: centre, half-width, apex over the ground


def gable(b, h, top=.35, foot=.18):
    """A Dutch gable's section, x across, z up from its foot: a kneeler, an ogee to a shoulder at half height, a second ogee to
    a flat top 2*top wide."""
    def ogee(u0, z0, u1, z1, n=3):   # 4 would put the middle three points in a line
        return [(u0 + (u1 - u0) * k / n, z0 + (z1 - z0) * (.5 - .5 * math.cos(math.pi * k / n))) for k in range(1, n + 1)]
    s = .62 * b
    right = [(b, 0), (b, foot)] + ogee(b, foot, s, .5 * h) + [(s - .1, .5 * h), (s - .1, .62 * h)] \
        + ogee(s - .1, .62 * h, top, h)
    return right + [(-u, z) for u, z in reversed(right)]


def build(p):
    from _barnes_old_fire_station_hammersmith import offset
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, prism, rod, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    v = [tuple(q) for q in p["outline"]]
    FL, FR = v[0], v[6]                     # the front's west and east ends
    w = math.dist(FL, FR)
    c, s = (FL[0] - FR[0]) / w, (FL[1] - FR[1]) / w
    mid = ((FL[0] + FR[0]) / 2, (FL[1] + FR[1]) / 2)

    def local(q):
        """Frame (x, y) to the front's frame: u along the front (west +), d behind it."""
        dx, dy = q[0] - mid[0], q[1] - mid[1]
        return dx * c + dy * s, -dx * s + dy * c

    def along(a, b, d):
        """u on the side edge a-b (frame points) at depth d behind the front."""
        (ua, da), (ub, db) = local(a), local(b)
        return ua + (ub - ua) * (d - da) / (db - da)

    half = w / 2
    xw = lambda d: along(FL, v[1], d)        # the west side
    xe = lambda d: along(FR, v[5], d)        # the east side
    u0 = half - TW                           # the tower's east face

    # ---- the one-storey rear range (frame coordinates): 11.2 m OD, stepping down at the back ----
    behind = lambda q, d0: local(q)[1] - d0
    prism(m, clip(clip(v, lambda q: behind(q, DEPTH)), lambda q: -behind(q, 28.603)), base, g + 4.6, "cfs-brick")
    prism(m, clip(v, lambda q: behind(q, 28.6)), base, g + 3.0, "cfs-brick")

    def sash(x, y, z, wd, h, mullions=1, transom=.7, trim="portland", arch=0):
        opening(m, x, y, z, wd, h, "glass", arch=arch, trim=trim)
        for k in range(mullions):
            u = x - wd / 2 + wd * (k + 1) / (mullions + 1)
            box(m, u - .04, u + .04, y - .14, y - .045, z + .1, z + h - (wd / 2 if arch else .1), "white")
        box(m, x - wd / 2 + .1, x + wd / 2 - .1, y - .15, y - .05, z + h * transom - .04, z + h * transom + .04, "white")

    def shaped(cx, b, z0, z1, y0=0.0, y1=.45, finial=.4, kneelers=True):
        """A brick Dutch gable on the wall plane, its stone coping, kneelers and a finial block."""
        h = z1 - z0
        slab_y(m, [(cx + u, z0 + z) for u, z in gable(b, h)], y0, y1, "cfs-brick")
        out = [(cx + u, z0 + z) for u, z in gable(b + .1, h + .1, .45)][1:-1]
        inn = [(cx + u, z0 + z) for u, z in gable(b - .05, h - .06, .3)][1:-1]
        slab_y(m, out + inn[::-1], y0 - .08, y1 + .04, "portland")
        for e in (-1, 1) if kneelers else ():
            box(m, cx + e * b - .18, cx + e * b + .18, y0 - .12, y1 + .06, z0 - .05, z0 + .32, "portland")
        box(m, cx - .32, cx + .32, y0 - .1, y1 + .06, z1 + .05, z1 + finial * .7, "portland")
        slab_y(m, [(cx - .38, z1 + finial * .7), (cx + .38, z1 + finial * .7), (cx, z1 + finial)], y0 - .12, y1 + .08, "portland")

    with wall(m, FR, FL):
        # ---- the street range and the tower's shaft ----
        # the parts overlap by 3 mm where they meet, so no two share a welded face (the QA reads that as mixed winding)
        main = [(-half, 0), (u0, 0), (u0, TD), (xw(TD), TD), (xw(DEPTH + .003), DEPTH + .003), (xe(DEPTH + .003), DEPTH + .003)]
        prism(m, main, base, g + EAVE, "cfs-brick")
        shaft = [(u0 - .003, 0), (half, 0), (xw(TD + .003), TD + .003), (u0 - .003, TD + .003)]
        prism(m, shaft, base, g + 12.2, "cfs-brick")
        solid(m, [[(xe(d), d, g + z) for d, z in ((.5, EAVE), (DEPTH / 2, RIDGE), (DEPTH + .25, EAVE))],
                  [(xw(d) - .01, d, g + z) for d, z in ((.5, EAVE), (DEPTH / 2, RIDGE), (DEPTH + .25, EAVE))]],
              ["cfs-brick"] + ["cfs-slate"] * 3 + ["cfs-brick"])                         # brick gable ends
        box(m, -half, u0, -.06, .48, g + EAVE - .02, g + EAVE + .15, "portland")                 # the parapet's coping
        box(m, -half, LEFT[0] - LEFT[1] - .1, 0, .45, g + EAVE + .15, g + 11.5, "cfs-brick")  # the left end's parapet
        box(m, -half - .02, LEFT[0] - LEFT[1] - .05, -.06, .5, g + 11.5, g + 11.65, "portland")
        for x0, x1, d0, d1, top in ((-half + .05, -half + .8, .3, 1.1, 12.5), (-1.95, -1.3, .7, 1.4, 13.4)):   # stacks
            box(m, x0, x1, d0, d1, g + EAVE - .3, g + top - .15, "cfs-brick")
            box(m, x0 - .1, x1 + .1, d0 - .1, d1 + .1, g + top - .2, g + top, "cfs-brick")
            lathe(m, (x0 + x1) / 2, (d0 + d1) / 2, [(g + top - .05, .14), (g + top + .4, .11)], "cfs-brick", 6)

        # ---- the ground storey: painted stone, three engine bays and the side door, under the lettered fascia ----
        box(m, -half, u0, -.15, .003, base, g + 4.0, "cfs-paint")
        box(m, -half - .02, u0, -.3, 0, g + 4.0, g + 4.7, "cfs-paint")
        box(m, -half - .06, u0 + .04, -.42, 0, g + 4.7, g + 4.92, "cfs-paint")
        for cx in BAYS:
            sash(cx, -.15, g + .02, 2.3, 3.75, mullions=2, transom=.6, trim="cfs-paint", arch=8)
            box(m, cx - .2, cx + .2, -.36, -.1, g + 3.55, g + 3.98, "cfs-paint")              # the keystone
        opening(m, -6.1, -.15, g + .02, 1.05, 2.9, "wood-dark", arch=6, trim="cfs-paint")
        box(m, -half - .01, -half + .35, -.25, -.1, base + .01, g + 3.98, "cfs-paint")             # the corner pilaster

        # ---- the first floor: stone architraves under pediments ----
        for cx in BAYS:
            box(m, cx - 1.1, cx + 1.1, -.2, 0, g + 5.2, g + 5.34, "portland")
            for e in (-1, 1):                                                               # stone jambs, brick between
                x0, x1 = sorted((cx + e * .88, cx + e * 1.1))
                box(m, x0, x1, -.1, 0, g + 5.34, g + 7.75, "portland")
            sash(cx, -.08, g + 5.42, 1.8, 2.22, mullions=2)
            box(m, cx - 1.15, cx + 1.15, -.22, 0, g + 7.75, g + 7.92, "portland")
            slab_y(m, [(cx - 1.22, g + 7.92), (cx + 1.22, g + 7.92), (cx, g + 8.45)], -.24, .05, "portland")

        # ---- the gables: a two-light window in the small one, a four-light under a carved hood in the big one ----
        shaped(LEFT[0], LEFT[1], g + EAVE, g + LEFT[2])
        shaped(BIG[0], BIG[1], g + EAVE, g + BIG[2])
        for cx, wd, z0, z1, n in ((LEFT[0], 1.35, 8.95, 11.0, 1), (BIG[0], 2.5, 9.05, 11.25, 3)):
            box(m, cx - wd / 2 - .22, cx + wd / 2 + .22, -.2, 0, g + z0 - .14, g + z0, "portland")
            box(m, cx - wd / 2 - .15, cx + wd / 2 + .15, -.08, 0, g + z0, g + z1, "portland")
            sash(cx, -.08, g + z0 + .12, wd, z1 - z0 - .2, mullions=n, transom=.68)
        z = g + 11.0
        box(m, LEFT[0] - .95, LEFT[0] + .95, -.22, 0, z, z + .14, "portland")
        slab_y(m, [(LEFT[0] - 1.0, z + .14), (LEFT[0] + 1.0, z + .14), (LEFT[0], z + .5)], -.24, .05, "portland")
        z = g + 11.35
        box(m, BIG[0] - 1.6, BIG[0] + 1.6, -.24, 0, z - .1, z + .02, "portland")
        slab_y(m, [(BIG[0] + 1.65 * math.cos(math.pi * k / 8), z + .02 + .62 * math.sin(math.pi * k / 8)) for k in range(9)],
               -.26, .05, "portland")
        box(m, BIG[0] - .35, BIG[0] + .35, -.36, -.2, z + .05, z + .58, "portland")          # the cartouche

        # downpipes
        for x in (-6.55, -1.6):
            rod(m, (x, -.05, g + 4.95), (x, -.05, g + EAVE), .065, "iron", 6)

        # ---- the tower: a two-storey arched opening, the window stage, the cornice, the clock stage ----
        tc = half - TW / 2 - .1
        box(m, u0, half, -.12, 0, g + 4.72, g + 4.9, "portland")                             # the fascia's band carried across
        opening(m, tc, 0, g + .02, 1.0, 2.35, "wood-dark", trim="portland")
        box(m, tc - .75, tc + .75, -.2, 0, g + 2.37, g + 2.62, "portland")
        opening(m, tc, 0, g + 5.4, 1.9, 6.0, "glass", arch=8, trim="portland")
        for x in (tc - .32, tc + .32):
            box(m, x - .04, x + .04, -.14, -.045, g + 5.5, g + 10.6, "white")
        for zz in (6.9, 8.35, 9.7):
            box(m, tc - .85, tc + .85, -.15, -.05, g + zz - .05 * (zz == 8.35) - .04, g + zz + .04 + .1 * (zz == 8.35), "white")
        spring, ri, ro = g + 10.45, 1.02, 1.32
        arc = [(tc + ro * math.cos(math.pi * k / 10), spring + ro * math.sin(math.pi * k / 10)) for k in range(11)]
        arc += [(tc - ri * math.cos(math.pi * k / 10), spring + ri * math.sin(math.pi * k / 10)) for k in range(11)]
        slab_y(m, arc, -.16, .05, "portland")
        box(m, tc - .2, tc + .2, -.24, .04, spring + ri - .08, spring + ro + .12, "portland")
        for e in (-1, 1):
            box(m, tc + e * 1.17 - .2, tc + e * 1.17 + .2, -.18, 0, spring - .2, spring, "portland")    # imposts
            box(m, tc + e * 1.2 - .25, tc + e * 1.2 + .25, -.12, 0, g + 8.2, g + 8.55, "portland")    # band blocks
        prism(m, offset(shaft, [-.12] * 4), g + 11.9, g + 12.25, "portland")

        stage = offset(shaft, [.05] * 4)
        prism(m, stage, g + 12.2, g + 14.3, "cfs-brick")
        prism(m, offset(stage, [-.06] * 4), g + 12.45, g + 12.6, "portland")
        prism(m, offset(stage, [-.05] * 4), g + 13.7, g + 13.8, "portland")
        prism(m, offset(stage, [-.25] * 4), g + 14.25, g + 14.6, "portland")
        clock = offset(stage, [.1] * 4)
        prism(m, clock, g + 14.55, g + 15.45, "cfs-brick")
        solid(m, [[(x, y, g + 15.4) for x, y in offset(clock, [.15] * 4)],
                  [(x, y, g + 16.95) for x, y in offset(clock, [1.25] * 4)]], "cfs-slate")
        for i in range(4):
            a, b = stage[i], stage[(i + 1) % 4]
            with wall(m, a, b) as fw:
                for x in (-.55, .55):
                    sash(x, 0, g + 12.65, .65, 1.4, mullions=0, transom=.5, arch=6)
            a, b = clock[i], clock[(i + 1) % 4]
            with wall(m, a, b) as fw:
                shaped(0, fw / 2 - .5, g + 15.43, g + 16.85 if i == 0 else g + 16.7, 0, .3, .42 if i == 0 else .35, False)
                if i != 2:                                                              # a clock on every face but the back
                    zc = g + 15.55
                    rod(m, (0, .02, zc), (0, -.06, zc), .6, "portland", 12)
                    rod(m, (0, 0, zc), (0, -.09, zc), .52, "iron", 12)
                    rod(m, (0, -.02, zc), (0, -.1, zc), .42, "white", 12)
                    box(m, -.025, .025, -.13, -.09, zc - .05, zc + .36, "iron")
                    box(m, -.03, .27, -.135, -.095, zc - .025, zc + .025, "iron")
        for x, y in clock:                                                                 # corner pinnacles
            box(m, x - .22, x + .22, y - .22, y + .22, g + 14.58, g + 15.95, "portland")
            box(m, x - .27, x + .27, y - .27, y + .27, g + 15.95, g + 16.08, "portland")
            lathe(m, x, y, [(g + 16.06, .08), (g + 16.18, .17), (g + 16.33, .17), (g + 16.45, .06)], "portland", 6)
    return m
