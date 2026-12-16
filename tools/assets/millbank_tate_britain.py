"""Tate Britain, Millbank (Sidney R. J. Smith, 1893-97, with later galleries behind; OSM way 24553580). Historic England list entry
1222913, "Tate Gallery", grade II*.

python tools/assets/build_assets.py millbank_tate_britain

Survey (lm162_millbank_survey.json "tate-britain", bearing 116.2: +y faces Millbank and the river). The OSM outline is square to the
frame within half a degree, so every block is a rectangle in it. EA LiDAR DSM on 4, 2 and 1.5 m grids (m OD; the ground 3-4, its
lowest 2.0):
- the Portland stone front along y 47 from x -32 to 52: end pavilions at 20-21 (x -32..-19 and 38..51), the ranges between at 16-17;
- the central block x -3..22 at 22, running the whole depth as the spine of the galleries (rooflights to 25), and the portico in
  front of it, x -1..19 to y 61-65, its pediment's apex at 24.5-25;
- the dome behind the portico, centred x 9.6, y 40, about 7 m in radius, at 29-31 with its lantern to 31.8, the DSM top;
- the top-lit galleries behind at 15-18, and the west extension (x -86..-30) at 15-19.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used): a hexastyle Corinthian portico up a flight
of steps between two low bastions, its pediment crowned by Britannia (here a simple robed figure with shield and trident, after
the art bible's stylised statuary rule), engaged columns across the end pavilions under an attic, round-headed windows between
pilasters along the ranges, a balustraded parapet and a ribbed lead dome on a drum with a lantern. Bay counts, storey heights and
the figure are stylised. No lettering.

Lane rule: every block stands inside the outline; Millbank, Atterbury Street and John Islip Street run outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _millbank import GLASS, column, door, feat, plinth, rect, run, window   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "tate-britain"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"tb-stone": "d6cbb3", "tb-shade": "c2b59c", "tb-lead": "a9a6ae", "tb-roof": "8c8a90", "tb-step": "cfc3ab"}
STONE, SHADE, LEAD, ROOF, STEP = FINISH
E, N, W, S = 0.0, math.pi / 2, math.pi, -math.pi / 2
F0 = 4.4                                   # the plinth's top: the floor the fronts stand on
FRONT = 47.0                               # the ranges' front face
CX = 9.2                                   # the portico's axis
PODIUM = 7.6                               # the portico's floor, up the steps
# blocks: x0, x1, y0, y1, top (the parapet's top)
CENTRAL = (-2.8, 21.6, -65.8, 49.2, 22.3)
SOUTH = (1.7, 22.1, -71.2, -65.6, 22.3)
GALLERIES = (-29.0, 51.4, -65.6, 32.4, 17.2)
WEST_A = (-85.6, -28.8, 15.8, 35.5, 16.4)
WEST_B = (-85.6, -60.9, 35.3, 59.4, 17.0)
RANGES = ((-19.2, -2.6, 32.0, FRONT, 16.8), (21.4, 38.2, 32.0, FRONT, 16.8))
PAVILIONS = ((-32.2, -19.0, 32.2, 47.6, 20.6), (38.0, 51.4, 32.2, 47.6, 20.6))
DOME = (9.6, 40.0)


def block(m, b, k, cornice=True):
    """A block from inside the plinth to its parapet, with a cornice band and a coping (bottoms staggered by k, never coplanar)."""
    x0, x1, y0, y1, top = b
    box(m, x0, x1, y0, y1, F0 - .1 - .02 * k, top, STONE)
    if cornice:
        box(m, x0 - .25, x1 + .25, y0 - .25, y1 + .25, top - 1.5, top - 1.0, SHADE)
        box(m, x0 - .08, x1 + .08, y0 - .08, y1 + .08, top - .2, top + .02, SHADE)


def corinthian(m, x, y, z0, z1, r):
    """A Corinthian column: the shaft and base of the borough kit's Tuscan, with a bell of leaves under the abacus."""
    column(m, x, y, z0, z1, r, STONE, ionic=False, sides=10)
    lathe(m, x, y, [(z1 - 1.25, r * .9), (z1 - .7, r * 1.15), (z1 - .3, r * 1.35)], SHADE, sides=8)


