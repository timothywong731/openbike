"""The Black Friar, 174 Queen Victoria Street, Blackfriars (Grade II*, Historic England list entry 1285723; OSM way 166320158).

The list entry: c1875, remodelled c1905 and 1917 by H Fuller Clark with sculpture by Frederick Callcott and Henry Poole; yellow stock
brick with granite and Portland stone dressings, mosaic and copper enrichment; a roughly triangular plan on the corner, four storeys
and cellars, a flat roof with two tall chimneys, a projecting cornice and blocking course; one window to Queen Victoria Street, one to
the chamfered angle, three to the New Bridge Street return; tripartite windows with enriched pediments at the first and second floors
to Queen Victoria Street, enriched pediments at the first and second floors to New Bridge Street, a clock on the angle, patterned
cast-iron window guards; the pub front wraps round the building with segmental arched entrances on both streets and at the angle,
transom and mullion windows, a deep mosaic fascia interrupted by carved panels over the entrance piers. Proportions and colours from
the list entry and look-only photographs (Wikimedia Commons "The Black Friar (16634557733).jpg", CC BY-SA; not traced or measured).

The frame: x north, y west (bearing 269.1); the sharp nose points south-west at the Blackfriars crossing. The EA 1 m DSM over the plan:
the four-storey wedge stands only on the strip along New Bridge Street (21.6-22.2 m OD, chimneys to 23.3), its back wall a straight
line about 3 m east of that face; the rest of the OSM outline, back to the railway viaduct, is the pub's single-storey rear (the
saloon and the Grotto) at 12.3-13.6 m OD. So: the wedge from the nose to that line, the low block behind it. The nose is a rounded
Portland bay over the angle's door: the black-robed friar on a ledge over the fascia (Poole died 1928: suggested by mass only, a plain
robed figure), the clock above him, three narrow lights a floor above that, a lead cap over the cornice. No pub name, number or word
on the fascia: the mosaic band is plain. Built by palace_limehouse_landmarks.py.
"""
import math

INSCRIPTIONS = {"the-black-friar": []}   # the fascia's lettering is the pub's name and number: never lettered
GLASS = {"the-black-friar"}
FINISH = {"bf-stock": "c9a85e", "bf-stone": "e2d6bf", "bf-stone-shade": "cdbfa6", "bf-granite": "8f8582", "bf-marble": "b8aba0",
          "bf-mosaic": "5f8a6e", "bf-bronze": "2c2b29", "bf-roof": "7f7678", "bf-pot": "b06a48"}

G = 7.0          # the pavement's DTM at the nose and along New Bridge Street (6.9-7.1); Queen Victoria Street falls to 6.6 at the viaduct
LOW = 13.25      # the rear block's parapet, m OD (the DSM: 12.3-13.6)
CORNICE = 20.85  # the wedge's cornice (the DSM's roof 21.6-21.8 is the blocking course)
FLOORS = ((G + 5.6, 2.0), (G + 8.6, 1.8), (G + 11.3, 1.6))   # sill and height of the first, second and third floors' windows


def unit(v):
    n = math.hypot(*v)
    return v[0] / n, v[1] / n


def offset(ring, d):
    """A counter-clockwise ring with every edge moved d metres outward (negative: inward), mitred at the corners."""
    lines = []
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        tx, ty = unit((x2 - x1, y2 - y1))
        lines.append(((x1 + ty * d, y1 - tx * d), (tx, ty)))
    out = []
    for ((px, py), (rx, ry)), ((qx, qy), (sx, sy)) in zip(lines[-1:] + lines[:-1], lines):
        u = ((qx - px) * sy - (qy - py) * sx) / (rx * sy - ry * sx)
        out.append((px + rx * u, py + ry * u))
    return out


