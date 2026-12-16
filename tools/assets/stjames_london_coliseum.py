"""The London Coliseum, St Martin's Lane (Frank Matcham, 1902-04; Historic England 1236022, grade II*; OSM way 107035569).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/stjames_london_coliseum.py

Matcham's Edwardian baroque theatre in pale stone and terracotta. Its signature is the corner tower at the south end of the St
Martin's Lane front: a square stage rising over the front's cornice, then a drum of columns under an entablature, a smaller
stage over that, and on top the globe that was lit up at night. The front either side is five storeys of arched and square
windows between string courses under a cornice and balustrade, three arched entrances on the ground floor; behind it rise the
auditorium's roof with its low dome and the stage's fly tower. No lettering: the name on the front is left off.

Built in the theatre's axis frame (u 4.2 degrees north of east, so the St Martin's Lane front faces -u; z metres OD), then turned
into the survey frame. Heights from the EA 1 m LiDAR: the pavement 16.1-16.6 m OD; the front's cornice about 31; the auditorium
roof 39.5-41, its dome to 43; the fly tower 41-43; the tower's drum 41-43, its upper stage to 46 and the globe's top 49.6. The
front stands 30 cm inside the OSM outline; the tower stands 10 cm proud of it, still inside the outline. Bay counts, the tower's
stages and the globe's size are stylised, after look-only Wikimedia Commons photographs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stjames_kit import (box, column, door, feat, lathe, prism, rect, run, spots, to_uv, turn,   # noqa: E402
                          window, windows)
from city_landmarks import slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "london-coliseum"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"lc-stone": "e2d8c4", "lc-trim": "ece3d0", "lc-shade": "cbbfa8", "lc-roof": "8a7f81", "lc-globe": "f1ead6",
          "lc-gilt": "d9a52a"}
STONE, TRIM, SHADE, ROOF, GLOBE, GILT = FINISH
TH = math.radians(4.2)
Z0 = 16.35
WU = -39.8                                   # the St Martin's Lane front
TU, TV, TQ = -37.3, -21.0, 2.7               # the tower's centre and half-width
W = math.pi


def front(m, v0, v1):
    """One stretch of the St Martin's Lane front, from v0 down to v1 (v0 > v1, so the panes face west)."""
    p0, p1 = (WU, v0), (WU, v1)
    windows(m, p0, p1, 2.9, [(20.6, 23.4, 1.4)], TRIM, margin=1.2, kind="round", fw=.15)
    windows(m, p0, p1, 2.9, [(24.4, 26.2, 1.3), (27.4, 29.0, 1.2)], TRIM, margin=1.2, fw=.15)
    L, o = v0 - v1, (WU, (v0 + v1) / 2)
    for z0, z1, d, k in ((19.6, 20.0, .14, 1), (23.9, 24.2, .12, 2), (26.8, 27.1, .12, 3), (30.3, 30.65, .2, 4),
                         (30.62, 31.05, .42, 5)):
        feat(m, o, W, rect(-L / 2 + .01 * k, L / 2 - .01 * k, z0, z1), -.3 - .01 * k, d, TRIM)
    # the balustrade on the cornice
    box(m, WU + .03, WU + .5, v1 + .1, v0 - .1, 31.18, 31.4, TRIM)
    for _, v in spots(p0, p1, .34, .3):
        box(m, WU + .12, WU + .3, v - .07, v + .07, 31.38, 32.1, TRIM)
    box(m, WU + .03, WU + .5, v1 + .1, v0 - .1, 32.08, 32.3, TRIM)


def build(p):
    m = KitMesh()
    ring = [(WU if u < -40 else u, v) for u, v in to_uv(p["outline"], TH)]
    prism(m, ring, p["ground_min"] - .3, 30.5, STONE)
    # the auditorium and its dome, the fly tower, a lead roof
    box(m, -19.0, 24.0, -13.0, 21.0, 30.45, 39.5, SHADE)
    box(m, -18.8, 23.8, -12.8, 20.8, 39.48, 39.9, ROOF)
    lathe(m, -12.0, -4.5, [(39.85, 5.2), (40.9, 5.0), (41.9, 4.2), (42.7, 2.8), (43.2, 1.0)], ROOF, 12)
    box(m, 4.0, 13.0, 2.0, 16.0, 39.85, 42.6, SHADE)
    # the front range
    box(m, WU + .02, -31.0, -29.8, -2.9, 30.45, 31.2, STONE)
    # the front either side of the tower, and its entrances
    front(m, -3.3, TV + TQ + .1)
    front(m, TV - TQ - .1, -29.6)
    for v in (-14.6, -10.6, -6.6):
        door(m, (WU, v), W, 2.4, Z0 + .1, 19.0, "round", TRIM)
    # the tower: the square stage, with pilasters at its corners and its windows, to a cornice over the front's
    u0, u1, v0, v1 = TU - TQ, TU + TQ, TV - TQ, TV + TQ
    box(m, u0, u1, v0, v1, Z0 - .04, 34.9, STONE)
    for a in (-1, 1):
        for b in (-1, 1):
            cu, cv = TU + a * (TQ - .15), TV + b * (TQ - .15)          # 10 cm proud of the tower's faces
            box(m, cu - .25, cu + .25, cv - .25, cv + .25, Z0 + .6, 34.6, TRIM)
    window(m, (u0, TV), W, 1.5, 20.4, 23.4, "round", TRIM, fw=.15)
    window(m, (u0, TV), W, 1.3, 25.0, 28.6, "round", TRIM, fw=.15)
    window(m, (u0, TV), W, 1.1, 30.4, 32.8, "square", TRIM, fw=.15)
    door(m, (u0, TV), W, 2.0, Z0 + .1, 19.2, "round", TRIM)
    box(m, u0 - .02, u1 + .02, v0 - .02, v1 + .02, 34.6, 35.0, TRIM)
    box(m, u0 + .02, u1 - .02, v0 + .02, v1 - .02, 34.95, 35.5, SHADE)
    lathe(m, TU, TV, [(35.45, 2.55), (37.0, 2.45), (37.0, 2.7), (37.5, 2.7)], STONE, 8)
    # the drum of columns, its core, the entablature
    lathe(m, TU, TV, [(37.45, 1.55), (42.0, 1.55)], SHADE, 12)
    for i in range(10):
        a = i * math.tau / 10 + math.pi / 10
        column(m, TU + 2.15 * math.cos(a), TV + 2.15 * math.sin(a), 37.48, 41.7, .2, TRIM, ionic=False, sides=8)
    lathe(m, TU, TV, [(41.68, 2.55), (42.3, 2.55), (42.3, 2.8), (42.65, 2.8)], TRIM, 12)
    # the upper stage, the globe's pedestal and the globe
    lathe(m, TU, TV, [(42.6, 2.0), (44.6, 1.85), (44.6, 2.15), (45.0, 2.15), (45.0, 1.4), (45.6, 1.1)], STONE, 12)
    lathe(m, TU, TV, [(45.55, .8), (45.95, .95)], GILT, 12, True)
    lathe(m, TU, TV, [(45.85, .5)] + [(47.65 - 1.9 * math.cos(t * math.pi / 8), 1.9 * math.sin(t * math.pi / 8))
                                       for t in range(1, 8)] + [(49.55, .2)], GLOBE, 12)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
