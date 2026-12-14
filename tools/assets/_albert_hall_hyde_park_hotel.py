"""The Hyde Park Hotel building, 66 Knightsbridge (OSM way 130376173, no list entry found in the NHLE data for this area).

Built 1888-91 as Hyde Park Court, a block of residential chambers by Archer and Green (Survey of London, vol. 45; Geograph
4769149's caption), bought in 1898 and a hotel from 1902. Geograph 6381040's caption calls it Grade II, but neither the NHLE data
here (tools/worldbuild/data/raw/nhle) nor a Historic England search gave a list entry, so none is cited. Red brick with heavy
buff stone dressings: a stone ground storey, six storeys of tall stone window bays between red brick piers, a cornice carrying a
continuous iron balcony, an attic storey and a slate mansard with stone dormers and tall red stacks, all broken by towers and
pavilions. Two fronts are built:

- Knightsbridge (south, about 4 m back from the OSM edge, where the area and its hedged planters are): a west pavilion rising to a
  gable and a spired pyramid roof; two octagonal bay towers with slate spires either side of a stone-faced centre of two tiers of
  three arches, a shaped stone gable over it and, behind, the steep pyramid roof with the copper-domed lantern (the building's top);
  a columned porch before the centre's ground storey; the east pavilion under a steep pyramid roof; a stone balustrade along the
  first floor.
- Hyde Park (north, which the survey's bearing points at, so it faces the rider on South Carriage Drive): a white stone loggia of
  arched windows across the ground storey with a columned entrance in its middle, a stone-faced centre with arches (the mansard
  and its dormers run over it: no peak there in the DSM), two projecting gabled bays, iron balconies on the wings.

The side walls (toward One Hyde Park to the west and over the lower east range) are brick with stone bands and plain windows; the
lower east range is a blank party wall against its eastern neighbour; the light wells inside the block are left out (not seen
from a road). No lettering (the hotel's operator's name is a brand).

Proportions from look-only Geograph photographs (CC BY-SA 2.0), never traced or measured: 4769149 "66 Knightsbridge" (Stephen
Richards: the Knightsbridge front from the west), 6381040 "Large building overlooking Hyde Park" (Robin Webster: the park front),
2650912 "Knightsbridge" (Trevor Harris) and 5701621 (N Chadwick: from the east); and Wikimedia Commons photographs of the towers,
the centre's gable and the lantern (their file names carry the operator's name, so they are listed in the wave's report, not here).

Heights from the EA 1 m LiDAR (albert_hall_survey.json and the DSM over the plan): Knightsbridge pavement 10.0-10.1 m OD, the park
ground 12.2; the cornice at 38.2, the mansard's flat top at 46.9 (the survey's eaves, the DSM's broad flat), stacks to 50.5, the
pavilion and gable peaks at the DSM's 51.5-52.4, the Knightsbridge centre's shaped gable to 48.5 (its finial to 49.4, the DSM's
49.3), the towers' spires to 54.5, the lantern's dome over the centre's pyramid at the
DSM's 59.2 (x 1.5, y -8), its finial at the survey's top 59.71. The DSM's front edges stand 3.6 m behind OSM's Knightsbridge edge
and 2.4 m behind its park edge, where the park loggia (DSM 19-20 m) fills the strip; the east strip of the outline is the lower
east range (DSM 17.7, 25.2 and 30 m). ground_min 7.15 is the sunken area along Knightsbridge: the base goes down to it.
"""
import math

NAME = "hyde-park-hotel"
INSCRIPTIONS = []   # no lettering: the operator's name is a brand
PALETTE = {
    "hph-brick": "cd6a42", "hph-stone": "ddd0b8", "hph-stone-lit": "ebe2cf", "hph-stone-shade": "c2b39a",
    "hph-slate": "857b7e", "hph-iron": "22201f", "hph-glass": "39444e", "hph-copper": "86ad9c", "hph-hedge": "3f5f22",
    "hph-paving": "cdbfa8", "hph-door": "4a2f25", "hph-recess": "9b8b78",
}
BRICK, STONE, STONE_L, STONE_S = "hph-brick", "hph-stone", "hph-stone-lit", "hph-stone-shade"
SLATE, IRON, GLASS, COPPER = "hph-slate", "hph-iron", "hph-glass", "hph-copper"

