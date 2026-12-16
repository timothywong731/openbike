"""St Bride's, Fleet Street (Wren, 1671-78; the steeple 1701-03; Historic England 1064657, grade I; OSM way 4076420).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/fleet_st_brides.py

Wren's Portland stone church behind Fleet Street, best known for its steeple, the tallest of his, said to have given the tiered
wedding cake its shape: four diminishing octagonal stages of open arches, each with its cornice, on the square tower, and an
obelisk spire with a ball and vane on top. The tower has a west door, round-headed windows, an oculus and a belfry stage with paired
pilasters and a round-headed opening on each face under a pediment, and urns on its corners. The body is modest: aisles with two
tiers of windows (square-headed below, round-headed above) under a cornice and parapet, a clerestory of round windows over them
under a low lead roof, and the east front's stone pediment over Bride Lane. Low vestry ranges stand to its south.

Built in the survey's frame (x east, y north: the bearing is within 1.2 degrees of north), z metres OD. Measured from OSM and the EA
1 m LiDAR (lm163_fleet_survey.json and DSM probes): the ground 10.6-11.0 m OD, falling to 7 m at Bride Lane on the east; the aisles'
parapets at about 20 m OD, the clerestory's eaves 24 and the ridge 27.3; the tower's 7.6 by 9.2 m footprint (the outline's west
bump); the tower top at 44-47 m OD with the steeple's stages narrowing over it (DSM radii of about 4 m at 47, 3 at 55, 2 at 61 and
1.5 at 66-68) and its tip at 71.33 (the DSM top); the vestries at about 17.5 m OD. The stage heights, the arches, the windows and the
bay count are guessed from look-only Wikimedia Commons photographs ("St Bride's Church, Fleet Street, London.jpg", "St Brides
Church spire.jpg"). No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fleet_kit import feat, guard, plinth, run, window   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-brides"
FINISH = {"sb-stone": "e0d6c1", "sb-shade": "c7baa2", "sb-lead": "8c8a93", "sb-louvre": "4f4840", "sb-door": "4a3a30",
          "sb-gilt": "d9a52a"}
STONE, SHADE, LEAD, LOUVRE, DOOR, GILT = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 10.8
# the body (aisles and nave) inside the outline: the south wall clears the outline's light well, the north wall follows its slant
BODY = [(-17.5, -6.5), (18.9, -6.5), (18.9, 9.1), (18.1, 9.1), (18.1, 13.0), (-17.5, 11.55)]
# the vestry ranges south of the body (the outline south of y -6, 0.2 m inside it; shapely, simplified)
ANNEXES = [[(-17.54, -6.2), (-17.16, -15.98), (-9.13, -15.65), (-9.27, -12.21), (-7.05, -12.11), (-7.17, -8.99), (-9.48, -9.08),
            (-9.55, -6.2)],
           [(-6.06, -6.2), (-5.96, -9.12), (1.1, -8.84), (1.38, -15.74), (11.08, -15.35), (10.8, -8.29), (19.18, -7.96),
            (19.12, -6.2)]]
AISLE = 20.2
NV0, NV1, NX1, EAVE, RIDGE = -1.6, 8.1, 18.9, 24.2, 27.3
TX0, TX1, TY0, TY1 = -19.95, -12.6, -1.9, 7.2         # the tower
TC = ((TX0 + TX1) / 2, (TY0 + TY1) / 2)                # the steeple's axis
TOWER = 41.2


def band(m, ring, z0, z1, d, c=SHADE):
    r = offset(ring, -d)
    assert simple(r), ("band folds", d)
    plinth(m, r, z0, z1, c)


def body_windows(m):
    """Two tiers in the aisles' long walls."""
    for a, b in zip(BODY, BODY[1:] + BODY[:1]):
        L = math.dist(a, b)
        if L < 20:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ang = math.atan2(-d[0], d[1])
        n = int((L - 4.5) / 4.0)
        for k in range(n):
            t = 2.25 + (L - 4.5) * (k + .5) / n
            o = (a[0] + d[0] * t, a[1] + d[1] * t)
            if abs(o[1] - 2.6) < 5.5 and o[0] < TX1 + .5:
                continue                                                        # behind the tower
            window(m, o, ang, 1.5, 12.2, 14.6, "square", SHADE, fw=.18, proud=.1, depth=.15, sill=True)
            window(m, o, ang, 1.6, 16.2, 19.0, "round", SHADE, fw=.18, proud=.1, depth=.15, n=4, sill=True)


