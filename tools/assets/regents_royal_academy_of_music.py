"""The Royal Academy of Music, Marylebone Road (Sir Ernest George and Alfred B Yeates, 1910-11; OSM ways 1185513871 and 1185513872,
the main building, and 684622787, the Duke's Hall wing). Historic England list entry 1239816, grade II.

python tools/assets/build_assets.py regents_royal_academy_of_music

Survey (lm163_regents_survey.json "royal-academy-of-music", run with --route regents-park-outer-circle). The model is built in the
axis frame of the centre block's front (u east along Marylebone Road, v north, the front facing -v), from the outline's edge 1 -> 2,
and turned back. In that frame the OSM outline is three parts: the west wing (u -28.5 to -16, its front at v -15.3 to -15.8), the
centre block (u -16 to 8.6, its front 3.5 m back at v -12.2, its back at v 4.7) and the east wing over the Duke's Hall (u 8.7 to 23.8,
its front slanting from v -15.4 to -14.1, running back to v 24). EA LiDAR DSM and DTM on a 2 m grid in that frame (m OD):
- the ground: 27.3-27.6 along Marylebone Road, the basement area in front of the centre block at 25.3-26.8 (ground_min 25.57);
- the centre block: its parapets at 49-51.8, a steep hipped slate roof rising to a flat top at 54.3 over u -12 to 4 and v -8 to -2,
  and its tall stacks at 55.4-56.5 (the DSM top, 56.56);
- the wings: their fronts at 39.5-41.6 and their roofs at 43.9-44.4.
The composition follows the list entry (read through the British Listed Buildings mirror): a scaled-up free English baroque house of
red brick with generous stone dressings, a channelled stone ground floor; the centre block of five storeys, six windows wide with a
stone-faced two-window centrepiece between giant Ionic pilasters, its ground floor a porch with a semicircular keystoned arch, a deep
entablature and a segmental pediment holding an oeil-de-boeuf and flanked by two large reclining figures; dormers in a steeply hipped
roof, tall stone-banded stacks; attic windows segmental-headed in the centrepiece and oeils-de-boeuf beside it; the wings of three bays,
a podium ground floor under a double-height upper storey; vases on the parapets; rusticated quoins. The figures are stylised after the
art bible's statuary rule; storey heights, window sizes, the dormers and the vases are stylised. No lettering.

Lane rule: every part stands inside the outline; below 2.3 m nothing stands proud of it but the stone facing (6 cm) and window
frames (18 cm), on Marylebone Road's pavement side, far from any carriageway.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _regents163 import (GLASS, S, box, column, disc, door, feat, figure, front_angle, grow, lathe, loft, normal, plinth, rect,   # noqa: E402,F401
                         run, solid, spots, to_uv, turn, window)
from _borough_kit import gable_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-academy-of-music"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"ram-brick": "b9603f", "ram-stone": "ddd0b8", "ram-shade": "c4b69c", "ram-slate": "897f80", "ram-figure": "d2c5ab"}
BRICK, STONE, SHADE, SLATE, FIG = FINISH
F0 = 27.5                                # the pavement along the front
U0, U1, FRONT, BACK = -16.2, 8.75, -12.16, 4.66   # the centre block (u into the wings' returns)
CP = -3.7                                # the centrepiece's axis
TOP_C, TOP_W = 49.9, 41.6                # the centre block's and the wings' parapet tops


def on(p0, p1, t, d):
    """The point t of the way along the wall p0 -> p1, moved d out from its face."""
    ang = normal(p0, p1)
    return (p0[0] + t * (p1[0] - p0[0]) + d * math.cos(ang), p0[1] + t * (p1[1] - p0[1]) + d * math.sin(ang))


def vase(m, x, y, z):
    lathe(m, x, y, [(z - .02, .2), (z + .12, .2), (z + .18, .1), (z + .35, .26), (z + .6, .22), (z + .72, .1), (z + .82, .14),
                    (z + .9, .02)], STONE, sides=6)


def wing(m, ring, fr, side, G):
    """A wing: brick walls to the parapet, a stone podium and cornice, a slate roof behind; three bays on its front fr = (p0, p1) and
    a row of windows on side (p0, p1) or None."""
    plinth(m, ring, G - .3, TOP_W, BRICK)
    prism_band(m, ring, .12, G - .32, 32.2, STONE)                 # the channelled stone podium
    prism_band(m, ring, .4, 40.1, 40.8, SHADE)                     # the cornice
    prism_band(m, ring, .2, 32.15, 32.55, SHADE)                   # the podium's string course
    loft(m, [[(x, y, 41.3) for x, y in grow(ring, -.6)], [(x, y, 43.9) for x, y in grow(ring, -3.0)]], SLATE)
    p0, p1 = fr
    ang = normal(p0, p1)
    for t in (1 / 6, .5, 5 / 6):
        window(m, on(p0, p1, t, .12), ang, 1.7, 28.4, 31.4, "round", STONE, fw=.2, proud=.14, depth=.14)
        window(m, on(p0, p1, t, 0), ang, 2.0, 33.4, 38.6, "square", STONE, fw=.22, proud=.14, depth=.16, lights=2)
        hood(m, on(p0, p1, t, 0), ang, 2.0, 38.95)
    for t in (0, 1 / 3, 2 / 3, 1):                                  # quoins and the vases over the piers
        x, y = on(p0, p1, t, 0)
        if t in (0, 1):
            feat(m, (x, y), ang, rect(-.1, .45, 32.6, 40.1) if t == 0 else rect(-.45, .1, 32.6, 40.1), -.05, .1, STONE)
        vx, vy = on(p0, p1, min(max(t, .04), .96), -.3)
        vase(m, vx, vy, TOP_W)
    if side:
        p0, p1 = side
        ts = [k / 6 for k in range(1, 6)] if math.dist(p0, p1) > 30 else [.2, .4, .6, .8]
        for t in ts:
            window(m, on(p0, p1, t, 0), normal(p0, p1), 1.7, 33.6, 38.4, "round", STONE, fw=.2, proud=.12, depth=.14)


def prism_band(m, ring, d, z0, z1, color):
    """A band round a wing's whole ring, grown d out from its walls."""
    plinth(m, grow(ring, d), z0, z1, color)


