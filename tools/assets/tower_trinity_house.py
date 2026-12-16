"""Trinity House, Trinity Square (Samuel Wyatt, 1793-96; rebuilt within after 1940 and extended east by A E Richardson, 1952-54; OSM way
435775216). Historic England list entry 1079137, "Trinity House", grade I.

python tools/assets/build_assets.py tower_trinity_house

Survey (lm163_tower_survey.json "trinity-house", bearing 172.8: +y faces Trinity Square and the royal-exchange ride, +x runs west).
The OSM way takes in the forecourt: the EA LiDAR DSM (1 and 0.5 m profiles; m OD, the square at 14.2-14.6) puts Wyatt's front 4.5-5 m
behind the way's south edge, and the space between is the forecourt the list entry describes (a wrought-iron balustrade with tall
lamp standards). So the model stands Wyatt's block (x -5..22) with its front at y 5.0-5.6, Richardson's extension (x -23..-5) at
y 1.0 with its canted bay to 4.0, and paves the rest of the way as the forecourt. Heights from the DSM: the front's parapet at
27-28.3, the copper roof rising behind it to 30 and a lantern at 31.6 (the DSM top, over the stair), the extension's parapet at 28.9.
The composition follows the list entry: Portland stone, two storeys, a five-bay front whose outer bays project slightly, a
rusticated ground floor, unfluted Greek Ionic pilasters and columns on the first floor, the three recessed centre bays with the
arms between two portrait medallions (here a blank cartouche and two plain roundels), relief panels in the outer bays between pairs
of lighthouses (stylised: a raised panel between two small lighthouse towers), tripartite sashes with balustraded aprons, a simply
blocked entablature with a dentilled cornice, a copper roof, and the brick extension with stone dressings and a weathervane on its
canted bay. Storey heights, bay widths and the window pattern of the extension and the back are stylised. No lettering.

Lane rule: everything stands inside the OSM way; the forecourt's balustrade and lamps stand on its south edge, 0.35 m inside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _tower import GLASS, door, grow, loft, plinth, run, window   # noqa: E402
from _borough_kit import column   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "trinity-house"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"th-stone": "d6cbb3", "th-shade": "c2b59c", "th-brick": "b46a4c", "th-copper": "8aa898", "th-pave": "d9c3a8",
          "th-iron": "3d3a3c"}
STONE, SHADE, BRICK, COPPER, PAVE, IRON = FINISH
N, WEST = math.pi / 2, 0.0       # outward normals: +y the square (the front), +x the west return
BACK = math.atan2(-1, 1.1 / 42.3)   # the back's, square to the way's north edge
F0 = 14.6                         # the ground floor (the square at 14.2-14.6)
FRONT, BAYS_OUT = 5.0, 5.6        # the recessed centre's face and the outer bays' face
X0, X1 = -5.0, 22.15              # Wyatt's block, east to west
OUTER = ((X0, 1.4), (15.8, X1))   # the projecting outer bays
CENTRES = (3.8, 8.6, 13.4)        # the three centre bays
EXT_FRONT, BAY = 1.0, 4.0         # Richardson's extension: its front and its canted bay's


def back_y(x):
    """The way's north edge, from (-20.2, -10.0) to (22.1, -8.9), 0.12 m inside it."""
    return -10.0 + (x + 20.2) * 1.1 / 42.3 + .12


def apron(m, x, w, z0, z1, y):
    """A balustraded apron under a window: a plinth, short balusters and a rail across its width."""
    box(m, x - w / 2, x + w / 2, y - .1, y + .14, z0, z0 + .12, SHADE)
    for k in range(int(w / .32)):
        a = x - w / 2 + .2 + k * .32
        box(m, a - .06, a + .06, y - .1, y + .06, z0 + .11, z1 - .1, SHADE)
    box(m, x - w / 2, x + w / 2, y - .1, y + .14, z1 - .11, z1, SHADE)