def band(m, path, section, color, trim=0.0):
    """A moulding along an open run of a counter-clockwise outline: section [(out, z)], out metres outward of the wall, mitred; its
    ends pulled trim metres in (bands that overlap in height end apart, so their end caps never lie in one plane)."""
    path = list(path)
    for i, j in ((0, 1), (-1, -2)):
        tx, ty = unit((path[j][0] - path[i][0], path[j][1] - path[i][1]))
        path[i] = (path[i][0] + tx * trim, path[i][1] + ty * trim)
    rings = []
    for i, p in enumerate(path):
        segs = ([(path[i - 1], p)] if i else []) + ([(p, path[i + 1])] if i + 1 < len(path) else [])
        ns = [unit((b[1] - a[1], a[0] - b[0])) for a, b in segs]
        nx, ny = unit((sum(n[0] for n in ns), sum(n[1] for n in ns)))
        k = 1 / (nx * ns[0][0] + ny * ns[0][1])
        rings.append([(p[0] + nx * d * k, p[1] + ny * d * k, z) for d, z in section])
    ring = rings[0]
    n = [0.0, 0.0]
    for (x1, y1, z1), (x2, y2, z2) in zip(ring, ring[1:] + ring[:1]):   # Newell's normal, in plan
        n[0] += (y1 - y2) * (z1 + z2)
        n[1] += (z1 - z2) * (x1 + x2)
    if n[0] * (path[1][0] - path[0][0]) + n[1] * (path[1][1] - path[0][1]) < 0:
        rings = [r[::-1] for r in rings]
    m.profile(rings, color)


