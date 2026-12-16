"""His Majesty's Theatre, Haymarket (C J Phipps, 1897; Historic England 1357090, grade II*; OSM way 143641503).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/haymarket_his_majestys_theatre.py

Phipps's French Renaissance theatre in stone on the corner of the Haymarket and Charles II Street. Its signature is the massive square
French dome with a slender octagonal lantern, on a square attic over the middle of the Haymarket front. That front is nine windows
wide: a ground floor of doorways under a cornice, a five-bay centrepiece whose giant Corinthian colonnade makes a loggia across the
first and second floors, giant pilasters between the outer windows, the third floor under the main cornice, then a French mansard
with pairs of pedimented half dormers either side of the attic. The Charles II Street return repeats three bays of the front, then
runs on as a plainer five-storey side elevation to the Royal Opera Arcade. The list entry and the LiDAR put the dome over the middle
of the Haymarket front, not on the corner, so it stands there.

Built in the theatre's axis frame (u 32 degrees north of east, so the Haymarket front faces +u and Charles II Street +v; z metres OD),
then turned into the survey frame. Heights from the EA 1 m LiDAR: the pavements 11.6-12.5 m OD; the main cornice 30.1-30.6; the
mansard and the roofs 31.8-33.7, the stage's fly tower 35; the dome's shoulders about 41 and its crown 44.7; the lantern's top 48.1.
The walls stand 30 cm inside the OSM outline; the colonnade stands in a loggia recessed into the front, inside the outline. The
canopy over the entrances is left off (it would reach over the pavement). Bay sizes, the dormers and the dome's curve are stylised,
after the list entry's description. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _haymarket_kit import (box, course, door, feat, giant, grow, guard, lathe, plinth, rect, run, spots, to_uv,   # noqa: E402
                            turn, window, windows)
from _tower import loft   # noqa: E402
from city_landmarks import clip, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "his-majestys-theatre"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"hm-stone": "dcd0b8", "hm-shade": "c8bca4", "hm-trim": "e8dec9", "hm-slate": "857c7e", "hm-lead": "a9a7b0"}
STONE, SHADE, TRIM, SLATE, LEAD = FINISH
TH = math.radians(32)
G = 12.2                       # the Haymarket pavement
FU = 21.95                     # the Haymarket front
LU = 20.9                      # the loggia's back wall
VC, P = .7, 2.93               # the front's centre line and its bay pitch
BAYS = [VC + P * (k - 4) for k in range(9)]
C0, C1 = VC - 2.5 * P, VC + 2.5 * P   # the centrepiece
NV = 13.88                     # the Charles II Street front
CORNICE = 29.85
N = math.pi / 2


def front_bay(m, v, centre):
    """One bay of the Haymarket front: the ground floor's doorway and its light; the first and second floors' windows (in the loggia
    for the centrepiece); the third floor's."""
    o = (FU + (.25 if centre else 0), v)
    door(m, o, 0, 1.5, 12.65, 15.7, "square", TRIM)
    window(m, o, 0, 1.3, 16.05, 16.85, "square", TRIM, fw=.12, sill=False)
    face = (LU, v) if centre else (FU, v)
    for z0, z1 in ((18.5, 21.3), (22.6, 25.2)):
        window(m, face, 0, 1.35, z0, z1, "square", TRIM, fw=.15)
        feat(m, face, 0, rect(-.95, .95, z1 + .2, z1 + .45), -.05, .3, TRIM)       # the window's cornice
    window(m, (FU + (.25 if centre else 0), v), 0, 1.2, 27.0, 29.0, "square", TRIM, fw=.14)


def side_bay(m, u, plain):
    o = (u, NV)
    if plain:
        for z0, z1 in ((13.0, 15.6), (17.0, 19.4), (20.6, 23.0), (24.2, 26.4), (27.4, 29.2)):
            window(m, o, N, 1.2, z0, z1, "square", TRIM, fw=.13)
        return
    door(m, o, N, 1.5, 12.65, 15.7, "square", TRIM)
    for z0, z1 in ((18.5, 21.3), (22.6, 25.2), (27.0, 29.0)):
        window(m, o, N, 1.3, z0, z1, "square", TRIM, fw=.15)
        feat(m, o, N, rect(-.95, .95, z1 + .2, z1 + .45), -.05, .3, TRIM)


