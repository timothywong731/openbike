"""St George in the East, Cannon Street Road (Nicholas Hawksmoor, 1714-29; gutted in 1941, a new church built within the walls in
1960-64; OSM way 24348883). Historic England list entry 1357779, "Church of St George in the East", grade I.

python tools/assets/build_assets.py tower_st_george_in_the_east

Survey (lm163_tower_survey.json "st-george-in-the-east", bearing 357.1: +y faces The Highway and the palace-limehouse ride, to the
north). The OSM outline is square to the church's axis, 11.6 degrees from the frame, so the model is built in that axis frame (u east,
v north) and turned back. EA LiDAR DSM on 2 and 1.5 m grids (m OD; the ground 10-11; the churchyard's trees blur the edges):
- the west tower, about 8 m square (u -20.5..-13, v -4.6..3.9), 50-56 over its lantern, the DSM top 55.9;
- an open court at 13 between the tower and the 1960s church, where the old nave stood unroofed (u -13..-5, v -4.3..5);
- the aisles and the stair blocks at 20-22, the raised nave roof at 22-24 and the east gable at 28-29;
- the four turrets over the stair blocks at 32-34, at about u -8.5 and 7 on the north and south sides;
- the semicircular apse at the east end (the outline's curve).
The composition follows the list entry (white ashlar, a tall west lantern tower, pepperpot turrets, round-arched windows, an apsidal
east end, the smaller church rebuilt within the outer walls leaving a courtyard where the west end stood, its west end a glass
screen) and general descriptions of Hawksmoor's church: a massive square west tower with a round-headed west door, its belfry stage and a cornice with angle blocks under an octagonal lantern with buttresses at
its angles crowned by altar-like blocks, four "pepperpot" turrets (columned octagonal lanterns with domed tops) over the stair
blocks, two tiers of round-headed windows, the apse and a pedimented east gable. Stage heights, window counts, the lantern's cap and
the turrets' domes are stylised. No lettering.

Lane rule: every block stands inside the outline; Cannon Street Road and the churchyard paths run outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _tower import GLASS, door, grow, loft, plinth, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-george-in-the-east"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"sg-stone": "d9cfb8", "sg-shade": "c2b59c", "sg-lead": "a9a6ae"}
STONE, SHADE, LEAD = FINISH
TH = math.radians(11.6)
F0 = 10.4                                   # the floor (the churchyard at 10-11)
E, N, W, S = 0.0, math.pi / 2, math.pi, -math.pi / 2
TOWER = (-20.45, -13.05, -4.6, 3.9)         # u0, u1, v0, v1
TC = ((TOWER[0] + TOWER[1]) / 2, (TOWER[2] + TOWER[3]) / 2)
BODY = (-5.0, 16.8, -12.55, 11.75)          # the 1960s church within the old walls, east of the open court
CLERE = (-5.0, 15.6, -4.6, 5.0)             # the raised nave
BLOCKS = {                                  # the stair blocks and the aisles west of the court: rings in the axis frame
    "nw": [(-16.75, 4.95), (-3.25, 4.95), (-3.25, 14.65), (-16.75, 14.65)],
    "sw": [(-15.05, -14.45), (-3.25, -14.45), (-3.25, -4.35), (-15.05, -4.35)],
    "ne": [(5.25, 11.6), (16.75, 11.6), (16.75, 13.65), (10.95, 13.65), (10.95, 14.85), (5.25, 14.85)],
    "se": [(5.25, -14.75), (16.75, -14.75), (16.75, -12.45), (5.25, -12.45)],
}
TURRETS = ((-8.5, 12.8), (-8.5, -12.6), (7.2, 13.2), (7.2, -13.2))
APSE = [(16.7, -4.3), (19.4, -4.3), (20.6, -2.7), (21.0, -0.7), (20.6, 1.0), (19.6, 2.5), (18.1, 3.4), (16.7, 3.6)]
AC = (16.8, -0.35)                          # the apse's centre


def tiers(m, o, ang, lower=True):
    """Hawksmoor's two tiers on an aisle or stair-block wall: a squat round-headed window under a tall one."""
    if lower:
        window(m, o, ang, 1.2, 12.0, 14.6, "round", SHADE, fw=.22, proud=.14, depth=.12, sill=False)
    window(m, o, ang, 1.6, 15.8, 19.6, "round", SHADE, fw=.24, proud=.14, depth=.12)


