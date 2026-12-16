"""St Paul's, Covent Garden, the actors' church on the piazza (Inigo Jones, 1631-38; restored by Thomas Hardwick after the fire of
1795, brick-faced by Henry Clutton in the 1880s; Historic England 1066487, grade I; OSM way 173544229).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_st_pauls_covent_garden.py

Jones's "barn": a plain red-brick hall under one low-pitched slate roof with deep, bracketed eaves, and towards the piazza its
monumental Tuscan portico: two square stone piers at the corners and two giant Tuscan columns between them under an entablature,
carrying the roof forward as a deep-eaved pediment (a plain clock face in its tympanum). Behind the columns the stone east wall
has the great false doorway with its cornice on consoles, a round-headed window and a round-headed doorway either side, and an
oculus. The sides have tall round-headed architraved windows; the west front has the real doorway between the vestry wings, the
two bell recesses high in its gable and the same deep eaves.

Built in the church's frame: u across (1.32 degrees anticlockwise of the survey's x), v along its axis (+v west, to Bedford Street;
the portico at -v faces the piazza), z metres OD; then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR
(lm163_covent_survey.json and DSM probes in this frame): the ground at 20.3-21 m OD; the ridge at 37.2 m OD (the DSM top) and the
eaves at about 32.5, 19 m apart (the OSM outline is 21.7 m wide, so the walls stand 1-2 m inside it); the portico's front at
v -21.5 and the west wall at v +20; the vestries 7-8 m high. The portico's depth, the column and pier sizes, the window count and
the entablature are estimated from the list entry and the look-only Wikimedia Commons photographs "London - Covent Garden - View WSW
on St Paul's Church 1638 by Inigo Jones, the 'Actors' Church'.jpg" and "Covent Garden , portico, Church of St Paul -
geograph.org.uk - 6922434.jpg". No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (box, column, door, feat, guard, hip, lathe, plinth, rect, run, spots, to_uv, turn, window)   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-pauls-covent-garden"
FINISH = {"sp-brick": "b9654a", "sp-stone": "d4c8b2", "sp-shade": "c2b59e", "sp-slate": "7d7475", "sp-eaves": "cfc6b4",
          "sp-face": "ece4cf", "sp-hand": "5c5650", "sp-leaf": "5e4a3c"}
BRICK, STONE, SHADE, SLATE, EAVES, FACE, HAND, LEAF = FINISH
TH = math.radians(1.32)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
G = 20.55                                       # the floor (the piazza and the churchyard at 20.3-21 m OD)
U0, U1 = -9.0, 9.2                              # the walls
MID = (U0 + U1) / 2                             # the ridge
V_EAST, V_WEST = -15.8, 19.8                    # the east wall (behind the portico) and the west wall
V_FRONT = -21.0                                 # the portico's front (the piers' faces)
EAVE, RIDGE, OV = 32.3, 37.2, 1.25              # the eaves, the ridge (DSM top 37.22) and the eaves' overhang
COL_TOP, ENT_TOP = 30.2, 31.6


def roof_z(u):
    """The roof's underside over u."""
    return EAVE - .3 + (RIDGE - .45 - EAVE + .3) * (1 - abs(u - MID) / (MID - U0 + OV))


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G + .05, SHADE)          # the base meets the lowest ground
    # ---- the hall: brick walls, stone plinth and quoins, the attic gable under the roof ----
    box(m, U0, U1, V_EAST, V_WEST, G, EAVE + .05, BRICK)
    box(m, U0 - .1, U1 + .1, V_EAST - .1, V_WEST + .1, G + .02, G + .75, STONE)
    for u, su in ((U0, 1), (U1, -1)):
        for v, sv in ((V_EAST, 1), (V_WEST, -1)):
            a, b = sorted((u - su * .07, u + su * .6))
            c, d = sorted((v - sv * .07, v + sv * .6))
            box(m, a, b, c, d, G + .74, EAVE - .4, STONE)
    feat(m, (MID, V_WEST), N, [(U0 + .1 - MID, EAVE), (U1 - .1 - MID, EAVE), (0, RIDGE - .5)], -(V_WEST - V_EAST) - .05, 0.0, BRICK)
    box(m, U0 - .12, U1 + .12, V_EAST + .02, V_WEST + .12, EAVE - .55, EAVE - .1, EAVES)          # the eaves' bed mould
    # ---- the roof: two slate planes, deep eaves on carved brackets, the pediment over the portico ----
    for su in (-1, 1):
        lo = U0 - OV if su < 0 else U1 + OV
        sec = [(lo, EAVE - .3), (MID + su * .06, RIDGE - .45), (MID + su * .06, RIDGE), (lo, EAVE + .1)]
        feat(m, (0, V_WEST + 1.0), S, sec, 0.0, V_WEST + 1.0 - (V_FRONT - .9), SLATE)
    for v in [V_FRONT - .2 + 1.15 * k for k in range(int((V_WEST + .8 - V_FRONT) / 1.15))]:
        for u0, u1 in ((U0 - 1.05, U0 + .05), (U1 - .05, U1 + 1.05)):
            box(m, u0, u1, v - .14, v + .14, EAVE - .62, roof_z((u0 + u1) / 2) + .05, EAVES)
    # the tympanum (stone, recessed under the raking eaves) and its plain clock
    feat(m, (MID, V_FRONT), S, [(-(U1 - MID) + .2, ENT_TOP - .05), ((U1 - MID) - .2, ENT_TOP - .05), (0, RIDGE - .75)], -.35, 0.0, STONE)
    feat(m, (MID, V_FRONT), S, [(1.0 * math.cos(math.tau * k / 16), 34.1 + 1.0 * math.sin(math.tau * k / 16)) for k in range(16)], -.05, .1, FACE)
    for t, L, w in ((math.radians(90 - 300), .55, .07), (math.radians(90 - 60), .8, .05)):
        ca, sa = math.cos(t), math.sin(t)
        feat(m, (MID, V_FRONT), S, [(-w * sa, 34.1 + w * ca), (w * sa, 34.1 - w * ca), (L * ca + w * sa * .5, 34.1 + L * sa - w * ca * .5),
                                    (L * ca - w * sa * .5, 34.1 + L * sa + w * ca * .5)], .08 if L > .6 else .07, .15, HAND)
    # ---- the portico: the corner piers, the two giant Tuscan columns, the entablature on three sides, the steps ----
    box(m, U0 - .3, U1 + .3, V_FRONT - .55, V_EAST + .2, p["ground_min"] - .2, G + .4, STONE)
    for u in (U0 + .7, U1 - .7):
        box(m, u - .7, u + .7, V_FRONT, V_FRONT + 1.4, G + .38, COL_TOP, STONE)
        box(m, u - .85, u + .85, V_FRONT - .15, V_FRONT + 1.55, COL_TOP - .45, COL_TOP + .02, SHADE)
    for u in (MID - 3.0, MID + 3.0):
        column(m, u, V_FRONT + .7, G + .38, COL_TOP, .72, STONE, ionic=False, sides=12)
    box(m, U0 - .02, U1 + .02, V_FRONT - .05, V_FRONT + 1.45, COL_TOP, ENT_TOP - .4, SHADE)     # the architrave and frieze, front
    box(m, U0 - .2, U1 + .2, V_FRONT - .25, V_FRONT + 1.6, ENT_TOP - .42, ENT_TOP, STONE)     # the cornice
    for u0, u1 in ((U0 - .02, U0 + 1.4), (U1 - 1.4, U1 + .02)):                            # the sides, back to the east wall
        box(m, u0, u1, V_FRONT + 1.3, V_EAST + .1, COL_TOP + .03, ENT_TOP - .03, SHADE)
    # ---- the stone east wall behind the columns: the false doorway, a window and a doorway either side, the oculus ----
    box(m, U0 + .02, U1 - .02, V_EAST - .3, V_EAST + .2, G + .38, EAVE + .03, STONE)
    door(m, (MID, V_EAST - .3), S, 3.0, G + .4, 27.6, "square", STONE, LEAF)
    feat(m, (MID, V_EAST - .3), S, rect(-2.4, 2.4, 27.95, 28.5), -.05, .55, SHADE)                  # the cornice on consoles
    for a in (-1.85, 1.85):
        feat(m, (MID + a, V_EAST - .3), S, rect(-.22, .22, 26.9, 27.98), -.05, .45, SHADE)
    window(m, (MID - 5.0, V_EAST - .3), S, 1.9, 23.0, 29.0, "round", STONE, fw=.3, proud=.15, depth=.15, lights=2)
    door(m, (MID + 5.0, V_EAST - .3), S, 2.0, G + .4, 26.8, "round", STONE, LEAF)
    feat(m, (MID, V_EAST - .3), S, [(.7 * math.cos(math.tau * k / 12), 29.6 + .7 * math.sin(math.tau * k / 12)) for k in range(12)], -.05,
         .12, SHADE)
    # ---- the sides' tall round-headed windows, the west front's door and bell recesses ----
    for u, ang in ((U0, W), (U1, E)):
        for o in spots((u, -13.0), (u, 8.8), 5.4, 0.0):
            window(m, o, ang, 2.1, 23.4, 30.6, "round", STONE, fw=.3, proud=.12, depth=.15, lights=2)
    door(m, (MID, V_WEST), N, 2.2, G + .02, 25.4, "round", STONE, LEAF)
    for a in (-1.4, 1.4):
        window(m, (MID + a, V_WEST), N, .8, 33.0, 34.6, "round", STONE, fw=.18, proud=.1, depth=.4, pane=SHADE, sill=False)
    # ---- the vestry wings at the west end ----
    for u0, u1 in ((-14.7, U0 + .2), (U1 - .2, 14.6)):
        box(m, u0, u1, 10.8, 17.4, G, 27.9, BRICK)
        box(m, u0 - .15, u1 + .15, 10.65, 17.55, 27.5, 28.1, STONE)
        hip(m, u0 - .1, u1 + .1, 10.7, 17.5, 28.05, 29.9, SLATE)
        uo, ang = (u0, W) if u0 < 0 else (u1, E)
        window(m, (uo, 14.1), ang, 1.4, 22.6, 25.8, "round", STONE, fw=.22, proud=.1, depth=.12)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
