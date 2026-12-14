"""St John the Divine, Kew Road, Richmond (Lewis Vulliamy 1831-36; Historic England 1194182, grade II).

The listing: Early Gothic Revival in yellow stock brick with stone dressings; the west end a pointed gable with low aisles, the
first bay with pinnacled flying buttresses, the gable topped by a spired bellcote; two-light traceried nave windows; the chancel
(Arthur Grove 1904-05) under its own steeper roof, parted from the nave by a bellcote. Pevsner: "craziest W spire and senseless
flying buttresses from the W porches up to the nave". Built here, on OSM's rectangle (the nave; the chancel beyond it is not
mapped): the brick nave under its low-pitched slate roof (DSM: eaves 17.7, ridge 21.1 m OD), stepped buttresses between six
bays of tall two-light windows, parapet gables with stone coping, octagonal corner turrets with spirelets, the great west window
between two blind lancets, the low arcaded west porch range with its gabled doorway and two pinnacled piers whose flying
buttresses climb to the west wall, and on the gable the square belfry: clock stage, louvred lancets under gablets, corner
pinnacles and the stone spire with its cross (DSM top 29.3 m OD within 0.5 m of the spire's axis; the cross the DSM misses
adds 0.6 m). On the east gable the small stone bellcote of the chancel junction. No lettering.
Proportions from the list entry and look-only photographs (Wikimedia Commons, after geograph 1954866 "West front of St John
the Divine" and 1954863 "Church of St John the Divine", both John Salmon, CC BY-SA 2.0; St_John's_Church,_Richmond.jpg).

Survey frame: x across, y along the bearing (+y is Kew Road), z metres OD. OSM's rectangle is turned 4.6 degrees in that frame:
the church is built in its own frame (u across, v along the nave, +v the west front on Kew Road) and turned into the survey's.
"""
import math

from city_landmarks import box, lathe, pointed, prism, slab_x, slab_y, solid
from urban import KitMesh

FINISH = {"sjd-stock": "a8936f", "sjd-dark": "6e6252", "sjd-bath": "dccaa0", "sjd-recess": "a39377", "sjd-louvre": "4a4541"}
GLASS = {"st-john-the-divine"}
INSCRIPTIONS = {}

BRICK, DARK, STONE, RECESS, LOUVRE = "sjd-stock", "sjd-dark", "sjd-bath", "sjd-recess", "sjd-louvre"
HALF = 7.4                 # the nave walls, u = +-7.4 (DSM eaves band u -7..8)
WEST, EAST = 13.6, -13.6   # the gable walls' outer faces (OSM's short edges)
EAVES, RIDGE, APEX = 17.7, 21.1, 21.9   # wall head and ridge (DSM), the gable parapets' apex
BELFRY = 12.6              # the belfry's centre on the west gable (DSM spire peak at v 12-14)
TIP = 29.3                 # the spire's tip (DSM 29.3 m OD); its cross to 29.9


def lancet(a, b, z0, zs, za, n=4):
    """A pointed opening's outline in its wall's plane: (s, z) from the foot (z0) through the springing (zs) to the apex (za)."""
    return [(a, z0), (b, z0), (b, zs)] + pointed(a, b, zs, za, n)[::-1] + [(a, zs)]


def west(m, pts, v0, v1, color, sheen=False):
    """An outline in u-z on a face square to v (the gables)."""
    solid(m, [[(u, v0, z) for u, z in pts], [(u, v1, z) for u, z in pts]], color, sheen)


def side(m, pts, u0, u1, color, sheen=False):
    """An outline in v-z on a face square to u (the side walls)."""
    solid(m, [[(u0, v, z) for v, z in pts], [(u1, v, z) for v, z in pts]], color, sheen)


def window(m, s, face, out, a, b, z0, zs, za, lights):
    """A traceried window: stone surround, glass, mullions. face(m, pts, d0, d1, ...) draws on the wall at depth s, out = +-1."""
    face(m, lancet(a - .22, b + .22, z0 - .2, zs, za + .3), s - .12 * out, s + .07 * out, STONE)
    face(m, lancet(a, b, z0, zs, za), s - .1 * out, s + .11 * out, "window-dark", True)
    w = (b - a) / lights
    for i in range(1, lights):
        c = a + w * i
        face(m, [(c - .07, z0 + .03), (c + .07, z0 + .03), (c + .07, zs + .5), (c - .07, zs + .5)], s - .08 * out, s + .15 * out, STONE)


