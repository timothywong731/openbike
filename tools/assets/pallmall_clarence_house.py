"""Clarence House, Stable Yard (John Nash, 1825-27, later raised and altered; Historic England 1236580, grade I; OSM way 54478457).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_clarence_house.py

Nash's stucco town mansion built on to the west end of St James's Palace: four storeys over a basement under slate roofs, the ground
floor rusticated with round-headed windows, plain sashes in architraves above, string courses between the storeys and a cornice
under the top floor, a balustraded parapet and red-brick chimney stacks, with rusticated strips at the corners. The front to
Stable Yard (west) is nine windows wide with the entrance porch, here a single storey of paired Doric columns carrying a balustrade;
the garden front towards St James's Park and The Mall is seven windows wide round a central canted bay (the list entry). The
porch stands where the list entry puts it, on the Stable Yard front, which looks down Stable Yard Road to The Mall.

Built in the house's axis frame (u along the garden front, 33.6 degrees north of east; v across it, +v towards the palace; z metres
OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 7.2-7.4 m OD; the parapet 24-25; the roof and
the chimneys to 26.6. The porch and the canted bay stand inside the OSM outline: the walls behind them stand 2-3 m inside it. The
north side's light well and the cut-out where the house meets the palace follow the OSM way. Window sizes, the porch's
proportions and the chimneys' places are stylised, after the look-only Wikimedia Commons photograph "Clarence house.jpg". No
lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import (at, balustrade, band, box, cornice, door, edges, normal, order, pilasters, plinth, rect, run,  # noqa: E402
                           spots, to_uv, turn, window, windows)
from urban import KitMesh   # noqa: E402

NAME = "clarence-house"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"ch-stucco": "ece2d2", "ch-trim": "f4ecdf", "ch-shade": "dacdb6", "ch-roof": "897f80", "ch-brick": "b3684a",
          "ch-pot": "a65a3e"}
STUCCO, TRIM, SHADE, ROOF, BRICK, POT = FINISH
TH = math.radians(33.6)
Z0 = 7.3
TOP = 23.6
U0, V0 = -11.2, -11.6           # the Stable Yard and garden walls, inside the outline (the porch and the bay stand in front)
BODY = [(U0, V0), (16.0, V0), (16.0, 9.0), (8.9, 9.0), (8.9, 1.3), (-0.8, 1.3), (-0.8, 5.5), (5.7, 5.5), (5.7, 16.0), (U0, 16.0)]
RUST = .06
BAY = [(-1.0, V0 + .1), (0.4, -13.3), (4.4, -13.3), (5.8, V0 + .1), (5.8, V0 + 1.0), (-1.0, V0 + 1.0)]
ROWS = [(8.3, 10.9, 1.4), (12.6, 15.2, 1.4), (16.7, 18.9, 1.3), (20.6, 22.4, 1.2)]


def grown(r, d):
    """The orthogonal ring r grown by d (each vertex moved out along both its walls' normals)."""
    out = []
    for i, p in enumerate(r):
        a0, a1 = normal(r[i - 1], p), normal(p, r[(i + 1) % len(r)])
        nx, ny = math.cos(a0) + math.cos(a1), math.sin(a0) + math.sin(a1)
        out.append((p[0] + d * round(nx), p[1] + d * round(ny)))
    return out


def courses(m, r, k):
    """The string courses and the cornice under the top floor round the ring r (k steps their heights a centimetre)."""
    for i, (p0, p1) in enumerate(edges(r)):
        j = (i + k) % 2
        band(m, p0, p1, 11.55 + .01 * j, 11.85 + .01 * j, -.1, .16 + .01 * j, TRIM, .14 + .01 * j)
        band(m, p0, p1, 15.8 + .01 * j, 16.05 + .01 * j, -.1, .1 + .01 * j, TRIM, .08 + .01 * j)
    cornice(m, r, 20.0 + .01 * k, TRIM, SHADE, k, deep=.32)
    cornice(m, r, TOP + .01 * k, TRIM, SHADE, k + 2, deep=.38)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .12, SHADE)
    plinth(m, BODY, Z0 - .05, TOP, STUCCO)
    plinth(m, grown(BODY, RUST), Z0 - .03, 11.6, SHADE)                       # the rusticated ground floor
    courses(m, BODY, 0)
    for i, (p0, p1) in enumerate(edges(BODY)):
        balustrade(m, p0, p1, TOP + .02, TRIM, i % 2, pitch=.55, h=.95)
    plinth(m, grown(BODY, -1.0), TOP - .3, 25.4, ROOF)
    # the corner strips, on the street corners
    for p0, p1 in edges(BODY)[:2] + edges(BODY)[-1:]:
        pilasters(m, p0, p1, 2, 11.82, TOP - .76, .9, .075, SHADE, margin=.52, n0=-.04)
    # the chimney stacks, red brick with their pots
    for u, v, a, b in ((-7.5, -8.4, 1.2, .5), (3.0, -8.4, 1.2, .5), (12.5, 6.4, .5, 1.2), (-7.5, 12.6, 1.2, .5), (1.6, 12.6, 1.2, .5)):
        box(m, u - a, u + a, v - b, v + b, 25.0, 26.1, BRICK)
        box(m, u - a - .08, u + a + .08, v - b - .08, v + b + .08, 26.1, 26.25, BRICK)
        for k in range(3 if a > b else 1):
            x, y = (u - .7 + .7 * k, v) if a > b else (u, v)
            box(m, x - .14, x + .14, y - .14, y + .14, 26.24, 26.55, POT)
    # windows: round-headed on the rusticated ground floor, square above
    def tiers(p0, p1, pitch, skip=(), margin=1.6):
        """Square windows on the upper floors, round-headed ones on the rusticated ground floor (skip: ground-floor places left)."""
        windows(m, p0, p1, pitch, ROWS[1:], TRIM, margin=margin)
        ang = normal(p0, p1)
        for i, o in enumerate(spots(p0, p1, pitch, margin)):
            if i not in skip:
                window(m, at(o, ang, 0, RUST), ang, ROWS[0][2], ROWS[0][0], ROWS[0][1], "round", TRIM, fw=.15, proud=.1, depth=.2)
    e = edges(BODY)
    tiers((U0, V0), (-1.0, V0), 3.5, margin=1.5)                              # the garden front, either side of the bay
    tiers((5.8, V0), (16.0, V0), 3.5, margin=1.5)
    tiers((U0, 16.0), (U0, V0), 3.05, skip=(4,))                              # the Stable Yard front (the door behind the porch)
    for p0, p1 in e[1:3] + e[-2:-1]:
        tiers(p0, p1, 3.4)
    # the canted bay, its windows, its cornice and balustrade
    plinth(m, BAY, Z0 - .04, TOP - .02, STUCCO)
    plinth(m, [(BAY[0][0] - .12, BAY[0][1]), (BAY[1][0] - .05, BAY[1][1] - RUST), (BAY[2][0] + .05, BAY[2][1] - RUST),
               (BAY[3][0] + .12, BAY[3][1]), (BAY[4][0], BAY[4][1] - .1), (BAY[5][0], BAY[5][1] - .1)], Z0 - .02, 11.58, SHADE)
    for k, (p0, p1) in enumerate(edges(BAY)[:3]):
        o, ang = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), normal(p0, p1)
        for z0, z1, w in ROWS[1:]:
            window(m, o, ang, w, z0, z1, "square", TRIM, fw=.14, proud=.1, depth=.12)
        window(m, at(o, ang, 0, RUST), ang, ROWS[0][2], ROWS[0][0], ROWS[0][1], "round", TRIM, fw=.15, proud=.1, depth=.2)
        band(m, p0, p1, 11.53, 11.88, -.1, .17, TRIM, -.05)
        band(m, p0, p1, 19.18, 19.53, -.1, .3, TRIM, -.05)
        band(m, p0, p1, TOP - .45, TOP + .085, -.1, .4, SHADE, -.05)
        balustrade(m, p0, p1, TOP + .075, TRIM, 4 + k % 2, pitch=.55, h=.95)
    # the entrance porch on the Stable Yard front: paired Doric columns, an entablature and a balustrade
    vc = 2.2
    for dv in (-3.3, -2.5, 2.5, 3.3):
        order(m, -13.25, vc + dv, Z0 + .16, 10.9, .26, TRIM, "doric")
    box(m, U0 - .12, -13.95, vc - 3.9, vc + 3.9, Z0 - .02, Z0 + .18, SHADE)       # its floor
    box(m, -13.75, U0 - .05, vc - 3.85, vc + 3.85, 10.88, 11.75, TRIM)
    box(m, -13.85, U0 - .08, vc - 3.95, vc + 3.95, 11.73, 11.98, SHADE)
    for k, (p0, p1) in enumerate((((-13.8, vc - 3.9), (U0, vc - 3.9)), ((U0, vc + 3.9), (-13.8, vc + 3.9)),
                                  ((-13.8, vc + 3.9), (-13.8, vc - 3.9)))):
        balustrade(m, p0, p1, 11.97, TRIM, 5 + k, pitch=.5, h=.85)
    door(m, (U0 - RUST, vc), math.pi, 1.9, Z0 + .2, 10.6, "square", TRIM)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
