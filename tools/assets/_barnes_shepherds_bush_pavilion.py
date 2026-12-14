"""The former Pavilion Cinema, Shepherd's Bush Green (Grade II, Historic England list entry 1286354; OSM osm-14397528), now a hotel.

The list entry: 1923, Frank Verity; L-shaped; red brick with raked joints, a stone cornice and parapet; the projecting wing to the left
has a large round-headed window at first floor and the entrance below; the recessed wing in two sections, the lower breaking forward
with two tiers of small windows and a pierced stone parapet, the upper set back with two lunettes under a barrel roof. The auditorium
and that upper section were demolished in 2012; the street front was kept and a hotel built behind it (Wikipedia), so the model is
today's: the entrance tower and the lower wing in brick and stone, a glazed curved-roofed hotel block behind the lower wing (the DSM
shows the light well between them: open ground 1.8-6.2 m behind the front) and a plain eight-storey block behind the tower.
Proportions from the 1923 working drawing of the entrance front and the look-only photographs in Wikimedia Commons, Category
"Shepherd's Bush Pavilion" (ShpeherdsBushPavilion.jpg, Pavilon_March2014.jpg; not traced); heights from barnes_survey.json and the
EA 1 m DSM across the plan: the tower's attic at 26.9 m OD, the lower wing's parapet 15.2, the glazed block 29.2 with its right end
curving down to about 11, the tall block 30.2 behind the tower, 32.2 (the survey's top, 32.7, is its plant) and 27.0 and 24.0 to the
back, a 23.8 m back range. No lettering: the cinema and hotel names are never modelled. Built by barnes_landmarks.py.

The model is built in the front wall's coordinates (civic.wall on the outline's front edge): x across from the middle (+x to the
right seen from the Green), y inward from the front, z metres OD.
"""
import math

NAME = "shepherds-bush-pavilion"
INSCRIPTIONS = []   # no carved inscription is cited; the cinema and hotel names are never lettered
PALETTE = {
    "pav-brick": "92493d", "pav-brick-dark": "6e3a31", "pav-rubbed": "a65f4a", "pav-glass": "687883",
    "pav-spandrel": "3c434a", "pav-frame": "33383d", "pav-clad": "d3ccbf", "pav-plant": "9a958d",
}

TOWER = 2.0                 # the tower's depth behind the front
RECESS = .4                 # the lower wing's face behind the tower's
WING = (8.35, 9.35)         # the lower wing's cornice top and parapet top, over the ground (DSM 15.2 m OD)
ATTIC = 21.05               # the tower's attic top over the ground (DSM 26.9 m OD)
STEPS = ((6.6, 30.2), (28.6, 32.2), (35.3, 27.0), (99, 24.0))   # the tall block behind the tower: (to y, top m OD)
LOAF = (6.2, 30.0, 29.2, 4.0)                                    # the glazed block: front y, back y, top m OD, front curve radius
FLOORS = [6.0 + 3.2 * k for k in range(1, 8)]                    # the hotel's floor levels, m OD


