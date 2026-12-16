"""Leighton House, 12 Holland Park Road, Kensington (OSM way 115594423).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_leighton_house.py

George Aitchison's house and studio for the painter Frederic Leighton (1864-66, extended east 1869-70, the Arab Hall 1877-79,
the winter studio 1889, the top-lit picture gallery 1895), now a museum. Red Suffolk brick with Caen stone dressings in a
restrained Classical manner: the street front's three-bay block of three storeys with stone string courses, a heavy bracketed
stone cornice, white sashes and a stone doorcase; the lower east wing with its stepped brick cresting; the top-lit gallery behind
it; the domed Arab Hall at the west end. The 2022 wing to the west (OSM way 115594422, dark brick) is a separate footprint and is
not modelled.

Built in the building's frame (u east-north-east along Holland Park Road, TH from the survey frame, whose +y faces the albert-hall
ride; v north-north-west, the street front at +v; z metres OD). The plan is OSM's: the main block (u -10.2..4.5), the east wing
(u 4.3..12.2, its bay out to the street), the gallery behind it (u 5.7..15.8, a 1.1 m light well between it and the main block)
and the Arab Hall's stepped square (u -17.8..-10.2). Heights from the EA 1 m LiDAR: the ground 9.0-9.2 m OD; the main block's
roof 21-22; the east wing 16-18; the gallery 22-24 (the DSM top, 23.73); the hall's dome about 22. The front's composition is
from the look-only Commons photograph "Casa de Leighton, Londres, Inglaterra, 2022-11-26, DD 40.jpg"; the bays' spacing, the
storey heights, the dome's profile and the gallery's lantern are estimates. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import door, feat, guard, house, plinth, run, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "leighton-house"
INSCRIPTIONS = {}
BUDGET = 15000
FINISH = {"lh-brick": "b5573c", "lh-brick-shade": "9c4a33", "lh-stone": "ddd0b2", "lh-white": "ece8dd", "lh-slate": "7e7371",
          "lh-lead": "8e8f8c", "lh-door": "4a3f38"}
BRICK, SHADE, STONE, WHITE, SLATE, LEAD, DOOR = FINISH
TH = math.radians(166.57)
N, S, E, W = math.pi / 2, -math.pi / 2, 0.0, math.pi
G = 9.2
A = (-10.05, 4.47, -9.45, 9.7)                 # the main block
CORN = 20.4                                    # its cornice's foot
SILLS = (G + 1.0, G + 4.9, G + 8.5)            # the three floors' sills
COLS = (-7.5, -3.31, 0.9)                      # the front's three bays; the doorcase under the middle one
WING = [(4.3, .6), (12.1, .6), (12.1, 9.28), (10.43, 9.28), (10.43, 11.2), (7.07, 11.2), (7.07, 9.7), (4.3, 9.7)]
HALL = [(-10.0, -9.58), (-10.0, .5), (-12.18, .5), (-12.18, -.21), (-15.74, -.24), (-15.74, -1.42), (-16.84, -1.44),
        (-16.84, -2.58), (-17.8, -2.58), (-17.8, -4.44), (-16.94, -4.44), (-16.94, -5.58), (-16.06, -5.58), (-16.06, -6.84),
        (-12.78, -6.84), (-12.78, -8.18), (-11.49, -8.18), (-11.49, -9.58)]
BAY = [(-10.0, 3.73), (-10.0, 7.33), (-10.29, 7.33), (-11.36, 6.62), (-11.83, 5.6), (-11.63, 4.42), (-10.54, 3.73)]


def sash(m, o, ang, w, z0, h, sill=True):
    window(m, o, ang, w, z0, z0 + h, "square", WHITE, fw=.1, proud=.07, depth=.12, sill=sill)


def ccw(ring):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    return ring if a > 0 else ring[::-1]


def cresting(m, a, b, v, ang, z):
    """Stepped brick cresting along a parapet edge: two-stage merlons set 2 cm behind the wall face."""
    n = int(abs(b - a) / .95)
    for i in range(n):
        u = a + (b - a) * (i + .5) / n
        for lo, hi, half in ((z - .02, z + .55, .3), (z + .54, z + .95, .15)):
            feat(m, (u, v), ang, [(-half, lo), (half, lo), (half, hi), (-half, hi)], -.36, -.02, BRICK)


def build(p):
    m = KitMesh()
    ring = to_uv(p["outline"], TH)
    plinth(m, ring, p["ground_min"] - .3, G + .35, SHADE)                                   # the base meets the lowest ground
    u0, u1, v0, v1 = A
    # ---- the main block: brick, stone string courses, the bracketed cornice, a low hipped slate roof, two stacks ----
    box(m, u0, u1, v0, v1, G - .2, CORN, BRICK)
    for z in (SILLS[1] - .5, SILLS[2] - .45):
        box(m, u0 - .06, u1 + .06, v0 - .06, v1 + .08, z, z + .22, STONE)
    box(m, u0 - .05, u1 + .05, v0 - .05, v1 + .06, CORN - .01, CORN + .3, STONE)              # the frieze
    box(m, u0 - .35, u1 + .35, v0 - .35, v1 + .4, CORN + .29, CORN + .75, STONE)              # the cornice
    k = int((u1 - u0) / .62)
    for i in range(k):                                                                        # its brackets on the front
        u = u0 + (u1 - u0) * (i + .5) / k
        box(m, u - .1, u + .1, v1 + .04, v1 + .36, CORN + .05, CORN + .3, STONE)
    solid(m, [[(u0 - .2, v0 - .2, CORN + .74), (u1 + .2, v0 - .2, CORN + .74), (u1 + .2, v1 + .2, CORN + .74),
               (u0 - .2, v1 + .2, CORN + .74)],
              [(u0 + 3.2, v0 + 3.2, 22.4), (u1 - 3.2, v0 + 3.2, 22.4), (u1 - 3.2, v1 - 3.2, 22.4), (u0 + 3.2, v1 - 3.2, 22.4)]],
          SLATE)
    for cu in (u0 + 1.0, u1 - 1.0):
        box(m, cu - .55, cu + .55, 5.2, 7.0, CORN + .6, 23.2, BRICK)
        box(m, cu - .65, cu + .65, 5.1, 7.1, 23.15, 23.45, STONE)
    lathe(m, u0 + 1.0, 6.1, [(23.4, .22), (23.5, .3), (23.85, .2), (23.95, .08)], STONE, 8)  # the urn on the west stack
    # the front: three bays of sashes over a stone doorcase
    for j, z in enumerate(SILLS):
        for u in COLS:
            if j == 0 and u == COLS[1]:
                continue
            sash(m, (u, v1), N, 1.15 if j else 1.0, z, 2.2 if j < 2 else 1.6)
    feat(m, (COLS[1], v1), N, [(-1.9, G - .04), (1.9, G - .04), (1.9, G + 3.9), (-1.9, G + 3.9)], -.1, .9, STONE)
    feat(m, (COLS[1], v1), N, [(-2.05, G + 3.88), (2.05, G + 3.88), (2.05, G + 4.36), (-2.05, G + 4.36)], -.1, 1.0, STONE)
    for du in (-1.45, 1.45):                                                                  # its pilasters
        feat(m, (COLS[1] + du, v1 + .9), N, [(-.22, G + .3), (.22, G + .3), (.22, G + 3.6), (-.22, G + 3.6)], -.05, .1, STONE)
    door(m, (COLS[1], v1 + .9), N, 1.45, G, G + 3.0, "square", STONE, leaf=DOOR)
    for u in (-7.5, -3.3, .9):                                                                # the rear
        for z in SILLS:
            sash(m, (u, v0), S, 1.1, z, 2.0)
    for v in (1.9, 8.4):                                                                      # the west end, over the hall
        for z in SILLS[1:] if v < 3 else SILLS:
            sash(m, (u0, v), W, 1.0, z, 1.9)
    # ---- the east wing, its bay out to the street, the stepped cresting ----
    wing = ccw(WING)
    plinth(m, wing, G - .21, G + 8.0, BRICK)
    plinth(m, offset(wing, -.05), G + 4.3, G + 4.52, STONE)
    cresting(m, 4.3, 7.07, 9.7, N, G + 8.0)
    cresting(m, 7.07, 10.43, 11.2, N, G + 8.0)
    cresting(m, 10.43, 12.1, 9.28, N, G + 8.0)
    for u in (7.7, 8.75, 9.8):
        sash(m, (u, 11.2), N, .62, G + 1.0, 2.6)
    for u in (8.0, 9.5):
        sash(m, (u, 11.2), N, .9, G + 5.0, 2.0)
    sash(m, (5.7, 9.7), N, 1.0, G + 1.0, 2.6)
    # ---- the top-lit gallery behind it ----
    box(m, 5.66, 15.62, -7.8, .86, G - .23, 21.8, BRICK)
    box(m, 5.6, 15.68, -7.86, .92, 21.75, 22.0, STONE)
    house(m, "u", 7.2, 14.2, -6.2, -.9, 21.9, 22.75, 23.7, STONE, SLATE, ov=.15)
    for v in (-5.6, -2.2):
        for z in (G + 1.0, G + 5.0):
            sash(m, (15.62, v), E, 1.1, z, 2.4)
    for u in (8.2, 13.2):
        sash(m, (u, -7.8), S, 1.1, G + 1.0, 2.4)
    # ---- the Arab Hall: its stepped square, a drum and the dome ----
    hall = offset(ccw(HALL), .06)
    plinth(m, hall, G - .24, G + 8.0, BRICK)
    plinth(m, offset(hall, -.12), G + 7.95, G + 8.3, STONE)
    lathe(m, -14.14, -3.55, [(G + 8.2, 1.8), (G + 9.4, 1.8)], BRICK, 12)
    lathe(m, -14.14, -3.55, [(G + 9.35, 1.95), (G + 9.6, 1.95), (G + 10.6, 1.75), (G + 11.5, 1.25), (G + 12.1, .6), (G + 12.3, .12)],
          LEAD, 12)
    lathe(m, -14.14, -3.55, [(G + 12.25, .08), (G + 12.8, .03)], STONE, 6)
    for v in (-6.0, -1.1):
        sash(m, (-12.78 if v < -5 else -15.74, v), S if v < -5 else N, .9, G + 4.6, 2.0)
    sash(m, (-17.8, -3.51), W, 1.0, G + 4.4, 2.2)
    bay = ccw(BAY)
    plinth(m, bay, G - .25, G + 7.6, BRICK)
    plinth(m, offset(bay, -.08), G + 7.55, G + 7.85, STONE)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
