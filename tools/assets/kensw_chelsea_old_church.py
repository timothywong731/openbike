"""Chelsea Old Church (All Saints), Cheyne Walk (Historic England 1189649, grade I; OSM way 85472866).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_chelsea_old_church.py

The parish church on the Embankment at the foot of Old Church Street: a square brick tower of 1670 at its west end and a low brick
body, both destroyed by a parachute mine in 1941 and rebuilt in facsimile on the old foundations (Walter Godfrey; the More Chapel
reopened 1950, the church reconsecrated 1958). The tower rises in four stages, each set back at a brick string course, with
pilaster-like corner piers, a round-headed west door, an oculus, a clock on the middle stage and a louvred round-headed belfry
opening on each face, under a plain parapet. The body is plain brick with round-headed windows (Y-tracery) and oculi between them,
under a deep white-painted eaves cornice and a low hipped slate roof; the chancel projects to the east.

Built in the building's frame (u along the nave, TH from grid east; v north; z metres OD). The outline is OSM's; the tower is the
5.8 m square at its west end (the DSM's 29-30 m OD block), the small rounded annex north-west of it is kept as a low brick block.
Heights from the EA 1 m LiDAR (lm163_kensw_survey.json and DSM probes): the ground 5.3-5.7 m OD, the body's eaves about 14.6 and its
ridge 17.3, the chancel about 12.8, the tower's parapet 29.6-30.2. The stage heights, the bays and the openings are from the
look-only Commons photographs "Chelsea Old Church.jpg" and "Chelsea Old Church 07.JPG". No lettering (the tower's dated stone
tablet is left plain).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import GLASS, door, feat, guard, plinth, run, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from city_landmarks import box, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "chelsea-old-church"
INSCRIPTIONS = {}
FINISH = {"co-brick": "a6624b", "co-brick-shade": "8f523f", "co-white": "ece8dd", "co-slate": "7e7371", "co-stone": "d9cdb4",
          "co-louvre": "5e5048", "co-clock": "f0ece0", "co-hand": "3a3536"}
BRICK, SHADE, WHITE, SLATE, STONE, LOUVRE, CLOCK, HAND = FINISH
TH = math.radians(10.36)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
G = 5.3                                                   # the street at the tower
# the body: the outline east of the tower (the west wall runs through the tower), 4 cm inside it so its walls clear the plinth's
BODY = offset([(-9.72, -9.24), (10.82, -9.24), (10.81, -4.65), (14.5, -4.58), (14.33, 2.93), (11.06, 2.93), (11.06, 7.41),
               (4.03, 7.51), (4.01, 9.76), (-10.01, 10.09), (-10.21, 3.83)], .04)
ANNEX = [(-13.6, 2.0), (-10.05, 2.0), (-10.12, 3.79), (-12.13, 3.77), (-12.55, 4.79), (-13.8, 4.94), (-14.79, 3.93), (-14.45, 2.64)]
TX0, TX1, TY0, TY1 = -13.75, -8.0, -3.63, 2.07            # the tower, on the outline's west and south edges
EAVE, RIDGE, CHANCEL = 14.6, 17.3, 12.8
STAGES = [(G, 12.9, .3), (12.9, 19.0, .22), (19.0, 24.2, .16), (24.2, 28.6, .12)]   # (z0, z1, the corner piers' projection)


def oculus(m, o, ang, z, r, frame=SHADE):
    """A round window: a brick ring proud of the wall and a glazed disc inside it."""
    ring = lambda rr: [(rr * math.cos(t), z + rr * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))]
    feat(m, o, ang, ring(r + .22), -.05, .1, frame)
    feat(m, o, ang, ring(r), -.04, .13, GLASS, True)


def tower(m):
    """Four stages: corner piers on each stage's line (set back at every string course) and the face between them 25 cm behind."""
    tu, tv = (TX0 + TX1) / 2, (TY0 + TY1) / 2
    faces = [(W, (TX0, tv)), (S, (tu, TY0)), (N, (tu, TY1)), (E, (TX1, tv))]
    at = lambda f, inset: (f[1][0] - inset * math.cos(f[0]), f[1][1] - inset * math.sin(f[0]))
    for i, (z0, z1, d) in enumerate(STAGES):
        p, q = .3 - d, .3 - d + .25                                                        # the piers' line, the face's
        box(m, TX0 + q, TX1 - q, TY0 + q, TY1 - q, z0 - (.2 if i == 0 else .05), z1 + .02, BRICK)
        for x in (TX0 + p, TX1 - p - 1.1):
            for y in (TY0 + p, TY1 - p - 1.1):
                box(m, x, x + 1.1, y, y + 1.1, z0 - (.25 if i == 0 else .02), z1 - .01, SHADE)
        if i:                                                                              # the string course at the set-back
            r = .3 - STAGES[i - 1][2] - .08
            box(m, TX0 + r, TX1 - r, TY0 + r, TY1 - r, z0 - .32, z0 + .04, SHADE)
    # the parapet over a string course, with its coping
    box(m, TX0 + .12, TX1 - .12, TY0 + .12, TY1 - .12, 28.3, 28.66, SHADE)
    box(m, TX0 + .2, TX1 - .2, TY0 + .2, TY1 - .2, 28.55, 29.75, BRICK)
    box(m, TX0 + .15, TX1 - .15, TY0 + .15, TY1 - .15, 29.7, 29.9, STONE)
    face = lambda i: .3 - STAGES[i][2] + .25
    for f in faces:
        ang = f[0]
        o = at(f, face(0))
        if ang == W:
            door(m, o, ang, 1.4, G, G + 3.4, "round", SHADE, leaf=LOUVRE)
        if ang != E:
            window(m, o, ang, 1.0, 9.8, 12.1, "round", SHADE, fw=.15, proud=.08, depth=.15, n=4)
        oculus(m, at(f, face(1)), ang, 15.4, .55)
        if ang != E:                                                                       # the clock faces
            o2 = at(f, face(2))
            ring = lambda r, zc=21.6: [(r * math.cos(t), zc + r * math.sin(t)) for t in (math.tau * k / 16 for k in range(16))]
            feat(m, o2, ang, ring(1.1), -.05, .12, SHADE)
            feat(m, o2, ang, ring(.92), -.04, .16, CLOCK)
            feat(m, o2, ang, [(-.04, 21.6), (.04, 21.6), (.04, 22.3), (-.04, 22.3)], .1, .19, HAND)
            feat(m, o2, ang, [(-.02, 21.56), (.5, 21.56), (.5, 21.64), (-.02, 21.64)], .1, .21, HAND)
        window(m, at(f, face(3)), ang, 1.15, 25.0, 27.7, "round", SHADE, fw=.22, proud=.1, depth=.3, pane=LOUVRE, n=5, lights=2)


