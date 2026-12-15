"""The Flying Horse public house (formerly The Tottenham), 6 Oxford Street, at the foot of Tottenham Court Road (Historic England
1357394, II*; OSM way 425013598). Saville and Martin, 1892, for the Baker Bros. From the list entry: red brick with stone banding and
dressings in a Flemish Renaissance style; a narrow frontage of four storeys plus a two-storey shaped gable, behind it a steeply pitched
slate roof; a modern pub front and fascia between surviving pink granite corner pilasters with consoles; on the first and second floors
round-headed niches in the outer bays and a central canted bay window with pink granite colonettes, a carved frieze and a gable
feature breaking into the third floor; three segmental-headed windows on the third floor and three in the gable's lower stage; the
gable's top stage with a broken pediment at its apex.

Look from Geograph photographs (CC BY-SA 2.0, look-only, never traced): 1664058 "London: the Tottenham, Oxford Street" (the whole
front from the east at dusk: the red and white banded brick, the lit niches, the bay, the main cornice under the gable, the gable's
lower stage of three arched windows with ball finials at its shoulders, the scrolled top stage with one arched window, the pediment and
its finial, the slate roof and a chimney stack on each party wall), 2656212 "4 Oxford Street" (the same front by day beside the corner
block, the storeys counted again: pub front, a balustrade, two storeys of niches and bay, the third floor, the cornice, the two gable
storeys) and 4722163 "Central London: The 'Flying Horse'" (the pub front square on: granite pilasters, a dark fascia, the glazed front
and its doors, the balustrade over the cornice). The fascia's pub name is not modelled (a modern sign, not carved or cast).

Survey frame (palace_tottenham_court_road_survey.json "flying-horse"): x across, y along bearing 117.9 deg. The front is OSM's 6.2 m
edge out[1]-out[2], facing Oxford Street (the graph's centreline 7.5 m off it, the route's St Giles Circus 30 m on); the 17.3-17.5 m
long sides are party walls (the corner block, 4 Oxford Street, on the right; a lower block on the left). The model is built in a front
frame (a across the front, right-hand as you face it, d back from the front, z metres OD) and turned into the survey frame.
Heights from the EA 1 m LiDAR: pavement 25.2-25.3 m OD; over the front 11 m of the footprint the DSM reads 46.2-46.6 (the slate roof's
ridge), a stack on the right party wall 2-4 m back at 48.1-48.6 (the survey top), 36-39.5 over the right half of the rear 6 m and
28-31.7 over the left half (the back saloon under its skylight). The DSM top is the building's own (this front block and its stack):
the photographs' storey count (a 4.48 m pub storey, 3.3-3.4 m upper storeys, the two gable storeys) puts the gable's aedicule at
46.4-47.1 (the fine DSM over the gable peaks at 46.75) and its finial at 47.7, under the right stack (48.5, the model's top, as in
Geograph 1664058 and 2656212), so no cited top is needed.
"""
import math

from city_landmarks import box, clip, lathe, newell, slab_x, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"flying-horse"}
FINISH = {"flyh-brick": "c3613d",     # the hard red brick (photos; the art bible's red brick, a touch deeper)
          "flyh-granite": "a87870",   # the pink granite pilasters and colonettes
          "flyh-front": "2a2829",     # the modern pub front and fascia, painted near black
          "flyh-carve": "d2c4aa",     # the bay's carved frieze, a shade under the dressings
          "flyh-roof": "7f797a",      # the flat roofs of the rear
          "flyh-pot": "b0603f"}       # chimney pots

G = 25.27            # the pavement in front (DTM 25.2-25.3)
Z1 = 30.75           # sill of the first-floor niches, over the balustrade
Z3 = 37.4            # third floor (a band under its windows)
ZC = 40.5            # the main cornice, over the third floor
Z4 = 41.15           # the gable's lower stage (fourth floor)
ZS = 44.1            # its shoulder cornice
ZT = 46.4            # the top stage's head, under the aedicule cornice
EAVES, RIDGE = 43.0, 46.4      # the slate roof behind the gable: eaves at the party walls, ridge (DSM 46.2-46.6)
BACK = 10.8          # the front block's depth; the lower rear behind it
BAND0, PITCH, BANDH = 29.4, .72, .25   # the white stone bands in the red brick: first band, pitch, height


