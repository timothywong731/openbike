"""Ivory House, St Katharine Docks (the dock company's Warehouse I, early C19 in its list entry, the only original warehouse left at the
docks; OSM ways 256517866, the building, and 256517865, the arcade along its south and west sides). Historic England list entry
1357856, "Warehouse I", grade II.

python tools/assets/build_assets.py bankside_ivory_house

Survey (lm163_bankside_survey.json "ivory-house", bearing 275.8: +y faces west, to the tower-bridge ride; +x is north). The two ways
make a T: the main range along the island between the West and East Docks (x -16.5..-2, y -36.4..46.7) and a wing running north from
its middle (x -2..41.5, y -18.1..-1.5); the arcade way is a 2 m strip along the range's south side and a 4 m strip across its west
end. The EA LiDAR DSM (2 m grid, m OD; the quay at 6.0, the dock edge at 3.8) gives the heights: the parapets at 22-23 with a low roof
rising to 24 over the range's middle, and the campanile over the range's north side at x -8..-4, y 13..16.5, its top at 36.1 (the
DSM top). The list entry gives the rest: stock brick on a T plan, four storeys, a stone cornice and blocking course, semicircular
arches forming an arcade on the ground floor, and a campanile with a three-light arched opening and a round window (here the round
window is the clock face). The bell turret it also names is not placed: the DSM shows nothing that locates it. The storey heights,
the window pitch, the arches' span and the colours are stylised. No lettering.

Lane rule: everything stands inside the two ways; the cornice stands 0.25 m out over 21 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bankside import grow, loft, plinth, run, section, window   # noqa: E402
from city_landmarks import arcade, box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "ivory-house"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"ih-brick": "dcb877", "ih-stone": "e4dac6", "ih-iron": "3d3a3c", "ih-slate": "897f80", "ih-clock": "efe9dc"}
BRICK, STONE, IRON, SLATE, CLOCK = FINISH
ARC_TOP, EAVES = 10.9, 21.0          # the arcade's head and the cornice (m OD)
FLOORS = [(11.8, 13.9), (15.3, 17.4), (18.7, 20.4)]   # the three storeys' windows over the arcade
# the building behind the arcade: the outline with its south side moved 2 m north and its west end 4 m east
INNER = [(-14.55, -36.25), (-1.353, -35.465), (-2.299, -18.133), (41.451, -15.734), (40.529, .858), (-3.282, -1.538),
         (-5.8, 42.5), (-18.66, 41.85)]
TOWER = (-8.0, -4.6, 12.9, 16.5)     # the campanile, x0, x1, y0, y1


def along(a, b, d=0.0):
    """A frame on the wall from a to b (an outline edge, anticlockwise): to(s, z, n) with s along it from a and n out, moved d out."""
    L = math.dist(a, b)
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    nx, ny = t[1], -t[0]
    return L, lambda s, z, n: (a[0] + t[0] * s + nx * (n + d), a[1] + t[1] * s + ny * (n + d), z)


def arcade_side(m, a, b, g0):
    """The arcade along an outer edge: a brick wall of round arches on narrow piers, its face 0.55 m inside the edge, and a cast-iron
    column standing before each pier."""
    L, to = along(a, b, -.55)
    n = max(2, round(L / 4.1))
    pitch = L / n
    arches = [(k * pitch + .35, (k + 1) * pitch - .35, ARC_TOP - 1.0 - (pitch - .7) / 2, ARC_TOP - 1.0) for k in range(n)]
    section(m, arcade(0.0, L, g0, ARC_TOP + .1, arches, 4), -.45, 0.0, to, BRICK)
    for k in range(1, n):
        x, y, _ = to(k * pitch, 0, .27)
        lathe(m, x, y, [(g0 + .02, .26), (6.4, .26), (6.45, .19), (ARC_TOP - 1.9, .16), (ARC_TOP - 1.85, .24), (ARC_TOP + .05, .24)],
              IRON, sides=8)


def windows(m, ring, floors):
    """Windows along every wall at a 4 m pitch, one over another on each floor (sill, head)."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        if L < 4:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ang = math.atan2(-d[0], d[1])
        n = int(L / 4.0)
        for j in range(n):
            o = (a[0] + d[0] * L * (j + .5) / n, a[1] + d[1] * L * (j + .5) / n)
            for z0, z1 in floors:
                window(m, o, ang, 1.4, z0, z1, "square", STONE, fw=.16, proud=.08, depth=.12, sill=False)


