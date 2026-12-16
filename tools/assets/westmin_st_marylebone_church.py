"""St Marylebone Parish Church, Marylebone Road (Thomas Hardwick, 1813-17; the chancel rebuilt by Thomas Harris, 1883-84; OSM way
80888188). Historic England list entry 1239817, grade I.

python tools/assets/build_assets.py westmin_st_marylebone_church

Survey (lm163_westmin_survey.json "st-marylebone-church", run with --route regents-park-outer-circle, bearing 342.8: +y faces north,
Marylebone Road and York Gate). The OSM outline is square to the frame within a degree or two: the body and the portico are
rectangles in it, the two corner wings stand out at x -15.8 and +15.6, and the south end is the chancel's polygonal outline, used as
it is. EA LiDAR DSM and DTM on a 2 m grid (m OD):
- the ground: 28-28.7 along Marylebone Road and the west side, falling to 25.1 (ground_min) in the area along the east side;
- the body's walls at 42-42.5 with a pitched roof to 46 on the axis; the corner wings and the chancel at 42-43;
- the portico in front, its pediment's apex at 45.0;
- the tower over the portico's back, centred near x -0.8, y 14: its square base stage at about 49, the open columned stage to 54,
  the round caryatid stage to about 60, and the gilded cupola's finial at 64.87, the DSM top.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used): Portland stone throughout; a hexastyle
Corinthian portico with a pediment up a short flight of steps; two tiers of windows along the flanks, square under round-headed;
the tower in tiers over the portico: a square stage with clock dials, a stage with columns at its corners under a balustrade, then a
round temple of eight caryatids carrying an entablature, under a gilded cupola and finial. The caryatids are stylised robed figures
after the art bible's statuary rule; bay counts, storey heights, the dials' size and the chancel's windows are stylised. No
lettering.

Lane rule: every part stands inside the outline; the steps are the outline's front strip, and Marylebone Road runs outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westmin import GLASS, column, door, feat, gable_y, plinth, rect, run, window   # noqa: E402,F401
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-marylebone-church"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"sm-stone": "d6cbb3", "sm-shade": "c2b59c", "sm-roof": "8c8a90", "sm-gilt": "d9a52a", "sm-dial": "ece6d6",
          "sm-step": "cfc3ab"}
STONE, SHADE, ROOF, GILT, DIAL, STEP = FINISH
E, N, W, S = 0.0, math.pi / 2, math.pi, -math.pi / 2
F0 = 28.5                                  # the plinth's top: the floor the walls stand on
PODIUM = 29.6                              # the portico's floor, up the steps
X0, X1 = -9.95, 10.1                       # the body's side walls
FRONT = 18.3                               # the body's north wall, behind the portico
BACK = -12.4                               # where the body meets the chancel
TOP = 42.7                                 # the body's parapet
CX = .15                                   # the portico's axis
TX, TY = -.8, 14.0                         # the tower's axis


def caryatid(m, x, y, z):
    """A stylised caryatid from z: a block, a robed figure, a head and the basket (capital) carrying the entablature."""
    box(m, x - .3, x + .3, y - .3, y + .3, z - .05, z + .3, STONE)
    lathe(m, x, y, [(z + .25, .3), (z + 1.2, .26), (z + 1.9, .2), (z + 2.25, .23), (z + 2.4, .12)], STONE, sides=6)
    lathe(m, x, y, [(z + 2.35, .09), (z + 2.5, .13), (z + 2.68, .11), (z + 2.75, .05)], STONE, sides=6)
    box(m, x - .26, x + .26, y - .26, y + .26, z + 2.7, z + 3.13, SHADE)


def corinthian(m, x, y, z0, z1, r, sides=10):
    column(m, x, y, z0, z1, r, STONE, ionic=False, sides=sides)
    lathe(m, x, y, [(z1 - r * 2.6, r * .9), (z1 - r * 1.5, r * 1.15), (z1 - r * .6, r * 1.35)], SHADE, sides=8)


def edge_windows(m, ring, skip):
    """A round-headed window, and a square one under it, on every long edge of a CCW ring but the one at index skip."""
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if i == skip or length < 3.0:
            continue
        o, ang = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.atan2(-dx, dy)
        w = min(1.6, length * .35)
        window(m, o, ang, w, 34.4, 39.4, "round", SHADE, fw=.18, proud=.1, depth=.12)
        window(m, o, ang, w, 30.4, 32.6, "square", SHADE, fw=.18, proud=.1, depth=.12)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, p["outline"], G - .3, F0, SHADE)                       # the base meets the lowest ground (25.1 m OD)
    # the body: a parapet over a cornice, a pitched roof behind it
    box(m, X0, X1, BACK, FRONT, F0 - .1, TOP, STONE)
    box(m, X0 - .3, X1 + .3, BACK + .2, FRONT + .05, 40.9, 41.5, SHADE)
    box(m, X0 - .08, X1 + .08, BACK + .3, FRONT - .1, TOP - .25, TOP + .05, SHADE)
    gable_y(m, BACK + .5, FRONT - .3, X0, X1, TOP - .2, 46.1, ROOF, ov=-.35)
    # the corner wings either side of the portico
    for x0, x1, y0, y1, outer, ang in ((-15.6, X0 + .3, 9.4, 19.2, -15.6, W), (X1 - .3, 15.15, 9.25, 16.95, 15.15, E)):
        box(m, x0, x1, y0, y1, F0 - .12, 42.0, STONE)
        box(m, x0 - .25, x1 + .25, y0 + .1, y1 + .25, 40.35, 40.85, SHADE)
        box(m, x0 - .06, x1 + .06, y0 + .2, y1 + .06, 41.8, 42.15, SHADE)
        cx = (x0 + x1) / 2 + (-.15 if ang == W else .15)
        window(m, (cx, y1), N, 1.5, 34.4, 39.0, "round", SHADE, fw=.18, proud=.1, depth=.12)
        window(m, (cx, y1), N, 1.5, 30.4, 32.6, "square", SHADE, fw=.18, proud=.1, depth=.12)
        window(m, (outer, (y0 + y1) / 2), ang, 1.5, 34.4, 39.0, "round", SHADE, fw=.18, proud=.1, depth=.12)
        window(m, (outer, (y0 + y1) / 2), ang, 1.5, 30.4, 32.6, "square", SHADE, fw=.18, proud=.1, depth=.12)
    # the flanks: two tiers of windows between the wings and the chancel
    for y in (-10.5, -6.9, -3.3, .3, 3.9, 7.5):
        for x, ang in ((X0, W), (X1, E)):
            window(m, (x, y), ang, 1.6, 34.2, 39.8, "round", SHADE, fw=.2, proud=.12, depth=.14)
            window(m, (x, y), ang, 1.6, 30.2, 32.9, "square", SHADE, fw=.2, proud=.12, depth=.14)
            if y < 7:
                feat(m, (x, y + 1.8), ang, rect(-.3, .3, F0 - .05, 40.95), -.1, .16, SHADE)
    # the chancel: the outline's south end as it is, closed across the body
    ring = p["outline"]
    i0 = next(i for i, (x, y) in enumerate(ring) if abs(x + 10.314) < .01)
    i1 = next(i for i, (x, y) in enumerate(ring) if abs(x - 11.203) < .01)
    chancel = [(-10.2, BACK + .6)] + [tuple(v) for v in ring[i0:i1 + 1]] + [(10.9, BACK + .6)]
    plinth(m, chancel, F0 - .14, 42.6, STONE)
    cx = sum(v[0] for v in chancel) / len(chancel)
    cy = sum(v[1] for v in chancel) / len(chancel)
    band = [(cx + (x - cx) * 1.012, cy + (y - cy) * 1.012) for x, y in chancel]
    plinth(m, band, 41.0, 41.45, SHADE)
    edge_windows(m, chancel, len(chancel) - 1)
    # the portico: a podium up three steps, six Corinthian columns, the entablature and the pediment
    box(m, -9.9, 10.25, FRONT - .1, 21.0, F0 - .06, PODIUM, STEP)
    for k in range(3):
        box(m, -9.85 + .01 * k, 10.2 - .01 * k, 20.9 + .02 * k, 22.4 - .5 * k, F0 - .08 - .01 * k, F0 + .37 * (k + 1), STEP)
    xs = [CX - 8.75 + 3.5 * j for j in range(6)]
    for x in xs:
        corinthian(m, x, 20.2, PODIUM - .02, 38.9, .48)
    door(m, (CX, FRONT), N, 2.6, PODIUM, 35.2, "square", SHADE)
    for x in (CX - 5.25, CX + 5.25):
        window(m, (x, FRONT), N, 1.5, 31.6, 36.6, "round", SHADE, fw=.2, proud=.12, depth=.14)
    box(m, -9.6, 9.9, FRONT - .1, 20.85, 38.9, 40.5, STONE)          # architrave and frieze
    box(m, -9.85, 10.15, FRONT - .05, 21.1, 40.5, 41.0, SHADE)        # cornice
    apex = 44.8
    solid(m, [[(-9.8, y, 40.98), (10.1, y, 40.98), (CX, y, apex)] for y in (FRONT, 20.95)], STONE)
    for sx in (-9.85, 10.15):                                         # the raking cornices
        m.beam((sx, 21.0, 40.95), (CX, 21.0, apex + .08), .2, SHADE, 4)
    # the tower: a square stage with dials
    h = 3.3
    box(m, TX - h, TX + h, TY - h, TY + h, TOP - .4, 49.0, STONE)
    box(m, TX - h - .25, TX + h + .25, TY - h - .25, TY + h + .25, 48.4, 48.95, SHADE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            feat(m, (TX + sx * h, TY + sy * (h - .45)), E if sx > 0 else W, rect(-.4, .4, TOP - .3, 48.4), -.1, .12, SHADE)
    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):                # a dial in a moulded ring on each face
        fx, fy, z = TX + dx * h, TY + dy * h, 46.8
        m.beam((fx - dx * .05, fy - dy * .05, z), (fx + dx * .1, fy + dy * .1, z), 1.12, SHADE, 12)
        m.beam((fx - dx * .03, fy - dy * .03, z), (fx + dx * .16, fy + dy * .16, z), .95, DIAL, 12)
    # the open stage: a core with a louvred opening each face, a column at each corner, the entablature and a balustrade
    c = 2.2
    box(m, TX - c, TX + c, TY - c, TY + c, 48.9, 54.0, STONE)
    for o, ang in (((TX, TY + c), N), ((TX, TY - c), S), ((TX + c, TY), E), ((TX - c, TY), W)):
        window(m, o, ang, 1.3, 50.0, 52.9, "round", SHADE, fw=.15, proud=.1, depth=.1, pane="bk-door", sill=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            corinthian(m, TX + sx * 2.6, TY + sy * 2.6, 48.93, 53.4, .3, sides=8)
    box(m, TX - 2.95, TX + 2.95, TY - 2.95, TY + 2.95, 53.4, 54.2, SHADE)
    box(m, TX - 2.75, TX + 2.75, TY - 2.75, TY + 2.75, 54.15, 54.8, STONE)
    # the round temple: a drum ringed by eight caryatids under an entablature
    lathe(m, TX, TY, [(54.7, 2.7), (55.2, 2.7)], SHADE, sides=16)
    lathe(m, TX, TY, [(55.1, 1.65), (58.5, 1.65)], STONE, sides=12)
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        caryatid(m, TX + 2.2 * math.cos(a), TY + 2.2 * math.sin(a), 55.18)
    lathe(m, TX, TY, [(58.28, 2.6), (58.75, 2.6), (58.75, 2.75), (59.05, 2.75), (59.05, 2.2)], SHADE, sides=16)
    # the gilded cupola and its finial (the DSM top)
    lathe(m, TX, TY, [(59.0, 2.0), (59.4, 2.0), (59.4, 1.85)], STONE, sides=16)
    lathe(m, TX, TY, [(59.35, 1.85), (60.3, 1.72), (61.1, 1.32), (61.7, .78), (62.0, .28)], GILT, sides=16)
    lathe(m, TX, TY, [(61.95, .22), (62.6, .16), (62.8, .34), (63.3, .34), (63.55, .1), (64.85, .03)], GILT, sides=8)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
