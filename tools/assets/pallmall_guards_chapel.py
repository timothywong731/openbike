"""The Guards Chapel, the Royal Military Chapel at Wellington Barracks (Bruce George, 1962-63, round the Victorian apse; Historic
England 1066441, grade II*; OSM way 26637290).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_guards_chapel.py

The chapel rebuilt after the flying bomb of June 1944: a plain modern temple rendered white, a long flat-roofed box with a tall
blank west front over a deep portico of square piers, approached up steps from the parade ground, a window with a cross high in
the front, a full-height glazed slot near the west end of the long sides and a cross in relief on the south wall; at the east end a
lower closed portico of six full-height openings round the old apse (the list entry).

Built in the chapel's axis frame (u along it, 10.7 degrees north of east, +u east; v across it, -v facing Birdcage Walk; z metres
OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 4.7-5.3 m OD, the roof 21-22 inside the whole
outline and the east end's low portico about 9-10. The survey's top (25.0) is a single return; the DSM's cells inside the outline
peak at 23, so the model's top is the west front at 22.6 (TOPS). The steps, the piers' number and size and the openings' sizes are
stylised, after the look-only Wikimedia Commons photographs "Guards Chapel, Wellington Barracks, Birdcage Walk, London -
geograph.org.uk - 2843188.jpg" and "Guards Chapel, Wellington Barracks - geograph.org.uk - 351922.jpg". The memorial cloister on
the north stands outside the outline. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import box, feat, plinth, rect, run, to_uv, turn, window   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "guards-chapel"
INSCRIPTIONS = {}
TOPS = {"guards-chapel": (22.6, "the EA 1 m DSM inside OSM way 26637290: the roof at 21-22 m OD, its highest cells 23; the survey's "
                                "25.0 is a single return")}
FINISH = {"gc-render": "eeebe2", "gc-trim": "f6f4ee", "gc-shade": "d6d1c4", "gc-roof": "8d8a88", "gc-dark": "3b3a3c"}
RENDER, TRIM, SHADE, ROOF, DARK = FINISH
TH = math.radians(10.7)
Z0 = 5.3
U0, U1, V0, V1 = -27.5, 26.2, -8.5, 8.5     # the box; the east portico runs on to 27.6
UP = -24.4                                   # the portico's back wall (the doors)
LINTEL, ROOF_Z, FRONT = 11.6, 21.8, 22.6
N, S, E, W = math.pi / 2, -math.pi / 2, 0.0, math.pi


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    # the nave: walls, coping and a flat roof
    box(m, UP, U1, V0, V1, p["ground_min"] - .1, ROOF_Z, RENDER)
    box(m, UP + .3, U1 - .3, V0 + .3, V1 - .3, ROOF_Z - .1, ROOF_Z + .12, ROOF)
    for v0, v1 in ((V0 - .05, V0 + .3), (V1 - .3, V1 + .05)):
        box(m, UP + .3, U1 + .04, v0, v1, ROOF_Z - .02, ROOF_Z + .3, TRIM)
    box(m, U1 - .3, U1 + .04, V0 + .28, V1 - .28, ROOF_Z - .03, ROOF_Z + .29, TRIM)
    # the west front: a blank slab over the portico, its middle raised, the cross window, the piers, the steps
    box(m, U0, UP + .3, V0 - .04, V1 + .04, LINTEL, FRONT - .9, RENDER)
    box(m, U0 - .03, UP + .3, -3.2, 3.2, FRONT - .92, FRONT, RENDER)
    for a, b in ((V0 - .06, -3.2), (3.2, V1 + .06)):
        box(m, U0 - .02, UP + .3, a, b, FRONT - .92, FRONT - .55, TRIM)
    for a, b in ((V0 - .02, V0 + 1.1), (V1 - 1.1, V1 + .02)):
        box(m, U0 + .02, UP + .02, a, b, p["ground_min"] - .1, LINTEL + .02, RENDER)     # the end walls
    for v in (-4.4, -1.47, 1.47, 4.4):
        box(m, U0 + .35, U0 + 1.3, v - .48, v + .48, Z0 + .58, LINTEL + .02, RENDER)
    for k, (du, z) in enumerate(((0, Z0 + .2), (.35, Z0 + .4), (.7, Z0 + .6))):
        box(m, U0 + du - .01 * k, UP + .02 + .01 * k, V0 + 1.08 + .01 * k, V1 - 1.08 - .01 * k, Z0 - .3 - .01 * k, z, SHADE)
    box(m, U0 + 1.5, UP + .04, V0 + 1.12, V1 - 1.12, LINTEL - .2, LINTEL + .01, SHADE)    # the soffit's edge
    for v in (-4.4, 0.0, 4.4):
        feat(m, (UP, v), W, rect(-1.0, 1.0, Z0 + .6, Z0 + 3.9), -.08, .06, DARK)          # the doors
    window(m, (U0, 0.0), W, 2.6, 16.6, 19.2, "square", TRIM, fw=.12, proud=.06, depth=.35, sill=False)
    feat(m, (U0, 0.0), W, rect(-.11, .11, 16.62, 19.18), -.3, .09, TRIM)               # its cross
    feat(m, (U0, 0.0), W, rect(-1.28, 1.28, 18.0, 18.22), -.31, .08, TRIM)
    # the long sides: the full-height glazed slot near the west end, slit windows high in the nave, the cross in relief on the south
    for v, ang in ((V0, S), (V1, N)):
        window(m, (-19.2, v), ang, 3.0, 7.6, 20.4, "square", TRIM, fw=.15, proud=.08, depth=.4, sill=False)
        for k in range(9):
            window(m, (-10.5 + k * 4.0, v), ang, .55, 14.6, 20.2, "square", TRIM, fw=.08, proud=.05, depth=.15, sill=False)
    feat(m, (-14.0, V0), S, rect(-.16, .16, 13.4, 16.8), -.05, .14, TRIM)
    feat(m, (-14.0, V0), S, rect(-1.0, 1.0, 15.4, 15.72), -.07, .13, TRIM)
    # the east end's closed portico round the apse: six full-height openings, dark behind
    box(m, U1 - .1, 27.55, -6.6, 6.6, p["ground_min"] - .1, 9.6, RENDER)
    box(m, U1 - .1, 27.6, -6.65, 6.65, 9.58, 9.9, TRIM)
    for k in range(6):
        feat(m, (27.55, -5.0 + k * 2.0), E, rect(-.6, .6, Z0 + .3, 8.9), -.3, .02, DARK)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
