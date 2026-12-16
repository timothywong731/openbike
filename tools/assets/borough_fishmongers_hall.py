"""Fishmongers' Hall, London Bridge (Henry Roberts, 1831-34; Historic England 1359203, grade II*; OSM way 143415208).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_fishmongers_hall.py

The livery hall's Greek Revival block in Portland stone at the north end of London Bridge: on the river, a hexastyle Ionic portico
standing on the balustraded terrace over the rusticated, arcaded basement that fronts the river walk; on the east, towards the
bridge, the entrance front with four engaged Ionic columns over a rusticated ground storey; plain fronts with moulded window
architraves elsewhere, a deep cornice and attic, and the raised roof-lit block over the great hall on the north.

Built in the hall's frame: u along its river front (11.8 degrees south of east), v inland, z metres OD, then turned into the survey
frame. Heights from the EA 1 m LiDAR: the ground 4.6-6 m OD, the river terrace 13, the river range 27, the middle range 31-32 (26
over its west strip), the north range 31 with the roof-lit block at 34, the south-west wing 29. Bay spacing, window sizes and the
column count of the east front are stylised, after look-only Wikimedia Commons photographs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import column, door, feat, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "fishmongers-hall"
FINISH = {"fh-stone": "d6cdb6", "fh-shade": "bdb29b", "fh-rustic": "c8bea5", "fh-roof": "8c8a90"}
STONE, SHADE, RUSTIC, ROOF = FINISH
TH = math.radians(-11.8)
G0 = 5.5                       # the street and river-walk level the fronts stand on
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
# blocks: u0, u1, v0, v1, top (the parapet's top)
RIVER = (-12.2, 12.2, -22.1, -12.6, 27.2)
FILLS = ((-11.8, 12.15, -12.6, -10.7, 27.2), (-9.6, 12.1, -10.7, -9.1, 27.2))   # its back, stepping in with OSM's notches
WING = (-16.4, -12.2, -22.0, -12.8, 28.8)
MIDDLE = (-4.0, 12.9, -9.1, 16.0, 31.4)
WEST = (-9.7, -4.0, -10.6, 16.0, 26.2)
NORTH = (-14.0, 12.1, 18.8, 28.4, 31.3)
LINK = (-10.0, 12.0, 16.0, 18.8, 31.3)
TERRACE = (-12.1, 8.1, -28.7, -22.1, 13.0)


def block(m, b, k, cornice=True):
    """A block to its parapet, with a cornice band 0.25 m proud a metre under the top and a coping at the top. Its foot sinks
    into the plinth by a depth of its own (k), so no two blocks' undersides share a plane."""
    u0, u1, v0, v1, top = b
    box(m, u0, u1, v0, v1, G0 - .1 - .02 * k, top, STONE)
    if cornice:
        box(m, u0 - .25, u1 + .25, v0 - .25, v1 + .25, top - 1.45, top - .95, SHADE)
        box(m, u0 - .08, u1 + .08, v0 - .08, v1 + .08, top - .18, top + .02, SHADE)


