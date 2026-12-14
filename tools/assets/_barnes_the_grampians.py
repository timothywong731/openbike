"""The Grampians, Shepherd's Bush Road (Grade II, Historic England list entry 1390753; OSM osm-223327756): flats over shops, 1935-7,
by Maurice E. Webb with Stanley Hinge Hamp, the tallest building on the Bush Road.

The list entry: steel frame, red-brown brick with Portland stone dressings to the frontage block, metal casements with horizontal
glazing bars, white-painted concrete balconies, asphalt flat roofs. The west-facing frontage block steps down from a central peak of
eleven storeys; two-storey shop projections with flats over flank the central entrance and curve back to form an entrance court, with a
stone frieze band, a narrower band and a metal balustrade over the first floor, and brick end piers with stone finials; four vertical
stacks of small balconies on the frontage; a double-height rusticated archway with stylised keystones and a raised disc over the
entrance's double doors; a Lutyens-like belvedere of three arched openings with a balustrade over the centre. The narrower, cranked
rear block reaches twelve storeys, with a small projection on the north side, a concrete lattice screen over access walkways along the
north side, small balconies on the south side and a blank east end. Proportions from the list entry and look-only photographs
(Wikimedia Commons "The Grampians, Shepherds Bush Road - geograph.org.uk - 278370" and "The Grampians, Shepherd's Bush Road"; not
traced). Plan and heights from the EA 1 m LiDAR (barnes_survey.json; the DSM read across the plan): the shop projections' roof at
13 m OD; the frontage block's main roof at 35 (the survey's eaves), its forward wings at 30, the central tier at 38.5 and the
belvedere at the survey's top, 41.9; the rear block at 35, its highest part at 38, the north projection at 30. The street is at
7.3 m OD; the survey's ground (1.96) and ground_min are the old railway cutting the rear block stands in, where its two basement
storeys show; at its east end the outline runs on to y -41 under a four-storey block (DSM 16 m OD). The wings stand symmetrically
about the entrance as both photos show them, inside the outline: the DSM's north wing lands about 2 m north of the south wing's
mirror, within its 1 m cells' blur at a 30 m step. The name over the entrance is not lettered: the list entry cites no inscription.
Built by barnes_landmarks.py.
"""
import math

NAME = "the-grampians"
INSCRIPTIONS = []   # the list entry cites no inscription
PALETTE = {"grampians-brick": "8f5847", "grampians-pane": "74838c", "grampians-glassbrick": "aebdb6"}

G = 7.3               # the street at the frontage (DTM); the survey's ground is the cutting behind
PODIUM = 13.2         # the shop projections' roof (DSM)
FLOOR, STOREY = 13.0, 2.7
MAIN, WING, TIER, REAR_TOP, NORTH, EAST = 35.0, 30.0, 38.6, 38.2, 30.0, 16.0
AX = 3.4              # the frontage's axis: the entrance, the central slab and the belvedere

# Plans in the survey frame, from the DSM (+y toward the street, +x north)
MAIN_PLAN = [(-7.8, 11.0), (14.6, 11.0), (14.6, 23.2), (-7.8, 23.2)]
SLAB = [(AX - 3.8, 21.0), (AX + 3.8, 21.0), (AX + 3.8, 23.8), (AX - 3.8, 23.8)]
TIER_PLAN = [(AX - 5.0, 11.6), (AX + 5.0, 11.6), (AX + 5.0, 21.8), (AX - 5.0, 21.8)]
WINGS = ([(-8.4, 22.6), (-2.8, 22.6), (-2.8, 28.6), (-6.4, 28.6), (-8.4, 26.6)],
         [(9.6, 22.6), (15.2, 22.6), (15.2, 26.6), (13.2, 28.6), (9.6, 28.6)])
REAR = [(-3.4, 11.6), (-3.4, -2.6), (-11.9, -36.8), (-4.0, -36.8), (4.6, -2.0), (4.6, 11.6)]
REAR_HIGH = [(-7.4, -24.6), (-2.0, -24.6), (-0.6, -14.6), (-5.6, -14.6)]
NORTH_PLAN = [(-1.5, -27.0), (7.0, -27.0), (9.4, -24.0), (9.4, -16.8), (0.5, -16.8)]


