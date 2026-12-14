"""The Bush Theatre, 7 Uxbridge Road, Shepherd's Bush: the former Passmore Edwards Public Library (OSM osm-112603207, 859 m2).

Not statutorily listed: no Historic England list entry covers it (none within 150 m of the site in the NHLE extract but the Odeon,
1286354, and the Hammersmith School of Building, 1358595; entry 1241675 "Passmore Edwards Public Library" is a different library in
east London). The London Borough of Hammersmith and Fulham lists it locally as a Building of Merit. Built 1895-96 to Maurice B. Adams'
design, paid for by J. Passmore Edwards (foundation stone 4 July 1895); a library until 2009, the Bush Theatre's home since 2011.
Red brick with buff stone bands and dressings in a free English Renaissance style, two tall storeys under a hipped slate roof with
segmental-headed dormers (the Geograph caption: "red brick ... Free Classical style, with a slate hipped roof and dormer windows").

The street front, east to west (the rider's left to right, westbound): a two-storey canted bay on the east corner under a stone-coped
gable; one window bay with a dormer over; the stone entrance porch, a round-arched doorway between two columns on pedestals with a
plain panel over it (its carving is not legible in any open photo, so it stays plain) and a stone oriel of three round-headed lights
above; the main gable over the oriel and the next bay, a four-light attic window, its top a stone pediment; two more columns carrying
the entablature on across two bays; a dormer; the west corner bay with an arched ground-floor window under a smaller gable and a
plain stone panel. The tall brick stack behind the main gable, end stacks, a small gable with a stack on the west side, and the
flat-roofed single-storey theatre range behind. Look-only photographs (not traced or measured): Wikimedia Commons
Passmore_Edwards_Library_Shepherds_Bush.jpg (Alex Williams, CC BY-SA 3.0), Geograph 1075400 (Peter Holmes), 2215060 (Alexander P
Kapp) and 4131623 (N Chadwick), all CC BY-SA 2.0. History: thepassmoreedwardslegacy.org.uk and Wikipedia.

Heights from the EA 1 m LiDAR (ealing_survey.json and the DSM across the plan): the hip's ridge at 19.45 m OD along the front range's
middle; its front eaves about 15.4 (the cornice, ground + 8.8); the gables' apexes 18.9-19.5 in the DSM's cells (the main gable's
thin pediment drawn to 19.7); the oriel's top about 14.6; the rear range flat at about 11.5. The survey's eaves (11.87, its 60th
percentile) is the rear range's flat roof, not the front's cornice. The survey's top (22.28) is the tall stack behind the main gable,
in the DSM's peak cells there and in photograph 1075400, so no TOP. The DSM sits about 1.5-2 m east of OSM's outline; the model keeps
the outline. Built by ealing_landmarks.py.
"""
import math

NAME = "bush-theatre"
INSCRIPTIONS = []   # the porch panel's carving is illegible in the open photos and uncited; the theatre's sign is an operator name
PALETTE = {"bush-brick": "b2443a", "bush-slate": "746e78", "bush-stone": "e2cfa6"}

