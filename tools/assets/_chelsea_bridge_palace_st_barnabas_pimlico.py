"""St Barnabas, St Barnabas Street, Pimlico (Historic England list entry 1265057, grade I; OSM osm-174444765).

The list entry: 1847-50 by Thomas Cundy II assisted by William Butterfield, Early English Gothic; Kentish ragstone with Bath stone
ashlar dressings, slate pitched roofs to eaves; a five-bay nave with lean-to aisles and a clerestory, a lower chancel, west and
south entrances; a five-stage tower at the north-west with a broach spire and dripping eaves, triple bell louvres and one lucarne
to each face. Built here, on the OSM footprint only (the parsonage and school beside it are their own footprints): the ragstone nave
and clerestory under its steep slate roof with stone-coped gables, the west front to St Barnabas Street (the moulded west doorway
under a stepped triple lancet and a gable lancet), the lean-to aisles with paired lancets between set-off buttresses, the gabled
south porch on the west bay of the south aisle, the lower chancel with its triple east lancet, the low vestry range at the
north-east; the tower with set-off angle buttresses, a doorway and twin lancets, an oculus stage just clear of the nave roof, the
belfry's three louvred lancets on each face under a corbel table, and the pale restored broach spire with its four gabled lucarnes,
broaches and gilt vane cross. No lettering.
Look-only photographs (never traced or measured): George Rex, "St Barnabas' Church Pimlico" (Commons 6881707191, CC BY-SA 2.0: the
pale broach spire, lucarne of two lights, belfry triple lancets, ragstone tower and nave); Robin Sones, "St Barnabas Church, St
Barnabas Street SW1" (geograph 3440817, CC BY-SA 2.0: the tower's oculus over the nave roof, the clerestory and south aisle, the
west front) and "Church buildings, St Barnabas Street SW1" (geograph 3440815, CC BY-SA 2.0). Street View consulted for comparison
only (the ragstone and Bath stone colours of the group from Pimlico Road).
The list entry names no stone for the spire; the photographs show it pale ashlar, far lighter than the ragstone. Its colour (#d9d2c2
read from them) is scaled by 0.78 in linear light to #c2bcae, as art-bible section 2 scales sun-facing landmark stone (Admiralty
Arch), so the spire does not clip in the golden-hour sun.
Heights from chelsea_bridge_palace_survey.json and the EA 1 m LiDAR DSM (OGL v3): nave ridge 24.3 m OD and clerestory eaves 18 m,
aisle eaves 11-11.5 m, chancel ridge 22 m, vestry and porch 10-12 m, the tower's eaves (the spire's foot) 30.3 m, the spire's
point 50.1 m and its vane cross to the survey's top 51.26 m (the DSM's peak, over the spire's axis). The DSM's tower stands
about 0.8 m west of OSM's; the tower is placed on OSM's outline. Ground 6.35 m OD.
Survey frame: x along the nave (+x east, the chancel), y across it (+y north, toward Pimlico Road), z metres OD.
"""
import math

NAME = "st-barnabas-pimlico"
INSCRIPTIONS = []   # the list entry cites no inscription
PALETTE = {"stb-ragstone": "837f75", "stb-rag-dark": "69655d", "stb-bath": "d6c6a0", "stb-spire": "c2bcae",
           "stb-slate": "5b5a61", "stb-door": "4e3c30", "stb-louvre": "4a4541"}

RAG, PLINTH, BATH, SPIRE, SLATE = "stb-ragstone", "stb-rag-dark", "stb-bath", "stb-spire", "stb-slate"
DOOR, LOUVRE, GLASS = "stb-door", "stb-louvre", "window-dark"

G = 6.35                              # the ground at the west front (survey), the heights' datum
NAVE_S, NAVE_N = -4.9, 3.9            # the clerestory walls (DSM roof profile, ridge over y = -0.5)
NAVE_W, NAVE_E = -15.27, 5.3          # the west front (OSM) and the chancel arch gable (the DSM ridge's step)
EAVES, RIDGE = 18.0, 24.3
BAYS = [NAVE_W + 4.114 * k for k in range(6)]   # five bays, west front to the chancel arch
TX0, TX1, TY0, TY1 = -15.95, -9.45, 3.5, 10.0   # the tower (OSM's north-west corner)
TXC, TYC, TH = (TX0 + TX1) / 2, (TY0 + TY1) / 2, 3.25
EAVE_T, BROACH, TIP, VANE = 30.3, 34.4, 50.1, 51.3
SPIRE_E = 3.5                         # the spire's foot: apothem 0.25 m past the walls (the dripping eaves)


