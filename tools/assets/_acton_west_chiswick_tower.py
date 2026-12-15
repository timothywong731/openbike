"""Chiswick Tower, 389 Chiswick High Road at Chiswick roundabout (1966 office tower, re-clad; not listed; OSM way 4576696).

Seventeen storeys on an L plan: a 47 m slab parallel to the street with a 17 m wing running forward from its east end to Chiswick
High Road. Built here: the long faces in light grey spandrels with a louvre line under ribbon windows of blue-grey glass behind
1.5 m mullions; the two short ends (the slab's west end and the wing's street end) fully glazed in a silver curtain-wall grid;
a full-height light grey core strip with a column of small windows on the slab's south face (seen from Gunnersbury station) and
in the inner corner on its north face; the tall silver half-round stair drum at the wing's north-east corner; over the top storey
the dark grey plant screen with white ribs under a white overhanging coping, the core's plant room and the wing's plant box above
it and a slim mast to the DSM's top (77.7 m OD, one cell over the core); at the street end, round columns and a deep fascia over
the entrance; the low silver two-storey podium east of the wing (DSM 18 m OD) and the low round glazed pavilion in the inner
corner (OSM's circle; the DSM there is ground and scattered 12-20 m, so built single-storey). The concrete plinth goes down to the
sunken yard on the south-east (DTM 4.3 m OD). No lettering: the tenant's logo on the screen and the name on the fascia are left
blank. Heights from the survey (ground 10.1, roof screen to 74 m OD, OSM's 64.2 m above ground); storey rhythm, cladding and
plan from look-only photographs on Wikimedia Commons (Chiswick_Tower_389_Chiswick_High_Road_2024-05-08.jpg, "Chiswick Tower,
Gunnersbury from the Southwest.jpg", Chiswick Tower - geograph.org.uk - 7209137.jpg, BSI Tower, 389 Chiswick High Road -
geograph.org.uk - 4017062.jpg) and the LiDAR DSM (L plan, core plant over x -14..-7, wing plant box).

Survey frame: x across, y along the bearing (+y is Chiswick High Road), z metres OD.
"""
import math

from city_landmarks import along_edges, box, lathe, prism, rod
from urban import KitMesh

FINISH = {"chiswick-tower-glass": "4a6a8a", "chiswick-tower-clad": "d6d9da", "chiswick-tower-louvre": "8e9398",
          "chiswick-tower-silver": "b8bdc2", "chiswick-tower-band": "45494f", "chiswick-tower-white": "eceeee",
          "chiswick-tower-concrete": "a9a69e"}
INSCRIPTIONS = {}

GLASS, CLAD, LOUVRE = "chiswick-tower-glass", "chiswick-tower-clad", "chiswick-tower-louvre"
SILVER, BAND, WHITE, CONCRETE = "chiswick-tower-silver", "chiswick-tower-band", "chiswick-tower-white", "chiswick-tower-concrete"
GF = 10.1          # the ground at the street (survey ground 10.05)
STOREY = 3.55      # 17 storeys from GF to the top of the office floors
TOP = GF + 17 * STOREY       # 70.45: the plant screen starts here
SCREEN, COPE = 73.4, 74.0    # the plant screen and its coping (DSM edge 74 m OD)

# The tower's L, counter-clockwise, on OSM's outline: slab south face A-B, east face B-D (slab end and wing side in one plane),
# the wing's glazed street end D-E, the wing's west face E-G, the slab's north face G-H, the slab's glazed west end H-A
A, B, D, E, G, H = (-35.154, -17.726), (11.428, -19.168), (12.66, 17.80), (-4.202, 18.395), (-4.75, -2.08), (-34.583, -1.047)
TOWER = [A, B, D, E, G, H]
PODIUM = [(11.75, 1.5), (33.295, 0.779), (33.445, 4.287), (38.548, 4.138), (38.914, 16.882), (12.3, 17.55)]
DRUM = (12.55, 13.0, 3.4)    # the stair drum's centre and radius, on the east face near the street corner


def grow(poly, d):
    """A counter-clockwise polygon offset outward by d (mitred corners)."""
    out = []
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1, n2 = (by - ay, -(bx - ax)), (cy - by, -(cx - bx))
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + (n1[0] + n2[0]) * k, by + (n1[1] + n2[1]) * k))
    return out


