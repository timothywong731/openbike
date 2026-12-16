"""St Paul's Church, Hammersmith (Historic England 1079802, grade II*; OSM ways 38338967 and 778240812, the tower).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_st_pauls_hammersmith.py

Seddon and Gough's big Early English church of 1882-91 on Queen Caroline Street, beside the Hammersmith flyover: a long, high nave
under a steep slate roof, its clerestory lit by paired lancets, low lean-to aisles with their own lancet pairs between buttresses,
tall gable ends of three stepped lancets, and the tall square tower at the north-east corner with stone string courses, clocks,
paired louvred belfry lancets, a parapet and four octagonal corner turrets carrying spirelets. Red-brown walls banded and dressed
in pale stone. The 2011 hall extension at the west end is a plain rendered block.

Built in the building's frame (u along the nave, about grid east; v north; z metres OD). The plan is OSM's: the church's 53 by 25.5 m
rectangle with the tower (way 778240812) in its north-east corner, and the hall west of it. Heights from the EA 1 m LiDAR
(lm163_kensw_survey.json and DSM probes): the ground 5.2-5.7 m OD; the nave's ridge 28-29 m OD on a line 1 m north of the plan's
middle, its south slope falling to about 15 at the clerestory; the aisles' eaves about 12; the hall's roof 12-13; the tower's
6.5 m square and its spirelets' tips at 44.3 m OD. The DSM has no returns over the north slope and the chancel's roof, so those are
mirrored and carried on. The bays, the lancets, the clock and belfry stages and the turrets are from the look-only Commons
photograph "Saint Paul's Church in Hammersmith.jpg"; the stage heights are scaled from it. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import aisle, door, feat, guard, house, plinth, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-pauls-hammersmith"
INSCRIPTIONS = {}
FINISH = {"sp-brick": "ad624b", "sp-brick-shade": "964f3d", "sp-stone": "d6c4a0", "sp-slate": "7a7173", "sp-render": "e6e0d2",
          "sp-louvre": "5a4e46", "sp-clock": "e9e2cf", "sp-hand": "3a3536"}
BRICK, SHADE, STONE, SLATE, RENDER, LOUVRE, CLOCK, HAND = FINISH
TH = math.radians(-2.42)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
G = 5.6
NU0, NU1, NV0, NV1 = -18.05, 34.6, -5.6, 7.4               # the nave and chancel
EAVE, RIDGE = 18.0, 28.5
SV, NV = -12.3, 12.35                                     # the aisles' outer walls (buttresses run out to the outline)
TU0, TU1, TV0, TV1 = 20.6, 27.0, 6.0, 12.2                # the tower
BAYS = [-15.5 + 5 * k for k in range(6)]


def lancets(m, o, ang, z0, z1, w=.7, gap=1.3, n=2, frame=STONE, pane=None):
    for k in range(n):
        a = (k - (n - 1) / 2) * gap
        c, s = math.cos(ang), math.sin(ang)
        p = (o[0] - a * s, o[1] + a * c)
        kw = {} if pane is None else {"pane": pane}
        window(m, p, ang, w, z0, z1, "pointed", frame, fw=.14, proud=.1, depth=.15, n=4, **kw)


def three(m, o, ang, z0, z1, w=1.2):
    """A gable end's three stepped lancets, the middle one tallest."""
    c, s = math.cos(ang), math.sin(ang)
    for a, top in ((-1.9, z1 - 2.2), (0, z1), (1.9, z1 - 2.2)):
        window(m, (o[0] - a * s, o[1] + a * c), ang, w, z0, top, "pointed", STONE, fw=.18, proud=.12, depth=.2, n=5)


def buttress(m, u, v_wall, v_out, z1):
    """An aisle buttress from the wall out to v_out, stepped once, its top weathered."""
    lo, hi = sorted((v_wall, v_out))
    box(m, u - .35, u + .35, lo, hi, G - .25, z1 - 1.6, SHADE)
    mid = (v_wall + v_out) / 2
    lo2, hi2 = sorted((v_wall, mid))
    box(m, u - .3, u + .3, lo2, hi2, z1 - 1.65, z1, SHADE)


def clock(m, o, ang, z):
    ring = lambda r: [(r * math.cos(t), z + r * math.sin(t)) for t in (math.tau * k / 16 for k in range(16))]
    feat(m, o, ang, ring(1.15), -.05, .14, STONE)
    feat(m, o, ang, ring(.95), -.04, .18, CLOCK)
    feat(m, o, ang, [(-.04, z), (.04, z), (.04, z + .7), (-.04, z + .7)], .1, .21, HAND)
    feat(m, o, ang, [(-.02, z - .04), (.5, z - .04), (.5, z + .04), (-.02, z + .04)], .1, .23, HAND)


