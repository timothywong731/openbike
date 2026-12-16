"""St Andrew Undershaft, St Mary Axe at Leadenhall Street (the body 1520-32, the tower 15th century, partly rebuilt 1830; Historic
England 1079155, grade I; OSM way 150335045).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_andrew_undershaft.py

The City's late Perpendicular church, which survived the Fire and the Blitz, now under the cluster towers: a ragstone rubble body
with an aisled nave and chancel under one run of flat roofs, the clerestory rising over the aisles, battlemented parapets, big
Perpendicular windows, the chancel projecting slightly at the east, a plain brick vestry to the north-east, and the squat south-west
tower rising on its own beside the clerestory, its rendered top stage with battlements and large pinnacles and the square stair
turret at its north-west corner standing over them (the list entry text, read on britishlistedbuildings.co.uk, which mirrors it).

Built in the church's frame: u along its axis (16.6 degrees clockwise of the survey's x, +u east), v across (+v north), z metres
OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and DSM probes in
this frame): the body u -17.2..14.4 by v -10.4..7.9, the chancel stub to u 16.6, the vestry u 1.2..14.3 by v 7.9..13.7; the
ground 16.6 m OD (15.8 at its lowest); the clerestory's parapet about 30.3 m OD over v -7..1.6, the aisles' about 24.7, the vestry
about 20.3; the tower's top about 38 and the turret's 42.3 m OD. The DSM puts the tower about 2 m west of the outline's south-west
stub; the model stands it on the stub (u -14.9..-10.3, v -12..-7) so its base keeps to the footprint. The window and bay counts,
the stage and string-course heights and the pinnacles' size are guessed from the list entry's description. No lettering.

Lane rule: every wall stands 0.3 m or more inside the outline, so the windows, doors, buttresses and battlements (at most 0.27 m
proud) stay in; no ride's edge comes within 25 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-andrew-undershaft"
FINISH = {"sa-rag": "a49b87", "sa-dress": "d8cfb8", "sa-lead": "8c8a93", "sa-render": "cfc6b2", "sa-brick": "9c5a40",
          "sa-louvre": "4f4840"}
RAG, DRESS, LEAD, RENDER, BRICK, LOUVRE = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-16.6)
STREET = 15.8                         # the lowest ground
Z0 = 15.5                             # every wall's foot
U0, U1, V0, V1 = -16.8, 14.1, -10.1, 7.55   # the body (west of the tower only to v -8.8: the outline steps in there)
NV0, NV1 = -7.0, 1.6                  # the nave and its clerestory
AISLE, CLER = 24.2, 29.8              # parapet tops (the merlons rise 0.6 over them)
TU0, TU1, TV0, TV1 = -14.9, -10.3, -12.0, -6.9   # the tower (overlapping the clerestory 0.1 m)
TOWER = 37.6


def merlons(m, a, b, z, ang, color=RAG, depth=.5):
    """Battlements on the wall top from a to b (u, v), outward normal ang: 0.6 m merlons 1.2 m apart, 3 cm proud of the face."""
    L = math.dist(a, b)
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    k = int((L - 1.2) / 1.2)
    for i in range(k + 1):
        t = (L - 1.2 * k) / 2 + 1.2 * i
        feat(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, [(-.3, z - .02), (.3, z - .02), (.3, z + .6), (-.3, z + .6)], -depth, .03, color)


def body(m):
    box(m, -14.7, U1, V0, V1, Z0, AISLE + .05, RAG)                             # the aisles, east of the tower
    box(m, U0, -14.6, -8.8, V1, Z0 - .01, AISLE, RAG)                                # and west of it
    box(m, -14.65, U1 + .08, V0 - .08, V1 + .08, Z0 - .02, 16.9, DRESS)               # the plinth
    box(m, U0 - .08, -14.62, -8.88, V1 + .06, Z0 - .03, 16.88, DRESS)
    box(m, U0 + .04, U1 - .04, NV0, NV1, AISLE - .5, CLER, RAG)                  # the clerestory
    box(m, U0 - .04, U1 + .04, NV0 - .08, NV1 + .08, CLER - .4, CLER - .2, DRESS)   # its string course
    box(m, U0 + .3, U1 - .3, NV0 + .3, NV1 - .3, CLER - .1, CLER + .15, LEAD)       # its flat lead roof, behind the parapet
    for a, b, ang in (((U0 + .5, NV0), (U1 - .5, NV0), S), ((U1 - .5, NV1), (U0 + .5, NV1), N),
                      ((U0 + .04, NV0 + .5), (U0 + .04, NV1 - .5), W), ((U1 - .04, NV0 + .5), (U1 - .04, NV1 - .5), E)):
        merlons(m, a, b, CLER, ang, DRESS)
    for a, b, ang in (((TU1 + .3, V0), (U1 - .4, V0), S), ((U1 - .4, V1), (U0 + .4, V1), N), ((U0, -8.4), (U0, V1 - .4), W)):
        merlons(m, a, b, AISLE, ang, DRESS)
    box(m, 14.0, 16.2, -5.1, 2.5, Z0 - .06, 23.4, RAG)                                 # the chancel, projecting slightly
    box(m, 14.03, 16.28, -5.18, 2.58, 23.3, 23.7, DRESS)
    box(m, 1.45, 13.95, 7.4, 13.4, Z0 - .07, 20.3, BRICK)                              # the brick vestry
    box(m, 1.4, 14.0, 7.45, 13.45, 20.2, 20.5, DRESS)


def windows(m):
    """Four-light Perpendicular windows in the aisles, three-light ones in the clerestory, the great west and east windows."""
    for u in (-6.5, -2.0, 2.5, 7.0, 11.5):
        window(m, (u, V0), S, 2.6, 18.6, 23.2, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=4)
    for u in (-13.0, -8.5, -4.0, 0.0):
        window(m, (u, V1), N, 2.6, 18.6, 23.2, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=4)
    for u in (-12.0, -7.5, -3.0, 1.5, 6.0, 10.5):
        for v, ang in ((NV0, S), (NV1, N)):
            window(m, (u, v), ang, 2.2, 25.3, 28.6, "pointed", DRESS, fw=.18, proud=.1, depth=.15, n=3, lights=3)
    window(m, (U0, -2.7), W, 4.0, 18.8, 28.4, "pointed", DRESS, fw=.24, proud=.13, depth=.25, n=5, lights=5)
    window(m, (U0, 4.6), W, 2.4, 18.6, 23.0, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=3)
    window(m, (16.2, -1.3), E, 4.4, 17.8, 22.9, "pointed", DRESS, fw=.24, proud=.13, depth=.25, n=5, lights=5)
    window(m, (U1 - .04, -2.7), E, 3.6, 24.6, 28.8, "pointed", DRESS, fw=.2, proud=.12, depth=.2, n=4, lights=4)
    for u in (4.5, 8.0, 11.5):                                                   # the vestry's plain windows
        window(m, (u, 13.4), N, 1.2, 17.0, 19.0, "square", DRESS, fw=.12, proud=.08, depth=.12, sill=False)
    door(m, (-10.5, V1), N, 1.6, 16.6, 19.4, "pointed", DRESS)                   # the north door


def buttresses(m):
    for u in (-4.25, .25, 4.75, 9.25, 13.6):
        feat(m, (u, V0), S, rect(-.4, .4, Z0 + .05, 22.4), -.05, .25, RAG)
        feat(m, (u, V0), S, [(-.46, 22.35), (.46, 22.35), (.46, 22.6), (-.46, 22.6)], -.04, .27, DRESS)


def tower(m):
    cu = (TU0 + TU1) / 2
    box(m, TU0, TU1, TV0, TV1, Z0 - .04, 32.0, RAG)
    box(m, TU0 - .08, TU1 + .08, TV0 - .08, TV1 + .08, Z0 - .05, 16.95, DRESS)
    box(m, TU0 - .03, TU1 + .03, TV0 - .03, TV1 + .03, 31.9, TOWER, RENDER)      # the rendered top stage
    for z in (22.6, 27.6, 31.8):                                                 # string courses
        box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, z, z + .3, DRESS)
    box(m, TU0 - .15, TU1 + .15, TV0 - .15, TV1 + .15, TOWER - .45, TOWER - .15, DRESS)   # the cornice
    for a, b, ang in (((TU0 + .4, TV0), (TU1 - .4, TV0), S), ((TU1, TV0 + .4), (TU1, TV1 - 1.9), E),
                      ((TU1 - .4, TV1), (TU0 + 1.9, TV1), N), ((TU0, TV1 - 1.9), (TU0, TV0 + .4), W)):
        merlons(m, a, b, TOWER, ang, RENDER, .4)
    for x, y in ((TU0 + .4, TV0 + .4), (TU1 - .4, TV0 + .4), (TU1 - .4, TV1 - .4)):   # large corner pinnacles
        box(m, x - .4, x + .4, y - .4, y + .4, TOWER - .05, TOWER + 1.2, RENDER)
        lathe(m, x, y, [(TOWER + 1.15, .62), (TOWER + 3.1, .03)], RENDER, 4)
    # the enriched south doorway between buttresses; windows and louvred belfry lights
    door(m, (cu, TV0), S, 1.5, 16.6, 19.6, "pointed", DRESS)
    for a in (cu - 1.6, cu + 1.6):
        feat(m, (a, TV0), S, rect(-.3, .3, Z0 + .05, 20.8), -.05, .14, RAG)
        feat(m, (a, TV0), S, [(-.34, 20.75), (.34, 20.75), (.34, 21.0), (-.34, 21.6)], -.05, .16, DRESS)
    window(m, (cu, TV0), S, 1.2, 23.6, 26.6, "pointed", DRESS, fw=.17, proud=.1, depth=.15, n=3, lights=2)
    window(m, (TU0, -9.5), W, 1.2, 23.6, 26.6, "pointed", DRESS, fw=.17, proud=.1, depth=.15, n=3, lights=2)
    for o, ang in (((cu, TV0), S), ((TU0, (TV0 + TV1) / 2), W), ((TU1, (TV0 + TV1) / 2), E), ((cu, TV1), N)):
        window(m, o, ang, 1.6, 32.7, 36.4, "pointed", DRESS, fw=.18, proud=.1, depth=.25, pane=LOUVRE, n=3, lights=2, sill=False)
    # the square stair turret at the north-west corner, standing over the battlements
    t0, t1, s0, s1 = TU0 - .05, TU0 + 1.65, TV1 - 1.65, TV1 + .05
    box(m, t0, t1, s0, s1, TOWER - 1.0, 41.6, RENDER)
    box(m, t0 - .1, t1 + .1, s0 - .1, s1 + .1, 41.2, 41.5, DRESS)
    for x, y in ((t0 + .25, s0 + .25), (t1 - .25, s0 + .25), (t0 + .25, s1 - .25), (t1 - .25, s1 - .25)):
        box(m, x - .25, x + .25, y - .25, y + .25, 41.55, 42.3, RENDER)


def build(p):
    m = KitMesh()
    body(m)
    windows(m)
    buttresses(m)
    tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