def build(p):
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, newell, prism, slab_y
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    out = [tuple(q) for q in p["outline"]]
    a, b = out[0], out[1]
    w = math.dist(a, b)
    c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    L = [(c * (x - mx) + s * (y - my), -s * (x - mx) + c * (y - my)) for x, y in out]   # the outline in wall coordinates

    def on(p, q, y):
        """x where the line p-q crosses y."""
        return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])

    xs = lambda y: on(L[3], L[4], y)        # the tall block's side: the line of the outline's notch
    xr = lambda y: on(L[1], L[2], y)        # the outline's right edge

    def clean(poly):
        keep = []
        for i, q in enumerate(poly):
            o, n = poly[i - 1], poly[(i + 1) % len(poly)]
            if abs((q[0] - o[0]) * (n[1] - q[1]) - (q[1] - o[1]) * (n[0] - q[0])) > 1e-4 and math.dist(q, o) > 1e-3:
                keep.append(q)
        return keep

    def band(poly, y0, y1):
        return clean(clip(clip(poly, lambda q: q[1] - y0), lambda q: y1 - q[1]))

    def strip(p, q, z0, z1, color, sheen=False, inset=.5, depth=(-.03, .11)):
        """A band along the wall face p-q (a counter-clockwise outline's edge), from depth[0] inside it to depth[1] proud."""
        ln = math.dist(p, q)
        tx, ty = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
        nx, ny = ty, -tx
        u0, u1 = inset, ln - inset
        pts = [(p[0] + tx * u + nx * d, p[1] + ty * u + ny * d) for u, d in ((u0, depth[0]), (u1, depth[0]), (u1, depth[1]), (u0, depth[1]))]
        prism(m, pts, z0, z1, color, sheen)

    def glaze(poly, normal, bands):
        """Window ribbons on the faces of poly turned toward normal."""
        for p, q in zip(poly, poly[1:] + poly[:1]):
            ln = math.dist(p, q)
            if ln > 2.5 and ((q[1] - p[1]) * normal[0] - (q[0] - p[0]) * normal[1]) / ln > .9:
                for z0, z1 in bands:
                    strip(p, q, z0, z1, "pav-glass", True)

    floors = lambda lo, hi: [(f + .8, f + 2.7) for f in FLOORS if f + .5 >= lo and f + 2.7 <= hi - .3]

    with wall(m, a, b):
        tall = clean(clip(L, lambda q: xs(q[1]) - q[0]))
        xa, xb = L[0][0], xs(0)
        xc = (xa + xb) / 2

        # ---- the entrance tower (the projecting wing), brick with Portland dressings, after the 1923 working drawing -------------
        tower = band(tall, -1, TOWER)
        prism(m, tower, base, g + 18.6, "pav-brick")
        box(m, xa - .06, xb + .06, -.12, .3, base - .01, g + 3.8, "portland")                       # the rusticated ground storey
        for k in range(1, 7):
            box(m, xa - .08, xb + .08, -.13, -.1, g + .53 * k - .03, g + .53 * k + .03, "portland-shade")
        box(m, xa - .1, xb + .1, -.3, .1, g + 3.75, g + 4.2, "portland")                            # the first-floor band
        box(m, xc - 3.2, xc + 3.2, -.85, .05, g + 3.7, g + 4.3, "portland")                         # the entablature over the entrance
        box(m, xc - 3.2, xc + 3.2, -1.0, -.1, base - .02, g + .1, "portland")                       # the step
        opening(m, xc, -.12, g + .05, 5.4, 3.3, "pav-glass", trim="portland")                       # the entrance between two columns
        for dx in (-.9, .9):
            lathe(m, xc + dx, -.45, [(g + .02, .3), (g + .35, .3), (g + .45, .24), (g + 3.45, .21), (g + 3.6, .3), (g + 3.75, .3)],
                  "portland", 8)
        for k in (-1, 1):
            x = xc + 5.3 * k
            opening(m, x, -.12, g + .05, 1.8, 2.9, "black", trim="portland")                       # the side doors
            opening(m, x, 0, g + 4.45, 1.9, 2.7, "glass", trim="portland")                         # the flanking windows and hoods
            slab_y(m, [(x - 1.25, g + 7.12)] + [(x + 1.25 * math.cos(math.pi * i / 6), g + 7.2 + .55 * math.sin(math.pi * i / 6))
                                                for i in range(7)], -.35, .05, "portland")
            x = xc + 4.6 * k                                                                        # the slit windows over them
            box(m, x - .45, x + .45, -.08, .05, g + 12.0, g + 12.9, "portland")
            opening(m, x, 0, g + 13.0, .6, 1.0, "glass", trim="portland")
        for x0, x1 in ((xa - .04, xa + .9), (xb - .9, xb + .04)):                                    # brick pilasters at the corners
            box(m, x0, x1, -.08, .1, g + 4.15, g + 16.8, "pav-brick")

        # the great round-headed window: a stone apron, the glazing, iron bars, a rubbed-brick arch with a keystone
        r, z0, h = 2.65, g + 5.0, 6.25
        spring = z0 + h - r
        box(m, xc - 3.0, xc + 3.0, -.25, .08, g + 4.15, z0 + .05, "portland")
        opening(m, xc, 0, z0, 2 * r, h, "glass", arch=12, trim="portland")
        ri = r - .16
        for u in (-1.6, -.55, .55, 1.6):
            box(m, xc + u - .04, xc + u + .04, -.12, -.04, z0 + .1, spring + math.sqrt(ri * ri - u * u) - .05, "iron")
        for zt in (z0 + 1.0, z0 + 2.0, z0 + 3.0, spring, spring + 1.0, spring + 1.8):
            half = ri if zt <= spring else math.sqrt(ri * ri - (zt - spring) ** 2) - .05
            box(m, xc - half, xc + half, -.11, -.045, zt - .04, zt + .04, "iron")
        ring = [(xc + (r + .9) * math.cos(math.pi * i / 12), spring + (r + .9) * math.sin(math.pi * i / 12)) for i in range(13)]
        ring += [(xc + (r + .12) * math.cos(math.pi * i / 12), spring + (r + .12) * math.sin(math.pi * i / 12)) for i in range(12, -1, -1)]
        slab_y(m, ring, -.1, .05, "pav-rubbed")
        slab_y(m, [(xc - .35, spring + r), (xc + .35, spring + r), (xc + .45, spring + r + 1.1), (xc - .45, spring + r + 1.1)],
               -.2, .07, "portland")
        for x0, x1 in ((xa - .1, xc - r - .95), (xc + r + .95, xb + .1)):                           # the string course at the springing
            box(m, x0, x1, -.2, .05, g + 8.2, g + 8.6, "portland")

        # the upper storeys: a band, three small windows under hoods, the frieze, a dentilled cornice and the stone attic
        box(m, xa - .08, xb + .08, -.2, .05, g + 14.7, g + 15.05, "portland")
        for u in (-1.9, 0, 1.9):
            opening(m, xc + u, 0, g + 15.25, 1.45, 1.1, "glass", trim="portland")
            box(m, xc + u - .85, xc + u + .85, -.3, .05, g + 16.3, g + 16.55, "portland")
        for (d, side, z0, z1, back) in ((.1, .1, 16.75, 17.15, 1.9), (.35, .2, 17.1, 17.55, 1.88), (.8, .3, 17.5, 18.35, 1.86),
                                        (.65, .25, 18.3, 18.65, 1.84)):   # side: the return past the left edge, over a gap
            box(m, xa - side, xb + d, -d, back, g + z0, g + z1, "portland")
        k = 0
        while xa + .3 + .4 * k < xb - .2:
            x = xa + .3 + .4 * k
            box(m, x - .08, x + .08, -.5, -.3, g + 17.2, g + 17.48, "portland")
            k += 1
        box(m, xa + .25, xb - .25, .25, 1.95, g + 18.5, g + 20.75, "portland")
        box(m, xa + .15, xb - .15, .15, 1.97, g + 20.7, g + ATTIC, "portland")

        # ---- the lower wing: brick between piers, two tiers of small windows, a stone cornice and the pierced parapet ---------------
        f = RECESS
        top, para = g + WING[0], g + WING[1]
        prism(m, [(xs(f) - .2, f), (xr(f), f), (xr(6.0), 6.0), (20.2, 6.0), (20.2, 1.9), (xs(1.9) - .2, 1.9)], base - .03, top - .05,
              "pav-brick")
        ring = [(xs(f) - .2, f), (xr(f), f), (xr(6.0), 6.0), (20.2, 6.0), (20.2, 1.9), (xs(1.9) - .2, 1.9)]
        lines = []                                                  # a lead roof over it, its edges 5 cm proud
        for p0, p1 in zip(ring, ring[1:] + ring[:1]):
            ln = math.dist(p0, p1)
            tx, ty = (p1[0] - p0[0]) / ln, (p1[1] - p0[1]) / ln
            lines.append(((p0[0] + ty * .05, p0[1] - tx * .05), (tx, ty)))
        roof = []
        for ((px, py), (rx, ry)), ((qx, qy), (sx, sy)) in zip(lines[-1:] + lines[:-1], lines):
            u = ((qx - px) * sy - (qy - py) * sx) / (rx * sy - ry * sx)
            roof.append((px + rx * u, py + ry * u))
        prism(m, roof, top - .08, top + .04, "lead")
        x0, x1 = xb, xr(f) - .05
        n = 10
        bw = (x1 - x0) / n
        box(m, x0 - .1, x1, f - .12, f + .2, base - .04, g + .55, "pav-brick-dark")                 # the plinth
        for k in range(n + 1):
            x = x0 + bw * k
            box(m, max(x - .3, x0 - .3), min(x + .3, x1 - .02), f - .14, f + .1, g + .5, top - .7, "pav-brick")
        box(m, x0 - .1, x1 - .04, f - .08, f + .1, g + 3.2, g + 3.45, "portland")
        for k in range(n):
            x = x0 + bw * (k + .5)
            for z in (g + 3.85, g + 6.15):
                opening(m, x, f, z, 1.7, .95, "glass", trim="portland")
                box(m, x - .04, x + .04, f - .12, f - .04, z + .1, z + .85, "iron")
            if k in (1, 3, 6, 8):
                opening(m, x, f, g + .5, 1.5, 2.45, "black", trim="portland")
        box(m, x0 - .1, x1 - .03, f - .35, f + .8, top - .8, top - .4, "portland")                  # the cornice
        box(m, x0 - .12, x1, f - .45, f + .85, top - .45, top, "portland")
        box(m, x0 - .1, x1 - .02, f - .08, f + .6, top - .1, top + .22, "portland")                 # the parapet's base, coping, posts
        box(m, x0 - .11, x1 - .01, f - .12, f + .64, para - .27, para, "portland")
        for k in range(n + 1):
            x = min(max(x0 + bw * k, x0 + .2), x1 - .22)
            box(m, x - .18, x + .18, f - .04, f + .52, top + .15, para - .2, "portland")
        yl, za, zb = f + .24, top + .17, para - .22                                                 # the pierced lattice
        step = zb - za
        k = 0
        while x0 + .2 + step * (k + 1) <= x1 - .2:
            u = x0 + .2 + step * k
            for (p0, p1), dy in ((((u, za), (u + step, zb)), -.006), (((u + step, za), (u, zb)), .006)):   # apart where they meet
                m.beam((p0[0], yl + dy, p0[1]), (p1[0], yl + dy, p1[1]), .045, "portland", 4)
            k += 1

        p0, p1 = (xr(f), f), (xr(6.0), 6.0)                       # the return's side: the cornice, a band, two windows
        with wall(m, p0, p1) as ws:
            box(m, -ws / 2 - .36, ws / 2 - .2, -.35, .8, top - .81, top - .41, "portland")
            box(m, -ws / 2 - .46, ws / 2 - .2, -.45, .85, top - .46, top + .01, "portland")
            box(m, -ws / 2 + .3, ws / 2 - .3, -.08, .1, g + 3.21, g + 3.46, "portland")
            for z in (g + 3.85, g + 6.15):
                opening(m, 0, 0, z, 1.7, .95, "glass", trim="portland")
                box(m, -.04, .04, -.12, -.04, z + .1, z + .85, "iron")

        # ---- the hotel behind: the tall block behind the tower, in steps to the back ---------------------------------------------
        y0 = TOWER
        blocks = []
        for i, (y1, z) in enumerate(STEPS):
            poly = band(tall, y0, y1)
            prism(m, poly, base - .05 - .01 * i, z, "pav-clad")
            blocks.append((poly, z))
            y0 = y1
        (c1, _), (c2, z2), (c3, _), (c4, _) = blocks
        glaze(c1, (0, -1), [(g + ATTIC + .45, 29.75)])
        glaze(c1, (1, 0), floors(g + WING[1], 30.2))
        glaze(c1, (-1, 0), floors(6.0, 30.2))                     # the left side faces a gap, not a neighbour: open to the street
        glaze(c2, (0, -1), [(30.55, 31.85)])
        glaze(c2, (1, 0), [(29.65, 31.85)])
        glaze(c2, (-1, 0), floors(6.0, z2))
        glaze(c2, (0, 1), floors(27.4, z2))
        glaze(c3, (1, 0), floors(6.0, 27.0))
        glaze(c3, (0, 1), [(24.5, 26.5)])
        glaze(c3, (-1, 0), floors(6.0, 27.0))
        glaze(c4, (-1, 0), floors(6.0, 24.0))
        glaze(c4, (1, 0), floors(6.0, 24.0))
        glaze(c4, (0, 1), floors(6.0, 24.0))
        cx, cy = sum(q[0] for q in c2) / len(c2), sum(q[1] for q in c2) / len(c2)
        box(m, cx - 2.5, cx + 2.5, cy - 2.0, cy + 2.0, z2 - .1, p["top"], "pav-plant")              # the lift and plant housing

        # ---- the glazed block behind the lower wing: a section swept across, curved at the front, its right end curving down --------
        yf, yk, zt, rad = LOAF
        lb = base - .075
        sec, col = [(yf, lb)], []
        for fl in FLOORS[:-1]:
            sec += [(yf, fl - .5), (yf, fl)]
            col += ["pav-glass", "pav-spandrel"]
        zc = FLOORS[-2]
        for i in range(1, 7):
            t = math.pi - i * math.pi / 12
            sec.append((yf + rad + rad * math.cos(t), zc + rad * math.sin(t)))
            col.append("pav-glass")
        sec.append((yk - 2, zt))
        col.append("pav-glass")
        for i in range(1, 4):
            t = math.pi / 2 - i * math.pi / 6
            sec.append((yk - 2 + 2 * math.cos(t), zt - 2 + 2 * math.sin(t)))
            col.append("pav-glass")
        sec.append((yk, lb))
        col += ["pav-spandrel", "pav-spandrel"]
        lx0, lx1 = xs(yf) - .3, min(xr(yf), xr(yk)) - .05
        xe = lx1 - 6.6
        cuts, kinds = [lx0], []
        mods = round((lx1 - lx0 - .3) / 1.6)
        for k in range(mods):
            u = lx0 + .3 + k * (lx1 - lx0 - .3) / mods
            nxt = lx0 + .3 + (k + 1) * (lx1 - lx0 - .3) / mods if k + 1 < mods else lx1
            cuts += [u, u + .14]
            kinds += ["glass", "frame"]
            if nxt > xe:                                                                            # finer across the curved end
                cuts.append((u + .14 + nxt) / 2)
                kinds.append("glass")
        cuts.append(lx1)
        kinds.append("glass")

        def ring(x):
            drop = zt - (zt - .42 * max(0, x - xe) ** 2)
            span = zt - lb
            power = max(1.0, min(4.0, .8 * span / drop)) if drop > 1e-6 else 1.0
            return [(x, y, z - drop * ((z - lb) / span) ** power) for y, z in sec]

        rings = [ring(x) for x in cuts]
        nrm, mid = newell(rings[-1]), [sum(q[i] for q in rings[-1]) / len(sec) - sum(q[i] for q in rings[0]) / len(sec) for i in range(3)]
        if sum(nrm[i] * mid[i] for i in range(3)) < 0:
            rings.reverse()
            kinds.reverse()
        m.profile(rings, ["pav-glass"] + [("pav-frame" if kind == "frame" else col[i]) for kind in kinds for i in range(len(sec))]
                  + ["pav-glass"], True)
        box(m, lx1 - .6, lx1 + .03, yf + .3, yk - .3, lb - .01, g + 3.2, "pav-clad")                # a clad ground storey at its end

        # ---- the back range and the yard walls ------------------------------------------------------------------------------
        back = clean(clip(clip(clip(L, lambda q: q[0] + 6.3), lambda q: 11.7 - q[0]), lambda q: q[1] - 29.8))
        prism(m, back, base - .09, 23.8, "pav-clad")
        glaze(back, (0, 1), floors(6.0, 23.8))
        glaze(back, (1, 0), floors(6.0, 23.8))
        glaze(back, (-1, 0), floors(6.0, 23.8))

        def rear(x):
            return (x, L[2][1] + (L[3][1] - L[2][1]) * (x - L[2][0]) / (L[3][0] - L[2][0]))

        def inward(p0, p1, d=.3):
            ln = math.dist(p0, p1)
            return -(p1[1] - p0[1]) / ln * d, (p1[0] - p0[0]) / ln * d

        p0, p1 = rear(-6.3), L[3]
        dx, dy = inward(p0, p1)
        prism(m, [p0, p1, (p1[0] + dx, p1[1] + dy), (p0[0] + dx, p0[1] + dy)], base - .1, g + 3.0, "pav-brick")
        p0, p1, p2 = (xr(yk), yk), L[2], rear(11.7)                # one L round the back right corner
        (ax, ay), (bx, by) = inward(p0, p1), inward(p1, p2)
        prism(m, [p0, p1, p2, (p2[0] + bx, p2[1] + by), (p1[0] + ax + bx, p1[1] + ay + by), (p0[0] + ax, p0[1] + ay)],
              base - .11, g + 3.0, "pav-brick")
    return m
