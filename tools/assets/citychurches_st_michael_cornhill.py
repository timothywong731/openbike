"""St Michael, Cornhill (the body 1670-77, attributed to Wren; the Gothic tower 1715-22, its upper stages by Hawksmoor; remodelled by
Sir George Gilbert Scott about 1860; Historic England 1286688, grade I; OSM ways 166436974 and 166437382).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_michael_cornhill.py

The tall Gothic west tower is what the street knows: Portland stone in four main stages, polygonal corner turrets running its whole
height and rising high over the parapet into panelled pinnacle turrets with ogee caps (the list entry, read on
britishlistedbuildings.co.uk, which mirrors it; the Wikipedia article "St Michael, Cornhill": 130 feet, in imitation of Magdalen
College, Oxford, ending in four panelled turrets). Behind it the aisled body, mostly hidden by its neighbours: Portland stone with
round-arched windows filled with Scott's tracery on the south side, a cornice and a low lead roof. Scott's rich Gothic porch to the
north, with its pink granite shafts, stands on the narrow way that joins the outline at the tower.

Built in the church's frame: u along its axis (0.5 degrees clockwise of the survey's x, +u east), v across (+v north), z metres OD,
then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and DSM probes): the outline
u -14.4..18.8 by v -6.6..6.7; the ground 17.8 m OD (17.0 at its lowest); the tower's top (its parapet) about 57 m OD, its four corner
turrets 66-68 m OD (the survey's top, 67.5); the body's roof about 32-33 m OD. The DSM puts the tower about 1 m south-west of where the
model stands it (u -13.8..-6.6, v -5.9..1.3), which keeps its base and the turrets' within the outline. The stage heights, the window
and light counts, the turrets' stages and caps and the porch's size are guessed from the descriptions. No lettering.

Lane rule: every wall stands 0.3 m or more inside the outline, so the windows, doors and bands (at most 0.27 m proud) stay in, and the
corner turrets stand 0.07 m or more inside it; Cornhill's edge is 12 m from the porch.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-michael-cornhill"
FINISH = {"sm-stone": "e2d7c1", "sm-dress": "cbbfa8", "sm-lead": "8a8790", "sm-louvre": "4f4840", "sm-granite": "b98a7e",
          "sm-gilt": "d9a52a"}
STONE, DRESS, LEAD, LOUVRE, GRANITE, GILT = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-0.5)
STREET = 17.0                          # the lowest ground
Z0 = 16.7                              # every wall's foot
BU0, BU1, BV0, BV1 = -6.7, 17.4, -6.0, 4.4      # the body
CORNICE = 31.4
TU0, TU1, TV0, TV1 = -13.8, -6.6, -5.9, 1.3     # the tower, 7.2 m square
COURSES = (26.0, 34.5, 43.5)
TOP = 55.2                             # the tower's cornice; the parapet over it to 57.0
TURRETS = [(u, v) for u in (TU0 + .5, TU1 - .5) for v in (TV0 + .5, TV1 - .5)]


def merlons(m, a, b, z, ang, color=STONE, depth=.4):
    """Battlements on the wall top from a to b (u, v), outward normal ang: 0.6 m merlons 1.2 m apart, 3 cm proud of the face."""
    L = math.dist(a, b)
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    k = int((L - 1.2) / 1.2)
    for i in range(k + 1):
        t = (L - 1.2 * k) / 2 + 1.2 * i
        feat(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, [(-.3, z - .02), (.3, z - .02), (.3, z + .6), (-.3, z + .6)], -depth, .03, color)


def body(m):
    box(m, BU0, BU1, BV0, BV1, Z0, CORNICE, STONE)
    box(m, BU0 - .08, BU1 + .08, BV0 - .08, BV1 + .08, Z0 - .02, 18.4, DRESS)            # the plinth
    box(m, BU0 - .2, BU1 + .2, BV0 - .2, BV1 + .2, CORNICE - .05, CORNICE + .45, DRESS)    # the cornice
    slab_x(m, [(BV0 + .1, CORNICE + .4), (BV1 - .1, CORNICE + .4), ((BV0 + BV1) / 2, 33.3)], BU0 + .2, BU1 - .2, LEAD)
    for u in (.5, 5.0, 9.5, 14.0):                                                         # Scott's traceried south windows
        window(m, (u, BV0), S, 2.4, 21.5, 28.6, "round", DRESS, fw=.2, proud=.12, depth=.2, n=5, lights=2)
    window(m, (BU1, -.8), E, 3.0, 22.6, 29.0, "round", DRESS, fw=.22, proud=.12, depth=.2, n=5, lights=3)
    for u in (3.0, 9.0, 15.0):                                                             # the north side, over the neighbours
        window(m, (u, BV1), N, 2.0, 24.0, 29.0, "round", DRESS, fw=.2, proud=.12, depth=.2, n=5, lights=2)


def porch(m):
    """Scott's porch on the way to Cornhill: a gabled stone block, a deep pointed doorway between pink granite shafts."""
    u0, u1, v0, v1 = -13.3, -9.1, 1.0, 4.2
    cu = (u0 + u1) / 2
    box(m, u0, u1, v0, v1, Z0 - .09, 23.5, STONE)
    slab_y(m, [(u0 - .15, 23.4), (u1 + .15, 23.4), (cu, 26.6)], v0 + .3, v1 + .05, DRESS)
    door(m, (cu, v1), N, 2.0, 17.8, 21.6, "pointed", DRESS)
    for a in (cu - 1.42, cu + 1.42):
        feat(m, (a, v1), N, rect(-.13, .13, 17.9, 21.0), -.05, .2, GRANITE)
        feat(m, (a, v1), N, rect(-.2, .2, 21.0, 21.3), -.05, .24, DRESS)
    for a in (u0 + .2, u1 - .2):                                                           # pinnacles at its corners
        box(m, a - .2, a + .2, v1 - .3, v1 + .02, 23.45, 24.4, DRESS)
        lathe(m, a, v1 - .14, [(24.35, .24), (25.6, .02)], DRESS, 4)


