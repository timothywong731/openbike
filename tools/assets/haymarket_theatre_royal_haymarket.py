"""The Theatre Royal Haymarket (John Nash, 1820-21; Historic England 1066641, grade I; OSM way 153661824).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/haymarket_theatre_royal_haymarket.py

Nash's stuccoed theatre closing the view east along Charles II Street from St James's Square. Its signature is the giant portico of six
Corinthian columns under a pediment, and behind it the tall sheer attic pierced by a row of round windows, under the frieze, main
cornice and blocking course that run across the whole front; five arched doorways and five architraved windows on the portico's
back wall. The rear to Suffolk Street is four storeys of five windows: a rusticated ground floor, arched first-floor windows and round
attic lights. Slate roofs behind.

The real portico stands out over the Haymarket pavement (the LiDAR finds its pediment 7 m west of the OSM outline). Here it is kept
inside the outline, as the lane rule and the footprint rule ask: the columns stand 20 cm inside the outline's Haymarket edge and the
back wall is set 5.2 m behind them, so the portico keeps its depth and its shadow. Built in the theatre's axis frame (u 30 degrees
north of east, so the Haymarket front faces -u; v along the Haymarket; z metres OD), then turned into the survey frame. Heights
from the EA 1 m LiDAR: the Haymarket pavement 13.1-13.3 m OD, Suffolk Street 10.2-10.5; the pediment's apex about 27.5; the
attic's cornice 28.8-29.2; the roof 31.7. Column spacing, window sizes and the oculi are stylised, after the list entry's
description. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _haymarket_kit import (box, course, door, feat, gable_x, giant, grow, guard, normal, plinth, rect, run, spots, to_uv,   # noqa: E402
                            turn, window, windows)
from city_landmarks import clip, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "theatre-royal-haymarket"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"trh-stucco": "e2d4ba", "trh-shade": "cdbfa5", "trh-trim": "ece1cb", "trh-slate": "897f80"}
STUCCO, SHADE, TRIM, SLATE = FINISH
TH = math.radians(30)
G = 13.25                      # the Haymarket pavement
FU = -21.0                     # the Haymarket edge of the outline
UW = -15.8                     # the portico's back wall
VC = -1.4                      # the front's centre line
COLS = [VC + 3.1 * (k - 2.5) for k in range(6)]
V0, V1 = COLS[0] - .95, COLS[-1] + .95  # the entablature's ends
TOP = 28.0                     # the walls' top, under the frieze
W = math.pi


def pediment(m):
    """The pediment over the entablature: a tympanum, the raking cornices standing 25 cm proud of it."""
    zc, zp = 25.05, 27.55
    slab_x(m, [(V0 + .1, zc), (V1 - .1, zc), (VC, zp)], FU + .25, UW + .3, STUCCO)
    k = (zp - zc) / ((V1 - V0) / 2 - .1)                       # the rake's slope
    for s in (-1, 1):
        e = VC + s * ((V1 - V0) / 2 + .2)
        sec = [(e, zc - .02), (e - s * .7, zc - .02), (VC - s * .02, zp - .02), (VC - s * .02, zp + .42)]
        sec = sec if s < 0 else sec[::-1]
        feat(m, (FU + .02, VC), W, [(-(v - VC), z) for v, z in sec], -.3, -.02, TRIM)
    return k


def build(p):
    m = KitMesh()
    ring = to_uv(p["outline"], TH)
    gmin = p["ground_min"]
    body = clip(ring, lambda q: q[0] - UW + .25)
    walls = grow(body, -.25)                                   # 25 cm inside the outline: the rear's sills and courses stay in it
    front = clip(ring, lambda q: UW + .3 - q[0])
    plinth(m, body, gmin - .3, 10.65, SHADE)                   # the base course, on the outline
    plinth(m, walls, 10.6, TOP + .02, STUCCO)
    plinth(m, front, gmin - .3, G + .3, SHADE)                # the portico's floor, over the pavement's level
    # the portico: six giant Corinthian columns, the entablature (and the ceiling behind it), the pediment
    for v in COLS:
        giant(m, FU + .75, v, G + .28, 23.4, .52, STUCCO, TRIM, 12)
    box(m, FU + .06, UW + .3, V0, V1, 23.38, 24.5, STUCCO)
    box(m, FU + .02, UW + .25, V0 - .04, V1 + .04, 24.45, 25.08, TRIM)
    pediment(m)
    # the portico's back wall: five arched doorways and five architraved windows over them
    for v in spots((UW, V0), (UW, V1), 3.1, 2.4):
        door(m, (UW, v[1]), W, 1.5, G + .3, 17.4, "round", TRIM)
        window(m, (UW, v[1]), W, 1.3, 18.6, 21.4, "square", TRIM, fw=.15)
        feat(m, (UW, v[1]), W, rect(-1.0, 1.0, 21.55, 21.85), -.05, .3, TRIM)   # the window's cornice
    feat(m, (UW, VC), W, rect(-(V1 - V0) / 2 + .2, (V1 - V0) / 2 - .2, 22.4, 22.7), -.05, .12, SHADE)   # a string course
    # the attic's round lights, where the pediment leaves the wall clear
    for v in spots((UW, V0 - .6), (UW, V1 + .6), 2.5, .9):
        d = abs(v[1] - VC)
        if 25.05 + 2.5 * max(0.0, 1 - d / ((V1 - V0) / 2 - .1)) + .2 < 26.4:
            window(m, (UW, v[1]), W, .9, 26.45, 27.35, "round", TRIM, fw=.14, sill=False)
    # the frieze, the main cornice and the blocking course right round; the slate roof
    course(m, walls, TOP - .02, 28.55, .06, TRIM)
    course(m, walls, 28.5, 29.15, .32, STUCCO)
    course(m, walls, 29.1, 29.6, .1, SHADE)
    gable_x(m, UW + 1.2, 17.6, -10.4, 7.8, 29.55, 31.8, SLATE, ov=-.2)
    gable_x(m, 1.4, 17.5, 7.7, 12.9, 29.55, 30.6, SLATE, ov=-.2)
    box(m, -6.9, -4.7, -1.9, .3, 31.0, 33.1, SHADE)             # the auditorium's ventilator on the ridge
    box(m, -7.1, -4.5, -2.1, .5, 33.05, 33.5, TRIM)
    # Suffolk Street: four storeys of five windows; a rusticated ground floor, arched first-floor windows, round attic lights
    i = max(range(len(walls)), key=lambda k: walls[k][0] + walls[(k + 1) % len(walls)][0])
    p0, p1 = walls[i], walls[(i + 1) % len(walls)]
    o, L, ang = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), math.dist(p0, p1), normal(p0, p1)
    for k, z in enumerate((11.3, 12.3, 13.3, 14.3)):
        feat(m, o, ang, rect(-L / 2 + .05, L / 2 - .05, z, z + .08), -.05, .04 + .01 * k, SHADE)   # the rustication's joints
    feat(m, o, ang, rect(-L / 2 + .05, L / 2 - .05, 15.0, 15.4), -.05, .14, TRIM)
    windows(m, p0, p1, 4.8, [(11.0, 13.9, 1.4)], TRIM, margin=2.6, fw=.14)
    windows(m, p0, p1, 4.8, [(16.2, 19.6, 1.5)], TRIM, margin=2.6, kind="round", fw=.15)
    windows(m, p0, p1, 4.8, [(20.8, 23.0, 1.3)], TRIM, margin=2.6, fw=.14)
    windows(m, p0, p1, 4.8, [(24.6, 25.6, .9)], TRIM, margin=2.6, kind="round", fw=.12)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