def octagon_stage(m, r, z0, z1, arch, cornice):
    """An open octagonal stage: an arched opening in each face, pilasters on the angles, its cornice."""
    cu, cv = TC
    lathe(m, cu, cv, [(z0 - .05, r), (z1, r)], STONE, 8)
    f = r * math.cos(math.pi / 8)
    for k in range(8):
        ang = math.pi * k / 4
        window(m, (cu + f * math.cos(ang), cv + f * math.sin(ang)), ang, arch, z0 + .35, z1 - .45, "round", SHADE, fw=.12, proud=.06,
               depth=.3, pane=LOUVRE, n=4, sill=False)
        a = ang + math.pi / 8
        lathe(m, cu + r * math.cos(a), cv + r * math.sin(a), [(z0, .17), (z1 - .05, .15)], STONE, 4)
    lathe(m, cu, cv, [(z1 - .03, r + cornice), (z1 + .4, r + cornice)], SHADE, 8)


def tower(m):
    cu, cv = TC
    box(m, TX0, TX1, TY0, TY1, STREET - .3, TOWER + .02, STONE)
    for z0, z1 in ((15.45, 15.8), (AISLE - .5, AISLE + .1), (31.3, 31.8)):
        box(m, TX0 - .12, TX1 + .12, TY0 - .12, TY1 + .12, z0, z1, SHADE)
    # the west door under its pediment, a window over it, oculi; the belfry's paired pilasters and openings on all four faces
    window(m, (TX0, cv), W, 2.0, STREET + .02, 15.0, "round", SHADE, fw=.3, proud=.14, depth=.3, pane=DOOR, n=4, sill=False, foot=.03)
    feat(m, (TX0, cv), W, [(-1.9, 15.85), (1.9, 15.85), (0, 16.9)], -.05, .3, STONE)
    for ang, o, w in ((W, (TX0, cv), TY1 - TY0), (N, (cu, TY1), TX1 - TX0), (S, (cu, TY0), TX1 - TX0)):
        window(m, o, ang, 1.4, 21.6, 25.4, "round", SHADE, fw=.18, proud=.1, depth=.2, n=4)
        feat(m, o, ang, [(.95 * math.cos(t), 28.4 + .95 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.05, .14,
             SHADE)
        feat(m, o, ang, [(.75 * math.cos(t), 28.4 + .75 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.04, .18,
             LOUVRE)
    for ang, o, w in ((W, (TX0, cv), TY1 - TY0), (E, (TX1, cv), TY1 - TY0), (N, (cu, TY1), TX1 - TX0), (S, (cu, TY0), TX1 - TX0)):
        window(m, o, ang, 2.0, 32.6, 39.4, "round", SHADE, fw=.22, proud=.12, depth=.4, pane=LOUVRE, n=4, sill=True)
        for s in (-1, 1):
            for x in (1.75, 2.45):
                feat(m, o, ang, [(s * x - .25, 31.85), (s * x + .25, 31.85), (s * x + .25, 41.0), (s * x - .25, 41.0)], -.05, .18,
                     STONE)
        feat(m, o, ang, [(-w / 2 - .3, 41.9), (w / 2 + .3, 41.9), (0, 44.1)], -.6, .28, STONE)            # its pediment
    box(m, TX0 - .3, TX1 + .3, TY0 - .3, TY1 + .3, TOWER - .02, TOWER + .75, SHADE)                       # entablature
    for x in (TX0 + .3, TX1 - .3):
        for y in (TY0 + .3, TY1 - .3):
            box(m, x - .32, x + .32, y - .32, y + .32, TOWER + .72, 42.9, STONE)
            lathe(m, x, y, [(42.85, .25), (43.1, .14), (43.6, .38), (44.1, .24), (44.5, .04)], STONE, 6)
    # the four octagonal stages, the obelisk spire, its ball and the vane
    lathe(m, cu, cv, [(TOWER + .7, 3.6), (43.4, 3.6)], STONE, 8)
    octagon_stage(m, 3.4, 43.4, 49.4, 1.6, .3)
    octagon_stage(m, 2.8, 49.75, 54.8, 1.3, .25)
    octagon_stage(m, 2.25, 55.15, 59.3, 1.05, .22)
    octagon_stage(m, 1.75, 59.65, 62.9, .8, .2)
    lathe(m, cu, cv, [(63.25, 1.1), (63.7, 1.0), (70.2, .2)], STONE, 8)
    lathe(m, cu, cv, [(70.1, .12), (70.3, .24), (70.55, .1)], GILT, 6)
    m.beam((cu, cv, 70.5), (cu, cv, 71.33), .04, GILT, 4)
    m.beam((cu - .1, cv, 71.0), (cu + .6, cv, 71.0), .03, GILT, 4)


def build(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .3, 11.05, SHADE)                       # the base meets the lowest ground
    # ---- the vestries ----
    for ring in ANNEXES:
        plinth(m, ring, STREET - .2, 17.5, STONE)
        band(m, ring, 17.45, 17.7, .06)
        for a, c in zip(ring, ring[1:] + ring[:1]):
            L = math.dist(a, c)
            if L < 5 or (a[1] + c[1]) / 2 > -6.6:
                continue                                                         # short, or inside the body
            d = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
            for k in range(int(L / 3.2)):
                t = L / 2 + (k - (int(L / 3.2) - 1) / 2) * 3.2
                window(m, (a[0] + d[0] * t, a[1] + d[1] * t), math.atan2(-d[0], d[1]), 1.1, 12.6, 15.6, "square", SHADE, fw=.15,
                       proud=.08, depth=.12, sill=True)
    # ---- the aisles: bands, windows, cornice and parapet ----
    plinth(m, BODY, STREET - .25, AISLE, STONE)
    band(m, BODY, 15.4, 15.75, .08)
    band(m, BODY, 19.45, 19.9, .16)
    band(m, BODY, AISLE - .05, AISLE + .7, .03, STONE)                              # the parapet
    band(m, BODY, AISLE + .65, AISLE + .85, -.08)
    body_windows(m)
    # ---- the clerestory, its round windows, the lead roof, the east front ----
    box(m, TX1 - .2, NX1, NV0, NV1, AISLE - .1, EAVE, STONE)
    box(m, TX1 - .15, NX1 + .02, NV0 - .2, NV1 + .2, EAVE - .4, EAVE + .02, SHADE)
    for k in range(7):
        x = TX1 + 2.4 + k * 4.2
        for y, ang in ((NV0, S), (NV1, N)):
            window(m, (x, y), ang, 1.2, 21.4, 23.3, "round", SHADE, fw=.15, proud=.08, depth=.12, n=6, sill=False)
    mid = (NV0 + NV1) / 2
    solid(m, [[(x, y, EAVE - .02) for x, y in ((TX1 - .3, NV0 - .1), (NX1 - .05, NV0 - .1), (NX1 - .05, NV1 + .1), (TX1 - .3, NV1 + .1))],
              [(x, y, RIDGE) for x, y in ((TX1 - .3, mid - .15), (NX1 - .05, mid - .15), (NX1 - .05, mid + .15), (TX1 - .3, mid + .15))]],
          LEAD)
    ey0, ey1 = -.6, 8.95
    ec = (ey0 + ey1) / 2
    box(m, NX1 - .3, 20.35, ey0, ey1, 8.0, EAVE - .03, STONE)
    box(m, NX1 - .25, 20.6, ey0 - .2, ey1 + .2, EAVE - .45, EAVE + .05, SHADE)
    feat(m, (20.35, ec), E, [(-(ey1 - ey0) / 2 - .2, EAVE), ((ey1 - ey0) / 2 + .2, EAVE), (0, 27.7)], -1.8, .22, STONE)
    window(m, (20.35, ec), E, 2.6, 14.0, 22.4, "round", SHADE, fw=.25, proud=.12, depth=.2, n=4, lights=3)
    for s in (-1, 1):
        window(m, (20.35, ec + s * 3.2), E, 1.2, 14.0, 19.8, "round", SHADE, fw=.2, proud=.1, depth=.15, n=4)
    tower(m)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