def tiers(m, o, ang, at, rows, kind="square", frame=SHADE):
    """Windows along one front: at the positions along the wall (u on a north or south front, v on an east or west one), one per
    tier (z0, z1, width). A ground-storey window keeps to a 6 cm frame and no sill, out of the footpath's 2.3 m."""
    for a in at:
        p = (a, o[1]) if ang in (N, S) else (o[0], a)
        for z0, z1, w in rows:
            low = z0 < G0 + 2.6
            window(m, p, ang, w, z0, z1, kind, frame, fw=.2, proud=.06 if low else .18, depth=.14, sill=not low)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, to_uv(p["outline"], TH), G - .3, G0, SHADE)              # the base meets the lowest ground (4.6 m OD)
    for k, b in enumerate((RIVER, WING, MIDDLE, WEST, NORTH)):
        block(m, b, k)
    block(m, LINK, 5, cornice=False)
    for k, b in enumerate(FILLS):
        block(m, b, 6 + k, cornice=False)
    # the river terrace: the rusticated basement's arcade on the river walk, a string course, the balustrade
    u0, u1, v0, v1, top = TERRACE
    box(m, u0, u1, v0, v1, G0 - .25, top, RUSTIC)
    box(m, u0 - .15, u1 + .15, v0 - .15, v1 - .2, top - .45, top - .1, SHADE)
    for a in (-10.4, -7.2, -4.0, -.8, 2.4, 5.6):
        window(m, (a, v0), S, 2.0, 6.0, 10.9, "round", SHADE, fw=.28, proud=.08, depth=.3)
    for (x0, x1, y0, y1) in ((u0 + .02, u1 - .02, v0 + .02, v0 + .35), (u0 + .04, u0 + .35, v0 + .3, v1 - .02),
                             (u1 - .35, u1 - .04, v0 + .3, v1 - .02)):
        box(m, x0, x1, y0, y1, top, top + .25, SHADE)                   # the balustrade: plinth, dies and rail
        box(m, x0, x1, y0, y1, top + .95, top + 1.12, SHADE)
    for k in range(int((u1 - u0) / .5)):
        a = u0 + .3 + k * .5
        box(m, a - .07, a + .07, v0 + .1, v0 + .25, top + .25, top + .95, SHADE)
    for k in range(int((v1 - v0 - .35) / .5)):
        a = v0 + .7 + k * .5
        for x in (u0 + .175, u1 - .175):
            box(m, x - .07, x + .07, a - .07, a + .07, top + .25, top + .95, SHADE)
    # the river portico: six Ionic columns on the terrace, their entablature carried back to the front
    us = [-9.5 + 3.0 * k for k in range(6)]
    for u in us:
        column(m, u, -24.2, top, 24.6, .55, STONE)
    box(m, us[0] - 1.0, us[-1] + 1.0, -25.0, RIVER[2], 24.6, 25.6, STONE)    # architrave and frieze
    box(m, us[0] - 1.25, us[-1] + 1.25, -25.25, RIVER[2], 25.6, 26.05, SHADE)  # cornice
    box(m, us[0] - 1.0, us[-1] + 1.0, -25.0, RIVER[2], 26.05, 27.0, STONE)    # the attic over it
    # the river range: the basement's string course at terrace level, and two tiers of windows in the order
    box(m, RIVER[0] - .1, RIVER[1] + .1, RIVER[2] - .1, RIVER[2] + .3, 12.7, 13.2, SHADE)
    tiers(m, (0, RIVER[2]), S, [-11.0, -8.0, -5.0, -2.0, 1.0, 4.0, 7.0, 10.3], [(14.4, 18.7, 1.4), (20.2, 23.0, 1.3)])
    tiers(m, (0, RIVER[2]), S, [10.3], [(7.0, 10.6, 1.3)])
    tiers(m, (RIVER[1], 0), E, [-20.0, -16.5, -13.0], [(7.2, 10.6, 1.3), (14.4, 18.7, 1.4), (20.2, 23.0, 1.3)])
    tiers(m, (WING[0], 0), W, [-20.4, -17.4, -14.4], [(7.2, 10.6, 1.2), (13.6, 17.4, 1.3), (19.6, 22.8, 1.2), (24.0, 26.4, 1.1)])
    # the east front to the bridge: a rusticated ground storey, the entrance, four engaged Ionic columns over it
    ue = MIDDLE[1]
    box(m, ue - .08, ue + .12, MIDDLE[2] + .3, MIDDLE[3] - .3, G0 - .22, 12.4, RUSTIC)
    box(m, ue - .05, ue + .22, MIDDLE[2] + .2, MIDDLE[3] - .2, 12.4, 12.9, SHADE)
    vc = (MIDDLE[2] + MIDDLE[3]) / 2
    door(m, (ue + .12, vc), E, 2.6, G0, 10.2, "round", SHADE)
    for v in (-1.25, 1.75, 4.75, 7.75):
        column(m, ue - .1, vc - 3.25 + v, 12.9, 27.4, .48, STONE, along_u=False)
    tiers(m, (ue + .12, 0), E, [vc - 7.8, vc - 4.8, vc + 4.8, vc + 7.8, vc + 10.8], [(7.0, 10.6, 1.3)])
    tiers(m, (ue, 0), E, [vc - 10.6, vc - 7.6, vc + 7.6, vc + 10.6], [(14.2, 18.8, 1.4), (20.4, 23.6, 1.3), (24.8, 27.0, 1.2)])
    tiers(m, (ue, 0), E, [vc - 3.0, vc, vc + 3.0], [(14.2, 18.8, 1.3), (20.4, 23.6, 1.2)])
    box(m, ue - .05, ue + .25, MIDDLE[2] + .2, MIDDLE[3] - .2, 27.4, 28.4, SHADE)      # the order's entablature
    # the north range on Upper Thames Street, and its west and east ends
    tiers(m, (0, NORTH[3]), N, [-12.6, -8.2, -5.0, -1.8, 1.4, 4.6, 7.8, 10.8], [(7.0, 10.6, 1.3), (13.0, 17.6, 1.4),
                                                                                 (19.6, 23.2, 1.3), (25.0, 28.0, 1.2)])
    tiers(m, (NORTH[0], 0), W, [21.0, 24.0, 27.0], [(7.0, 10.6, 1.2), (13.0, 17.6, 1.3), (19.6, 23.2, 1.2), (25.0, 28.0, 1.1)])
    tiers(m, (NORTH[1], 0), E, [19.5, 22.5, 25.5], [(7.0, 10.6, 1.2), (13.0, 17.6, 1.3), (19.6, 23.2, 1.2), (25.0, 28.0, 1.1)])
    tiers(m, (WEST[0], 0), W, [-7.0, -3.5, 0.0, 3.5, 7.0, 10.5, 14.0], [(7.0, 10.6, 1.2), (13.0, 17.0, 1.3), (19.0, 22.6, 1.2)])
    # the great hall's raised roof-lit block, its clerestory and a low lead roof
    box(m, -8.5, 2.5, 19.5, 26.5, 31.3, 33.2, STONE)
    for a in (-7.0, -4.8, -2.6, -.4, 1.6):
        window(m, (a + .45, 19.5), S, .9, 31.7, 32.8, "square", SHADE, fw=.12, proud=.06, depth=.1, sill=False)
        window(m, (a + .45, 26.5), N, .9, 31.7, 32.8, "square", SHADE, fw=.12, proud=.06, depth=.1, sill=False)
    from city_landmarks import slab_x
    slab_x(m, [(19.3, 33.15), (26.7, 33.15), (23.0, 34.0)], -8.7, 2.7, ROOF)
    # roofs behind the parapets: low lead flats
    for u0, u1, v0, v1, top in (RIVER, MIDDLE, NORTH):
        box(m, u0 + .6, u1 - .6, v0 + .6, v1 - .6, top - .2, top + .35, ROOF)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