SET_S, SET_E, SET_N, SET_W = 3.6, 2.0, 2.4, 1.0  # each wall behind its OSM edge (the DSM's edges; the west one keeps the cornice
                                                 # off the neighbouring footprint)
KB, PARK = 10.1, 12.2      # the Knightsbridge pavement and the park ground (DTM)
S1, FL = 18.4, 3.3         # the first floor over the stone ground storey; the brick storeys
STOREYS = [S1 + FL * i for i in range(6)]
CORNICE = S1 + 6 * FL      # 38.2
ATTIC = 42.4               # the attic storey's top, the mansard's foot
FLAT = 46.9                # the mansard's flat top (the survey's eaves)
LANTERN = (1.0, -8.5)      # the DSM's peak over the centre's pyramid
PAV, GABLE = 45.6, 48.5    # the Knightsbridge centre's stone pavilion over the cornice (the DSM's 45.6-45.9 just behind its
                           # front) and its shaped gable: the DSM's 49.2-49.3 over the gable's middle (48.6 a metre out) is
                           # its apex with the finial, which tops 49.4
INSET = 2.6                # the mansard's slope in plan


def shift(a, b, d):
    """The line a-b moved d to its left (into a counter-clockwise outline)."""
    n = math.dist(a, b)
    nx, ny = -(b[1] - a[1]) / n, (b[0] - a[0]) / n
    return (a[0] + nx * d, a[1] + ny * d), (b[0] + nx * d, b[1] + ny * d)


def meet(l1, l2):
    (x1, y1), (x2, y2) = l1
    (x3, y3), (x4, y4) = l2
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / ((x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4))
    return x1 + t * (x2 - x1), y1 + t * (y2 - y1)


def at_y(line, y):
    (x1, y1), (x2, y2) = line
    return x1 + (x2 - x1) * (y - y1) / (y2 - y1), y


