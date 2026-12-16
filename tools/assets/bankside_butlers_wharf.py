"""Butler's Wharf Building, Shad Thames (Tolley and Dale, 1871-73; partly rebuilt after fire, restored and rebuilt within in the
1980s as flats; OSM way 93612990, "Butlers Wharf Buildings"). Historic England list entry 1385896, "Butler's Wharf Building (No.36)
and Butler's Wharf West (Nos.38-42)", grade II.

python tools/assets/build_assets.py bankside_butlers_wharf

Survey (lm163_bankside_survey.json "butlers-wharf", bearing 291.2: +y faces west-north-west, upstream to Tower Bridge and the
tower-bridge ride; +x is the river front, -x the Shad Thames front). The OSM way is the 125 m range between the river and Shad Thames.
The EA LiDAR DSM (2.5 m grid, m OD; the ground at 3.2-4.6) gives the heights: the parapets at 28-29 along the whole range and an attic
over its downstream end (y -33..-53) at 34-35.7, the DSM top. The list entry gives the composition: stock brick with white brick
dressings and stucco, six and seven storeys with later attic extensions; a symmetrical river front with a slightly projecting central
pavilion of four bays with a pedimented top and end pavilions of six bays with rusticated quoins and a large stucco cornice, joined by
twelve-bay links; on the ground floor cast-iron Doric columns alternating with brick piers under an iron girder entablature; a
two-storey waggon-way portico through the central pavilion with giant cast-iron Doric columns; white brick segmental arches; fourteen
hatch ranks on the river front, now balconies. Here the hatch ranks are taller openings with dark frames every third bay; the
replica gangway bridges to the Cardamom Building cross Shad Thames, outside the way, and are not built. The storey heights, the bay
pitch, where the pavilions fall on the way's three river segments and the colours are stylised. No lettering: the name painted on
the river front is left off.

Lane rule: the walls stand 0.45 m inside the way and the ground floor 1.3 m inside it; the columns, cornices and pediment stay inside.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bankside import GLASS, feat, grow, plinth, rect, run, window   # noqa: E402
from city_landmarks import clip, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "butlers-wharf"
INSCRIPTIONS = {}
TOPS = {}
# 22 000, not 15 000: the range is 125 m long on both its fronts, seven storeys of windows on a 4-5 m bay, and that rhythm is what
# reads as a Thames warehouse; at 15 000 the bays had to open to 6-7 m and the fronts read as an office block.
BUDGET = 22000
FINISH = {"bw-brick": "cfa868", "bw-white": "ece6d6", "bw-stucco": "e3d9c6", "bw-iron": "3d3a3c", "bw-hatch": "6b5644",
          "bw-roof": "8d8582", "bw-attic": "b9b6b0"}
BRICK, WHITE, STUCCO, IRON, HATCH, ROOF, ATTIC = FINISH
GIRDER, CORNICE, PARAPET, ATTIC_TOP = 8.4, 27.3, 28.45, 35.0
FLOORS = [9.2 + 3.0 * k for k in range(6)]          # the six upper floors' window sills (m OD)
RIVER = (7, 9, 11)                                   # the outline's river edges (from vertex i to i + 1)
PAVILIONS = [(7, -58.5, -40.0), (9, -6.0, 5.6), (11, 44.0, 62.0)]   # edge, y from, y to: the end and central pavilions


def edge(ring, i):
    a, b = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(a, b)
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    return a, d, L, math.atan2(-d[0], d[1])


def at_y(ring, i, y):
    """The point of edge i at y, and its distance along the edge."""
    a, d, L, _ = edge(ring, i)
    s = (y - a[1]) / d[1]
    return (a[0] + d[0] * s, a[1] + d[1] * s), s


def fronts(m, ring, k):
    """The upper floors' windows on every wall of the face ring, the river fronts' hatch ranks every third bay (a bay every 4 m on the river, 5.2 m elsewhere)."""
    for i in range(len(ring)):
        a, d, L, ang = edge(ring, i)
        if L < 4:
            continue
        river = i in RIVER
        n = int(L / (4.0 if river else 5.2))
        for j in range(n):
            o = (a[0] + d[0] * L * (j + .5) / n, a[1] + d[1] * L * (j + .5) / n)
            if i == 9 and abs(o[1]) < 3.4:   # the waggon-way portico's two storeys
                floors = FLOORS[2:]
            else:
                floors = FLOORS
            for z in floors:
                if river and (j + k) % 3 == 0:
                    window(m, o, ang, 1.3, z - .3, z + 2.0, "square", HATCH, fw=.16, proud=.1, depth=.1, sill=False)
                else:
                    window(m, o, ang, 1.2, z, z + 1.7, "round", WHITE, fw=.15, proud=.07, depth=.1, n=1, sill=False)


def ground_floor(m, ring, inner, g0):
    """Cast-iron Doric columns alternating with brick piers along the river under the girder, the ground floor behind them."""
    for i in RIVER:
        a, d, L, ang = edge(ring, i)
        nx, ny = math.cos(ang), math.sin(ang)
        n = int(L / 3.6)
        for j in range(n + 1):
            s = .9 + (L - 1.8) * j / n
            x, y = a[0] + d[0] * s - nx * .85, a[1] + d[1] * s - ny * .85
            if i == 9 and abs(y) < 3.4:
                continue
            if j % 2:
                feat(m, (x, y), ang, rect(-.4, .4, g0 + .02, GIRDER - .3), -.35, .35, BRICK)
            else:
                lathe(m, x, y, [(g0 + .02, .22), (GIRDER - .7, .17), (GIRDER - .62, .27), (GIRDER - .3, .27)], IRON, sides=8)
    for i in range(len(inner)):
        a, d, L, ang = edge(inner, i)
        if L < 4:
            continue
        n = int(L / 4.6)
        for j in range(n):
            o = (a[0] + d[0] * L * (j + .5) / n, a[1] + d[1] * L * (j + .5) / n)
            window(m, o, ang, 2.6, 4.9, 7.4, "square", IRON, fw=.12, proud=.06, depth=.1, sill=False)


def pavilions(m, face, g0):
    for i, y0, y1 in PAVILIONS:
        p0, s0 = at_y(face, i, y0)
        p1, s1 = at_y(face, i, y1)
        _, d, _, ang = edge(face, i)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        half = (s1 - s0) / 2
        for q in (p0, p1):                                                                  # rusticated quoins at its ends
            for k in range(9):
                z = GIRDER + .55 + k * 2.05
                w = .55 if k % 2 else .8
                feat(m, q, ang, rect(-w, w, z, z + 1.6), -.05, .16, STUCCO)
        feat(m, mid, ang, rect(-half - .3, half + .3, CORNICE - .55, CORNICE + .55), -.1, .42, STUCCO)   # the big stucco cornice
        if i == 9:                                                                          # the central pavilion's pediment
            feat(m, mid, ang, rect(-half, half, PARAPET - .15, PARAPET + .55), -.3, .3, STUCCO)
            feat(m, mid, ang, [(-half + .2, PARAPET + .5), (half - .2, PARAPET + .5), (0.0, PARAPET + 3.0)], -.35, .25, STUCCO)
            window(m, mid, ang, 5.2, GIRDER + .1, 14.3, "square", IRON, fw=.3, proud=.13, depth=.2, pane="bk-door", sill=False)
            for t in (-1.7, 1.7):                                                           # its giant cast-iron columns
                x, y = mid[0] + d[0] * t + math.cos(ang) * .2, mid[1] + d[1] * t + math.sin(ang) * .2
                lathe(m, x, y, [(g0 + .02, .2), (13.6, .17), (13.7, .24), (14.1, .24)], IRON, sides=8)


def build(p):
    m = KitMesh()
    g0 = p["ground_min"] - .3
    ring = [tuple(q) for q in p["outline"]]
    face, inner = grow(ring, -.45), grow(ring, -1.3)
    plinth(m, inner, g0, GIRDER + .2, BRICK)                                               # the ground floor, set back
    plinth(m, grow(ring, -.4), GIRDER - .45, GIRDER + .05, IRON)                           # the iron girder entablature
    plinth(m, face, GIRDER, PARAPET - .1, BRICK)                                           # the six floors and the parapet over it
    plinth(m, grow(ring, -.25), CORNICE - .2, CORNICE + .25, STUCCO)                       # the cornice
    plinth(m, grow(ring, -.38), PARAPET - .12, PARAPET, STUCCO)
    plinth(m, grow(ring, -.7), PARAPET - .2, PARAPET + .03, ROOF)                          # the flat roof inside the coping
    attic = grow(clip(clip(face, lambda q: -33.5 - q[1]), lambda q: q[1] + 56.0), -1.6)    # the downstream end's attic storeys
    plinth(m, attic, PARAPET - .3, ATTIC_TOP, ATTIC)
    plinth(m, grow(attic, .1), ATTIC_TOP - .1, ATTIC_TOP + .15, ROOF)
    for i in range(len(attic)):
        a, d, L, ang = edge(attic, i)
        if L > 4:
            for z in (29.6, 32.6):
                window(m, (a[0] + d[0] * L / 2, a[1] + d[1] * L / 2), ang, L - 2.0, z, z + 1.8, "square", ATTIC, fw=.12,
                       proud=.06, depth=.08, sill=False)
    ground_floor(m, ring, inner, g0)
    fronts(m, face, 0)
    pavilions(m, face, g0)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