def hood(m, o, ang, w, z):
    """A pedimented window head: a cornice slab and a low triangular pediment over it."""
    feat(m, o, ang, rect(-w / 2 - .35, w / 2 + .35, z, z + .2), -.05, .3, STONE)
    feat(m, o, ang, [(-w / 2 - .3, z + .19), (w / 2 + .3, z + .19), (0, z + .75)], -.05, .24, STONE)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    th = front_angle(p["outline"], 1)
    ring = to_uv(p["outline"], th)
    west = [ring[11], ring[0], ring[1], ring[8], ring[9], ring[10]]
    east = [ring[2], ring[3], ring[4], ring[5], ring[6], ring[7]]
    wing(m, west, (ring[11], ring[0]), (ring[10], ring[11]), G)
    wing(m, east, (ring[3], ring[4]), (ring[4], ring[5]), G)
    # the centre block: brick walls, a stone ground floor, string courses, the cornice and a steep hipped slate roof
    box(m, U0, U1, FRONT, BACK, G - .3, TOP_C, BRICK)
    f0, f1 = (U0, FRONT), (U1, FRONT)
    box(m, -15.9, 8.45, FRONT - .06, FRONT + .05, G - .32, 32.2, STONE)
    box(m, U0 - .2, U1 + .2, FRONT - .2, BACK + .2, 32.15, 32.55, SHADE)
    box(m, U0 - .45, U1 + .45, FRONT - .45, BACK + .45, 48.3, 49.0, SHADE)
    for u in (-15.7, 8.3):                                          # rusticated quoins
        box(m, u - .4, u + .4, FRONT - .1, FRONT + .05, 32.6, 48.3, STONE)
    loft(m, [[(-15.6, -11.55, 49.5), (8.15, -11.55, 49.5), (8.15, 4.05, 49.5), (-15.6, 4.05, 49.5)],
             [(-12.2, -6.9, 54.3), (4.8, -6.9, 54.3), (4.8, -1.3, 54.3), (-12.2, -1.3, 54.3)]], SLATE)
    for u in (-8.3, -2.1):                                           # the stone-banded stacks
        for v in (-8.0, 1.6):
            box(m, u - .55, u + .55, v - .9, v + .9, 50.5, 56.0, BRICK)
            box(m, u - .65, u + .65, v - 1.0, v + 1.0, 53.2, 53.6, STONE)
            box(m, u - .7, u + .7, v - 1.05, v + 1.05, 55.95, 56.45, STONE)
    for u in (-13.6, -10.2, 2.8, 6.2):                               # dormers on the front slope
        box(m, u - .85, u + .85, -10.6, -7.4, 50.0, 52.4, STONE)
        window(m, (u, -10.6), S, 1.0, 50.6, 51.9, "round", STONE, fw=.12, proud=.1, depth=.1, sill=False)
        gable_y(m, -10.75, -7.4, u - .85, u + .85, 52.35, 53.2, SLATE, ov=.15)
    # the flanks of the front: two windows each side of the centrepiece on every floor
    for u in (-13.6, -10.2, 2.8, 6.2):
        o = (u, FRONT)
        window(m, (u, FRONT - .06), S, 1.5, 28.3, 31.3, "round", STONE, fw=.2, proud=.14, depth=.14)
        window(m, o, S, 1.5, 33.1, 35.8, "square", STONE, fw=.2, proud=.12, depth=.14)
        hood(m, o, S, 1.5, 36.1)
        window(m, o, S, 1.5, 37.2, 39.6, "square", STONE, fw=.18, proud=.12, depth=.14)
        window(m, o, S, 1.4, 40.6, 42.8, "square", STONE, fw=.18, proud=.12, depth=.14)
        disc(m, o, S, 45.6, .75, -.05, .14, STONE, sides=12)
        disc(m, o, S, 45.6, .5, -.03, .17, GLASS, sides=12, sheen=True)
    # the centrepiece: stone-faced between giant Ionic pilasters, the porch arch, the entablature and the segmental pediment
    c0, c1 = CP - 4.3, CP + 4.3
    box(m, c0, c1, FRONT - .35, FRONT + .08, G - .35, 48.35, STONE)
    cf = FRONT - .35
    door(m, (CP, cf), S, 3.4, F0, 32.4, "round", SHADE)
    feat(m, (CP, cf), S, [(-.45, 31.9), (.45, 31.9), (.3, 33.0), (-.3, 33.0)], -.05, .3, SHADE)        # the keystone
    for u in (CP - 2.0, CP + 2.0):
        window(m, (u, cf), S, 1.5, 33.3, 36.0, "square", SHADE, fw=.2, proud=.12, depth=.14)
        hood(m, (u, cf), S, 1.5, 36.3)
        window(m, (u, cf), S, 1.5, 37.3, 39.8, "square", SHADE, fw=.18, proud=.12, depth=.14)
        window(m, (u, cf), S, 1.4, 40.6, 42.9, "square", SHADE, fw=.18, proud=.12, depth=.14)
        window(m, (u, cf), S, 1.4, 44.3, 46.4, "round", SHADE, fw=.18, proud=.12, depth=.14)
    for u in (c0 + .55, c1 - .55):                                   # the giant pilasters and their Ionic capitals
        box(m, u - .5, u + .5, cf - .4, cf + .05, 32.6, 46.5, STONE)
        box(m, u - .7, u + .7, cf - .55, cf + .05, 46.45, 47.0, SHADE)
    box(m, c0 - .2, c1 + .2, cf - .3, cf + .05, 46.98, 48.37, STONE)   # the deep frieze
    box(m, c0 - .5, c1 + .5, cf - .55, cf + .05, 48.28, 49.04, SHADE)   # the cornice breaking forward over it
    R, top = 4.85, 52.3                                              # the segmental pediment over the cornice
    zc = top - R
    arc = [(R * math.sin(a), zc + R * math.cos(a)) for a in [k * .2 - .9 for k in range(10)]]
    tymp = [(-4.6, 48.95), (4.6, 48.95)] + [(x, z) for x, z in reversed(arc) if abs(x) < 4.6]
    feat(m, (CP, cf), S, [(x, z) for x, z in tymp], -.6, .25, STONE)
    band = [(x * 1.07, z + .35) for x, z in arc]
    low = [(x, z - .06) for x, z in arc]
    feat(m, (CP, cf), S, [(-4.95, 48.9), (-4.55, 48.9)] + low +
         [(4.55, 48.9), (4.95, 48.9)] + list(reversed(band)), -.3, .65, SHADE)
    disc(m, (CP, cf), S, 50.3, .85, .15, .4, SHADE, sides=12)        # the oeil-de-boeuf
    disc(m, (CP, cf), S, 50.3, .6, .17, .43, GLASS, sides=12, sheen=True)
    figure(m, c0 - 2.7, FRONT + .5, TOP_C - .02, 2.6, FIG, facing=1)   # the reclining figures, leaning in to the pediment
    figure(m, c1 + 2.7, FRONT + .5, TOP_C - .02, 2.6, FIG, facing=-1)
    for u in (U0 + .5, U1 - .5):
        vase(m, u, FRONT + .4, TOP_C)
    turn(m, th)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