def turret(m, x, y):
    """A pepperpot: a square base on the stair block, a drum of eight columns round an octagonal core, a cornice and a domed cap."""
    box(m, x - 1.35, x + 1.35, y - 1.35, y + 1.35, 20.85, 23.7, STONE)
    box(m, x - 1.7, x + 1.7, y - 1.7, y + 1.7, 23.6, 24.0, SHADE)
    lathe(m, x, y, [(23.95, 1.15), (28.25, 1.15)], SHADE, sides=8)
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        m.beam((x + 1.42 * math.cos(a), y + 1.42 * math.sin(a), 23.97), (x + 1.42 * math.cos(a), y + 1.42 * math.sin(a), 28.18), .14,
               STONE, 4)
    lathe(m, x, y, [(28.15, 1.75), (28.65, 1.75)], SHADE, sides=8)
    lathe(m, x, y, [(28.6, 1.5), (29.4, 1.4), (30.3, 1.05), (31.0, .6), (31.4, .2)], LEAD, sides=8)
    lathe(m, x, y, [(31.3, .14), (32.1, .1), (32.2, .22), (32.5, .2), (33.4, .03)], STONE, sides=6)


def tower(m):
    """The west tower: door, windows, belfry, cornice and angle blocks, and the octagonal lantern with its buttresses and cap."""
    u0, u1, v0, v1 = TOWER
    box(m, u0, u1, v0, v1, F0 - .1, 40.0, STONE)
    for u in (u0, u1):                                                   # the angle pilasters
        for v in (v0, v1):
            box(m, u - .32 if u == u0 else u - .6, u + .6 if u == u0 else u + .32, v - .32 if v == v0 else v - .6,
                v + .6 if v == v0 else v + .32, F0, 39.5, SHADE)
    door(m, (u0, TC[1]), W, 2.6, F0, 17.4, "round", SHADE)
    for o, ang in (((u0, TC[1]), W), ((TC[0], v0), S), ((TC[0], v1), N)):
        window(m, o, ang, 1.6, 21.0, 25.4, "round", SHADE, fw=.24, proud=.14, depth=.12)
    for o, ang in (((u0, TC[1]), W), ((TC[0], v0), S), ((TC[0], v1), N), ((u1, TC[1]), E)):
        window(m, o, ang, 2.4, 30.0, 37.0, "round", SHADE, fw=.3, proud=.16, depth=.14, lights=2)
    plinth(m, grow([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], .45), 39.45, 40.45, SHADE)
    for u in (u0 + .7, u1 - .7):                                         # the angle blocks round the lantern's foot
        for v in (v0 + .7, v1 - .7):
            box(m, u - .7, u + .7, v - .7, v + .7, 40.4, 42.2, STONE)
            box(m, u - .85, u + .85, v - .85, v + .85, 42.15, 42.5, SHADE)
    box(m, u0 + .2, u1 - .2, v0 + .2, v1 - .2, 40.35, 40.9, STONE)
    # the lantern
    x, y = TC
    r = 3.0
    lathe(m, x, y, [(40.85, r), (50.6, r)], STONE, sides=8)
    ap = r * math.cos(math.pi / 8)
    for o, ang in (((x - ap, y), W), ((x + ap, y), E), ((x, y - ap), S), ((x, y + ap), N)):
        window(m, o, ang, 1.4, 43.0, 48.6, "round", SHADE, fw=.2, proud=.12, depth=.12, sill=False)
    for k in range(8):                                                   # buttresses at its angles, each under an altar
        a = k * math.tau / 8 + math.pi / 8
        bx, by = x + (r + .15) * math.cos(a), y + (r + .15) * math.sin(a)
        m.beam((bx, by, 40.88), (bx, by, 49.4), .42, STONE, 4)
        box(m, bx - .42, bx + .42, by - .42, by + .42, 49.35, 50.5, SHADE)
        box(m, bx - .5, bx + .5, by - .5, by + .5, 50.45, 50.7, STONE)
    lathe(m, x, y, [(50.55, r + .55), (51.15, r + .55)], SHADE, sides=8)
    lathe(m, x, y, [(51.1, r - .1), (52.3, r - .1)], STONE, sides=8)
    lathe(m, x, y, [(52.25, r + .1), (52.55, r + .1)], SHADE, sides=8)
    lathe(m, x, y, [(52.5, 2.5), (53.6, 1.9), (54.5, 1.0), (55.0, .35)], LEAD, sides=8)
    lathe(m, x, y, [(54.95, .16), (55.9, .03)], STONE, sides=6)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    ring = to_uv(p["outline"], TH)
    plinth(m, ring, G - .3, F0, SHADE)                                   # the base, and the open court's paving
    tower(m)
    # the west front's low wings either side of the tower
    box(m, -20.4, -13.0, 3.85, 5.0, F0 - .08, 18.5, STONE)
    box(m, -20.4, -15.0, -5.3, -4.55, F0 - .09, 18.5, STONE)
    # the church within the walls, its raised nave and east gable, and the apse
    u0, u1, v0, v1 = BODY
    box(m, u0, u1, v0, v1, F0 - .11, 20.6, STONE)
    box(m, u0 - .2, u1 + .2, v0 - .2, v1 + .2, 20.25, 20.75, SHADE)
    box(m, u0 + .1, u1 - .1, v0 + .1, v1 - .1, 20.7, 20.97, LEAD)
    c0, c1, w0, w1 = CLERE
    box(m, c0 + .05, c1, w0, w1, 20.6, 23.4, STONE)
    box(m, c0 - .1, c1 + .15, w0 - .2, w1 + .2, 23.15, 23.6, SHADE)
    slab_x(m, [(w0 - .25, 23.55), (w1 + .25, 23.55), ((w0 + w1) / 2, 24.6)], c0 - .05, c1 - .4, LEAD)
    slab_x(m, [(w0 - .3, 23.55), (w1 + .3, 23.55), ((w0 + w1) / 2, 28.4)], c1 - .4, c1 + .25, STONE)     # the east gable
    for u in (-2.0, 2.0, 6.0, 10.0, 13.5):
        for v, ang in ((w0, S), (w1, N)):
            window(m, (u, v), ang, .9, 21.3, 22.8, "round", SHADE, fw=.14, proud=.1, depth=.08, sill=False)
    plinth(m, APSE, F0 - .12, 19.0, STONE)
    plinth(m, grow(APSE, .2), 18.6, 19.15, SHADE)
    loft(m, [[(x, y, 19.1) for x, y in grow(APSE, -.1)],
             [(AC[0] + (x - AC[0]) * .3, AC[1] + (y - AC[1]) * .3, 20.7) for x, y in grow(APSE, -.1)]], LEAD)
    for x, y in ((21.0, -0.7), (19.6, 2.5), (20.0, -3.5)):
        window(m, (x, y), math.atan2(y - AC[1], x - AC[0]), 1.3, 12.6, 17.6, "round", SHADE, fw=.2, proud=.12, depth=.12)
    # the stair blocks and the aisles round the open court, with their cornices and roofs
    for k, (name, blk) in enumerate(BLOCKS.items()):
        plinth(m, blk, F0 - .13 - .01 * k, 21.0, STONE)
        plinth(m, grow(blk, .22), 20.45, 20.95, SHADE)
        plinth(m, grow(blk, -.15), 20.9, 21.2, LEAD)
    for x, y in TURRETS:
        turret(m, x, y)
    # the windows: the north and south sides (blocks and the recessed centres), the west ends of the aisles, the east end
    for u in (-14.6, -11.6, -5.4):
        tiers(m, (u, 14.65), N)
        tiers(m, (u, -14.45), S)
    for u in (7.8, 14.0):
        tiers(m, (u, 14.85 if u < 10.95 else 13.65), N)
        tiers(m, (u, -14.75), S)
    door(m, (1.0, v1), N, 1.8, F0, 14.2, "round", SHADE)
    door(m, (1.0, v0), S, 1.8, F0, 14.2, "round", SHADE)
    for v, ang in ((v1, N), (v0, S)):
        window(m, (1.0, v), ang, 1.6, 15.8, 19.6, "round", SHADE, fw=.24, proud=.14, depth=.12)
    for v in (8.0, 11.0):
        tiers(m, (-16.75, v), W)
    for v in (-8.0, -11.5):
        tiers(m, (-15.05, v), W)
    for v in (-9.0, 8.5):
        tiers(m, (u1, v), E)
    # the open court's walls: the old nave's arcade openings on the aisles, a doorway into the new church
    for u in (-11.0, -7.5):
        window(m, (u, 4.95), S, 1.8, 11.0, 17.6, "round", SHADE, fw=.24, proud=.12, depth=.12, sill=False)
        window(m, (u, -4.35), N, 1.8, 11.0, 17.6, "round", SHADE, fw=.24, proud=.12, depth=.12, sill=False)
    box(m, u0 - .12, u0 + .1, -3.8, 4.4, F0 - .02, 18.2, GLASS, sheen=True)       # the new church's glass west screen
    for v in (-3.85, -1.8, .3, 2.35, 4.45):
        box(m, u0 - .2, u0 + .05, v - .08, v + .08, F0 - .03, 18.3, SHADE)
    box(m, u0 - .2, u0 + .05, -3.9, 4.5, 18.2, 18.5, SHADE)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
