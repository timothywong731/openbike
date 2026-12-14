"""The Swan, 46 Hammersmith Broadway, on the corner of Beadon Road (Grade II, Historic England list entry 1192058; OSM
osm-1002485821).

The list entry: 1901 by F. Miller, free Jacobean; red brick and stone, slate roof, four storeys and attics, the ground storey faced in
red and black granite (four unequal bays), a three-storey oriel bay on the angle over a chamfered corner, mosaic-ornamented gables,
cut brick. Look-only photographs (not traced or measured): Geograph 1783330 (Commons, "The Swan, Hammersmith Broadway W6") and Ewan
Munro's "Swan, Hammersmith, W6" (Commons 4388975111, CC BY-SA 2.0): the domed oriel on the corner, the stone-banded brick, the arched
granite ground storey on paired black columns, a canted bay and a stone roundel on the Broadway front, a central gable of a stone
aedicule between two mosaic lunettes under the tall chimney, a triangular mosaic gable where the front turns into Beadon Road, and
the lower four-storey wing down Beadon Road with its own small shaped gable.
Heights from barnes_survey.json (EA 1 m LiDAR): the DSM is flat at ground + 17.2 over the main block (the mansard's flat) and + 13.4
over the wing (frame y < -3); the survey's top (24.4) is the central chimney. The survey's eaves (20.81, its 60th percentile) lands
on the mansard; the cornice is set at ground + 14.5 under it. No pub name anywhere: the mosaics are coloured facets, no words.
Built by barnes_landmarks.py.
"""
import math

NAME = "the-swan-hammersmith"
INSCRIPTIONS = []   # the list entry cites no inscription; the pub's name is never lettered
PALETTE = {"swan-brick": "a63f35", "swan-granite": "5a2628", "swan-mosaic-gold": "d9a441", "swan-mosaic-green": "4f8f74",
           "swan-mosaic-rose": "c4727c", "swan-slate": "5f5c66"}
MOSAIC = ("swan-mosaic-green", "swan-mosaic-gold", "swan-mosaic-rose")

YC = -3.0                         # frame y where the main block (north) meets the lower Beadon Road wing (the DSM's step)
CORNICE, WING, FLAT = 14.5, 13.4, 17.2   # over the ground: the main cornice's top, the wing's parapet, the mansard's flat


def cut(a, b, y):
    """The point on segment a-b at frame y."""
    t = (y - a[1]) / (b[1] - a[1])
    return a[0] + (b[0] - a[0]) * t, y


def tessera(pts, k=.9):
    """A mosaic piece shrunk about its centroid, so neighbouring pieces share no vertex (the QA welds them)."""
    cx, cz = sum(x for x, _ in pts) / len(pts), sum(z for _, z in pts) / len(pts)
    return [(cx + (x - cx) * k, cz + (z - cz) * k) for x, z in pts]


def octagon(c, ang, apothem, z):
    """A ring of eight about c with a flat facing ang; flat j (facing ang + j * 45 degrees) runs from vertex j - 1 to vertex j."""
    r = apothem / math.cos(math.pi / 8)
    return [(c[0] + r * math.cos(ang + math.pi / 8 + k * math.pi / 4), c[1] + r * math.sin(ang + math.pi / 8 + k * math.pi / 4), z)
            for k in range(8)]


