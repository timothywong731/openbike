"""St Margaret's Church, Westminster (rebuilt 1486-1523; the tower recased and finished by John James, 1734-35; the west porch by
J. L. Pearson, 1891; OSM way 54486345). Historic England list entry 1226286, grade I.

python tools/assets/build_assets.py westmin_st_margarets_westminster

Survey (lm163_westmin_survey.json "st-margarets-westminster", bearing 87.1: +y runs east along the church to St Margaret Street and the
chelsea-bridge-westminster ride, +x is south, toward the Abbey). The OSM outline is square to the frame within a degree, so every
block is a rectangle in it. EA LiDAR DSM on 2 and 1 m grids (m OD; the ground 4.4-5.0, its lowest 4.34):
- the tower at the north-west corner, x -18.3..-10.6, y -21.9..-13.7: its parapet at 36.2-36.7, the corner pinnacles to 38-40, and a
  2 m spot at 42.8-43.0 in the middle (the flagstaff, the DSM top);
- the nave's clerestory, x -4.5..4.5, at 19.0-19.6 at its parapets with a low roof to 20.1, running y -20..23;
- the aisles, out to x -10.1 and 10.7, flat at 13.9-14.1 behind their parapets;
- the chancel's east bay narrowing to x -3.7..4.6 at y 21.4-24.2, still at the clerestory's height;
- the west porch, x -4.2..4.2, y -24.1..-20, at 9.5-10.0; the south porch, x 11..16.6, y 8.9..17.1, at 9.7-10 (trees over it give
  the 26-34 m spots there); low vestries either side of the chancel at 9-13.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used) and the list entry: Perpendicular Gothic in
pale stone, matching the Abbey model's palette (westminster.py abstone/abshade/abtrim/abroof): battlemented aisles of tall
four-light windows between buttresses with small pinnacles, a battlemented clerestory of three-light windows, the great five-light
east window over St Margaret Street, the square west tower in stages with paired louvred belfry lights, battlements, four corner
pinnacles and a flagstaff, and Pearson's gabled west porch. Bay counts, window sizes and string-course heights are stylised. No
lettering, no clock dial.

Lane rule: every block stands inside the outline (the buttresses reach it, the walls stand 0.6 m inside it); St Margaret Street and
Parliament Square run outside it. The Abbey's footprint (OSM way 364313092) lies wholly outside this one.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westmin import door, feat, plinth, rect, run, window   # noqa: E402
from city_landmarks import box, lathe, slab_x, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-margarets-westminster"
INSCRIPTIONS = {}
TOPS = {}
# the Abbey model's palette (westminster.py): stone, shade, trim and lead
FINISH = {"sm-stone": "d3c8ae", "sm-shade": "b7aa90", "sm-trim": "dfd5bd", "sm-lead": "b0aeb7"}
STONE, SHADE, TRIM, LEAD = FINISH
PX, PY, NX, NY = 0.0, math.pi / 2, math.pi, -math.pi / 2       # outward normals: +x (south), +y (east), -x (north), -y (west)
F0 = 5.1                                                       # the plinth's top
# the aisles' walls (the buttresses reach the outline at -10.1 and 10.6), their ends, and the parapet's top
AN, AS, AW, AE, ATOP = -9.5, 9.95, -19.7, 19.0, 14.0
# the clerestory, the chancel's east bay
CN, CS, CTOP, RIDGE = -4.4, 4.5, 19.2, 20.1
CW = AW - .07                                                  # the clerestory's west face, 7 cm proud of the aisles'
CHN, CHS, CHE = -3.6, 4.42, 24.0
TOWER = (-18.2, -9.3, -21.8, -13.8)                           # x0, x1, y0, y1
TTOP = 36.3
BAYS = [-16.0 + 4.6 * k for k in range(8)]                    # the aisles' window centres, y


def merlons(m, a, b, fixed, z, along_y, out, h=.65, pitch=1.15, depth=.35, color=STONE):
    """A battlement's merlons standing on z along a parapet from a to b, its outer face at fixed (out: +1 or -1, the side it faces)."""
    n = max(1, round((b - a) / pitch))
    w = (b - a) / n
    for k in range(n):
        c = a + w * (k + .5)
        lo, hi = (fixed - depth, fixed) if out > 0 else (fixed, fixed + depth)
        if along_y:
            box(m, lo, hi, c - w * .28, c + w * .28, z - .01, z + h, color)
        else:
            box(m, c - w * .28, c + w * .28, lo, hi, z - .01, z + h, color)


