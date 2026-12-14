"""The Royal Star and Garter Home, the top of Richmond Hill (Historic England 1254353, II; Sir Edwin Cooper, 1921-24, from Scott's
1915 plan). Built by richmond_landmarks.py in the survey frame: x across, y along the bearing (+y faces Richmond Hill), z metres OD.

Sources (look-only): the list entry (red brick and stone dressings, hipped pantile roofs with a modillion eaves cornice and
symmetrical stacks, pedimented dormers; entrance front four storeys and attic, centre and end pavilions with paired Corinthian
columns in antis, single-storey nine-bay screens in front of the wings; garden front six storeys over a Roman Doric loggia with a
terrace, single-storey wings round the garden) and Commons/Geograph photographs listed in the wave's report. The EA LiDAR gives
the plan of the ranges (DSM 64-67 m on the roofs, 49-51 m on the screens, 44-46 m on the loggia and rear wings, two light wells
either side of the centre stem) and the heights: cornice 61.4 m, chimney tops 70.3 m (the DSM top, 70.48, is a stack: no TOPS).

The street front stands about 6 m below Richmond Hill's carriageway (DTM 37.6 m at the front against 44 m on the road): the screens
and the centre porch carry a stone storey from the podium (38 m) to the street's level, the brick above. The podium (the OSM outline,
from under ground_min) is stone and arcaded on the river side, where the ground falls to 32.5 m.
"""
import math

from city_landmarks import ccw, clip, inside, lathe, pointed, prism, solid
from urban import KitMesh

INSCRIPTIONS = {"star-and-garter": []}   # no lettering (owner direction): the crowned medallion is a plain stone die
GLASS = {"star-and-garter"}
# Over the default 15000: on a 3834 m2 block, the windows the street sees (the front and corner, the route's headline seen from
# 10-40 m) carry white sash frames and meeting rails, about 4100 triangles; the river front, seen from afar, does without.
BUDGET = {"star-and-garter": 16500}
FINISH = {"sg-brick": "cd673d", "sg-tile": "6a4b41"}   # art bible red brick; the photographs' brown clay pantiles

BASE, PODIUM = 32.24, 38.0          # under ground_min (32.54); the podium's top, the court and terrace level
CORNICE, EAVES = 61.4, 61.3         # the modillion cornice's top; the roofs' foot, sunk 0.1 m into it
ROWS = ((45.6, 48.0), (49.95, 52.45), (53.35, 55.85), (56.85, 59.25))   # ground, first, second and third floor sashes
SCREEN_TOP, PORCH_TOP = 49.6, 49.82
STACK_TOP = 70.3

# The main ranges (one plan, clockwise from the centre block's front left): centre block, its stem through the two light wells,
# the cross range, the end ranges (pavilions on the street front, the garden front's ends). No three corners stand in a line (the
# cap's triangulation would leave a sliver there), hence the 0.1 m steps.
MAIN = [(-17.1, 26.0), (13.45, 26.0), (13.45, 16.6), (7.0, 16.6), (7.0, 5.6), (29.8, 5.6), (29.8, 14.8), (39.35, 14.8),
        (39.35, 7.45), (43.5, 7.45), (43.5, -10.0), (29.9, -10.0), (29.9, -5.5), (-29.6, -5.5), (-29.6, -9.8), (-42.9, -9.8),
        (-43.55, 14.3), (-29.5, 14.3), (-29.5, 5.5), (-11.5, 5.5), (-11.5, 16.5), (-17.1, 16.5)]
# Roof rectangles (x0, x1, y0, y1), each overlapping its neighbours so the hips meet in valleys.
ROOFS = [(-36.0, 36.6, -5.5, 5.5), (-43.2, -29.5, -9.8, 14.3), (29.8, 43.5, -10.0, 7.45), (29.8, 39.35, 7.0, 14.8),
         (-11.5, 7.0, 0.0, 21.0), (-17.1, 13.45, 16.5, 26.0)]
