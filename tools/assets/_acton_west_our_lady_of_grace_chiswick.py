"""Our Lady of Grace and St Edward, Chiswick High Road (John Kelly of Kelly & Birchall, 1886; bell tower 1930 to Giles Gilbert
Scott's revised design; Historic England 1096073, grade II). The presbytery beside it (1358691) is not part of this model.

The listing: a basilica in the Italian Renaissance manner in dark red brick with rubbed and moulded brick and terracotta. The
street front (the liturgical west, facing Chiswick High Road) has a continuous five-bay lower storey, the three nave bays projecting
slightly, paired Corinthian pilasters between blind windows, the central doorway under a deep segmental pediment with set-back
panelled doors, and a deep coved entablature that runs round the whole church; above it the nave's front has a central window
between two narrow round-arched niches, corner pilasters and a shallow pediment with an oculus. The aisles' roofs hide behind the
entablature's parapet; the clerestory has seven bays a side between single pilasters; the main roof is pantiled with ventilators.
The bell tower (brown brick, three stages) stands at the liturgical north-east corner, here the south-east, beyond the stepped east
aisle: a deep plinth whose cornice joins the church's, a tall shaft with corner pilasters, slit stair lights and cross-framed
windows near its head, an open belfry with a wide round-headed arch to each face and a low pyramidal roof. The list entry records
only one inscription, the war memorial plaque at the tower's foot (not on the street front): no lettering.
Proportions from the list entry, the EA 1 m DSM (aisles 13 m OD, nave ridge 20-21 m OD, the tower's apex 32.65 m OD at the
south-east corner) and the look-only photograph Chiswick_Catholic_Church,_W4_-_geograph.org.uk_-_879891.jpg (Wikimedia Commons,
CC BY-SA 2.0). OSM's outline also takes in a yard east of the aisle under the tower (the DSM's ground there): a low walled yard.

Survey frame: x across, y along the bearing (+y is Chiswick High Road), z metres OD. OSM's outline is turned 2.1 degrees in that
frame: the church is built in its own frame (u across, v along the nave, +v the street front) and turned into the survey's.
"""
import math

from city_landmarks import box, lathe, prism, slab_y, solid
from urban import KitMesh

FINISH = {"olg-brick": "8c3729", "olg-rubbed": "a9533f", "olg-dress": "b36c52", "olg-panel": "772f24", "olg-tower": "7d4c3c",
          "olg-tile": "a4553a", "olg-void": "2e2523", "olg-plinth": "6a2f23"}
GLASS = {"our-lady-of-grace-chiswick"}
INSCRIPTIONS = {}

BRICK, RUBBED, DRESS, PANEL, TOWER, TILE, VOID, PLINTH = ("olg-brick", "olg-rubbed", "olg-dress", "olg-panel", "olg-tower",
                                                          "olg-tile", "olg-void", "olg-plinth")
GLAZE = "window-dark"
C, NW, NE = -1.3, -6.0, 3.4          # the nave's axis and clerestory walls (DSM nave band u -6..3.5, ridge at u -1.3)
FRONT, BACK = 16.2, -13.5            # the street front and the east end
BAYS = (-6.2, -3.6, 1.0, 3.6)        # the front's pilaster pairs: aisle | narrow bay | door bay | narrow bay | aisle
TU, TV, TH = 10.35, -10.9, 2.15      # the tower's centre and half side (DSM peak at survey x 10.8, y -10.6)
# the lower storey, aisles and nave together (CCW): the projecting nave bays at the front, the stepped east aisle, the tower's corner
LOWER = [(-8.91, BACK), (8.3, BACK), (8.3, -8.85), (9.19, -8.85), (9.19, -3.6), (12.95, -3.6), (12.95, -1.37), (10.9, -1.37),
         (10.9, 7.44), (9.19, 7.44), (9.19, FRONT), (BAYS[3], FRONT), (BAYS[3], FRONT + .25), (BAYS[0], FRONT + .25),
         (BAYS[0], FRONT), (-8.91, FRONT), (-8.91, -1.85)]
