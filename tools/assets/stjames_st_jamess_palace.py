"""St James's Palace, Pall Mall and Cleveland Row (Henry VIII, 1531-36, with later ranges; Historic England 1264851, grade I as
listed, OSM tags it II; OSM way 545040).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/stjames_st_jamess_palace.py

The red-brick Tudor palace at the foot of St James's Street. What a Londoner knows it by is the gatehouse facing up the street: a
tall brick gate tower with four crenellated octagonal turrets at its corners, the Tudor-arched gateway, a two-tier stone oriel over
it, and the big blue and gilt clock in a stepped gable between the front turrets. Behind it, the lower brick ranges round Colour
Court, Ambassador's Court and Friary Court: two and three storeys of sash and mullioned windows under parapets, battlemented on the
Tudor ranges either side of the gatehouse and along Marlborough Road.

Built in the palace's axis frame (u along the Cleveland Row front, 34 degrees north of east; v across it, +v facing the street;
z metres OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 6.8-8.0 m OD; the ranges 16-21 (one
pitched range west of Colour Court, eaves 15.6, ridge 19); the chapel range's ridge 24; the gatehouse 24-25 with its turrets'
battlements at 27.5-28.5. The courts are left open at the paving. The OSM way also takes in a stretch of open ground beside Clarence
House (south-west), drawn as paving. Bay spacing, window sizes and the gatehouse's proportions are stylised, after look-only
Wikimedia Commons photographs. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stjames_kit import (box, disc, door, feat, gable_x, gable_y, lathe, merlons, obox, plinth, prism, rect, ring_merlons,   # noqa: E402
                          run, to_uv, turn, window, windows)
from urban import KitMesh   # noqa: E402

NAME = "st-jamess-palace"
INSCRIPTIONS = {}
# The DSM's single 32.1 m return over the gatehouse is its flagpole; the model's top is the pole's.
TOPS = {}
FINISH = {"sj-brick": "b65a3c", "sj-turret": "a9533a", "sj-stone": "d9ccb1", "sj-pave": "c8b9a0", "sj-roof": "8a7f81",
          "sj-dial": "4a5a86", "sj-gilt": "d9a52a", "sj-pole": "e4e0d8"}
BRICK, TURRET, STONE, PAVE, ROOF, DIAL, GILT, POLE = FINISH
TH = math.radians(34.0)
Z0 = 7.45                      # the wall foot: the plinth's top is 7.55
N, S, E, W = math.pi / 2, -math.pi / 2, 0.0, math.pi

# the ranges: (CCW plan ring in u, v; parapet top m OD)
R1 = ([(-79.5, 11.6), (-65.2, 11.1), (-65.2, 25.35), (-19.5, 24.35), (-19.4, 28.25), (-15.2, 27.95), (-15.3, 32.6), (5.9, 32.6),
       (5.9, 39.25), (-74.0, 39.2), (-77.7, 36.75), (-79.9, 33.4)], 20.6)            # Cleveland Row's long range and Stable Yard leg
R2 = ([(5.8, 29.8), (20.5, 29.8), (20.5, 41.2), (5.8, 41.2)], 18.9)                  # west of the gatehouse
R3 = ([(32.6, 29.8), (63.2, 29.8), (63.2, 41.2), (32.6, 41.2)], 18.7)               # east of the gatehouse
R5A = ([(50.4, -11.85), (64.55, -11.85), (64.55, 19.35), (50.4, 19.35)], 20.8)     # Colour Court's east range, on Marlborough Road
R5B = ([(50.4, 19.0), (63.2, 19.0), (63.2, 30.2), (50.4, 30.2)], 20.75)
R6 = ([(9.5, -11.4), (50.6, -11.4), (50.6, 5.6), (9.5, 5.6)], 18.6)                 # south of Colour Court
R9 = ([(-66.0, -9.9), (-35.0, -9.9), (-35.0, 2.6), (-47.3, 3.1), (-48.4, -.3), (-51.6, -.4), (-51.6, 3.6), (-65.9, 3.6)], 19.6)
R9B = ([(-34.8, -9.7), (-24.3, -9.7), (-24.3, 4.0), (-31.4, 4.4), (-31.6, 0.0), (-34.8, .4)], 16.4)
R10 = ([(-1.5, -33.5), (17.0, -33.5), (17.0, -9.3), (-1.5, -9.3)], 18.3)            # west of Friary Court
R11 = ([(-45.75, -31.5), (-35.0, -31.5), (-35.0, -9.5), (-45.75, -9.5)], 16.2)
R12 = ([(-45.75, -41.9), (23.0, -47.55), (23.0, -31.0), (-45.75, -31.0)], 21.2)    # the south range, towards The Mall
R13A = ([(22.8, -47.55), (40.45, -48.95), (40.45, -38.3), (24.2, -37.2), (23.8, -34.9), (22.8, -34.8)], 15.6)
R13B = ([(40.35, -48.95), (58.5, -49.65), (59.05, -39.6), (40.35, -38.35)], 12.8)
R7 = [(2.8, 5.0), (23.8, 5.0), (23.8, 30.2), (4.85, 30.2)]                           # Colour Court's west range, pitched
R8 = (-24.6, 9.8, -8.8, 4.6)                                                         # the chapel range, pitched along u
# the gatehouse: its body, and its four octagonal turrets (centre u, v), circumradius
GATE = (22.0, 31.0, 30.6, 40.55)
TURRETS = [(21.8, 39.0), (31.2, 39.0), (21.8, 31.9), (31.2, 31.9)]
TR = 2.3


def rng(m, ring, top, k, roof=True):
    """A brick range to its parapet: walls from the plinth, a stone coping, and a low lead roof behind the parapet."""
    prism(m, ring, Z0 - .02 * k, top, BRICK)
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    if roof and len(ring) == 4:                      # convex: the inset roof stays inside the walls
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        prism(m, [(cx + .9 * (x - cx), cy + .9 * (y - cy)) for x, y in ring], top - .3, top + .45 + .01 * k, ROOF)


def coping(m, p0, p1, top, k):
    """A stone band at the parapet's foot and a coping on its top, 6 cm proud of the wall p0 -> p1."""
    feat(m, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1]),
         rect(-math.dist(p0, p1) / 2 + .05, math.dist(p0, p1) / 2 - .05, top - 1.3 - .01 * k, top - 1.0 - .01 * k), -.1, .07, STONE)