# Paired columns in antis: (centre x, face y, outward sign), the street front's centre and pavilions and the garden front's centre.
CENTRES = [(-1.825, 26.0, 1), (-36.5, 14.3, 1), (34.575, 14.8, 1), (0.15, -5.5, -1)]
STACKS = [(-36.35, -4.0), (-36.35, 9.0), (36.6, -4.0), (36.6, 2.5), (-21.0, 0.0), (-8.0, 0.0), (10.0, 0.0), (21.5, 0.0),
          (-2.2, 9.0), (-12.0, 21.25), (8.5, 21.25)]


def offset(pts, d):
    """A counter-clockwise polygon moved d outward (mitred corners; d < 0 insets)."""
    out = []
    for i, b in enumerate(pts):
        a, c = pts[i - 1], pts[(i + 1) % len(pts)]
        n1, n2 = normal(a, b), normal(b, c)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((b[0] + (n1[0] + n2[0]) * k, b[1] + (n1[1] + n2[1]) * k))
    return out


def normal(a, b):
    length = math.dist(a, b)
    return (b[1] - a[1]) / length, -(b[0] - a[0]) / length      # outward: right of a counter-clockwise edge


def edges(pts):
    """(start, unit direction, outward normal, length) of each edge."""
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        length = math.dist(a, b)
        yield a, ((b[0] - a[0]) / length, (b[1] - a[1]) / length), normal(a, b), length


