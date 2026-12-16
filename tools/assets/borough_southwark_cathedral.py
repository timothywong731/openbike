"""Southwark Cathedral, Montague Close by London Bridge (Historic England 1378460, grade I; OSM way 26183417).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_southwark_cathedral.py

A cruciform Gothic church of buff stone: the 13th-century choir and retrochoir (the retrochoir's four gabled chapels at the east
end), Blomfield's 1890-97 nave of six bays (aisles with lean-to roofs, triple lancets in the clerestory, three lancets over the west
door), the transepts with their great end windows, and the square crossing tower of c. 1420: angle buttresses, two stages of paired
openings, a band of flint and stone chequerwork under the battlements, and four corner pinnacles. Look-only Commons photographs
(not traced) gave the window rhythm and the tower's stages.

Built in the church's axis frame: u along the nave towards the east end (18.2 degrees south of east, the OSM outline's long walls),
v across it (north +), z metres OD, then turned into the survey frame. From the outline: the nave from u -40 to the tower, the
crossing tower about 10.3 m square, the transepts 9 m wide reaching v +18 and -19, the choir to u 24.5 and the retrochoir to u 39,
and the buttresses where OSM maps them. From the EA 1 m DSM: the aisles' roofs at 13-15 m OD, the nave's ridge at 27, the choir's
at 24.5, the retrochoir's gables at 14-15, the tower's battlements at 44-45 and its pinnacles to 47.7 (the DSM's maximum; the 1 m
grid loses the pinnacles' tips, so they rise to 48.4). The ground from the DTM: 4.0-5.0 m OD.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import GLASS, door, feat, gable_x, gable_y, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "southwark-cathedral"
FINISH = {"sc-stone": "b5a88e", "sc-dress": "d2c7ae", "sc-shade": "a8997f", "sc-flint": "6d6863", "sc-lead": "8f8d96",
          "sc-louvre": "4f4640"}
STONE, DRESS, SHADE, FLINT, LEAD, LOUVRE = FINISH
TH = math.radians(-18.2)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
G0 = 5.0                                   # the plinth's top: the walls stand on it
AE, NAVE_E, NAVE_R, CHOIR_E, CHOIR_R = 11.6, 22.3, 27.2, 21.6, 24.6
TU, TV, TH2 = -3.0, -0.72, 5.15             # the crossing tower: centre (u, v) and half its side
TOP = 44.0                                 # the tower's roof; battlements over it
NV0, NV1 = -5.3, 4.4                       # the nave and choir walls (v)


def lancets(m, u, v, ang, z0, z1, w=.85, gap=1.25, n=2):
    """Three lancets, the middle one taller."""
    for k in (-1, 0, 1):
        window(m, (u + (k * gap if ang in (N, S) else 0), v + (k * gap if ang in (E, W) else 0)), ang, w, z0,
               z1 + (.6 if k == 0 else 0), "pointed", DRESS, fw=.13, proud=.1, n=n, sill=False)


def buttress(m, u, v0, v1, top, w=1.2):
    """A buttress from the wall (v0) out to v1, with a set-off and a sloped weathering."""
    sgn = 1 if v1 > v0 else -1
    mid = v0 + (v1 - v0) * .55
    box(m, u - w / 2, u + w / 2, *sorted((v0, v1)), G0 - .04, top - 1.4, DRESS)
    box(m, u - w / 2 + .05, u + w / 2 - .05, *sorted((v0 - sgn * .2, mid)), top - 1.45, top, DRESS)
    slab_x(m, [(mid, top - 1.45), (v1, top - 1.45), (mid, top - .6)][::sgn], u - w / 2 - .02, u + w / 2 + .02, SHADE)


def build(p):
    m = KitMesh()
    base = p["ground_min"] - .3
    plinth(m, to_uv(p["outline"], TH), base, G0, SHADE)

    # ---- the nave and its aisles -----------------------------------------------------------------------------------------------
    box(m, -40.0, -6.0, -10.3, 9.8, G0 - .05, AE, STONE)
    box(m, -39.97, -6.2, NV0, NV1, G0 - .04, NAVE_E + .03, STONE)
    gable_x(m, -40.1, -6.4, NV0, NV1, NAVE_E, NAVE_R, LEAD)
    slab_x(m, [(NV0 - .35, NAVE_E - .1), (NV1 + .35, NAVE_E - .1), ((NV0 + NV1) / 2, NAVE_R + .45)], -40.25, -39.6, DRESS)
    for v0, v1 in ((-10.55, -5.0), (10.05, 4.1)):           # the aisles' lean-to roofs, into the clerestory walls
        slab_x(m, [(v0, AE - .05), (v1, AE - .05), (v1, 15.45)], -40.2, -6.3, LEAD)
    door(m, (-39.97, (NV0 + NV1) / 2), W, 2.6, G0, 9.8)
    for k, h in ((-1, 18.6), (0, 20.6), (1, 18.6)):          # the west front's three lancets
        window(m, (-39.97, (NV0 + NV1) / 2 + k * 2.4), W, 1.4 if k else 1.7, 11.2, h, "pointed", DRESS, n=3)
    for v in (-7.8, 7.1):
        window(m, (-40.0, v), W, 1.5, 6.2, 10.4, "pointed", DRESS, n=2)
    for u, v, r in ((-38.9, 10.45, 1.35), (-38.4, -10.9, 1.2)):   # the west front's stair turrets
        lathe(m, u, v, [(G0 - .03, r), (14.2, r), (14.2, r + .18), (14.6, r + .18)], DRESS, 8)
        lathe(m, u, v, [(14.55, r * .85), (17.2, .05)], LEAD, 8)
    bays = (-36.7, -28.5, -19.2, -11.3)
    for u in bays:
        for v, ang in ((-10.3, S), (9.8, N)):
            window(m, (u, v), ang, 2.0, 6.0, 10.6, "pointed", DRESS, n=3, lights=2)
        lancets(m, u, NV0, S, 16.0, 20.7)
        lancets(m, u, NV1, N, 16.0, 20.7)
    for u in (-33.4, -23.7, -14.8):
        buttress(m, u, -10.25, -11.35, AE - .2)
    for u in (-33.5, -24.2, -15.3):
        buttress(m, u, 9.75, 11.1, AE - .2)

    # ---- the transepts and their east chapels ----------------------------------------------------------------------------------
    for v0, v1, end, ang in ((3.0, 18.0, 18.0, N), (-19.25, -3.0, -19.25, S)):
        box(m, -6.55, 2.45, v0, v1, G0 - .03, NAVE_E + .02, STONE)
        gable_y(m, v0 + .5 if ang == N else v0 - .15, v1 + .15 if ang == N else v1 - .5, -6.55, 2.45, NAVE_E, NAVE_R, LEAD)
        e0, e1 = (end - .25, end + .3) if ang == N else (end - .3, end + .25)
        slab_y(m, [(-6.9, NAVE_E - .1), (2.8, NAVE_E - .1), (-2.05, NAVE_R + .45)], e0, e1, DRESS)
        window(m, (-2.05, end), ang, 4.4, 10.0, 20.4, "pointed", DRESS, n=4, lights=3)
        door(m, (-2.05, end), ang, 1.8, G0, 8.4)
        far = 14.0 if ang == N else -15.0
        for u, side in ((-6.55, W), (2.45, E)):
            window(m, (u, far), side, 1.6, 15.2, 20.4, "pointed", DRESS, n=2, sill=False)
        window(m, (-6.55, far), W, 1.6, 6.5, 11.0, "pointed", DRESS, n=2)
    for (u0, u1, v0, v1) in ((-7.75, -6.3, 16.8, 18.05), (-6.45, -5.0, 17.95, 19.3), (3.6, 4.9, 17.95, 19.3),
                             (-8.2, -6.6, -19.1, -17.5), (-6.75, -5.2, -20.5, -19.15), (3.1, 4.6, -20.7, -19.2),
                             (4.45, 6.2, -19.3, -17.8)):
        box(m, u0, u1, v0, v1, G0 - .02, 19.5, DRESS)
        lathe(m, (u0 + u1) / 2, (v0 + v1) / 2, [(19.45, .55), (21.4, .05)], DRESS, 4)
    box(m, 2.0, 14.55, 10.0, 18.1, G0 - .03, 11.9, STONE)             # north chapel
    box(m, 2.0, 11.85, -13.75, -10.4, G0 - .03, 11.4, STONE)         # south chapel
    for u in (6.2, 10.8):
        window(m, (u, 18.1), N, 1.6, 6.4, 10.6, "pointed", DRESS, n=2)
    window(m, (14.55, 14.2), E, 1.6, 6.4, 10.6, "pointed", DRESS, n=2)
    window(m, (7.1, -13.75), S, 1.6, 6.4, 10.2, "pointed", DRESS, n=2)

    # ---- the choir, its aisles and the retrochoir ------------------------------------------------------------------------------
    box(m, 2.0, 24.5, -10.65, 10.25, G0 - .05, AE, STONE)
    box(m, 1.5, 24.45, NV0, NV1, G0 - .04, CHOIR_E + .03, STONE)
    gable_x(m, 1.2, 24.75, NV0, NV1, CHOIR_E, CHOIR_R, LEAD)
    slab_x(m, [(NV0 - .35, CHOIR_E - .1), (NV1 + .35, CHOIR_E - .1), ((NV0 + NV1) / 2, CHOIR_R + .45)], 24.4, 25.05, DRESS)
    for v0, v1 in ((-10.9, -5.0), (10.5, 4.1)):
        slab_x(m, [(v0, AE - .05), (v1, AE - .05), (v1, 15.2)], 1.8, 24.6, LEAD)
    for u in (4.3, 8.8, 13.3, 17.8, 22.3):
        lancets(m, u, NV0, S, 15.8, 19.9, w=.75, gap=1.1)
        lancets(m, u, NV1, N, 15.8, 19.9, w=.75, gap=1.1)
    for u in (14.6, 17.6, 22.9):
        window(m, (u, -10.65), S, 1.8, 6.2, 10.6, "pointed", DRESS, n=3, lights=2)
    for u in (17.6, 23.6):
        window(m, (u, 10.25), N, 1.8, 6.2, 10.6, "pointed", DRESS, n=3, lights=2)
    lancets(m, 24.45, (NV0 + NV1) / 2, E, 15.6, 20.2, w=1.0, gap=1.5, n=3)    # Gwilt's three east lancets
    m.beam((25.0, (NV0 + NV1) / 2, 22.5), (25.2, (NV0 + NV1) / 2, 22.5), .8, DRESS, 10)
    m.beam((24.97, (NV0 + NV1) / 2, 22.5), (25.27, (NV0 + NV1) / 2, 22.5), .55, GLASS, 10)
    m.finishes[-12:] = [(GLASS, True)] * 12
    buttress(m, 20.5, -10.6, -13.2, AE - .2)
    buttress(m, 21.4, 10.2, 13.4, AE - .2)
    box(m, 24.3, 38.95, -10.75, 10.25, G0 - .03, 12.0, STONE)
    for k, (v0, v1) in enumerate(((-10.75, -5.5), (-5.5, -.25), (-.25, 5.0), (5.0, 10.25))):
        eave = 11.96 + .03 * (k % 2)
        gable_x(m, 24.3, 39.1, v0, v1, eave, 15.3, LEAD, ov=.15)
        vm = (v0 + v1) / 2
        slab_x(m, [(v0 - .05, eave - .1), (v1 + .05, eave - .1), (vm, 15.75)], 38.85, 39.3, DRESS)
        lancets(m, 38.95, vm, E, 6.4, 10.0, w=.7, gap=1.05)
    for u in (28.5, 32.5, 36.4):
        window(m, (u, -10.75), S, 1.8, 6.3, 10.6, "pointed", DRESS, n=3, lights=2)
        window(m, (u, 10.25), N, 1.8, 6.3, 10.6, "pointed", DRESS, n=3, lights=2)
    for u, v0, v1 in ((25.6, -10.7, -13.4), (25.95, 10.2, 11.0)):
        buttress(m, u, v0, v1, AE - .4, w=1.8)

    # ---- the crossing tower ------------------------------------------------------------------------------------------------------
    u0, u1, v0, v1 = TU - TH2, TU + TH2, TV - TH2, TV + TH2
    box(m, u0, u1, v0, v1, G0 - .02, TOP, STONE)
    for z0, z1, pr in ((29.5, 29.85, .2), (36.6, 36.95, .2), (TOP - .45, TOP - .02, .26)):      # string courses
        box(m, u0 - pr, u1 + pr, v0 - pr, v1 + pr, z0, z1, DRESS)
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for cu, cv in corners:                                       # angle buttresses, set back at each stage
        for z0, z1, pr in ((22.0, 29.6, .45), (29.6, 36.7, .38), (36.7, TOP - .3, .3)):
            us = (cu - pr, cu + 1.0) if cu < TU else (cu - 1.0, cu + pr)
            vs = (cv - pr, cv + 1.0) if cv < TV else (cv - 1.0, cv + pr)
            box(m, *us, *vs, z0, z1, DRESS)
    for ang, o in ((E, (u1, TV)), (W, (u0, TV)), (N, (TU, v1)), (S, (TU, v0))):
        for a in (-1.7, 1.7):
            off = (o[0] - a * math.sin(ang), o[1] + a * math.cos(ang))
            window(m, off, ang, 1.1, 30.4, 35.6, "pointed", DRESS, n=2, sill=False)
            window(m, off, ang, 1.7, 37.6, 41.8, "pointed", DRESS, n=3, pane=LOUVRE, lights=2, sill=False)
        for row, (z0, z1) in enumerate(((42.0, 42.75), (42.75, 43.5))):     # the flint and stone chequer
            for j in range(12):
                if (j + row) % 2 == 0:
                    a0 = -TH2 + .1 + j * (2 * TH2 - .2) / 12
                    feat(m, o, ang, rect(a0 + .01, a0 + (2 * TH2 - .2) / 12 - .01, z0 + .01, z1 - .01), -.02, .03, FLINT)
    # the battlements: a parapet round the roof and four merlons a side between the corner pinnacles
    for ang, o in ((E, (u1, TV)), (W, (u0, TV)), (N, (TU, v1)), (S, (TU, v0))):
        feat(m, o, ang, rect(-TH2 - .12, TH2 + .12, TOP - .05, TOP + .7), -.4, .14, DRESS)
        for j in range(4):
            a0 = -TH2 + 1.3 + j * (2 * TH2 - 2.6) / 4
            feat(m, o, ang, rect(a0 + .2, a0 + (2 * TH2 - 2.6) / 4 - .2, TOP + .65, TOP + 1.35), -.35, .12, DRESS)
    for cu, cv in corners:
        x, y = cu + (.35 if cu < TU else -.35), cv + (.35 if cv < TV else -.35)
        lathe(m, x, y, [(TOP - .1, .95), (46.0, .95), (46.0, 1.1), (46.3, 1.1)], DRESS, 4)
        lathe(m, x, y, [(46.25, .8), (48.15, .07)], DRESS, 4)
        lathe(m, x, y, [(48.1, .12), (48.4, .02)], DRESS, 4)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
