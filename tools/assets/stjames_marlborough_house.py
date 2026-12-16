"""Marlborough House, Pall Mall and The Mall (Christopher Wren, 1709-11, raised by William Chambers in the 1770s; Historic England
1331701, grade I; OSM way 161800467).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/stjames_marlborough_house.py

Wren's house in red brick with Portland stone dressings: a main block between two end wings that stand forward of it on the garden
front towards The Mall, stone quoins at the corners, stone architraves to the sash windows and string courses between the storeys,
a heavy modillioned cornice with a balustrade over it, and Chambers's attic storey over the wings and the garden half of the main
block. On the north, towards Pall Mall, lower wings flank a single-storey stone entrance range under the main block.

Built in the house's axis frame (u along the garden front, 31.7 degrees north of east; v across it, +v towards Pall Mall; z metres
OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 6.6-6.9 m OD; the wings 27-30 (cornice about
25, attic and roof over it); the main block's garden half 25-27 and its middle 19-21; the north wings 19-21 and the entrance
range 13-16. Bay counts, window sizes and the cornice's depth are stylised, after look-only Wikimedia Commons photographs. No
lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stjames_kit import box, door, feat, obox, plinth, rect, run, to_uv, turn, window, windows   # noqa: E402
from city_landmarks import slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "marlborough-house"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"mh-brick": "c4623e", "mh-stone": "e2d6bd", "mh-shade": "cdbfa5", "mh-roof": "8a7f81", "mh-lead": "b0aeb7"}
BRICK, STONE, SHADE, ROOF, LEAD = FINISH
TH = math.radians(31.7)
Z0 = 6.7
WINGS = ((-19.4, -9.6), (8.35, 19.4))     # u ranges; v from V0 to V1
V0, V1 = -18.3, 9.4
MAIN = (-9.65, 8.45, -13.8, 9.4)
NORTH = ((-19.35, -8.1), (9.4, 19.35))   # the north wings, v 9.2 to 17.45
ENTRY = (-8.3, 9.5, 9.2, 15.35)
WING_TOP, MAIN_TOP, NORTH_TOP = 24.8, 21.6, 19.6


def cornice(m, ring, top, k, deep=.38, skip=()):
    """A stone cornice: a frieze band and the corona standing deep out of the walls, capping them (skip: sides left bare)."""
    for i, (p0, p1) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if i in skip:
            continue
        L = math.dist(p0, p1)
        o, ang = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])
        j = i % 2
        feat(m, o, ang, rect(-L / 2 - .1, L / 2 + .1, top - .75 - .01 * k - .01 * j, top - .44 - .01 * j), -.2, .12 + .01 * j, STONE)
        feat(m, o, ang, rect(-L / 2 - deep + .02, L / 2 + deep - .02, top - .46 - .01 * j, top + .03 + .02 * j), -.2, deep + .01 * j, SHADE)


def balustrade(m, p0, p1, z, k=0):
    """Plinth, balusters and rail along the wall p0 -> p1 (counter-clockwise), set back 5 cm from its face."""
    L = math.dist(p0, p1)
    o, ang = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])
    feat(m, o, ang, rect(-L / 2, L / 2, z - .02 - .01 * k, z + .22 + .01 * k), -.26 - .01 * k, -.04, STONE)
    feat(m, o, ang, rect(-L / 2, L / 2, z + .78 + .01 * k, z + .95 + .01 * k), -.27 - .01 * k, -.03, STONE)
    c, s = math.cos(ang), math.sin(ang)
    n = int(L / .36)
    for j in range(n):
        a = -L / 2 + (j + .5) * L / n
        if j % 9 == 4:                                   # a die every nine balusters
            feat(m, o, ang, rect(a - .2, a + .2, z + .2 + .01 * k, z + .8 + .01 * k), -.25, -.035, STONE)
            continue
        x, y = o[0] - .2 * c - a * s, o[1] - .2 * s + a * c
        obox(m, x, y, .065, .065, z + .2 + .01 * k, z + .8 + .01 * k, ang, STONE)


def quoins(m, cu, cv, su, sv, z1):
    """Long-and-short stone quoins up the corner (cu, cv) whose faces look su along u and sv along v."""
    z, k = Z0 + .2, 0
    while z + .55 <= z1:
        a, b = (.75, .4) if k % 2 == 0 else (.4, .75)
        p = .03 + .01 * (k % 2)
        u0, u1 = sorted((cu - su * a, cu + su * p))
        v0, v1 = sorted((cv - sv * b, cv + sv * p))
        box(m, u0, u1, v0, v1, z - .01, z + .55, STONE)
        z, k = z + .55, k + 1


def ring(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .15, SHADE)
    tiers = [(8.0, 10.9, 1.3), (12.4, 15.6, 1.4), (17.2, 19.9, 1.3)]
    # the two wings: three storeys to the cornice, Chambers's attic over it, a balustrade and a low roof
    for k, (u0, u1) in enumerate(WINGS):
        r = ring(u0, u1, V0, V1)
        box(m, u0, u1, V0, V1, Z0 - .05 * k, WING_TOP, BRICK)
        for z in (11.6, 16.6):
            box(m, u0 - .06, u1 + .06, V0 - .06, V1 - .3, z, z + .3 + .01 * k, STONE)      # string courses
        cornice(m, r, WING_TOP, k)
        box(m, u0 + .3, u1 - .3, V0 + .3, V1 - .3, WING_TOP - .1, 27.9, BRICK)            # the attic, set back
        box(m, u0 + .25, u1 - .25, V0 + .25, V1 - .25, 27.9, 28.25, STONE)
        for j, e in enumerate(zip(r[:3], r[1:4])):
            if e[0][1] < 0 or e[1][1] < 0:
                balustrade(m, *e, WING_TOP + .05, 2 * k + j)
        slab_x(m, [(V0 + .5, 28.2), (V1 - .5, 28.2), (V1 - 2.5, 29.6), (V0 + 2.5, 29.6)], u0 + .6, u1 - .6, ROOF)
        su = -1 if k == 0 else 1
        quoins(m, u0 if k == 0 else u1, V0, su, -1, WING_TOP - .8)
        quoins(m, u1 if k == 0 else u0, V0, -su, -1, WING_TOP - .8)
        # windows: the garden front, the outer side, the attic
        windows(m, (u0, V0), (u1, V0), 3.3, tiers, STONE, margin=1.6)
        windows(m, (u0 + .3, V0 + .3), (u1 - .3, V0 + .3), 3.3, [(26.0, 27.3, 1.0)], STONE, margin=1.6)
        side = ((u0, V1), (u0, V0)) if k == 0 else ((u1, V0), (u1, V1))
        windows(m, *side, 3.3, tiers, STONE, margin=1.6)
        side = ((u0 + .3, V1 - .3), (u0 + .3, V0 + .3)) if k == 0 else ((u1 - .3, V0 + .3), (u1 - .3, V1 - .3))
        windows(m, *side, 3.3, [(26.0, 27.3, 1.0)], STONE, margin=1.6)
        inner = ((u1, V0), (u1, MAIN[2])) if k == 0 else ((u0, MAIN[2]), (u0, V0))
        windows(m, *inner, 3.0, tiers, STONE, margin=1.6)
    # the main block: three storeys, the cornice and balustrade, the attic over its garden half
    u0, u1, v0, v1 = MAIN
    box(m, u0, u1, v0, v1, Z0 - .12, MAIN_TOP, BRICK)
    for z in (11.6, 16.6):
        box(m, u0 + .02, u1 - .02, v0 - .06, v0 + 1, z + .02, z + .32, STONE)
    cornice(m, ring(u0, u1, v0, v1), MAIN_TOP, 3)
    balustrade(m, (u0, v0), (u1, v0), MAIN_TOP + .05, 3)
    balustrade(m, (u1, v1), (u0, v1), MAIN_TOP + .05, 4)
    box(m, u0 + .1, u1 - .1, v0 + 1.0, -5.6, MAIN_TOP - .1, 25.0, BRICK)                  # the attic, behind the balustrade
    box(m, u0 + .05, u1 - .05, v0 + .95, -5.55, 25.0, 25.7, STONE)
    box(m, u0 + .6, u1 - .6, -5.6, v1 - .6, MAIN_TOP - .2, MAIN_TOP + .55, LEAD)
    windows(m, (u0, v0), (u1, v0), 3.5, tiers, STONE, margin=1.6)
    windows(m, (u0 + .1, v0 + 1.0), (u1 - .1, v0 + 1.0), 3.5, [(22.4, 24.1, 1.0)], STONE, margin=1.6)
    windows(m, (u1, v1), (u0, v1), 3.5, [(17.2, 19.9, 1.3)], STONE, margin=1.6)
    # the north wings and the entrance range between them, towards Pall Mall
    for k, (a, b) in enumerate(NORTH):
        box(m, a, b, 9.2, 17.45, Z0 - .2 - .03 * k, NORTH_TOP, BRICK)
        cornice(m, ring(a, b, 9.2, 17.45), NORTH_TOP, 5 + k, skip=(0,))
        balustrade(m, (b, 17.45), (a, 17.45), NORTH_TOP + .05, 5 + k)
        windows(m, (b, 17.45), (a, 17.45), 3.3, tiers[:2] + [(16.4, 18.2, 1.2)], STONE, margin=1.6)
        quoins(m, a, 17.45, -1, 1, NORTH_TOP - .8)
        quoins(m, b, 17.45, 1, 1, NORTH_TOP - .8)
    a, b, c, d = ENTRY
    box(m, a, b, c, d, Z0 - .26, 14.6, STONE)
    box(m, a - .15, b + .15, c + .02, d + .2, 14.0, 14.7, SHADE)
    for k in range(5):
        x = a + 2.3 + k * (b - a - 4.6) / 4
        if k == 2:
            door(m, (x, d), math.pi / 2, 2.2, Z0 + .15, 11.6, "round", SHADE)
        else:
            window(m, (x, d), math.pi / 2, 1.6, 8.2, 11.8, "round", SHADE, fw=.14, proud=.08, depth=.15)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
