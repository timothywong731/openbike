"""Park Tower Knightsbridge (Richard Seifert, 1973; not listed), OSM way 300351504: a 16-storey round hotel tower of pale
granite-aggregate concrete whose face is a honeycomb of projecting bay windows, one per room, on a single-storey podium.
Original geometry from albert_bridge_survey.json (OSM outline, EA LiDAR heights) and look-only CC photographs (content/landmarks/
SOURCES.md). The DSM puts the drum's centre at (-2, -4.5) in the survey frame, 19 m to the bay faces, its roof at 65 m OD and
a ring of roof plant to 70-72 m OD; the podium roof reads 14-16 m OD with rooflights to 19 m on the Knightsbridge side.
"""
import math

from city_landmarks import lathe, obox
from urban import KitMesh

FINISH = {"ptk-concrete": "c9c2b6", "ptk-skirt": "6e6a66", "ptk-fascia": "45464a", "ptk-glass": "4e5c66",
          "ptk-side": "5f6c74", "ptk-granite": "bdb5a8", "ptk-plant": "9d978f"}
GLASS = {"park-tower-knightsbridge"}
INSCRIPTIONS = {}

CX, CY = -2.0, -4.5          # the drum's centre (DSM)
COLUMNS, STOREYS = 18, 16    # bay columns round the drum (photos), storeys of rooms (survey levels)
WALL = 17.85                 # the drum wall's apothem; bay faces at WALL + DEPTH
DEPTH, BACK, FACE = 1.3, 2.2, 1.6   # a bay's projection, half-width at the wall, half-width at its face
PODIUM, BAYS, ROOF = 15.0, 19.0, 65.0
FLOOR = (ROOF - 1.1 - BAYS) / STOREYS  # 2.81 m, under a plain band at the top (photos)


def sheen(m, base, faces):
    """Mark faces (indices from base) for the glass material: KitMesh.add takes one sheen flag per call."""
    for i in faces:
        m.finishes[base + i] = (m.finishes[base + i][0], True)


def column(m, a):
    """One column of bays at angle a: per storey a dark soffit sloping out from the wall, a pale sill, the glazed bay (front and
    angled side lights) and a pale roof sloping back to the wall, where the next soffit starts."""
    n, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    at = lambda nn, tt, z: (CX + nn * n[0] + tt * t[0], CY + nn * n[1] + tt * t[1], z)
    thin = lambda z: [at(WALL - .3, -BACK, z), at(WALL + .06, -BACK + .05, z), at(WALL + .06, BACK - .05, z), at(WALL - .3, BACK, z)]
    full = lambda z: [at(WALL - .3, -BACK, z), at(WALL + DEPTH, -FACE, z), at(WALL + DEPTH, FACE, z), at(WALL - .3, BACK, z)]
    rings, colors, glass = [thin(BAYS - .7)], ["ptk-skirt"], []
    for s in range(STOREYS):
        z = BAYS + s * FLOOR
        rings += [full(z + .85), full(z + 1.05), full(z + 2.6), thin(z + FLOOR)]
        glass += [1 + 4 * (4 * s + 2) + k for k in range(3)]
        colors += ["ptk-skirt"] * 4 + ["ptk-concrete"] * 4 + ["ptk-side", "ptk-glass", "ptk-side", "ptk-concrete"] + ["ptk-concrete"] * 4
    base = len(m.finishes)
    m.profile(rings, colors + ["ptk-concrete"])
    sheen(m, base, glass)


def park_tower(p):
    m = KitMesh()
    foot = p["ground_min"] - .2
    # the podium: the whole OSM outline, pale granite panels under a dark fascia, glazed to Knightsbridge (+y)
    outline = [tuple(v) for v in p["outline"]]
    m.profile([[(x, y, z) for x, y in outline] for z in (foot, PODIUM - 1.2, PODIUM)],
              ["ptk-granite"] + ["ptk-granite"] * len(outline) + ["ptk-fascia"] * len(outline) + ["ptk-plant"])
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        if length < 4 or dx > -.6:    # shop glazing on the long faces to Knightsbridge: a CCW edge faces out (dy, -dx)
            continue
        k = int((length - 1.6) // 3.3)
        for j in range(k):
            u = .8 + (length - 1.6) * (j + .5) / k
            base = len(m.finishes)
            obox(m, a[0] + dx * u - .11 * dy, a[1] + dy * u + .11 * dx, 1.5, .15, 10.4, PODIUM - 1.45, math.atan2(dy, dx), "ptk-glass")
            sheen(m, base, range(6))
    # three glazed pyramid rooflights on the Knightsbridge side of the podium roof (DSM 17-19 m, photos)
    for x, y, r, h in ((-13.0, 19.0, 2.4, 1.6), (-6.5, 19.0, 2.4, 1.6), (8.0, 18.0, 3.4, 2.6)):
        lathe(m, x, y, [(PODIUM - .2, r), (PODIUM + .35, r), (PODIUM + h, .06)], "ptk-glass", 4, sheen=True)
    # the drum: recessed dark glazing over the podium, a dark fascia band, the pale wall and its bays, a dark cornice cap
    lathe(m, CX, CY, [(PODIUM - .2, 17.2), (17.3, 17.2)], "ptk-glass", 36, sheen=True)
    lathe(m, CX, CY, [(17.1, 18.2), (17.5, 18.65), (18.6, 18.65)], "ptk-fascia", 36)
    lathe(m, CX, CY, [(18.4, WALL / math.cos(math.pi / 36)), (ROOF + .3, WALL / math.cos(math.pi / 36))], "ptk-concrete", 36)
    for k in range(COLUMNS):
        column(m, k * math.tau / COLUMNS)
    lathe(m, CX, CY, [(ROOF + .05, 18.4), (ROOF + .15, 19.5), (ROOF + .5, 19.5), (ROOF + .55, 19.2)], "ptk-fascia", 36)
    # roof plant: a ring of plant rooms to 70 m OD and a lift overrun to the DSM top
    lathe(m, CX, CY, [(ROOF + .4, 19.0), (ROOF + .62, 19.0)], "ptk-plant", 36)   # the roof inside the cap
    lathe(m, CX + 2, CY - 1, [(ROOF + .5, 11.0), (70.3, 11.0), (70.6, 10.6)], "ptk-plant", 16)
    m.box(CX + 6, CY - 3, 70.4, 4.2, 3.2, p["top"] - .2 - 70.4, "ptk-plant")
    m.box(CX - 4, CY + 2, 70.4, 3.0, 2.4, 1.0, "ptk-plant")
    return m


MODELS = {"park-tower-knightsbridge": park_tower}