def campanile(m):
    x0, x1, y0, y1 = TOWER
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box(m, x0, x1, y0, y1, EAVES - .5, 31.0, BRICK)
    for d in (-1, 1):                                                                      # stone quoins
        for e in (-1, 1):
            box(m, cx + d * 1.7 - .25, cx + d * 1.7 + .25, cy + e * 1.8 - .25, cy + e * 1.8 + .25, EAVES + .7, 30.97, STONE)
    box(m, x0 - .2, x1 + .2, y0 - .2, y1 + .2, 30.95, 31.35, STONE)                      # the belfry's string course
    box(m, x0 + .1, x1 - .1, y0 + .1, y1 - .1, 31.3, 34.4, BRICK)
    box(m, x0 - .3, x1 + .3, y0 - .3, y1 + .3, 34.35, 34.8, STONE)                       # the cornice
    loft(m, [[(x0 - .1, y0 - .1, 34.78), (x1 + .1, y0 - .1, 34.78), (x1 + .1, y1 + .1, 34.78), (x0 - .1, y1 + .1, 34.78)],
             [(cx - .08, cy - .08, 35.75), (cx + .08, cy - .08, 35.75), (cx + .08, cy + .08, 35.75), (cx - .08, cy + .08, 35.75)]],
         SLATE)
    m.beam((cx, cy, 35.7), (cx, cy, 36.2), .04, IRON, 4)
    for ang, o in ((0.0, (x1, cy)), (math.pi, (x0, cy)), (math.pi / 2, (cx, y1)), (-math.pi / 2, (cx, y0))):
        c, s = math.cos(ang), math.sin(ang)
        window(m, (o[0] - .1 * c, o[1] - .1 * s), ang, 2.1, 31.8, 33.9, "round", STONE, fw=.14, proud=.08, depth=.15, lights=3, n=3, sill=False)
        m.beam((o[0] - .02 * c, o[1] - .02 * s, 28.6), (o[0] + .1 * c, o[1] + .1 * s, 28.6), .8, CLOCK, 12)       # the clock face
        m.beam((o[0] + .09 * c, o[1] + .09 * s, 28.6), (o[0] + .13 * c, o[1] + .13 * s, 29.25), .05, IRON, 4)  # its hands
        m.beam((o[0] + .09 * c, o[1] + .09 * s, 28.6), (o[0] + .13 * c - .45 * s, o[1] + .13 * s + .45 * c, 28.6), .05, IRON, 4)


def build(p):
    m = KitMesh()
    g0 = p["ground_min"] - .3
    ring = [tuple(q) for q in p["outline"]]
    plinth(m, grow(INNER, -.03), g0, ARC_TOP + .2, BRICK)                               # the ground floor behind the arcade
    plinth(m, ring, ARC_TOP, EAVES, BRICK)                                               # the storeys over it
    plinth(m, grow(INNER, .03), g0 + .05, p["ground"] + .4, STONE)                     # a stone plinth course
    plinth(m, grow(ring, .25), EAVES - .2, EAVES + .4, STONE)                           # the cornice
    plinth(m, grow(ring, .05), EAVES + .38, EAVES + 1.1, BRICK)                          # the blocking course
    loft(m, [[(x, y, EAVES + 1.0) for x, y in grow(ring, -.3)], [(x, y, 23.9) for x, y in grow(ring, -3.4)]], SLATE)
    for a, b in ((ring[7], ring[0]), (ring[6], ring[7])):                                # the arcade: the south side and west end
        arcade_side(m, a, b, g0)
    windows(m, ring, FLOORS)
    windows(m, INNER, [(6.6, 9.4)])                                                      # the ground floor's, behind the arcade too
    campanile(m)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
