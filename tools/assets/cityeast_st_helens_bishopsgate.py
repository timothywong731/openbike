"""St Helen's Bishopsgate, Great St Helen's (13th-15th century, with 17th-century repairs; Historic England 1286458, grade I; OSM way
3850933).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityeast_st_helens_bishopsgate.py

The City's medieval double-nave church, which survived the Fire and the Blitz among the towers: the nuns' choir of the priory (north)
and the parish nave (south) side by side under two low-pitched lead roofs, so the west and east ends show two gables side by side,
each with a large Perpendicular window; ragstone rubble walls with pale stone dressings, battlements along the south side, the south
transept and its chapels, the classical doorcase in the south wall, and the small white-painted 17th-century timber bell turret with
its lead cupola and vane over the west end.

Built in the church's frame: u along its axis (2.3 degrees anticlockwise of the survey's x, +u east), v across (+v north), z metres
OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_cityeast_survey.json and DSM probes in this
frame): the body u -21..16.8 by v -6.8..11.1, the transept and chapels u 3..17 by v -16..-6.8; the ground 15 m OD at the west front,
falling to 12 at the east end and 11.1 at the chapels' south-east corner; the roofs at 25-27 m OD (a valley near v 3-4 between the
naves); the chapels about 22-25; the bell turret's peak (33.4 m OD) about 4 m inside the west wall over the valley. The split between
the naves, the wall and ridge heights, the window and bay counts, the battlements and the turret's stages are guessed from the
layout described on Wikipedia ("St Helen's Bishopsgate": the northern half the nuns', the southern the parish's; the bell turret of
the late 17th century). The survey's 34.4 m top is a neighbour. No lettering.

Lane rule: every wall stands 0.3 m or more inside the outline, so the windows, doors, buttresses and
battlements (at most 0.27 m proud) stay in.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-helens-bishopsgate"
FINISH = {"sh-rag": "a49b87", "sh-dress": "d8cfb8", "sh-lead": "8c8a93", "sh-white": "e8e4da", "sh-louvre": "4f4840",
          "sh-gilt": "d9a52a"}
RAG, DRESS, LEAD, WHITE, LOUVRE, GILT = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(2.3)
STREET = 11.1                        # the lowest ground (the chapels' south-east corner)
Z0 = 10.8                            # every wall's foot: the lowest ground less 0.3
U0, U1, V0, VM, V1 = -20.6, 16.4, -6.4, 3.0, 10.8   # the body; VM splits the parish nave (south) and the nuns' choir (north)
CU0, CU1, CV0 = 3.2, 16.7, -15.5     # the transept and chapels (north to the body)
PARAPET, EAVE, RIDGE = 24.6, 24.3, 26.9
CPAR, CRIDGE = 22.6, 24.0
TURRET = (-16.6, 4.5)


def merlons(m, a, b, z, ang, depth=.5):
    """Battlements on the wall top from a to b (u, v), outward normal ang: 0.6 m merlons 1.2 m apart, 3 cm proud of the face."""
    L = math.dist(a, b)
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    k = int((L - 1.2) / 1.2)
    for i in range(k + 1):
        t = (L - 1.2 * k) / 2 + 1.2 * i
        feat(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, [(-.3, z - .02), (.3, z - .02), (.3, z + .6), (-.3, z + .6)], -depth, .03, RAG)


def gable(m, u, va, vb, ang, z0, ridge, k=0):
    """A gable end over v va..vb at u, 0.4 m thick and 0.2-0.25 m proud of the wall, with a stone coping band up each slope (k
    staggers the second gable's faces by 2 cm, so two gables meeting over the valley share no plane)."""
    vc, top = (va + vb) / 2, ridge + .35
    o = .02 * k
    u0, u1 = (u - .25 - o, u + .2 + o) if ang == W else (u - .2 - o, u + .25 + o)
    slab_x(m, [(va, z0), (vb, z0), (vc, top)], u0, u1, RAG)
    for a, e in ((va - .07, vc + .06), (vb + .07, vc - .06)):                     # the coping: a band up each slope, past the apex
        slab_x(m, [(a, z0 - .15), (e, top - .15), (e, top + .25), (a, z0 + .25)], u0 - .07, u1 + .07, DRESS)


def nave_windows(m):
    """The Perpendicular windows: three in the south wall west of the transept, five in the north wall, the two great windows at
    each end, and the transept's and chapels'."""
    for u in (-16.0, -11.5, -3.6):
        window(m, (u, V0), S, 2.4, 16.8, 22.2, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)
    for u in (-14.5, -8.0, -1.5, 5.0, 11.5):
        window(m, (u, V1), N, 2.4, 16.8, 22.2, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)
    for va, vb in ((V0, VM), (VM, V1)):
        vc = (va + vb) / 2
        window(m, (U0, vc), W, 4.0, 17.8, 23.4, "pointed", DRESS, fw=.24, proud=.13, depth=.25, n=5, lights=4)
        window(m, (U1, vc), E, 4.6, 14.6, 23.4, "pointed", DRESS, fw=.24, proud=.13, depth=.25, n=5, lights=5)
    for u in (6.6, 13.2):
        window(m, (u, CV0), S, 2.6, 14.6, 20.6, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)
    window(m, (CU1, -11.0), E, 2.6, 14.0, 20.6, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)
    window(m, (CU0, -9.0), W, 2.2, 17.4, 21.0, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)


def buttresses(m):
    """Shallow buttresses between the north windows and at the south-west, two stages (0.25 m proud: the outline allows no more)."""
    for (u, v), ang in ([((u, V1), N) for u in (-17.9, -11.25, -4.75, 1.75, 8.25, 14.6)] + [((u, V0), S) for u in (-18.6, -13.75)]):
        feat(m, (u, v), ang, rect(-.4, .4, Z0 + .05, 19.6), -.05, .25, RAG)
        feat(m, (u, v), ang, [(-.46, 19.55), (.46, 19.55), (.46, 19.8), (-.46, 19.8)], -.04, .27, DRESS)
        feat(m, (u, v), ang, rect(-.3, .3, 19.75, 22.6), -.03, .15, RAG)


def doors(m):
    """The west door of the parish nave, the transept's west door, and the south doorcase with its pediment."""
    door(m, (U0, -5.0), W, 1.6, 15.0, 17.6, "pointed", DRESS)
    door(m, (CU0, -13.2), W, 1.8, 15.0, 17.8, "pointed", DRESS)
    o = (-7.6, V0)
    door(m, o, S, 1.6, 15.0, 17.6, "square", DRESS)
    for a in (-1.25, 1.05):                                                          # the doorcase: pilasters and a pediment
        feat(m, o, S, [(a, 15.0), (a + .2, 15.0), (a + .2, 18.1), (a, 18.1)], -.05, .2, WHITE)
    feat(m, o, S, [(-1.5, 18.05), (1.5, 18.05), (1.5, 18.35), (-1.5, 18.35)], -.07, .24, WHITE)
    feat(m, o, S, [(-1.6, 18.3), (1.6, 18.3), (0, 19.2)], -.09, .22, WHITE)


def turret(m):
    """The bell turret: a white square timber stage, an open belfry with an arch each side, the lead cupola, its ball and vane."""
    x, y = TURRET
    box(m, x - 1.3, x + 1.3, y - 1.3, y + 1.3, 24.0, 28.6, WHITE)
    box(m, x - 1.42, x + 1.42, y - 1.42, y + 1.42, 28.5, 28.8, LEAD)
    box(m, x - 1.1, x + 1.1, y - 1.1, y + 1.1, 28.75, 30.95, WHITE)
    for ang, o in ((E, (x + 1.1, y)), (W, (x - 1.1, y)), (N, (x, y + 1.1)), (S, (x, y - 1.1))):
        window(m, o, ang, 1.0, 29.05, 30.65, "round", WHITE, fw=.12, proud=.06, depth=.3, pane=LOUVRE, n=4, sill=False)
    box(m, x - 1.25, x + 1.25, y - 1.25, y + 1.25, 30.9, 31.15, WHITE)
    lathe(m, x, y, [(31.1, 1.05), (31.5, 1.0), (32.0, .8), (32.5, .45), (32.9, .15), (33.05, .06)], LEAD, 8)
    lathe(m, x, y, [(33.0, .08), (33.12, .16), (33.28, .08)], GILT, 6)
    m.beam((x, y, 33.25), (x, y, 34.0), .03, GILT, 4)
    m.beam((x - .1, y, 33.75), (x + .55, y, 33.75), .025, GILT, 4)


def build(p):
    m = KitMesh()
    # ---- the transept and chapels: walls, battlements, a low lead roof ----
    box(m, CU0, CU1, CV0, V0 + .15, Z0, CPAR, RAG)
    box(m, CU0 - .08, CU1 + .08, CV0 - .08, V0 + .1, CPAR - .35, CPAR - .15, DRESS)       # the string course under the parapet
    merlons(m, (CU0, CV0), (CU1, CV0), CPAR, S)
    merlons(m, (CU1, CV0), (CU1, V0 - .3), CPAR, E)
    merlons(m, (CU0, V0 - .3), (CU0, CV0), CPAR, W)
    slab_x(m, [(CV0 + .7, CPAR - .3), (V0 + .5, CPAR - .3), ((CV0 + V0) / 2 + .1, CRIDGE)], CU0 + .7, CU1 - .7, LEAD)
    # ---- the body: walls, plinth course, the parapets (battlemented on the south), the two roofs and four gables ----
    box(m, U0, U1, V0, V1, Z0, PARAPET, RAG)
    box(m, U0 - .08, U1 + .08, V0 - .08, V1 + .08, PARAPET - .4, PARAPET - .2, DRESS)    # the string course under the parapet
    merlons(m, (U0 + .8, V0), (U1 - .8, V0), PARAPET, S)
    for k, (va, vb) in enumerate(((V0 + .2, VM + .05), (VM - .05, V1 - .2))):
        vc = (va + vb) / 2
        slab_x(m, [(va, EAVE), (vb, EAVE), (vc, RIDGE)], U0 + .1, U1 - .1, LEAD)
        gable(m, U0, va - .1, vb + .1, W, PARAPET - .35, RIDGE, k)
        gable(m, U1, va - .1, vb + .1, E, PARAPET - .35, RIDGE, k)
    nave_windows(m)
    buttresses(m)
    doors(m)
    turret(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
