"""St Lawrence Jewry, Guildhall Yard (Wren, 1670-86; gutted in 1940 and rebuilt in near facsimile by Cecil Brown, 1954-57; Historic
England 1064673, grade I; OSM way 126469807).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_lawrence_jewry.py

The Corporation's church at the corner of Guildhall Yard and Gresham Street, beside the Guildhall: a pale Portland stone box under a
cornice and attic, round-arched windows in its long walls with small windows in the attic over them, circular windows over the
doorways at either end of the south side, and the east front to the Yard, the richest elevation: an engaged Corinthian portico of four
columns on a high pedestal carrying a pediment set against the attic. The west tower stands out of the plain west front: an
entablature and balustrade with four corner obelisks, a lead-covered lantern and spire, and the gilt gridiron vane (the instrument of
St Lawrence's martyrdom), here a simple stylised grid. The list entry gives the composition; the Wikipedia article "St Lawrence
Jewry" gives the gridiron vane and the four engaged columns on their raised base. Stage heights, window counts and the lantern's form
are stylised.

Built in the church's frame: u along its axis (14.45 degrees clockwise of the survey's x, +u east), v across (+v north), z metres
OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and DSM probes): the
body u -11.5..15.5 by v -8.5..8.2, the tower u -18.5..-11.5 by v -2.5..5.9 (the outline's west bump); the ground 14.6-15.0 m OD; the
walls' top at about 28-29 m OD and the low roof's ridge 32.5-33; the tower's balustrade at about 44-45 and its obelisks 47 (the DSM's
top, 46.7). The DSM loses the slender lead spire: its tip, about 57.5 m OD (some 42 m over the Yard), is a guess. The aisle to the
north (OSM way 126469809) is not part of this model. No lettering.

Lane rule: every wall stands 0.3 m inside the outline (the plinth on it), so the doors, windows and bands (at most 0.25 m proud) stay
in; the portico's columns and pediment stand proud of the east wall only above 18 m OD.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import feat, guard, plinth, run, to_uv, turn, window, column   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-lawrence-jewry"
FINISH = {"lj-stone": "e2d7c1", "lj-dress": "cbbfa8", "lj-lead": "8a8790", "lj-louvre": "4f4840", "lj-gilt": "d9a52a"}
STONE, DRESS, LEAD, LOUVRE, GILT = FINISH
DOOR = "bk-door"
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-14.45)
STREET = 14.59                                   # the lowest ground
U0, U1, V0, V1 = -11.2, 15.15, -8.2, 7.85        # the body's walls, 0.3 m inside the outline
TU0, TU1, TV0, TV1 = -18.15, -11.1, -2.2, 5.6    # the tower
CORNICE, ATTIC = 27.0, 29.3
TOWER = 43.0
VC = (V0 + V1) / 2


def body(m):
    box(m, U0, U1, V0, V1, STREET - .26, CORNICE + .02, STONE)
    box(m, U0 - .1, U1 + .1, V0 - .1, V1 + .1, 17.4, 17.7, DRESS)                     # the pedestal course
    box(m, U0 - .25, U1 + .25, V0 - .25, V1 + .25, CORNICE, CORNICE + .6, DRESS)      # the cornice
    box(m, U0 + .02, U1 - .02, V0 + .02, V1 - .02, CORNICE + .58, ATTIC, STONE)       # the attic
    box(m, U0 - .08, U1 + .08, V0 - .08, V1 + .08, ATTIC - .02, ATTIC + .28, DRESS)   # its coping
    solid(m, [[(u, v, ATTIC + .26) for u, v in ((U0 + .4, V0 + .4), (U1 - .4, V0 + .4), (U1 - .4, V1 - .4), (U0 + .4, V1 - .4))],
              [(u, v, 32.6) for u, v in ((-2.0, VC - .15), (6.0, VC - .15), (6.0, VC + .15), (-2.0, VC + .15))]], LEAD)
    # the south side: a door at either end with a circular window over it, four round-arched windows between, attic windows
    for u in (-8.6, 12.6):
        window(m, (u, V0), S, 1.6, STREET + .68, 18.4, "square", DRESS, fw=.3, proud=.14, depth=.25, pane=DOOR, sill=False, foot=.03)
        feat(m, (u, V0), S, [(.95 * math.cos(t), 21.6 + .95 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.05,
             .14, DRESS)
        feat(m, (u, V0), S, [(.72 * math.cos(t), 21.6 + .72 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.04,
             .17, LOUVRE)
    for u in (-4.75, -.25, 4.25, 8.75):
        window(m, (u, V0), S, 2.2, 18.6, 25.4, "round", DRESS, fw=.2, proud=.12, depth=.15, n=4)
    for u in (-8.6, -4.75, -.25, 4.25, 8.75, 12.6):
        window(m, (u, V0), S, 1.3, 27.95, 28.9, "square", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
    # the north side (rubble behind the aisle in fact; dressed here) and the plain west flanks
    for u in (-7.0, -2.5, 2.0, 6.5, 11.0):
        window(m, (u, V1), N, 2.0, 18.6, 25.0, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
    window(m, (U0, -5.2), W, 1.6, 18.6, 24.4, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)


def east_front(m):
    """The portico to Guildhall Yard: four engaged Corinthian columns on a high pedestal, the entablature and the pediment."""
    box(m, U1 - .05, U1 + .25, VC - 5.6, VC + 5.6, STREET - .28, 18.4, DRESS)            # the pedestal
    box(m, U1 - .03, U1 + .3, VC - 5.7, VC + 5.7, 18.38, 18.62, STONE)                   # its cap
    for dv in (-4.5, -1.5, 1.5, 4.5):
        column(m, U1 + .02, VC + dv, 18.6, 26.5, .38, STONE, along_u=False, ionic=False, sides=10)
    box(m, U1 - .03, U1 + .38, VC - 5.6, VC + 5.6, 26.48, 27.75, DRESS)                  # the entablature
    feat(m, (U1, VC), E, [(-5.8, 27.7), (5.8, 27.7), (0, 30.5)], -.6, .4, STONE)         # the pediment, against the attic
    feat(m, (U1, VC), E, [(-6.1, 27.68), (6.1, 27.68), (6.1, 27.95), (-6.1, 27.95)], -.5, .45, DRESS)
    window(m, (U1, VC), E, 1.9, 19.2, 25.4, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
    for dv in (-3.0, 3.0):
        window(m, (U1, VC + dv), E, 1.1, 19.6, 23.8, "round", DRESS, fw=.14, proud=.08, depth=.12, n=4)
    for dv in (-6.9, 6.4):
        window(m, (U1, VC + dv), E, 1.0, 19.6, 23.4, "round", DRESS, fw=.14, proud=.08, depth=.12, n=4)


def tower(m):
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    box(m, TU0, TU1, TV0, TV1, STREET - .24, TOWER + .02, STONE)
    for z0, z1 in ((17.4, 17.7), (CORNICE, CORNICE + .45), (35.0, 35.35)):
        box(m, TU0 - .1, TU1 - .02, TV0 - .1, TV1 + .1, z0, z1, DRESS)
    window(m, (TU0, cv), W, 1.8, STREET + .68, 18.8, "round", DRESS, fw=.3, proud=.14, depth=.3, pane=DOOR, n=4, sill=False, foot=.03)
    feat(m, (TU0, cv), W, [(-1.6, 19.0), (1.6, 19.0), (0, 20.0)], -.05, .22, DRESS)
    window(m, (TU0, cv), W, 1.3, 21.6, 25.2, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
    for ang, o in ((N, (cu, TV1)), (S, (cu, TV0)), (W, (TU0, cv))):
        feat(m, o, ang, [(.8 * math.cos(t), 31.2 + .8 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.05, .14, DRESS)
        feat(m, o, ang, [(.6 * math.cos(t), 31.2 + .6 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.04, .17, LOUVRE)
    for ang, o in ((W, (TU0, cv)), (E, (TU1, cv)), (N, (cu, TV1)), (S, (cu, TV0))):
        window(m, o, ang, 1.8, 36.3, 41.6, "round", DRESS, fw=.2, proud=.12, depth=.35, pane=LOUVRE, n=4, sill=True)
    box(m, TU0 - .28, TU1 + .28, TV0 - .28, TV1 + .28, TOWER - .02, TOWER + .75, DRESS)   # the entablature
    # the balustrade: plinth, balusters, rail
    bt = TOWER + .73
    for z0, z1 in ((bt, bt + .22), (bt + .95, bt + 1.18)):
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV0 + .2, z0, z1, DRESS)
        box(m, TU0 - .1, TU1 + .1, TV1 - .2, TV1 + .1, z0, z1, DRESS)
        box(m, TU0 - .1, TU0 + .2, TV0 + .21, TV1 - .21, z0, z1, DRESS)
        box(m, TU1 - .2, TU1 + .1, TV0 + .21, TV1 - .21, z0, z1, DRESS)
    for k in range(11):
        t = TU0 + 1.1 + k * (TU1 - TU0 - 2.2) / 10
        box(m, t - .07, t + .07, TV0 - .03, TV0 + .1, bt + .21, bt + .96, DRESS)
        box(m, t - .07, t + .07, TV1 - .1, TV1 + .03, bt + .21, bt + .96, DRESS)
    for k in range(12):
        t = TV0 + 1.1 + k * (TV1 - TV0 - 2.2) / 11
        box(m, TU0 - .03, TU0 + .1, t - .07, t + .07, bt + .21, bt + .96, DRESS)
        box(m, TU1 - .1, TU1 + .03, t - .07, t + .07, bt + .21, bt + .96, DRESS)
    for x in (TU0 + .45, TU1 - .45):                                                      # the four corner obelisks
        for y in (TV0 + .45, TV1 - .45):
            box(m, x - .4, x + .4, y - .4, y + .4, bt - .02, bt + 1.3, STONE)
            lathe(m, x, y, [(bt + 1.28, .32), (bt + 3.4, .05)], STONE, 4)
            lathe(m, x, y, [(bt + 3.3, .02), (bt + 3.42, .1), (bt + 3.6, .02)], STONE, 6)
    # the lead lantern and spire, the gilt ball and the gridiron vane
    lathe(m, cu, cv, [(bt - .05, 2.2), (bt + 1.4, 2.2), (bt + 1.4, 1.9)], LEAD, 8)
    z0, z1, r = bt + 1.35, bt + 5.0, 1.65
    lathe(m, cu, cv, [(z0, r), (z1, r)], LEAD, 8)
    f = r * math.cos(math.pi / 8)
    for k in range(8):
        a = math.pi * k / 4
        window(m, (cu + f * math.cos(a), cv + f * math.sin(a)), a, .75, z0 + .4, z1 - .4, "round", LEAD, fw=.1, proud=.05, depth=.25,
               pane=LOUVRE, n=4, sill=False)
    lathe(m, cu, cv, [(z1 - .03, r + .25), (z1 + .4, r + .25), (z1 + .4, 1.25)], LEAD, 8)
    lathe(m, cu, cv, [(z1 + .38, 1.2), (z1 + .9, 1.05), (z1 + 7.6, .1)], LEAD, 8)
    tip = z1 + 7.5
    lathe(m, cu, cv, [(tip - .05, .1), (tip + .15, .28), (tip + .45, .1)], GILT, 6)
    m.beam((cu, cv, tip + .4), (cu, cv, tip + 2.0), .035, GILT, 4)
    g0, g1, gz0, gz1 = cv - .1, cv + .8, tip + 1.2, tip + 1.7                            # the gridiron, a grid of bars
    for z in (gz0, gz1):
        m.beam((cu, g0, z), (cu, g1, z), .03, GILT, 4)
    for y in (g0 + .22, g0 + .45, g0 + .68, g1):
        m.beam((cu, y, gz0 - .02), (cu, y, gz1 + .02), .025, GILT, 4)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, STREET + .65, DRESS)       # the base meets the lowest ground
    body(m)
    east_front(m)
    tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
