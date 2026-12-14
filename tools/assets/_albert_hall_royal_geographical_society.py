"""The Royal Geographical Society, Lowther Lodge, 1 Kensington Gore at Exhibition Road (Grade II*, Historic England list entry
1217774; OSM osm-23734116).

The list entry: Lowther Lodge, 1873-5 by Richard Norman Shaw for William and Alice Lowther, an early and influential Queen Anne
house in red brick with gauged and rubbed brick dressings, gabled and hipped plain-tile roofs and tall fluted brick stacks; a
complex front of two storeys and attic, three main bays to the centre (two pedimented bays breaking through the coved cornice)
flanked by hipped wings, the wing to the right (west) with a semicircular arched doorway and a first-floor balcony, the wing to
the left dominated by tall stacks breaking through the coved cornice; cross windows with leaded lights under segmental arches.
The extension of 1928-30 by G. L. Kennedy and F. B. Nightingale for the Society: one-storey main elevations with the statues of
Shackleton (C. Sargeant Jagger, c.1932) and Livingstone (T. B. Huxley-Jones, c.1953) in classical stone niches.

What the model is, from Kensington Gore (the route) eastward: the forecourt's dwarf wall, railings and brick piers with stone balls
(outside the OSM outline, on the street line, as the photographs show them); the west wing with its Dutch-gabled bay, white
balcony over the arched doorway and round window; the recessed centre with its two pedimented bays; the east wing's tall
stacks and its street gable with the blind-arcaded bay; the boundary wall with its stone coping between the house and the 1928-30
wing; the wing itself, dark red brick under a stone cornice and a pale hipped metal roof, its corner cut by a canted face with
three windows under a stone hood, the two niches either side of that corner with simple bronze figures (Livingstone toward
Kensington Gore, Shackleton toward Exhibition Road; the figures are blocky stand-ins, not sculpture: no statue pipeline); the
lecture hall's gable with its oculus behind, and the 2004 glazed pavilion on Exhibition Road under its dark canopy.

Heights from the EA 1 m LiDAR (albert_hall_survey.json, the DSM sampled across the plan): the house's main ridge east-west at
38.5 m OD with cross ridges over the west wing (35.8 at the front, 37.3 behind) and the garden wing (37.3); its eaves and coved
cornice at about 32; the east wing's ridge 35.6 and its street block 27 to 30.3; the 1928-30 wing's cornice 28.6 and the hip of
its roof 30.45; the hall's ridge 33.4; the rear flat roofs 30.4; the pavilion's canopy 23.4. The survey's top, 44.68 m OD, is
the great central stack (one 1 m cell at frame (-20.8, -0.8), 6 m over the ridge, as tall as the Commons photographs show it);
the other stacks from their DSM peaks (37.4-41.3). Ground: Kensington Gore and the forecourt at 19.9-20.2, Exhibition Road at
19.0-19.3; the DTM dips to 16.5 in the basement area before the centre, so the walls and a brick plinth go down to 16.23.

Proportions from the list entry and look-only Wikimedia Commons and Geograph photographs, not traced or measured:
"The Royal Geographical Society, Kensington.jpg" and "Early Evening at the Royal Geographical Society - geograph.org.uk -
287475.jpg" (the front over the forecourt), "London , Kensington - The Royal Geographical Society - geograph.org.uk - 2113111.jpg"
(the balcony and doorway), "London building.jpg" (the stacks and the east wing), "At London 2025 869.jpg" (the 1928-30 corner),
"Royal Geographical Society building, Kensington Road - geograph.org.uk - 3357580.jpg" and "South Kensington (3) - geograph.org.uk
- 7421323.jpg" (Livingstone's niche and the boundary wall), "ShackletonStatue.JPG" and "At London 2025 870.jpg" (Shackleton's
niche), "Royal Geographical Society, Exhibition Road.jpg" (the pavilion and the hall). Lettering: the two names carved on the
niches' pedestal blocks, as those photographs show them; nothing else (the brass name plates are not carved). Built by
albert_hall_landmarks.py.
"""
NAME = "royal-geographical-society"
INSCRIPTIONS = [
    ("LIVINGSTONE", "carved on the pedestal block of the Kensington Gore niche (statue c.1953, NHLE 1217774); Geograph 7421323, "
                    "South Kensington (3), look-only"),
    ("SHACKLETON", "carved on the pedestal block of the Exhibition Road niche (statue c.1932, NHLE 1217774); Commons "
                   "ShackletonStatue.JPG and At London 2025 870.jpg, look-only"),
]
PALETTE = {"rgs-brick": "b5553a", "rgs-rubbed": "c97452", "rgs-brick30": "8e4436", "rgs-plinth": "773a2c", "rgs-tile": "57514f",
           "rgs-lead": "959b94", "rgs-paint": "eee8dc", "rgs-bronze": "59504e", "rgs-cut": "8a8072", "rgs-zinc": "5f5e5d",
           "rgs-door": "2e4b50", "rgs-shadow": "3b2a27"}

