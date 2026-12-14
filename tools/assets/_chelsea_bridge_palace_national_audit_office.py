"""The National Audit Office, 157-197 Buckingham Palace Road: the former Imperial Airways Empire Terminal (Grade II, Historic
England list entry 1291075, listed 16 January 1981 as "British Airways Terminal"; OSM osm-111759951).

From the list entry (text read on britishlistedbuildings.co.uk, which carries Historic England's entry 1291075): air terminal
offices, 1939, A. Lakeman; Portland stone, roof not visible; streamlined "moderne". A symmetrical facade with a central tower and
wings curving forward to form a concave forecourt, an overhanging canopy linking the end pavilions; 5 storeys, 9 bays wide. The
tower of 10 stages, a unifying vertical window to the front and the clock above. Vertical strip windows to the end pavilions with
deep fluted jambs; quadrant wings with horizontal strip windows; metal window frames with horizontal glazing bars. The canopy has
a stone fascia, is supported to the centre by a pair of piers and is surmounted by a stylised sculpture with winged male and
female figures. Modelled from it: the quadrant wings (the OSM outline's concave curve, V22-V25 and V28-V33, followed through a
Catmull-Rom spline that keeps every OSM vertex), their horizontal strip windows with glazing bars, the end pavilions' vertical
strip windows between deep fluted jambs, the canopy and its stone fascia, the pair of piers (the outline's projection, V25-V28,
to the street), the tower's vertical window in eight stages under the clock stage and the top stage (ten), the clock on the
tower's front, the winged male and female figures on the canopy.
From the EA 1 m LiDAR DSM/DTM (OGL; sampled over the footprint): every height (the wings 21.5 m over the ground, the rear range
at the eaves 26.5 m = the survey's 31.37 m OD, the tower's shaft to 50 m and its top stage to 53 m: the survey's top, 57.96 m
OD, is the tower roof, not a mast, so no TOP), the tower's 10 by 8.8 m plan, the stair and lift tower behind it (38 m), the
canopy's slab (6.8 m, in front of the crescent and outside the OSM outline), the sculpture's height (9-11.5 m), the north-east
range (26.5 m, a set-back top storey to 30.5 m), the end block (8.8 m) and its plant tower (33-37 m), and the south-west part
(a 6.6 m podium to the street, a 26.5 m block set back over it, a top storey to about 30 m).
Street View (consulted for comparison only, never saved, traced or measured): the coach drive under the canopy, the sculpture
group on the canopy, the stone tower with its clock near the top, the north-east range's stone front with strip windows, and the
south-west part as a later block: a two-storey stone podium to the street and, set back over it, continuous glass strips between
pale stone bands and a glazed top storey under a thin roof slab.
Inferred (no source gives them): storey heights and window sizes, mullion and jamb spacing, the flutes' depth, the figures'
pose and wing shapes, the clock's hands, the plain rear toward the railway; the clock on the front only (the list entry names
one clock above the front window).
No lettering: the list entry cites no inscription and no operator name is shown.
Sources: Historic England list entry 1291075; OSM way 111759951 (ODbL); EA LiDAR DSM/DTM 1 m (OGL); Street View consulted for
comparison only. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "national-audit-office"
INSCRIPTIONS = []   # the list entry cites no inscription; no operator name is lettered
STONE, SHADE, GLASS, FRAME = "portland", "portland-shade", "window", "iron"
MODERN_GLASS, BAND = "shard-glass", "white"

XE, XN = 33.0, 81.0                                 # the cuts: the historic centre to the north-east range, that range to the end block
CRESCENT, EAVES, SW_TOP, NE_TOP = 21.5, 26.5, 29.8, 30.5   # over the ground (the DSM)
TOWER = (-4.6, 5.4, .5, 9.3)                        # the tower's shaft in plan (the DSM)
SHAFT, ROOF = 50.0, 53.0                            # the shaft's cornice and the top stage's roof over the ground
FLOORS = [7.4 + 3.4 * i for i in range(4)]          # the four storeys over the canopy (5 with the ground storey)


def cw(p):
    """The slanted cut between the south-west part (< 0) and the historic centre (> 0)."""
    return p[0] - (-34 + .125 * (p[1] + 8))


def spline(chain, n=3):
    """A Catmull-Rom curve through chain (every point kept), n pieces to each span."""
    ext = [tuple(2 * a - b for a, b in zip(chain[0], chain[1]))] + chain + [tuple(2 * a - b for a, b in zip(chain[-1], chain[-2]))]
    out = [chain[0]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for k in range(1, n):
            t = k / n
            out.append(tuple(.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
        out.append(p2)
    return out


def build(p):
    from civic import wall
    from city_landmarks import box, clip, lathe, prism, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    V = [tuple(q) for q in p["outline"]]
    # the outline with the quadrant wings' curve followed more closely (the OSM vertices stay)
    S = V[:22] + spline(V[22:26]) + V[26:28] + spline(V[28:34]) + V[34:]
    S = list(dict.fromkeys(S))
    right, left = S[S.index(V[22]):S.index(V[25]) + 1], S[S.index(V[28]):S.index(V[33]) + 1]

    def strips(a, b, zs, h, glass=GLASS, fin=FRAME, pitch=1.5, fw=.1, margin=.25, proud=.07, bar=False):
        """Bands of windows along a wall a-b (outward to its right): a glass strip per storey, proud of the stone, with mullions
        and, with bar, a horizontal glazing bar."""
        with wall(m, a, b) as w:
            run = w - 2 * margin
            if run < .3:
                return
            n = max(1, round(run / pitch))
            for z in zs:
                box(m, -w / 2 + margin, w / 2 - margin, -proud, .1, g + z, g + z + h, glass)
                for k in range(1, n):
                    x = -w / 2 + margin + run * k / n
                    box(m, x - fw / 2, x + fw / 2, -proud - .07, .05, g + z - .04, g + z + h + .04, fin)
                if bar:
                    box(m, -w / 2 + margin + .02, w / 2 - margin - .02, -proud - .05, .05, g + z + h * .62, g + z + h * .62 + .07, fin)

    def pavilion(a, b, pitch=2.4, ww=1.0):
        """An end pavilion's face: vertical strip windows through the four upper storeys between deep fluted stone jambs."""
        with wall(m, a, b) as w:
            n = max(1, int((w - (pitch - ww) - .4) // pitch))   # the jambs stay on the face
            z0, z1 = g + FLOORS[0], g + FLOORS[-1] + 1.9
            xs = [(-n / 2 + .5 + k) * pitch for k in range(n)]
            for x in xs:
                box(m, x - ww / 2 - .05, x + ww / 2 + .05, -.05, .1, z0, z1, GLASS)
                for z in FLOORS[1:]:
                    box(m, x - ww / 2 - .02, x + ww / 2 + .02, -.1, .05, g + z - .25, g + z - .17, FRAME)
            for e in [xs[0] - pitch / 2] + [x + pitch / 2 for x in xs]:
                jw = (pitch - ww) / 2
                box(m, e - jw, e + jw, -.45, .1, z0 - .3, z1 + .3, STONE)
                for f in (-jw / 2, jw / 2):
                    box(m, e + f - .09, e + f + .09, -.58, -.4, z0 - .25, z1 + .25, SHADE)

    # ---- plans -----------------------------------------------------------------------------------------------------------------
    west = clip(S, lambda q: -cw(q))
    rest = clip(S, cw)
    mid = clip(rest, lambda q: XE - q[0])
    ne = clip(rest, lambda q: q[0] - XE)
    ne_main, end = clip(ne, lambda q: XN - q[0]), clip(ne, lambda q: q[0] - XN)
    body = [q for q in mid if q not in (V[26], V[27])]   # the centre without the piers' projection
    front_body, back_low = clip(body, lambda q: q[1] + 8), clip(body, lambda q: -8 - q[1])

    # ---- the south-west part: stone podium to the street, a stone-banded block with glass strips set back over it --------------
    # Solids that meet stand side by side, never stacked, their feet staggered a few centimetres: no two share an edge.
    upper = clip(west, lambda q: 7.5 - q[1])
    prism(m, clip(west, lambda q: q[1] - 7.5), base, g + 6.6, SHADE)
    prism(m, upper, base + .02, g + EAVES, STONE)
    box(m, -73.0, -37.0, -5.0, 4.5, g + EAVES, g + SW_TOP, MODERN_GLASS)               # the glazed top storey
    box(m, -73.6, -36.4, -5.6, 5.6, g + SW_TOP, g + SW_TOP + .35, BAND)                # its thin roof slab
    for x in range(-71, -37, 4):                                                         # and the slab's slender supports
        box(m, x - .1, x + .1, 4.9, 5.1, g + EAVES, g + SW_TOP, BAND)
    front_w = sorted(q for q in upper if q[1] > 7.49)
    strips(front_w[-1], front_w[0], [7.2 + 3.3 * i for i in range(6)], 2.4, MODERN_GLASS, BAND, 1.6, .16)
    cut_front = next(q for q in west if abs(cw(q)) < 1e-6 and q[1] > 10)
    strips(cut_front, V[0], [.8], 4.4, GLASS, SHADE, 3.2, .5)                          # the podium's shopfront glazing

    # ---- the historic centre: end pavilions, quadrant wings, rear range ------------------------------------------------------------
    prism(m, back_low, base + .06, g + 7.0, STONE)
    prism(m, clip(front_body, lambda q: q[1] + 1.5), base + .04, g + CRESCENT, STONE)
    rear = clip(front_body, lambda q: -1.5 - q[1])
    prism(m, rear, base + .07, g + EAVES, STONE)
    rear_front = sorted(q for q in rear if abs(q[1] + 1.5) < 1e-6)
    strips(rear_front[-1], rear_front[0], [22.4], 2.2)
    cw_front = next(q for q in mid if abs(cw(q)) < 1e-6 and q[1] > 10)
    cw7 = (-34 + .125 * 15.5, 7.5)
    # The outline is counter-clockwise, so outside is to the right of each edge (as wall() takes it).
    pavilions = [(V[19], V[20]), (V[20], V[21]), (V[33], cw_front), (cw_front, cw7)]
    for a, b in pavilions:
        pavilion(a, b)
    for a, b in pavilions[:3] + [(V[21], V[22])]:
        strips(a, b, [1.0], 4.4, GLASS, STONE, 1.9, .7)                               # the tall ground-storey windows
    for chain in (right, left):                                                         # the quadrant wings, either side of the tower
        for a, b in zip(chain, chain[1:]):
            if max(a[0], b[0]) <= 5.6 and min(a[0], b[0]) >= -4.8:
                continue
            strips(a, b, FLOORS, 1.9, margin=.06, bar=True)
            strips(a, b, [1.0], 4.4, GLASS, STONE, 1.9, .7, margin=.06)

    # the canopy linking the end pavilions over the coach drive, let into the walls behind it, with its stone fascia
    back = [(-19.6, 13.3)] + [(x, y - .4) for x, y in [q for q in left[::-1] if q[1] < 13.0] + right[::-1]] + [(22.2, 10.8)]
    prism(m, back + [(22.2, 16.3), (-19.6, 16.3)], g + 6.35, g + 6.85, STONE)
    prism(m, [(-19.75, 15.95), (22.35, 15.95), (22.35, 16.45), (-19.75, 16.45)], g + 6.2, g + 7.05, SHADE)

    # ---- the pair of piers under the canopy's centre and the winged male and female figures on it --------------------------------
    for (px, py), s in ((V[27], 1), (V[26], -1)):
        box(m, min(px, px + s * 1.3), max(px, px + s * 1.3), py - 1.3, py, base + .03, g + 6.5, STONE)
        box(m, min(px, px + s * 1.3) - .12, max(px, px + s * 1.3) + .12, py - 1.42, py + .12, g + 5.7, g + 6.2, SHADE)
    x0, x1, y0, y1 = TOWER
    strips((x1, y1), (x0, y1), [.15], 5.0, GLASS, FRAME, 1.25, .12, 1.6)              # the entrance screen in the tower's foot
    sx, sy, s0 = (V[26][0] + V[27][0]) / 2, 13.9, g + 6.85
    box(m, sx - 2.2, sx + 2.2, sy - 1.1, sy + 1.1, s0 - .1, s0 + .65, SHADE)            # the plinth
    feather = [(0, .15), (1.3, .45), (2.7, .75), (2.4, .3), (1.9, .25), (1.95, -.05), (1.2, -.1), (1.25, -.35), (0, -.25)]
    for s, top, dy in ((-1, 4.55, 0), (1, 4.4, .3)):                                     # male (west) and female (east)
        fx = sx + s * .75
        lathe(m, fx, sy, [(s0 + .55, .3), (s0 + 1.7, .34), (s0 + 2.5, .44), (s0 + top - .65, .3), (s0 + top - .55, .17),
                          (s0 + top - .25, .19), (s0 + top, .05)], STONE, 6)
        for ang, side in ((math.radians(25), s), (math.radians(62), -s)):            # one wing spread out, one raised to the other
            c, n = math.cos(ang), math.sin(ang)
            pts = [(fx + side * (.2 + .65 * (u * c - v * n)), s0 + top - 1.4 + .65 * (u * n + v * c)) for u, v in feather]
            slab_y(m, pts, sy - .2 + dy, sy + .05 + dy, SHADE)

    # ---- the clock tower: ten stages, the vertical window, the clock --------------------------------------------------------------
    box(m, x0, x1, y0, y1, base + .06, g + SHAFT - .2, STONE)
    box(m, x0 - .2, x1 + .2, y0 - .2, y1 + .2, g + SHAFT - .4, g + SHAFT + .15, SHADE)        # the shaft's cornice
    box(m, x0 + .6, x1 - .6, y0 + .6, y1 - .6, g + SHAFT, g + ROOF - .3, STONE)              # the top stage
    box(m, x0 + .45, x1 - .45, y0 + .45, y1 - .45, g + ROOF - .3, g + ROOF, SHADE)
    box(m, -4.0, 4.0, -7.0, y0 + .3, base + .09, g + 38.4, STONE)                           # the stair and lift tower behind
    for xs in (x0, x1):                                                                      # corner ribs up the shaft
        box(m, xs - .25, xs + .25, y1 - .25, y1 + .25, g + CRESCENT, g + SHAFT - .4, SHADE)
    with wall(m, (x1, y1), (x0, y1)):                                                        # the vertical window, eight stages
        for k in range(8):
            z = 7.6 + 4.3 * k
            box(m, -1.1, 1.1, -.08, .1, g + z, g + z + 3.9, GLASS)
            box(m, -1.25, 1.25, -.15, .1, g + z + 3.9, g + z + 4.3, SHADE)
        zc, r = 45.6, 2.55                                                                   # the clock above it
        box(m, -3.2, 3.2, -.18, .1, g + zc - 3.2, g + zc + 3.2, SHADE)
        ring = lambda rr, y: [(rr * math.cos(math.tau * k / 16), y, g + zc + rr * math.sin(math.tau * k / 16)) for k in range(16)]
        solid(m, [ring(r + .2, -.12), ring(r + .2, -.3)], STONE)
        solid(m, [ring(r, -.2), ring(r, -.4)], "white")
        for k in range(12):
            t = math.tau * k / 12
            cx, cz = 2.15 * math.cos(t), zc + 2.15 * math.sin(t)
            box(m, cx - .12, cx + .12, -.48, -.36, g + cz - .12, g + cz + .12, "black")
        for ang, ln, wd, y in ((math.radians(30), 1.3, .12, -.48), (math.radians(150), 1.85, .08, -.54)):   # ten past ten
            c, s = math.cos(ang), math.sin(ang)
            quad = [(-.25 * c + wd * s, -.25 * s - wd * c), (ln * c + wd * s, ln * s - wd * c), (ln * c - wd * s, ln * s + wd * c),
                    (-.25 * c - wd * s, -.25 * s + wd * c)]
            solid(m, [[(u, yy, g + zc + v) for u, v in quad] for yy in (y + .1, y)], "black")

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
