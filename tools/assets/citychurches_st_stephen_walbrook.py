"""St Stephen Walbrook, Walbrook (Sir Christopher Wren, 1672-79; the steeple 1713-17; Historic England 1285320, grade I; OSM way
104053780).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_stephen_walbrook.py

Wren's domed church behind the Mansion House. The list entry (britishlistedbuildings.co.uk's copy of the Historic England text) gives
the composition: a plain exterior of ashlar, rubble and brick with a simple cornice and blocking course; round-arched, circular and
elliptical windows and a recessed clerestory; the west lobby and corniced porch reaching the street, its round-arched entrance with
an elliptical opening over it; the copper-roofed dome and lantern; the plain north-west tower in four stages of squared stone with a
crowning cornice and balustrade; and the open stone steeple of five diminishing stages, the lowest with an order of Ionic columns,
topped by a weather vane. The Wikipedia article ("St Stephen Walbrook") adds the attached north-west tower and the west entrance up
a flight of steps.

Built in the church's frame: u along its axis (19.5 degrees clockwise of the survey's x, +u east-south-east), v across (+v
north-north-east), z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey
.json and DSM probes in this frame): the outline is u -17.8..17.8 by v -9.5..9.5 with a bump on the north (u -12.5..-7.2, to v
10.5); the ground falls from 13.9 m OD at the east end to 11.6 at the west front and 10.7 on the south side; the body's blocking
course at 22.5 m OD; the raised clerestory at 26-27 along the axis and across it at u 1.5-6.5, so a cross; the dome's copper shell
centred at u 3.8, v -0.4, rising from about 26 m to 32 m OD with its lantern to 36.9; the west lobby about 18 m OD; the east 3 m of
the outline is open ground (DSM at the DTM), so the body stops at u 14.5. The DSM shows the tower about 3 m west of the OSM outline
(u -21..-16.5, v 1.5..7.5): it is built inside the outline at the north-west corner instead, as the lane rule needs. The tower's
cornice (30 m OD) is from the DSM round the tower; the steeple's lower stages register at 37-39 m OD, but its slender upper stages,
lantern, finial and vane are lost, so their heights (top 46.0 m OD) are guessed, as are the stage proportions, window counts and
sizes. No lettering.

Lane rule: every wall stands 0.25 m or more inside the outline, so the windows, doors and bands (at most 0.2 m proud) stay in; the
cornices that reach the outline are above 2.3 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-stephen-walbrook"
FINISH = {"ss-stone": "dcd2bd", "ss-dress": "e8dfca", "ss-lead": "8a8790", "ss-copper": "7f9c8c", "ss-louvre": "4f4840",
          "ss-gilt": "d9a52a"}
STONE, DRESS, LEAD, COPPER, LOUVRE, GILT = FINISH
INSCRIPTIONS = {}
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-19.5)
BU0, BU1, BV0, BV1 = -12.2, 14.5, -9.2, 9.2      # the body
LU0 = -17.45                                     # the west lobby's front
TU0, TU1, TV0, TV1 = -17.55, -12.05, 3.3, 8.8    # the tower, 5.5 m square
TOWER = 30.0                                     # the tower's cornice
DOME = (3.75, -0.4)
BLOCK = 22.5


def body(m, z0):
    box(m, BU0, BU1, BV0, BV1, z0, 22.0, STONE)
    for z, h, p in ((21.55, .4, .2), (14.4, .3, .08)):                         # the cornice and a plinth band at the floor
        box(m, BU0 - p, BU1 + p, BV0 - p, BV1 + p, z, z + h, DRESS)
    box(m, BU0 + .2, BU1 - .2, BV0 + .2, BV1 - .2, 21.9, 22.35, LEAD)          # the roof flats
    for v0, v1 in ((BV0, BV0 + .35), (BV1 - .35, BV1)):                         # the blocking course
        box(m, BU0, BU1, v0, v1, 21.95, BLOCK + .2, STONE)
    for u0, u1 in ((BU0, BU0 + .35), (BU1 - .35, BU1)):
        box(m, u0, u1, BV0 + .34, BV1 - .34, 21.95, BLOCK + .18, STONE)
    # the north stair turret's bump
    box(m, -12.0, -7.5, 8.9, 10.2, z0 - .06, 16.5, STONE)
    box(m, -12.1, -7.4, 8.85, 10.3, 16.48, 16.8, DRESS)
    # round-arched windows high in the side walls (the floor stands about 3 m over the street), a broad one in the centre bay
    for u, w in ((-9.6, 2.2), (-4.6, 2.2), (DOME[0], 2.8), (11.0, 2.2)):
        window(m, (u, BV0), S, w, 15.8, 20.6, "round", DRESS, fw=.15, proud=.1, depth=.15)
        if u > -7:
            window(m, (u, BV1), N, w, 15.8, 20.6, "round", DRESS, fw=.15, proud=.1, depth=.15)
    # the east end: the great central window, a circular light either side
    window(m, (BU1, 0.0), E, 3.0, 15.4, 21.0, "round", DRESS, fw=.2, proud=.12, depth=.2, lights=3)
    for v in (-5.6, 5.6):
        window(m, (BU1, v), E, 1.6, 18.6, 20.2, "round", DRESS, fw=.16, proud=.1, depth=.15, sill=False)
        window(m, (BU1, v), E, 1.6, 15.6, 17.4, "square", DRESS, fw=.14, proud=.08, depth=.12)


def clerestory(m):
    """The raised clerestory in a cross, round-headed lights along its sides, then the copper dome and its lantern."""
    box(m, BU0 + .3, BU1 - .3, -4.0, 3.6, 22.3, 26.45, STONE)
    box(m, BU0 + .2, BU1 - .2, -4.15, 3.75, 26.2, 26.55, DRESS)
    box(m, 0.6, 6.9, BV0 + .5, BV1 - .5, 22.25, 26.3, STONE)
    box(m, 0.45, 7.05, BV0 + .4, BV1 - .4, 26.05, 26.4, DRESS)
    for u in (-9.2, -5.0, 10.6):
        window(m, (u, -4.0), S, 1.2, 23.6, 25.6, "round", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
        window(m, (u, 3.6), N, 1.2, 23.6, 25.6, "round", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
    for v, ang in ((BV0 + .5, S), (BV1 - .5, N)):
        window(m, (DOME[0], v), ang, 1.8, 23.4, 25.6, "round", DRESS, fw=.14, proud=.08, depth=.1, sill=False)
    for u, ang in ((BU0 + .3, W), (BU1 - .3, E)):
        window(m, (u, -.2), ang, 1.4, 23.5, 25.6, "round", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
    x, y = DOME
    lathe(m, x, y, [(22.2, 6.45), (26.6, 6.45)], STONE, 16)                              # the drum, rising out of the roof
    lathe(m, x, y, [(26.55, 6.75), (26.95, 6.75)], DRESS, 16)
    lathe(m, x, y, [(26.9, 6.55), (27.7, 6.45), (29.2, 5.85), (30.6, 4.75), (31.7, 3.25), (32.4, 1.6), (32.6, .95)], COPPER, 16)
    lathe(m, x, y, [(32.5, .95), (34.9, .95)], DRESS, 8)                                # the lantern
    for k in range(8):
        a = math.tau * k / 8
        window(m, (x + .88 * math.cos(a), y + .88 * math.sin(a)), a, .42, 33.0, 34.4, "round", DRESS, fw=.06, proud=.04,
               depth=.05, pane=LOUVRE, n=3, sill=False)
    lathe(m, x, y, [(34.85, 1.15), (35.15, 1.15)], DRESS, 8)
    lathe(m, x, y, [(35.1, .95), (35.6, .8), (36.1, .45), (36.35, .12)], COPPER, 8)
    lathe(m, x, y, [(36.3, .05), (36.5, .18), (36.75, .18), (36.9, .04)], GILT, 6)


def lobby(m, z0):
    """The west lobby and its corniced porch on the street: the round-arched door, an elliptical light over it."""
    box(m, LU0, BU0 + .3, BV0 + .3, TV0 + .1, z0 - .02, 17.6, STONE)
    box(m, LU0 - .2, BU0 + .2, BV0 + .1, TV0 + .05, 17.55, 18.0, DRESS)
    door(m, (LU0, -3.0), W, 2.0, 11.95, 15.6, "round", DRESS)
    window(m, (LU0, -3.0), W, 1.6, 16.1, 17.2, "round", DRESS, fw=.14, proud=.08, depth=.1, sill=False)
    for v in (-7.2, .9):
        window(m, (LU0, v), W, 1.2, 14.2, 16.6, "round", DRESS, fw=.12, proud=.08, depth=.1)
    window(m, (-15.0, BV0 + .3), S, 1.4, 13.6, 16.6, "round", DRESS, fw=.12, proud=.08, depth=.1)


def tower(m, z0):
    """Four plain stages of squared stone, string courses, belfry openings, the cornice and balustrade."""
    box(m, TU0, TU1, TV0, TV1, z0 - .04, TOWER, STONE)
    for z in (17.9, 21.8, 25.2):
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV1 + .1, z, z + .3, DRESS)
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    faces = ((TU0, cv, W), (TU1, cv, E), (cu, TV0, S), (cu, TV1, N))
    for u, v, ang in faces:
        window(m, (u, v), ang, 1.5, 25.9, 29.3, "round", DRESS, fw=.18, proud=.1, depth=.2, pane=LOUVRE, sill=False)
        window(m, (u, v), ang, .9, 22.5, 24.4, "round", DRESS, fw=.12, proud=.08, depth=.1)
        if ang != E:
            window(m, (u, v), ang, .8, 19.0, 20.8, "round", DRESS, fw=.1, proud=.08, depth=.1)
    box(m, TU0 - .25, TU1 + .25, TV0 - .25, TV1 + .25, TOWER - .02, TOWER + .5, DRESS)    # the crowning cornice
    bt = TOWER + .48
    for z0_, z1_ in ((bt, bt + .2), (bt + .85, bt + 1.05)):                                 # the balustrade's plinth and rail
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV0 + .2, z0_, z1_, DRESS)
        box(m, TU0 - .1, TU1 + .1, TV1 - .2, TV1 + .1, z0_, z1_, DRESS)
        box(m, TU0 - .1, TU0 + .2, TV0 + .21, TV1 - .21, z0_, z1_ - .01, DRESS)
        box(m, TU1 - .2, TU1 + .1, TV0 + .21, TV1 - .21, z0_, z1_ - .01, DRESS)
    for k in range(7):
        t = TU0 + .9 + k * (TU1 - TU0 - 1.8) / 6
        box(m, t - .07, t + .07, TV0 - .03, TV0 + .1, bt + .19, bt + .86, DRESS)
        box(m, t - .07, t + .07, TV1 - .1, TV1 + .03, bt + .19, bt + .86, DRESS)
        t = TV0 + .9 + k * (TV1 - TV0 - 1.8) / 6
        box(m, TU0 - .03, TU0 + .1, t - .07, t + .07, bt + .19, bt + .86, DRESS)
        box(m, TU1 - .1, TU1 + .03, t - .07, t + .07, bt + .19, bt + .86, DRESS)
    for x in (TU0 + .35, TU1 - .35):                                                        # corner piers and urns
        for y in (TV0 + .35, TV1 - .35):
            box(m, x - .32, x + .32, y - .32, y + .32, bt - .02, bt + 1.25, DRESS)
            lathe(m, x, y, [(bt + 1.23, .18), (bt + 1.5, .3), (bt + 1.85, .22), (bt + 2.05, .05)], DRESS, 6)
    steeple(m, cu, cv, bt + .2)


def steeple(m, cu, cv, z):
    """Five diminishing open stages: an Ionic order round a square core, two square stages, an octagonal lantern, a finial and vane."""
    r2 = math.sqrt(2)
    lathe(m, cu, cv, [(z - .05, 2.2 * r2), (z + .35, 2.2 * r2)], DRESS, 4)                # stage 1's plinth
    lathe(m, cu, cv, [(z + .3, 1.35 * r2), (z + 4.0, 1.35 * r2)], STONE, 4)                # its core
    for dx in (-1, 1):
        for dy in (-1, 1):
            for ox, oy in ((1.9, 1.15), (1.15, 1.9)):                                    # paired Ionic columns at each corner
                lathe(m, cu + dx * ox, cv + dy * oy, [(z + .33, .2), (z + .55, .2), (z + .55, .15), (z + 3.6, .13), (z + 3.6, .21),
                                                     (z + 3.95, .21)], DRESS, 6)
    lathe(m, cu, cv, [(z + 3.9, 2.25 * r2), (z + 4.55, 2.25 * r2)], DRESS, 4)              # its entablature
    z += 4.5
    lathe(m, cu, cv, [(z, 1.25 * r2), (z + 2.6, 1.25 * r2)], STONE, 4)                     # stage 2
    for u, v, ang in ((cu - 1.25, cv, W), (cu + 1.25, cv, E), (cu, cv - 1.25, S), (cu, cv + 1.25, N)):
        window(m, (u, v), ang, .7, z + .5, z + 2.1, "round", DRESS, fw=.1, proud=.06, depth=.08, pane=LOUVRE, n=3, sill=False)
    lathe(m, cu, cv, [(z + 2.55, 1.6 * r2), (z + 2.95, 1.6 * r2)], DRESS, 4)
    z += 2.9
    lathe(m, cu, cv, [(z, .95 * r2), (z + 2.0, .95 * r2)], STONE, 4)                        # stage 3
    for dx in (-1, 1):
        for dy in (-1, 1):
            lathe(m, cu + dx * .92, cv + dy * .92, [(z + .02, .1), (z + 1.98, .09)], DRESS, 6)
    lathe(m, cu, cv, [(z + 1.95, 1.2 * r2), (z + 2.3, 1.2 * r2)], DRESS, 4)
    z += 2.25
    lathe(m, cu, cv, [(z, .8), (z + 1.9, .8)], STONE, 8)                                   # stage 4, the octagonal lantern
    for k in range(8):
        a = math.tau * k / 8
        window(m, (cu + .74 * math.cos(a), cv + .74 * math.sin(a)), a, .3, z + .45, z + 1.5, "round", DRESS, fw=.05,
               proud=.04, depth=.05, pane=LOUVRE, n=3, sill=False)
    lathe(m, cu, cv, [(z + 1.85, 1.0), (z + 2.15, 1.0)], DRESS, 8)
    z += 2.1
    lathe(m, cu, cv, [(z, .72), (z + .9, .55), (z + 1.9, .1)], STONE, 8)                    # stage 5, the finial
    lathe(m, cu, cv, [(z + 1.85, .04), (z + 2.0, .14), (z + 2.25, .14), (z + 2.4, .03)], GILT, 6)
    m.beam((cu, cv, z + 2.35), (cu, cv, z + 3.6), .03, GILT, 4)                             # the vane
    m.beam((cu - .1, cv, z + 3.2), (cu + .6, cv, z + 3.2), .025, GILT, 4)


def build(p):
    m = KitMesh()
    z0 = p["ground_min"] - .3
    body(m, z0)
    clerestory(m)
    lobby(m, z0)
    tower(m, z0)
    turn(m, TH)
    guard(m, p, p["ground_min"])
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
