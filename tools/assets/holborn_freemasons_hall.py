"""Freemasons' Hall, 60 Great Queen Street (H. V. Ashley and F. Winton Newman, 1927-33; OSM way 28416499).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/holborn_freemasons_hall.py

Ashley and Newman's art deco hall in Portland stone fills the wedge between Great Queen Street and Wild Street. Its known face is the
corner where the two streets meet, looking down Long Acre: a recessed entrance with two giant columns in antis under an entablature,
the main cornice, then stone stages stepping in like a ziggurat to the tower, whose open belfry has two columns in antis on each face,
under a top stage with an arched window and a stepped cap. The street ranges are plain ashlar with tall windows in regular rows.

Built in the hall's axis frame (u along the corner front, bearing 164 deg; v into the building on the entrance axis, bearing 74 deg;
z metres OD), then turned into the survey frame (x east, y north: no ride passes within 300 m). Measured from OSM and the EA 1 m LiDAR
(lm163_holborn_survey.json and DSM probes in this frame): the corner front is the OSM way's 11.8 m face at v = -51.15; the ground
23.2 m OD there, falling to 21.3 along Wild Street and 19.3 at the back; the main cornice at about 46 m OD, the Grand Temple's roof
in the middle to 48.7 (lm163_holborn_mass.json, _holborn_kit.py); the stages rising to about 55 at the tower's foot, the tower about
8.4 by 7.8 m on the entrance axis, its top 70.8 m OD. The storey heights, window rows, the stages' steps, the entrance's columns and
the belfry's proportions are estimated from look-only Wikimedia Commons photographs ("Freemasons' Hall from Long Acre.jpg", "Front
exterior of Freemasons' Hall, London.jpg"). No emblems, inscriptions, dates or clock: the carved panels are left plain.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import door, feat, plinth, rect, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from _fleet_kit import guard   # noqa: E402
from _holborn_kit import blocks, column, mass, run   # noqa: E402
from _stjames_kit import normal, spots   # noqa: E402
from city_landmarks import box, clip   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "freemasons-hall"
INSCRIPTIONS = {}
FINISH = {"fm-stone": "d6cbb5", "fm-shade": "c4b8a0", "fm-trim": "e0d5bf", "fm-roof": "8e8a88", "fm-void": "9a9080"}
STONE, SHADE, TRIM, ROOF, VOID = FINISH
TH = math.radians(-74.0)
STREET = 21.3                 # the lowest street beside the hall (Wild Street)
ZG = 23.2                     # the corner's pavement
CORNICE = 46.0
UC, VT = 1.4, -43.2           # the tower's axis
S = -math.pi / 2              # the corner front's outward normal (-v)


def cut(ring, u0=-1e3, u1=1e3, v0=-1e3, v1=1e3):
    """The ring clipped to a box."""
    for side in (lambda q: q[0] - u0, lambda q: u1 - q[0], lambda q: q[1] - v0, lambda q: v1 - q[1]):
        ring = clip(ring, side)
    return ring


def build(p):
    m = KitMesh()
    fp = to_uv(p["outline"], TH)
    lo = p["ground_min"] - .3
    mass(m, blocks(NAME), STONE, ROOF)
    # the corner block: the recessed entrance between two antae, the wall over the recess from the entablature up
    plinth(m, cut(fp, v0=-49.4, v1=-43.3), lo - .01, CORNICE + .08, STONE)
    plinth(m, cut(fp, u1=-2.4, v1=-49.3), lo - .02, CORNICE + .04, STONE)
    plinth(m, cut(fp, u0=6.0, v1=-49.3), lo - .03, CORNICE + .05, STONE)
    plinth(m, cut(fp, u0=-2.5, u1=6.1, v1=-49.3), 35.6, CORNICE + .02, STONE)
    plinth(m, cut(fp, -5.1, 8.1, -43.4, -36.9), lo - .04, CORNICE + .06, STONE)          # under the tower (left out of the DSM blocks)
    for u in (-1.1, 4.9):
        column(m, u, -50.2, ZG + .05, 35.62, .62, STONE)
    door(m, (1.9, -49.4), S, 2.6, ZG, 28.6, "square", TRIM)
    window(m, (1.9, -49.4), S, 3.4, 30.0, 34.4, "square", TRIM, fw=.22, lights=3)
    feat(m, (1.9, -51.15), S, rect(-4.8, 4.8, 37.6, 39.2), -.05, .12, SHADE)                # the attic's plain panel
    # the main cornice and the entablature's course right round the hall
    mass(m, [(45.45, 46.25, [offset(fp, -.45)])], TRIM, ROOF)
    plinth(m, offset(fp, -.12), 35.62, 36.3, SHADE)
    # the street ranges' windows: five storeys of tall panes on Great Queen Street and Wild Street, three on the back streets
    rows = [(25.2, 27.9), (29.1, 31.8), (33.0, 35.1), (37.0, 39.7), (40.9, 43.6)]
    for p0, p1 in zip(fp, fp[1:] + fp[:1]):
        if math.dist(p0, p1) < 10 or abs(p0[1] + 51.15) + abs(p1[1] + 51.15) < .5:
            continue                                                                          # the corner front, the short return
        front = p0[1] < -40 or p1[1] < -40
        for o in spots(p0, p1, 3.4 if front else 4.4, 3.2):
            for z0, z1 in rows if front else rows[1:4]:
                window(m, o, normal(p0, p1), 1.3, z0, z1, "square", TRIM, fw=.12, proud=.08, depth=.1, sill=False)
    # the stages stepping in to the tower's foot
    for k, (d, w, vb, z0, z1) in enumerate(((1.0, 11.0, -34.0, 46.2, 48.0), (1.8, 9.0, -35.0, 47.95, 49.9),
                                            (2.6, 7.0, -36.0, 49.85, 51.9), (3.4, 5.4, -37.6, 51.85, 54.4))):
        plinth(m, cut(offset(fp, d), UC - w, UC + w, v1=vb), z0, z1, STONE if k % 2 == 0 else SHADE)
        plinth(m, cut(offset(fp, d - .25), UC - w - .25, UC + w + .25, v1=vb + .25), z1 - .35, z1 + .03 + .02 * k, TRIM)   # its coping
    # the tower: base, the open belfry (corner piers, the core behind two columns a face), entablature, the top stage and the cap
    a, b = 4.2, 3.9
    box(m, UC - a - .1, UC + a + .1, VT - b - .1, VT + b + .1, 54.35, 56.0, SHADE)
    for su in (-1, 1):
        for sv in (-1, 1):
            cu, cv = UC + su * (a - .85), VT + sv * (b - .85)
            box(m, cu - .85, cu + .85, cv - .85, cv + .85, 55.95, 65.45, STONE)
    box(m, UC - a + 1.3, UC + a - 1.3, VT - b + 1.3, VT + b - 1.3, 55.97, 65.47, VOID)   # the belfry's shadowed core
    for k in (-1, 1):
        for sv in (-1, 1):
            column(m, UC + k * 1.15, VT + sv * (b - .75), 56.0, 65.43, .4, STONE)
        for su in (-1, 1):
            column(m, UC + su * (a - .75), VT + k * 1.1, 56.0, 65.43, .4, STONE, along_u=False)
    box(m, UC - a - .15, UC + a + .15, VT - b - .15, VT + b + .15, 65.4, 66.6, STONE)
    box(m, UC - a - .45, UC + a + .45, VT - b - .45, VT + b + .45, 66.55, 67.0, TRIM)
    box(m, UC - a + .4, UC + a - .4, VT - b + .4, VT + b - .4, 66.95, 69.4, STONE)
    window(m, (UC, VT - b + .4), S, 1.8, 67.4, 69.0, "round", TRIM, fw=.16, sill=False)
    box(m, UC - a + 1.0, UC + a - 1.0, VT - b + 1.0, VT + b - 1.0, 69.35, 70.2, SHADE)
    box(m, UC - a + 2.0, UC + a - 2.0, VT - b + 2.0, VT + b - 2.0, 70.15, 70.8, STONE)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
