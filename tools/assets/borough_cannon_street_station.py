"""Cannon Street station (OSM way 140208745): the riverside towers of John Hawkshaw and J. W. Barry's 1866 terminus (listed grade II
in 1972) and the offices built over the tracks since.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_cannon_street_station.py

The station's riverside end: the two square towers of yellow stock brick with stone dressings, about 120 ft high, that once
flanked the train shed's river end and now flank the low office block built over its south half, each with an arcaded top stage,
a stone cornice, a lead cap with a small lantern and a gilded vane. North of it, the atrium building over the middle of the
platforms, and on Cannon Street the tall glass office block raised on its frame over the concourse; between them the tracks lie
open to the sky. Upper Thames Street passes under the atrium between the two stone abutments.

Built in the station's frame: u along its long axis (74.9 degrees, north-north-east: u = -130 is the river), v across, z metres OD,
then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground falls from 12 m OD on Cannon Street to 4 by the river,
the river block's roof 31, the atrium building 46-48 (54 on its north edge), the north block 51, and the towers 47-48. The office
blocks' facades are stylised, after look-only Wikimedia Commons photographs; the towers' stage heights and arcades are guesses.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import GLASS, feat, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "cannon-street-station"
FINISH = {"cs-brick": "c4ab7a", "cs-stone": "ddd3bd", "cs-lead": "7d7e86", "cs-gilt": "d9a52a", "cs-office": "c9c6bf",
          "cs-frame": "aeb3b8", "cs-base": "a39d93"}
BRICK, STONE, LEAD, GILT, OFFICE, FRAME, BASE = FINISH
TH = math.radians(74.9)
G0 = 4.5                        # the plinth's top: the river end's ground (the ground rises to 12 northwards, burying it)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
RIVER = (-123.0, -38.0, -29.5, 32.0, 31.0)          # u0, u1, v0, v1, roof
ATRIUM = (-38.0, 25.0, -29.6, 31.7, 47.6)
RIDGE = (25.0, 31.0, -29.6, 31.7, 54.0)
NORTH = (37.8, 124.8, -35.6, 31.3, 51.2)          # set in so the frame's columns stay inside the outline
TOWERS = ((-129.35, -123.0, -29.35, -23.0), (-129.55, -123.2, 25.6, 31.95))   # quoins and strings stay inside
CURVE = [(-123.0, 22.8), (-129.3, 18.6), (-133.9, 11.6), (-135.4, 7.2), (-136.0, 1.0), (-134.9, -6.4), (-132.6, -11.7),
         (-129.3, -16.3), (-123.0, -20.2)]


def faces(u0, u1, v0, v1):
    """A block's four fronts as (outward angle, a point on it, the wall's span along feat's a axis)."""
    return ((S, (0, v0), u0, u1), (N, (0, v1), -u1, -u0), (W, (u0, 0), -v1, -v0), (E, (u1, 0), v0, v1))


def bands(m, u0, u1, v0, v1, z0, z1, storey, frame, skip=()):
    """Ribbon windows round a block, one band a storey: glass recessed between proud spandrel strips (skip: fronts left out)."""
    for ang, o, a0, a1 in faces(u0, u1, v0, v1):
        if ang in skip:
            continue
        z = z0
        while z + storey <= z1 + .01:
            feat(m, o, ang, rect(a0 + .4, a1 - .4, z + .9, z + storey - .2), -.1, .012, GLASS, True)
            feat(m, o, ang, rect(a0 + .2, a1 - .2, z + storey - .2, z + storey + .02), -.05, .18, frame)
            z += storey
        feat(m, o, ang, rect(a0 + .2, a1 - .2, z0 + .6, z0 + .9), -.05, .18, frame)