def body_windows(m):
    """Round-headed windows with oculi between them on the long walls, the east window in the chancel."""
    for a, b in zip(BODY, BODY[1:] + BODY[:1]):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ang = math.atan2(-d[0], d[1])
        if L < 6:
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if abs(ang - E) < .2 and mid[0] > 12:                                              # the chancel's east window
            window(m, mid, ang, 2.2, 8.0, 12.3, "round", SHADE, fw=.22, proud=.1, depth=.2, n=6, lights=3)
            continue
        n = max(1, int((L - 2) / 4.2))
        for k in range(n):
            t = 1 + (L - 2) * (k + .5) / n
            o = (a[0] + d[0] * t, a[1] + d[1] * t)
            if o[1] > TY0 - 1 and o[0] < TX1 + 1.5:
                continue                                                                   # behind the tower or the annex
            if k % 2 == 1 and n > 2:
                oculus(m, o, ang, 11.4, .8)
            else:
                window(m, o, ang, 1.7, 8.0, 12.6, "round", SHADE, fw=.2, proud=.1, depth=.18, n=6, lights=2)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G + .55, SHADE)               # the base meets the lowest ground
    # ---- the body: brick walls, the white eaves cornice, the low hipped roof ----
    plinth(m, BODY, G + .3, EAVE, BRICK)
    cornice = offset(BODY, -.45)
    plinth(m, cornice, EAVE - .05, EAVE + .85, WHITE)
    plinth(m, offset(BODY, .3), EAVE + .8, EAVE + .95, SLATE)                               # the flats round the hipped roof
    u0, u1, v0, v1 = -9.4, 10.5, -8.9, 7.1
    solid(m, [[(u0, v0, EAVE + .9), (u1, v0, EAVE + .9), (u1, v1, EAVE + .9), (u0, v1, EAVE + .9)],
              [(u0 + 7.8, (v0 + v1) / 2 - .05, RIDGE), (u1 - 7.8, (v0 + v1) / 2 - .05, RIDGE),
               (u1 - 7.8, (v0 + v1) / 2 + .05, RIDGE), (u0 + 7.8, (v0 + v1) / 2 + .05, RIDGE)]], SLATE)
    # the chancel's lower roof to the east, over its own cornice
    solid(m, [[(10.6, -4.2, EAVE + .9), (14.0, -4.2, EAVE + .9), (14.0, 2.5, EAVE + .9), (10.6, 2.5, EAVE + .9)],
              [(10.6, -.9, EAVE + 1.9), (11.6, -.9, EAVE + 1.9), (11.6, -.8, EAVE + 1.9), (10.6, -.8, EAVE + 1.9)]], SLATE)
    body_windows(m)
    # ---- the low annex north-west of the tower ----
    plinth(m, ANNEX, G + .3, G + 3.6, BRICK)
    plinth(m, offset(ANNEX, -.08), G + 3.55, G + 3.85, WHITE)
    tower(m)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
