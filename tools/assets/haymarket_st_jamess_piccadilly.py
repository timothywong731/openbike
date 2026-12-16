"""St James's Church, Piccadilly (Sir Christopher Wren, 1676-84; Historic England 1226621, grade I; OSM way 96237011).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/haymarket_st_jamess_piccadilly.py

Wren's parish church between Piccadilly and Jermyn Street: red brick with Portland stone dressings. The nave is a plain brick box
under a stone cornice and a pitched roof, its long sides in two tiers of windows (lower segment-headed, upper tall and round-arched,
in stone surrounds with keystones), stone quoins at the corners; the east end has a broad tripartite window with a Venetian window
over it, under a pedimented gable. At the west end the brick tower, quoined in stone, with louvred belfry openings and a parapet,
carries the slender spire (rebuilt in 1968 to the 1699-1700 design): an open square stage and a tall needle with a ball and vane.
Lower lobbies flank the tower.

Built in the church's axis frame (u along the nave towards the east end, 1.5 degrees anticlockwise of the survey's x; v towards
Piccadilly; z metres OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 17.1-17.5 m OD; the cornice
30.0-30.3; the roof's ridge 35.5; the tower's parapet about 43.5; the DSM finds the spire to 49.3 and its slender tip is put at 50.7.
The plan is OSM's: the LiDAR puts the tower 3 m further west, beyond the outline, so it stands in the outline's west block. The
walls stand 35 cm inside the outline. Window sizes, the five bays and the spire's stages are stylised, after the list entry's
description. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _haymarket_kit import (box, course, door, feat, gable_x, guard, lathe, plinth, rakes, rect, run, to_uv, turn,   # noqa: E402
                            window, windows)
from city_landmarks import slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-jamess-piccadilly"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"sj-brick": "b8603f", "sj-stone": "e3d6bf", "sj-shade": "cbbea6", "sj-slate": "897f80", "sj-lead": "a19ea8"}
BRICK, STONE, SHADE, SLATE, LEAD = FINISH
TH = math.radians(1.5)
G = 17.2
U0, U1, V0, V1 = -9.65, 16.25, -11.48, 11.55     # the nave's walls, 35 cm inside the outline
TU0, TU1, TQ = -17.55, -10.9, 3.3               # the tower: west and east faces, half-width
EAVES, RIDGE = 30.0, 35.5
S, N, E, W = -math.pi / 2, math.pi / 2, 0.0, math.pi


def quoins(m, x, y, sx, sy, z0, z1, color=STONE):
    """Stone quoins on the corner (x, y) of a wall whose faces look along sx and sy (+-1): blocks alternately long on each face, 5 cm
    proud, a 5 cm joint between."""
    z, k = z0, 0
    while z + .5 <= z1:
        a, b = (1.0, .55) if k % 2 == 0 else (.55, 1.0)
        box(m, *sorted((x + sx * .05, x - sx * a)), *sorted((y + sy * .05, y - sy * b)), z, z + .5, color)
        z, k = z + .56, k + 1


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G + .25, SHADE)
    # the nave: brick walls, the stone plinth course, the stone cornice, the roof and the east gable
    box(m, U0, U1, V0, V1, G + .15, EAVES, BRICK)
    for z0, z1, d in ((G + .24, G + .75, .1), (EAVES - .05, EAVES + .55, .35)):
        course(m, [(U0, V0), (U1, V0), (U1, V1), (U0, V1)], z0, z1, d, STONE)
    gable_x(m, U0 + .02, U1 - .1, V0, V1, EAVES + .5, RIDGE, SLATE, ov=.05)
    slab_x(m, [(V0 + .2, EAVES + .4), (V1 - .2, EAVES + .4), ((V0 + V1) / 2, RIDGE - .3)], U1 - .3, U1 + .12, BRICK)   # the east gable
    rakes(m, (U1, (V0 + V1) / 2), E, (V1 - V0) / 2 - .2, EAVES + .52, RIDGE - .05, -.06, .35, STONE)   # its cornice
    for x, sx in ((U0, -1), (U1, 1)):
        for y, sy in ((V0, -1), (V1, 1)):
            quoins(m, x, y, sx, sy, G + .8, EAVES - .1)
    # the long sides: five bays, segment-headed windows below and tall round-arched ones above, a keystone over each arch
    for p0, p1, ang in (((U0, V0), (U1, V0), S), ((U1, V1), (U0, V1), N)):
        windows(m, p0, p1, 5.2, [(18.9, 21.5, 1.6)], STONE, margin=2.8, fw=.18, lights=2)
        windows(m, p0, p1, 5.2, [(23.0, 28.3, 2.1)], STONE, margin=2.8, kind="round", fw=.2, lights=2)
        for i in range(5):
            t = (2.8 + i * (math.dist(p0, p1) - 5.6) / 4) / math.dist(p0, p1)
            o = (p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1]))
            feat(m, o, ang, [(-.22, 28.25), (.22, 28.25), (.3, 28.85), (-.3, 28.85)], -.05, .26, STONE)
    # the east end: the broad tripartite window, the Venetian window over it
    for v, w in ((-2.6, 1.6), (0, 2.4), (2.6, 1.6)):
        window(m, (U1, v), E, w, 18.9, 22.2, "square", STONE, fw=.18)
    window(m, (U1, 0), E, 2.4, 23.8, 28.8, "round", STONE, fw=.2, lights=2)
    for v in (-2.45, 2.45):
        window(m, (U1, v), E, 1.3, 23.8, 26.6, "square", STONE, fw=.17)
    feat(m, (U1, 0), E, rect(-3.4, 3.4, 23.25, 23.55), -.05, .2, STONE)
    # the lobbies either side of the tower
    for a, b in ((TQ - .3, 9.45), (-9.5, -TQ + .3)):
        box(m, -17.8, U0 + .1, a, b, G + .18, 24.0, BRICK)
        box(m, -18.05, U0 + .1, a - (.25 if a < 0 else 0), b + (.25 if b > 0 else 0), 24.0, 24.55, STONE)
        door(m, (-17.8, (a + b) / 2), W, 1.6, G + .25, 20.6, "round", STONE)
        window(m, (-17.8, (a + b) / 2), W, 1.2, 21.6, 23.3, "round", STONE, fw=.15)
    # the tower: brick to the parapet, quoined in stone, with string courses, the west door, round windows, the belfry
    box(m, TU0, TU1, -TQ, TQ, G + .2, 42.8, BRICK)
    box(m, TU1 - .1, U0 + .1, -TQ + .3, TQ - .3, G + .22, EAVES - .1, BRICK)        # the tower's join to the nave
    for x, sx in ((TU0, -1), (TU1, 1)):
        for y, sy in ((-TQ, -1), (TQ, 1)):
            quoins(m, x, y, sx, sy, G + .8 if sx < 0 else RIDGE - 1.5, 42.6)
    for k, (z0, z1) in enumerate(((24.6, 25.0), (EAVES + .6, EAVES + 1.0), (37.65, 38.0))):
        box(m, TU0 - .12 - .01 * k, TU1 + .12 + .01 * k, -TQ - .12 - .01 * k, TQ + .12 + .01 * k, z0, z1, STONE)
    door(m, (TU0, 0), W, 1.8, G + .25, 21.4, "round", STONE)
    window(m, (TU0, 0), W, 1.3, 26.4, 29.6, "round", STONE, fw=.18)
    for ang, o in ((W, (TU0, 0)), (N, ((TU0 + TU1) / 2, TQ)), (S, ((TU0 + TU1) / 2, -TQ)), (E, (TU1, 0))):
        window(m, o, ang, 1.4, 38.7, 41.8, "round", STONE, fw=.2, pane=SHADE)       # the louvred belfry openings
        if ang in (N, S):
            window(m, o, ang, 1.1, 32.4, 35.4, "round", STONE, fw=.17)
    tc = ((TU0 + TU1) / 2, 0)                                                          # the tower's axis
    box(m, TU0 - .15, TU1 + .15, -TQ - .15, TQ + .15, 42.75, 43.6, STONE)              # the parapet
    # the spire: the open square stage, the needle, the ball and vane
    box(m, tc[0] - 1.7, tc[0] + 1.7, -1.7, 1.7, 43.55, 43.85, STONE)
    for a in (-1, 1):
        for b in (-1, 1):
            box(m, tc[0] + a * 1.45 - .22, tc[0] + a * 1.45 + .22, b * 1.45 - .22, b * 1.45 + .22, 43.8, 45.6, LEAD)
    lathe(m, tc[0], 0, [(43.8, .9), (45.6, .9)], LEAD, 8)
    lathe(m, tc[0], 0, [(45.55, 2.3), (45.95, 2.3), (46.0, 1.25)], LEAD, 4)
    lathe(m, tc[0], 0, [(45.95, 1.2), (46.9, 1.1), (49.9, .32), (50.15, .1)], LEAD, 8)
    lathe(m, tc[0], 0, [(50.1, .14), (50.25, .2), (50.45, .2), (50.6, .1), (50.7, .03)], STONE, 6)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