def belfry(m):
    """The bellcote spire: clock stage, tall louvred lancets under four gablets, corner pinnacles, the octagonal stone spire, the
    cross (slender, after the photographs: the louvre stage half again as tall as it is wide, the spire as tall as the belfry)."""
    c, h = BELFRY, 1.25
    box(m, -h, h, c - h, c + h, 19.8, 24.9, DARK)
    box(m, -h - .1, h + .1, c - h - .1, c + h + .1, 21.85, 22.05, STONE)
    box(m, -h - .14, h + .14, c - h - .14, c + h + .14, 24.75, 25.0, STONE)
    m.beam((0, c + h - .05, 21.0), (0, c + h + .08, 21.0), .52, STONE, 12)       # the clock towards Kew Road
    m.beam((0, c + h, 21.0), (0, c + h + .12, 21.0), .42, "ink", 12)
    for k in (-1, 1):
        f = c + k * h
        west(m, lancet(-.56, .56, 22.2, 24.0, 24.75), f - .06 * k, f + .06 * k, STONE)
        west(m, lancet(-.42, .42, 22.3, 24.0, 24.6), f - .05 * k, f + .1 * k, LOUVRE)
        west(m, [(-1.1, 24.7), (1.1, 24.7), (0, 25.95)], f - .3 * k, f + .12 * k, STONE)     # gablet
        side(m, lancet(c - .56, c + .56, 22.2, 24.0, 24.75), k * h - .06 * k, k * h + .06 * k, STONE)
        side(m, lancet(c - .42, c + .42, 22.3, 24.0, 24.6), k * h - .05 * k, k * h + .1 * k, LOUVRE)
        side(m, [(c - 1.1, 24.7), (c + 1.1, 24.7), (c, 25.95)], k * h - .3 * k, k * h + .12 * k, STONE)
        for j in (-1, 1):
            box(m, k * h - .22, k * h + .22, c + j * h - .22, c + j * h + .22, 19.75, 25.4, DARK)
            lathe(m, k * h, c + j * h, [(25.4, .34), (25.6, .34), (25.6, .24), (26.9, .02)], STONE, sides=4)
    lathe(m, 0, c, [(24.95, 1.08), (25.3, 1.08), (25.3, .98), (26.6, .74), (26.6, .8), (26.78, .8), (26.78, .72), (TIP, .035)],
          STONE)
    box(m, -.05, .05, c - .05, c + .05, 29.1, 29.9, STONE)
    box(m, -.22, .22, c - .04, c + .04, 29.55, 29.66, STONE)


def turret(m, u, v, top):
    """An octagonal corner turret with a moulded head and a spirelet."""
    lathe(m, u, v, [(6.7, .98), (7.9, .98), (8.15, .84), (top - 3.9, .84)], BRICK)
    lathe(m, u, v, [(top - 3.95, 1.0), (top - 3.45, 1.0), (top - 3.45, .76), (top, .03)], STONE)


def pier(m, u, v, top):
    """A square pier with a weathered head and a crocketless pinnacle."""
    box(m, u - .34, u + .34, v - .34, v + .34, 6.7, top, BRICK)
    lathe(m, u, v, [(top - .05, .5), (top + .25, .5), (top + .25, .36), (top + 2.3, .03)], STONE, sides=4)