def britannia(m, x, y, z):
    """A stylised Britannia seated on the apex: a plinth, a robed figure, a shield at her side and a trident."""
    box(m, x - .8, x + .8, y - 1.3, y, z - .35, z + .55, STONE)
    lathe(m, x, y - .65, [(z + .5, .62), (z + 1.4, .5), (z + 2.1, .34), (z + 2.6, .3)], STONE, sides=8)
    lathe(m, x, y - .65, [(z + 2.55, .12), (z + 2.75, .22), (z + 2.95, .2), (z + 3.15, .05)], STONE, sides=6)    # the head and helmet
    m.beam((x + .38, y - .6, z + 1.3), (x + .62, y - .6, z + 1.3), .55, STONE, 8)                                # the shield
    m.beam((x - .55, y - .5, z + .62), (x - .55, y - .5, z + 3.9), .05, STONE, 4)                                 # the trident
    m.beam((x - .78, y - .5, z + 3.58), (x - .32, y - .5, z + 3.58), .05, STONE, 4)
    for dx in (-.18, 0, .18):
        m.beam((x - .55 + dx, y - .5, z + 3.55), (x - .55 + dx, y - .5, z + 4.0), .04, STONE, 4)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, p["outline"], G - .3, F0, SHADE)                       # the base meets the lowest ground (2.0 m OD)
    for k, b in enumerate((CENTRAL, SOUTH, GALLERIES, WEST_A, WEST_B, *RANGES, *PAVILIONS)):
        block(m, b, k, cornice=b not in (SOUTH,))
    # the ranges' balustraded parapets: a plinth, dies and a rail over the cornice
    for x0, x1, y0, y1, top in RANGES:
        box(m, x0 + .05, x1 - .05, y1 - .45, y1 - .1, top, top + .2, SHADE)
        box(m, x0 + .05, x1 - .05, y1 - .45, y1 - .1, top + .78, top + .92, SHADE)
        for k in range(int((x1 - x0 - .4) / .45)):
            a = x0 + .4 + k * .45
            box(m, a - .07, a + .07, y1 - .35, y1 - .2, top + .19, top + .79, SHADE)
    # the ranges' fronts: pilasters and tall round-headed windows between them
    for xs in ((-17.4, -13.0, -8.6, -4.2), (22.6, 27.0, 31.4, 35.8)):
        for x in xs:
            feat(m, (x, FRONT), N, rect(-.35, .35, F0 - .05, 15.4), -.1, .22, SHADE)
        for a, b in zip(xs, xs[1:]):
            window(m, ((a + b) / 2, FRONT), N, 1.7, 6.2, 12.4, "round", SHADE, fw=.2, proud=.14, depth=.14)
    # the end pavilions: four engaged columns under an entablature, windows between, an attic over
    for x0, x1, y0, y1, top in PAVILIONS:
        cx, w = (x0 + x1) / 2, (x1 - x0)
        xs = [cx - w * .38 + w * .76 * j / 3 for j in range(4)]
        for x in xs:
            corinthian(m, x, y1 + .05, F0 - .04, 15.2, .48)
        box(m, x0 - .1, x1 + .1, y1 - .2, y1 + .75, 15.2, 16.6, STONE)
        box(m, x0 - .2, x1 + .2, y1 - .2, y1 + .9, 16.6, 17.0, SHADE)
        door(m, (cx, y1), N, 1.8, F0, 9.6, "round", SHADE)
        window(m, (cx, y1), N, 1.4, 11.0, 13.6, "square", SHADE, fw=.18, proud=.1, depth=.12)
        for a, b in ((xs[0], xs[1]), (xs[2], xs[3])):
            window(m, ((a + b) / 2, y1), N, 1.3, 6.4, 11.4, "square", SHADE, fw=.18, proud=.1, depth=.12)
        for x in (x0 + .6, x1 - .6):                                    # attic corner blocks
            box(m, x - .55, x + .55, y1 - .6, y1 + .12, top, top + .7, SHADE)
    # side windows along the galleries and the west extension (the top-lit rooms' few side lights)
    for y in range(-58, 28, 7):
        window(m, (GALLERIES[0], y), W, 1.3, 6.6, 10.6, "round", SHADE, fw=.18, proud=.1, depth=.12)
        window(m, (GALLERIES[1], y), E, 1.3, 6.6, 10.6, "round", SHADE, fw=.18, proud=.1, depth=.12)
    for x in range(-80, -32, 7):
        window(m, (x, WEST_A[2]), S, 1.3, 6.6, 10.6, "round", SHADE, fw=.18, proud=.1, depth=.12)
    for y in range(20, 58, 7):
        window(m, (WEST_A[0], y), W, 1.3, 6.6, 10.6, "round", SHADE, fw=.18, proud=.1, depth=.12)
    # the portico: a podium up a flight of steps between two low bastions, six columns across the front, two returning down each
    # side, the entablature and the pediment with Britannia on its apex
    box(m, -1.4, 19.8, 48.6, 61.0, F0 - .06, PODIUM, STEP)
    for k in range(5):
        box(m, -1.32 + .01 * k, 19.72 - .01 * k, 60.9 + .02 * k, 64.6 - .7 * k, F0 - .07 - .01 * k, F0 + .64 * (k + 1) - .4, STEP)
    bastion = [(-1.3, 57.0), (-1.3, 63.3), (-2.9, 62.8), (-3.8, 61.9), (-4.2, 59.8), (-3.4, 57.8)]
    solid(m, [[(x, y, z) for x, y in reversed(bastion)] for z in (F0 - .08, PODIUM + .6)], STONE)
    right = [(19.8, 50.3), (24.0, 50.3), (24.0, 57.9), (26.1, 58.8), (26.6, 60.5), (25.9, 62.3), (24.0, 62.9), (24.0, 64.5),
             (19.8, 64.5)]
    plinth(m, right, F0 - .09, PODIUM + .6, STONE)
    xs = [CX - 9.0 + 3.6 * j for j in range(6)]
    for x in xs:
        corinthian(m, x, 59.6, PODIUM - .02, 18.6, .6)
    for x in (xs[0], xs[-1]):
        for y in (55.8, 52.0):
            corinthian(m, x, y, PODIUM - .02, 18.6, .6)
    door(m, (CX, CENTRAL[3]), N, 2.6, PODIUM, 13.2, "square", SHADE)
    for x in (CX - 5.4, CX + 5.4):
        window(m, (x, CENTRAL[3]), N, 1.6, 9.0, 14.0, "round", SHADE, fw=.2, proud=.12, depth=.14)
    box(m, -.7, 19.1, 48.9, 60.6, 18.6, 20.3, STONE)                # architrave and frieze
    box(m, -1.0, 19.4, 48.8, 60.9, 20.3, 20.8, SHADE)               # cornice
    apex = 24.6
    solid(m, [[(-.97, y, 20.78), (19.37, y, 20.78), (CX, y, apex)] for y in (48.82, 60.9)], STONE)
    for sx in (-1.0, 19.4):                                         # the raking cornices
        m.beam((sx, 61.0, 20.75), (CX, 61.0, apex + .05), .22, SHADE, 4)
    m.beam((-1.1, 61.08, 20.72), (19.5, 61.08, 20.72), .2, SHADE, 6)
    britannia(m, CX, 60.75, apex - .1)
    # the dome on its drum behind the portico, ribbed lead, and its lantern
    dx, dy = DOME
    lathe(m, dx, dy, [(CENTRAL[4] - .3, 7.2), (24.8, 7.2), (24.8, 7.5), (25.2, 7.5), (25.2, 7.0)], STONE, sides=16)
    lathe(m, dx, dy, [(25.15, 7.0), (27.0, 6.3), (28.6, 5.0), (29.7, 3.4), (30.3, 1.8)], LEAD, sides=16)
    for j in range(8):
        a = j * math.tau / 8 + math.pi / 16
        pts = [(dx + r * math.cos(a), dy + r * math.sin(a), z) for z, r in ((25.2, 7.08), (27.0, 6.38), (28.6, 5.08), (29.7, 3.48),
                                                                            (30.25, 1.9))]
        for a0, b0 in zip(pts, pts[1:]):
            m.beam(a0, b0, .1, SHADE, 4)
    lathe(m, dx, dy, [(30.2, 1.35), (31.0, 1.35), (31.0, 1.6), (31.2, 1.6), (31.45, 1.1), (31.8, .12)], STONE, sides=8)
    # roofs: the spine's glazed ridge and the galleries' lanterns
    def ridge(x0, x1, y0, y1, eave, top):
        solid(m, [[(x0, y, eave), (x1, y, eave), ((x0 + x1) / 2, y, top)] for y in (y0, y1)], GLASS, sheen=True)
    ridge(3.4, 15.8, -64.0, 30.0, CENTRAL[4] - .15, 25.0)
    for x0, x1 in ((-26.0, -16.0), (-14.0, -5.0), (24.5, 34.0), (37.0, 48.5)):
        ridge(x0, x1, -62.0, 29.0, GALLERIES[4] - .15, GALLERIES[4] + 1.4)
    ridge(-82.0, -64.0, 38.0, 56.0, WEST_B[4] - .15, WEST_B[4] + 1.4)
    ridge(-58.0, -34.0, 18.5, 33.0, WEST_A[4] - .15, WEST_A[4] + 1.4)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