def lancet(a, b, z0, zs, za, n=2):
    """A pointed light's outline (s, z): the sill at z0, springing at zs, apex za."""
    return [(a, z0), (b, z0), (b, zs)] + pointed(a, b, zs, za, n)[::-1] + [(a, zs)]


def pointed(a, b, zs, za, n):
    from city_landmarks import pointed as p
    return p(a, b, zs, za, n)


def window(m, x, w, z0, za, fill=GLASS, f=.13, proud=.1, sill=True, k=1.15, fill_proud=.03, inner=0.0):
    """A lancet on a wall (civic.wall frame, -y outward): a Bath stone ring proud of the wall round a glass (or door, louvre) light.
    inner widens the ring's hole past the light (a second order round an inner one)."""
    from city_landmarks import box, slab_y
    a, b = x - w / 2, x + w / 2
    zb = z0 - .06
    zs = za - k * w
    hole = lancet(a - inner, b + inner, zb, zs, za + inner * 1.2)
    out = lancet(a - inner - f, b + inner + f, zb, zs, za + (inner + f) * 1.25)
    ring = [out[0], hole[0]] + hole[2:][::-1] + [hole[1]] + out[1:]
    slab_y(m, ring, -proud, .08, BATH)
    if fill:
        slab_y(m, lancet(a, b, zb, zs, za), -fill_proud, .06, fill)
    if sill:
        box(m, a - f - .04, b + f + .04, -proud - .06, .05, z0 - .16, z0, BATH)


def door(m, x, w, base, za):
    """A moulded pointed doorway: two stepped Bath stone orders round a dark door."""
    window(m, x, w, base + .2, za, DOOR, f=.16, proud=.13, sill=False, k=.85, fill_proud=.02)
    window(m, x, w, base + .22, za + .1, None, f=.2, proud=.25, sill=False, k=.85, inner=.14)


def buttress(m, x, base, steps, color=RAG, half=.3):
    """A set-off buttress on a wall (civic.wall frame): steps of (projection, top), each under a sloped Bath stone weathering."""
    from city_landmarks import box, slab_x
    z = base + .13                                       # its foot under the ground, off the plinth's bottom
    for i, (d, top) in enumerate(steps):
        back = .05 + .012 * i                            # no two steps share a back face (inside the wall)
        box(m, x - half, x + half, -d, back, z, top, color)
        slab_x(m, [(-d - .03, top - .05), (.03, top - .05), (.03, top + .1 + d), (-d - .03, top + .03)], x - half - .02,
               x + half + .02, BATH)
        z = top - .1


def broach_spire(m, x, y, z0, z1, tip, e, color):
    """One closed broach spire about (x, y): an octagon whose cardinal faces rise from the square eaves (apothem e at z0), and over
    each corner a broach, two triangles from the eaves' corner to the middle of the octagon's diagonal face at z1, flanked by
    slivers of that face, so every broach meets the spire on its own planes."""
    h1 = e * (tip - z1) / (tip - z0)
    t = math.tan(math.pi / 8)
    verts, low, high = [], [], []
    for k in range(4):                                   # counter-clockwise: two octagon vertices, then the corner (its slot)
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        turn = lambda u, v: (u * c - v * s, u * s + v * c)
        for ring, z, h, corner in ((low, z0, e, (e, e)), (high, z1, h1, (h1 / 2 * (1 + t), h1 / 2 * (1 + t)))):
            for u, v in ((h, -h * t), (h, h * t), corner):
                du, dv = turn(u, v)
                ring.append(len(verts))
                verts.append((x + du, y + dv, z))
    verts.append((x, y, tip))
    apex = len(verts) - 1
    faces = [tuple(low[i] for i in range(12) if i % 3 != 2)[::-1]]      # the soffit: the octagon...
    for k in range(4):
        a0, b0, c0, n0 = low[3 * k], low[3 * k + 1], low[3 * k + 2], low[(3 * k + 3) % 12]
        a1, b1, m1, n1 = high[3 * k], high[3 * k + 1], high[3 * k + 2], high[(3 * k + 3) % 12]
        faces += [(n0, c0, b0),                                         # ...and the corner under the broach
                  (a0, b0, b1, a1),                                     # the cardinal face
                  (b0, c0, m1), (c0, n0, m1), (b0, m1, b1), (n0, n1, m1),   # the broach and its slivers
                  (a1, b1, apex), (b1, m1, apex), (m1, n1, apex)]
    m.add(verts, faces, color)


