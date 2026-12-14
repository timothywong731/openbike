"""The National Audit Office, 157-197 Buckingham Palace Road: the former Imperial Airways Empire Terminal (Grade II, Historic
England list entry 1291075; OSM osm-111759951).

The list entry: 1937-39 by A. Lakeman for Imperial Airways, a steel frame faced in Portland stone; the long front to Buckingham
Palace Road, its central clock tower over the entrance, horizontal bands of steel windows wrapping rounded corners, and Eric
Broadbent's sculpture group "Speed Wings over the World" over the entrance. Modelled from the list entry, the EA 1 m LiDAR and
Street View (consulted for comparison only, never saved, traced or measured):
- the historic centre (frame x -31 to 33): two stone wings that come forward to the street (21.5 m over the ground, the DSM) and
  the concave crescent between them, wrapped by four bands of strip windows; the tall-windowed ground storey under a long
  cantilevered canopy over the coach drive (the DSM's 6.8 m slab in front of the crescent, outside the OSM outline); a rear range
  at the eaves (26.5 m, the survey's 31.37 m OD);
- the clock tower: the DSM's 10 by 9 m shaft over the entrance, its roof 52.5-53 m over the ground (the survey's top, 57.96 m OD,
  is the tower roof, not a mast: no TOP), a narrower top stage, a clock face on its front and both sides near the top, a slot of
  windows up its front, the stair and lift tower behind it (38 m);
- the porch (the outline's projection to the street) and on it a simplified faceted "Speed Wings" group: a globe on a plinth under
  a winged figure (the DSM's 9-11.5 m over the porch);
- the north-east range (x 33 to 81): stone, six bands of strip windows over the shopfront storey, a set-back top storey;
- the later south-west extension (x < -31): a two-storey stone podium to the street and, set back over it, a glazed office block
  with pale bands and a set-back top storey under a thin roof slab, as the DSM (6.6 m, 26.5 m, 30 m) and Street View show;
- the north-east end block (x > 81): low (8.8 m) with a plant tower at the back (the DSM's 33-37 m).
No lettering: the list entry cites no inscription and no operator name is shown.
Sources: Historic England list entry 1291075; OSM way 111759951 (ODbL); EA LiDAR DSM/DTM 1 m (OGL); Street View consulted for
comparison only. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "national-audit-office"
INSCRIPTIONS = []   # the list entry cites no inscription; no operator name is lettered
STONE, SHADE, GLASS, FRAME = "portland", "portland-shade", "window", "iron"
MODERN_GLASS, BAND = "shard-glass", "white"

CW = lambda p: p[0] - (-34 + .125 * (p[1] + 8))   # the slanted cut between the extension (< 0) and the historic centre
XE, XN = 33.0, 81.0                                 # the cuts: the historic centre to the north-east range, that range to the end block
CRESCENT, EAVES, SW_TOP, NE_TOP = 21.5, 26.5, 29.8, 30.5   # over the ground (the DSM)
TOWER = (-4.6, 5.4, .5, 9.3)                        # the tower's shaft in plan (the DSM)
SHAFT, ROOF = 50.0, 53.0                            # the shaft's cornice and the top stage's roof over the ground


def seg(pts, x0, x1):
    """The point on the polyline pts where x first reaches x0 .. the same for x1: a straight piece of one outline edge."""
    def at(x):
        for a, b in zip(pts, pts[1:]):
            if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
                t = (x - a[0]) / (b[0] - a[0])
                return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        raise ValueError(x)
    return at(x0), at(x1)


def build(p):
    from civic import wall
    from city_landmarks import box, clip, lathe, prism, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    V = [tuple(q) for q in p["outline"]]

    def strips(a, b, zs, h, glass=GLASS, fin=FRAME, pitch=1.5, fw=.1, margin=.25, proud=.07):
        """Bands of windows along a wall a-b (outward to its right): a glass strip per storey, proud of the stone, with mullions."""
        with wall(m, a, b) as w:
            run = w - 2 * margin
            if run < .6:
                return
            n = max(1, round(run / pitch))
            for z in zs:
                box(m, -w / 2 + margin, w / 2 - margin, -proud, .1, g + z, g + z + h, glass)
                for k in range(1, n):
                    x = -w / 2 + margin + run * k / n
                    box(m, x - fw / 2, x + fw / 2, -proud - .07, .05, g + z - .04, g + z + h + .04, fin)

    # ---- plans -----------------------------------------------------------------------------------------------------------------
    west = clip(V, lambda q: -CW(q))
    rest = clip(V, CW)
    mid = clip(rest, lambda q: XE - q[0])
    ne = clip(rest, lambda q: q[0] - XE)
    ne_main, end = clip(ne, lambda q: XN - q[0]), clip(ne, lambda q: q[0] - XN)
    i26, i27 = mid.index(V[26]), mid.index(V[27])
    body = mid[:i26] + mid[i27 + 1:]                   # the centre without the porch's projection
    front_body, back_low = clip(body, lambda q: q[1] + 8), clip(body, lambda q: -8 - q[1])

    # ---- the south-west extension: stone podium to the street, a glazed block set back over it ---------------------------------
    # Solids that meet stand side by side, never stacked, their feet staggered a few centimetres: no two share an edge.
    upper = clip(west, lambda q: 7.5 - q[1])
    prism(m, clip(west, lambda q: q[1] - 7.5), base, g + 6.6, SHADE)
    prism(m, upper, base + .02, g + EAVES, STONE)
    box(m, -73.0, -37.0, -5.0, 4.5, g + EAVES, g + SW_TOP, MODERN_GLASS)
    box(m, -73.6, -36.4, -5.6, 5.6, g + SW_TOP, g + SW_TOP + .35, BAND)        # the thin roof slab over the top storey
    for x in range(-71, -37, 4):                                                 # its slender supports at the front
        box(m, x - .1, x + .1, 4.9, 5.1, g + EAVES, g + SW_TOP, BAND)
    front_w = [q for q in upper if q[1] > 7.49]
    a = max(front_w)
    b = min(front_w)
    strips(a, b, [7.2 + 3.3 * i for i in range(6)], 2.4, MODERN_GLASS, BAND, 1.6, .16)
    cut_front = next(q for q in west if abs(CW(q)) < 1e-6 and q[1] > 10)
    strips(cut_front, V[0], [.8], 4.4, GLASS, SHADE, 3.2, .5)                  # the podium's shopfront glazing

    # ---- the historic centre: wings, crescent and rear range ---------------------------------------------------------------------
    prism(m, back_low, base + .06, g + 7.0, STONE)
    prism(m, clip(front_body, lambda q: q[1] + 1.5), base + .04, g + CRESCENT, STONE)
    rear = clip(front_body, lambda q: -1.5 - q[1])
    prism(m, rear, base + .07, g + EAVES, STONE)
    rear_front = sorted(q for q in rear if abs(q[1] + 1.5) < 1e-6)
    strips(rear_front[-1], rear_front[0], [22.4], 2.2)
    floors = [7.4 + 3.4 * i for i in range(4)]
    cw_front = next(q for q in mid if abs(CW(q)) < 1e-6 and q[1] > 10)
    cw7 = (-34 + .125 * 15.5, 7.5)
    # The outline is counter-clockwise: its edges run V19 -> V20 -> ... -> V33 -> V0 across the centre, outside to the right of
    # each (as wall() takes it); the crescent's windows stop either side of the tower.
    run = [(V[19], V[20]), (V[20], V[21]), (V[21], V[22]), (V[22], V[23]), (V[23], V[24]), seg([V[24], V[25]], 8.3, 5.6),
           seg([V[28], V[29]], -4.8, -7.9), (V[29], V[30]), (V[30], V[31]), (V[31], V[32]), (V[32], V[33]), (V[33], cw_front)]
    for a, b in run:
        strips(a, b, floors, 1.9)
        strips(a, b, [1.0], 4.4, GLASS, STONE, 1.9, .7)                   # the tall ground-storey windows between stone piers
    strips(cw_front, cw7, [z for z in floors if z > 6.6], 1.9)             # the left wing's side over the extension's podium

    # the canopy over the coach drive, from wing to wing in front of the crescent, let into the walls behind it
    back = [(-19.6, 13.3)] + [(V[i][0], V[i][1] - .4) for i in (31, 30, 29, 28, 25, 24, 23, 22)] + [(22.2, 10.8)]
    canopy = back + [(22.2, 16.3), (-19.6, 16.3)]
    prism(m, canopy, g + 6.35, g + 6.85, STONE)
    prism(m, [(-19.75, 15.95), (22.35, 15.95), (22.35, 16.45), (-19.75, 16.45)], g + 6.2, g + 7.05, SHADE)   # its fascia

    # ---- the porch and "Speed Wings over the World" ------------------------------------------------------------------------------
    porch = [V[25], V[26], V[27], V[28], (V[28][0], 3.0), (V[25][0], 3.0)]
    prism(m, porch, base + .03, g + 7.4, STONE)
    strips(V[26], V[27], [.15], 4.4, GLASS, FRAME, 1.1, .12, .95)                  # the glazed entrance screen
    with wall(m, V[26], V[27]):
        box(m, -2.8, 2.8, -.25, .1, g + 4.62, g + 5.05, SHADE)
    sx, sy, s0 = (V[26][0] + V[27][0]) / 2, 12.0, g + 7.4
    box(m, sx - 1.3, sx + 1.3, sy - 1.0, sy + 1.0, s0 - .1, s0 + .7, SHADE)        # plinth
    lathe(m, sx, sy, [(s0 + .6, .4), (s0 + .9, .95), (s0 + 1.5, 1.25), (s0 + 2.1, 1.25), (s0 + 2.7, .95), (s0 + 3.0, .35)],
          STONE, 10)                                                              # the globe
    lathe(m, sx, sy + .1, [(s0 + 2.9, .34), (s0 + 3.6, .4), (s0 + 4.0, .28), (s0 + 4.05, .17), (s0 + 4.35, .18), (s0 + 4.5, .05)],
          STONE, 6)                                                               # the figure astride it
    wing = [(.25, 3.75), (1.6, 4.05), (3.3, 4.45), (3.0, 4.0), (2.35, 3.9), (2.45, 3.55), (1.6, 3.45), (1.7, 3.15), (.25, 3.2)]
    for s in (-1, 1):                                                             # its outstretched, feathered wings
        slab_y(m, [(sx + s * u, s0 + v) for u, v in wing], sy - .05, sy + .25, SHADE)

    # ---- the clock tower ---------------------------------------------------------------------------------------------------------
    x0, x1, y0, y1 = TOWER
    box(m, x0, x1, y0, y1, base + .06, g + SHAFT - .2, STONE)
    box(m, x0 - .2, x1 + .2, y0 - .2, y1 + .2, g + SHAFT - .4, g + SHAFT + .15, SHADE)        # the shaft's cornice
    box(m, x0 + .6, x1 - .6, y0 + .6, y1 - .6, g + SHAFT, g + ROOF - .3, STONE)              # the top stage
    box(m, x0 + .45, x1 - .45, y0 + .45, y1 - .45, g + ROOF - .3, g + ROOF, SHADE)
    box(m, -4.0, 4.0, -7.0, y0 + .3, base + .09, g + 38.4, STONE)                                 # the stair and lift tower behind
    for xs in (x0, x1):                                                                      # corner ribs up the shaft
        for ys in (y1,):
            box(m, xs - .25, xs + .25, ys - .25, ys + .25, g + CRESCENT, g + SHAFT - .4, SHADE)
    xc = (x0 + x1) / 2
    with wall(m, (x1, y1), (x0, y1)) as w:                                                   # the window slot up its front
        for z in range(9, 41, 4):
            box(m, -1.1, 1.1, -.08, .1, g + z, g + z + 3.6, GLASS)
            box(m, -1.25, 1.25, -.15, .1, g + z + 3.6, g + z + 4.0, SHADE)

    def clock(a, b, zc=45.6, r=2.55):
        """A clock face on a wall a-b: a stone surround, a white dial, twelve marks and the hands at ten past ten."""
        with wall(m, a, b):
            box(m, -3.2, 3.2, -.18, .1, g + zc - 3.2, g + zc + 3.2, SHADE)
            ring = lambda rr, y: [(rr * math.cos(math.tau * k / 16), y, g + zc + rr * math.sin(math.tau * k / 16)) for k in range(16)]
            solid(m, [ring(r + .2, -.12), ring(r + .2, -.3)], STONE)
            solid(m, [ring(r, -.2), ring(r, -.4)], "white")
            for k in range(12):
                t = math.tau * k / 12
                cx, cz = 2.15 * math.cos(t), zc + 2.15 * math.sin(t)
                box(m, cx - .12, cx + .12, -.48, -.36, g + cz - .12, g + cz + .12, "black")
            for ang, ln, wd, y in ((math.radians(30), 1.3, .12, -.48), (math.radians(150), 1.85, .08, -.54)):
                c, s = math.cos(ang), math.sin(ang)
                quad = [(-.25 * c + wd * s, -.25 * s - wd * c), (ln * c + wd * s, ln * s - wd * c), (ln * c - wd * s, ln * s + wd * c),
                        (-.25 * c - wd * s, -.25 * s + wd * c)]
                solid(m, [[(u, y0_, g + zc + v) for u, v in quad] for y0_ in (y + .1, y)], "black")

    clock((x1, y1), (x0, y1))
    clock((x0, y1), (x0, y0))
    clock((x1, y0), (x1, y1))

    # ---- the north-east range and the end block -----------------------------------------------------------------------------------
    top = clip(ne_main, lambda q: -1.5 - q[1])
    prism(m, clip(ne_main, lambda q: q[1] + 1.5), base + .02, g + EAVES, STONE)
    prism(m, top, base + .06, g + NE_TOP, SHADE)
    fr = sorted((q for q in ne_main if q[1] > -1), key=lambda q: -q[0])
    strips(fr[0], fr[-1], [7.0 + 3.3 * i for i in range(6)], 1.9)
    strips(fr[0], fr[-1], [.8], 4.2, GLASS, STONE, 3.0, .45)
    tf = sorted((q for q in top if abs(q[1] + 1.5) < 1e-6), key=lambda q: -q[0])
    strips(tf[0], tf[-1], [27.1], 2.4)
    prism(m, end, base, g + 8.8, SHADE)
    box(m, 83.5, 92.5, -13.0, -6.0, base + .03, g + 33.0, SHADE)
    strips((92.5, -13.0), (92.5, -6.0), [9.6 + 3.3 * i for i in range(7)], 1.9)
    return m