def church(p):
    g0 = p["ground_min"] - .1
    m = KitMesh()
    (x2, y2), (x3, y3) = p["outline"][2], p["outline"][3]
    t = math.atan2(x3 - x2, y3 - y2)                      # the long side's turn from the survey's y
    ct, st = math.cos(t), math.sin(t)
    plinth = [(x * ct - y * st, x * st + y * ct) for x, y in p["outline"]]
    prism(m, plinth, g0, p["ground"] + .2, "stone-dark")                                 # OSM's whole rectangle

    # the nave: walls, eaves cornice, low slate roof between parapet gables with stone coping
    box(m, -HALF, HALF, EAST, WEST, g0 + .04, EAVES, BRICK)
    for k in (-1, 1):
        box(m, k * HALF - .18, k * HALF + .18, EAST + .1, WEST - .1, 17.25, 17.62, STONE)
    slab_y(m, [(-HALF - .4, 17.55), (HALF + .4, 17.55), (HALF + .4, 17.75), (0, RIDGE), (-HALF - .4, 17.75)], EAST + .6, WEST - .6,
           "slate")
    gable = [(-HALF - .12, 17.2), (HALF + .12, 17.2), (HALF + .12, 18.2), (0, APEX), (-HALF - .12, 18.2)]
    coping = [(-HALF - .2, 18.05), (-HALF - .2, 18.4), (0, APEX + .22), (HALF + .2, 18.4), (HALF + .2, 18.05), (0, APEX - .12)]
    for k, end in ((1, WEST), (-1, EAST)):
        west(m, gable, end - .7 * k, end + .08 * k, BRICK)
        west(m, coping, end - .76 * k, end + .16 * k, STONE)
        for u in (-HALF, HALF):
            turret(m, u, end, 23.0 if k > 0 else 21.65)

    # six bays a side: stepped buttresses and tall two-light windows
    pitch = (WEST - EAST) / 6
    for k in (-1, 1):
        w = k * HALF
        for i in range(1, 6):
            v = EAST + i * pitch
            slab_y(m, [(w - .1 * k, g0 + .08), (w + 1.3 * k, g0 + .08), (w + 1.3 * k, 10.8), (w + .8 * k, 11.5), (w + .8 * k, 15.4),
                       (w - .1 * k, 16.4)], v - .38, v + .38, BRICK)
        for i in range(6):
            v = EAST + (i + .5) * pitch
            window(m, w, side, k, v - .78, v + .78, 9.6, 14.6, 16.3, 2)

    # the west front: the great window between blind lancets
    window(m, WEST + .08, west, 1, -1.45, 1.45, 11.9, 17.1, 19.2, 3)
    m.beam((0, WEST + .02, 18.15), (0, WEST + .24, 18.15), .42, STONE, 8)         # the tracery's roundel
    for u in (-3.2, 3.2):
        west(m, lancet(u - .55, u + .55, 12.3, 16.0, 17.0), WEST - .1, WEST + .07, STONE)
        west(m, lancet(u - .38, u + .38, 12.45, 16.0, 16.75), WEST - .08, WEST + .1, RECESS)
    # the east gable: the chancel arch's window and the junction bellcote
    window(m, EAST - .08, west, -1, -1.6, 1.6, 11.0, 16.8, 19.0, 3)
    box(m, -.72, .72, EAST - .14, EAST + .62, 21.0, 23.0, STONE)
    for k in (-1, 1):
        west(m, lancet(-.34, .34, 21.5, 22.3, 22.75), EAST + .24 + k * .4, EAST + .24 + k * .42, LOUVRE)
    west(m, [(-.86, 22.9), (.86, 22.9), (0, 23.85)], EAST - .2, EAST + .68, STONE)
    box(m, -.05, .05, EAST + .19, EAST + .29, 23.6, 24.35, STONE)
    box(m, -.2, .2, EAST + .2, EAST + .28, 24.0, 24.1, STONE)

    # the low west porch range: blind arcade, coped parapet, the gabled doorway, pinnacled piers and their flying buttresses
    front = WEST + 1.85
    box(m, -5.0, 5.0, WEST - .2, front, g0 + .02, 10.4, BRICK)
    box(m, -5.1, 5.1, WEST - .25, front + .1, 10.25, 10.72, STONE)
    for k in (-1, 1):
        for c in (2.55, 3.45, 4.35):
            west(m, lancet(k * c - .4, k * c + .4, 7.5, 9.0, 9.7), front - .1, front + .06, STONE)
            west(m, lancet(k * c - .28, k * c + .28, 7.6, 9.0, 9.5), front - .08, front + .1, RECESS)
        u = k * 4.75
        pier(m, u, front, 12.6)
        slab_x(m, [(front - .1, 11.6), (front - .1, 12.45), (WEST - .1, 16.7), (WEST - .1, 15.7), (WEST + .6, 13.9),
                   (front - .6, 12.2)], u - .16, u + .16, STONE)
        pier(m, k * 1.95, front + .55, 11.6)
    door = front + .75
    box(m, -1.75, 1.75, WEST, door, g0 + .06, 11.2, STONE)
    west(m, [(-1.9, 11.0), (1.9, 11.0), (0, 13.3)], WEST + .05, door + .1, STONE)
    west(m, lancet(-1.15, 1.15, g0 + .1, 9.0, 10.5), door - .1, door + .05, RECESS)
    west(m, lancet(-.85, .85, g0 + .12, 9.0, 10.05), door - .08, door + .09, "wood-dark")
    box(m, -.06, .06, door - .25, door - .13, 13.1, 14.0, STONE)
    box(m, -.25, .25, door - .24, door - .14, 13.6, 13.72, STONE)

    belfry(m)
    m.verts = [(u * ct + v * st, -u * st + v * ct, z) for u, v, z in m.verts]
    return m


MODELS = {"st-john-the-divine": church}
