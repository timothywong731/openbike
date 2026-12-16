"""St Mary-le-Bow, Cheapside (Sir Christopher Wren, 1670-80, the steeple 1678-80; restored by Laurence King after 1941; Historic
England 1064696, Grade I), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_st_mary_le_bow.py

The plan is the OSM outline (way 90244113, lm162_city_survey.json): the church's body, 26 m north to south and 24 m east to west, and
the tower standing out of its north-west corner onto Cheapside. Built square to its walls (89 degrees round from the survey frame:
+u runs north, +v west). The heights are the EA LiDAR DSM over it, above the ground at 16.4 m OD: the body's walls about 11 m and its
roof's ridge 16 m running east-west; the tower's stages show to 51 m (67.9 m OD), but the DSM loses the slender spire, so the steeple's
top, 68 m with the dragon, is the published height (a guess against the survey). The list entry gives the composition: the square
Portland stone tower with its rusticated doorways to Cheapside and Bow Lane, the belfry stage of tall arched openings between paired
pilasters, the balustrade with corner pinnacles; above it Wren's steeple of stacked stages, a round temple of twelve columns joined to
the tower's corners by flying scrolls, a second smaller ring of columns, a small stage, the obelisk spire, its ball and the gilt dragon
weathervane (here a simple stylised dragon). The body: a basilica with tall round-arched windows under a balustraded cornice. Stage
heights, window sizes and the dragon's form are stylised from look-only Commons photographs. No lettering. Everything stands inside the
outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import run, turn_mesh, window

NAME = "st-mary-le-bow"
FINISH = {"bw-stone": "e2d7c1", "bw-dress": "cbbfa8", "bw-lead": "8a8790", "bw-dark": "3e434a", "bw-gilt": "d4a12c",
          "lm-pane": "3b4a55"}
INSCRIPTIONS = {}
THETA = 89.0

BU0, BU1, BV0, BV1 = -16.4, 9.2, -13.4, 10.6     # the body
TU0, TU1, TV0, TV1 = 12.0, 21.4, 1.7, 11.1       # the tower, 9.4 m square
WALL, RIDGE = 11.0, 16.0
TOWER = 31.0                                     # the tower's cornice


def build(p):
    from city_landmarks import box, lathe, rod
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    S, D, L, K, G = "bw-stone", "bw-dress", "bw-lead", "bw-dark", "bw-gilt"

    # ---- the body: walls, a cornice and balustrade, the pitched roof, round-arched windows ----------------------------------
    box(m, BU0, BU1, BV0, BV1, base, g + WALL, S)
    box(m, BU0 - .1, BU1 + .1, BV0 - .1, BV1 + .1, base - .03, g + .8, D)
    box(m, BU0 - .2, BU1 + .2, BV0 - .2, BV1 + .2, g + WALL - .02, g + WALL + .6, D)
    for z0, z1 in ((g + WALL + .58, g + WALL + .8), (g + WALL + 1.5, g + WALL + 1.72)):       # the balustrade's plinth and rail
        box(m, BU0 - .1, BU1 + .1, BV0 - .1, BV0 + .2, z0, z1, D)
        box(m, BU0 - .1, BU1 + .1, BV1 - .2, BV1 + .1, z0, z1, D)
        box(m, BU0 - .1, BU0 + .2, BV0 + .21, BV1 - .21, z0, z1, D)
        box(m, BU1 - .2, BU1 + .1, BV0 + .21, BV1 - .21, z0, z1, D)
    for k in range(int((BV1 - BV0) / .5)):                                                   # balusters, south and north
        v = BV0 + .4 + k * .5
        if v < BV1 - .3:
            box(m, BU0 - .02, BU0 + .1, v - .07, v + .07, g + WALL + .79, g + WALL + 1.51, D)
            box(m, BU1 - .1, BU1 + .02, v - .07, v + .07, g + WALL + .79, g + WALL + 1.51, D)
    for k in range(int((BU1 - BU0) / .5)):                                                   # and at the ends
        u = BU0 + .45 + k * .5
        if u < BU1 - .35:
            box(m, u - .07, u + .07, BV0 - .02, BV0 + .1, g + WALL + .79, g + WALL + 1.51, D)
            box(m, u - .07, u + .07, BV1 - .1, BV1 + .02, g + WALL + .79, g + WALL + 1.51, D)
    rc = (BU0 + 1.2) / 2 - 2.6                                                               # the ridge, over the nave
    from city_landmarks import slab_y
    slab_y(m, [(BU0 + .6, g + WALL + .5), (1.4, g + WALL + .5), (rc, g + RIDGE)], BV0 + .7, BV1 - .7, L)
    for v0, v1 in ((BV0 + .55, BV0 + .95), (BV1 - .95, BV1 - .55)):                         # stone gables at its ends
        slab_y(m, [(BU0 + .5, g + WALL + .45), (1.5, g + WALL + .45), (rc, g + RIDGE + .35)], v0, v1, D)
    for k in range(4):                                                                       # the south side
        window(m, "u", BU0, -1, BV0 + 3.6 + k * 5.8, 2.6, g + 3.0, g + 9.4, D, lights=1, transoms=0, rise=.5)
    for k in range(4):                                                                       # the east end
        c = BU0 + 3.3 + k * 6.3
        window(m, "v", BV0, -1, c, 2.6 if k != 1 else 3.4, g + 3.0, g + 9.4, D, lights=1 if k != 1 else 3, transoms=0, rise=.5)
    for k in range(3):                                                                       # the west front on Bow Lane
        c = BU0 + 4.0 + k * 8.0
        if k == 1:
            window(m, "v", BV1, 1, c, 2.4, g - .3, g + 4.6, D, lights=1, transoms=0, rise=.5, pane=K, sheen=False)
            window(m, "v", BV1, 1, c, 2.0, g + 6.0, g + 9.6, D, lights=1, transoms=0, rise=.5)
        else:
            window(m, "v", BV1, 1, c, 2.6, g + 3.0, g + 9.4, D, lights=1, transoms=0, rise=.5)
    for k in range(3):                                                                       # the north side, east of the tower
        window(m, "u", BU1, 1, BV0 + 2.6 + k * 5.0, 2.4, g + 3.0, g + 9.4, D, lights=1, transoms=0, rise=.5)

    # the link between the body and the tower
    box(m, BU1 - .3, TU0 + .3, TV0 + 1.0, TV1 - .6, base - .05, g + 9.0, S)
    box(m, BU1 - .2, TU0 + .2, TV0 + .9, TV1 - .5, g + 8.98, g + 9.5, D)

    # ---- the tower ------------------------------------------------------------------------------------------------------------
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    box(m, TU0, TU1, TV0, TV1, base - .07, g + TOWER, S)
    box(m, TU0 - .15, TU1 + .15, TV0 - .15, TV1 + .15, base - .09, g + 1.0, D)
    for z in (g + 9.0, g + 18.8):                                                            # string courses
        box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, z, z + .45, D)
    box(m, TU0 - .3, TU1 + .3, TV0 - .3, TV1 + .3, g + TOWER - .03, g + TOWER + .9, D)       # the cornice
    # the doorways to Cheapside and Bow Lane: rusticated surrounds round deep arches
    window(m, "u", TU1, 1, cv, 3.2, g - .3, g + 6.6, D, lights=1, transoms=0, rise=.5, pane=K, sheen=False)
    window(m, "v", TV1, 1, cu, 3.2, g - .3, g + 6.6, D, lights=1, transoms=0, rise=.5, pane=K, sheen=False)
    for (axis, fc, out, c) in (("u", TU1, 1, cv), ("v", TV1, 1, cu)):
        for s in (-1, 1):                                                                    # rusticated blocks either side
            for k in range(6):
                z = g + .9 + k * 1.05
                a0, a1 = c + s * 1.95 - .55, c + s * 1.95 + .55
                n0, n1 = sorted((fc - out * .05, fc + out * (.14 + .02 * (k % 2))))
                if axis == "u":
                    box(m, n0, n1, a0, a1, z, z + .8, D)
                else:
                    box(m, a0, a1, n0, n1, z, z + .8, D)
        window(m, axis, fc, out, c, 1.4, g + 11.4, g + 15.8, D, lights=1, transoms=0, rise=.5)    # a window over each door
    window(m, "u", TU0, -1, cv, 1.4, g + 11.4, g + 15.8, D, lights=1, transoms=0, rise=.5)
    window(m, "v", TV0, -1, cu, 1.4, g + 11.4, g + 15.8, D, lights=1, transoms=0, rise=.5)
    # the belfry stage: a tall arched opening each side, paired pilasters at the corners
    for axis, fc, out, c in (("u", TU1, 1, cv), ("u", TU0, -1, cv), ("v", TV1, 1, cu), ("v", TV0, -1, cu)):
        window(m, axis, fc, out, c, 2.8, g + 20.0, g + 28.6, D, lights=1, transoms=0, rise=.5, pane=K, sheen=False)
    for k, off in enumerate((.55, 1.65)):                                                    # paired pilasters at the corners
        for a in (TV0 + off, TV1 - off):
            for fc, out in ((TU0, -1), (TU1, 1)):
                n0, n1 = sorted((fc - out * .02, fc + out * (.18 + k * .01)))
                box(m, n0, n1, a - .3, a + .3, g + 19.4, g + 30.6 + k * .02, D)
        for a in (TU0 + off, TU1 - off):
            for fc, out in ((TV0, -1), (TV1, 1)):
                n0, n1 = sorted((fc - out * .02, fc + out * (.18 + k * .01)))
                box(m, a - .3, a + .3, n0, n1, g + 19.45, g + 30.64 + k * .02, D)
    # the balustrade and corner pinnacles
    bt = g + TOWER + .88
    for z0, z1 in ((bt, bt + .25), (bt + 1.05, bt + 1.3)):
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV0 + .2, z0, z1, D)
        box(m, TU0 - .1, TU1 + .1, TV1 - .2, TV1 + .1, z0, z1, D)
        box(m, TU0 - .1, TU0 + .2, TV0 + .21, TV1 - .21, z0, z1, D)
        box(m, TU1 - .2, TU1 + .1, TV0 + .21, TV1 - .21, z0, z1, D)
    for k in range(13):
        t = TU0 + 1.0 + k * (TU1 - TU0 - 2.0) / 12
        box(m, t - .07, t + .07, TV0 - .03, TV0 + .1, bt + .24, bt + 1.06, D)
        box(m, t - .07, t + .07, TV1 - .1, TV1 + .03, bt + .24, bt + 1.06, D)
        t = TV0 + 1.0 + k * (TV1 - TV0 - 2.0) / 12
        box(m, TU0 - .03, TU0 + .1, t - .07, t + .07, bt + .24, bt + 1.06, D)
        box(m, TU1 - .1, TU1 + .03, t - .07, t + .07, bt + .24, bt + 1.06, D)
    corners = [(TU0 + .5, TV0 + .5), (TU0 + .5, TV1 - .5), (TU1 - .5, TV0 + .5), (TU1 - .5, TV1 - .5)]
    for x, y in corners:
        box(m, x - .55, x + .55, y - .55, y + .55, bt - .02, bt + 1.9, S)
        lathe(m, x, y, [(bt + 1.88, .62), (bt + 2.2, .62), (bt + 2.2, .42), (bt + 5.2, .08)], D, 4)
        lathe(m, x, y, [(bt + 5.0, .16), (bt + 5.5, .03)], D, 6)

    # ---- the steeple ----------------------------------------------------------------------------------------------------------
    z = bt + .2
    lathe(m, cu, cv, [(z - .1, 3.95), (z + .7, 3.95)], D, 16)                                # the temple's base
    lathe(m, cu, cv, [(z + .6, 2.5), (z + 9.6, 2.5)], S, 12)                                 # its core
    for k in range(12):
        a = math.tau * (k + .5) / 12
        x, y = cu + 3.45 * math.cos(a), cv + 3.45 * math.sin(a)
        lathe(m, x, y, [(z + .68, .34), (z + 1.0, .34), (z + 1.0, .25), (z + 8.6, .21), (z + 8.6, .32), (z + 8.95, .32)], S, 6)
    lathe(m, cu, cv, [(z + 8.9, 3.9), (z + 9.9, 3.9), (z + 9.9, 3.3), (z + 10.5, 3.3)], D, 16)  # entablature and attic
    for (x, y), (dx, dy) in zip(corners, ((1, 1), (1, -1), (-1, 1), (-1, -1))):              # the flying scrolls
        top = (cu - dx * 2.8 * .7071, cv - dy * 2.8 * .7071, z + 9.4)
        mid = (x + dx * .3 + (top[0] - x) * .45, y + dy * .3 + (top[1] - y) * .45, bt + 5.6)
        rod(m, (x + dx * .1, y + dy * .1, bt + 1.8), mid, .16, D)
        rod(m, mid, top, .16, D)
    z += 10.4
    lathe(m, cu, cv, [(z, 1.8), (z + 4.6, 1.8)], S, 12)                                       # the second stage
    for k in range(12):
        a = math.tau * k / 12
        x, y = cu + 2.35 * math.cos(a), cv + 2.35 * math.sin(a)
        lathe(m, x, y, [(z + .02, .18), (z + 3.8, .14), (z + 3.8, .22), (z + 4.1, .22)], S, 6)
    lathe(m, cu, cv, [(z + 4.05, 2.6), (z + 4.75, 2.6), (z + 4.75, 1.5)], D, 12)
    for k in range(4):                                                                        # consoles round the third stage
        a = math.tau * (k + .5) / 4
        rod(m, (cu + 2.3 * math.cos(a), cv + 2.3 * math.sin(a), z + 4.7), (cu + 1.05 * math.cos(a), cv + 1.05 * math.sin(a), z + 7.4),
            .22, D)
    z += 4.7
    lathe(m, cu, cv, [(z - .05, 1.3), (z + 3.6, 1.1)], S, 8)                                  # the third stage
    lathe(m, cu, cv, [(z + 3.55, 1.4), (z + 4.0, 1.4)], D, 8)
    z += 3.95
    lathe(m, cu, cv, [(z, .95), (z + 13.0, .12)], S, 4)                                       # the obelisk spire
    lathe(m, cu, cv, [(z + 12.8, .02), (z + 12.95, .3), (z + 13.35, .3), (z + 13.5, .02)], G, 8)   # the ball
    rod(m, (cu, cv, z + 13.4), (cu, cv, z + 15.2), .04, G, 4)
    dragon(m, cu, cv, z + 14.3)
    return turn_mesh(m, THETA)


def dragon(m, x, y, z):
    """The weathervane: a stylised gilt dragon, 2.6 m long along +v, wings raised, its tail curled down."""
    G = "bw-gilt"
    from city_landmarks import rod, solid
    pts = [(-1.2, -.15), (-.6, 0), (0, .05), (.6, .2), (1.0, .45), (1.3, .5)]                # tail to head along v, rising
    for (a, b), (c, d) in zip(pts, pts[1:]):
        rod(m, (x, y + a, z + b), (x, y + c, z + d), .09 if a > -.7 else .05, G)
    rod(m, (x, y - 1.2, z - .15), (x, y - 1.35, z - .45), .04, G)                             # the tail's curl
    rod(m, (x, y + 1.3, z + .5), (x, y + 1.55, z + .42), .06, G)                              # the snout
    for s in (-1, 1):                                                                         # the wings, thin plates
        wing = [(x + s * .03, y - .3, z + .1), (x + s * .03, y + .5, z + .3), (x + s * .5, y - .1, z + 1.0)]
        solid(m, [wing, [(px, py - .04, pz) for px, py, pz in wing]], G)
    for v in (-.3, .5):                                                                       # the legs
        rod(m, (x, y + v, z + .1), (x, y + v + .08, z - .35), .04, G)


if __name__ == "__main__":
    run(NAME, build, FINISH)