def tower(m):
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    box(m, TU0, TU1, TV0, TV1, Z0 - .04, TOP, STONE)
    box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV1 + .1, Z0 - .06, 18.6, DRESS)
    for z in COURSES:
        box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, z, z + .3, DRESS)
    box(m, TU0 - .22, TU1 + .22, TV0 - .22, TV1 + .22, TOP - .05, TOP + .55, DRESS)   # the cornice
    box(m, TU0 + .15, TU1 - .15, TV0 + .15, TV1 - .15, TOP + .5, TOP + 1.2, STONE)    # the parapet
    faces = (((cu, TV0), S), ((TU0, cv), W), ((TU1, cv), E), ((cu, TV1), N))
    for a, b, ang in (((TU0 + 1.3, TV0 + .15), (TU1 - 1.3, TV0 + .15), S), ((TU1 - .15, TV0 + 1.3), (TU1 - .15, TV1 - 1.3), E),
                      ((TU1 - 1.3, TV1 - .15), (TU0 + 1.3, TV1 - .15), N), ((TU0 + .15, TV1 - 1.3), (TU0 + .15, TV0 + 1.3), W)):
        merlons(m, a, b, TOP + 1.18, ang, DRESS, .3)
    door(m, (cu, TV0), S, 1.6, 17.8, 21.2, "pointed", DRESS)                            # the south vestibule's door
    for o, ang in faces:
        if ang != N:
            window(m, o, ang, 1.4, 27.6, 32.6, "pointed", DRESS, fw=.18, proud=.12, depth=.2, n=4, lights=2)
        window(m, o, ang, 1.8, 36.0, 42.0, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=2)
        window(m, o, ang, 2.8, 44.8, 53.8, "pointed", DRESS, fw=.24, proud=.14, depth=.3, pane=LOUVRE, n=5, lights=2, sill=False)
        feat(m, o, ang, rect(-1.75, 1.75, 53.95, 54.2), -.05, .2, DRESS)                # a hood over the belfry lights
    for x, y in TURRETS:
        # the polygonal corner turrets: the full height of the tower, then two free stages, an ogee cap and a gilt finial
        lathe(m, x, y, [(Z0 - .03, .9), (TOP + 1.4, .9)], STONE, 8)
        for z in COURSES + (TOP,):
            lathe(m, x, y, [(z + .02, 1.02), (z + .34, 1.02)], DRESS, 8)
        lathe(m, x, y, [(TOP + 1.35, 1.0), (TOP + 1.65, 1.0), (TOP + 1.65, .78), (TOP + 5.6, .74)], STONE, 8)
        lathe(m, x, y, [(TOP + 5.55, .9), (TOP + 5.85, .9), (TOP + 5.85, .66), (TOP + 7.8, .6)], STONE, 8)
        lathe(m, x, y, [(TOP + 7.75, .82), (TOP + 8.05, .82), (TOP + 8.6, .92), (TOP + 9.6, .62), (TOP + 10.9, .2),
                        (TOP + 11.6, .05)], DRESS, 8)
        lathe(m, x, y, [(TOP + 11.5, .07), (TOP + 11.75, .16), (TOP + 12.0, .07), (TOP + 12.35, .02)], GILT, 6)
        for k in range(8):                                                              # the panelled stages: blind lights
            a = math.tau * k / 8                                                       # the flats face 0, 45, 90... degrees
            if (x - cu) * math.cos(a) + (y - cv) * math.sin(a) > 0:
                feat(m, (x + .684 * math.cos(a), y + .684 * math.sin(a)), a, rect(-.13, .13, TOP + 2.2, TOP + 5.0), -.05, .04, DRESS)
                feat(m, (x + .58 * math.cos(a), y + .58 * math.sin(a)), a, rect(-.11, .11, TOP + 6.2, TOP + 7.4), -.05, .04, LOUVRE)


def build(p):
    m = KitMesh()
    body(m)
    porch(m)
    tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