def turret(m, x, y):
    lathe(m, x, y, [(Z0 - .05, TR + .14), (8.3, TR + .14), (8.3, TR), (26.0, TR), (26.0, TR + .16), (26.9, TR + .16)], TURRET, 8)
    ring_merlons(m, x, y, TR + .16, 26.9, TURRET)
    lathe(m, x, y, [(25.6, TR + .1), (25.95, TR + .1)], STONE, 8)                        # a stone band under the corbel


def gatehouse(m):
    u0, u1, v0, v1 = GATE
    box(m, u0, u1, v0, v1, Z0 - .2, 24.0, BRICK)
    for x, y in TURRETS:
        turret(m, x, y)
    uc = (u0 + u1) / 2
    for v, ang in ((v1, N), (v0, S)):
        p0, p1 = ((u1, v), (u0, v)) if ang == N else ((u0, v), (u1, v))
        merlons(m, p0, p1, 24.0, BRICK, pitch=1.15)
        door(m, (uc, v), ang, 3.4, Z0 + .1, 12.0, "pointed", STONE)
        feat(m, (uc, v), ang, rect(-4.2, 4.2, 12.6, 12.95), -.05, .14, STONE)                         # a string course
    # the front: a two-tier stone oriel over the gate, the stepped gable and the clock
    for z0, z1 in ((13.7, 16.0), (17.3, 19.7)):
        window(m, (uc, v1), N, 2.8, z0, z1, "square", STONE, fw=.2, proud=.22, depth=.12, lights=3)
    window(m, (uc, v0), S, 2.4, 14.2, 16.4, "square", STONE, fw=.2, proud=.12, depth=.12, lights=3)
    for k, (a, z0, z1) in enumerate(((3.0, 23.9, 25.1), (2.2, 25.05, 26.05), (1.4, 26.0, 26.95))):
        box(m, uc - a, uc + a, v1 - .4 - .03 * k, v1 + .07 + .02 * k, z0, z1, BRICK)
        box(m, uc - a - .06, uc + a + .06, v1 - .35 - .03 * k, v1 + .14 + .02 * k, z1 - .02, z1 + .14, STONE)      # the step's coping
    o, cz = (uc, v1), 24.85
    disc(m, o, N, cz, 1.5, -.2, .2, GILT, sheen=True)
    disc(m, o, N, cz, 1.32, .1, .28, DIAL)
    for k in range(12):
        a = k * math.tau / 12
        x, z = 1.08 * math.cos(a), cz + 1.08 * math.sin(a)
        feat(m, o, N, rect(x - .07, x + .07, z - .13, z + .13), .26, .31, GILT, True)
    for k, (a, r) in enumerate(((math.radians(150), .7), (math.radians(30), 1.0))):            # ten past ten
        c, s = math.cos(a), math.sin(a)
        feat(m, o, N, [(-.08 * s, cz + .08 * c), (r * c, cz + r * s), (.08 * s, cz - .08 * c)], .27 + .01 * k, .32 + .015 * k, GILT, True)
    disc(m, o, N, cz, .12, .29, .36, GILT, 8, True)
    # small lights in the front turrets' faces to the street
    ap = TR * math.cos(math.pi / 8)
    for x, y in TURRETS[:2]:
        for z0 in (10.4, 13.9, 17.4, 20.9):
            window(m, (x, y + ap), N, .45, z0, z0 + 1.15, "square", STONE, fw=.12, proud=.05, depth=.08, sill=False)
    # the flagpole on the tower's roof (the DSM's 32.1 m return)
    lathe(m, uc, (v0 + v1) / 2, [(23.9, .09), (32.1, .05)], POLE, 6)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, PAVE)
    for k, (ring, top) in enumerate((R1, R2, R3, R5A, R5B, R6, R9, R9B, R10, R11, R12, R13A, R13B)):
        rng(m, ring, top, k)
    # Colour Court's west range and the chapel range: pitched slate roofs
    prism(m, R7, Z0 - .3, 15.6, BRICK)
    gable_y(m, 5.0, 30.2, 4.9, 23.8, 15.6, 18.9, ROOF, ov=.1)
    u0, u1, v0, v1 = R8
    box(m, u0, u1, v0, v1, Z0 - .32, 19.8, BRICK)
    gable_x(m, u0, u1, v0, v1, 19.8, 24.2, ROOF, ov=.15)
    gatehouse(m)
    # Cleveland Row: three storeys of sashes on the long range, mullioned windows and battlements either side of the gatehouse
    sash = [(8.7, 11.0, 1.2), (12.4, 15.0, 1.3), (16.4, 18.6, 1.2)]
    tudor = [(9.0, 11.2, 1.8), (13.2, 15.4, 1.9), (16.6, 18.6, 1.6)]
    low = [(9.6, 12.4, 1.9), (14.0, 16.8, 1.9)]           # the two-storey Tudor ranges either side of the gatehouse
    windows(m, (5.9, 39.25), (-74.0, 39.2), 4.2, sash, STONE)
    coping(m, (5.9, 39.25), (-74.0, 39.2), R1[1], 0)
    merlons(m, (5.9, 39.25), (-19.0, 39.25), R1[1], BRICK)
    windows(m, (-79.9, 33.4), (-79.5, 11.6), 4.2, sash, STONE)
    windows(m, (20.5, 41.2), (5.8, 41.2), 4.0, low, STONE, margin=2.0, lights=2)
    merlons(m, (19.4, 41.2), (5.8, 41.2), R2[1], BRICK)
    windows(m, (63.2, 41.2), (34.2, 41.2), 4.0, low, STONE, margin=1.6, lights=2)
    merlons(m, (63.2, 41.2), (33.6, 41.2), R3[1], BRICK)
    # Marlborough Road: Colour Court's east range, battlemented
    windows(m, (64.55, -11.85), (64.55, 19.35), 4.2, tudor, STONE, lights=2)
    windows(m, (63.2, 19.0), (63.2, 30.0), 4.2, tudor, STONE, margin=2.0, lights=2)
    windows(m, (63.2, 29.8), (63.2, 41.2), 4.2, low, STONE, margin=2.0, lights=2)
    merlons(m, (63.2, 30.6), (63.2, 41.2), R3[1], BRICK)
    merlons(m, (64.55, -11.85), (64.55, 19.35), R5A[1], BRICK)
    merlons(m, (63.2, 19.4), (63.2, 30.0), R5B[1], BRICK)
    # towards The Mall: the south range and its low east wing
    windows(m, (-45.75, -41.9), (23.0, -47.55), 4.4, [(9.0, 11.6, 1.3), (13.2, 16.0, 1.4), (17.4, 19.6, 1.3)], STONE)
    coping(m, (-45.75, -41.9), (23.0, -47.55), R12[1], 1)
    windows(m, (22.8, -47.55), (40.45, -48.95), 4.4, [(8.9, 11.2, 1.2), (12.2, 14.4, 1.2)], STONE)
    windows(m, (40.35, -48.95), (58.5, -49.65), 4.4, [(8.8, 11.0, 1.2)], STONE)
    # Friary Court's west side and the court fronts seen from Marlborough Road
    windows(m, (17.0, -33.5), (17.0, -11.6), 4.2, [(8.9, 11.4, 1.3), (12.8, 15.6, 1.4)], STONE)
    windows(m, (17.6, -11.4), (50.6, -11.4), 4.2, [(8.9, 11.4, 1.3), (12.8, 15.6, 1.4)], STONE)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