def wyatt(m):
    """Wyatt's block: the rusticated ground floor, the Ionic first floor, the entablature and the copper roof behind."""
    plinth(m, [(X0, back_y(X0)), (X1, back_y(X1)), (X1, FRONT), (X0, FRONT)], 14.3, 27.3, STONE)
    for x0, x1 in OUTER:
        box(m, max(x0, X0 + .03), min(x1, X1 - .03), FRONT - .2, BAYS_OUT, 14.28, 27.28, STONE)
    # rustication: proud courses across the front and its returns
    for k in range(5):
        z = F0 + .15 + k * 1.15
        box(m, X0 + .02, X1 - .02, FRONT - .3, FRONT + .06, z, z + .95, STONE)
        for x0, x1 in OUTER:
            box(m, x0 - .04, x1 + .04, BAYS_OUT - .3, BAYS_OUT + .06, z + .01, z + .96, STONE)
    box(m, X0 - .03, X1 + .03, FRONT - .3, BAYS_OUT + .18, 20.6, 21.0, SHADE)          # the first floor's band
    # the ground floor's openings: the door in the middle, round-headed windows in the other bays
    door(m, (8.6, FRONT + .06), N, 2.0, F0, 19.0, "round", SHADE)
    for x in (3.8, 13.4):
        window(m, (x, FRONT + .06), N, 1.5, 16.0, 19.2, "round", SHADE, fw=.2, proud=.14, depth=.12, sill=False)
    for x in (-1.8, 19.0):
        window(m, (x, BAYS_OUT + .06), N, 1.6, 16.0, 19.2, "round", SHADE, fw=.2, proud=.14, depth=.12, sill=False)
    # the first floor: two Ionic columns and two antae in the recessed centre, Ionic pilasters on the outer bays
    for x in (6.2, 11.0):
        column(m, x, FRONT + .45, 20.98, 26.02, .4, STONE, along_u=True, ionic=True, sides=10)
    for x in (1.85, 15.35):
        box(m, x - .4, x + .4, FRONT - .1, FRONT + .22, 20.98, 26.02, SHADE)
    for x0, x1 in OUTER:
        for x in (x0 + .55, x1 - .55):
            box(m, x - .42, x + .42, BAYS_OUT - .1, BAYS_OUT + .2, 20.98, 26.02, SHADE)
    for x in CENTRES:
        window(m, (x, FRONT), N, 1.9, 21.9, 25.0, "square", SHADE, fw=.18, proud=.12, depth=.1, lights=3, sill=False)
        apron(m, x, 2.2, 21.0, 21.75, FRONT + .12)
    for x in (-1.8, 19.0):
        window(m, (x, BAYS_OUT), N, 2.6, 21.9, 24.4, "square", SHADE, fw=.18, proud=.12, depth=.1, lights=3, sill=False)
        apron(m, x, 2.9, 21.0, 21.75, BAYS_OUT + .12)
        box(m, x - 1.5, x + 1.5, BAYS_OUT - .1, BAYS_OUT + .14, 24.75, 25.85, SHADE)           # the relief panel
        for dx in (-2.05, -1.75, 1.75, 2.05):                                                   # the lighthouses either side
            lathe(m, x + dx, BAYS_OUT + .02, [(24.7, .11), (25.6, .07), (25.62, .1), (25.75, .1), (25.85, .02)], STONE, sides=4)
    # the arms between the medallions over the centre windows: a blank cartouche and two roundels
    box(m, 7.9, 9.3, FRONT - .1, FRONT + .16, 25.15, 25.95, SHADE)
    for x in (3.8, 13.4):
        m.beam((x, FRONT - .1, 25.55), (x, FRONT + .14, 25.55), .38, SHADE, 10)
    # the entablature, the dentilled cornice and the blocking course; the side returns
    box(m, X0 - .05, X1 + .05, FRONT - .35, FRONT + .25, 26.0, 27.32, STONE)
    for x0, x1 in OUTER:
        box(m, x0 - .06, x1 + .06, BAYS_OUT - .3, BAYS_OUT + .22, 26.01, 27.31, STONE)
    box(m, X0 - .25, X1 + .2, back_y(X0) - .1, BAYS_OUT + .55, 27.25, 27.9, SHADE)
    for k in range(int((X1 - X0) / .55)):
        x = X0 + .3 + k * .55
        box(m, x - .1, x + .1, BAYS_OUT + .2, BAYS_OUT + .4, 26.98, 27.26, SHADE)
    box(m, X0 - .02, X1 - .02, back_y(X0) + .05, BAYS_OUT + .25, 27.85, 28.35, STONE)
    # the west return and the back: plain windows
    for y in (-6.0, -1.5, 2.6):
        window(m, (X1, y), WEST, 1.4, 16.2, 19.0, "square", SHADE, fw=.18, proud=.1, depth=.1, sill=False)
        window(m, (X1, y), WEST, 1.5, 21.6, 25.0, "square", SHADE, fw=.18, proud=.1, depth=.1)
    for x in (-1.5, 3.5, 8.6, 13.7, 18.7):
        o = (x, back_y(x))
        window(m, o, BACK, 1.4, 16.2, 19.0, "square", SHADE, fw=.18, proud=.1, depth=.1, sill=False)
        window(m, o, BACK, 1.5, 21.6, 25.0, "square", SHADE, fw=.18, proud=.1, depth=.1)
    # the copper roof behind the parapet, and the lantern over the stair (the DSM top)
    loft(m, [[(X0 + 1.0, back_y(X0) + 1.0, 28.2), (X1 - 1.0, back_y(X1) + 1.0, 28.2), (X1 - 1.0, FRONT - .8, 28.2),
              (X0 + 1.0, FRONT - .8, 28.2)], [(1.5, -7.6, 30.0), (16.5, -7.4, 30.0), (16.5, -.5, 30.0), (1.5, -.5, 30.0)]], COPPER)
    box(m, 8.6, 12.6, -6.4, -2.4, 29.9, 30.9, SHADE)
    for x0, x1, y0, y1 in ((8.7, 12.5, -6.32, -6.28), (8.7, 12.5, -2.52, -2.48), (8.68, 8.72, -6.3, -2.5), (12.48, 12.52, -6.3, -2.5)):
        box(m, x0, x1, y0 - .02, y1 + .02, 30.0, 30.7, GLASS, sheen=True)
    loft(m, [[(8.5, -6.5, 30.88), (12.7, -6.5, 30.88), (12.7, -2.3, 30.88), (8.5, -2.3, 30.88)],
             [(10.3, -4.7, 31.6), (10.9, -4.7, 31.6), (10.9, -4.1, 31.6), (10.3, -4.1, 31.6)]], COPPER)