def spots(length, pitch, margin=1.2):
    usable = length - 2 * margin
    k = int(usable // pitch)
    return [margin + usable * (j + .5) / k for j in range(k)] if k > 0 else []


def at(a, d, n, t, out=0.0):
    return a[0] + d[0] * t + n[0] * out, a[1] + d[1] * t + n[1] * out


def plate(m, a, d, n, t, half, proud, depth, z0, z1, color, sheen=False):
    """A box on a wall: half its width along the wall, its outer face proud of the wall line, depth deep."""
    cx, cy = at(a, d, n, t, proud - depth / 2)
    u, v = (d[0] * half, d[1] * half), (n[0] * depth / 2, n[1] * depth / 2)
    prism(m, [(cx - u[0] - v[0], cy - u[1] - v[1]), (cx + u[0] - v[0], cy + u[1] - v[1]),
              (cx + u[0] + v[0], cy + u[1] + v[1]), (cx - u[0] + v[0], cy - u[1] + v[1])], z0, z1, color, sheen)


def section(m, a, d, n, t, uz, proud, depth, color):
    """A section in the wall's plane (u along the wall, z), run from proud out of the wall line to depth behind it."""
    rings = []
    for o in (proud, proud - depth):
        cx, cy = at(a, d, n, t, o)
        rings.append([(cx + d[0] * u, cy + d[1] * u, z) for u, z in uz])
    solid(m, rings, color)


def sash(m, a, d, n, t, half, z0, z1, framed=True):
    """A sash window: dark glass in a white frame with its meeting rail (framed), or the glass alone (the far faces)."""
    plate(m, a, d, n, t, half, .05, .3, z0, z1, "window", True)
    if framed:
        plate(m, a, d, n, t, half + .1, .04, .25, z0 - .1, z1 + .1, "white")
        mid = z0 + (z1 - z0) * .55
        plate(m, a, d, n, t, half - .03, .07, .1, mid - .05, mid + .05, "white")


def arch(m, a, d, n, t, half, z0, zs, color):
    soffit = pointed(-half, half, zs, zs + half, 4)
    section(m, a, d, n, t, [(-half, z0), (half, z0), (half, zs)] + soffit[::-1] + [(-half, zs)], .05, .35, color)


def pediment(m, a, d, n, t, half, z0, rise, proud, depth, color):
    section(m, a, d, n, t, [(-half, z0), (half, z0), (0, z0 + rise)], proud, depth, color)


def hip(m, x0, x1, y0, y1, z0, color, rise=5.5):
    """A hipped roof at 45 degrees on a rectangle: a ridge, or a flat lead deck where the range is deeper than 2 * rise."""
    w, h = x1 - x0, y1 - y0
    r = min(rise, w / 2, h / 2)
    base = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    if r < min(w, h) / 2 - 1e-6:
        solid(m, [base, [(x0 + r, y0 + r, z0 + r), (x1 - r, y0 + r, z0 + r), (x1 - r, y1 - r, z0 + r), (x0 + r, y1 - r, z0 + r)]],
              color)
    elif w >= h:
        ym = (y0 + y1) / 2
        m.add(base + [(x0 + r, ym, z0 + r), (x1 - r, ym, z0 + r)], [(3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)],
              color)
    else:
        xm = (x0 + x1) / 2
        m.add(base + [(xm, y0 + r, z0 + r), (xm, y1 - r, z0 + r)], [(3, 2, 1, 0), (1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5)],
              color)


def balustrade(m, pts, z0, keep):
    """Stone balustrades along the kept edges: a baluster band under a top rail, a die at each kept edge's start."""
    for a, d, n, length in edges(pts):
        if length < 1.2 or not keep(a, d, n, length):
            continue
        plate(m, a, d, n, length / 2, length / 2 - .35, -.10, .26, z0 - .06, z0 + .65, "portland-shade")
        plate(m, a, d, n, length / 2, length / 2 - .35, -.04, .38, z0 + .65, z0 + .82, "portland")
        plate(m, a, d, n, .25, .25, -.02, .5, z0 - .09, z0 + .95, "portland")


def column(m, x, y, z0, z1, r):
    lathe(m, x, y, [(z0, r * 1.3), (z0 + .45, r * 1.3), (z0 + .5, r), (z1 - 1.1, r * .88), (z1 - .6, r * 1.15), (z1, r * 1.45)],
          "portland", sides=12)


def stack(m, x, y):
    """A chimney stack across the range: brick shaft, stone band, the pots' plinth."""
    prism(m, [(x - .7, y - 1.6), (x + .7, y - 1.6), (x + .7, y + 1.6), (x - .7, y + 1.6)], CORNICE - .05, STACK_TOP - .8, "sg-brick")
    prism(m, [(x - .85, y - 1.75), (x + .85, y - 1.75), (x + .85, y + 1.75), (x - .85, y + 1.75)], STACK_TOP - .9, STACK_TOP - .5,
          "portland")
    prism(m, [(x - .55, y - 1.4), (x + .55, y - 1.4), (x + .55, y + 1.4), (x - .55, y + 1.4)], STACK_TOP - .6, STACK_TOP, "sg-brick")


def star_and_garter(p):
    m = KitMesh()
    outline = ccw([tuple(q) for q in p["outline"]])
    main = ccw(MAIN)
    inset = offset(outline, -.15)
    screens = [clip(clip(inset, lambda q: q[1] - 14.0), lambda q: -16.9 - q[0]),
               clip(clip(inset, lambda q: q[1] - 14.0), lambda q: q[0] - 13.3)]
    porch = clip(clip(clip(inset, lambda q: q[1] - 25.6), lambda q: q[0] + 16.5), lambda q: 13.2 - q[0])
    rear = lambda x: -10.294 + (x - 31.786) * .007874 + .15     # the inset garden-front line under the loggia
    loggia = ccw([(-35.9, rear(-35.9)), (32.3, rear(32.3)), (32.3, -5.3), (-35.9, -5.3)])
    wings = [offset(ccw(w), -.15) for w in (
        [(-43.055, -9.943), (-44.959, -10.039), (-45.94, -23.841), (-45.55, -44.6), (-41.743, -44.801), (-41.755, -46.341),
         (-35.228, -46.132), (-35.398, -9.5), (-43.0, -9.5)],
        [(31.786, -9.5), (31.873, -45.678), (38.421, -45.638), (38.575, -44.144), (43.918, -44.151), (43.743, -18.544),
         (47.412, -18.611), (47.324, -10.195), (43.3, -10.185), (43.3, -9.5)])]
    tops = [(main, CORNICE), (porch, PORCH_TOP), (loggia, 45.3)] + [(s, SCREEN_TOP) for s in screens] + [(w, 45.0) for w in wings]

    def open_air(q, z):
        return not any(top > z and inside(q, poly) for poly, top in tops)

    def exposed(a, d, n, length):
        return open_air(at(a, d, n, length / 2, .5), 0)

    # podium: the OSM outline in stone from under the lowest ground, its river side arcaded (blind arches on the low faces)
    prism(m, outline, BASE, PODIUM, "portland-shade")
    for a, d, n, length in edges(outline):
        if at(a, d, n, length / 2)[1] < -12:
            for t in spots(length, 3.4, .9):
                arch(m, a, d, n, t, 1.05, 32.6, 35.9, "window-dark")
    prism(m, offset(outline, .04), 37.25, 37.5, "portland")

    # the main ranges: red brick on a stone plinth course, a string course, frieze and the modillion cornice
    prism(m, offset(main, .06), 43.9, 44.5, "portland")
    prism(m, main, 37.80, 60.0, "sg-brick")
    prism(m, offset(main, .08), 56.2, 56.5, "portland")
    prism(m, offset(main, .05), 59.55, 60.45, "portland")
    solid(m, [[(x, y, z) for x, y in offset(main, o)] for o, z in ((.1, 60.4), (.65, 60.95), (.65, CORNICE))], "portland")
    for i, (x0, x1, y0, y1) in enumerate(ROOFS):
        hip(m, x0, x1, y0, y1, EAVES - .007 * i, "sg-tile")
    for x, y in STACKS:
        stack(m, x, y)

    near_centre = lambda q: any(math.hypot(q[0] - cx, q[1] - cy) < 3.9 for cx, cy, _ in CENTRES)
    for a, d, n, length in edges(main):
        pitch = 4.0 if length > 30 and n[1] > .5 else 3.0   # the centre block's seven bays; the ranges' close-set sashes
        for t in spots(length, pitch):
            q = at(a, d, n, t)
            for i, (z0, z1) in enumerate(ROWS):
                if near_centre(q) or not open_air(at(a, d, n, t, .6), (z0 + z1) / 2):
                    continue
                sash(m, a, d, n, t, .62, z0, z1, n[1] > .3 or q[1] > 0)   # frames on the faces the street sees
                if i == 1 and n[1] > .5:    # the entrance front's first floor: stone surrounds
                    plate(m, a, d, n, t, .9, .03, .2, z0 - .3, z1 + .35, "portland")
            if min(t, length - t) > 3.8:  # pedimented dormers in the roof over each bay
                plate(m, a, d, n, t, .8, -.7, 2.8, 61.75, 63.9, "white")
                plate(m, a, d, n, t, .45, -.65, .3, 62.25, 63.6, "window", True)
                pediment(m, a, d, n, t, 1.0, 63.85, .8, -.6, 3.0, "white")

    # the centrepieces: brick antae, paired Corinthian columns, an entablature breaking forward, the aedicule window
    for cx, cy, s in CENTRES:
        a, d, n = (cx, cy), (s, 0.0), (0.0, float(s))
        base = 45.0 if s < 0 else SCREEN_TOP - .1
        if s < 0:   # the garden front's die over the loggia, where the list entry's crowned medallion is
            plate(m, a, d, n, 0, 2.6, 1.1, 1.4, 44.9, SCREEN_TOP, "portland")
        for u in (-2.85, 2.85):
            plate(m, a, d, n, u, .5, 1.0, 1.2, base, 59.6, "sg-brick")
        for u in (-1.6, 1.6):
            column(m, cx + s * u, cy + s * .55, SCREEN_TOP - .1 if s > 0 else SCREEN_TOP - .05, 59.65, .42)
        plate(m, a, d, n, 0, 3.6, 1.15, 1.3, 59.5, 61.35, "portland")
        sash(m, a, d, n, 0, .75, ROWS[1][0], ROWS[1][1], s > 0)
        plate(m, a, d, n, 0, 1.05, .03, .2, ROWS[2][0] - .4, ROWS[2][1] + .2, "portland")
        sash(m, a, d, n, 0, .62, ROWS[2][0], ROWS[2][1], s > 0)
        pediment(m, a, d, n, 0, 1.3, ROWS[2][1] + .15, .7, .12, .4, "portland")
        plate(m, a, d, n, 0, 1.5, .05, .3, ROWS[3][0], ROWS[3][1], "window", True)

    # the street front's single-storey screens over their basement: brick on a stone plinth course, a stone fascia and balustrade
    for poly in screens:
        prism(m, offset(poly, .05), 43.85, 44.6, "portland")
        prism(m, poly, 37.89, 48.5, "sg-brick")
        prism(m, offset(poly, .12), 48.4, SCREEN_TOP, "portland")
        for a, d, n, length in edges(poly):
            if exposed(a, d, n, length) and n[1] > -.5:
                for t in spots(length, 3.0, .9):
                    sash(m, a, d, n, t, .75, 45.0, 47.9)
                    plate(m, a, d, n, t, .7, .07, .3, 39.6, 42.6, "window-dark")
        balustrade(m, poly, SCREEN_TOP, lambda a, d, n, length: exposed(a, d, n, length) and n[1] > -.5)

    # the centre porch: Portland stone, its door and windows, a balustrade with the medallion's die
    prism(m, porch, 37.92, 49.7, "portland")
    prism(m, offset(porch, .15), 49.2, PORCH_TOP, "portland")
    for a, d, n, length in edges(porch):
        if n[1] > .9:
            for t in spots(length, 3.4, .9):
                door = abs(at(a, d, n, t)[0] + 1.825) < 1.8
                if door:
                    plate(m, a, d, n, t, 1.1, .05, .3, 44.6, 48.4, "window-dark")
                else:
                    sash(m, a, d, n, t, .7, 45.0, 48.0)
                plate(m, a, d, n, t, .7, .07, .3, 39.6, 42.6, "window-dark")
    balustrade(m, porch, PORCH_TOP, lambda a, d, n, length: exposed(a, d, n, length))
    prism(m, [(-3.3, 27.2), (-.35, 27.2), (-.35, 28.15), (-3.3, 28.15)], PORCH_TOP - .1, PORCH_TOP + 1.7, "portland")

    # the garden front's glazed Doric loggia under its terrace, and the single-storey wings round the garden
    prism(m, loggia, 37.95, 44.9, "portland")
    prism(m, offset(loggia, .2), 44.5, 45.3, "portland")
    for a, d, n, length in edges(loggia):
        if exposed(a, d, n, length):
            for t in spots(length, 2.8, .9):
                plate(m, a, d, n, t, .95, .05, .3, 39.0, 43.9, "window", True)
    balustrade(m, loggia, 45.3, exposed)
    for poly in wings:
        prism(m, poly, 37.97, 44.6, "sg-brick")
        prism(m, offset(poly, .2), 44.3, 45.0, "portland")
        for a, d, n, length in edges(poly):
            if not exposed(a, d, n, length):
                continue
            court = abs(n[0]) > .9 and open_air(at(a, d, n, length / 2, 3.0), 0) and abs(at(a, d, n, length / 2)[0]) < 36
            if court:   # the loggia's ten bays continued along the wings
                plate(m, a, d, n, length / 2, length / 2 - .4, .12, .4, 38.0, 44.35, "portland")
            for t in spots(length, 3.0, .9):
                plate(m, a, d, n, t, .95 if court else .7, .17 if court else .05, .3, 39.2, 43.7, "window", True)
        balustrade(m, poly, 45.0, exposed)
    return m


MODELS = {"star-and-garter": star_and_garter}