def fl(k):
    """Floor k's level: 0 is the first floor over the shop projections, negative ones go down into the cutting."""
    return FLOOR + STOREY * k


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import edges, opening, wall
    from city_landmarks import box, ccw, clip, inside, prism, slab_y

    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .3
    top = p["top"]
    outline = ccw([tuple(q) for q in p["outline"]])

    def normal(a, b):
        L = math.dist(a, b)
        return (b[1] - a[1]) / L, -(b[0] - a[0]) / L

    def mass(plan, z0, z1, band=.8):
        """Brick walls to a white parapet band, a little proud, over the flat roof."""
        plan = ccw(plan)
        prism(m, plan, z0, z1 - band + .1, "grampians-brick")
        prism(m, offset(plan, [-.06] * len(plan)), z1 - band, z1, "white")

    def window(x, z, w, h, bar=False):
        opening(m, x, 0, z, w, h, "grampians-pane", trim="white")
        if bar:   # the casements' horizontal glazing bar
            box(m, x - w / 2 + .12, x + w / 2 - .12, -.1, -.03, z + h * .55, z + h * .55 + .07, "white")

    def row(a, b, ks, pitch, w=1.3, h=1.45, sill=.8, margin=1.0, keep=lambda x, y: True, bar=False):
        """Windows along a ccw plan edge a-b, pitch apart, on floors ks; keep(x, y) drops the ones a neighbouring mass hides."""
        L = math.dist(a, b)
        n = int((L - 2 * margin) // pitch)
        if n < 1:
            return
        with wall(m, a, b):
            for j in range(n):
                t = margin + (L - 2 * margin) * (j + .5) / n
                if keep(a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L):
                    for k in ks:
                        window(t - L / 2, fl(k) + sill, w, h, bar)

    def balcony(x, k, depth, w=1.7, metal=False):
        """A white concrete balcony, or a concrete slab with a black metal balustrade."""
        if metal:
            box(m, x - w / 2, x + w / 2, -depth, .05, fl(k) - .2, fl(k) + .02, "white")
            box(m, x - w / 2 + .03, x + w / 2 - .03, -depth + .03, .05, fl(k) + .02, fl(k) + 1.0, "iron")
        else:
            box(m, x - w / 2, x + w / 2, -depth, .05, fl(k) - .2, fl(k) + 1.0, "white")

    # ---- the masses ------------------------------------------------------------------------------------------------------------
    prism(m, outline, base, 2.4, "stone")                                   # the terrace over the basements, to the outline
    pod = ccw(clip(outline, lambda q: q[1] - 12.6))                         # the shop projections and the entrance court
    prism(m, pod, 2.45, PODIUM, "portland")
    for ring, d in ((offset(pod, [-.15] * len(pod)), (G + 3.1, G + 3.6)), (offset(pod, [-.2] * len(pod)), (12.7, PODIUM + .1))):
        assert max(math.dist(a, b) for a, b in zip(ring, pod)) < 1.0, "a band's offset ran away"
        prism(m, ring, *d, "portland")                                      # the frieze band and the cornice
    mass(MAIN_PLAN, base + .05, MAIN)
    mass(SLAB, 13.0, MAIN + .4)
    mass(TIER_PLAN, MAIN - 1.0, TIER, .9)
    for wing in WINGS:
        mass(wing, 13.0, WING)
    mass(REAR, base + .1, MAIN)
    mass(REAR_HIGH, MAIN - .5, REAR_TOP)
    mass(NORTH_PLAN, base + .15, NORTH)
    east = ccw(clip(outline, lambda q: -36.4 - q[1]))                        # the low east block, to the outline's end
    mass(east, 2.45, EAST)
    for a, b in zip(east, east[1:] + east[:1]):
        if abs(normal(a, b)[0]) > .5:                                        # its north and south sides; the east end is blank
            row(a, b, range(-4, 0), 2.6, margin=.6)

    # ---- the shop projections: glass-brick shop fronts, the first floor's windows, the balustrade --------------------------------
    for i, (a, b) in edges(pod):
        nx, ny = normal(a, b)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        L = math.dist(a, b)
        court = -1.5 < mx < 10.5 and my > 19.5
        if abs(nx) > .9 and L > 8 and not court:            # the ends: brick, where the neighbours abut
            with wall(m, a, b):
                box(m, -L / 2 + .3, L / 2 - .3, -.05, .05, 2.55, PODIUM - .6, "grampians-brick")
        if L < .8 or ny < -.3 or not (ny > .3 or court) or (-1.0 < mx < 7.8 and my < 24.0):
            continue
        with wall(m, a, b):
            if L > 1.2:
                box(m, -L / 2 + .3, L / 2 - .3, -.06, .05, G + .35, G + 3.0, "grampians-glassbrick")
                box(m, -L / 2 + .3, L / 2 - .3, -.1, .04, G - .3, G + .35, "black")          # the stall risers
            for j in range(max(1, int(L / 1.7))):
                window(-L / 2 + L * (j + .5) / max(1, int(L / 1.7)), G + 3.85, min(1.2, L - .5), 1.4, True)
            box(m, -L / 2 + .25, L / 2 - .25, .28, .34, PODIUM + .9, PODIUM + 1.0, "iron")     # the balustrade's rail
            for j in range(int(L / 1.4) + 1):
                x = -L / 2 + .3 + (L - .6) * j / max(1, int(L / 1.4))
                box(m, x - .025, x + .025, .29, .33, PODIUM, PODIUM + .92, "iron")
    for x0, x1, y0, y1 in ((-9.5, -8.1, 29.8, 31.0), (15.5, 16.95, 29.7, 31.0)):   # the brick end piers and their stone finials
        box(m, x0, x1, y0, y1, 2.5, PODIUM + 1.4, "grampians-brick")
        box(m, x0 - .1, x1 + .1, y0 - .1, y1 + .1, PODIUM + 1.4, PODIUM + 1.75, "portland")
        box(m, x0 + .15, x1 - .15, y0 + .1, y1 - .1, PODIUM + 1.75, PODIUM + 3.1, "portland")
        box(m, x0 + .35, x1 - .35, y0 + .3, y1 - .3, PODIUM + 3.1, PODIUM + 3.5, "portland")

    # ---- the entrance: a double-height rusticated arch, keystone and disc, double doors, a frieze of stylised keystones -----------
    box(m, AX - 4.3, AX + 4.3, 20.2, 23.95, 2.5, PODIUM + .7, "portland")
    with wall(m, (AX + 4.3, 23.95), (AX - 4.3, 23.95)):
        opening(m, 0, 0, G, 3.4, 5.8, "black", arch=6, trim="portland", reveal=.3)
        for x in (-.74, .74):                           # the double doors, under a dark fanlight
            box(m, x - .68, x + .68, -.12, -.02, G + .02, G + 3.3, "umber")
        box(m, -.42, .42, -.42, .05, G + 5.4, G + 6.5, "portland")
        m.beam((0, .05, G + 7.1), (0, -.14, G + 7.1), .5, "portland", 8)
        for k in range(0, 10, 2):
            for s in (-1, 1):
                box(m, s * 1.9, s * 4.25, -.06, .03, G + .6 * k + .05, G + .6 * k + .55, "portland")
        for j in range(7):                              # the stylised keystones: wedges, wider at the head
            x = -3.3 + 1.1 * j
            slab_y(m, [(x - .14, PODIUM - .9), (x + .14, PODIUM - .9), (x + .26, PODIUM + .45), (x - .26, PODIUM + .45)], -.15, .02,
                   "portland")

    # ---- the frontage block ------------------------------------------------------------------------------------------------------
    front = range(0, 8)
    row(SLAB[2], SLAB[3], front, 3.0, 2.1, 1.5, bar=True, margin=.8)   # the central slab: two wide casements a floor
    for x in (AX - 5.0, AX + 5.0):                      # the inner balcony stacks, either side of the slab
        with wall(m, (x + 1.2, 23.2), (x - 1.2, 23.2)):
            for k in front:
                opening(m, 0, 0, fl(k) + .1, .9, 2.1, "grampians-pane", trim="white")
                balcony(0, k, 1.2)
    for x in (-6.2, -4.2, 11.0, 13.0):                  # the main front over the wings
        with wall(m, (x + .8, 23.2), (x - .8, 23.2)):
            for k in (6, 7):
                window(0, fl(k) + .8, 1.3, 1.45, True)
    a, b, c, d = MAIN_PLAN
    rear_x = lambda x, y: not -4.4 < x < 5.6
    row(a, b, range(-3, 8), 2.8, keep=rear_x)                                    # the back, over the cutting
    row(b, c, front, 3.0)
    row(d, a, front, 3.0)
    row(TIER_PLAN[3], TIER_PLAN[0], [8], 3.0)
    row(TIER_PLAN[1], TIER_PLAN[2], [8], 3.0)
    row(TIER_PLAN[2], TIER_PLAN[3], [8], 3.0, 1.6, bar=True)
    row(TIER_PLAN[0], TIER_PLAN[1], [8], 3.0)
    for wing in WINGS:
        for a, b in zip(wing, wing[1:] + wing[:1]):
            nx, ny = normal(a, b)
            if ny < -.5:
                continue
            if abs(nx) > .5 and ny > .5:                # the canted corner: the outer balcony stack
                with wall(m, a, b):
                    for k in range(6):
                        opening(m, 0, 0, fl(k) + .1, .9, 2.1, "grampians-pane", trim="white")
                        balcony(0, k, .9, 1.4)
            else:
                row(a, b, range(6), 1.9, 1.2, 1.5, margin=.45, keep=lambda x, y: y > 23.6, bar=ny > .5)

    # The belvedere: three arched openings over a balustrade, under a white band
    mass([(AX - 3.4, 12.4), (AX + 3.4, 12.4), (AX + 3.4, 20.6), (AX - 3.4, 20.6)], TIER - .6, top, .75)
    with wall(m, (AX + 3.4, 20.6), (AX - 3.4, 20.6)):
        for x in (-2.15, 0, 2.15):
            opening(m, x, 0, TIER + .2, 1.5, 2.25, "black", arch=6, trim="white")
        box(m, -3.25, 3.25, -.7, .05, TIER - .05, TIER + .85, "white")
        box(m, -3.35, 3.35, -.78, .05, TIER + .85, TIER + .97, "white")

    # ---- the rear block -----------------------------------------------------------------------------------------------------------
    deep = range(-4, 8)
    clear = lambda x, y: not inside((x, y), NORTH_PLAN) and y < 10.4
    for a, b in zip(REAR, REAR[1:] + REAR[:1]):
        nx, ny = normal(a, b)
        if abs(ny) > .9:                                # the front (inside the frontage block) and the blank east end
            continue
        L = math.dist(a, b)
        if nx < 0:                                      # south: windows and balcony stacks
            n = int((L - 2) // 3.0)
            with wall(m, a, b):
                for j in range(n):
                    t = 1 + (L - 2) * (j + .5) / n
                    if a[1] + (b[1] - a[1]) * t / L > 10.4:
                        continue
                    for k in deep:
                        if j % 3 == 1:                  # a stack of balconies every third bay, concrete and metal by floors
                            opening(m, t - L / 2, 0, fl(k) + .1, .9, 2.1, "grampians-pane", trim="white")
                            balcony(t - L / 2, k, .9, 1.6, k % 2 == 1)
                        else:
                            window(t - L / 2, fl(k) + .8, 1.3, 1.45)
        else:                                           # north: access walkways behind a concrete lattice screen
            with wall(m, a, b):
                spans, x0 = [], None
                for s in range(int(L / .5) + 1):
                    t = min(L, s * .5)
                    ok = clear(a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
                    if ok and x0 is None:
                        x0 = t
                    if (not ok or t >= L) and x0 is not None:
                        spans.append((x0 - L / 2, (t if ok else t - .5) - L / 2))
                        x0 = None
                for u0, u1 in spans:
                    if u1 - u0 < 1.5:
                        continue
                    for k in range(-3, 8):
                        box(m, u0 + .1, u1 - .1, -1.3, .05, fl(k) - .2, fl(k) + 1.0, "white")
                    for j in range(int((u1 - u0 - .6) / 2.4) + 1):
                        x = u0 + .3 + j * 2.4
                        box(m, x - .09, x + .09, -1.36, -1.18, fl(-3) - .15, fl(7) + .95, "white")
    for a, b in zip(NORTH_PLAN, NORTH_PLAN[1:] + NORTH_PLAN[:1]):
        if not inside(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), REAR):
            row(a, b, range(-4, 6), 3.0, keep=lambda x, y: not inside((x, y), REAR))
    row(REAR_HIGH[0], REAR_HIGH[1], [8], 2.8)
    row(REAR_HIGH[3], REAR_HIGH[0], [8], 2.8)
    return m