def offset(pts, d):
    """A counter-clockwise polygon moved d out (negative: in), mitred."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        ns = []
        for (x1, y1), (x2, y2) in ((a, p), (p, b)):
            n = math.hypot(x2 - x1, y2 - y1)
            ns.append(((y2 - y1) / n, -(x2 - x1) / n))
        nx, ny = ns[0][0] + ns[1][0], ns[0][1] + ns[1][1]
        k = nx * ns[0][0] + ny * ns[0][1]
        out.append((p[0] + nx * d / k, p[1] + ny * d / k))
    return out


def build(p):
    from city_landmarks import box, lathe, obox, prism, rod, solid
    from civic import opening, wall
    from urban import KitMesh

    m = KitMesh()
    v = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .3
    count = iter(range(1000))

    def lo():
        """A foot below the lowest ground, staggered so no two bottoms share a plane."""
        return base + .011 * next(count)

    S, E, N, W = shift(v[9], v[0], SET_S), shift(v[6], v[7], SET_E), shift(v[7], v[8], SET_N), shift(v[8], v[9], SET_W)
    SW, SE, NE, NW = meet(S, W), meet(S, E), meet(E, N), meet(N, W)
    main = [SW, SE, NE, NW]

    # ---- local helpers, in a wall's frame (x along it, d out of the building) --------------------------------------------------
    def fb(x0, x1, d0, d1, z0, z1, c, sheen=False):
        box(m, x0, x1, -d1, -d0, z0, z1, c, sheen)

    def pq(x0, x1, d0, d1, z0, z1, c):
        """A plaque against a wall (d0 inside it): a box without its back face, ten triangles."""
        yf, yb = -d1, -d0
        m.add([(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1), (x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)],
              [(0, 1, 2, 3), (3, 2, 6, 7), (4, 5, 1, 0), (1, 5, 6, 2), (4, 0, 3, 7)], c)

    def section(pts, d0, d1, c):
        """An (x, z) section run out from d0 to d1."""
        solid(m, [[(x, -d, z) for x, z in pts] for d in (d0, d1)], c)

    def square(x, d, h, z):
        return [(x - h, -(d - h), z), (x + h, -(d - h), z), (x + h, -(d + h), z), (x - h, -(d + h), z)]

    def pyramid(x, d, h0, z0, z1, h1=.12, finial=1.0):
        solid(m, [square(x, d, h0 + .25, z0), square(x, d, h0 + .25, z0 + .3), square(x, d, h1, z1)], SLATE)
        rod(m, (x, -d, z1 - .2), (x, -d, z1 + finial), .07, IRON)

    def window(x, d, z, w=1.5, h=2.4, arch=0, trim=STONE, cheap=False):
        if cheap:   # a plain light proud of the wall, where a framed one costs more than it shows (side walls, towers, dormers)
            pq(x - w / 2, x + w / 2, d - .05, d + .06, z, z + h, GLASS)
        else:
            opening(m, x, -d, z, w, h, GLASS, arch=arch, trim=trim)

    def dormer(x, d=-.3):
        pq(x - .85, x + .85, d - 2.2, d, ATTIC - .1, ATTIC + 2.75, STONE)
        section([(x - 1.05, ATTIC + 2.7), (x + 1.05, ATTIC + 2.7), (x, ATTIC + 3.55)], d - 2.2, d + .12, STONE_L)
        window(x, d, ATTIC + .55, 1.0, 1.75, cheap=True)

    def bands(x0, x1, d, zs):
        """Stone sill bands, past the run's ends so no end shares a plane with a neighbour's side."""
        for z0 in zs:
            pq(x0 - .04, x1 + .04, d - .05, d + .1, z0 + .55, z0 + .72, STONE)

    def dress(x0, x1, nb, d=0.0, ground=False, storeys=STOREYS, attic=True, dormers=True, chequer=True, balconies=(),
              cheap=False):
        """A run of nb window bays, attic windows, dormers, iron balconies. On the fronts (chequer) the stone runs up and down:
        a tall stone panel behind each bay's windows from the first floor to the cornice, and solid red brick piers between,
        with a thin stone string at each floor (a course across the whole run behind the panels, as both photographs show;
        a stone course every other 0.6 m read as horizontal stripes again). On the side walls, stone sill bands and plain
        lights."""
        pitch = (x1 - x0) / nb
        xs = [x0 + pitch * (i + .5) for i in range(nb)]
        wd = d
        if chequer:
            wd = d + .03                # the windows' glass and trim proud of the panels
            hw = min(1.2, pitch / 2 - .2)
            for x in xs:
                pq(x - hw, x + hw, d - .05, d + .06, storeys[0], CORNICE - .46, STONE)
            for z0 in storeys:
                pq(x0 - .04, x1 + .04, d - .05, d + .04, z0 + .25, z0 + .6, STONE)
        else:
            bands(x0, x1, d, storeys)
        for j, z0 in enumerate(storeys):
            for x in xs:
                window(x, wd, z0 + .75, cheap=cheap)
                if j in balconies:
                    fb(x - 1.1, x + 1.1, d - .05, d + .8, z0 - .05, z0 + .12, STONE)
                    fb(x - 1.05, x + 1.05, d + .7, d + .76, z0 + .12, z0 + 1.05, IRON)
        if attic:
            for x in xs:
                window(x, d, CORNICE + .95, 1.2, 1.9, cheap=True)
                if dormers:
                    dormer(x)
        if ground:
            g = ground
            for x in xs:
                window(x, d + .08, g + .9, 1.9, 4.6, trim=STONE_L)
            for i in range(nb + 1):
                xp = x0 + pitch * i
                pq(max(x0 + .05, xp - .35), min(x1 - .05, xp + .35), d - .03, d + .32, g - .2, S1 - 1.1, STONE_L)
            pq(x0, x1, d - .03, d + .48, S1 - 1.1, S1 - .1, STONE)
            balcony(x0, x1, d)

    def balcony(x0, x1, d):
        pq(x0 + .02, x1 - .02, d - .06, d + 1.0, S1 - .15, S1 + .05, STONE)
        fb(x0 + .03, x1 - .03, d + .76, d + 1.0, S1 + .05, S1 + .25, STONE_L)
        fb(x0 + .08, x1 - .08, d + .8, d + .95, S1 + .25, S1 + .85, STONE_S)
        fb(x0 + .04, x1 - .04, d + .74, d + 1.02, S1 + .85, S1 + 1.0, STONE_L)

    def centre(x0, x1, d, gable_top=None):
        """The stone-faced centre: three bays, two storeys of windows, then two tiers of arches; a stone pavilion over the cornice
        with a shaped gable."""
        pitch = (x1 - x0) / 3
        xs = [x0 + pitch * (i + .5) for i in range(3)]
        fb(x0, x1, -.3, d, S1 - 1.0, CORNICE - .45, STONE)
        bands(x0 - .1, x1 + .1, d, STOREYS[:2])
        for z0 in STOREYS[:2]:
            for x in xs:
                window(x, d, z0 + .75, 1.6)
        for z0 in (STOREYS[2], STOREYS[4]):
            pq(x0 - .1, x1 + .1, d - .05, d + .12, z0 - .05, z0 + .25, STONE_L)
            for x in xs:
                opening(m, x, -d, z0 + .3, pitch - .9, 2 * FL - .8, "hph-recess", arch=5, trim=STONE_L, reveal=.32)
                pq(x - .8, x + .8, d + .02, d + .12, z0 + .9, z0 + 2.8, GLASS)
                pq(x - .7, x + .7, d + .02, d + .12, z0 + FL + .7, z0 + FL + 2.2, GLASS)
                fb(x - (pitch - 1.0) / 2, x + (pitch - 1.0) / 2, d + .05, d + .3, z0 + FL - .1, z0 + FL + .75, STONE_L)
            for i in range(1, 3):
                xp = x0 + pitch * i
                for k in range(2):
                    pq(xp - .26, xp + .26, d - .05, d + .07, z0 + 1.0 + k * 2.6, z0 + 1.55 + k * 2.6, BRICK)
        if gable_top is None:   # the park front's centre: the mansard and its dormers run over it (no peak in the DSM)
            for x in xs:
                window(x, 0, CORNICE + .95, 1.2, 1.9, cheap=True)
                dormer(x)
            return
        # the pavilion over the cornice: two storeys of windows, the shaped gable
        fb(x0 - .2, x1 + .2, -6.0, d + .05, CORNICE - .4, PAV, STONE)
        for z in (CORNICE + .95, ATTIC + .5):
            for x in xs:
                window(x, d + .05, z, 1.3, 2.0, trim=STONE_L)
        c, hw, z = (x0 + x1) / 2, (x1 - x0) / 2 + .2, PAV - .05
        top = gable_top
        f = lambda k: z + (top - z) * k     # the shaped gable's levels, as fractions of its height
        shape = [(-hw, z), (hw, z), (hw, f(.25)), (hw - 1.0, f(.31)), (hw - 1.5, f(.49)), (hw - 1.5, f(.54)),
                 (hw - 2.6, f(.57)), (hw - 3.0, f(.75)), (1.2, f(.91)), (0, top), (-1.2, f(.91)), (-hw + 3.0, f(.75)),
                 (-hw + 2.6, f(.57)), (-hw + 1.5, f(.54)), (-hw + 1.5, f(.49)), (-hw + 1.0, f(.31)), (-hw, f(.25))]
        section([(c + x, zz) for x, zz in shape], -1.5, d + .12, STONE_L)
        window(c, d + .12, z + .15, 1.0, 1.15, arch=3, trim=STONE)
        rod(m, (c, -(d - .6), top - .3), (c, -(d - .6), top + .9), .08, IRON)

    def tower(cx, d, top):
        """An octagonal bay tower, a flat square to the front, centred d out of the wall at x; a slate spire."""
        r = 3.4
        rot = math.pi / 8 - math.pi / 2
        ring = lambda rr, z: [(cx + rr * math.cos(rot + k * math.tau / 8), -d + rr * math.sin(rot + k * math.tau / 8), z)
                              for k in range(8)]
        solid(m, [ring(r + .08, lo()), ring(r + .08, S1 - .95)], STONE)
        solid(m, [ring(r, lo()), ring(r, CORNICE + 7.0)], BRICK)
        for z0 in STOREYS + [CORNICE + .45]:
            solid(m, [ring(r + .1, z0 + .565), ring(r + .1, z0 + .735)], STONE)
        solid(m, [ring(r + .3, S1 - 1.08), ring(r + .3, S1 - .08)], STONE)
        solid(m, [ring(r + .45, CORNICE - .48), ring(r + .8, CORNICE + .03), ring(r + .8, CORNICE + .43)], STONE)
        solid(m, [ring(r + .35, CORNICE + 6.85), ring(r + .55, CORNICE + 7.3)], STONE)
        solid(m, [ring(r + .3, CORNICE + 7.28), ring(r + .3, CORNICE + 7.6), ring(.12, top - 1.2)], SLATE)
        rod(m, (cx, d * -1, top - 1.5), (cx, -d, top), .07, IRON)
        pts = ring(r, 0)
        for k in (6, 7, 0):          # the three faces toward the street: windows on every storey
            a, b = pts[k][:2], pts[(k + 1) % 8][:2]
            start = len(m.verts)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            for j, z0 in enumerate(STOREYS + [CORNICE + .25]):
                pq(-.6, .6, -.05, .06, z0 + .75, z0 + 2.9, GLASS)
                for xq, s in ((-1.3, 1),) + (((1.3, -1),) if k == 0 else ()):   # quoins on the angles, long and short in turn
                    a = .55 if (j + k) % 2 else .3
                    pq(min(xq - s * .04, xq + s * a), max(xq - s * .04, xq + s * a), -.04, .07, z0 + .95, z0 + 2.45, STONE)
            opening(m, 0, 0, CORNICE + 3.9, 1.0, 2.0, GLASS, arch=3, trim=STONE)
            m.verts[start:] = [(mid[0] + x * math.cos(ang) - y * math.sin(ang), mid[1] + x * math.sin(ang) + y * math.cos(ang), z)
                               for x, y, z in m.verts[start:]]

    def lantern(x, d, z0):
        """The centre's lantern on its pyramid: an open octagonal drum on posts, a copper dome, a finial (the building's top)."""
        lathe(m, x, -d, [(z0 - .3, 1.25), (z0 + .2, 1.25)], STONE, 8)
        lathe(m, x, -d, [(z0 + .1, .8), (z0 + 2.9, .8)], IRON, 8)
        for k in range(8):
            a = k * math.tau / 8
            px, py = x + math.cos(a), -d + math.sin(a)
            rod(m, (px, py, z0 + .15), (px, py, z0 + 2.95), .09, STONE_L)
        lathe(m, x, -d, [(z0 + 2.85, 1.3), (z0 + 3.15, 1.3), (z0 + 3.6, 1.08), (z0 + 4.05, .7), (z0 + 4.3, .25)], COPPER, 8)
        rod(m, (x, -d, z0 + 4.2), (x, -d, p["top"] + .05), .06, COPPER)

    # ---- the block: forecourt slab over the whole outline, the walls, the stone ground storey, cornice, attic, mansard ----------
    prism(m, offset(v, -.03), lo(), KB, "hph-paving")
    prism(m, main, lo(), ATTIC, BRICK)
    prism(m, offset(main, .08), lo(), S1 - 1.0, STONE)
    prism(m, offset(main, .45), CORNICE - .5, CORNICE, STONE_S)
    prism(m, offset(main, .8), CORNICE, CORNICE + .4, STONE)
    solid(m, [[(*q, z) for q in r] for z, r in ((ATTIC - .3, offset(main, .12)), (ATTIC, offset(main, .12)),
                                                 (FLAT, offset(main, -INSET)))], SLATE)
    for (cx, cy) in ((-1.0, 1.0), (-1.0, 7.0), (-12.5, -11.5), (14.0, -9.5), (-19.0, 9.5), (17.5, 10.0), (-26.0, -3.0), (22.5, 3.0)):
        ang = math.atan2(SE[1] - SW[1], SE[0] - SW[0])
        obox(m, cx, cy, .6, 1.3, ATTIC - .5, 50.3, ang, BRICK)
        obox(m, cx, cy, .72, 1.42, 50.25, 50.6, ang, STONE)

    # ---- Knightsbridge (south) ------------------------------------------------------------------------------------------------
    with wall(m, SW, SE) as w:
        U = lambda u: u - w / 2
        t = ((SE[0] - SW[0]) / w, (SE[1] - SW[1]) / w)
        along = lambda q: (q[0] - SW[0]) * t[0] + (q[1] - SW[1]) * t[1] - w / 2
        across = lambda q: (q[0] - SW[0]) * t[1] - (q[1] - SW[1]) * t[0]     # out of the wall
        P = lambda x, d: (SW[0] + t[0] * (x + w / 2) + t[1] * d, SW[1] + t[1] * (x + w / 2) - t[0] * d)   # back to the plan
        tw, te = U(18.2), U(36.0)                       # the towers (DSM peaks at x -7.5 and x 10.5)
        p0, p1 = along(v[12]), along(v[13])             # the porch: OSM's projecting front
        # the west pavilion, proud, to a gable and a spired pyramid
        x0, x1 = -w / 2 - .15, U(8.4)
        fb(x0, x1, -9.5, .47, lo(), FLAT - .5, BRICK)
        fb(x0 - .06, x1 + .08, -9.42, .53, lo(), S1 - .98, STONE)
        pav_w = P(x0, -9.5), P(x0, .47)                 # its outer side, dressed below
        dress(x0 + .15, x1, 2, .47, ground=KB, attic=True, dormers=False)
        fb(x0 - .1, x1 + .1, .2, .9, CORNICE - .45, CORNICE + .35, STONE)
        fb(x0, x1, .82, .88, CORNICE + .35, CORNICE + 1.3, IRON)
        for x in ((x0 + x1) / 2 - 1.8, (x0 + x1) / 2 + 1.8):
            window(x, .47, ATTIC + .6, 1.2, 2.0)
        cx = (x0 + x1) / 2
        section([(x0 + .3, FLAT - .55), (x1 - .3, FLAT - .55), (x1 - .3, FLAT + .3), (x1 - 1.3, FLAT + .6), (x1 - 1.3, FLAT + 1.6),
                 (cx + .6, 50.6), (cx - .6, 50.6), (x0 + 1.3, FLAT + 1.6), (x0 + 1.3, FLAT + .6), (x0 + .3, FLAT + .3)],
                -.5, .58, STONE_L)
        window(cx, .58, FLAT + .2, 1.1, 1.8, arch=3, trim=STONE)
        pyramid(cx, -4.6, 3.9, FLAT - .55, 51.4)
        # the wings either side of the towers
        dress(U(8.4), tw - 3.05, 2, ground=KB, balconies=(1,))
        dress(te + 3.05, U(47.6), 3, ground=KB, balconies=(1,))
        # the east pavilion under its steep pyramid roof
        x0, x1 = U(47.6), w / 2 + .15
        fb(x0, x1, -9.8, .47, lo(), ATTIC + .1, BRICK)
        fb(x0 - .08, x1 + .06, -9.72, .53, lo(), S1 - .97, STONE)
        pav_e = P(x1, .47), P(x1, -9.8)
        dress(x0, x1 - .15, 3, .47, ground=KB, dormers=False)
        fb(x0 - .1, x1 + .1, .2, .9, CORNICE - .45, CORNICE + .35, STONE)
        fb(x0, x1, .82, .88, CORNICE + .35, CORNICE + 1.3, IRON)
        cx = (x0 + x1) / 2
        pyramid(cx, -4.6, (x1 - x0) / 2, ATTIC + .05, 52.3)
        dormer(cx, .2)
        # the centre between the towers, the lantern pyramid behind its gable
        cx = (tw + te) / 2
        centre(tw + 2.6, te - 2.6, .3, GABLE)
        lx, ld = along(LANTERN), across(LANTERN)
        solid(m, [square(lx, ld, 4.6, FLAT - 1.0), square(lx, ld, .95, 55.2)], SLATE)
        lantern(lx, ld, 55.2)
        for x in (tw, te):
            tower(x, -1.0, 54.5)
        # the porch: columns, entablature and balustrade before the centre's ground storey, the arched door, steps
        pc = (p0 + p1) / 2
        fb(p0, p1, 0, 2.9, KB - .3, KB + .6, STONE)
        for x in (p0 + .6, pc - 1.9, pc + 1.9, p1 - .6):
            lathe(m, x, -2.45, [(KB + .55, .5), (KB + 1.0, .5), (KB + 1.05, .36), (S1 - 1.8, .32), (S1 - 1.2, .55)], STONE_L, 8)
        fb(p0 - .1, p1 + .1, -.2, 3.05, S1 - 1.25, S1 - .02, STONE)
        fb(p0 - .05, p1 + .05, 2.72, 3.0, S1 - .02, S1 + .95, STONE_L)
        for x in (p0 - .02, p1 - .33):
            fb(x, x + .35, 1.0, 2.75, S1 - .05, S1 + .9, STONE_L)
        opening(m, pc, 0, KB + .6, 3.0, 5.4, "hph-door", arch=5, trim=STONE_L, reveal=.25)
        for x in (p0 + .1, p1 - 2.4):
            window(x + 1.15, .1, KB + 1.4, 1.5, 3.6)
        for k in range(3):
            fb(p0 + .3 + k * .2, p1 - .3 - k * .2, 2.85 - .03 * k, 3.4 + .4 * (2 - k), KB - .2 - .01 * k, KB + .2 * (3 - k), STONE)
        # the ground storey and balcony between the towers, either side of the porch
        for a, b in ((tw + 2.6, p0), (p1, te - 2.6)):
            if b - a > .5:
                fb(a + .05, b, 0, .48, S1 - 1.1, S1 - .1, STONE)
                balcony(a, b, 0)
        fb(U(8.4), U(47.6), .62, .7, CORNICE + .4, CORNICE + 1.3, IRON)
        # the hedged planters along the area's edge
        for a, b in ((-w / 2 + .6, p0 - 1.0), (p1 + 1.0, along(v[0]) - .5)):
            fb(a, b, 2.45, 3.4, KB - .2, KB + .55, STONE)
            fb(a + .1, b - .1, 2.55, 3.3, KB + .55, KB + 1.45, "hph-hedge")

    # ---- Hyde Park (north): the loggia with its columned entrance, the centre, the gabled bays, balconied wings -----------------
    lN = shift(v[7], v[8], SET_N - .3)
    lE, lW = shift(v[6], v[7], SET_E - .02), shift(v[8], v[9], SET_W - .02)
    oN = (v[7], v[8])
    prism(m, [meet(lN, lW), meet(lE, lN), meet(lE, oN), meet(oN, lW)], lo(), 19.4, STONE_L)
    with wall(m, NE, NW) as w:
        U = lambda u: u - w / 2
        do = SET_N                                       # the loggia's front
        bays = ((U(11.7), 1.4), (U(44.2), 1.0))         # the two gabled bays (DSM peaks at x 14.5 and -18)
        c0, c1 = U(19.4), U(29.0)                        # the centre (x -3 to 7)
        # the loggia: arched windows, cornice and balustrade; the columned entrance in its middle
        n = 13
        pitch = (w - 1.0) / n
        mid = (c0 + c1) / 2
        for i in range(n):
            x = -w / 2 + .5 + pitch * (i + .5)
            if abs(x - mid) > 3.2:
                window(x, do, PARK + .7, 2.3, 4.8, arch=5, trim=STONE)
        fb(-w / 2 + .1, w / 2 - .1, do - .4, do + .22, 18.55, 19.45, STONE)
        fb(-w / 2 + .1, w / 2 - .1, do - .1, do + .12, 19.45, 20.35, STONE_L)
        fb(mid - 3.4, mid + 3.4, do + .2, do + 1.3, PARK - .4, PARK + .25, STONE)
        for x in (mid - 3.0, mid - 1.4, mid + 1.4, mid + 3.0):
            lathe(m, x, -(do + .75), [(PARK + .2, .45), (PARK + .6, .45), (PARK + .65, .33), (18.0, .28), (18.55, .5)], STONE_L, 8)
        fb(mid - 3.6, mid + 3.6, do - .1, do + 1.35, 18.5, 19.5, STONE)
        fb(mid - 3.55, mid + 3.55, do + 1.0, do + 1.32, 19.5, 20.5, STONE_L)
        opening(m, mid, -do, PARK + .25, 2.6, 4.9, "hph-door", arch=5, trim=STONE_L, reveal=.2)
        for k in range(3):
            fb(mid - 3.2 + k * .2, mid + 3.2 - k * .2, do + 1.25 - .03 * k, do + 1.75 + .4 * (2 - k), PARK - .5 - .01 * k,
               PARK - .45 + .2 * (3 - k), STONE)
        # the wings, the gabled bays, the centre
        runs = ((-w / 2, bays[0][0] - 2.0, 3), (bays[0][0] + 2.0, c0, 2), (c1, bays[1][0] - 2.0, 4), (bays[1][0] + 2.0, w / 2, 3))
        for a, b, nb in runs:
            dress(a, b, nb, balconies=(1,) if nb < 4 else (1, 4))
        for x, pr in bays:
            fb(x - 2.0, x + 2.0, -.5, pr, lo(), ATTIC + .1, BRICK)
            dress(x - 2.0, x + 2.0, 1, pr, attic=False)
            fb(x - 2.15, x + 2.15, pr - .3, pr + .35, CORNICE - .45, CORNICE + .35, STONE)
            window(x, pr, CORNICE + .95, 1.3, 1.9)
            section([(x - 2.35, ATTIC), (x + 2.35, ATTIC), (x, 51.3)], -4.0, pr - .1, SLATE)
            section([(x - 2.1, ATTIC + .05), (x + 2.1, ATTIC + .05), (x + 2.1, ATTIC + .5), (x, 50.95), (x - 2.1, ATTIC + .5)],
                    pr - .35, pr + .05, BRICK)
            section([(x - 2.2, ATTIC + .45), (x, 51.0), (x + 2.2, ATTIC + .45), (x + 1.95, ATTIC + .45), (x, 50.7),
                     (x - 1.95, ATTIC + .45)], pr - .3, pr + .14, STONE_L)
            window(x, pr + .05, ATTIC + 1.1, 1.2, 2.2, arch=3)
            rod(m, (x, -(pr - .2), 50.8), (x, -(pr - .2), 52.0), .07, IRON)
        centre(c0, c1, .3)
        fb(-w / 2, w / 2, .62, .7, CORNICE + .4, CORNICE + 1.3, IRON)

    # ---- the pavilions' outer sides, the side walls and the lower east range ---------------------------------------------------
    with wall(m, *pav_w) as w:      # the west pavilion's side, toward One Hyde Park: windows on every storey, the stone ground
        dress(-w / 2 + .6, w / 2 - .3, 2, ground=KB, chequer=False, attic=True, dormers=False, cheap=True)
    with wall(m, *pav_e) as w:      # the east one's, over the east range and only its front part, where it stands proud of the
        dress(-w / 2 + .3, -w / 2 + 5.4, 1, storeys=[z for z in STOREYS if z > 30], chequer=False, attic=False, cheap=True)
    with wall(m, NW, SW) as w:      # (the side wall leans out behind it)
        dress(-w / 2 + .3, math.dist(NW, meet(W, shift(SW, SE, 9.5))) - w / 2 - .1, 4, chequer=False, attic=False, cheap=True)
    with wall(m, SE, NE) as w:
        dress(-w / 2 + 5.8, w / 2 - .3, 3, chequer=False, attic=False, cheap=True)
        fb(-w / 2, w / 2, .62, .7, CORNICE + .4, CORNICE + 1.3, IRON)
    E2, O = shift(v[6], v[7], SET_E + .3), shift(v[6], v[7], .25)   # the coping stays off the neighbour (a shared wall)
    for y0, y1, z in ((v[6][1] + .2, -1.0, 30.0), (-1.0, 9.0, 25.2), (9.0, None, 17.7)):
        hi = [meet(O, shift(v[7], v[8], .1)), meet(E2, shift(v[7], v[8], .1))] if y1 is None else [at_y(O, y1), at_y(E2, y1)]
        ring = [at_y(E2, y0), at_y(O, y0)] + hi
        prism(m, offset(ring, -.01), lo(), z, BRICK)
        prism(m, offset(ring, .05), z - .1, z + .35, STONE)
    return m