def tower(m):
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    box(m, TU0, TU1, TV0, TV1, G - .27, 37.6, BRICK)
    for z0, z1 in ((15.5, 15.85), (23.4, 23.75), (29.0, 29.35)):
        box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, z0, z1, STONE)
    corners = [(x, y) for x in (TU0, TU1) for y in (TV0, TV1)]
    for x, y in corners:                                                     # clasping buttresses, set back once, then turrets
        box(m, x - .6, x + .6, y - .6, y + .6, G - .25, 29.6, SHADE)
        box(m, x - .48, x + .48, y - .48, y + .48, 29.55, 33.6, SHADE)
        lathe(m, x, y, [(33.55, .78), (39.0, .78)], BRICK, 8)
        lathe(m, x, y, [(38.95, .92), (39.45, .92)], STONE, 8)
        lathe(m, x, y, [(39.4, .74), (44.3, .03)], STONE, 8)
    box(m, TU0 - .15, TU1 + .15, TV0 - .15, TV1 + .15, 37.55, 38.75, BRICK)       # the parapet
    box(m, TU0 - .22, TU1 + .22, TV0 - .22, TV1 + .22, 38.7, 38.95, STONE)
    faces = [(N, (cu, TV1)), (W, (TU0, cv)), (S, (cu, TV0)), (E, (TU1, cv))]
    for ang, o in faces:
        lancets(m, o, ang, 29.9, 35.9, w=1.1, gap=1.9, frame=STONE, pane=LOUVRE)
        if ang != S:
            lancets(m, o, ang, 20.0, 22.4, w=.55, gap=.9)
        if ang in (N, W, E):
            clock(m, o, ang, 26.3)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G + .35, SHADE)           # the base meets the lowest ground
    # ---- the hall extension (2011) and its link ----
    box(m, -38.5, -21.45, -10.78, 9.88, G - .2, 12.6, RENDER)
    box(m, -38.6, -21.35, -10.85, 9.95, 12.55, 12.85, STONE)
    for v in (-8.0, -4.0, 0.0, 4.0, 7.5):
        window(m, (-38.5, v), W, 2.4, 8.2, 11.4, "square", RENDER, fw=.08, proud=.06, depth=.1, sill=False)
    for u in (-35.0, -30.5, -26.0):
        window(m, (u, -10.78), S, 2.6, 8.2, 11.4, "square", RENDER, fw=.08, proud=.06, depth=.1, sill=False)
    box(m, -21.5, -17.9, -5.15, 9.85, G - .28, 11.0, RENDER)
    # ---- the nave and chancel: one long range under the steep slate roof ----
    house(m, "u", NU0, NU1, NV0, NV1, G - .2, EAVE, RIDGE, BRICK, SLATE, ov=.45)
    for z0, z1 in ((12.0, 12.25), (EAVE - .5, EAVE - .2)):                                  # stone string courses
        box(m, NU0 - .08, NU1 + .08, NV0 - .08, NV1 + .08, z0, z1, STONE)
    three(m, (NU0, (NV0 + NV1) / 2), W, 13.6, 24.6)
    three(m, (NU1, (NV0 + NV1) / 2), E, 10.2, 23.4, w=1.3)
    # ---- the aisles and their buttresses; the south chapel; the vestry by the tower ----
    aisle(m, "u", -18.05, 12.0, SV, NV0, G - .22, 11.9, 15.3, BRICK, SLATE)
    aisle(m, "u", -18.6, TU0 - .7, NV, NV1, G - .21, 11.9, 15.3, BRICK, SLATE)
    house(m, "v", SV, NV0 + .05, 11.95, 26.0, G - .23, 12.2, 17.2, BRICK, SLATE)
    three(m, (19.0, SV), S, 7.9, 14.2, w=1.0)
    house(m, "u", TU1 + .5, 34.6, NV1 - .1, 12.4, G - .24, 11.6, 14.2, BRICK, SLATE, ov=.3)
    for u in BAYS[:-1]:
        buttress(m, u + 2.5, SV + .1, -12.62, 10.8)
        buttress(m, u + 2.5, NV - .1, 12.82, 10.8)
    for u in BAYS:
        lancets(m, (u, SV), S, G + 2.7, G + 5.4)
        lancets(m, (u, NV0), S, 15.8, 17.3, w=.6, gap=1.1)
        lancets(m, (u, NV1), N, 15.8, 17.3, w=.6, gap=1.1)
        if u != BAYS[-1]:
            lancets(m, (u, NV), N, G + 2.7, G + 5.4)
    for u in (14.5, 17.5):
        lancets(m, (u, NV1), N, 15.8, 17.3, w=.6, gap=1.1)
    for u in (28.6, 32.2):
        lancets(m, (u, NV0), S, 10.0, 16.6, w=.9, gap=1.5)
        lancets(m, (u, NV1), N, 15.0, 17.3, w=.6, gap=1.1)
    # the north porch, its gable on the aisle wall in the last bay
    pu = BAYS[-1]
    house(m, "v", NV - .2, 12.62, pu - 1.7, pu + 1.7, G - .26, 9.6, 12.4, BRICK, SLATE, ov=.15, gables=False)
    door(m, (pu, 12.62), N, 1.5, G, G + 3.2, "pointed", STONE)
    tower(m)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