def parapet(m, x0, x1, y0, y1, z, k, sides="nsew"):
    """A coping band round a block's top at z, and merlons over it on the named sides."""
    box(m, x0 - .12, x1 + .12, y0 - .12, y1 + .12, z - .35 - .003 * k, z, SHADE)
    if "n" in sides:
        merlons(m, y0, y1, x0 - .1, z, True, -1)
    if "s" in sides:
        merlons(m, y0, y1, x1 + .1, z, True, 1)
    if "w" in sides:
        merlons(m, x0, x1, y0 - .1, z, False, -1)
    if "e" in sides:
        merlons(m, x0, x1, y1 + .1, z, False, 1)


def pinnacle(m, x, y, z, h, r, color=TRIM):
    """A small octagonal pinnacle: a shaft, a band and a crocketed spirelet reduced to a taper."""
    lathe(m, x, y, [(z - .02, r), (z + h * .45, r), (z + h * .45, r * 1.2), (z + h * .52, r * 1.2), (z + h * .52, r * .9),
                    (z + h, .03)], color, sides=8)


def buttress(m, x0, x1, y0, y1, z0, z1, k):
    """A stepped buttress (two offsets) with a pinnacle above the parapet."""
    mid = (z0 + z1) / 2
    box(m, x0, x1, y0, y1, z0 - .01 * k, mid, SHADE)
    nx0, nx1 = (x0 + .25, x1 + .02) if x0 < AN else (x0 - .02, x1 - .25)   # the upper stage set back from the outer face
    box(m, nx0, nx1, y0 + .05, y1 - .05, mid - .05, z1, SHADE)
    pinnacle(m, (nx0 + nx1) / 2, (y0 + y1) / 2, z1 - .02, 2.0, .3)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, p["outline"], G - .3, F0, SHADE)                     # the base meets the lowest ground (4.34 m OD)
    # ---- the aisles: one block, battlemented, with tall four-light windows between buttresses ----
    box(m, AN, AS, AW, AE, F0 - .1, ATOP - .3, STONE)
    parapet(m, AN, AS, AW, AE, ATOP, 0, "ns")
    for k, y in enumerate(BAYS + [BAYS[-1] + 4.6]):
        yb = y - 2.3
        if yb > TOWER[3] + .5:                                        # the tower covers the north aisle's west bay
            buttress(m, -10.08, AN + .08, yb - .45, yb + .45, F0 - .1, ATOP + .2, k)
        if not 8.2 < yb < 17.8:                                       # the south porch stands there
            buttress(m, AS - .08, 10.58, yb - .45, yb + .45, F0 - .12, ATOP + .2, k)
    for y in BAYS:
        if y > TOWER[3] + 2:
            window(m, (AN, y), NX, 2.8, 6.6, 12.3, "pointed", TRIM, fw=.2, proud=.14, depth=.16, lights=4)
        if not 8.4 < y < 17.6:
            window(m, (AS, y), PX, 2.8, 6.6, 12.3, "pointed", TRIM, fw=.2, proud=.14, depth=.16, lights=4)
    # ---- the clerestory over the nave and the chancel: battlemented, three-light windows, a low lead roof ----
    box(m, CN, CS, CW, CHE - 3.0, ATOP - .5, CTOP - .3, STONE)
    box(m, CHN, CHS, AE - 1.5, CHE, F0 - .14, CTOP - .32, STONE)          # the chancel's east bay, from the ground
    parapet(m, CN, CS, CW, CHE - 3.0, CTOP, 1, "nsw")
    parapet(m, CHN, CHS, CHE - 3.05, CHE, CTOP - .02, 2, "nse")
    slab_y(m, [(CN + .3, CTOP - .4), (CS - .3, CTOP - .4), ((CN + CS) / 2, RIDGE)], AW + .4, CHE - .3, LEAD)
    for y in BAYS:
        window(m, (CN, y), NX, 2.4, 15.0, 18.3, "pointed", TRIM, fw=.16, proud=.12, depth=.14, lights=3, sill=False)
        window(m, (CS, y), PX, 2.4, 15.0, 18.3, "pointed", TRIM, fw=.16, proud=.12, depth=.14, lights=3, sill=False)
    # the great east window over St Margaret Street, and the vestries either side of the chancel
    cx = (CHN + CHS) / 2
    window(m, (cx, CHE), PY, 5.0, 7.2, 17.6, "pointed", TRIM, fw=.28, proud=.16, depth=.2, lights=5, n=6)
    for x0, x1, top in ((AN + .02, CHN + .05, 10.6), (CHS - .05, 10.6, 11.2)):
        box(m, x0, x1, AE - .4, 21.25, F0 - .16, top, STONE)
        box(m, x0 - .1, x1 + .1, AE - .45, 21.35, top - .02, top + .3, SHADE)
        window(m, ((x0 + x1) / 2, 21.25), PY, 2.0, 6.4, 9.4, "pointed", TRIM, fw=.17, proud=.12, depth=.14, lights=2)
    for x in (CHN + .2, CHS - .2):                                    # the east bay's corner buttresses and pinnacles
        box(m, x - .35, x + .35, CHE - .45, CHE + .2, F0 - .18, CTOP + .3, SHADE)
        pinnacle(m, x, CHE - .16, CTOP + .28, 2.6, .34)
    # the west end: the west window over Pearson's gabled porch
    window(m, (0.05, CW), NY, 4.4, 10.2, 17.8, "pointed", TRIM, fw=.24, proud=.14, depth=.18, lights=5, n=6)
    box(m, -4.0, 4.0, -23.9, AW + .4, F0 - .2, 9.2, STONE)
    slab_y(m, [(-4.25, 9.1), (4.25, 9.1), (0, 11.4)], -24.0, AW + .3, SHADE)
    for x in (-3.75, 3.75):
        box(m, x - .3, x + .3, -24.05, -23.4, F0 - .22, 10.0, SHADE)
        pinnacle(m, x, -23.72, 9.98, 1.8, .28)
    door(m, (0.0, -23.9), NY, 2.4, F0, 8.0, "pointed", TRIM)
    # the south porch toward the Abbey, gabled, and the little vestry east of it
    box(m, 10.4, 16.4, 9.1, 16.9, F0 - .24, 9.0, STONE)
    slab_x(m, [(8.95, 8.95), (17.05, 8.95), (13.0, 11.4)], 10.3, 16.55, SHADE)
    door(m, (16.4, 13.0), PX, 2.2, F0, 7.6, "pointed", TRIM)
    box(m, 10.45, 15.1, 16.85, 18.9, F0 - .26, 8.2, STONE)
    box(m, 10.35, 15.2, 16.8, 19.0, 8.18, 8.5, SHADE)
    # ---- the tower: four stages, battlements, corner pinnacles and the flagstaff ----
    x0, x1, y0, y1 = TOWER
    box(m, x0, x1, y0, y1, F0 - .3, TTOP - .35, STONE)
    for z in (13.6, 21.4, 27.0):                                    # string courses
        box(m, x0 - .14, x1 + .14, y0 - .14, y1 + .14, z, z + .35, SHADE)
    for cxb, cyb in ((x0, y0), (x0, y1)):                          # clasping buttresses at the west corners
        box(m, cxb - .5, cxb + .5, cyb - .5, cyb + .5, F0 - .32, 26.9, SHADE)
    parapet(m, x0, x1, y0, y1, TTOP, 3, "nsew")
    tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
    for cxb, cyb in ((x0 + .3, y0 + .3), (x0 + .3, y1 - .3), (x1 - .3, y0 + .3), (x1 - .3, y1 - .3)):
        pinnacle(m, cxb, cyb, TTOP - .02, 3.4, .55)
    box(m, tx - .6, tx + .6, ty - .6, ty + .6, TTOP - .4, TTOP + .3, SHADE)
    m.beam((tx, ty, TTOP + .28), (tx, ty, p["top"] - .05), .09, SHADE, 6)   # the flagstaff, to the DSM top
    door(m, (tx, y0), NY, 2.0, F0, 8.6, "pointed", TRIM)
    window(m, (tx, y0), NY, 2.6, 15.0, 20.2, "pointed", TRIM, fw=.2, proud=.12, depth=.14, lights=3)
    window(m, (x0, ty), NX, 1.6, 9.0, 12.4, "pointed", TRIM, fw=.17, proud=.12, depth=.14, lights=2)
    window(m, (x0, ty), NX, 2.4, 15.0, 20.2, "pointed", TRIM, fw=.2, proud=.12, depth=.14, lights=3)
    for o, ang in (((tx, y0), NY), ((x0, ty), NX), ((tx, y1), PY), ((x1, ty), PX)):
        window(m, o, ang, 3.4, 28.2, 34.3, "pointed", TRIM, fw=.22, proud=.14, depth=.2, pane=SHADE, lights=2)   # the louvred belfry
        for z in (29.2, 30.4, 31.6):                                                                               # its louvres
            feat(m, o, ang, rect(-1.6, 1.6, z, z + .12), -.05, .04, STONE)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