GN, GE = 19.95, 19.1      # m OD: Kensington Gore and the forecourt; Exhibition Road
FLOOR = 19.3              # the masses' foot, just under the plinth's top
EAVE = 31.95              # the house's coved cornice and eaves (DSM)


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import along_edges, box, lathe, prism, rod, slab_x, slab_y, solid
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .25
    v = [tuple(q) for q in p["outline"]]
    on = lambda a, b, y: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y)   # the point at y on a-b

    # ---- the plan, split along the survey's outline into the parts the DSM shows (all counter-clockwise) ----
    e14 = on(v[6], v[7], 14.0)
    house = v[7:24]                                                        # Lowther Lodge: wings, centre, garden front
    east_back = [e14, v[7], v[23], v[24], v[25], v[26], (-6.05, 14.0)]     # the east wing behind the street block
    east_front = [v[6], e14, (-6.05, 14.0), v[4], v[5]]                   # the east wing's street block
    link_n = [v[3], v[4], (-6.08, 2.4), (4.477, 2.4)]                      # the low link behind the boundary wall
    link_s = [(-6.08, 2.4), v[26], v[27], v[28], (16.11, -10.45), (16.10, 2.39)]
    wing = [v[0], v[1], v[2], (4.477, 2.4), v[47], v[48]]                  # the 1928-30 corner wing
    hall = [v[41], v[42], (22.78, 2.38), (16.10, 2.39)]                    # the lecture hall
    east_low = [v[43], v[44], v[45], v[46], (22.79, -1.98)]
    east_high = [(22.79, -1.98), v[46], v[47], (22.78, 2.38)]
    pav_n = [v[28], *v[29:37], v[40], v[41], (16.11, -10.45)]             # the 2004 pavilion
    pav_s = [v[36], v[37], v[38], v[39], v[40]]

    # a dark brick plinth round the whole outline, down to the lowest ground
    prism(m, offset(v, [-.05] * len(v)), base, FLOOR + .05, "rgs-plinth")

    def hip(ring, ze, zr, color="rgs-tile", ov=.35):
        """A hipped roof over a convex ring: a fascia, then hips to a 0.2 m ridge strip. ov: the overhang (a number or per edge)."""
        ds = [-o for o in ov] if isinstance(ov, (list, tuple)) else [-ov] * len(ring)
        eave = offset(ring, ds)
        edges = lambda r: [(b[0] - a[0], b[1] - a[1]) for a, b in zip(r, r[1:] + r[:1])]
        t = 0.0
        while all(u[0] * w[0] + u[1] * w[1] > 0 for u, w in zip(edges(eave), edges(offset(eave, [t + .15] * len(eave))))):
            t += .05                                     # inset until the narrowest pair of eaves leaves a 0.2 m ridge
        top = offset(eave, [t] * len(eave))
        solid(m, [[(x, y, ze - .18) for x, y in eave], [(x, y, ze) for x, y in eave], [(x, y, zr) for x, y in top]], color)

    def chevron(a0, a1, ze, zr, l0, l1, along, color="rgs-tile", ov=.3, th=.2):
        """A gabled roof as a thin pitched slab: across a0..a1 (eaves at ze, ridge zr in the middle), run l0..l1 along the ridge."""
        c, k = (a0 + a1) / 2, (zr - ze) / ((a1 - a0) / 2)
        lo = [(a0 - ov, ze - ov * k - .06), (c, zr - .06), (a1 + ov, ze - ov * k - .06)]
        sec = lo + [(a1 + ov, ze - ov * k + th), (c, zr + th), (a0 - ov, ze - ov * k + th)]
        (slab_y if along == "y" else slab_x)(m, sec, l0, l1, color)

    def stack(x, y, wx, wy, z0, top):
        """A tall fluted brick stack: shaft, two flutes a face, a corbelled cap."""
        box(m, x - wx / 2, x + wx / 2, y - wy / 2, y + wy / 2, z0, top - .5, "rgs-brick")
        for s in (-1, 1):
            for f in (-.25, .25):
                box(m, x + f * wx - .1, x + f * wx + .1, y + s * wy / 2 - .07, y + s * wy / 2 + .07, z0 + .3, top - .9, "rgs-rubbed")
                box(m, x + s * wx / 2 - .07, x + s * wx / 2 + .07, y + f * wy - .1, y + f * wy + .1, z0 + .3, top - .9, "rgs-rubbed")
        box(m, x - wx / 2 - .16, x + wx / 2 + .16, y - wy / 2 - .16, y + wy / 2 + .16, top - .6, top - .3, "rgs-plinth")
        box(m, x - wx / 2 - .06, x + wx / 2 + .06, y - wy / 2 - .06, y + wy / 2 + .06, top - .32, top, "rgs-brick")

    def cross(x, y, z, w, h, trim="rgs-paint", arch=0):
        """A cross window with leaded lights: a white-painted sash frame, glass, a white mullion and transom."""
        opening(m, x, y, z, w, h, "glass", arch=arch, trim=trim)
        box(m, x - .035, x + .035, y - .1, y - .035, z + .1, z + h - .12, "rgs-paint")
        if h > 1.2:
            box(m, x - w / 2 + .12, x + w / 2 - .12, y - .11, y - .045, z + h * .64 - .035, z + h * .64 + .035, "rgs-paint")

    def oculus(x, y, z, r):
        """A round window facing -y: a white ring and its glass."""
        m.beam((x, y + .03, z), (x, y - .12, z), r, "rgs-paint", 12)
        m.beam((x, y - .1, z), (x, y - .15, z), r * .72, "glass", 12)

    def cove(x0, x1, z, ns=False):
        """The white coved cornice, its top at z, along local x. A wall running north-south takes it 15 mm higher, so the coves
        crossing at a corner never share a face."""
        z += .015 if ns else 0
        slab_x(m, [(.06, z - .8), (.06, z), (-.45, z), (-.45, z - .2), (-.14, z - .65)], x0, x1, "rgs-paint")

    # ============ Lowther Lodge (1873-5) ============
    prism(m, house, FLOOR, EAVE + .15, "rgs-brick")
    hip([(-24.75, 2.5), v[9], v[10], (-35.9, 2.5)], EAVE - .05, 35.8, ov=[.35, .1, .35, .35])             # the west wing's front
    hip([(-15.5, -11.0), (-14.95, 6.48), (-37.9, 5.83), (-37.9, -11.0)], EAVE, 38.5, ov=[.3, .22, .35, .35])  # the main range
    hip([(-27.7, -13.0), (-27.7, 4.5), (-37.7, 4.5), (-37.9, -13.4)], EAVE - .1, 37.3)                  # the west garden wing
    hip([(-17.4, -14.1), (-17.4, -1.0), (-23.6, -1.0), (-23.6, -12.9)], EAVE - .15, 37.3)                # the garden-front wing

    # the east wing: a hipped block behind, a gabled street block in front, its gable to Kensington Gore
    prism(m, east_back, FLOOR + .005, 31.6, "rgs-brick")
    hip([(-6.1, -7.4), (-6.05, 14.0), (-15.0, 14.0), (-15.2, -7.6)], 31.5, 35.6, ov=[.3, .3, .3, .3])
    prism(m, east_front, FLOOR + .01, 27.1, "rgs-brick")
    with wall(m, v[5], v[6]) as w:
        a = w / 2
        slab_y(m, [(-a, 26.95), (a, 26.95), (0, 30.3)], -.02, 9.8, "rgs-brick")                       # the street gable
        chevron(-a, a, 27.0, 30.3, -.3, 10.2, "y", ov=.3)
        box(m, -a - .05, a + .05, -.25, .05, 26.75, 27.05, "rgs-paint")                               # its white eaves band
        # the two-storey bay: a window below, a blind arcade above under a brick parapet
        box(m, -1.7, 1.7, -.55, .05, FLOOR + .02, 26.4, "rgs-brick")
        box(m, -1.8, 1.8, -.65, .08, 26.3, 26.6, "rgs-rubbed")
        cross(0, -.55, GN + 1.0, 1.6, 2.9)
        for x in (-1.05, 0, 1.05):
            opening(m, x, -.55, GN + 3.9, .78, 1.9, "rgs-shadow", arch=6, trim="rgs-rubbed")
        cross(0, -.02, 27.6, 1.2, 1.3)                                                               # the gable's window
        for x in (-3.3, 3.3):
            cross(x, 0, GN + 1.0, 1.1, 2.5)
            cross(x, 0, GN + 4.1, 1.1, 2.1)
    with wall(m, v[6], e14) as w:                                                                    # toward the forecourt
        for x in (-2.6, 0.6, 3.6):
            cross(x, 0, GN + 1.0, 1.1, 2.6)
            cross(x, 0, GN + 4.1, 1.1, 2.2)
    with wall(m, e14, v[7]) as w:                                                                    # the hipped wing's end
        cove(-w / 2 - .25, w / 2 + .4, EAVE - .4, True)
        for x in (-2.0, 1.6):
            cross(x, 0, GN + 1.0, 1.2, 3.4)
            cross(x, 0, GN + 6.0, 1.2, 3.0)
        oculus(-.2, 0, GN + 10.0, .55)
    with wall(m, (-6.05, 14.0), e14) as w:                                                           # its north end over the street block
        cove(-w / 2 - .2, w / 2 + .3, 31.55)

    # the stacks (DSM peaks)
    stack(-20.75, -.5, 2.3, 1.9, 36.0, p["top"])             # the great central stack: the survey's top
    stack(-11.6, 13.8, 1.5, 1.1, 29.4, 39.6)                 # the east wing's front stack, through the cornice
    stack(-11.25, 3.75, 1.4, 1.1, 34.0, 40.0)
    stack(-10.7, -6.7, 2.6, 1.1, 33.5, 41.3)
    stack(-26.25, -1.75, 1.3, 1.0, 37.0, 38.7)
    stack(-16.6, -1.2, 1.2, 1.0, 36.5, 38.6)
    stack(-37.3, 4.4, 1.0, 1.3, 33.5, 38.7)                  # the west wing's end stack
    stack(-33.6, 10.4, 1.1, .9, 34.0, 37.4)

    # the centre: recessed, two pedimented bays breaking through the coved cornice (local x runs west)
    with wall(m, v[7], v[8]) as w:
        bays = (-2.55, 2.75)
        segs, x0 = [], -w / 2 - .3
        for c in bays:
            segs.append((x0, c - 2.05))
            x0 = c + 2.05
        segs.append((x0, w / 2))
        for a, b in segs:
            cove(a, b, EAVE + .1)
        for c in bays:
            box(m, c - 1.9, c + 1.9, -.35, .05, FLOOR + .02, 33.95, "rgs-brick")
            box(m, c - 2.13, c + 2.13, -.55, .08, 33.8, 34.05, "rgs-paint")
            slab_y(m, [(c - 2.05, 33.98), (c + 2.05, 33.98), (c, 35.85)], -.5, 6.2, "rgs-rubbed")
            chevron(c - 2.05, c + 2.05, 33.98, 35.85, -.12, 6.5, "y", ov=.05, th=.18)
            box(m, c - .5, c + .5, -.56, -.45, 34.35, 35.0, "rgs-paint")                             # the pediment's panel
            for x in (c - .95, c + .95):
                cross(x, -.35, GN + 1.0, 1.15, 3.4)
                cross(x, -.35, GN + 5.9, 1.15, 3.2)
            cross(c, -.35, EAVE + .25, 2.5, 1.45)
            for x in (c - .42, c + .42):
                box(m, x - .03, x + .03, -.44, -.37, EAVE + .35, EAVE + 1.6, "rgs-paint")
        cross(.1, 0, GN + 1.0, .9, 3.4)
        cross(.1, 0, GN + 5.9, .9, 3.2)

    # the west wing: the Dutch-gabled bay with its balcony and arched doorway (local x runs west)
    with wall(m, v[9], v[10]) as w:
        a, c = 3.25, -.3                                       # the bay's half width and its middle (world x about -30)
        cove(-w / 2 - .4, c - a - .05, EAVE + .1)
        cove(c + a + .05, w / 2 + .4, EAVE + .1)
        box(m, c - a - .05, c + a + .05, -.3, .05, FLOOR + .02, 33.6, "rgs-brick")
        box(m, c - a - .1, c + a + .1, -.4, -.25, GN + 8.95, GN + 9.2, "rgs-rubbed")                     # a string course
        # the shaped gable: scrolled shoulders, an upper stage, a pediment and finial
        right = [(a, 34.1), (a - .3, 34.15), (a - .55, 34.3), (a - .75, 34.55), (a - .9, 34.85), (a - 1.0, 35.2), (a - 1.0, 35.75),
                 (a - .8, 35.75), (a - .8, 35.85)]
        shape = [(c - a, 33.4), (c + a, 33.4)] + [(c + x, z) for x, z in right] + [(c, 36.7)] + [(c - x, z) for x, z in right[::-1]]
        slab_y(m, shape, -.33, 1.2, "rgs-brick")
        box(m, c - a + .95, c + a - .95, -.4, -.2, 35.7, 35.85, "rgs-rubbed")
        box(m, c - .55, c + .55, -.4, -.3, 35.95, 36.35, "rgs-rubbed")                               # the carved panel
        lathe(m, c, .2, [(36.5, .14), (36.9, .14), (36.95, .22), (37.15, .2), (37.35, .05)], "portland", 6)
        for x in (c - 1.35, c, c + 1.35):
            cross(x, -.33, GN + 12.2, 1.0, 1.7)
            cross(x, -.3, GN + 9.4, 1.0, 2.2)
            cross(x, -.3, GN + 5.5, 1.0 if x != c else 1.5, 2.8)
        # the ground floor: the arched doorway and a blind arch, under the balcony
        opening(m, c - 1.3, -.3, GN, 1.5, 3.2, "rgs-door", arch=8, trim="rgs-paint")
        opening(m, c + 1.3, -.3, GN, 1.7, 3.3, "rgs-brick", arch=8, trim="rgs-rubbed")
        # the balcony: a deep white cove, the slab, turned balusters, a rail
        bl, br = -w / 2 + .3, c + a + .4              # from the east corner to just west of the gable bay (~9 m)
        slab_x(m, [(-.25, GN + 4.0), (-.25, GN + 4.85), (-1.55, GN + 4.85), (-1.55, GN + 4.6), (-.6, GN + 4.1)], bl, br, "rgs-paint")
        n = round((br - bl) / .29)
        for k in range(1, n):
            x = bl + .13 + (br - bl - .26) * k / n
            box(m, x - .045, x + .045, -1.47, -1.38, GN + 4.84, GN + 5.75, "rgs-paint")
        for x in (bl + .13, br - .13):
            box(m, x - .1, x + .1, -1.5, -.25, GN + 4.8, GN + 5.85, "rgs-paint")
        box(m, bl + .05, br - .05, -1.52, -1.33, GN + 5.74, GN + 5.86, "rgs-paint")
        # the rest of the wing's front: windows and a round window either side
        for x in (c - a - 1.15, c + a + 1.35):
            cross(x, 0, GN + 1.0, 1.0, 3.2)
            cross(x, 0, GN + 5.9, 1.0, 2.9)
        oculus(c + a + 1.35, 0, GN + 10.0, .5)
    with wall(m, v[8], v[9]) as w:                                                                   # the wing's side to the forecourt
        cove(-w / 2 - .4, w / 2 + .1, EAVE + .1, True)
        for x in (-1.6, 1.6):
            cross(x, 0, GN + 1.0, 1.0, 3.2)
            cross(x, 0, GN + 5.9, 1.0, 2.9)

    # the garden and west fronts: cross windows two storeys high, under the cornice
    for i in range(10, 23):
        a, b = v[i], v[i + 1]
        if (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 < 7:
            continue
        with wall(m, a, b) as w:
            cove(-w / 2 - .4, w / 2 + .4, EAVE + .115 + .015 * (i % 2))
            k = int((w - 1.2) // 2.6)
            for j in range(k):
                x = -w / 2 + .6 + (w - 1.2) * (j + .5) / k
                cross(x, 0, GN + 1.0, 1.0, 3.0, arch=0)
                cross(x, 0, GN + 5.9, 1.0, 2.8)

    # ============ the forecourt's street line: piers, railings, the gate; the boundary wall east of the house ============
    def pier(x0, x1):
        box(m, x0, x1, 23.45, 24.2, FLOOR, GN + 2.45, "rgs-brick")
        box(m, x0 - .08, x1 + .08, 23.37, 24.28, GN + 2.4, GN + 2.62, "portland")
        lathe(m, (x0 + x1) / 2, 23.825, [(GN + 2.6, .2), (GN + 2.7, .24), (GN + 2.95, .3), (GN + 3.2, .24), (GN + 3.3, .1)],
              "portland", 8)

    pier(-36.45, -35.6)
    pier(-19.45, -18.6)
    pier(-15.95, -15.05)
    box(m, -35.65, -19.4, 23.62, 24.03, FLOOR, GN + .5, "rgs-brick")
    box(m, -35.62, -19.43, 23.56, 24.09, GN + .48, GN + .6, "portland")
    for x0, x1, z0, pitch in ((-35.6, -19.45, GN + .58, .22), (-18.6, -15.95, GN + .05, .16)):
        n = int((x1 - x0) / pitch)
        for k in range(1, n):
            x = x0 + (x1 - x0) * k / n
            box(m, x - .015, x + .015, 23.81, 23.84, z0, GN + 2.0, "iron")
        for z in ((z0 + .15, GN + 1.9) if z0 < GN + .3 else (GN + 1.9,)):
            box(m, x0 - .03, x1 + .03, 23.79, 23.86, z, z + .05, "iron")
    wall_line = [(-6.3, 23.49), (4.7, 22.98), (4.7, 23.37), (-6.3, 23.88)]
    prism(m, wall_line, base + .01, GN + 4.0, "rgs-brick30")
    prism(m, offset(wall_line, [-.06] * 4), GN + 3.95, GN + 4.15, "portland")
    prism(m, link_n, FLOOR + .015, 25.6, "rgs-brick30")
    prism(m, offset(link_n, [-.06] * 4), 25.5, 25.72, "portland")
    prism(m, offset(link_n, [.3] * 4), 25.7, 25.78, "rgs-zinc")
    prism(m, link_s, FLOOR + .02, 30.4, "rgs-brick30")
    prism(m, offset(link_s, [-.06] * 6), 30.3, 30.52, "portland")
    prism(m, offset(link_s, [.3] * 6), 30.5, 30.58, "rgs-zinc")

    # ============ the 1928-30 wing: dark brick, a stone cornice, a pale hipped metal roof, the niches ============
    prism(m, wing, FLOOR + .025, 28.65, "rgs-brick30")
    prism(m, offset(wing, [-.14] * 6), 28.05, 28.6, "portland")
    prism(m, offset(wing, [-.16] * 6), GN + .55, GN + .72, "rgs-cut")                                 # a stone plinth course
    solid(m, [[(x, y, z) for x, y in r] for r, z in ((offset(wing, [-.22] * 6), 28.55), (offset(wing, [-.22] * 6), 28.75),
                                                     (offset(wing, [2.3] * 6), 30.45))], "rgs-lead")

    def niche(xc, g, name, kind):
        """A classical stone niche in wall coordinates (-y out), its figure on a lettered pedestal block."""
        z0, top = g + 2.9, 28.6
        zs = z0 + 1.15
        box(m, xc - 1.2, xc + 1.2, -.55, .02, z0, z0 + .5, "portland")                               # the apron
        box(m, xc - 1.05, xc + 1.05, -.45, .04, z0 + .45, zs - .45, "portland")
        for s in (-1, 1):
            box(m, min(s * .5, s * 1.05) + xc, max(s * .5, s * 1.05) + xc, -.45, .06, zs - .45, top - .15, "portland")
        box(m, xc - .5, xc + .5, -.45, .06, zs + 2.2, top - .12, "portland")
        box(m, xc - .52, xc + .52, -.08, .03, zs - .5, zs + 2.25, "stone-light")                     # the niche's back
        box(m, xc - .35, xc + .35, -.49, -.4, zs + 2.45, zs + 2.85, "portland")                      # the keystone panel
        box(m, xc - 1.16, xc + 1.16, -.53, .1, top - .3, top + .06, "portland")                      # the cap over the cornice
        box(m, xc - .7, xc + .7, -.4, .35, top + .04, top + .5, "portland")
        box(m, xc - .58, xc + .58, -.62, -.05, zs - .53, zs, "portland")                             # the pedestal block
        inscription(m, name, 1.0, -.62, zs - .24, "rgs-cut", x=xc, cap=.1)
        y = -.3
        for s in (-1, 1):                                                                           # the figure
            lathe(m, xc + s * .12, y, [(zs - .02, .12), (zs + .1, .11), (zs + .8, .1)], "rgs-bronze", 6)
        if kind == "polar":                                       # Shackleton: a long fur-trimmed smock, the hood
            lathe(m, xc, y, [(zs + .6, .34), (zs + .72, .37), (zs + 1.1, .33), (zs + 1.42, .29), (zs + 1.52, .17)], "rgs-bronze", 8)
            for s in (-1, 1):
                lathe(m, xc + s * .33, y, [(zs + .72, .1), (zs + 1.38, .1)], "rgs-bronze", 6)
            lathe(m, xc, y, [(zs + 1.5, .1), (zs + 1.6, .15), (zs + 1.82, .14), (zs + 1.93, .07)], "rgs-bronze", 6)
        else:                                                     # Livingstone: a frock coat, the peaked cap, his stick
            lathe(m, xc, y, [(zs + .55, .26), (zs + .9, .23), (zs + 1.38, .27), (zs + 1.5, .16)], "rgs-bronze", 8)
            for s in (-1, 1):
                lathe(m, xc + s * .3, y, [(zs + .75, .08), (zs + 1.38, .09)], "rgs-bronze", 6)
            lathe(m, xc, y, [(zs + 1.48, .09), (zs + 1.6, .11), (zs + 1.74, .1)], "rgs-bronze", 6)
            lathe(m, xc, y, [(zs + 1.72, .13), (zs + 1.82, .13), (zs + 1.86, .09)], "rgs-bronze", 6)
            rod(m, (xc + .36, y - .12, zs), (xc + .34, y - .04, zs + 1.0), .025, "rgs-bronze")

    with wall(m, v[0], v[1]) as w:                       # Kensington Gore: blank brick, Livingstone near the corner
        niche(-w / 2 + 2.3, GN, "LIVINGSTONE", "frock")
    with wall(m, v[47], v[48]) as w:                     # Exhibition Road: Shackleton near the corner
        niche(w / 2 - 2.3, GE, "SHACKLETON", "polar")
    with wall(m, v[48], v[0]) as w:                      # the canted corner: three windows under a stone hood
        box(m, -1.75, 1.75, -.32, .03, 26.0, 26.45, "portland")
        box(m, -1.65, 1.65, -.2, .03, 26.45, 26.6, "portland")
        box(m, -1.6, 1.6, -.25, .03, 22.75, 22.9, "portland")
        for x, ww in ((-1.05, .6), (0, .85), (1.05, .6)):
            opening(m, x, 0, 22.9, ww, 2.75, "glass", trim="rgs-brick30")
            box(m, x - ww / 2, x + ww / 2, -.24, -.2, 22.9, 23.65, "iron")                           # the balconettes
            box(m, x - ww / 2 - .02, x + ww / 2 + .02, -.25, -.19, 23.62, 23.68, "iron")

    # ============ behind: the lecture hall's gable, the flat-roofed ranges, the pavilion ============
    prism(m, hall, FLOOR + .03, 30.7, "rgs-brick30")
    with wall(m, v[41], v[42]) as w:
        a = w / 2
        slab_y(m, [(-a, 30.6), (a, 30.6), (0, 33.4)], -.02, 14.8, "rgs-brick30")
        b = a - .03                                       # its end over the wing's roof, down into it
        slab_y(m, [(-b, 28.6), (b, 28.6), (b, 30.6), (0, 33.38), (-b, 30.6)], 14.7, 16.4, "rgs-brick30")
        chevron(-a, a, 30.6, 33.4, -.3, 16.6, "y", "rgs-tile", ov=.25)
        oculus(0, -.02, 31.6, .65)
    with wall(m, v[42], v[43]) as w:
        for x in (-1.3, 1.3):
            opening(m, x, 0, GE + 3.2, 1.4, 4.6, "glass", trim="portland")
            box(m, x - .03, x + .03, -.1, -.04, GE + 3.3, GE + 7.7, "rgs-paint")
    for k, (ring, z) in enumerate(((east_low, 22.0), (east_high, 28.4))):
        prism(m, ring, FLOOR + .035 + .005 * k, z, "rgs-brick30")
        prism(m, offset(ring, [.25] * len(ring)), z - .02, z + .06, "rgs-zinc")
    prism(m, pav_n, FLOOR + .045, 22.7, "glass", True)
    prism(m, pav_s, FLOOR + .05, 22.72, "glass", True)
    for k, ring in enumerate((pav_n, pav_s)):                    # a brick base under the glass, slender mullions
        prism(m, offset(ring, [-.04] * len(ring)), FLOOR + .055 + .005 * k, GE + .75 + .01 * k, "rgs-brick30")
        along_edges(m, ring, 1.6, .04, .1, .05, GE + .7, 22.68, "rgs-zinc", margin=.3)
    prism(m, offset(pav_n, [-.05] * len(pav_n)), 22.65, 23.4, "rgs-zinc")
    prism(m, offset(pav_s, [-.8] * 5), 22.7, 23.45, "rgs-zinc")
    return m
