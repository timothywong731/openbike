"""Cable Street Studios: Thames House, 566 Cable Street at Butcher Row, Limehouse (not listed; OSM 96563206).

Thames House was built in 1919-22 to E. J. Gosling's design for Batger & Co., confectioners and cracker makers, and has been
galleries and studios since 1998 (Edith's Streets, "Riverside - north bank east of the Tower. Ratcliffe", 2015). Look-only
photographs (not traced or measured): Geograph 5830250 "Thames House, Limehouse" (Richard Rogerson, 2018, CC BY-SA 2.0; the corner
from the junction), Wikimedia Commons "Thames House, 566 Cable Street 2024-05-01.jpg" (the tower close up), Geograph 804657
"Toward Cable Street from Butchers Row" (the tower over the Cable Street range from the south). They show: very dark brown brick;
a square corner tower on the splay between Cable Street and Butcher Row, a white rusticated carriage arch with a glazed fanlight
through its foot, a balcony over it, two storeys of a window between narrow slits, white bands, a round-headed window in its top
stage, a heavy white cornice, corner piers, a gabled clock aedicule and a green copper dome; the four-storey wings in bays between
brick piers, each bay one tall panel of three white-framed industrial windows over red-painted spandrels; a white string course over
the ground floor, a white cornice, a slate mansard with dormers; round-arched ground-floor windows in dark brick surrounds, with white keystones
on Cable Street and a white-painted ground storey over a black plinth on Butcher Row. The tower's "566 THAMES HOUSE 566" board and the
studios' fascia are modern signs: no lettering is built.

The plan is the OSM way (the survey outline): a 102 m range along Cable Street, the corner block on Butcher Row, three rear wings
and lightwells. Heights from the EA 1 m DSM (palace_limehouse_survey.json; the DSM sits about 2 m west of OSM, the usual offset): the
range and its wings 13-14 m over the ground (eaves 21.85 m OD), slightly higher west of x = 15 (the model steps its levels 0.6 m
there and gives that range a parapet), the lightwells one storey, the tower's dome 29.6 m OD (built 29.8, its finial 30.8); the
street falls from 9.7 m OD at the west end to 8.1 at the tower. The front stands 2.5-3.4 m from Cable Street's centreline: nothing
projects from it below the first-floor string course more than 0.15 m (plinth, windows, arch rings, keystones; lane rule). The rear
wings and lightwells face private yards and are left plain brick. Built by palace_limehouse_landmarks.py.
"""
import math

INSCRIPTIONS = {"cable-street-studios": []}   # the tower's name board and the studio fascia are modern signs
GLASS = {"cable-street-studios"}
FINISH = {"csst-brick": "4b3931",   # the photos' very dark brown brick (#6a5243 rendered an orange tan in the golden-hour sun)
          "csst-base": "3b2e27", "csst-plinth": "2f2b2b", "csst-red": "a24a33", "csst-copper": "86b39b", "csst-dial": "5e2e22"}

GT = 8.14   # the DTM at the tower's foot
GX = ((-56, 9.68), (-48, 9.65), (-40, 9.54), (-32, 9.39), (-24, 9.26), (-16, 9.15), (-8, 9.07), (0, 8.97), (8, 8.89),
      (16, 8.79), (24, 8.68), (32, 8.58), (40, 8.49), (48, 8.14))   # the DTM along the Cable Street front, x
SPLIT = 15.4   # x where Thames House meets the higher west range


def levels(dz):
    return {"ff": 12.6 + dz, "rows": [(z0 + dz, z1 + dz) for z0, z1 in ((12.9, 14.7), (15.5, 17.3), (18.1, 19.8))],
            "c0": 20.2 + dz, "c1": 20.7 + dz, "r1": 22.0 + dz}


EAST, WEST = levels(0.0), levels(0.6)
WEST_TOP = WEST["c1"] + 1.0   # the west range's parapet


def ground(x, y):
    """The DTM, roughly: the front's profile falling back towards the rear (slower on the Butcher Row block)."""
    xs, ys = zip(*GX)
    if x <= xs[0]:
        g = ys[0]
    elif x >= xs[-1]:
        g = ys[-1]
    else:
        i = next(i for i in range(1, len(xs)) if x <= xs[i])
        g = ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return g - (0.012 if x > 44 else 0.03) * max(0.0, 12.5 - y)