def tower(m, u0, u1, v0, v1, top):
    """A riverside tower: the brick shaft with stone quoins and strings, the arcaded top stage, cornice, lead cap, lantern, vane."""
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    box(m, u0, u1, v0, v1, G0 - .15, top, BRICK)
    for x0, x1, y0, y1 in ((u0 - .12, u0 + .5, v0 - .12, v0 + .5), (u1 - .5, u1 + .12, v0 - .12, v0 + .5),
                           (u0 - .12, u0 + .5, v1 - .5, v1 + .12), (u1 - .5, u1 + .12, v1 - .5, v1 + .12)):
        box(m, x0, x1, y0, y1, G0 - .2, top - 1.0, STONE)                               # the quoins
    for z in (G0 + 4.0, 31.6, top - 5.6):
        box(m, u0 - .2, u1 + .2, v0 - .2, v1 + .2, z, z + .45, STONE)                   # string courses
    for ang, o in ((S, (cu, v0)), (N, (cu, v1)), (W, (u0, cv)), (E, (u1, cv))):
        for a in (-1.5, 0.0, 1.5):                                                        # the top stage's arcade
            window(m, (o[0] - a * math.sin(ang), o[1] + a * math.cos(ang)), ang, 1.0, top - 4.9, top - 1.6, "round", STONE,
                   fw=.18, proud=.16, depth=.2, pane=LEAD, sill=False)
        if ang != E:
            window(m, o, ang, 1.2, 25.0, 29.0, "round", STONE, fw=.2, proud=.14, depth=.2)
        if ang == W:
            window(m, o, ang, 1.6, 9.6, 13.4, "round", STONE, fw=.24, proud=.14, depth=.2)
    box(m, u0 - .4, u1 + .4, v0 - .4, v1 + .4, top - .9, top + .1, STONE)                  # the cornice
    box(m, u0 - .1, u1 + .1, v0 - .1, v1 + .1, top + .1, top + .6, STONE)                  # the blocking course
    h = (u1 - u0) / 2
    lathe(m, cu, cv, [(top + .55, h * 1.32), (top + 2.2, h * .95), (top + 3.4, h * .5), (top + 3.7, h * .34)], LEAD, 4)
    lathe(m, cu, cv, [(top + 3.6, .62), (top + 5.0, .62), (top + 5.0, .8), (top + 5.25, .8), (top + 5.25, .4), (top + 6.1, .05)],
          LEAD, 8)
    m.beam((cu, cv, top + 6.0), (cu, cv, top + 7.2), .04, GILT, 4)
    m.beam((cu - .1, cv, top + 6.9), (cu + .8, cv, top + 6.9), .04, GILT, 4)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    ring = to_uv(p["outline"], TH)
    plinth(m, ring, G - .3, G0, BASE)                                                     # the base meets the lowest ground (3.3)
    # the river block: offices to a roof garden at 31 m OD, its curved riverside end between the towers
    u0, u1, v0, v1, roof = RIVER
    box(m, u0, u1, v0, v1, G0 - .1, roof, OFFICE)
    bands(m, u0, u1, v0, v1, G0 + 2.5, roof - 2.0, 3.6, FRAME, skip=(W, E))   # proud strips from 2.6 m up
    curve = CURVE[::-1] if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(CURVE, CURVE[1:] + CURVE[:1])) < 0 else CURVE
    plinth(m, curve, G0 - .12, roof - 1.0, OFFICE)
    for a, b in zip(curve[:-1], curve[1:]):
        o, L = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)
        ang = math.atan2(-(b[0] - a[0]), b[1] - a[1])
        for z in (G0 + 2.4, G0 + 6.0, G0 + 9.6, G0 + 13.2, G0 + 16.8, G0 + 20.4):
            feat(m, o, ang, rect(-L / 2 + .3, L / 2 - .3, z, z + 2.5), -.1, .012, GLASS, True)
    box(m, u0 + .4, u1 - .4, v0 + .4, v1 - .4, roof, roof + 1.1, FRAME)                   # the roof garden's parapet
    # the towers
    for t in TOWERS:
        tower(m, *t, 41.2)
    # the atrium building over the platforms, its open court, and the taller strip on its north edge
    u0, u1, v0, v1, roof = ATRIUM
    for k, (x0, x1, y0, y1) in enumerate(((u0, u1, v0, -1.0), (u0, u1, 6.0, v1), (u0, -11.0, -1.0, 6.0), (7.0, u1, -1.0, 6.0))):
        # The cycleway runs from u=10.3 to 13.3 at 6.3–6.8 m OD. Carry the offices over its full width.
        foot = G0 - .1 - .01 * k
        if x1 > 5:
            if x0 < 5:
                box(m, x0 + .04, 5, y0 + .05, y1 - .05, foot, 12.2, BASE)
            foot = 12.1 + .01 * k
        box(m, x0, x1, y0, y1, foot, roof, OFFICE)
    # Continuous soffit across the court, flanked by two runs of strip lights.
    box(m, 18.6, u1 - .04, v0 + .05, v1 - .05, G0 - .14, 12.2, BASE)
    box(m, 4.9, 18.7, v0 - .1, v1 + .1, 11.88, 12.26, FRAME)
    for x in (7.3, 16.3):
        for y in range(-28, 30, 6):
            box(m, x, x + .36, y, y + 3.6, 11.78, 11.91, "white")
    bands(m, u0, u1, v0, v1, 12.8, roof - 2.0, 3.8, FRAME, skip=(W, E))
    box(m, *RIDGE[:4], G0 - .13, RIDGE[4], FRAME)
    bands(m, *RIDGE[:4], 9.0, RIDGE[4] - 2.0, 3.8, OFFICE, skip=(W,))
    # the north block on Cannon Street: glass between the frame's columns, raised over the concourse
    u0, u1, v0, v1, roof = NORTH
    box(m, u0, u1, v0, v1, G0 - .14, roof, FRAME)
    bands(m, u0, u1, v0, v1, 14.0, roof - 1.5, 3.9, FRAME)
    for ang, o, a0, a1 in faces(u0, u1, v0, v1):
        if ang == W:
            continue
        k = int((a1 - a0) / 9.0)
        for j in range(k + 1):                                                            # the frame's columns
            a = a0 + .6 + (a1 - a0 - 1.2) * j / k
            feat(m, o, ang, rect(a - .45, a + .45, G0, roof + .3), -.08, .45, FRAME)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
