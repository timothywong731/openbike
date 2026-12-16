"""St Magnus the Martyr, Lower Thames Street (Wren, 1671-87; tower 1703-06; Historic England 1064601, grade I; OSM way 143415212).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_st_magnus_the_martyr.py

Wren's church at the foot of the old London Bridge: the stone tower at the west end, its base pierced north and south by the arches
of the 1760s bridge footway, a belfry stage of tall round-headed louvred openings, the cornice and parapet with corner urns, then
the octagonal lantern, the lead cupola and the obelisk spire with its vane; the clock of 1709 on its bracket over the old approach.
Behind it the body: aisles with round-headed windows under a parapet, and the clerestoried nave rising over them.

Built in the church's frame: u along its axis (12.8 degrees south of east, the tower at the west end), v north, z metres OD, then
turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 5-7 m OD, the aisles' parapets 16-17, the nave 21-22, the
tower's parapet about 38-40 and the spire 55.75 in the DSM (the vane's tip, which the 1 m grid loses, at 56.6). The clock projects
0.3 m past the OSM outline (its real bracket reaches out over the pavement, which the lane rule rules out), 11 m up. The clock's
face (the west face), the bay count and the clerestory windows are guesses from look-only Wikimedia Commons photographs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import door, feat, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-magnus-the-martyr"
FINISH = {"sm-stone": "d2c8b0", "sm-shade": "b6ab94", "sm-body": "c9bc9f", "sm-lead": "8a8990", "sm-louvre": "5a524a",
          "sm-dial": "e6dab4", "sm-gilt": "d9a52a"}
STONE, SHADE, BODY, LEAD, LOUVRE, DIAL, GILT = FINISH
TH = math.radians(-12.8)
G0 = 7.0                        # the street on the north and west (the DTM falls to 5 on the river side)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
U0, U1 = -11.5, 14.9            # the body, west wall to east end
AV0, AV1 = -11.2, 11.2          # its aisles' outer walls
NV0, NV1 = -5.2, 4.0            # the nave's clerestory walls
TU0, TU1, TV0, TV1 = -18.9, -11.7, -3.9, 3.3   # the tower's shaft
TC = ((TU0 + TU1) / 2, (TV0 + TV1) / 2)
PAR = 38.6                      # the tower's cornice top


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, to_uv(p["outline"], TH), G - .3, G0, SHADE)              # the base meets the lowest ground (5.0 m OD)
    # the body: aisles under a parapet, the clerestoried nave, low lead roofs
    box(m, U0, U1, AV0, AV1, G0 - .1, 16.4, BODY)
    box(m, U0 - .2, U1 + .05, AV0 - .2, AV1 + .2, 15.6, 16.0, SHADE)
    box(m, U0 - .05, U1 - .05, AV0 - .05, AV1 + .05, 16.4, 17.0, BODY)    # parapet
    box(m, U0 - .1, U1, AV0 - .1, AV1 + .1, 16.95, 17.1, SHADE)
    box(m, U0 + .2, U1 - .2, NV0, NV1, 16.6, 21.5, BODY)
    box(m, U0 + .05, U1 - .35, NV0 - .15, NV1 + .15, 20.9, 21.25, SHADE)
    slab_x(m, [(NV0 - .3, 21.45), (NV1 + .3, 21.45), ((NV0 + NV1) / 2, 22.4)], U0 + .1, U1 - .3, LEAD)
    box(m, U0 + .3, U1 - .3, AV0 + .3, NV0 + .1, 16.8, 17.05, LEAD)
    box(m, U0 + .3, U1 - .3, NV1 - .1, AV1 - .3, 16.8, 17.05, LEAD)
    for u in (-7.6, -2.0, 3.6, 9.2):                                        # the aisles' round-headed windows
        window(m, (u, AV1), N, 2.0, 8.6, 14.4, "round", SHADE, fw=.22, depth=.2)
        window(m, (u, AV0), S, 2.0, 8.6, 14.4, "round", SHADE, fw=.22, depth=.2)
        window(m, (u, NV1), N, 1.3, 18.0, 20.4, "round", SHADE, fw=.16, depth=.12, sill=False)
        window(m, (u, NV0), S, 1.3, 18.0, 20.4, "round", SHADE, fw=.16, depth=.12, sill=False)
    for v in (-8.0, 8.0):
        window(m, (U1, v), E, 1.8, 8.6, 13.8, "round", SHADE, fw=.22, depth=.2)
    window(m, (U1 - .2, -.6), E, 2.6, 17.4, 20.3, "round", SHADE, fw=.22, depth=.2, sill=False)
    door(m, (U0, -8.0), W, 1.6, G0, 10.0, "round", SHADE)
    door(m, (U0, 7.8), W, 1.6, G0, 10.0, "round", SHADE)
    # the tower: its base out to the outline, pierced by the footway arches, the shaft, the belfry
    box(m, -19.1, U0 + .1, -4.8, 4.2, G0 - .15, 14.2, STONE)
    door(m, (-19.1, -.3), W, 2.0, G0, 10.8, "round", SHADE)
    door(m, (-15.3, 4.2), N, 2.6, G0, 11.6, "round", SHADE)
    door(m, (-15.3, -4.8), S, 2.6, G0, 11.6, "round", SHADE)
    box(m, -19.3, U0, -5.0, 4.4, 13.9, 14.4, SHADE)
    box(m, TU0, TU1, TV0, TV1, 14.2, PAR - .8, STONE)
    for z0, z1 in ((23.6, 24.1), (PAR - 1.5, PAR - .85)):
        box(m, TU0 - .15, TU1 + .15, TV0 - .15, TV1 + .15, z0, z1, SHADE)
    box(m, TU0 - .35, TU1 + .35, TV0 - .35, TV1 + .35, PAR - .8, PAR, SHADE)  # the cornice
    for ang, o in ((W, (TU0, TC[1])), (N, (TC[0], TV1)), (S, (TC[0], TV0)), (E, (TU1, TC[1]))):
        if ang in (N, S):                                                   # the clock fills the west face's
            window(m, o, ang, 1.6, 15.4, 21.6, "round", SHADE, fw=.2, depth=.15)
        window(m, o, ang, 2.0, 25.8, 34.6, "round", SHADE, fw=.28, depth=.3, pane=LOUVRE)
    # the parapet: a solid plinth, open balustrade bays between the dies, urns on the corners
    box(m, TU0 - .2, TU1 + .2, TV0 - .2, TV1 + .2, PAR, PAR + .25, STONE)
    for (x0, x1, y0, y1) in ((TU0 - .18, TU1 + .18, TV0 - .18, TV0 + .2), (TU0 - .16, TU1 + .16, TV1 - .2, TV1 + .18),
                             (TU0 - .18, TU0 + .2, TV0 + .25, TV1 - .25), (TU1 - .2, TU1 + .18, TV0 + .25, TV1 - .25)):
        box(m, x0, x1, y0, y1, PAR + 1.0, PAR + 1.2, SHADE)
    for a in [TU0 + .4 + .45 * k for k in range(int((TU1 - TU0 - .6) / .45))]:
        for y in (TV0, TV1):
            box(m, a - .08, a + .08, y - .08, y + .08, PAR + .25, PAR + 1.0, STONE)
    for b in [TV0 + .55 + .45 * k for k in range(int((TV1 - TV0 - 1.0) / .45))]:
        for x in (TU0, TU1):
            box(m, x - .08, x + .08, b - .08, b + .08, PAR + .25, PAR + 1.0, STONE)
    for x in (TU0, TU1):
        for y in (TV0, TV1):
            box(m, x - .3, x + .3, y - .3, y + .3, PAR + .25, PAR + 1.35, STONE)
            lathe(m, x, y, [(PAR + 1.3, .25), (PAR + 1.6, .42), (PAR + 2.0, .38), (PAR + 2.15, .15), (PAR + 2.6, .02)], STONE, 8)
    # the lantern: an octagon of arched openings, its attic, the lead cupola, the obelisk spire and the vane
    r = 2.9
    lathe(m, TC[0], TC[1], [(PAR + .25, r + .35), (PAR + .5, r + .35), (PAR + .5, r), (PAR + 6.6, r), (PAR + 6.6, r + .3),
                            (PAR + 7.1, r + .3), (PAR + 7.1, r - .1), (PAR + 8.0, r - .1)], STONE, 8)
    ap = r * math.cos(math.pi / 8)
    for k in range(8):
        ang = k * math.pi / 4
        window(m, (TC[0] + ap * math.cos(ang), TC[1] + ap * math.sin(ang)), ang, 1.0, PAR + 1.3, PAR + 5.6, "round", STONE,
               fw=.14, proud=.08, depth=.25, pane=LOUVRE, sill=False)
    z = PAR + 8.0
    lathe(m, TC[0], TC[1], [(z - .05, r - .25), (z + 1.2, r - .55), (z + 2.2, r - 1.25), (z + 2.8, 1.0), (z + 3.0, .8)], LEAD, 8)
    lathe(m, TC[0], TC[1], [(z + 2.95, .7), (z + 4.0, .62), (z + 4.0, .8), (z + 4.3, .8), (z + 4.3, .5), (z + 9.0, .12)], LEAD, 8)
    m.beam((TC[0], TC[1], z + 8.9), (TC[0], TC[1], z + 10.0), .05, GILT, 4)
    lathe(m, TC[0], TC[1], [(z + 9.1, .05), (z + 9.25, .17), (z + 9.4, .05)], GILT, 6)
    m.beam((TC[0] - .1, TC[1], z + 9.7), (TC[0] + .75, TC[1], z + 9.7), .04, GILT, 4)
    # the clock of 1709 on the west face: its case, the dial and gilt dressings, on a bracket kept to 0.3 m
    feat(m, (TU0, TC[1]), W, rect(-1.0, 1.0, 16.6, 19.4), -.05, .3, LOUVRE)
    feat(m, (TU0 - .3, TC[1]), W, [(.8 * math.cos(t), 18.0 + .8 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))],
         -.02, .04, DIAL)
    feat(m, (TU0 - .3, TC[1]), W, rect(-.04, .04, 17.95, 18.6), .02, .07, LOUVRE)
    feat(m, (TU0 - .3, TC[1]), W, rect(0, .45, 17.96, 18.04), .025, .06, LOUVRE)
    lathe(m, TU0 - .1, TC[1], [(19.38, .35), (19.8, .3), (20.1, .05)], GILT, 6)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