def build(p):
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    g, base, top = p["ground"], p["ground_min"] - .25, p["top"]
    V = [tuple(q) for q in p["outline"]]
    p56, p60 = cut(V[5], V[6], YC), cut(V[6], V[0], YC)
    main = V[:6] + [p56, p60]                       # the tall block: the Broadway front, the corner, the turn into Beadon Road
    wing = [p56, V[6], p60]                         # the four-storey wing down Beadon Road
    hip = [V[0], V[1], V[4], V[5], p56, p60]        # the main block without its chamfer: the mansard's plan (convex)
    off = lambda ring, d: offset(ring, [d] * len(ring))
    z0 = g + CORNICE

    def win(x, z, w, h, arch=6, y=0.0):
        opening(m, x, y, z, w, h, "glass", arch=arch, trim="cream")

    def arcade(bays, cols):
        """The granite ground storey: arched windows on a stall riser, black granite columns with stone capitals at the piers."""
        for x, w in bays:
            opening(m, x, -.08, g + .6, w, 3.0, "glass", arch=6, trim="swan-granite")
        for x in cols:
            lathe(m, x, -.22, [(base + .03, .2), (g + .45, .2), (g + .5, .15), (g + 3.45, .15)], "black", 8)
            lathe(m, x, -.22, [(g + 3.4, .17), (g + 3.6, .26), (g + 3.85, .26)], "cream", 8)

    def storeys(x):
        """A bay of the main block: a tall arched first-floor window behind a stone balconette, paired arched lights above."""
        win(x, g + 5.15, 1.4, 2.4)
        box(m, x - .95, x + .95, -.5, .05, g + 4.6, g + 5.3, "cream")
        for dx in (-.42, .42):
            win(x + dx, g + 8.7, .7, 1.75)
            win(x + dx, g + 11.55, .65, 1.55)

    def chimney(x, y, z1, w=1.2):
        box(m, x - w / 2, x + w / 2, y, y + .8, z0 + .8, z1 - .5, "swan-brick")
        box(m, x - w / 2 - .12, x + w / 2 + .12, y - .12, y + .92, z1 - .5, z1 - .3, "cream")
        for dx in (-w / 4, w / 4):
            lathe(m, x + dx, y + .4, [(z1 - .32, .14), (z1, .11)], "clay", 8)

    def gable(x0, chimney_top):
        """A stone aedicule with two arched lights and a pediment between two mosaic lunettes, the chimney stack behind."""
        half, r = 1.2, 1.05
        slab_y(m, [(x0 - half, z0 - .15), (x0 + half, z0 - .15), (x0 + half, z0 + 2.7), (x0, z0 + 3.5), (x0 - half, z0 + 2.7)],
               -.12, .8, "cream")
        for dx in (-.45, .45):
            win(x0 + dx, z0 + .45, .55, 1.6, y=-.12)
        for s in (-1, 1):
            cx = x0 + s * (half + r - .05)
            slab_y(m, [(cx + r * math.cos(math.pi * k / 8), z0 - .15 + r * math.sin(math.pi * k / 8)) for k in range(9)], -.1, .6,
                   "cream")
            rr = r - .2
            for k in range(6):
                a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
                slab_y(m, tessera([(cx, z0 + .02), (cx + rr * math.cos(a0), z0 + .02 + rr * math.sin(a0)),
                                   (cx + rr * math.cos(a1), z0 + .02 + rr * math.sin(a1))]), -.15, -.05, MOSAIC[k % 3])
        chimney(x0, .9, chimney_top)

    # The body: the granite ground storey and its stone cornice all round, the banded brick of both blocks, the main cornice
    prism(m, off(V, -.08), base, g + 4.2, "swan-granite")
    prism(m, off(V, -.22), g + 4.2, g + 4.6, "cream")
    prism(m, main, base + .02, z0 - .4, "swan-brick")
    prism(m, wing, base + .04, g + WING, "swan-brick")   # its foot off the main block's: no shared edge
    for a, b in ((5.0, 5.15), (7.85, 8.2), (8.55, 8.65), (10.95, 11.2), (11.45, 11.55)):   # the stone bands
        prism(m, off(V, -.04), g + a, g + b, "cream")
    prism(m, off(main, -.3), z0 - .55, z0, "cream")
    prism(m, off(wing, -.15), g + 12.75, g + 13.05, "cream")                        # the wing's cornice, coping and flat
    prism(m, off(wing, -.06), g + 13.3, g + 13.45, "cream")
    prism(m, off(wing, .3), g + 13.32, g + 13.5, "swan-slate")
    solid(m, [[(x, y, z) for x, y in r] for r, z in ((off(hip, .2), z0 - .1), (off(hip, 1.2), g + FLAT))], "swan-slate")
    # The attics: pedimented stone dormers in the mansard, clear of the gables (Broadway, King Street, over the wing)
    for a, b, xs in ((V[4], V[5], (4.2,)), (V[0], V[1], (-4.8, 3.9)), (p56, p60, (-3.2, 0, 3.2))):
        with wall(m, a, b):
            for x in xs:
                box(m, x - .55, x + .55, .15, 1.7, z0 + .05, z0 + 1.45, "cream")
                slab_y(m, [(x - .65, z0 + 1.45), (x + .65, z0 + 1.45), (x, z0 + 1.95)], .1, 1.7, "cream")
                opening(m, x, .15, z0 + .3, .6, .95, "glass", arch=4, trim="cream")

    # The Broadway front (V4-V5): three bays, the canted bay and roundel in the middle under the central gable and chimney
    with wall(m, V[4], V[5]):
        arcade([(-2.55, 2.0), (.35, 2.2), (3.15, 2.0)], (-4.1, -1.15, 1.8, 4.5))
        storeys(-2.55)
        storeys(3.15)
        x0 = .35
        prism(m, [(x0 - 1.1, .2), (x0 + 1.1, .2), (x0 + .8, -.6), (x0 - .8, -.6)], g + 3.95, g + 4.62, "cream")
        prism(m, [(x0 - 1.45, .25), (x0 + 1.45, .25), (x0 + 1.0, -.7), (x0 - 1.0, -.7)], g + 4.6, g + 10.9, "swan-brick")
        prism(m, [(x0 - 1.5, .2), (x0 + 1.5, .2), (x0 + 1.03, -.74), (x0 - 1.03, -.74)], g + 7.88, g + 8.18, "cream")
        prism(m, [(x0 - 1.6, .15), (x0 + 1.6, .15), (x0 + 1.1, -.85), (x0 - 1.1, -.85)], g + 10.85, g + 11.15, "cream")
        for a, b, w in (((x0 - 1.0, -.7), (x0 + 1.0, -.7), 1.3), ((x0 + 1.0, -.7), (x0 + 1.45, .25), .5),
                        ((x0 - 1.45, .25), (x0 - 1.0, -.7), .5)):
            with wall(m, a, b):
                win(0, g + 5.15, w, 2.3)
                win(0, g + 8.6, w, 1.9)
        disc = lambda r, y0, y1, z, color: solid(m, [[(x0 + r * math.cos(math.tau * k / 12), y, z + r * math.sin(math.tau * k / 12))
                                                      for k in range(12)] for y in (y0, y1)], color)
        disc(.75, .05, -.12, g + 12.6, "cream")            # the stone roundel on the third floor
        disc(.55, -.05, -.17, g + 12.6, "white")
        gable(x0, top)

    # The front toward King Street (V0-V1): four unequal ground bays, three bays above, a second mosaic gable
    with wall(m, V[0], V[1]):
        arcade([(-4.4, 1.7), (-1.7, 2.2), (1.1, 2.2), (3.8, 1.7)], (-5.55, -3.17, -.3, 2.57, 5.0))
        for x in (-3.6, -.4, 2.8):
            storeys(x)
        gable(-.4, top - 1.0)

    # The chamfered corner: the door under the oriel
    with wall(m, V[2], V[3]):
        opening(m, 0, -.08, g + .1, 1.1, 2.9, "black", arch=6, trim="cream")

    # The turn into Beadon Road (V5-p56): one bay and a steep gable with a mosaic triangle
    with wall(m, V[5], p56):
        arcade([(0, 2.0)], (-1.55, 1.55))
        win(0, g + 5.15, 1.2, 2.3)
        win(0, g + 8.7, 1.0, 1.8)
        win(0, g + 11.55, .9, 1.6)
        slab_y(m, [(-1.5, z0 - .15), (1.5, z0 - .15), (1.5, z0 + .9), (0, z0 + 2.6), (-1.5, z0 + .9)], -.12, .7, "cream")
        tri = [(-1.0, z0 + .95), (1.0, z0 + .95), (0, z0 + 2.15)]
        mid = (0, z0 + 1.35)
        for k in range(3):
            slab_y(m, tessera([tri[k], tri[(k + 1) % 3], mid]), -.17, -.07, MOSAIC[k])
        win(0, z0 + .12, .6, .6, arch=0, y=-.12)
        chimney(0, 1.0, z0 + 3.9, 1.0)

    # The Beadon Road wing (p56-V6): granite arcade with a stone doorway, five bays of sashes, a small shaped gable
    with wall(m, p56, V[6]):
        arcade([(-5.7, 1.8), (-2.9, 1.8), (3.6, 1.8), (6.2, 1.4)], (-7.1, -4.3, -1.5, 2.3, 5.0))
        opening(m, .6, -.08, g + .1, 1.5, 3.3, "black", arch=6, trim="cream")
        for x in (-6.2, -3.7, -1.2, 1.3, 3.8, 6.2):
            win(x, g + 5.15, 1.1, 2.0)
            win(x, g + 8.6, 1.0, 1.8, arch=0)
            win(x, g + 11.2, .9, 1.4, arch=0)
        slab_y(m, [(.6 - 1.0, g + 12.9), (1.6, g + 12.9), (1.6, g + 13.6)]
               + [(.6 + math.cos(math.pi * k / 6), g + 13.6 + math.sin(math.pi * k / 6)) for k in range(1, 6)]
               + [(-.4, g + 13.6)], -.12, .5, "cream")
        win(.6, g + 13.1, .6, .9, arch=4, y=-.12)
        box(m, -6.0, -5.0, 2.0, 2.8, g + 12.0, g + 16.3, "swan-brick")
        box(m, -6.12, -4.88, 1.88, 2.92, g + 16.3, g + 16.5, "cream")

    # The oriel on the angle: three storeys of windows on five facets, corbelled out over the door, under a lead dome and finial
    n = []
    for a, b in ((V[0], V[1]), (V[4], V[5])):
        d = math.dist(a, b)
        n.append(((b[1] - a[1]) / d, -(b[0] - a[0]) / d))
    dx, dy = n[0][0] + n[1][0], n[0][1] + n[1][1]
    ang = math.atan2(dy, dx)
    mid23 = ((V[2][0] + V[3][0]) / 2, (V[2][1] + V[3][1]) / 2)
    c = (mid23[0] - .6 * math.cos(ang), mid23[1] - .6 * math.sin(ang))
    ap = 1.5
    oct_ = lambda levels, color: solid(m, [octagon(c, ang, a, z) for z, a in levels], color)
    oct_([(g + 3.65, ap * .3), (g + 4.2, ap * .75), (g + 4.75, ap * 1.04)], "cream")
    oct_([(g + 4.72, ap), (z0 - .45, ap)], "swan-brick")
    for a, b in ((4.7, 4.95), (7.88, 8.23), (10.98, 11.23)):
        oct_([(g + a, ap + .05), (g + b, ap + .05)], "cream")
    oct_([(z0 - .58, ap + .12), (z0 + .03, ap + .12)], "cream")
    oct_([(z0 - .05, ap - .05), (z0 + .7, ap - .05)], "swan-brick")
    oct_([(z0 + .65, ap + .05), (z0 + 1.2, ap), (z0 + 1.9, ap * .72), (z0 + 2.4, ap * .4), (z0 + 2.75, .12)], "lead")
    lathe(m, c[0], c[1], [(z0 + 2.7, .08), (z0 + 3.5, .04)], "lead", 6)
    ring = octagon(c, ang, ap, 0)
    for j in (-2, -1, 0, 1, 2):
        with wall(m, ring[(j - 1) % 8][:2], ring[j % 8][:2]):
            win(0, g + 5.2, .7, 2.0)
            win(0, g + 8.65, .7, 1.75)
            win(0, g + 11.6, .65, 1.6)
    return m