WING = [(-14.3, -1.85), (-13.98, -12.85), (-8.8, -12.75), (-8.8, -1.85)]   # the lower south-west range (DSM 12 m OD)
YARD = (9.1, 12.9, -8.95, -3.5)


def grow(pts, d):
    """A counter-clockwise polygon grown outward by d (mitred corners)."""
    out = []
    for i, (px, py) in enumerate(pts):
        (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % len(pts)]
        l1, l2 = math.hypot(px - ax, py - ay), math.hypot(bx - px, by - py)
        n1 = ((py - ay) / l1, -(px - ax) / l1)
        n2 = ((by - py) / l2, -(bx - px) / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((px + (n1[0] + n2[0]) * k, py + (n1[1] + n2[1]) * k))
    return out


def band(m, pts, d, z0, z1, color):
    prism(m, grow(pts, d), z0, z1, color)


def arched(a, b, z0, zs, n=6):
    """A round-headed opening's outline (s, z): from the sill (z0) to the springing (zs) and a half circle over it."""
    r = (b - a) / 2
    return [(a, z0), (b, z0)] + [(a + r + r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def face_v(m, pts, v0, v1, color, sheen=False):
    """An outline in u-z on a face square to v."""
    solid(m, [[(u, v0, z) for u, z in pts], [(u, v1, z) for u, z in pts]], color, sheen)


def face_u(m, pts, u0, u1, color, sheen=False):
    """An outline in v-z on a face square to u."""
    solid(m, [[(u0, v, z) for v, z in pts], [(u1, v, z) for v, z in pts]], color, sheen)


def on_edge(m, a, b, s, half, proud, z0, z1, color, sheen=False):
    """A box on the wall a->b (CCW, outward to its right) centred s along it, half wide, its face proud of the wall."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    nx, ny = dy, -dx
    c = (a[0] + dx * s, a[1] + dy * s)
    quad = [(c[0] + dx * p + nx * q, c[1] + dy * p + ny * q) for p, q in ((-half, -.15 - proud), (half, -.15 - proud), (half, proud), (-half, proud))]
    prism(m, quad, z0, z1, color, sheen)


def blind(m, a, b, s, half, z0, z1):
    """A blind window: rubbed brick surround, sunk brick panel, a moulded hood."""
    on_edge(m, a, b, s, half + .18, .06, z0 - .2, z1 + .15, RUBBED)
    on_edge(m, a, b, s, half, .09, z0, z1, PANEL)
    on_edge(m, a, b, s, half + .32, .16, z1 + .1, z1 + .32, DRESS)


def aisle_walls(m, g0):
    """Single pilasters and blind windows along the lower storey's sides and east end (not the front, the tower, the yard)."""
    covered = [[(8.2, -13.1), (12.5, -13.1), (12.5, -8.7), (8.2, -8.7)],
               [(YARD[0], YARD[2]), (YARD[1], YARD[2]), (YARD[1], YARD[3]), (YARD[0], YARD[3])], WING]
    for i, a in enumerate(LOWER):
        b = LOWER[(i + 1) % len(LOWER)]
        length = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / length, -(b[0] - a[0]) / length
        mid = ((a[0] + b[0]) / 2 + nx * .4, (a[1] + b[1]) / 2 + ny * .4)
        if length < 2.5 or ny > .9 or any(inside(mid, q) for q in covered):
            continue
        n = max(1, round(length / 4.2))
        pitch = (length - .6) / n
        for j in range(n + 1):
            on_edge(m, a, b, .3 + j * pitch, .22, .1, g0 + .12, 11.22, RUBBED)
        for j in range(n):
            if pitch > 1.9:
                blind(m, a, b, .3 + (j + .5) * pitch, min(.7, pitch / 2 - .55), 7.5, 10.3)


def inside(p, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def street_front(m, g0, ground):
    """The lower storey's five bays: paired pilasters, blind windows, the doorway under its segmental pediment, the steps."""
    proj = FRONT + .25
    face = lambda u: proj if BAYS[0] <= u <= BAYS[3] else FRONT
    for u in [-8.91 + .37, 9.19 - .37] + [b + k * .32 for b in BAYS for k in (-1, 1)]:
        f = face(u)
        box(m, u - .21, u + .21, f - .22, f + .12, g0 + .1, 10.9, RUBBED)
        box(m, u - .3, u + .3, f - .3, f + .2, 10.85, 11.25, DRESS)                    # the capital
        box(m, u - .27, u + .27, f - .27, f + .17, g0 + .05, ground + .55, PLINTH)      # the base
    for lo, hi in ((-8.91 + .5, BAYS[0] - .5), (BAYS[0] + .5, BAYS[1] - .5), (BAYS[2] + .5, BAYS[3] - .5), (BAYS[3] + .5, 9.19 - .5)):
        mid = (lo + hi) / 2
        blind(m, (20, face(mid)), (-20, face(mid)), 20 - mid, min(.85, (hi - lo) / 2 - .3), 7.5, 10.3)
    # the doorway: moulded jambs and head, set-back double doors, the deep segmental pediment and its boss
    for k in (-1, 1):
        box(m, C + k * .95 - .2, C + k * .95 + .2, proj - .12, proj + .18, g0 + .1, 9.5, DRESS)
    box(m, C - 1.35, C + 1.35, proj - .14, proj + .21, 9.2, 9.62, DRESS)
    box(m, C - .75, C + .75, proj - .16, proj + .03, ground + .4, 9.22, "wood-dark")
    box(m, C - .03, C + .03, proj, proj + .05, ground + .45, 9.15, "ink")
    arc = [(C + 1.8 * math.cos(math.pi * i / 8), 9.95 + .6 * math.sin(math.pi * i / 8)) for i in range(9)]
    face_v(m, [(C - 1.8, 9.6), (C + 1.8, 9.6)] + arc, proj - .2, proj + .45, DRESS)
    m.beam((C, proj + .4, 10.05), (C, proj + .52, 10.05), .26, RUBBED, 8)
    box(m, C - 2.3, C + 2.3, proj - .1, proj + .9, g0 + .02, ground + .2, "stone-dark")      # the steps
    box(m, C - 2.0, C + 2.0, proj - .18, proj + .5, g0 + .03, ground + .4, "stone-dark")


def entablature(m, pts, base):
    """The deep coved entablature: frieze, cove, cornice, parapet (base the frieze's foot)."""
    band(m, pts, .05, base, base + .72, RUBBED)
    solid(m, [[(x, y, base + .65) for x, y in grow(pts, .1)], [(x, y, base + 1.3) for x, y in grow(pts, .55)]], DRESS)
    band(m, pts, .6, base + 1.25, base + 1.6, DRESS)
    band(m, pts, .02, base + 1.55, base + 1.95, BRICK)


def nave(m):
    """The clerestory: seven bays a side between single pilasters, its entablature, the pantiled roof and ventilators; the front's
    window, niches, corner pilasters and the shallow pediment with its oculus."""
    v0, v1 = BACK + .3, FRONT + .1
    clere = [(NW, v0), (NE, v0), (NE, v1), (NW, v1)]
    prism(m, clere, 12.6, 18.5, BRICK)
    band(m, clere, .05, 17.9, 18.55, RUBBED)
    band(m, clere, .25, 18.5, 18.7, DRESS)
    band(m, clere, .45, 18.65, 18.95, DRESS)
    pitch = (v1 - v0) / 7
    for k, u in ((-1, NW), (1, NE)):
        for j in range(8):
            v = v0 + .3 + j * (pitch - .6 / 7)
            box(m, u - .1, u + .1, v - .22, v + .22, 13.1, 17.9, RUBBED)
        for j in range(7):
            v = v0 + (j + .5) * pitch
            box(m, *sorted((u - .2 * k, u + .06 * k)), v - .78, v + .78, 13.55, 17.45, DRESS)
            box(m, *sorted((u - .15 * k, u + .09 * k)), v - .58, v + .58, 13.75, 17.25, GLAZE, True)
    # the front: corner pilasters, the central window between round-arched niches, the pediment and oculus
    for u in (NW + .3, NE - .3):
        box(m, u - .28, u + .28, v1 - .1, v1 + .12, 13.15, 17.92, RUBBED)
    box(m, C - 1.1, C + 1.1, v1 - .1, v1 + .06, 13.7, 17.15, DRESS)
    box(m, C - .85, C + .85, v1 - .14, v1 + .09, 13.95, 16.9, GLAZE, True)
    box(m, C - 1.25, C + 1.25, v1 - .18, v1 + .18, 17.1, 17.35, DRESS)
    box(m, C - .04, C + .04, v1, v1 + .12, 13.97, 16.88, DRESS)
    box(m, C - .83, C + .83, v1 + .01, v1 + .13, 15.95, 16.05, DRESS)
    for s in (C - 2.75, C + 2.75):
        face_v(m, arched(s - .55, s + .55, 13.95, 16.45), v1 - .1, v1 + .06, DRESS)
        face_v(m, arched(s - .38, s + .38, 14.1, 16.45), v1 - .14, v1 + .09, VOID)
    face_v(m, [(NW - .1, 18.88), (NE + .1, 18.88), (C, 20.8)], v1 - .4, v1 + .05, BRICK)
    face_v(m, [(NW - .52, 18.85), (NW - .52, 19.12), (C, 21.15), (NE + .52, 19.12), (NE + .52, 18.85), (C, 20.88)], v1 - .3, v1 + .5,
           DRESS)
    m.beam((C, v1 - .1, 19.75), (C, v1 + .14, 19.75), .5, DRESS, 12)
    m.beam((C, v1 - .05, 19.75), (C, v1 + .2, 19.75), .32, GLAZE, 12)
    # the pantiled roof behind the pediment, with its ridge ventilators
    slab_y(m, [(NW - .5, 18.9), (NE + .5, 18.9), (NE + .5, 19.0), (C, 20.75), (NW - .5, 19.0)], BACK + .1, v1 - .2, TILE)
    box(m, C - .12, C + .12, BACK + .15, v1 - .3, 20.6, 20.86, PLINTH)
    for v in (12.5, -9.5):
        box(m, C - .38, C + .38, v - .38, v + .38, 20.4, 21.3, BRICK)
        box(m, C - .5, C + .5, v - .5, v + .5, 21.25, 21.45, DRESS)


def tower(m, g0):
    """The bell tower: plinth and cornice at the church's entablature, the shaft with corner pilasters, slit lights and cross-framed
    windows, the string course, the open belfry's round-headed arches, the cornice and the low pyramidal roof (DSM apex 32.65)."""
    sq = lambda h: [(TU - h, TV - h), (TU + h, TV - h), (TU + h, TV + h), (TU - h, TV + h)]
    prism(m, sq(TH), g0 + .06, 12.2, TOWER)
    entablature(m, sq(TH), 11.25)
    prism(m, sq(2.0), 12.9, 26.35, TOWER)
    for su in (-1, 1):
        for sv in (-1, 1):
            u0, u1 = sorted((TU + su * 1.45, TU + su * 2.12))
            v0, v1 = sorted((TV + sv * 1.45, TV + sv * 2.12))
            box(m, u0, u1, v0, v1, 13.0, 26.3, TOWER)
    sides = [(TV + 2.0, 1, "v"), (TV - 2.0, -1, "v"), (TU + 2.0, 1, "u"), (TU - 2.0, -1, "u")]
    for f, k, axis in sides:
        lo, hi = sorted((f - .1 * k, f + .04 * k))
        lo2, hi2 = sorted((f - .13 * k, f + .08 * k))
        lo3, hi3 = sorted((f - .16 * k, f + .1 * k))
        c = TU if axis == "v" else TV
        draw = face_v if axis == "v" else face_u
        draw(m, [(c - .55, 23.4), (c + .55, 23.4), (c + .55, 25.6), (c - .55, 25.6)], lo, hi, GLAZE, True)
        draw(m, [(c - .07, 23.42), (c + .07, 23.42), (c + .07, 25.58), (c - .07, 25.58)], lo2, hi2, DRESS)
        draw(m, [(c - .53, 24.6), (c + .53, 24.6), (c + .53, 24.74), (c - .53, 24.74)], lo3, hi3, DRESS)
        draw(m, [(c - .75, 25.6), (c + .75, 25.6), (c + .75, 25.82), (c - .75, 25.82)], lo3, hi3, DRESS)
        for z in (15.0, 18.2, 21.0):
            s = c + (.6 if (z > 17) == (k > 0) else -.6)
            draw(m, [(s - .1, z), (s + .1, z), (s + .1, z + 1.1), (s - .1, z + 1.1)], lo, hi, VOID)
    band(m, sq(2.0), .25, 26.25, 26.65, DRESS)
    prism(m, sq(2.0), 26.55, 30.25, TOWER)
    for f, k, axis in sides:
        c = TU if axis == "v" else TV
        draw = face_v if axis == "v" else face_u
        draw(m, arched(c - 1.05, c + 1.05, 26.85, 28.95), *sorted((f - .1 * k, f + .04 * k)), DRESS)
        draw(m, arched(c - .82, c + .82, 27.0, 28.95), *sorted((f - .13 * k, f + .07 * k)), VOID)
        draw(m, [(c - 1.3, 28.8), (c + 1.3, 28.8), (c + 1.3, 28.98), (c - 1.3, 28.98)], *sorted((f - .16 * k, f + .1 * k)), DRESS)
    band(m, sq(2.0), .2, 30.15, 30.45, DRESS)
    band(m, sq(2.0), .42, 30.4, 30.62, DRESS)
    lathe(m, TU, TV, [(30.58, 2.5 * math.sqrt(2)), (30.72, 2.5 * math.sqrt(2)), (32.62, .08)], TILE, sides=4)
    box(m, TU - .04, TU + .04, TV - .04, TV + .04, 32.5, 32.66, "lead-dark")


def church(p):
    g0, ground = p["ground_min"] - .1, p["ground"]
    m = KitMesh()
    (x2, y2), (x3, y3) = p["outline"][12], p["outline"][11]
    t = math.atan2(x3 - x2, y3 - y2)                    # the west aisle wall's turn from the survey's y
    ct, st = math.cos(t), math.sin(t)
    outline = [(x * ct - y * st, x * st + y * ct) for x, y in p["outline"]]
    prism(m, grow(outline, .1), g0, ground + .3, PLINTH)                                # the moulded plinth on OSM's outline

    prism(m, LOWER, g0 + .04, 12.0, BRICK)
    entablature(m, LOWER, 11.2)
    street_front(m, g0, ground)
    aisle_walls(m, g0)
    nave(m)
    tower(m, g0)

    # the lower south-west range and the walled yard east of the aisle
    prism(m, WING, g0 + .05, 11.6, BRICK)
    band(m, WING, .2, 11.5, 11.85, DRESS)
    prism(m, WING, 11.8, 12.05, BRICK)
    for s in (2.4, 5.5, 8.6):
        on_edge(m, WING[0], WING[1], s, .6, .06, 8.0, 10.2, GLAZE, True)
    u0, u1, v0, v1 = YARD
    box(m, u0, u1, v0, v1, g0 + .07, ground + 2.6, BRICK)
    box(m, u0 - .05, u1 + .05, v0 - .05, v1 + .05, ground + 2.55, ground + 2.75, DRESS)

    m.verts = [(u * ct + v * st, -u * st + v * ct, z) for u, v, z in m.verts]
    return m


MODELS = {"our-lady-of-grace-chiswick": church}
