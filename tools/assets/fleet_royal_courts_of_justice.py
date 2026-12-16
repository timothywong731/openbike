"""The Royal Courts of Justice, Strand (G E Street, 1873-82; Historic England 1264258, grade I; OSM way 2335557, the whole block).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/fleet_royal_courts_of_justice.py

Street's Victorian Gothic law courts in pale Portland stone with banded courses. From the Strand: the long front of steep slate roofs
and gabled dormers over three storeys of pointed windows (the ground floor an arcade of deep pointed openings), stepping forward and
back along the street; the main entrance, a deep pointed arch of many orders under a tall gable, flanked by octagonal stair turrets
with spirelets; small turrets with spirelets along the front; at the east end, on the corner of Bell Yard, the clock tower: square,
banded, with its louvred belfry, corner pinnacles, a steep slate spire with lucarnes and a vane, and the great clock on the Strand
face; behind the front the Great Hall's long steep roof and its south gable between two turrets; the side ranges along Bell Yard and
the west end round their courtyards.

Budget 22 000 triangles, not 15 000: the footprint is the biggest of any landmark (18 900 m2, a 155 m Strand front and two 130 m side
fronts), and the front is what riders know it by: its rhythm of pointed windows, dormer gables and spirelets needs the extra
triangles. The back ranges are plain masses, the side fronts two rows of windows.

Built in the block's frame: u along the Strand (14 degrees clockwise of the survey's x, +u west towards St Clement Danes), v north
to south (+v faces the Strand), z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR
(lm163_fleet_survey.json and DSM probes in this frame): the Strand pavement at 13.4-14.1 m OD, the courtyards inside at 12.1-13;
the front's walls stepping between v 63 and 72 (the deep recess at u 14-28 is the main entrance, its octagonal turrets the outline's
two big bumps either side); the Strand range's eaves at 33-36 m OD and its ridges 40-42; the clock tower's body to about 44 and its
spire's tip at 62.2 (the DSM top) at u -72, v 62; the Great Hall's ridge 48-52 running north-south at u 22-28 from v -30 to 48, with
52 m peaks at its south end (its turrets); the back ranges 30-38. Guessed from look-only Wikimedia Commons photographs ("Royal Courts
of Justice, London.jpg", "Royal Courts of Justice Strand.jpg"): the storey heights, the window and bay sizes, the dormer gables'
spacing, the portal's size, the turrets' heights, the clock's size and level. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fleet_kit import feat, gable_x, gable_y, guard, plinth, rect, run, turn, window   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from city_landmarks import box, lathe, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-courts-of-justice"
FINISH = {"rc-stone": "dcd2bc", "rc-shade": "c4b8a0", "rc-band": "b5a68c", "rc-slate": "7e7371", "rc-lead": "8c8a93",
          "rc-door": "4a3a30", "rc-louvre": "5a524a", "rc-dial": "e6dab4", "rc-gilt": "d9a52a"}
STONE, SHADE, BAND, SLATE, LEAD, DOOR, LOUVRE, DIAL, GILT = FINISH
TH = math.radians(-14.0)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 13.4                   # the Strand's pavement, m OD
Z0 = 13.6                       # the walls' foot, in the plinth
VB = 56.4                       # the Strand range's back wall
EAVE, RIDGE = 33.6, 41.5
# the Strand front, east to west: (u0, u1, front v), each 0.3 m inside the OSM outline; E is the main entrance's recess
SEGS = [(-66.4, -46.9, 65.8), (-46.9, -36.4, 66.7), (-36.4, -22.45, 65.1), (-22.4, 7.6, 67.9), (7.6, 13.6, 65.5),
        (28.7, 43.1, 66.3), (43.1, 64.7, 70.9)]
ENTRY = (13.6, 28.65, 62.7)
# the turrets on the front (u, v, circumradius, shaft top, spire top): on the outline's bumps, inside them
TURRETS = [(-83.0, 65.5, 1.0, 38.6, 44.5), (-45.5, 67.7, .7, 36.2, 41.6), (-36.2, 67.3, 1.0, 37.4, 44.0), (-24.0, 67.9, 1.0, 37.4, 44.0),
           (-13.6, 68.8, .6, 36.0, 40.8), (3.3, 69.4, 2.98, 40.2, 48.6), (38.9, 70.3, 3.68, 41.0, 50.0), (54.6, 71.75, .65, 36.0, 41.0),
           (64.7, 71.8, .8, 37.0, 42.5)]
# the courtyard block behind the Strand range: the OSM outline south of v 56.6, 0.2 m inside it (shapely, simplified 0.5 m)
BACK = [(-60.5, 56.4), (-60.3, 51.4), (-61.5, 50.3), (-61.1, 45.0), (-60.1, 44.1), (-59.9, 41.8), (-69.5, 41.4), (-68.5, 15.7),
        (-70.2, 15.0), (-70.0, 11.8), (-72.8, 11.7), (-72.4, 1.3), (-69.8, 1.4), (-69.3, -11.2), (-67.2, -11.1), (-65.7, -48.2),
        (-68.8, -48.4), (-68.2, -63.7), (-65.0, -63.6), (-64.5, -74.6), (-46.4, -73.8), (-46.6, -68.7), (-45.4, -68.7), (-44.6, -66.9),
        (-45.6, -65.3), (-47.4, -64.7), (-47.7, -58.6), (-39.0, -58.3), (-38.8, -62.6), (-28.7, -62.2), (-29.0, -57.9), (-18.1, -57.5),
        (-17.6, -71.7), (9.1, -70.0), (9.2, -71.2), (44.8, -69.8), (44.7, -68.6), (57.8, -68.0), (57.8, -68.9), (70.6, -68.3),
        (69.4, -42.2), (71.2, -42.2), (70.9, -35.2), (69.1, -35.3), (68.4, -18.9), (69.9, -18.9), (69.5, -8.9), (71.2, -8.8),
        (70.7, 3.6), (69.1, 3.5), (68.8, 13.4), (67.1, 13.3), (66.4, 29.5), (67.1, 29.6), (66.6, 39.9), (65.9, 39.8), (65.2, 56.4)]
BACK_TOP = 31.0
_FEET = iter(Z0 - .007 * k for k in range(1000))   # each mass's foot a little lower than the last: no two bottoms coplanar


def bays(u0, u1, pitch, margin):
    n = int((u1 - u0 - 2 * margin) // pitch)
    return [(u0 + u1) / 2 + (k - (n - 1) / 2) * pitch for k in range(n)] if n > 0 else []


def turret(m, u, v, r, z1, top, z0=None):
    """An octagonal stone turret from z0 to z1, banded, its cornice, and a slate spirelet with a gilt knob to top."""
    z0 = next(_FEET) if z0 is None else z0
    lathe(m, u, v, [(z0, r), (z1, r)], STONE, 8)
    for a, b in ((19.75, 20.3), (26.45, 27.0)):                                   # off the courses' planes
        if z0 < a and b < z1 - .1:
            lathe(m, u, v, [(a, r + .06), (b, r + .06)], SHADE, 8)
    lathe(m, u, v, [(z1 - .1, r + .14), (z1 + .4, r + .14)], SHADE, 8)
    lathe(m, u, v, [(z1 + .35, r * .98), (top - .35, .07)], LEAD, 8)
    lathe(m, u, v, [(top - .45, .05), (top - .25, .16), (top, .03)], GILT, 4)


def front(m, k0, u0, u1, vf, eave):
    """One run of the Strand range: its wall, string courses, three storeys of pointed windows, the roof and dormer gables."""
    box(m, u0 - .03, u1 + .03, VB, vf, next(_FEET), eave, STONE)
    mid, half = (u0 + u1) / 2, (u1 - u0) / 2
    for z0, z1, c in ((19.8, 20.25, SHADE), (26.5, 26.95, SHADE), (eave - .7, eave + .12, SHADE), (15.6, 15.85, BAND),
                      (23.2, 23.45, BAND), (29.2, 29.45, BAND)):
        feat(m, (mid, vf), N, rect(-half + .01, half - .01, z0, z1), -.07, .16 if c == SHADE else .05, c)
    gable_x(m, u0 - .02, u1 + .02, VB, vf, eave - .05, RIDGE, SLATE)
    for j, u in enumerate(bays(u0, u1, 3.8, 1.3)):
        window(m, (u, vf), N, 2.2, 15.95, 19.6, "pointed", SHADE, fw=.22, proud=.1, depth=.4, n=2)     # the arcade
        for du in (-1.9, 1.9):                                                     # its shafts between the arches
            feat(m, (u + du, vf), N, rect(-.17, .17, 15.82, 19.7), -.04, .2, SHADE)
        window(m, (u, vf), N, 1.9, 21.1, 26.2, "pointed", SHADE, fw=.2, proud=.1, depth=.2, n=2, lights=2, sill=False)
        window(m, (u, vf), N, 1.3, 27.5, 31.6, "square", SHADE, fw=.16, proud=.08, depth=.15, sill=False)
        if (k0 + j) % 3 == 1:                                                       # a gabled stone dormer every third bay
            feat(m, (u, vf), N, [(-2.0, eave - .4), (2.0, eave - .4), (0, eave + 5.4)], -3.2, .22, STONE)
            window(m, (u, vf + .22), N, 1.2, eave + .45, eave + 3.7, "pointed", SHADE, fw=.15, proud=.08, depth=.15, n=2, sill=False)
            lathe(m, u, vf + .05, [(eave + 5.2, .2), (eave + 6.4, .02)], STONE, 4)
    return k0 + len(bays(u0, u1, 3.8, 1.3))


def end_gable(m, u, vf, eave, ang):
    """A stone gable over a run's open end at u, its roof's slate triangle hidden in it, and windows in the end wall."""
    from city_landmarks import slab_x
    slab_x(m, [(VB - .3, eave - .3), (vf + .3, eave - .3), ((VB + vf) / 2, RIDGE + .1)], u - .2, u + .08, STONE)
    for v in bays(VB, vf, 4.0, 1.2):
        window(m, (u + .03, v), ang, 1.9, 21.1, 26.2, "pointed", SHADE, fw=.2, proud=.1, depth=.2, n=2, lights=2, sill=False)
        window(m, (u + .03, v), ang, 1.3, 27.5, 31.6, "square", SHADE, fw=.16, proud=.08, depth=.15, sill=False)
        window(m, (u + .03, v), ang, 1.6, 15.95, 19.6, "pointed", SHADE, fw=.22, proud=.1, depth=.3, n=2)
    window(m, (u + .08, (VB + vf) / 2), ang, 1.4, eave + .6, eave + 4.0, "pointed", SHADE, fw=.16, proud=.08, depth=.15, n=2,
           sill=False)


def side_windows(m, ring, rows):
    """Two storeys of pointed windows along the long east and west fronts of the courtyard block."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        nu, nv = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        if L < 7 or abs(nu) < .9:
            continue
        ang, d = math.atan2(nv, nu), ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        for t in bays(0, L, 4.2, 1.2):
            o = (a[0] + d[0] * t, a[1] + d[1] * t)
            for z0, z1 in rows:
                window(m, o, ang, 1.5, z0, z1, "pointed", SHADE, fw=.18, proud=.1, depth=.15, n=2, sill=False)