D = 11.6            # the front range's depth behind the front wall (the DSM's back edge)
EAVE = 8.8          # the main cornice's top over the ground
STRING = 4.9        # the string course over the tall ground storey
RIDGE = 19.45       # m OD
REAR = 4.95         # the theatre range's flat roof over the ground


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, prism, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    eave, top = g + EAVE, p["top"]
    v = [tuple(q) for q in p["outline"]]
    a, b = v[0], v[8]                                  # the front's ends: the east corner and the west corner
    L = math.dist(a, b)
    c, s = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    # the outline in the front wall's frame (wall(m, a, b)): x along the front, east -12.6 to west 12.6; y inward, the street at -y
    u = [(c * (x - mx) + s * (y - my), -s * (x - mx) + c * (y - my)) for x, y in v]

    def at_y(p0, p1, y):
        t = (y - p0[1]) / (p1[1] - p0[1])
        return p0[0] + t * (p1[0] - p0[0]), y

    wd, ed = at_y(u[8], u[9], D), at_y(u[17], u[16], D)
    E, W = u[0][0], u[8][0]
    bay = (u[1], u[2], (-8.78, 0.0))
    ring = [u[0], *bay, u[8], wd, ed, u[17], u[18], u[19], u[20], u[21]]
    square = [(E, -1.06), (-8.78, -1.06), (-8.78, 0.0), u[8], wd, ed, u[17], u[18], u[19], u[20], u[21]]   # the bay corbelled square
    rear = clip(u, lambda q: q[1] - D)

    def win(x, z, w, h, lights=2, y=0.0, transom=None, arch=0):
        """A stone-dressed window: the surround, glass, stone mullions and a transom."""
        opening(m, x, y, z, w, h, "glass", arch=arch, trim="bush-stone")
        for k in range(1, lights):
            xm = x - w / 2 + w * k / lights
            box(m, xm - .06, xm + .06, y - .12, y - .03, z + .05, z + h - (w / 2 if arch else .05), "bush-stone")
        if transom:
            box(m, x - w / 2 + .05, x + w / 2 - .05, y - .1, y - .035, z + transom - .06, z + transom + .06, "bush-stone")

    def arched(x, z, w, h, n, y=0.0):
        """n round-headed lights in one stone frame."""
        box(m, x - w / 2 - .12, x + w / 2 + .12, y - .08, y + .05, z - .2, z + .03, "bush-stone")
        for k in range(n):
            opening(m, x - w / 2 + w * (k + .5) / n, y, z, w / n - .12, h, "glass", arch=6, trim="bush-stone")

    def gable(x0, x1, yf, zs, zk, za, back, bands=(), pediment=None, panel=None):
        """A stone-coped brick gable face at yf from its foot zs, shoulders zk to the apex za, its slate roof run back to y = back."""
        xc, hw = (x0 + x1) / 2, (x1 - x0) / 2
        slab_y(m, [(x0, zs), (x1, zs), (x1, zk), (xc, za), (x0, zk)], yf, yf + .7, "bush-brick")
        slab_y(m, [(x0 + .05, zk - .22), (x1 - .05, zk - .22), (xc, za - .2)], yf + .5, back, "bush-slate")
        slab_y(m, [(x0 - .14, zk - .05), (xc, za + .2), (x1 + .14, zk - .05), (x1 - .22, zk - .05), (xc, za - .12),
                   (x0 + .22, zk - .05)], yf - .1, yf + .8, "bush-stone")
        for z in bands:
            w = hw if z < zk else hw * (za - z - .12) / (za - zk)
            box(m, xc - w + .02, xc + w - .02, yf - .04, yf + .05, z, z + .12, "bush-stone")
        for x in (x0, x1):                                  # the kneelers
            box(m, x - .2, x + .2, yf - .12, yf + .5, zk - .35, zk + .05, "bush-stone")
        if pediment:
            w = hw * (za - pediment) / (za - zk)
            box(m, xc - w - .12, xc + w + .12, yf - .2, yf + .4, pediment - .22, pediment, "bush-stone")
            slab_y(m, [(xc - w + .05, pediment), (xc + w - .05, pediment), (xc, za - .08)], yf - .06, yf + .3, "bush-stone")
            box(m, xc - .22, xc + .22, yf - .05, yf + .5, za + .05, za + .45, "bush-stone")    # the apex block
        if panel:
            box(m, xc - panel / 2, xc + panel / 2, yf - .1, yf + .08, zk + .25, zk + 1.05, "bush-stone")

    def stack(x0, x1, y0, y1, z0, z1):
        box(m, x0, x1, y0, y1, z0, z1 - .35, "bush-brick")
        box(m, x0 - .12, x1 + .12, y0 - .12, y1 + .12, z1 - .35, z1 - .15, "bush-stone")
        box(m, x0 + .05, x1 - .05, y0 + .05, y1 - .05, z1 - .15, z1, "bush-brick")

    def dormer(x):
        """A white segmental-headed dormer in the front slope."""
        box(m, x - .6, x + .6, .35, 2.6, eave - .2, eave + 1.6, "bush-slate")
        box(m, x - .66, x + .66, .2, .4, eave - .15, eave + 1.64, "white")
        opening(m, x, .2, eave + .45, .8, 1.05, "glass", trim="white")
        for lo, hi, y0, y1, color in ((.8, .5, .1, .3, "white"), (.75, .45, .3, 2.7, "bush-slate")):
            slab_y(m, [(x + lo * math.cos(math.pi * k / 6), eave + 1.62 + hi * math.sin(math.pi * k / 6)) for k in range(7)], y0, y1,
                   color)

    with wall(m, a, b):
        # ---- the front range: brick to the cornice, stone plinth and bands all round, the hipped slate roof ----
        prism(m, ring, base, g + 8.3, "bush-brick")
        prism(m, square, g + 8.32, eave - .02, "bush-brick")   # 2 cm clear of the walls' top, under the moulding
        prism(m, offset(ring, [-.07] * len(ring)), base + .02, g + .5, "bush-brick")
        prism(m, offset(ring, [-.09] * len(ring)), g + .5, g + .64, "bush-stone")
        for z0, z1 in ((g + 1.04, g + 1.16), (g + 2.0, g + 2.1), (g + 2.92, g + 3.02), (g + 3.94, g + 4.04), (g + 4.9, g + 5.18),
                       (g + 5.62, g + 5.72), (g + 6.28, g + 6.36), (g + 6.86, g + 6.96), (g + 7.62, g + 7.69), (g + 8.1, g + 8.2)):
            prism(m, offset(ring, [-.04] * len(ring)), z0, z1, "bush-stone")
        prism(m, offset(square, [-.15] * len(square)), eave - .58, eave - .36, "bush-stone")
        prism(m, offset(square, [-.32] * len(square)), eave - .36, eave, "bush-stone")
        rect = [(E - .6, -.6), (W + .55, -.6), (W + .55, D + .6), (E - .6, D + .6)]       # the eaves 0.25-0.3 m past the cornice
        ridge = [(E + 6.2, D / 2 - .1), (W - 6.1, D / 2 - .1), (W - 6.1, D / 2 + .1), (E + 6.2, D / 2 + .1)]
        solid(m, [[(x, y, z) for x, y in r] for r, z in ((rect, eave - .05), (ridge, RIDGE))], "bush-slate")
        prism(m, offset(rect, [-.02] * 4), eave - .22, eave - .04, "bush-slate")             # the eaves lip

        # ---- the theatre range behind: brick, a flat roof behind a stone coping ----
        prism(m, rear, base + .04, g + REAR, "bush-brick")
        prism(m, offset(rear, [-.05] * len(rear)), g + REAR - .1, g + REAR + .12, "bush-slate")

        # ---- the east corner bay: windows in its three faces, corbelled square under its gable ----
        for (p0, p1), lights in (((u[0], u[1]), 1), ((u[1], u[2]), 3), ((u[2], bay[2]), 1)):
            with wall(m, p0, p1) as w:
                ww = min(w - .5, 2.0)
                win(0, g + 1.16, ww, 2.84, lights, transom=1.78)
                win(0, g + 5.72, ww, 2.38, lights, transom=1.14)
        gable(E + .03, -8.81, -1.12, eave - .45, eave + .2, 18.4, D / 2, bands=(eave + .75, eave + 1.5, eave + 2.25))

        # ---- the front's windows, west of the bay ----
        # The bays' widths are fitted to the surveyed 25.2 m frontage from the photographs' proportions (not measured): the bay
        # -12.6 to -8.8, one window bay, the porch -6.45 to -2.23 (OSM's), two colonnade bays to 5.5, the west corner bay.
        win(-7.6, g + 1.16, 1.5, 2.84, 2, transom=1.78)
        win(-7.6, g + 5.72, 1.4, 2.38, 2, transom=1.14)
        win(-.25, g + 1.16, 1.8, 2.84, 2, transom=1.78)
        arched(-.4, g + 5.72, 2.0, 2.38, 3)
        win(3.65, g + 1.16, 1.8, 2.84, 2, transom=1.78)
        win(3.65, g + 5.72, 1.4, 2.38, 2, transom=1.14)
        win(7.8, g + 1.16, 1.5, 2.84, 2, transom=1.78)
        win(7.8, g + 5.72, 1.4, 2.38, 2, transom=1.14)
        win(10.6, g + 1.16, 1.3, 2.84, 1, arch=6)
        win(10.6, g + 5.72, 1.4, 2.38, 2, transom=1.14)

        # ---- the entrance porch: a round-arched doorway between columns on pedestals, a panel, the oriel over ----
        box(m, -6.45, -2.23, -.8, .3, base + .03, g + 4.3, "bush-stone")
        opening(m, -4.34, -.8, g + .45, 1.7, 3.2, "iron", arch=6, trim="bush-stone")
        for k, (y0, z) in enumerate(((-1.6, g + .15), (-1.35, g + .3))):
            box(m, -5.1 + .1 * k, -3.58 - .1 * k, y0, -.78 + .02 * k, base + .05 + .01 * k, z, "bush-stone")
        for x in (-6.1, -2.58):
            box(m, x - .36, x + .36, -1.32, -.6, base + .06, g + 1.2, "bush-stone")
            lathe(m, x, -.96, [(g + 1.2, .26), (g + 1.4, .22), (g + 3.7, .19), (g + 3.95, .27), (g + 4.32, .27)], "bush-stone", 10)
        box(m, -6.62, -2.06, -1.45, .2, g + 4.3, g + 4.9, "bush-stone")
        box(m, -6.42, -2.26, -1.25, -.95, g + 4.9, g + 5.9, "bush-stone")
        for x in (-6.25, -2.43):
            box(m, x - .2, x + .2, -1.3, -.9, g + 4.88, g + 6.2, "bush-stone")
        box(m, -5.95, -2.75, -.8, .1, g + 4.85, g + 8.0, "bush-stone")
        arched(-4.35, g + 6.1, 2.7, 1.7, 3, y=-.8)
        box(m, -6.1, -2.6, -.98, .1, g + 8.0, g + 8.28, "bush-stone")

        # ---- the colonnade on across two bays: two more columns under the entablature ----
        box(m, -2.06, 5.85, -.66, .06, g + 4.3, g + 4.86, "bush-stone")
        for x in (1.75, 5.5):
            box(m, x - .3, x + .3, -.7, .05, base + .07, g + 1.2, "bush-stone")
            lathe(m, x, -.38, [(g + 1.2, .24), (g + 1.4, .2), (g + 3.7, .17), (g + 3.95, .25), (g + 4.3, .25)], "bush-stone", 10)

        # ---- the main gable over the oriel, its attic window and pediment; the west gable; the dormers and stacks ----
        gable(-6.4, -.4, -.1, eave - .45, eave + 1.6, 19.7, D / 2, bands=(eave + .1, eave + 2.25), pediment=18.45)
        box(m, -4.75, -2.05, -.2, .02, eave + .05, eave + 1.65, "bush-stone")
        win(-3.4, eave + .2, 2.4, 1.3, 4, y=-.2)
        gable(8.75, 12.45, -.1, eave - .45, eave + .2, 18.3, D / 2, bands=(eave + .9, eave + 1.7), panel=1.4)
        dormer(-7.6)
        dormer(3.65)                                    # on its bay's window axis
        stack(1.15, 2.65, 6.15, 7.05, eave + 1.5, top)
        stack(E + .1, E + 1.1, 3.9, 5.1, eave - 1.0, 19.7)

        # ---- the sides and the back ----
        with wall(m, u[8], wd) as w:                    # the west side, toward the market lane
            win(-w / 2 + 1.8, g + 1.16, 1.3, 2.84, 1, arch=6)
            for x in (-.5, 3.0):
                win(x, g + 1.16, 1.5, 2.84, 2, transom=1.78)
            for x in (-w / 2 + 1.8, -.5, 3.0):
                win(x, g + 5.72, 1.4, 2.38, 2, transom=1.14)
            gable(1.5, 4.5, -.1, eave - .45, eave + .2, 18.3, 4.0, bands=(eave + .9, eave + 1.7))
            stack(2.55, 3.45, .5, 1.3, eave + 1.0, 19.8)
        with wall(m, u[21], u[0]) as w:                 # the east side
            for x in (1.4,):
                win(x, g + 1.16, 1.4, 2.84, 2, transom=1.78)
                win(x, g + 5.72, 1.4, 2.38, 2, transom=1.14)
        with wall(m, u[18], u[19]):                      # the east side's canted bay
            win(0, g + 1.16, 1.4, 2.84, 2, transom=1.78)
            win(0, g + 5.72, 1.4, 2.38, 2, transom=1.14)
        with wall(m, wd, u[9]) as w:                     # the theatre range's lane side: brick pilasters, high windows
            for k in range(5):
                x = -w / 2 + .4 + (w - .8) * k / 4
                box(m, x - .25, x + .25, -.12, .05, base + .08, g + REAR - .12, "bush-brick")
                box(m, x - .3, x + .3, -.17, .04, g + REAR - .55, g + REAR - .07, "bush-stone")
                if k < 4:
                    win(x + (w - .8) / 8, g + 2.4, 1.2, 1.6, 2)
        with wall(m, wd, ed):                            # the back, over the theatre range
            for x in (-7.0, 0.0, 7.0):
                win(x, g + 5.72, 1.4, 2.38, 2, transom=1.14)
    return m