def dormer(m, v):
    """A pedimented half dormer standing on the mansard's front slope."""
    box(m, 19.0, 21.55, v - .95, v + .95, 30.5, 32.75, STONE)
    window(m, (21.55, v), 0, 1.0, 31.55, 32.45, "round", TRIM, fw=.13, sill=False)
    slab_x(m, [(v - 1.15, 32.7), (v + 1.15, 32.7), (v, 33.55)], 19.1, 21.72, TRIM)


def build(p):
    m = KitMesh()
    ring = to_uv(p["outline"], TH)
    inner = clip(grow(ring, -.3), lambda q: NV - q[1])
    face = clip(inner, lambda q: FU - q[0])
    walls = clip(inner, lambda q: LU - q[0])
    plinth(m, ring, p["ground_min"] - .3, 12.6, SHADE)                 # the base, on the outline
    plinth(m, walls, 12.55, CORNICE + .02, STONE)
    # the Haymarket front: the outer bays' wall, the centrepiece's ground floor and its third floor, the loggia between
    for a, b in ((-12.45, C0), (C1, NV - .02)):
        box(m, LU - .02, FU, a, b, 12.58, CORNICE, STONE)
    for z0, z1 in ((12.58, 17.75), (26.55, CORNICE)):
        box(m, LU - .03, FU + .25, C0, C1, z0, z1, STONE)
    for j in range(6):
        giant(m, FU - .5, C0 + P * j, 17.72, 26.58, .36, STONE, TRIM, 12)
    for v in BAYS:
        front_bay(m, v, C0 < v < C1)
    for v in (BAYS[0] - 1.2, (BAYS[0] + BAYS[1]) / 2, (BAYS[7] + BAYS[8]) / 2, BAYS[8] + 1.2):    # the giant pilasters
        feat(m, (FU, v), 0, rect(-.28, .28, 17.8, 26.5), -.05, .22, TRIM)
    for z0, z1, d in ((17.25, 17.8, .32), (26.5, 26.9, .3)):          # the ground floor's cornice, a string course
        box(m, FU - .5, FU + d, BAYS[0] - 1.45, BAYS[8] + 1.45, z0, z1, TRIM)
    # Charles II Street: three bays like the front, then the plainer side elevation
    for u in (FU - 1.6, FU - 4.5, FU - 7.4):
        side_bay(m, u, False)
    for o in spots((-21.0, NV), (FU - 9.2, NV), 3.0, 1.4):
        side_bay(m, o[0], True)
    box(m, FU - 9.0, FU - .3, NV - .5, NV + .3, 17.23, 17.77, TRIM)
    # the main cornice right round, the mansard with its half dormers, the stage's fly tower
    course(m, face, CORNICE - .02, 30.25, .1, TRIM)
    course(m, face, 30.2, 30.62, .3, STONE)
    loft(m, [[(u, v, 30.6) for u, v in face], [(u, v, 33.65) for u, v in grow(face, -1.5)]], SLATE)
    for v in (BAYS[0], BAYS[1], BAYS[7], BAYS[8]):
        dormer(m, v)
    box(m, -20.0, -11.5, -9.0, 4.0, 33.5, 35.1, SHADE)
    # the square attic over the centrepiece, the square French dome, its gallery and the octagonal lantern
    au, h = 17.15, 4.75
    box(m, au - h, FU + .2, VC - h, VC + h, 30.55, 36.0, STONE)
    for v in (VC - 2.4, VC, VC + 2.4):
        window(m, (FU + .2, v), 0, 1.1, 31.4, 34.2, "round", TRIM, fw=.14)
    box(m, au - h - .3, FU + .5, VC - h - .3, VC + h + .3, 35.95, 36.45, TRIM)
    s2 = math.sqrt(2)
    lathe(m, au, VC, [(36.4, 4.5 * s2), (37.6, 4.45 * s2), (39.3, 4.0 * s2), (41.0, 3.2 * s2), (42.6, 2.2 * s2), (43.8, 1.35 * s2),
                      (44.45, 1.1 * s2)], LEAD, 4)
    lathe(m, au, VC, [(44.4, 1.75), (44.75, 1.75)], TRIM, 8)                       # the spreading gallery
    lathe(m, au, VC, [(44.7, .95), (46.6, .95), (46.6, 1.1), (46.9, 1.1), (47.3, .5), (48.1, .05)], LEAD, 8)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