def clock_tower(m):
    """The clock tower on the corner of Bell Yard: banded body, belfry, pinnacles, slate spire with lucarnes, and the clock."""
    u0, u1, v0, v1 = -78.6, -67.2, 56.6, 68.0
    cu, cv, h = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2
    box(m, u0, u1, v0, v1, next(_FEET), 44.0, STONE)
    for k in range(7):                                                              # the banded courses, up to the clock's head
        z = 16.2 + 1.9 * k
        c = SHADE if k in (2, 6) else BAND
        box(m, u0 - .05, u1 + .05, v0 - .05, v1 + .05, z, z + (.45 if c == SHADE else .3), c)
    box(m, u0 - .3, u1 + .3, v0 - .3, v1 + .3, 43.5, 44.3, SHADE)                   # the cornice
    for ang, o in ((N, (cu, v1)), (W, (u0, cv)), (E, (u1, cv)), (S, (cu, v0))):
        window(m, o, ang, 3.2, 36.3, 42.9, "pointed", SHADE, fw=.3, proud=.14, depth=.3, pane=LOUVRE, n=3, lights=2)
        if ang != N:
            window(m, o, ang, 1.5, 29.2, 33.6, "pointed", SHADE, fw=.2, proud=.1, depth=.2, n=2)
    for su in (-1, 1):                                                              # the corner pinnacles
        for sv in (-1, 1):
            x, y = cu + su * (h - .6), cv + sv * (h - .6)
            lathe(m, x, y, [(44.25, .75), (47.2, .75), (47.2, .9), (47.6, .9)], STONE, 8)
            lathe(m, x, y, [(47.55, .7), (51.2, .05)], LEAD, 8)
    # the spire: a square slate pyramid, its lucarnes, and the gilt vane on the tip at the DSM's 62.2 m OD
    lathe(m, cu, cv, [(44.2, (h - .45) * math.sqrt(2)), (61.2, .16)], SLATE, 4)
    for ang in (N, W, E, S):
        c, s = math.cos(ang), math.sin(ang)
        o = (cu + c * 3.6, cv + s * 3.6)                                            # the slope is 4.1 m out at 48 m OD
        feat(m, o, ang, rect(-.75, .75, 48.0, 50.2), -1.0, .75, STONE)
        feat(m, o, ang, [(-.95, 50.1), (.95, 50.1), (0, 51.5)], -1.0, .78, STONE)
        feat(m, o, ang, rect(-.42, .42, 48.3, 49.8), -.2, .77, LOUVRE)
    m.beam((cu, cv, 60.9), (cu, cv, 62.2), .06, GILT, 4)
    lathe(m, cu, cv, [(61.3, .05), (61.45, .2), (61.6, .05)], GILT, 6)
    m.beam((cu - .1, cv, 61.9), (cu + .8, cv, 61.9), .04, GILT, 4)
    # the clock on the Strand face: its case on a corbel, the dial and hands, kept within 0.4 m of the wall
    feat(m, (cu, v1), N, rect(-.9, .9, 21.85, 23.85), -.05, .3, SHADE)
    feat(m, (cu, v1), N, rect(-2.0, 2.0, 23.75, 28.6), -.05, .38, LOUVRE)
    feat(m, (cu, v1 + .38), N, [(1.6 * math.cos(t), 26.2 + 1.6 * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))], -.02,
         .03, DIAL)
    feat(m, (cu, v1 + .41), N, rect(-.05, .05, 26.15, 27.3), -.01, .02, LOUVRE)
    feat(m, (cu, v1 + .41), N, rect(-.8, 0, 26.17, 26.27), -.005, .025, LOUVRE)
    lathe(m, cu, v1 + .05, [(28.55, .5), (29.1, .35), (29.6, .05)], GILT, 6)