def along(a, b, p):
    """The civic.wall x of point p (x, y) on the wall from a to b."""
    length = math.dist(a, b)
    return ((p[0] - (a[0] + b[0]) / 2) * (b[0] - a[0]) + (p[1] - (a[1] + b[1]) / 2) * (b[1] - a[1])) / length


def build(p):
    from civic import wall
    from city_landmarks import box, prism, slab_x, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    base = p["ground_min"] - .2
    prism(m, [tuple(q) for q in p["outline"]], base, G + .45, PLINTH)          # the ragstone base course on OSM's outline

    # ---- nave, clerestory and roof ---------------------------------------------------------------------------------------------
    box(m, NAVE_W, NAVE_E, NAVE_S, NAVE_N, base + .05, EAVES, RAG)
    yc = (NAVE_S + NAVE_N) / 2
    slab_x(m, [(NAVE_S - .4, EAVES - .3), (NAVE_N + .4, EAVES - .3), (yc, RIDGE)], NAVE_W + .45, NAVE_E + .3, SLATE)
    for x0, x1 in ((NAVE_W + .01, NAVE_W + .5), (NAVE_E - .3, NAVE_E + .37)):        # the stone-coped gables, west and chancel arch
        slab_x(m, [(NAVE_S - .55, EAVES - .4), (NAVE_N + .55, EAVES - .4), (yc, RIDGE + .45)], x0 + .04, x1 - .04, BATH)
        slab_x(m, [(NAVE_S - .1, EAVES - .65), (NAVE_N + .1, EAVES - .65), (yc, RIDGE - .1)], x0, x1, RAG)
    # clerestory: two small lancets a bay, over the aisle roofs
    with wall(m, (NAVE_W, NAVE_S), (NAVE_E, NAVE_S)):
        for x0, x1 in zip(BAYS, BAYS[1:]):
            c = along((NAVE_W, NAVE_S), (NAVE_E, NAVE_S), ((x0 + x1) / 2, NAVE_S))
            for d in (-.47, .47):
                window(m, c + d, .55, 15.15, 17.35, f=.12)
    with wall(m, (NAVE_E, NAVE_N), (NAVE_W, NAVE_N)):
        for x0, x1 in zip(BAYS, BAYS[1:]):
            if x0 < TX1:
                continue
            c = along((NAVE_E, NAVE_N), (NAVE_W, NAVE_N), ((x0 + x1) / 2, NAVE_N))
            for d in (-.47, .47):
                window(m, c + d, .55, 15.15, 17.35, f=.12)

    # the west front: moulded doorway, stepped triple lancet, a lancet in the gable, a buttress at the south corner
    wa, wb = (NAVE_W, TY0), (NAVE_W, NAVE_S)
    with wall(m, wa, wb):
        c = along(wa, wb, (NAVE_W, -.5))
        door(m, c, 1.75, base, G + 4.1)
        window(m, c, 1.0, 11.1, 16.5)
        for d in (-1.5, 1.5):
            window(m, c + d, .82, 11.1, 15.2)
        window(m, c, .5, 19.2, 21.2, f=.1)
        buttress(m, along(wa, wb, (NAVE_W, NAVE_S + .45)), base, [(.7, 9.5), (.45, 15.0)])

    # ---- aisles ---------------------------------------------------------------------------------------------------------------
    north = [(TX1 - .1, NAVE_N + .05), (9.15, NAVE_N + .05), (9.15, 7.62), (TX1 - .1, 6.88)]
    prism(m, north, base + .06, 11.3, RAG)
    slab_x(m, [(NAVE_N - .05, 14.5), (8.0, 11.38), (8.0, 11.18), (NAVE_N - .05, 11.18)], TX1 - .2, 9.2, SLATE)
    na, nb = north[2], north[3]
    with wall(m, na, nb):
        for x in BAYS[2:]:
            buttress(m, along(na, nb, (x, 7.2)), base, [(.6, 8.6), (.4, 10.2)])
        for x0, x1 in zip([TX1] + BAYS[2:], BAYS[2:] + [9.0]):
            c = (x0 + x1) / 2
            for d in ((-.5, .5) if x1 - x0 > 3 else (0,)):
                window(m, along(na, nb, (c + d, 7.2)), .62, 7.7, 10.25)

    south = [(-14.45, -9.45), (-7.45, -9.40), (10.1, -8.85), (9.92, NAVE_S - .05), (-14.45, NAVE_S - .05)]
    prism(m, south, base + .07, 11.0, RAG)
    slab_x(m, [(NAVE_S + .05, 14.45), (-9.95, 11.1), (-9.95, 10.9), (NAVE_S + .05, 10.9)], -14.3, 9.85, SLATE)
    for x0, x1 in ((-14.44, -14.1), (9.55, 9.9)):        # the lean-to's coped half-gables, west and east
        slab_x(m, [(-9.5, 10.95), (NAVE_S + .1, 10.95), (NAVE_S + .1, 14.75), (-9.5, 11.65)], x0, x1, RAG)
        slab_x(m, [(-9.7, 11.48), (NAVE_S + .15, 14.7), (NAVE_S + .15, 14.94), (-9.7, 11.72)], x0 - .06, x1 + .06, BATH)
    sa, sb = south[1], south[2]
    with wall(m, sa, sb):
        for x in BAYS[3:]:
            buttress(m, along(sa, sb, (x, -9.2)), base, [(.6, 8.6), (.4, 10.0)])
        for x0, x1 in zip(BAYS[2:], BAYS[3:] + [10.1]):
            c = (x0 + x1) / 2
            for d in (-.5, .5):
                window(m, along(sa, sb, (c + d, -9.2)), .62, 7.7, 10.25)
    with wall(m, south[4], south[0]):                     # the aisle's west wall, set back from the front
        window(m, 0, .75, 7.6, 10.1)
    with wall(m, south[2], south[3]):                     # the south chapel's east wall
        window(m, 0, .8, 7.7, 10.2)

    # ---- the south porch on the aisle's west bay -------------------------------------------------------------------------------
    porch = [(-14.24, -13.35), (-7.57, -13.35), (-7.55, -9.5), (-14.38, -9.5)]
    prism(m, porch, base + .08, 9.6, RAG)
    px = -10.9
    slab_y(m, [(-14.65, 9.45), (-7.15, 9.45), (px, 12.1)], -13.15, -9.3, SLATE)
    slab_y(m, [(-14.75, 9.35), (-7.05, 9.35), (px, 12.5)], -13.30, -12.98, BATH)
    slab_y(m, [(-14.45, 9.25), (-7.35, 9.25), (px, 12.2)], -13.34, -12.95, RAG)
    with wall(m, porch[0], porch[1]):
        door(m, along(porch[0], porch[1], (px, -13.35)), 1.6, base, G + 3.6)
        window(m, along(porch[0], porch[1], (px, -13.35)), .36, 10.75, 11.6, f=.1)
    with wall(m, porch[1], porch[2]):
        window(m, 0, .6, 7.6, 9.3)
    with wall(m, porch[3], porch[0]):
        window(m, 0, .6, 7.6, 9.3)

    # ---- the chancel ----------------------------------------------------------------------------------------------------------
    CS, CN, CE = -5.05, 5.05, 16.7
    box(m, NAVE_E - .1, CE, CS, CN, base + .09, 15.4, RAG)
    slab_x(m, [(CS - .4, 15.15), (CN + .4, 15.15), (0, 22.05)], NAVE_E + .25, CE - .3, SLATE)
    slab_x(m, [(CS - .55, 15.05), (CN + .55, 15.05), (0, 22.5)], CE - .35, CE - .05, BATH)
    slab_x(m, [(CS - .1, 14.9), (CN + .1, 14.9), (0, 21.9)], CE - .37, CE - .01, RAG)
    with wall(m, (CE, CS), (CE, CN)):                     # the triple east lancet
        window(m, 0, 1.15, 8.7, 17.0)
        for d in (-1.6, 1.6):
            window(m, d, .95, 8.7, 15.6)
        for d in (-CN + .35, CN - .35):
            buttress(m, d, base, [(.7, 10.0), (.45, 13.8)], half=.32)
    with wall(m, (10.1, CS), (CE, CS)):
        for x in (11.9, 14.9):
            window(m, along((10.1, CS), (CE, CS), (x, CS)), .9, 9.2, 13.6)
        buttress(m, along((10.1, CS), (CE, CS), (13.4, CS)), base, [(.6, 9.5), (.4, 13.4)])
    with wall(m, (CE, CN), (NAVE_E, CN)):
        for x in (11.6, 14.2):
            window(m, along((CE, CN), (NAVE_E, CN), (x, CN)), .6, 12.1, 14.5, f=.1)

    # ---- the vestry range at the north-east -----------------------------------------------------------------------------------
    vestry = [(9.1, CN - .05), (16.8, CN - .05), (15.03, 14.08), (9.12, 13.15)]
    prism(m, vestry, base + .1, 9.8, RAG)
    solid(m, [[(x, y, 9.62) for x, y in offset(vestry, [-.3] * 4)], [(x, y, 11.25) for x, y in offset(vestry, [3.2] * 4)]], SLATE)
    with wall(m, vestry[2], vestry[3]):
        for x in (-1.5, 1.5):
            window(m, x, .7, 7.4, 9.2, f=.1)
    with wall(m, vestry[1], vestry[2]):
        window(m, 0, .7, 7.4, 9.2, f=.1)
    with wall(m, vestry[3], vestry[0]):
        window(m, along(vestry[3], vestry[0], (9.1, 10.6)), .7, 7.4, 9.2, f=.1)

    # ---- the tower ------------------------------------------------------------------------------------------------------------
    box(m, TX0, TX1, TY0, TY1, base + .11, EAVE_T + .15, RAG)
    for z0, z1 in ((11.15, 11.4), (17.75, 18.0), (23.85, 24.1)):                # string courses
        box(m, TX0 - .08, TX1 + .08, TY0 - .08, TY1 + .08, z0, z1, BATH)
    box(m, TX0 - .12, TX1 + .12, TY0 - .12, TY1 + .12, 29.6, EAVE_T + .05, BATH)       # the corbel table under the eaves
    corners = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)]
    for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        face = ("south", "east", "north", "west")[i]
        with wall(m, a, b):
            for s in (-1, 1):                                                    # the angle buttresses, set off three times
                buttress(m, s * (TH - .55), base, [(.62, 11.0), (.45, 17.5), (.28, 23.4)], half=.42)
            for k in range(4):                                                   # the corbel table's corbels
                x = -2.4 + 1.6 * k
                box(m, x - .14, x + .14, -.22, .05, 29.25, 29.65, BATH)
            if face == "west":
                door(m, 0, 1.3, base, G + 3.3)
            if face in ("west", "north"):
                for d in (-.6, .6):
                    window(m, d, .62, 12.3, 16.6)
            if face == "north":
                window(m, 0, .55, 7.8, 10.2, f=.11)
            m.beam((0, .05, 20.8), (0, -.1, 20.8), .85, BATH, 12)                 # the oculus stage over the nave roof
            m.beam((0, .03, 20.8), (0, -.14, 20.8), .58, GLASS, 12)
            for d in (-1.0, 0.0, 1.0):                                           # the belfry's three louvred lancets
                window(m, d, .62, 24.55, 28.95 if d == 0 else 28.6, LOUVRE, f=.1, fill_proud=.015)

    # the broach spire: octagonal, its cardinal faces rising from the eaves' edge, broaches over the corners, four lucarnes
    broach_spire(m, TXC, TYC, EAVE_T, BROACH, TIP, SPIRE_E, SPIRE)
    apo = lambda z: SPIRE_E * (TIP - z) / (TIP - EAVE_T)
    z0, ze, za = 35.3, 37.4, 38.55
    front = apo(z0) + .3
    gable = [(-.62, z0), (.62, z0), (.62, ze), (0, za), (-.62, ze)]
    for s in (-1, 1):
        slab_x(m, [(TYC + u, z) for u, z in gable], TXC + s * .9, TXC + s * front, SPIRE)
        slab_y(m, [(TXC + u, z) for u, z in gable], TYC + s * .9, TYC + s * front, SPIRE)
        for d in (-.24, .24):
            light = lancet(d - .14, d + .14, z0 + .35, z0 + 1.35, z0 + 1.7)
            lo, hi = sorted((TXC + s * (front - .03), TXC + s * (front + .03)))
            slab_x(m, [(TYC + u, z) for u, z in light], lo, hi, LOUVRE)
            lo, hi = sorted((TYC + s * (front - .03), TYC + s * (front + .03)))
            slab_y(m, [(TXC + u, z) for u, z in light], lo, hi, LOUVRE)
    m.beam((TXC, TYC, TIP - .3), (TXC, TYC, VANE), .05, "gilt", 4)               # the vane cross
    m.beam((TXC - .38, TYC, VANE - .45), (TXC + .38, TYC, VANE - .45), .04, "gilt", 4)
    box(m, TXC + .02, TXC + .5, TYC - .015, TYC + .015, VANE - .95, VANE - .7, "gilt")
    return m