def build(p):
    from civic import wall
    from city_landmarks import box, clip, lathe, pointed, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    P = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .25

    def kink(i):
        """The mitre factor at outline vertex i: 1 / tan(half the interior angle)."""
        a, v, b = P[i - 1], P[i], P[(i + 1) % len(P)]
        d1 = (v[0] - a[0], v[1] - a[1])
        d2 = (b[0] - v[0], b[1] - v[1])
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        return 1 / math.tan((math.pi - turn) / 2)

    def run(a, b, sa, color, ka=0.0, kb=0.0, sb=None, ea=.002, eb=.002):
        """A section [(y, z)] (y into the wall, negative proud) run along the edge a -> b, each end mitred by its factor and held
        ea / eb short of it (2 mm at a mitre, so neighbours share no faces; 3 cm at a square corner, off the next wall's plane)."""
        with wall(m, a, b) as w:
            solid(m, [[(-w / 2 + ka * y + ea, y, z) for y, z in sa], [(w / 2 - kb * y - eb, y, z) for y, z in (sb or sa)]], color)

    def window(c, z0, z1, hw, bars=2, yf=0.0):
        """Industrial glazing: a pane proud of the wall and white glazing bars (two mullions and a transom, or one mullion)."""
        box(m, c - hw, c + hw, yf - .07, yf, z0, z1, "window", True)
        for x in ([c] if bars == 1 else [c - hw / 3, c + hw / 3]):
            box(m, x - .035, x + .035, yf - .1, yf - .04, z0 + .03, z1 - .03, "white")
        if bars > 1:
            zt = z0 + (z1 - z0) * .62
            box(m, c - hw + .03, c + hw - .03, yf - .095, yf - .045, zt - .035, zt + .035, "white")

    def arched(c, sill, zs, hw, y0, y1, color, sheen=False, n=5, axis=None):
        """A round-headed pane, section in the wall plane, from y0 to y1 (axis: build on a side face x = axis)."""
        sec = [(c - hw, sill), (c + hw, sill), (c + hw, zs)]
        sec += [(c + hw * math.cos(math.pi * k / n), zs + hw * math.sin(math.pi * k / n)) for k in range(1, n)] + [(c - hw, zs)]
        if axis is None:
            solid(m, [[(x, y0, z) for x, z in sec], [(x, y1, z) for x, z in sec]], color, sheen)
        else:
            solid(m, [[(axis(y0), x, z) for x, z in sec], [(axis(y1), x, z) for x, z in sec]], color, sheen)

    def ring(c, sill, zs, ri, ro, y0, y1, color, n=5, axis=None):
        """An arch and its jambs (a U of brick) round a round-headed opening."""
        sec = [(c - ro, sill)] + [(c - ro * math.cos(math.pi * k / n), zs + ro * math.sin(math.pi * k / n)) for k in range(n + 1)]
        sec += [(c + ro, sill), (c + ri, sill)]
        sec += [(c + ri * math.cos(math.pi * k / n), zs + ri * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(c - ri, sill)]
        if axis is None:
            solid(m, [[(x, y0, z) for x, z in sec], [(x, y1, z) for x, z in sec]], color)
        else:
            solid(m, [[(axis(y0), x, z) for x, z in sec], [(axis(y1), x, z) for x, z in sec]], color)

    def facade(a, b, n, lv, style, m0=.9, m1=.9, ka=0.0, kb=0.0, ea=.002, eb=.002, dormers=False):
        """One elevation of bays between a and b (counter-clockwise, so -y is the street): brick piers, a red spandrel panel
        and three industrial windows per bay, a round-arched ground-floor window ('brick': white keystones; 'render': a white
        ground storey with brick arches over a black plinth); 'simple' (yard sides): plain windows only."""
        ga, gb = ground(*a), ground(*b)
        with wall(m, a, b) as w:
            u0, u1 = -w / 2 + m0, w / 2 - m1
            pitch = (u1 - u0) / n
            g = lambda x: ga + (gb - ga) * (x + w / 2) / w
            ph = min(1.2, pitch / 2 - .65)
            hw = ph - .1
            for i in range(n):
                c = u0 + pitch * (i + .5)
                if style == "simple":
                    for z0, z1 in lv["rows"]:
                        window(c, z0, z1, hw, bars=1)
                    window(c, g(c) + 1.0, lv["ff"] - .7, hw, bars=1)
                    continue
                box(m, c - ph, c + ph, -.03, .05, lv["ff"] + .15, lv["c0"] - .25, "csst-red")
                for z0, z1 in lv["rows"]:
                    window(c, z0, z1, hw)
                ah = min(.95, hw - .1)
                zs = lv["ff"] - .55 - ah
                sill = min(g(c) + 1.3, zs - .5)
                arched(c, sill, zs, ah, -.07, 0.0, "window", True)
                box(m, c - .035, c + .035, -.1, -.04, sill + .03, zs + ah - .05, "white")
                ring(c, sill - .1, zs, ah, ah + .24, -.1, .02, "csst-brick" if style == "render" else "csst-base")
                if style == "brick":
                    box(m, c - .2, c + .2, -.14, .03, zs + ah - .12, zs + ah + .3, "white")
                if dormers:
                    c1, r1 = lv["c1"], lv["r1"]
                    box(m, c - .8, c + .8, .45, 2.2, c1 - .05, r1 + .3, "csst-plinth")
                    box(m, c - .6, c + .6, .41, .5, c1 + .4, r1 + .15, "white")
                    box(m, c - .48, c + .48, .38, .44, c1 + .5, r1 + .05, "window", True)
                    box(m, c - .9, c + .9, .35, 2.3, r1 + .3, r1 + .42, "lead-dark")
            if style != "simple":
                for i in range(n + 1):
                    x = u0 + pitch * i
                    box(m, x - .5, x + .5, -.2, .05, lv["ff"], lv["c0"], "csst-brick")
        if style == "simple":
            return
        ff = lv["ff"]
        top = .9 if style == "brick" else 1.1
        run(a, b, [(-.08, base + .05), (-.08, ga + top), (.05, ga + top), (.05, base + .05)],
            "csst-base" if style == "brick" else "csst-plinth", ka, kb,
            [(-.08, base + .05), (-.08, gb + top), (.05, gb + top), (.05, base + .05)], ea, eb)
        if style == "render":
            run(a, b, [(-.04, ga + top), (-.04, ff - .3), (.04, ff - .3), (.04, ga + top)], "white", ka, kb,
                [(-.04, gb + top), (-.04, ff - .3), (.04, ff - .3), (.04, gb + top)], ea, eb)
        run(a, b, [(-.22, ff - .3), (-.22, ff), (.05, ff), (.05, ff - .3)], "white", ka, kb, None, ea, eb)

    def cornice(a, b, lv, ka=0.0, kb=0.0, ea=.002, eb=.002):
        c0, c1 = lv["c0"], lv["c1"]
        run(a, b, [(-.15, c0), (-.35, c0 + .15), (-.35, c1), (.3, c1), (.3, c0)], "white", ka, kb, None, ea, eb)

    def mansard(a, b, lv, ka=0.0, kb=0.0, ea=.002, eb=.002):
        c1, r1 = lv["c1"], lv["r1"]
        run(a, b, [(-.05, c1 - .01), (1.6, r1), (2.4, r1), (2.4, c1 - .01)], "slate", ka, kb, None, ea, eb)

    # ---- the bodies: the west range with its three rear wings (the two lightwells between them one storey), Thames House -----
    F = (SPLIT, P[0][1] + (SPLIT - P[0][0]) * (P[25][1] - P[0][1]) / (P[25][0] - P[0][0]))       # the split on the front
    S = (SPLIT, P[17][1] + (SPLIT - P[17][0]) * (P[18][1] - P[17][1]) / (P[18][0] - P[17][0]))   # and on the rear
    notch = lambda i, j: [P[i], (P[i][0], 2.0), (P[j][0], 2.0), P[j]]
    prism(m, [F, P[0], P[1], P[2]] + notch(3, 4) + [P[5], P[6]] + notch(7, 8) + P[9:18] + [S], base, WEST_TOP, "csst-brick")
    for i, j in ((3, 4), (7, 8)):
        prism(m, [P[i], P[j], (P[j][0], 2.0), (P[i][0], 2.0)], base + .01, 12.8, "csst-brick")
    prism(m, clip(P, lambda q: q[0] - SPLIT), base + .02, EAST["c1"] - .02, "csst-brick")

    # ---- the elevations ------------------------------------------------------------------------------------------------------
    k0, k18, k19, k20, k21 = (kink(i) for i in (0, 18, 19, 20, 21))
    facade(P[25], F, 7, EAST, "brick", m0=4.2, m1=.6, ea=.03, eb=.03, dormers=True)
    facade(F, P[0], 17, WEST, "brick", m0=.6, kb=k0, ea=.03)
    facade(P[0], P[1], 4, WEST, "brick", ka=k0, eb=.03)
    facade(P[21], P[22], 5, EAST, "render", ka=k21, eb=.03, dormers=True)
    facade(P[20], P[21], 2, EAST, "render", m0=.6, m1=.6, kb=k21, ea=.03)
    facade(P[19], P[20], 3, EAST, "simple")
    facade(P[18], P[19], 1, EAST, "simple")
    facade(S, P[18], 6, EAST, "simple")

    # cornices, the west range's parapet coping, Thames House's mansard (mitred round its corners)
    for a, b, ka, kb, ea, eb in ((S, P[18], 0, k18, .03, .002), (P[18], P[19], k18, k19, .002, .002),
                                 (P[19], P[20], k19, k20, .002, .002), (P[20], P[21], k20, k21, .002, .002),
                                 (P[21], P[22], k21, 0, .002, .03), (P[25], F, 0, 0, .03, .03)):
        cornice(a, b, EAST, ka, kb, ea, eb)
        mansard(a, b, EAST, ka, kb, ea, eb)
    for a, b, ka, kb, ea, eb in ((F, P[0], 0, k0, .03, .002), (P[0], P[1], k0, 0, .002, .03)):
        cornice(a, b, WEST, ka, kb, ea, eb)
        run(a, b, [(-.08, WEST_TOP), (-.08, WEST_TOP + .12), (.4, WEST_TOP + .12), (.4, WEST_TOP)], "white", ka, kb, None, ea, eb)

    # the narrow pavilion beside the tower on Cable Street, its attic over the mansard
    with wall(m, P[25], F) as w:
        x0, x1 = -w / 2 + .05, -w / 2 + 3.6
        cx = (x0 + x1) / 2
        box(m, x0, x1, -.15, 2.0, base + .06, 23.1, "csst-brick")
        for z0, z1 in EAST["rows"]:
            window(cx, z0, z1, .55, bars=1, yf=-.15)
        window(cx, 21.0, 22.3, .5, bars=1, yf=-.15)
        box(m, x0 - .05, x1 + .25, -.45, 2.2, 22.75, 23.15, "white")

    # ---- the corner tower on the splay -----------------------------------------------------------------------------------------
    A, B = P[23], P[24]
    L = math.dist(A, B)
    u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
    n_in = (-u[1], u[0])
    T0 = (A[0] - .25 * n_in[0], A[1] - .25 * n_in[1])   # the tower's face stands 0.25 m proud of the splay
    T1 = (B[0] - .25 * n_in[0], B[1] - .25 * n_in[1])
    with wall(m, T0, T1) as w:
        h, d = w / 2, 6.6                                  # local: x across the face, y into the tower (0 = its face)
        top = GT + 17.22
        box(m, -h, h, 0, d, base + .03, top, "csst-brick")
        # the carriage arch: a white rusticated frame, the dark passage, the fanlight, a keystone and the balcony over it
        zs, ap = GT + 4.6, 2.3
        arc = pointed(-ap, ap, zs, zs + ap, 8)
        frame = [(-2.95, base + .04), (-ap, base + .04), (-ap, zs)] + arc + [(ap, zs), (ap, base + .04), (2.95, base + .04),
                                                                            (2.95, GT + 7.9), (-2.95, GT + 7.9)]
        solid(m, [[(x, -.2, z) for x, z in frame], [(x, .05, z) for x, z in frame]], "white")
        for k in range(1, 5):                              # rustication: the frame's joints as shallow white bands
            z = base + .03 + k * (zs - base) / 5
            box(m, -2.98, -ap - .05, -.25, -.15, z - .06, z + .06, "white")
            box(m, ap + .05, 2.98, -.25, -.15, z - .06, z + .06, "white")
        box(m, -ap, ap, -.02, .03, base + .05, GT + 3.4, "ink")
        fan = [(-ap, GT + 3.42), (ap, GT + 3.42), (ap, zs)] + arc[::-1] + [(-ap, zs)]
        solid(m, [[(x, -.04, z) for x, z in fan], [(x, .03, z) for x, z in fan]], "window", True)
        box(m, -ap + .02, ap - .02, -.12, 0, GT + 3.3, GT + 3.55, "white")
        for x in (-1.15, 0.0, 1.15):
            box(m, x - .04, x + .04, -.08, -.02, GT + 3.55, zs + math.sqrt(ap * ap - x * x) - .06, "white")
        box(m, -.32, .32, -.32, 0, zs + ap - .25, GT + 7.88, "white")
        box(m, -2.7, 2.7, -.8, .02, GT + 7.9, GT + 8.15, "white")
        box(m, -1.7, 1.7, -.75, -.65, GT + 8.15, GT + 9.1, "csst-red")
        for x in (-1.7, 1.6):
            box(m, x, x + .1, -.64, .02, GT + 8.15, GT + 9.1, "csst-red")
        # two storeys of a window between narrow slits, white bands, the top stage's round-headed window under a keystone
        for z0, z1 in ((GT + 8.5, GT + 10.35), (GT + 11.3, GT + 13.15)):
            window(0, z0, z1, .85)
            for x in (-1.75, 1.75):
                window(x, z0, z1, .2, bars=1)
        box(m, -h - .05, h + .05, -.1, .02, GT + 10.65, GT + 10.95, "white")
        box(m, -h - .1, h + .1, -.1, d + .1, GT + 13.55, GT + 13.9, "white")
        sill, zt, hw = GT + 14.5, GT + 15.7, .75
        arched(0, sill, zt, hw, -.07, 0.0, "window", True)
        ring(0, sill - .1, zt, hw, 1.0, -.1, .02, "csst-base")
        box(m, -.25, .25, -.16, .03, zt + hw - .1, top - .01, "white")
        box(m, -.9, .9, -.15, .04, sill - .22, sill - .08, "white")
        for sgn in (-1, 1):                               # the same window on the two side faces, over the wings' roofs
            ax = lambda y, sgn=sgn: sgn * (h - y)
            arched(d / 2, sill, zt, hw, -.07, 0.0, "window", True, axis=ax)
            ring(d / 2, sill - .1, zt, hw, 1.0, -.1, .02, "csst-base", axis=ax)
        # the cornice, corner piers and a low parapet, the clock aedicule, the dome
        box(m, -h - .12, h + .12, -.12, d + .12, GT + 17.2, GT + 17.55, "white")
        box(m, -h - .45, h + .45, -.45, d + .45, GT + 17.55, GT + 18.05, "white")
        roof = GT + 18.05
        for x0, y0 in ((-h - .3, -.3), (h - .6, -.3), (-h - .3, d - .6), (h - .6, d - .6)):
            box(m, x0, x0 + .9, y0, y0 + .9, roof, roof + 1.35, "portland-shade")
            box(m, x0 - .08, x0 + .98, y0 - .08, y0 + .98, roof + 1.35, roof + 1.5, "portland-shade")
        for x0, x1, y0, y1 in ((-h + .6, -1.1, -.2, .05), (1.1, h - .6, -.2, .05), (-h + .6, h - .6, d - .35, d - .1),
                               (-h - .2, -h + .05, .6, d - .6), (h - .05, h + .2, .6, d - .6)):
            box(m, x0, x1, y0, y1, roof, roof + .55, "csst-brick")
        box(m, -1.1, 1.1, -.55, 1.5, roof, roof + 1.85, "white")
        solid(m, [[(x, y, z) for x, z in ((-1.25, roof + 1.85), (1.25, roof + 1.85), (0, roof + 2.5))] for y in (-.62, 1.55)],
              "white")
        zc = roof + 1.0
        rod(m, (0, -.53, zc), (0, -.62, zc), .72, "csst-dial", 16)
        box(m, -.03, .03, -.66, -.6, zc, zc + .55, "white")
        box(m, 0, .42, -.665, -.61, zc - .03, zc + .03, "white")
        # the dome: wide (about half the tower) on a drum, close behind the clock, as the photographs show it over the parapet
        lathe(m, 0, 2.6, [(roof - .02, 2.1), (roof + 1.4, 2.1), (roof + 1.4, 2.3), (roof + 1.55, 2.3), (roof + 2.1, 2.18),
                          (roof + 2.65, 1.85), (roof + 3.15, 1.3), (roof + 3.5, .6), (roof + 3.65, .15)], "csst-copper", 16)
        lathe(m, 0, 2.6, [(roof + 3.63, .1), (roof + 3.95, .05), (roof + 4.05, .16), (roof + 4.25, .16), (roof + 4.35, .05),
                          (roof + 4.6, .03)], "lead-dark", 8)
    return m


MODELS = {"cable-street-studios": build}