def build(p):
    m = KitMesh()
    plinth(m, [(x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)) for x, y in p["outline"]],
           p["ground_min"] - .3, 13.75, SHADE)                                       # the base meets the lowest ground (12.1 m OD)
    # ---- the courtyard block, its parapet, string course and side windows; the back ranges' roofs ----
    plinth(m, BACK, Z0, BACK_TOP, STONE)
    for z0, z1, d in ((BACK_TOP - .45, BACK_TOP + .4, .14), (19.8, 20.2, .1)):
        r = offset(BACK, -d)
        assert simple(r), ("band folds", d)
        plinth(m, r, z0, z1, SHADE)
    side_windows(m, BACK, ((16.2, 19.4), (22.2, 27.2)))
    gable_y(m, -45.0, 41.0, -65.2, -57.2, BACK_TOP + .35, 37.6, SLATE)              # Bell Yard range
    gable_y(m, -40.0, 54.0, 57.6, 65.0, BACK_TOP + .35, 37.4, SLATE)                # the west range
    gable_y(m, -40.0, 40.0, -21.0, -13.0, BACK_TOP + .35, 42.2, SLATE)              # the middle range
    # ---- the Great Hall: walls over the courts, its steep roof, stone gables and the south gable's turrets ----
    box(m, 19.5, 32.5, -30.0, 48.0, 30.0, 39.3, STONE)
    gable_y(m, -30.3, 48.3, 19.5, 32.5, 39.2, 51.6, SLATE)
    for v0, v1 in ((47.9, 48.6), (-30.6, -29.9)):
        slab_y(m, [(19.3, 38.9), (32.7, 38.9), (26.0, 51.35)], v0, v1, STONE)
    window(m, (26.0, 48.6), N, 2.6, 40.6, 47.2, "pointed", SHADE, fw=.28, proud=.1, depth=.2, n=3, lights=2)
    for u in (18.6, 33.4):
        turret(m, u, 48.0, 1.3, 47.0, 52.4, z0=30.2)
    # ---- the Strand range ----
    k = 0
    for i, (u0, u1, vf) in enumerate(SEGS):
        k = front(m, k, u0, u1, vf, EAVE + .025 * i)
    end_gable(m, SEGS[-1][1], SEGS[-1][2], EAVE + .025 * (len(SEGS) - 1), E)       # the west end, seen from St Clement Danes
    # the main entrance: the porch under its tall gable, the deep pointed portal of many orders, a rose over it
    u0, u1, vf = ENTRY
    cu = (u0 + u1) / 2
    box(m, u0, u1, VB, vf, next(_FEET), 31.2, STONE)
    feat(m, (cu, vf), N, [(-7.4, 30.9), (7.4, 30.9), (0, 40.8)], -(vf - VB) + .1, .1, SLATE)
    feat(m, (cu, vf), N, [(-7.3, 30.7), (7.3, 30.7), (0, 40.4)], -.05, .3, STONE)
    feat(m, (cu, vf), N, rect(-7.5, 7.5, 30.3, 31.0), -.08, .32, SHADE)
    lathe(m, cu, vf + .1, [(40.2, .35), (42.3, .03)], STONE, 4)
    for su in (-1, 1):
        lathe(m, cu + su * 7.0, vf - .2, [(30.95, .42), (35.4, .42), (35.4, .55), (35.7, .55)], STONE, 8)
        lathe(m, cu + su * 7.0, vf - .2, [(35.65, .4), (38.6, .03)], LEAD, 8)
    window(m, (cu, vf), N, 7.0, Z0 + .05, 28.0, "pointed", SHADE, fw=.75, proud=.38, depth=2.6, pane=DOOR, n=4, sill=False, foot=.03)
    window(m, (cu, vf + .3), N, 3.0, 32.1, 35.7, "round", SHADE, fw=.3, proud=.1, depth=.2, n=4, lights=3, sill=False)
    # ---- the turrets, the east block and the clock tower ----
    for u, v, r, z1, top in TURRETS:
        turret(m, u, v, r, z1, top)
    box(m, -82.3, -66.4, 53.6, 65.2, next(_FEET), 37.0, STONE)
    gable_x(m, -82.3, -66.4, 53.6, 65.2, 36.95, 44.0, SLATE)
    box(m, -82.35, -66.45, 53.55, 65.25, 19.8, 20.2, SHADE)
    for v in (56.4, 61.6):
        for z0, z1 in ((16.2, 19.4), (22.2, 27.2), (29.2, 33.4)):
            window(m, (-82.3, v), W, 1.5, z0, z1, "pointed", SHADE, fw=.18, proud=.1, depth=.15, n=2, sill=False)
    clock_tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, budget=22000)