def band(m, a, b, t0, t1, z0, z1, proud, depth, color, sheen=False):
    """A box on the face of the counter-clockwise edge a-b, from t0 to t1 metres along it, its outer face proud of the wall."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    t1 = length + t1 if t1 <= 0 else t1
    c = (t0 + t1) / 2
    off = proud - depth / 2
    cx, cy = a[0] + dx * c + dy * off, a[1] + dy * c - dx * off
    u, v = (t1 - t0) / 2, depth / 2
    prism(m, [(cx + i * dx * u + j * dy * v, cy + i * dy * u - j * dx * v) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))],
          z0, z1, color, sheen)


def chiswick_tower(p):
    m = KitMesh()
    base = p["ground_min"] - .3
    # Body: blue-grey glass behind everything, a concrete plinth to the sunken yard, the podium and the corner pavilion
    prism(m, TOWER, base, TOP, GLASS, True)
    prism(m, grow(TOWER, .15), base - .02, GF, CONCRETE)
    prism(m, PODIUM, base - .01, 18.0, SILVER)
    prism(m, grow(PODIUM, .25), 17.9, 18.4, WHITE)
    band(m, PODIUM[4], PODIUM[5], .6, -.6, 13.4, 17.3, .1, .3, GLASS, True)          # its glazed upper floor to the street
    band(m, PODIUM[4], PODIUM[5], .6, -.6, GF + .3, GF + 2.9, .08, .3, GLASS, True)  # and its ground floor
    arc = [tuple(v) for v in p["outline"][1:16]]                                  # OSM's circle, (-4.59, 7.05) round to (-13.25, -1.79)
    pavilion = arc + [(-13.0, -2.6), (-4.0, -2.6), (-4.0, 7.0)]
    prism(m, pavilion, base + .04, GF + 3.8, GLASS, True)
    prism(m, grow(pavilion, .3), GF + 3.7, GF + 4.2, WHITE)

    # Ribbon windows on the long faces: a light grey spandrel with a louvre line under each storey's window band
    ribbons = [(A, B, .4, -.4), (B, D, .4, -.4), (E, G, .4, -.6), (G, H, 7.6, -.4)]   # G-H starts past the inner-corner core
    south_core = (20.7, 28.0)                                                         # x -14.3..-7.0 along A-B
    for k in range(17):
        z = GF + k * STOREY
        for a, b, t0, t1 in ribbons:
            spans = [(t0, south_core[0]), (south_core[1], t1)] if a == A else [(t0, t1)]
            for s0, s1 in spans:
                band(m, a, b, s0, s1, z + .2, z + 1.75, .14, .4, CLAD)
                band(m, a, b, s0 + .05, s1 - .05, z + .25, z + .5, .2, .4, LOUVRE)
    keep = lambda pairs: (lambda mid, nrm: any(abs(mid[0] - (a[0] + b[0]) / 2) < .1 and abs(mid[1] - (a[1] + b[1]) / 2) < .1
                                               for a, b in pairs))
    along_edges(m, TOWER, 1.5, .05, .2, .07, GF + .1, TOP - .05, SILVER, margin=.5, keep=keep([(A, B), (B, D), (E, G), (G, H)]))
    # The glazed ends: a silver curtain-wall grid, transoms at each floor and mullions at 1.5 m, silver corner posts
    for a, b, z0 in ((D, E, GF + 5.4), (H, A, GF)):
        for k in range(17):
            z = GF + k * STOREY
            if z >= z0 - .1:
                band(m, a, b, .2, -.2, z - .08, z + .08, .1, .3, SILVER)
        along_edges(m, TOWER, 1.5, .04, .2, .08, z0, TOP - .05, SILVER, margin=.3, keep=keep([(a, b)]))
        band(m, a, b, -.3, .3, base + .05, TOP - .02, .2, .5, SILVER)                         # corner posts at either end
        band(m, a, b, math.dist(a, b) - .3, math.dist(a, b) + .3, base + .05, TOP - .02, .2, .5, SILVER)
    # Core strips: full-height light grey panels with a column of small windows
    for a, b, t0, t1 in ((A, B, south_core[0], south_core[1]), (G, H, -.35, 7.4)):
        band(m, a, b, t0, t1, GF + .05, TOP - .03, .22, .5, CLAD)
        mid = (t0 + t1) / 2
        for k in range(17):
            z = GF + k * STOREY
            band(m, a, b, mid - .45, mid + .45, z + 1.9, z + 2.9, .27, .3, "window-dark", True)
    # The stair drum at the wing's street corner, a dark slot of small windows beside it, up into the screen
    x, y, r = DRUM
    lathe(m, x, y, [(base + .03, r), (SCREEN + .2, r), (COPE - .05, r - .3)], SILVER, 16)
    box(m, 12.4, 13.15, 16.3, 17.65, GF + 5.4, TOP - .04, "window-dark", True)
    # The entrance on the street end: round columns under a deep silver fascia (the street is 19 m off: clear of the lane)
    n = 6
    for i in range(n):
        t = (i + .5) / n
        cx, cy = D[0] + (E[0] - D[0]) * t, D[1] + (E[1] - D[1]) * t
        lathe(m, cx, cy + .9, [(GF - .3, .45), (GF + 4.7, .45)], SILVER, 12)
    w = math.dist(D, E)
    band(m, D, E, -.6, w + .6, GF + 4.6, GF + 5.5, 1.6, 1.8, SILVER)
    band(m, D, E, -.4, w + .4, GF + 4.45, GF + 4.62, 1.45, 1.6, WHITE)

    # The plant screen: dark grey, white ribs every 3 m, a white coping overhanging 0.55 m
    screen = grow(TOWER, -.05)
    prism(m, screen, TOP - .1, SCREEN + .1, BAND)
    along_edges(m, screen, 3.0, .12, .45, .3, TOP + .05, SCREEN + .05, WHITE, margin=.8)
    prism(m, grow(TOWER, .55), SCREEN, COPE, WHITE)
    # Roof plant: the core's plant room over the slab, the wing's plant box, a mast to the DSM top
    box(m, -14.2, -7.0, -16.6, -3.2, COPE - .2, 75.3, BAND)
    box(m, -14.4, -6.8, -16.8, -3.0, 75.25, 75.55, WHITE)
    box(m, 2.5, 7.5, 6.5, 13.0, COPE - .2, 76.2, BAND)
    box(m, 2.3, 7.7, 6.3, 13.2, 76.15, 76.45, WHITE)
    rod(m, (-10.3, -8.0, 75.5), (-10.3, -8.0, 77.65), .12, SILVER, 6)
    return m


MODELS = {"chiswick-tower": chiswick_tower}