def _flyh_arc(a0, a1, zs, rise, n):
    """Points over an opening from (a0, zs) to (a1, zs), the ends left out: a segmental arch (a semicircle when rise is half the span)."""
    if rise <= 0:
        return []
    c = (a1 - a0) / 2
    r = (c * c + rise * rise) / (2 * rise)
    cz = zs + rise - r
    f0, f1 = math.atan2(zs - cz, -c), math.atan2(zs - cz, c)
    return [(a0 + c + r * math.cos(f0 + (f1 - f0) * i / n), cz + r * math.sin(f0 + (f1 - f0) * i / n)) for i in range(1, n)]


def _flyh_slab(m, section, y0, y1, color, sheen=False):
    solid(m, [[(x, y0, z) for x, z in section], [(x, y1, z) for x, z in section]], color, sheen)


def _flyh_wall(m, x0, x1, z0, ops, rest, color="flyh-brick"):
    """A wall 0.45 m thick (front at d 0) from z0, openings (a0, a1, spring, rise) cut up from its foot; rest closes the section from
    (x1, z0) back to (x0, z0), the ends left out."""
    pts = [(x0, z0)]
    for a0, a1, zs, rise in sorted(ops):
        pts += [(a0, z0), (a0, zs)] + _flyh_arc(a0, a1, zs, rise, 6) + [(a1, zs), (a1, z0)]
    _flyh_slab(m, pts + [(x1, z0)] + rest, 0, .45, color)


def _flyh_window(m, a0, a1, sill, zs, rise, mullion=True):
    """A timber sash in a wall opening: glass set back 0.2 m, white frame, meeting rail and mullion (each kind of bar a few mm off the
    next: no shared planes), a stone sill, jambs and an arch ring (with a keystone over a segmental head)."""
    top = zs + rise
    box(m, a0 - .05, a1 + .05, .2, .32, sill - .03, top + .02, "window-dark", True)
    box(m, a0, a1, .15, .21, sill + .03, sill + .1, "tb-white")
    for u in (a0, a1 - .07):
        box(m, u, u + .07, .152, .212, sill + .1, zs, "tb-white")
    zr = (sill + zs) / 2 + .1
    box(m, a0 + .02, a1 - .02, .155, .215, zr - .035, zr + .035, "tb-white")
    if mullion:
        c = (a0 + a1) / 2
        box(m, c - .025, c + .025, .16, .22, sill + .08, top - .03, "tb-white")
    box(m, a0 - .1, a1 + .1, -.1, .25, sill - .12, sill + .03, "portland")
    for u0, u1 in ((a0 - .1, a0), (a1, a1 + .1)):
        box(m, u0, u1, -.04, 0, sill + .03, zs, "portland")
    c, w = (a1 - a0) / 2, .12
    r = (c * c + rise * rise) / (2 * rise)
    cz = zs + rise - r
    f0, f1 = math.atan2(zs - cz, -c), math.atan2(zs - cz, c)
    ring = lambda rr, i: (a0 + c + rr * math.cos(f0 + (f1 - f0) * i / 6), cz + rr * math.sin(f0 + (f1 - f0) * i / 6))
    _flyh_slab(m, [ring(r + w, i) for i in range(7)] + [ring(r - .02, i) for i in range(6, -1, -1)], -.06, 0, "portland")
    if rise < c - .01:
        box(m, a0 + c - .13, a0 + c + .13, -.08, -.01, top - .02, top + .26, "portland")


def _flyh_bands(m, zlo, zhi, half, blocks, color="portland"):
    """The white bands across the red brick from zlo to zhi, 2 cm proud, stopping 0.12 m short of each block (a0, a1, z0, z1):
    openings, dressings, the bay. half(z) is the wall's half width."""
    k = 0
    while BAND0 + k * PITCH < zhi:
        z0, z1 = max(BAND0 + k * PITCH, zlo), min(BAND0 + k * PITCH + BANDH, zhi)
        k += 1
        if z1 - z0 < .06:
            continue
        h = min(half(z0), half(z1)) - .02
        spans = [(-h, h)]
        for a0, a1, b0, b1 in blocks:
            if b0 < z1 and b1 > z0:
                spans = [s for u0, u1 in spans for s in ((u0, min(u1, a0 - .12)), (max(u0, a1 + .12), u1))]
        for u0, u1 in spans:
            if u1 - u0 > .1:
                box(m, u0, u1, -.02, 0, z0, z1, color)


