"""The former Royal College of Organists, Kensington Gore (Lieutenant H. H. Cole, R.E., 1875-76 for the National Training School for
Music, its sgraffito by F. W. Moody; Historic England 1217773, grade II; OSM way 117008110).

python tools/assets/build_assets.py west2_royal_college_of_organists

The list entry (read through its britishlistedbuildings.co.uk copy): stucco with inset panels of coloured sgraffito decoration, four
storeys and three main bays, a central entrance in a canted bay rising the full height, oriels flanking it on the second and third
storeys, mullion and transom windows, an eaves bracketed cornice and railings, and the return to the right treated the same way. The
sgraffito is drawn here as vertex-colour panels only: a maroon ground with cream figures abstracted to lozenges and tablets in friezes
between the storeys and on the piers between the bays. No lettering, no arms.

Built in the front's own axis frame (u out of the front, v along it to the north; the survey frame turned by the front's 2.8 degrees),
then turned back into the survey frame (lm164_west2_survey.json "royal-college-of-organists", --route albert-hall), z metres OD.
From OSM and the EA 1 m LiDAR: the front faces east onto the road round the Royal Albert Hall, its pavement at 17.9 m OD; the ground
falls to 13.7 m in the area along the west and north sides; the front block's eaves at 37-38 m OD with the roof to 40; the west
wing at 33-34 m and its north end at 26-28. The storey heights, the bay widths, the oriels' depth and the panels' layout are
estimated; the canted bay and the oriels stand inside the OSM outline.

Lane rule: everything below 2.3 m over the street stands inside the OSM outline (guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, clip, prism   # noqa: E402
from _west2_kit import (box, door, feat, guard, hip, normal, plinth, rect, ring_strips, ringband, run, to_uv, turn,   # noqa: E402
                        window)
from _tower import grow   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-college-of-organists"
INSCRIPTIONS = {}
FINISH = {"rco-stucco": "e4d8bd", "rco-trim": "d6c8aa", "rco-maroon": "7d3d35", "rco-figure": "eee2c4", "rco-slate": "7a7274",
          "rco-iron": "2a292c", "rco-base": "c9bc9f", "rco-door": "5a3b2c"}
STUCCO, TRIM, MAROON, FIGURE, SLATE, IRON, BASE, DOOR = FINISH
G = 17.9                                              # the pavement in front, m OD
STOREYS = (G, 22.6, 27.0, 31.4, 35.8)                 # floor levels and the eaves (guessed)
FRIEZES = ((21.6, 22.55), (26.0, 26.95), (30.4, 31.35), (34.8, 35.7))
WIN = ((18.9, 21.3), (23.0, 25.8), (27.4, 30.1), (31.8, 34.5))   # sill and head per storey
CORNICE = (35.75, 36.3)
RIDGE = 39.8


def motifs(m, o, ang, v0, v1, z0, z1, k=0):
    """A sgraffito panel: the maroon ground on the wall through o (facing ang) from v0 to v1 along it and z0 to z1, and cream figures
    on it, lozenges and tablets in turn about 0.6 m apart."""
    feat(m, o, ang, rect(v0, v1, z0, z1), -.05, .03, MAROON)
    n = max(1, round((v1 - v0) / .6))
    zm, h = (z0 + z1) / 2, (z1 - z0) / 2 - .1
    for j in range(n):
        a = v0 + (v1 - v0) * (j + .5) / n
        if (j + k) % 2:
            sec = [(a, zm - h), (a + .17, zm), (a, zm + h), (a - .17, zm)]
        else:
            sec = rect(a - .12, a + .12, zm - h * .7, zm + h * .7)
        feat(m, o, ang, sec, .02, .045, FIGURE)


def build(p):
    m = KitMesh()
    ring = [tuple(q) for q in p["outline"]]
    th = normal((16.0, -9.6), (15.1, 8.9))           # the front wall's outward normal
    uv = to_uv(ring, th)
    plinth(m, uv, p["ground_min"] - .3, G - .4, BASE)                         # the base meets the lowest ground
    front = sorted((q for q in uv if q[0] > 14), key=lambda q: q[1])          # the front's two corners
    UF = min(q[0] for q in front) - .2                                          # the door frame stands .13 proud
    VS, VN = front[0][1] + .1, front[-1][1] - .1
    UW = UF - 1.0                                                              # the wall face behind the canted bay
    vc = (VS + VN) / 2
    sides = (VS + 3.1, VN - 3.1)
    # ---- the front block (concave: a lightwell on the north side) ----
    body = [(-3.0, VS), (UW, VS), (UW, VN), (9.95, VN), (9.95, 4.16), (4.9, 4.16), (4.9, 8.25), (-3.0, 8.25)]
    plinth(m, body, G - .45, CORNICE[0] + .02, STUCCO)
    ringband(m, body, .05, G - .44, G + .6, TRIM)                             # the plinth course
    for z in STOREYS[1:4]:
        ringband(m, body, .08, z - .08 - .001 * z, z + .1, TRIM)                # the storey bands
    # the canted entrance bay, full height
    bay = [(UW - .05, vc - 3.0), (UF, vc - 1.8), (UF, vc + 1.8), (UW - .05, vc + 3.0)]
    prism(m, bay, G - .42, CORNICE[0] + .01, STUCCO)
    door(m, (UF, vc), 0.0, 1.9, G, 21.6, "round", TRIM, leaf=DOOR)
    for z0, z1 in WIN[1:]:
        window(m, (UF, vc), 0.0, 1.9, z0, z1, "square", TRIM, fw=.15, proud=.1, depth=.15, lights=2)
    for a, b in ((bay[0], bay[1]), (bay[2], bay[3])):
        o, ang = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), normal(a, b)
        half = math.dist(a, b) / 2
        for k, (z0, z1) in enumerate(FRIEZES):
            feat(m, o, ang, rect(-half + .12, half - .12, z0, z1), -.05, .03, MAROON)
        for z0, z1 in WIN[1:]:
            window(m, o, ang, .7, z0, z1, "square", TRIM, fw=.12, proud=.08, depth=.12)
    for k, (z0, z1) in enumerate(FRIEZES):
        motifs(m, (UF, vc), 0.0, -1.68, 1.68, z0, z1, k)
    # the side bays: windows below, oriels on the second and third storeys
    for s in sides:
        for z0, z1 in WIN[:2]:
            window(m, (UW, s), 0.0, 2.4, z0, z1, "square", TRIM, fw=.18, proud=.12, depth=.15, lights=2)
        box(m, UW - .05, UW + .75, s - 1.5, s + 1.5, 27.05, 35.4, STUCCO)                 # the oriel
        feat(m, (UW, s), 0.0, [(-1.5, 27.05), (1.5, 27.05), (.9, 26.1), (-.9, 26.1)], -.04, .7, TRIM)   # its corbel
        box(m, UW - .05, UW + .85, s - 1.6, s + 1.6, 35.4, 35.65, TRIM)                   # its cornice
        for z0, z1 in WIN[2:]:
            window(m, (UW + .75, s), 0.0, 2.2, z0, z1, "square", TRIM, fw=.14, proud=.08, depth=.15, lights=2)
        motifs(m, (UW + .75, s), 0.0, -1.35, 1.35, 30.4, 31.3, 1)
    # the sgraffito: friezes across the front, panels on the piers between the bays
    for k, (z0, z1) in enumerate(FRIEZES):
        for v0, v1 in ((VS + .15, sides[0] - 1.6), (sides[0] + 1.6, vc - 3.1), (vc + 3.1, sides[1] - 1.6), (sides[1] + 1.6, VN - .15)):
            motifs(m, (UW, 0.0), 0.0, v0, v1, z0, z1, k)
        if k < 2:
            for s in sides:
                motifs(m, (UW, 0.0), 0.0, s - 1.45, s + 1.45, z0, z1, k + 1)
    for v0, v1 in ((VS + .2, sides[0] - 1.7), (sides[0] + 1.7, vc - 3.2), (vc + 3.2, sides[1] - 1.7), (sides[1] + 1.7, VN - .2)):
        for z0, z1 in ((18.7, 21.4), (22.9, 25.9), (27.3, 30.2), (31.7, 34.6)):
            motifs(m, (UW, 0.0), 0.0, v0, v1, z0, z1, 1)
    # the return to the right (north), treated the same way
    for z0, z1 in WIN[1:]:                                                     # (the ground floor's sill would reach the pavement)
        window(m, (12.6, VN), math.pi / 2, 1.8, z0, z1, "square", TRIM, fw=.15, proud=.1, depth=.15, lights=2)
    for k, (z0, z1) in enumerate(FRIEZES):
        motifs(m, (0.0, VN), math.pi / 2, -UW + .15, -10.1, z0, z1, k)
    # the eaves: a bracketed cornice, railings, a hipped slate roof over the front range
    along_edges(m, body, .9, .07, .5, .42, CORNICE[0] - .55, CORNICE[0] + .035, TRIM, margin=.4)
    ringband(m, body, .5, CORNICE[0], CORNICE[1], TRIM)
    plinth(m, [(UW - .4, vc - 3.4), (UF + .4, vc - 2.0), (UF + .4, vc + 2.0), (UW - .4, vc + 3.4)], CORNICE[0] + .02,
           CORNICE[1] + .02, TRIM)
    along_edges(m, body, 1.1, .025, .05, .4, CORNICE[1] - .01, CORNICE[1] + 1.0, IRON, margin=.3)
    hip(m, 10.1, UW - .3, VS + .4, VN - .4, CORNICE[1] - .02, RIDGE, SLATE)
    # ---- the west wing and its lower north end ----
    wing = grow(clip(uv, lambda q: -2.85 - q[0]), -.02)                       # inside the outline's walls, not on them
    upper = grow(clip(wing, lambda q: 9.0 - q[1]), -.04)
    for part, z0, top, bands in ((wing, G - .43, 27.6, (22.6,)), (upper, 27.5, 33.9, (31.4,))):
        plinth(m, part, z0, top, STUCCO)
        ring_strips(m, part, 3.0, 1.3, max(z0, G) + .5, top - 1.6, margin=1.0, min_len=3.0)
        for z in bands:
            ringband(m, part, .06, z - .07, z + .13, TRIM)
        ringband(m, part, .25, top - .6, top + .2, TRIM)
    turn(m, th)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