def build(p):
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, obox, prism, rod, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .3
    o = [tuple(q) for q in p["outline"]]
    # 0-1-2 the viaduct side, 2-3-4-5 the party walls to the north, 5-6 New Bridge Street, 6-7-8 the angle, 8-0 Queen Victoria Street
    p5, p6, p7, p8, p0 = o[5], o[6], o[7], o[8], o[0]

    def at(a, b, t):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    # The wedge's back wall: from 4.7 m along Queen Victoria Street (one bay) to the north party wall 2.7 m in from New Bridge Street
    q = at(p8, p0, 4.7 / math.dist(p8, p0))
    n = at(o[4], p5, (.4 - o[4][1]) / (p5[1] - o[4][1]))
    tall = [q, n, p5, p6, p7, p8]
    behind = lambda r: (n[0] - q[0]) * (r[1] - q[1]) - (n[1] - q[1]) * (r[0] - q[0])   # > 0: the wedge's side

    # The rear block runs 0.3 m under the wedge, its two cut corners 6 cm inside the wedge's faces (no coplanar walls)
    tx, ty = unit((p0[0] - p8[0], p0[1] - p8[1]))             # along Queen Victoria Street; inward is (-ty, tx)
    low = [(q[0] - tx * .3 - ty * .06, q[1] - ty * .3 + tx * .06), p0, o[1], o[2], o[3], o[4], (n[0] - .06, n[1] + .3)]
    prism(m, low, base - .04, LOW, "bf-stock")
    prism(m, offset(low, .08), LOW - .05, LOW + .17, "bf-stone")                    # the parapet's coping
    prism(m, offset(low, -.35), LOW + .15, LOW + .19, "bf-roof")
    prism(m, tall, base, CORNICE, "bf-stock")

    # The wedge's cornice and blocking course, all round
    solid(m, [[(x, y, z) for x, y in offset(tall, d)] for d, z in ((-.08, CORNICE - .08), (.3, CORNICE + .2), (.38, CORNICE + .2),
                                                                  (.38, CORNICE + .42), (-.08, CORNICE + .45))], "bf-stone")
    prism(m, offset(tall, .05), CORNICE + .4, 21.85, "bf-stone")
    prism(m, offset(tall, -.35), 21.83, 21.88, "bf-roof")

    # The nose: a round bay on the angle, tangent to both streets' faces and 0.12 m proud of them
    d1, d2 = unit((p6[0] - p5[0], p6[1] - p5[1])), unit((p8[0] - p0[0], p8[1] - p0[1]))
    den = d1[0] * -d2[1] - d1[1] * -d2[0]
    t = ((p0[0] - p5[0]) * -d2[1] - (p0[1] - p5[1]) * -d2[0]) / den
    apex = (p5[0] + t * d1[0], p5[1] + t * d1[1])
    u = unit((d1[0] + d2[0], d1[1] + d2[1]))
    half = math.acos(d1[0] * d2[0] + d1[1] * d2[1]) / 2
    r = 1.17
    c = (apex[0] - u[0] * r / math.sin(half), apex[1] - u[1] * r / math.sin(half))
    R, sides, ua = r + .12, 16, math.atan2(u[1], u[0])
    ap = R * math.cos(math.pi / sides)

    def drum(levels, color, k=sides):
        solid(m, [[(c[0] + rr * math.cos(ua + (i + .5) * math.tau / k), c[1] + rr * math.sin(ua + (i + .5) * math.tau / k), z)
                   for i in range(k)] for z, rr in levels], color)

    def facet(j, depth, half_w, z0, z1, color, sheen=False, out=0.0):
        """A box on the bay's facet j (0 faces the crossing): depth from the facet inward, out proud of it."""
        a = ua + j * math.tau / sides
        ax, ay = math.cos(a), math.sin(a)
        prism(m, [(c[0] + ax * d - ay * w_, c[1] + ay * d + ax * w_) for d, w_ in
                  ((ap - depth, -half_w), (ap + out, -half_w), (ap + out, half_w), (ap - depth, half_w))], z0, z1, color, sheen)

    g4 = G + 4.85                                   # the ledge over the fascia, the friar's feet
    drum([(G + 4.4, R + .55), (g4, R + .55), (g4, R), (G + 8.45, R),
          (G + 8.45, R + .1), (G + 8.65, R + .1), (G + 8.65, R), (G + 10.95, R), (G + 10.95, R + .08), (G + 11.1, R + .08),
          (G + 11.1, R), (CORNICE - .05, R), (CORNICE + .2, R + .3), (CORNICE + .42, R + .3), (CORNICE + .42, R - .05), (21.9, R - .05),
          (21.9, R - .12)], "bf-stone")
    drum([(21.88, R - .14), (22.12, R * .78), (22.34, R * .42), (22.5, .1)], "lead-dark", 8)
    drum([(G + 3.38, R + .04), (G + 4.44, R + .04)], "bf-mosaic")             # the fascia's bow round the angle
    for j in (-1, 0, 1):                                                       # three lights a floor; the first floor's behind the friar
        for z0, h in ((G + 5.3, 1.7), (G + 8.8, 1.6), (G + 11.4, 1.5)):
            facet(j, .08, .17, z0, z0 + h, "window-dark", True, .025)
            facet(j, .05, .22, z0 - .14, z0 - .02, "bf-stone", out=.08)
    # The clock in its stone panel over the friar
    facet(0, .25, .62, G + 7.3, G + 8.72, "bf-stone-shade", out=.12)
    zc = G + 7.98
    front = lambda d: (c[0] + u[0] * (ap + d), c[1] + u[1] * (ap + d), zc)
    rod(m, front(.05), front(.18), .55, "iron", 16)
    rod(m, front(.1), front(.21), .47, "gilt", 16)
    side = (-u[1], u[0])
    tip = lambda d, a, l: (c[0] + u[0] * (ap + d) + side[0] * l * math.sin(a), c[1] + u[1] * (ap + d) + side[1] * l * math.sin(a),
                           zc + l * math.cos(a))
    rod(m, front(.2), tip(.24, 2.2, .3), .03, "iron")
    rod(m, front(.2), tip(.25, -.35, .4), .025, "iron")

    # The friar on the ledge: a plain hooded, robed figure, hands folded in his sleeves
    fx, fy = c[0] + u[0] * (R + .42), c[1] + u[1] * (R + .42)
    f0 = g4 - .02
    lathe(m, fx, fy, [(G + 3.95, .1), (G + 4.5, .53), (g4 - .01, .53)], "bf-stone", 10)      # his corbel
    lathe(m, fx, fy, [(f0, 0.51), (f0 + 0.23, 0.48), (f0 + 1.02, 0.41), (f0 + 1.64, 0.39), (f0 + 1.90, 0.33), (f0 + 2.01, 0.19)], "bf-bronze", 10)
    lathe(m, fx, fy, [(f0 + 1.92, 0.18), (f0 + 2.06, 0.23), (f0 + 2.28, 0.22), (f0 + 2.49, 0.13), (f0 + 2.60, 0.03)], "bf-bronze", 8)
    obox(m, fx + u[0] * .3, fy + u[1] * .3, .29, .15, f0 + 1.13, f0 + 1.49, ua + math.pi / 2, "bf-bronze")
    lathe(m, fx + u[0] * .08, fy + u[1] * .08, [(f0 + 2.03, 0.15), (f0 + 2.26, 0.17), (f0 + 2.37, 0.09)], "bf-bronze", 8)   # the face, hooded

    # The pub front: granite plinth, marble panels, Portland piers and mullioned windows, the plain mosaic fascia, the ledge-cornice
    front_run = [p5, p6, p7, p8, p0]
    band(m, front_run, [(-.05, base + .05), (.11, base + .05), (.11, G + .45), (.06, G + .55), (-.05, G + .55)], "bf-granite")
    band(m, front_run, [(-.06, G + .5), (.06, G + .5), (.06, G + 3.44), (-.06, G + 3.44)], "bf-marble", .015)
    band(m, front_run, [(-.07, G + 3.4), (.15, G + 3.4), (.15, G + 4.42), (-.07, G + 4.42)], "bf-mosaic")
    band(m, front_run, [(-.08, G + 3.32), (.17, G + 3.32), (.17, G + 3.46), (-.08, G + 3.46)], "gilt", .045)
    band(m, front_run, [(-.08, G + 4.36), (.17, G + 4.36), (.17, G + 4.46), (-.08, G + 4.46)], "gilt", .045)
    band(m, front_run, [(-.09, G + 4.42), (.22, G + 4.42), (.42, G + 4.62), (.42, G + 4.82), (-.09, G + 4.82)], "bf-stone", .015)

    def shopfront(a, b, bays, doors, z_floor):
        with wall(m, a, b) as w:
            xs = [-w / 2 + .35 + (w - .7) * k / bays for k in range(bays + 1)]
            for x in xs:
                box(m, x - .3, x + .3, -.21, .04, base + .02, G + 3.48, "bf-stone")
                box(m, x - .32, x + .32, -.2, .0, G + 3.44, G + 4.38, "bf-stone-shade")            # the carved panels over the piers
            for k, (x0, x1) in enumerate(zip(xs, xs[1:])):
                x = (x0 + x1) / 2
                if k in doors:
                    opening(m, x, -.08, z_floor - .3, min(1.4, x1 - x0 - .8), 3.2, "wood-dark", arch=6, trim="bf-stone")
                    continue
                box(m, x0 + .31, x1 - .31, -.09, -.01, G + .66, G + 3.12, "window-dark", sheen=True)
                box(m, x0 + .28, x1 - .28, -.16, .0, G + .54, G + .68, "bf-stone")                # the sill over the cellar lights
                box(m, x0 + .32, x1 - .32, -.125, -.06, G + 2.52, G + 2.62, "bf-stone")           # the transom
                lights = max(2, round((x1 - x0 - .62) / .6))
                for i in range(1, lights):
                    u_ = x0 + .31 + (x1 - x0 - .62) * i / lights
                    box(m, u_ - .05, u_ + .05, -.12, -.05, G + .68, G + 3.1, "bf-stone")
            return w

    shopfront(p5, p6, 6, (0, 3), G - .05)
    shopfront(p8, p0, 6, (1,), G - .2)
    with wall(m, p6, p7) as w:                                                      # the angle's door
        opening(m, 0, -.08, G - .3, .95, 3.15, "wood-dark", arch=6, trim="bf-stone")

    # The upper floors' windows: stone architraves, white sashes, pediments on the first and second floors, iron guards
    def window(x, z, w, h, lights=1, pediment=False, guard=False):
        box(m, x - w / 2 - .17, x + w / 2 + .17, -.08, .05, z - .12, z + h + .17, "bf-stone")
        box(m, x - w / 2, x + w / 2, -.095, -.02, z, z + h, "window-dark", sheen=True)
        box(m, x - w / 2 - .26, x + w / 2 + .26, -.17, .04, z - .26, z - .11, "bf-stone")          # the sill
        if lights == 1:
            box(m, x - .035, x + .035, -.11, -.06, z + .03, z + h - .03, "bf-stone")
        for i in range(1, lights):
            u_ = x - w / 2 + w * i / lights
            box(m, u_ - .09, u_ + .09, -.12, -.05, z + .01, z + h - .01, "bf-stone")
        box(m, x - w / 2 + .02, x + w / 2 - .02, -.115, -.065, z + h * .55, z + h * .55 + .06, "bf-stone")
        if pediment:
            top = z + h + .17
            box(m, x - w / 2 - .32, x + w / 2 + .32, -.28, .04, top - .02, top + .14, "bf-stone")
            slab_y(m, [(x - w / 2 - .32, top + .12), (x + w / 2 + .32, top + .12), (x, top + .12 + .3 + w * .18)], -.26, .03, "bf-stone")
        if guard:
            box(m, x - w / 2 - .08, x + w / 2 + .08, -.42, -.15, z - .24, z - .14, "iron")
            box(m, x - w / 2 - .08, x + w / 2 + .08, -.42, -.36, z + .66, z + .72, "iron")
            for i in range(5):
                u_ = x - w / 2 + .08 + (w - .16) * i / 4
                box(m, u_ - .025, u_ + .025, -.41, -.37, z - .16, z + .68, "iron")
            for e in (-1, 1):
                xe = x + e * (w / 2 + .08)
                box(m, xe - .03, xe + .03, -.405, -.16, z - .2, z + .7, "iron")

    with wall(m, p5, p6) as w:                                                       # New Bridge Street: three bays and two narrow
        for x, big in ((5.4, True), (2.9, False), (.4, True), (-2.1, False), (-4.6, True), (-6.8, False)):
            for f, (z, h) in enumerate(FLOORS):
                window(x, z, 1.3 if big else .75, h, pediment=big and f < 2, guard=big and f > 0)
    with wall(m, p8, p0) as w:                                                       # Queen Victoria Street: the tripartite bay
        x = -w / 2 + 2.55
        for f, (z, h) in enumerate(FLOORS):
            window(x, z, 2.0, h, lights=3, pediment=f < 2, guard=f > 0)
    with wall(m, q, n) as w:                                                         # the wedge's back over the rear block
        for x in (-4.6, -1.2, 2.2, 5.4):
            for z, h in FLOORS[1:]:
                window(x, z, .8, h * .85)

    # The two tall chimneys: by the angle over New Bridge Street, and at the north end (the DSM: 23.3 and 22.5 m OD)
    for cx, cy, hw, hd, top in ((-4.6, 6.5, .75, .5, 23.2), (5.3, 2.3, .55, .45, 22.6)):
        ang = math.atan2(d1[1], d1[0])
        obox(m, cx, cy, hw, hd, 21.7, top - .25, ang, "bf-stock")
        obox(m, cx, cy, hw + .1, hd + .1, top - .3, top - .12, ang, "bf-stone")
        for k in (-1, 0, 1) if hw > .6 else (-1, 1):
            px, py = cx + d1[0] * k * hw * .55, cy + d1[1] * k * hw * .55
            lathe(m, px, py, [(top - .14, .13), (top + .02, .11)], "bf-pot", 6)
    return m


MODELS = {"the-black-friar": build}