def extension(m):
    """Richardson's brick extension with stone dressings, and its canted bay carrying the weathervane."""
    ring = [(-20.1, back_y(-20.1)), (X0 + .1, back_y(X0 + .1)), (X0 + .1, EXT_FRONT), (-11.1, EXT_FRONT), (-14.0, BAY),
            (-20.2, BAY), (-23.2, EXT_FRONT), (-22.85, -7.1)]
    plinth(m, ring, 14.32, 28.6, BRICK)
    plinth(m, grow(ring, .06), 14.33, F0 + .5, STONE)                                                # the stone base course
    plinth(m, grow(ring, .2), 26.9, 27.4, STONE)                                                     # the stone cornice
    plinth(m, grow(ring, .08), 28.55, 28.9, STONE)                                                   # the coping
    faces = [((X0 + .1, EXT_FRONT), (-11.1, EXT_FRONT), 2), ((-14.0, BAY), (-20.2, BAY), 2),
             ((-20.2, BAY), (-23.2, EXT_FRONT), 1), ((-11.1, EXT_FRONT), (-14.0, BAY), 1)]   # anticlockwise: the normal is out
    for a, b, n in faces:
        d = (b[0] - a[0], b[1] - a[1])
        L = math.hypot(*d)
        ang = math.atan2(-d[0], d[1])
        for j in range(n):
            k = (j + .5) / n
            o = (a[0] + d[0] * k, a[1] + d[1] * k)
            if a == (X0 + .1, EXT_FRONT) and j == 0:
                door(m, o, ang, 1.4, F0, 17.9, "square", STONE)
            else:
                window(m, o, ang, 1.3, 15.6, 18.4, "square", STONE, fw=.16, proud=.1, depth=.1, sill=False)
            window(m, o, ang, 1.3, 20.8, 23.8, "square", STONE, fw=.18, proud=.1, depth=.1)
            window(m, o, ang, 1.2, 24.6, 26.4, "square", STONE, fw=.16, proud=.1, depth=.1, sill=False)
    for x in (-20.2, -16.4, -12.6, -8.8):                                                          # the back
        o = (x, back_y(x))
        window(m, o, BACK, 1.3, 20.8, 23.8, "square", STONE, fw=.18, proud=.1, depth=.1)
        window(m, o, BACK, 1.2, 24.6, 26.4, "square", STONE, fw=.16, proud=.1, depth=.1, sill=False)
    # the bay's copper roof and the weathervane
    bay = [(-23.0, EXT_FRONT - .2), (-11.3, EXT_FRONT - .2), (-14.05, BAY - .1), (-20.15, BAY - .1)]
    loft(m, [[(x, y, 28.85) for x, y in bay], [(-18.2, 1.6, 29.9), (-16.0, 1.6, 29.9), (-16.6, 2.4, 29.9), (-17.6, 2.4, 29.9)]],
         COPPER)
    m.beam((-17.1, 1.9, 29.85), (-17.1, 1.9, 31.4), .05, IRON, 4)
    m.beam((-17.75, 1.9, 31.1), (-16.45, 1.9, 31.1), .04, IRON, 4, tip=.12)


def forecourt(m, p):
    """The forecourt's paving over the rest of the way, its wrought-iron balustrade on the south edge and the tall lamp standards."""
    plinth(m, p["outline"], p["ground_min"] - .3, 14.45, PAVE)
    y = 9.55
    xs = (X0 + .3, 7.4), (9.8, X1 - .3)                                                             # either side of the gate
    for x0, x1 in xs:
        box(m, x0, x1, y - .04, y + .04, 14.42, 14.55, IRON)
        box(m, x0, x1, y - .04, y + .04, 15.5, 15.6, IRON)
        for k in range(int((x1 - x0) / .4) + 1):
            x = x0 + k * (x1 - x0) / int((x1 - x0) / .4)
            box(m, x - .015, x + .015, y - .015, y + .015, 14.5, 15.55, IRON)
    for x in (X0 + .3, 7.4, 9.8, X1 - .3):                                                           # the lamp standards
        box(m, x - .2, x + .2, y - .2, y + .2, 14.42, 15.0, STONE)
        lathe(m, x, y, [(14.98, .09), (18.6, .06), (18.7, .14), (18.75, .05)], IRON, sides=6)
        lathe(m, x, y, [(18.72, .14), (18.8, .2), (19.3, .25), (19.35, .12), (19.6, .02)], GLASS, sides=6, sheen=True)


def build(p):
    m = KitMesh()
    forecourt(m, p)
    wyatt(m)
    extension(m)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