def _flyh_solid(m, rings, wall, roof):
    # city_landmarks.solid gives a solid one colour; this one colours the faces that look up (pitch under 73 deg) roof, the rest wall
    mid = lambda r: [sum(p[i] for p in r) / len(r) for i in range(3)]
    a, b, n = mid(rings[0]), mid(rings[-1]), newell(rings[-1])
    if sum(n[i] * (b[i] - a[i]) for i in range(3)) < 0:
        rings = [r[::-1] for r in rings]
    count = len(rings[0])
    faces = [tuple(reversed(range(count)))]
    for s in range(0, count * (len(rings) - 1), count):
        faces += [(s + i, s + (i + 1) % count, s + count + (i + 1) % count, s + count + i) for i in range(count)]
    faces.append(tuple(range(count * (len(rings) - 1), count * len(rings))))
    pts = [p for r in rings for p in r]
    up = lambda f: (lambda n: n[2] > .3 * math.sqrt(sum(c * c for c in n)))(newell([pts[i] for i in f]))
    m.add(pts, faces, [roof if up(f) else wall for f in faces])


def _flyh_span(poly, d):
    """The outline's left and right ends (a) along the line d back from the front."""
    us = []
    for (a0, d0), (a1, d1) in zip(poly, poly[1:] + poly[:1]):
        if d0 != d1 and (d0 - d) * (d1 - d) <= 0:
            us.append(a0 + (d - d0) / (d1 - d0) * (a1 - a0))
    return min(us), max(us)


def _flyh_panel(m, p0, p1, t0, t1, z0, z1, out, inn, color, sheen=False):
    """A slab on a face of the bay from p0 to p1 (counter-clockwise in plan), from t0 to t1 of its length, out metres proud."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    k = math.hypot(dx, dy)
    nx, ny = dy / k, -dx / k
    at = lambda t, o: (p0[0] + dx * t + nx * o, p0[1] + dy * t + ny * o)
    ring = [at(t0, out), at(t1, out), at(t1, -inn), at(t0, -inn)]
    solid(m, [[(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring]], color, sheen)


def _flyh_front(m, base):
    """The street front, at d 0 facing -d, a across it (+-3.1 m)."""
    # Pub front: granite corner pilasters with consoles, the dark fascia (no name), glazed front over a riser, doors, cornice
    for s in (-1, 1):
        box(m, *sorted((s * 3.1, s * 2.62)), -.3, .45, base + .01, 29.45, "flyh-granite")
        box(m, *sorted((s * 3.05, s * 2.67)), -.45, -.3, 28.4, 29.45, "flyh-granite")
    box(m, -2.62, 2.62, -.2, .45, 28.3, 29.45, "flyh-front")
    for z in (28.36, 29.32):
        box(m, -2.55, 2.55, -.23, -.2, z, z + .06, "gilt")
    box(m, -2.62, 2.62, .1, .45, base + .03, 26.0, "flyh-front")
    box(m, -2.6, 2.6, .18, .45, 25.95, 28.33, "window-dark", True)
    for u in (-1.6, -.55, .55, 1.6):
        box(m, u - .06, u + .06, .13, .19, 25.9, 28.35, "flyh-front")
    box(m, -2.58, 2.58, .14, .2, 27.55, 27.65, "flyh-front")
    box(m, -.49, .49, .15, .3, 25.98, 26.7, "flyh-front")
    slab_x(m, [(.4, 29.45), (.4, 29.75), (-.65, 29.75), (-.65, 29.6), (-.5, 29.45)], -3.12, 3.12, "flyh-front")
    # The balustrade on the cornice, in front of the bay
    box(m, -3.0, 3.0, -.65, -.5, 29.75, 29.88, "portland")
    box(m, -3.02, 3.02, -.66, -.49, 30.4, 30.52, "portland")
    for i in range(23):
        lathe(m, -2.86 + i * .26, -.575, [(29.88, .05), (30.0, .07), (30.2, .04), (30.4, .055)], "portland", sides=6)

    # The wall: niches through the first two storeys, the third floor's windows, the main cornice, the gable
    box(m, -3.09, 3.09, 0, .44, 29.5, Z1, "flyh-brick")
    niches = [(-2.75, -1.9, 35.9, .425), (1.9, 2.75, 35.9, .425)]
    _flyh_wall(m, -3.1, 3.1, Z1, niches, [(3.1, Z3), (-3.1, Z3)])
    for a0, a1, zs, rise in niches:            # the niche: banded brick at its back (the body's face at d .35), a stone shell
        box(m, a0 - .1, a1 + .1, -.1, .4, Z1 - .1, Z1 + .05, "portland")
        for k in range(2, 12):
            z0, z1 = max(BAND0 + k * PITCH, Z1 + .05), min(BAND0 + k * PITCH + BANDH, zs)
            if z1 - z0 > .06:
                box(m, a0, a1, .33, .35, z0, z1, "portland")
        outer = [(a0 - .12, zs)] + _flyh_arc(a0 - .12, a1 + .12, zs, rise + .12, 6) + [(a1 + .12, zs)]
        _flyh_slab(m, outer + [(a1 - .02, zs)] + _flyh_arc(a0 + .02, a1 - .02, zs, rise - .02, 6)[::-1] + [(a0 + .02, zs)], -.06, 0,
                   "portland")
        for u0, u1 in ((a0 - .1, a0), (a1, a1 + .1)):
            box(m, u0, u1, -.04, 0, Z1 + .05, zs, "portland")
    box(m, -3.09, 3.09, 0, .44, Z3, 37.9, "flyh-brick")
    third = [(-1.62, -.86, 39.5, .15), (-.38, .38, 39.5, .15), (.86, 1.62, 39.5, .15)]
    _flyh_wall(m, -3.1, 3.1, 37.9, third, [(3.1, ZC), (-3.1, ZC)])
    for a0, a1, zs, rise in third:
        _flyh_window(m, a0, a1, 37.9, zs, rise)
    slab_x(m, [(.45, ZC), (.45, Z4), (-.45, Z4), (-.45, 40.95), (-.3, 40.88), (-.3, 40.72), (-.15, 40.65), (-.15, ZC)],
           -3.15, 3.15, "portland")
    box(m, -2.99, 2.99, 0, .44, Z4, 41.6, "flyh-brick")
    fourth = [(-1.68, -.92, 43.2, .38), (-.38, .38, 43.2, .38), (.92, 1.68, 43.2, .38)]
    _flyh_wall(m, -3.0, 3.0, 41.6, fourth, [(3.0, ZS), (-3.0, ZS)])
    for a0, a1, zs, rise in fourth:
        _flyh_window(m, a0, a1, 41.6, zs, rise)
    for s in (-1, 1):
        box(m, *sorted((s * 2.72, s * 3.0)), -.06, 0, Z4, ZS, "portland")
    slab_x(m, [(.45, ZS), (.45, 44.4), (-.25, 44.4), (-.25, 44.25), (-.12, 44.18), (-.12, ZS)], -3.05, 3.05, "portland")
    for s in (-1, 1):                      # square pinnacles on the gable's shoulders
        lathe(m, s * 2.7, .05, [(44.4, .2), (44.62, .2), (44.66, .14), (45.3, .06), (45.5, .015)], "portland", sides=4)
    # The top stage: white stone banded red (the gable reads whiter than the front below), concave scrolled sides to the aedicule,
    # one round-headed window, a broken pediment and its finial
    box(m, -2.29, 2.29, 0, .44, 44.4, 44.9, "portland")
    side = [(2.3, 44.9), (2.0, 45.02), (1.7, 45.25), (1.45, 45.58), (1.25, 45.98), (1.18, ZT)]
    top = [(-.36, .36, 45.7, .36)]
    _flyh_wall(m, -2.3, 2.3, 44.9, top, side[1:] + [(-x, z) for x, z in side[:0:-1]], "portland")
    _flyh_window(m, -.36, .36, 44.9, 45.7, .36, mullion=False)
    edge = side[1:-1] + [(1.19, ZT - .04)]            # the scrolls' raised edge, stopping under the aedicule cornice
    _flyh_slab(m, [(x + .04, z) for x, z in edge] + [(x - .14, z) for x, z in edge[::-1]], -.05, .5, "portland")
    _flyh_slab(m, [(-x - .04, z) for x, z in edge[::-1]] + [(-x + .14, z) for x, z in edge], -.05, .5, "portland")
    zc = ZT + .25                                     # the aedicule cornice's top
    slab_x(m, [(.45, ZT), (.45, zc), (-.2, zc), (-.2, ZT + .12), (-.08, ZT + .06), (-.08, ZT)], -1.35, 1.35, "portland")
    for s in (-1, 1):
        _flyh_slab(m, [(s * 1.35, zc), (s * .32, zc), (s * .32, zc + .47), (s * 1.35, zc + .12)][::s], -.18, .3, "portland")
    box(m, -.22, .22, -.1, .3, zc, zc + .4, "portland")
    lathe(m, 0, .1, [(zc + .4, .14), (zc + .5, .14), (zc + .57, .08), (zc + .7, .12), (zc + .83, .08), (zc + 1.05, .02)], "portland",
          sides=8)

    # White bands on the brick, clear of the dressings
    win = lambda ops, sill: [(a0, a1, sill - .15, zs + rise + .2) for a0, a1, zs, rise in ops]
    blocks = (win(niches, Z1) + win(third, 37.9) + win(fourth, 41.6) + [(-1.62, 1.62, 29.0, 37.0), (-1.1, 1.1, 36.8, 38.25)])
    _flyh_bands(m, 30.52, ZC, lambda z: 3.1, blocks)
    _flyh_bands(m, Z4, ZS, lambda z: 2.72, blocks)
    side_z, side_a = [z for _, z in side], [a for a, _ in side]
    width = lambda z: next(side_a[i - 1] + (side_a[i] - side_a[i - 1]) * (z - side_z[i - 1]) / (side_z[i] - side_z[i - 1])
                           for i in range(1, len(side_z)) if z <= side_z[i] + 1e-9) if z > side_z[0] else 2.3
    _flyh_bands(m, 44.4, ZT - .05, lambda z: width(z) - .16, win(top, 44.9), "flyh-brick")

    # The canted bay through the first two storeys: stone, granite colonettes, a carved frieze, a cornice and the pediment over it
    bay = [(-.95, -.45), (.95, -.45), (1.55, .05), (-1.55, .05)]
    grow = lambda e: [(-.95 - e * .6, -.45 - e), (.95 + e * .6, -.45 - e), (1.55 + e * 1.3, .05 + e), (-1.55 - e * 1.3, .05 + e)]
    solid(m, [[(x, y, 29.75) for x, y in bay], [(x, y, 36.6) for x, y in bay]], "portland")
    solid(m, [[(x, y, z) for x, y in grow(.04)] for z in (33.0, 33.6)], "flyh-carve")
    solid(m, [[(x, y, z) for x, y in grow(.12)] for z in (36.6, 36.85)], "portland")
    for lights, z0, z1 in (((-.82, -.1), (.1, .82)), 30.85, 32.8), (((-.82, -.1), (.1, .82)), 33.95, 35.55):
        for a0, a1 in lights:
            arch = _flyh_arc(a0, a1, z1, (a1 - a0) / 2, 6) if z1 > 35 else []
            _flyh_slab(m, [(a0, z0), (a1, z0), (a1, z1)] + arch[::-1] + [(a0, z1)], -.47, -.3, "window-dark", True)
    for p0, p1 in ((bay[1], bay[2]), (bay[3], bay[0])):
        for z0, z1 in ((30.85, 32.8), (33.95, 35.7)):
            _flyh_panel(m, p0, p1, .15, .75, z0, z1, .02, .12, "window-dark", True)
    for x, y in ((-.95, -.45), (.95, -.45), (0, -.47)):
        lathe(m, x, y, [(29.74, .09), (30.0, .09), (30.08, .07), (36.45, .07), (36.62, .1)], "flyh-granite", sides=8)
    _flyh_slab(m, [(-1.0, 36.85), (1.0, 36.85), (0, 37.7)], -.5, .05, "portland")
    lathe(m, 0, -.25, [(37.62, .1), (37.75, .1), (37.85, .14), (38.0, .1), (38.15, .02)], "portland", sides=8)


def flying_horse(p):
    assert p["ways"] == [425013598], p["ways"]
    P = [tuple(v) for v in p["outline"]]
    i = max(range(4), key=lambda k: P[k][0] + P[k][1] + P[(k + 1) % 4][0] + P[(k + 1) % 4][1])   # the Oxford Street front (+x+y)
    (x0, y0), (x1, y1) = P[i], P[(i + 1) % 4]
    k = math.dist((x0, y0), (x1, y1))
    assert 6.0 < k < 6.4, k
    t = ((x1 - x0) / k, (y1 - y0) / k)
    n = (-t[1], t[0])                                     # into the building: left of the counter-clockwise front edge
    o = ((x0 + x1) / 2, (y0 + y1) / 2)
    Q = [((x - o[0]) * t[0] + (y - o[1]) * t[1], (x - o[0]) * n[0] + (y - o[1]) * n[1]) for x, y in P]   # front frame (a, d)
    base = p["ground_min"] - .3
    m = KitMesh()

    # The body: the front block to the eaves under the slate roof, the rear (a 2-3 storey right half, the saloon on the left)
    band = lambda d0, d1: clip(clip(Q, lambda q: q[1] - d0), lambda q: d1 - q[1])
    solid(m, [[(a, d, z) for a, d in band(.35, BACK)] for z in (base, EAVES)], "flyh-brick")
    rear = band(BACK, 30)
    right, left = clip(rear, lambda q: q[0] + .8), clip(rear, lambda q: -.8 - q[0])
    _flyh_solid(m, [[(a, d, z) for a, d in right] for z in (base - .02, 37.0)], "flyh-brick", "flyh-roof")
    _flyh_solid(m, [[(a, d, z) for a, d in left] for z in (base - .04, 30.3)], "flyh-brick", "flyh-roof")
    solid(m, [[(a, d, z) for a, d in ring] for z, ring in
              ((30.2, [(-3.3, 12.0), (-1.4, 12.0), (-1.4, 15.5), (-3.3, 15.5)]),
               (30.75, [(-3.3, 12.0), (-1.4, 12.0), (-1.4, 15.5), (-3.3, 15.5)]),
               (31.35, [(-2.6, 12.7), (-2.1, 12.7), (-2.1, 14.8), (-2.6, 14.8)]))], "window-light", True)   # the saloon's skylight
    rings = []
    for d in (.3, BACK - .01):
        aL, aR = _flyh_span(Q, d)
        rings.append([(aL, d, EAVES), (aR, d, EAVES), ((aL + aR) / 2, d, RIDGE)])
    _flyh_solid(m, rings, "flyh-brick", "slate")
    # Chimney stacks on the party walls (the right one is the DSM's top)
    for d0, d1, inset, top in ((2.7, 4.3, -.8, 47.95), (3.5, 4.5, .8, 46.0)):
        ends = [_flyh_span(Q, d)[1 if inset < 0 else 0] for d in (d0, d1)]
        wall = min(ends) if inset < 0 else max(ends)          # inside the skewed party wall at both ends
        a0, a1 = sorted((wall, wall + inset))
        box(m, a0, a1, d0, d1, 42.0, top, "flyh-brick")
        box(m, a0 - .06, a1 + .06, d0 - .06, d1 + .06, top, top + .18, "portland")
        for j in (1, 2):
            lathe(m, a0 + (a1 - a0) * j / 3, (d0 + d1) / 2, [(top + .18, .13), (top + .5, .11), (top + .55, .14)], "flyh-pot", sides=8)

    _flyh_front(m, base)
    m.verts = [(o[0] + a * t[0] + d * n[0], o[1] + a * t[1] + d * n[1], z) for a, d, z in m.verts]   # a rotation: windings kept
    return m


MODELS = {"flying-horse": flying_horse}
