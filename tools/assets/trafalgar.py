"""Model Nelson's Column and Trafalgar Square (fountains, plinths, terrace, walls and lamps) with Blender, headless.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/trafalgar.py

Writes game/assets/models/landmarks/nelson-column.glb and trafalgar-square.glb (and their .blend sources in content/landmarks), and the
statue manifest game/assets/manifest/statues-trafalgar.json that stands the ring-fenced Nelson and the four Landseer lions on them.

Open references only (content/landmarks/SOURCES.md). Everything is laid out in the square's own frame: x along bearing 73.3 and y
along 343.3 (the OSM column, plinths and terrace walls), from the column's axis (OSM 583919299, HeritageDressing's nelson-column site).
- Nelson's Column, OSM way 150920358 and its building:parts: the podium 1.7 m with its four diagonal lion plinths, three tiers to 2.7,
  3.7 and 4.7 m (half widths 5.1, 4.35, 3.6), the pedestal to 14.0 m (half width 2.6), the column to 46 m (3.0 m across); the statue
  recipe's drum top 46.1 m above the square (tools/assets/statues/nelson); EA LiDAR: the square 9.3 m OD round the base, the podium
  top 11.0, the pedestal top 22.3-23.5 (13-14.2 m up). Historic England 1276052: granite steps and pedestal, fluted granite shaft,
  bronze Corinthian capital, four bronze reliefs (north the Nile, south Trafalgar, east Copenhagen, west St Vincent); the reliefs here
  are scripted low relief (figure groups, masts and rigging), not copies.
- The Landseer lions: OSM nodes 346364635/721/767/819, 13.2-13.4 m from the axis on the diagonals, min_height 1.7 m (the plinths'
  top), height 5 m; set symmetric at 13.35 m, each facing outward along its diagonal.
- The fountains: OSM multipolygons 5257684 and 13047719 (the lobed basins, ways 95782138 and 150915494, and the inner pools, ways
  153342445 and 969826222). Lutyens's basins and bowls only: the 1948 bronze groups are in copyright (their sculptors died in 1974 and
  1977), so jets stand in for them: the central plume, and eight thin rim jets in the water draw that rise steeply inward from the inner
  pool over the big bowl's rim and fall into it (Wikimedia Commons photographs, looked at only: a crown of inclined jets round the plume).
- The plinths: OSM 153342464 (Napier, south-west) and 153342457 (Havelock, south-east), 2 m pedestals; 153342477 (the Fourth Plinth,
  north-west) and node 12877095810 (George IV, north-east, statue from 7 m); EA LiDAR over George IV 16.3-16.8 m OD (6.4-6.8 m up),
  so the north plinths stand 6.6 m. The Fourth Plinth is left empty: its commissions are recent, copyright works.
- The terrace: OSM walls 267205319 and 267212515, the central steps 150915471 (16 steps), the corner steps 267217552, the side walls
  221671316 and 221671318; EA LiDAR DTM: the lower square 9.4-9.6 m, the terrace 12.1-12.3 m.
- The lamps: the OSM highway=street_lamp nodes on the square (the four Bude lights, two on stone columns, and the lamps on the
  terrace and side walls); the lamp design is OpenBike's own.
"""
import json
import math
import shutil
import sys
from pathlib import Path

import bpy  # noqa: F401  (the kit builds in bpy)
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _square_kit as kit  # noqa: E402
from _square_kit import Batch, Frame, ring  # noqa: E402

C = (530018.74, 180419.57)            # the column's axis: HeritageDressing's nelson-column site
SQUARE_SITE = (529989, 180525)        # HeritageDressing's trafalgar-square site
ANGLE = 16.7                          # the square frame: x along bearing 73.3
WHITEHALL = 163.3                     # the square's axis toward Whitehall (-y)
FRAME = Frame(*C, ANGLE)
G = 9.30                              # the square round the column (EA LiDAR DTM 9.26-9.34 m OD)
PODIUM, LION_R, ARM = 1.7, 13.35, 1.8 # the lions' plinth top, their distance from the axis, the plinths' half width
PEDESTAL, DRUM = 14.0, 46.1           # the pedestal's top and the drum's (the statue's feet), above G
LIONS = [(LION_R / math.sqrt(2) * sx, LION_R / math.sqrt(2) * sy) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]

WEST_BASIN = [(-38.46, 34.69), (-38.34, 35.85), (-37.41, 37.47), (-36.22, 39.0), (-34.75, 39.66), (-33.61, 39.84), (-33.55, 43.82),
              (-29.63, 43.75), (-29.32, 45.51), (-28.27, 47.0), (-26.6, 48.22), (-24.6, 48.81), (-22.41, 48.61), (-20.3, 47.37),
              (-18.87, 45.62), (-18.37, 43.54), (-14.85, 43.48), (-14.98, 39.31), (-12.94, 38.74), (-11.27, 37.44), (-10.41, 35.63),
              (-10.15, 34.27), (-10.44, 32.49), (-11.63, 30.78), (-13.31, 29.54), (-15.16, 29.23), (-15.22, 25.58), (-19.03, 25.65),
              (-19.27, 23.6), (-20.21, 22.12), (-21.82, 20.98), (-23.81, 20.39), (-26.03, 20.68), (-28.07, 21.69), (-29.05, 23.07),
              (-29.56, 24.57), (-29.58, 25.85), (-33.86, 25.93), (-33.81, 28.96), (-35.36, 29.59), (-36.75, 30.49), (-37.87, 31.92),
              (-38.32, 33.56)]
EAST_BASIN = [(12.07, 34.45), (12.24, 35.48), (13.17, 37.1), (14.39, 38.54), (15.83, 39.28), (16.98, 39.46), (17.02, 43.38),
              (20.87, 43.31), (21.28, 45.14), (22.32, 46.63), (23.99, 47.84), (25.98, 48.43), (26.71, 48.37), (28.17, 48.24),
              (30.29, 46.99), (31.72, 45.25), (32.28, 43.09), (35.68, 43.03), (35.62, 38.94), (37.65, 38.36), (39.32, 37.06),
              (40.13, 35.48), (40.33, 34.06), (40.14, 32.35), (38.96, 30.41), (37.27, 29.16), (35.42, 28.87), (35.37, 25.15),
              (31.59, 25.22), (31.31, 23.22), (30.38, 21.75), (28.76, 20.6), (26.78, 20.02), (24.55, 20.3), (22.51, 21.31),
              (21.54, 22.68), (21.03, 24.19), (20.95, 25.41), (16.72, 25.48), (16.77, 28.58), (15.23, 29.22), (13.7, 30.25),
              (12.62, 31.95), (12.14, 33.48)]
POOLS = [(-24.16, 34.12, 3.2), (26.42, 33.73, 3.2)]   # the inner pools' centres and radii (OSM 153342445, 969826222)
NAPIER, HAVELOCK = (-40.11, 10.97), (40.48, 10.38)    # OSM 153342464, 153342457: 2.5 m square, 2 m pedestals
FOURTH, GEORGE = (-39.88, 59.5), (41.2, 59.5)         # OSM 153342477 (2.8 x 4.7 m) and its mirror under node 12877095810
NORTH_PLINTH = 6.6
TERRACE_WALLS = [[(-38.48, 61.52), (-12.42, 61.3)], [(13.82, 61.17), (40.38, 61.24)]]   # OSM 267205319, 267212515
CHEEKS = [[(-12.42, 61.3), (-12.31, 71.26)], [(13.82, 61.17), (13.94, 71.03)]]          # the central stair's side walls
SIDE_WALLS = [
    [(-51.16, 10.93), (-51.06, 28.23), (-51.06, 45.19), (-51.01, 57.26), (-50.99, 61.88), (-50.83, 63.11), (-49.83, 65.61),
     (-48.5, 67.48), (-46.8, 69.02), (-45.25, 70.01), (-43.55, 70.71), (-41.39, 70.99), (-38.46, 71.15)],     # OSM 221671316
    [(40.37, 70.85), (43.07, 70.63), (45.7, 70.38), (47.89, 69.58), (49.84, 68.4), (51.52, 66.69), (52.71, 64.42), (53.2, 62.59),
     (53.33, 61.38), (53.12, 55.9), (52.68, 44.64), (51.98, 27.69), (51.32, 10.55)],                           # OSM 221671318
]
# OSM highway=street_lamp nodes on the square (frame x, y): kind
LAMPS = {
    (-51.2, 10.9): "bude-column", (51.3, 10.6): "police-column",          # 2726844360, 2726829186 (the police box)
    (-38.5, 71.1): "bude-mast", (40.4, 70.9): "bude-mast",                # 2307121977, 1637789520
    (-12.4, 61.3): "wall", (-21.3, 61.4): "wall", (-30.2, 61.4): "wall",   # 1660481763, 12840870201, 12840870202
    (13.8, 61.2): "wall", (23.0, 61.2): "wall", (32.0, 61.2): "wall",      # 1660481767, 12840870204, 12840870203
    (-12.3, 71.3): "wall", (13.9, 71.0): "wall",                          # 5481389676, 5481389677 (the stair heads)
    (-51.1, 28.2): "wall", (-51.1, 45.2): "wall", (-51.0, 61.9): "wall",   # 4319985930, 2726883546, 4319910896
    (52.0, 27.7): "wall", (52.7, 44.6): "wall", (53.3, 61.4): "wall",      # 1110150387, 12840870206, 1637789510
    (-16.1, 16.3): "standard", (17.4, 16.1): "standard",                  # 2726889622, 2726889628
}


def inset(points, d):
    """A polyline with its two ends drawn in by d."""
    (ax, ay), (bx, by) = points[0], points[1]
    (cx, cy), (dx, dy) = points[-1], points[-2]
    la, lc = math.dist(points[0], points[1]), math.dist(points[-1], points[-2])
    return ([(ax + (bx - ax) * d / la, ay + (by - ay) * d / la)] + list(points[1:-1])
            + [(cx + (dx - cx) * d / lc, cy + (dy - cy) * d / lc)])


def rot(cx, cy, x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return cx + x * c - y * s, cy + x * s + y * c


# ---- Nelson's Column ---------------------------------------------------------------------------------------------------------------
def podium_outline(half=8.4, arm=ARM, end=16.9):
    """The podium with its four lion plinths on the diagonals (OSM 150920358, the plinths widened to the lions' 3.2 m slabs)."""
    a2, e = arm * math.sqrt(2), end / math.sqrt(2)
    quadrant = [(half, -(half - a2)), (half, half - a2), (e + arm / math.sqrt(2), e - arm / math.sqrt(2)),
                (e - arm / math.sqrt(2), e + arm / math.sqrt(2))]
    return [rot(0, 0, x, y, k * math.pi / 2) for k in range(4) for x, y in quadrant]


def blob(x, y, cx, cy, rx, ry, amp):
    e = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return amp * math.sqrt(1 - e) if e < 1 else 0


def bar(x, y, a, b, w, amp):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    d = math.hypot(x - ax - t * dx, y - ay - t * dy)
    return amp * (1 - d / w) if d < w else 0


def figure(x, y, fx, fy, h, lean=0.0, amp=.16):
    """A standing figure, feet at (fx, fy), h tall, its head lean metres sideways: torso, legs and head as domes."""
    return max(blob(x, y, fx + lean * .2, fy + .26 * h, .11 * h, .27 * h, amp * .85),
               blob(x, y, fx + lean * .55, fy + .62 * h, .14 * h, .22 * h, amp),
               blob(x, y, fx + lean * .75, fy + .78 * h, .2 * h, .05 * h, amp * .8),   # shoulders
               blob(x, y, fx + lean, fy + .91 * h, .068 * h, .075 * h, amp * 1.05))


SCENES = {   # the four reliefs, metres across the 4.3 m panel (x from -2.15) and up from its foot (y to 5.2)
    "south": dict(   # Trafalgar: Nelson dying on the deck, held up among his crew; the mainmast and its rigging
        figures=[(-1.7, .35, 1.85, .1), (-1.25, .35, 1.8, -.15), (.6, .35, 1.9, .12), (1.1, .35, 1.85, -.1), (1.6, .35, 1.9, .05),
                 (-.25, .35, 1.15, .3), (-.75, 1.5, 1.45, 0), (1.85, 1.6, 1.4, -.1)],
        lying=[(-1.0, .35, .95, .42)], masts=[(.2, 2.2, 5.0)], ropes=[((.2, 4.9), (-2.0, 2.6)), ((.2, 4.9), (2.0, 2.8)),
                                                                    ((.2, 4.2), (-1.6, 2.4))],
        sails=[(1.35, 4.1, .65, .55)], guns=[]),
    "north": dict(   # the Nile: Nelson wounded, his head bound, helped from the deck
        figures=[(-.2, .35, 1.9, .05), (.3, .35, 1.8, -.25), (-.75, .35, 1.85, .2), (1.0, .35, 1.85, 0), (1.55, .35, 1.75, -.1),
                 (-1.5, .35, 1.8, .1), (-1.05, 1.55, 1.4, 0), (.65, 1.7, 1.35, .05)],
        lying=[], masts=[(-1.1, 2.3, 5.0), (1.3, 2.6, 5.0)], ropes=[((-1.1, 4.8), (1.3, 4.6)), ((-1.1, 4.8), (-2.0, 2.5)),
                                                                     ((1.3, 4.7), (2.0, 2.7))],
        sails=[(.1, 4.0, .85, .5)], guns=[]),
    "east": dict(    # Copenhagen: Nelson sealing his letter on a gun among his officers
        figures=[(-1.75, .35, 1.85, 0), (-1.25, .35, 1.8, .1), (.3, .35, 1.9, -.05), (.85, .35, 1.85, .1), (1.5, .35, 1.8, -.1),
                 (-.55, 1.45, 1.4, 0), (1.15, 1.6, 1.35, 0)],
        lying=[], masts=[(1.9, 2.0, 5.0)], ropes=[((1.9, 4.9), (-1.5, 2.6)), ((1.9, 4.2), (-2.0, 3.3))],
        sails=[(-.8, 4.0, .8, .6)], guns=[(-.95, .45, .85, .22)]),
    "west": dict(    # St Vincent: Nelson on the San Josef's deck, receiving the Spanish officers' swords
        figures=[(-1.65, .35, 1.85, .12), (-1.15, .35, 1.85, .1), (-.6, .35, 1.9, .15), (.4, .35, 1.85, -.15), (.9, .35, 1.8, -.1),
                 (1.4, .35, 1.85, -.12), (1.85, .35, 1.75, -.05), (-1.95, 1.6, 1.35, 0)],
        lying=[], masts=[(-.2, 2.4, 5.0), (1.7, 2.6, 5.0)], ropes=[((-.2, 4.9), (1.7, 4.7)), ((-.2, 4.9), (-2.0, 2.7))],
        sails=[(.75, 3.9, .7, .55)], guns=[], swords=[((-.35, 1.45), (.15, 1.25))]),
}


def scene_depth(name, width=4.3, height=5.2):
    sc = SCENES[name]

    def depth(s, t):
        x, y = s * width / 2, t * height
        v = blob(x, y, 0, 0, 9, .35, .05) if y < .35 else 0                       # the deck
        for fx, fy, h, lean in sc["figures"]:
            v = max(v, figure(x, y, fx, fy, h, lean, .16 if fy < 1 else .09))
        for x0, x1, yy, th in sc["lying"]:
            v = max(v, blob(x, y, (x0 + x1) / 2, yy, (x1 - x0) / 2, th / 2, .15), blob(x, y, x0 - .05, yy + .12, .14, .14, .16))
        for mx, y0, y1 in sc["masts"]:
            v = max(v, bar(x, y, (mx, y0), (mx, y1), .1, .09), bar(x, y, (mx - .7, y1 - .6), (mx + .7, y1 - .6), .05, .06))
        for a, b in sc["ropes"] + sc.get("swords", []):
            v = max(v, bar(x, y, a, b, .045, .05))
        for cx, cy, rx, ry in sc["sails"]:
            v = max(v, blob(x, y, cx, cy, rx, ry, .07))
        for x0, x1, yy, r in sc["guns"]:
            v = max(v, blob(x, y, (x0 + x1) / 2, yy, (x1 - x0) / 2, r, .17))
        return v
    return depth


def column(b):
    z = lambda h: G + h  # noqa: E731
    # The podium: four granite steps and the top with the lion plinths, each step's prism starting inside the one below.
    outline = podium_outline()
    levels = [(1.6, .34), (1.2, .68), (.8, 1.02), (.4, 1.36), (0, PODIUM)]
    low = b.lowest(kit.offset(outline, 1.6)) - .3
    below = low
    for i, (grow, top) in enumerate(levels):
        b.prism(kit.offset(outline, grow), below, z(top), "Granite")
        below = z(top) - .05
    # the tiers and the pedestal (OSM building:parts), mouldings each a separate course
    courses = [(5.1, PODIUM - .05, 2.7, "Granite"), (4.35, 2.65, 3.7, "Granite"), (3.6, 3.65, 4.7, "Granite"),
               (2.95, 4.65, 5.25, "Limestone Shade"), (2.6, 5.2, 11.75, "Limestone"), (2.8, 11.7, 11.97, "Limestone Trim"),
               (3.05, 11.92, 12.32, "Limestone Trim"), (2.7, 12.27, 13.42, "Limestone"), (2.88, 13.37, 13.72, "Limestone Trim"),
               (2.62, 13.67, PEDESTAL, "Limestone Pale")]
    for half, z0, z1, tone in courses:
        b.box(-half, half, -half, half, z(z0), z(z1), tone)
    # the four bronze reliefs on the die (5.75-10.95 m), framed in stone
    R, W, z0, z1 = 2.6, 4.3, 5.75, 10.95
    for name, (nx, ny) in {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}.items():
        b.relief(nx * R, ny * R, (nx, ny), W, z(z0), z(z1), scene_depth(name, W, z1 - z0), "Bronze", res=(40, 48))
        sx, sy = -ny, nx
        for (a0, a1, h0, h1, d) in ((-W / 2 - .2, W / 2 + .2, z0 - .22, z0 + .06, .2), (-W / 2 - .2, W / 2 + .2, z1 - .06, z1 + .22, .2),
                                    (-W / 2 - .25, -W / 2 + .08, z0 - .1, z1 + .1, .24), (W / 2 - .08, W / 2 + .25, z0 - .1, z1 + .1, .24)):
            xs = [nx * (R - .1) + sx * a0, nx * (R + d) + sx * a1]
            ys = [ny * (R - .1) + sy * a0, ny * (R + d) + sy * a1]
            b.box(min(xs), max(xs), min(ys), max(ys), z(h0), z(h1), "Limestone Trim")
    # the column: an Attic base on a square plinth, the fluted shaft, the astragal, the bronze capital and abacus, the drum
    b.box(-1.85, 1.85, -1.85, 1.85, z(PEDESTAL - .05), z(14.55), "Limestone")
    b.lathe(0, 0, [(1.74, z(14.5)), (1.74, z(14.8)), (1.64, z(14.92)), (1.52, z(15.02)), (1.5, z(15.1)), (1.62, z(15.18)),
                   (1.62, z(15.34)), (1.53, z(15.42)), (1.53, z(15.5))], "Limestone Trim", sides=32)
    b.lathe(0, 0, [(1.5, z(15.45)), (1.49, z(23.8)), (1.43, z(32.0)), (1.31, z(40.45))], "Limestone", flutes=24, depth=.045)
    b.lathe(0, 0, [(1.38, z(40.32)), (1.38, z(40.58))], "Limestone Trim", sides=32)
    b.lathe(0, 0, [(1.29, z(40.5)), (1.34, z(41.5)), (1.48, z(42.6)), (1.6, z(43.3)), (1.6, z(43.4))], "Bronze", sides=24)
    for row, (r0, h0, r1, h1) in enumerate(((1.27, 40.62, 1.62, 41.95), (1.36, 41.45, 1.78, 42.9))):
        for i in range(8):
            a = (i + .5 * row) * math.tau / 8
            c, s = math.cos(a), math.sin(a)
            b.beam((r0 * c, r0 * s, z(h0)), (r1 * c, r1 * s, z(h1)), .52, .13, "Bronze")
            b.ellipsoid(r1 * 1.03 * c, r1 * 1.03 * s, z(h1 - .08), .2, .14, .16, "Bronze Light", yaw=a, segments=6, rings_=4)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        b.ellipsoid(1.78 * math.cos(a), 1.78 * math.sin(a), z(43.12), .26, .3, .26, "Bronze", yaw=a + math.pi / 2)
    abacus = [rot(0, 0, x, y, k * math.pi / 2) for k in range(4) for x, y in ((1.98, -1.45), (1.98, 1.45))]
    b.prism(abacus, z(43.36), z(43.8), "Bronze")
    b.lathe(0, 0, [(1.3, z(43.75)), (1.3, z(43.95)), (1.1, z(44.1)), (1.0, z(44.4)), (.98, z(45.55)), (1.06, z(45.7)), (1.12, z(45.8)),
                   (1.12, z(DRUM))], "Limestone Pale", sides=24)


# ---- the square --------------------------------------------------------------------------------------------------------------------
def ccw(poly):
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return poly if area > 0 else poly[::-1]


def fountain(b, outline, pool):
    outline = ccw(outline)
    floor = sorted(b.ground(*p) for p in kit.offset(outline, 1.0))[len(outline) // 2]   # the paving round the basin
    top = floor + .6
    b.annulus(outline, -.25, .3, b.lowest(outline[::3], step=4) - .35, top - .05, "Limestone")
    b.annulus(outline, -.32, .38, top - .1, top + .06, "Limestone Trim")                 # the coping
    b.sheet(kit.offset(outline, -.18), floor + .34, "Water")
    cx, cy, r = pool
    pool_ring = ring(cx, cy, r, 32)
    b.annulus(pool_ring, -.3, 0, floor + .1, floor + .85, "Limestone Pale")
    b.annulus(pool_ring, -.34, .05, floor + .82, floor + .93, "Limestone Trim")
    b.sheet(ring(cx, cy, r - .2, 32), floor + .72, "Water")
    b.lathe(cx, cy, [(1.0, floor - .1), (1.0, floor + .95), (.78, floor + 1.12), (.55, floor + 1.6), (.6, floor + 2.3),
                     (.86, floor + 2.48)], "Limestone Pale", sides=16)
    b.lathe(cx, cy, [(0, floor + 2.42), (.8, floor + 2.42), (2.2, floor + 2.95), (2.42, floor + 3.17), (2.28, floor + 3.22),
                     (.5, floor + 3.04), (0, floor + 3.04)], "Limestone", sides=24)
    b.lathe(cx, cy, [(.34, floor + 2.98), (.26, floor + 3.7), (.42, floor + 3.86)], "Limestone Pale", sides=12)
    b.lathe(cx, cy, [(0, floor + 3.8), (.36, floor + 3.8), (1.0, floor + 4.14), (1.05, floor + 4.27), (.9, floor + 4.3),
                     (0, floor + 4.23)], "Limestone", sides=16)
    b.lathe(cx, cy, [(.1, floor + 4.2), (.06, floor + 6.0), (0, floor + 7.2)], "Spray", sides=8)       # the central jet
    for i in range(8):   # the rim jets: from the pool's water inside the coping, over the big bowl's rim, into the bowl
        jet(b, cx, cy, i * math.tau / 8 + math.pi / 8, r - .4, floor + .69, .8, 5.0, floor + 3.1)


def jet(b, cx, cy, a, r0, z0, run, rise, z1, radii=(.025, .06, .09), steps=16, sides=6):
    """A water jet (Spray, pale like the central plume: the water shader drew 0.17's thin jets as dark-blue wire at riding distance)
    in the radial plane at angle a round (cx, cy): a parabola from r0 at
    height z0, inward to its peak run metres in and rise metres up, then down to height z1; a round stream of radii[0] at the nozzle,
    radii[1] at the peak and radii[2] at its end (it spreads as it breaks up), steps rings of so many sides, closed at both ends."""
    ca, sa = math.cos(a), math.sin(a)
    end = 1 + math.sqrt(1 - (z1 - z0) / rise)                     # the far root of z0 + rise (2u - u^2) = z1, in units of run
    side = Vector((-sa, ca, 0))                                   # across the jet's plane
    verts, faces = [], []
    for i in range(steps + 1):
        u = end * i / steps
        p = Vector((cx + (r0 - run * u) * ca, cy + (r0 - run * u) * sa, z0 + rise * (2 * u - u * u)))
        tangent = Vector((-run * ca, -run * sa, rise * (2 - 2 * u))).normalized()
        normal = tangent.cross(side)
        k = min(u, 1.0) if u <= 1 else 1 + (u - 1) / (end - 1)    # 0 at the nozzle, 1 at the peak, 2 at the end
        rad = radii[0] + (radii[1] - radii[0]) * k if k <= 1 else radii[1] + (radii[2] - radii[1]) * (k - 1)
        verts += [tuple(p + (side * math.cos(t) + normal * math.sin(t)) * rad) for t in (j * math.tau / sides for j in range(sides))]
    for i in range(steps):   # (side, normal, tangent) is right-handed: each quad's ring order turns its face outward
        faces += [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for j in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(steps * sides + j for j in range(sides))]
    b.mesh(verts, faces, "Spray")


def pedestal(b, cx, cy, hx, hy, top, courses):
    """A granite pedestal centred on (cx, cy), half sizes hx by hy (frame axes), top metres above the ground under it."""
    ground = b.lowest([(cx - hx - .4, cy - hy - .4), (cx + hx + .4, cy - hy - .4), (cx + hx + .4, cy + hy + .4),
                       (cx - hx - .4, cy + hy + .4)], step=1)
    floor = max(b.ground(cx + dx, cy + dy) for dx in (-hx, hx) for dy in (-hy, hy))
    low = ground - .3
    for grow, z0, z1, tone in courses:
        b.box(cx - hx - grow, cx + hx + grow, cy - hy - grow, cy + hy + grow, low if z0 is None else floor + z0 * top,
              floor + z1 * top, tone)
    return floor + top


SOUTH_COURSES = [(.4, None, .15, "Granite"), (.2, .12, .3, "Granite"), (0, .27, .81, "Granite"), (.17, .79, .91, "Granite Shade"),
                 (.05, .9, 1.0, "Granite")]
NORTH_COURSES = [(.4, None, .05, "Granite"), (.2, .04, .14, "Granite"), (0, .13, .82, "Limestone"), (.18, .81, .89, "Limestone Trim"),
                 (.06, .885, 1.0, "Limestone")]


def figure_at(b, cx, cy, z, yaw, h=3.0, tone="Bronze"):
    """A bronze general standing on a slab, facing yaw (radians anticlockwise from frame +x): frock coat, sword, a rolled map."""
    f = lambda x, y, zz: (*rot(cx, cy, y, -x, yaw), z + zz)  # noqa: E731  (x to his right, y forward)
    b.obox(cx, cy, z - .02, z + .12, .7, .6, yaw, tone)
    for side in (-1, 1):
        b.beam(f(side * .13, 0, .1 + .01 * side), f(side * .12, .02, (.5 + .006 * side) * h), .18, .2, tone)   # legs
        b.ellipsoid(*f(side * .1, .1, .14), .1, .2, .08, tone, yaw=yaw + math.pi / 2)                # boots
    b.lathe(*f(0, 0, 0)[:2], [(.34, z + .36 * h), (.33, z + .5 * h), (.27, z + .6 * h)], tone, sides=10)  # the coat's skirt
    b.ellipsoid(*f(0, 0, .67 * h), .3, .2, .24 * h, tone, yaw=yaw + math.pi / 2)                        # torso
    b.beam(f(-.29, 0, .79 * h), f(.29, 0, .79 * h), .2, .2, tone)                                        # shoulders
    b.lathe(*f(0, 0, 0)[:2], [(.09, z + .8 * h), (.09, z + .86 * h)], tone, sides=8)                   # neck
    b.ellipsoid(*f(0, .02, .915 * h), .13, .14, .17, tone, yaw=yaw + math.pi / 2)                      # head
    b.beam(f(.3, 0, .79 * h), f(.34, .05, .53 * h), .15, .15, tone)                                     # right arm to the hilt
    b.beam(f(.34, .08, .52 * h), f(.3, .25, .06), .05, .05, tone)                                        # the sword
    b.beam(f(-.3, 0, .79 * h), f(-.2, .25, .62 * h), .14, .14, tone)                                    # left arm bent
    b.beam(f(-.2, .25, .62 * h), f(.05, .3, .66 * h), .13, .13, tone)
    b.beam(f(-.08, .32, .6 * h), f(.18, .3, .7 * h), .11, .11, tone)                                    # the rolled map


def george(b, cx, cy, z, yaw, tone="Bronze"):
    """George IV riding, bareheaded in Roman dress (Chantrey), the horse walking: a scripted, simplified equestrian group."""
    f = lambda x, y, zz: (*rot(cx, cy, y, -x, yaw), z + zz)  # noqa: E731  (x to the horse's right, y forward)
    b.obox(cx, cy, z - .02, z + .15, 1.05, 2.0, yaw + math.pi / 2, tone)
    for side, along, lift in ((-1, .85, 0), (1, .85, .25), (-1, -.85, 0), (1, -.85, 0)):
        b.beam(f(side * .28, along + (.12 if lift else 0), .14 + lift), f(side * .27, along * .92, 1.0), .18, .2, tone)
        b.beam(f(side * .27, along * .92, .98), f(side * .26, along * .88, 1.62), .24, .3, tone)
    b.ellipsoid(*f(0, 0, 1.88), .5, 1.3, .55, tone, yaw=yaw + math.pi / 2, segments=10)                 # barrel
    b.ellipsoid(*f(0, .95, 2.02), .45, .48, .6, tone, yaw=yaw, segments=8)                              # chest
    b.beam(f(0, 1.05, 2.15), f(0, 1.5, 2.95), .38, .52, tone)                                             # neck
    b.ellipsoid(*f(0, 1.72, 2.88), .2, .46, .24, tone, yaw=yaw + math.pi / 2)                           # head
    for side in (-1, 1):
        b.beam(f(side * .08, 1.52, 3.05), f(side * .09, 1.55, 3.32), .07, .07, tone)                     # ears
    b.beam(f(0, -1.2, 2.05), f(0, -1.45, 1.05), .2, .14, tone)                                            # tail
    for side in (-1, 1):
        b.beam(f(side * .38, .1, 2.15), f(side * .45, .35, 1.6), .2, .24, tone)                          # rider's legs
    b.ellipsoid(*f(0, -.05, 2.75), .3, .22, .48, tone, yaw=yaw + math.pi / 2)                            # torso and cloak
    b.lathe(*f(0, -.05, 0)[:2], [(.1, z + 3.12), (.1, z + 3.25)], tone, sides=8)
    b.ellipsoid(*f(0, -.03, 3.4), .15, .16, .19, tone, yaw=yaw)                                          # head
    b.beam(f(.3, 0, 3.05), f(.45, .55, 2.75), .13, .13, tone)                                             # right arm, a baton forward
    b.beam(f(.45, .55, 2.75), f(.5, .95, 2.95), .05, .05, tone)
    b.beam(f(-.3, 0, 3.05), f(-.2, .45, 2.55), .13, .13, tone)                                            # left arm to the reins


def lantern(b, x, y, z, k=1.0, glass="Lantern Glass"):
    """OpenBike's square lantern (k times): a hexagonal glass body, an iron frame, cap and finial; z is its foot."""
    b.lathe(x, y, [(.12 * k, z - .02), (.17 * k, z + .08 * k), (.2 * k, z + .1 * k)], "Iron", sides=6)
    b.lathe(x, y, [(.2 * k, z + .08 * k), (.27 * k, z + .66 * k)], glass, sides=6)
    for i in range(6):
        a = i * math.tau / 6
        b.beam((x + .2 * k * math.cos(a), y + .2 * k * math.sin(a), z + .06 * k), (x + .275 * k * math.cos(a), y + .275 * k * math.sin(a),
                z + .69 * k), .035 * k, .035 * k, "Iron")
    b.lathe(x, y, [(.31 * k, z + .64 * k), (.31 * k, z + .7 * k), (.12 * k, z + .88 * k), (.05 * k, z + .9 * k), (.05 * k, z + 1.0 * k),
                   (0, z + 1.08 * k)], "Iron", sides=6)


def lamp(b, x, y, base, kind):
    if kind == "wall":   # on a wall's pier: an iron post 2.6 m
        b.lathe(x, y, [(.2, base - .03), (.2, base + .2), (.12, base + .34), (.09, base + .5), (.075, base + 2.4), (.1, base + 2.5),
                       (.1, base + 2.6)], "Iron", sides=8)
        lantern(b, x, y, base + 2.56)
    elif kind == "standard":   # free-standing: a fluted base and a 3.6 m post
        b.lathe(x, y, [(.32, base - .3), (.32, base + .5), (.22, base + .7), (.12, base + 1.1), (.09, base + 3.5), (.12, base + 3.6),
                       (.12, base + 3.7)], "Iron", sides=8, )
        lantern(b, x, y, base + 3.66)
    elif kind == "bude-mast":   # the Bude lights' tall standards, with their big lanterns
        b.lathe(x, y, [(.42, base - .3), (.42, base + .7), (.3, base + .95), (.18, base + 1.5), (.13, base + 5.0), (.2, base + 5.15),
                       (.2, base + 5.3)], "Iron", sides=10)
        lantern(b, x, y, base + 5.25, 1.7)
    else:   # a Bude light on its granite column (the south-east one holds the police box: a door and three slit windows)
        b.lathe(x, y, [(.95, base - .3), (.95, base + .35), (.78, base + .5), (.72, base + .62), (.7, base + 3.3), (.82, base + 3.45),
                       (.86, base + 3.7), (.64, base + 3.8)], "Granite", sides=16)
        if kind == "police-column":
            for i, a in enumerate((math.pi * .85, math.pi * 1.2, math.pi * 1.55)):
                wx, wy = x + .69 * math.cos(a), y + .69 * math.sin(a)
                b.obox(wx, wy, base + 2.35, base + 2.85, .05, .14, a, "Window Glass")
            a = math.pi * 1.0
            b.obox(x + .67 * math.cos(a), y + .67 * math.sin(a), base + .45, base + 2.2, .06, .34, a, "Door")
        b.lathe(x, y, [(.3, base + 3.75), (.24, base + 4.2), (.3, base + 4.3)], "Iron", sides=8)
        lantern(b, x, y, base + 4.26, 1.7)


def wall_with_balustrade(b, line, lamps, drop=0.0, first=True):
    """The terrace's retaining wall along a straight frame line, with a balustrade on it: piers every 4.4 m and at its lamps (a
    stair's side wall drops its levels by drop, so its courses never lie flush with the front wall's where they meet, and leaves
    the corner pier to the front wall: first=False)."""
    (x0, y0), (x1, y1) = line
    length, yaw = math.dist((x0, y0), (x1, y1)), math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(yaw), math.cos(yaw)                         # left of the line (the terrace side for the front walls)
    samples = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in (0, .25, .5, .75, 1)]
    low = min(min(b.ground(x - nx * 1.5, y - ny * 1.5), b.ground(x + nx * 1.5, y + ny * 1.5)) for x, y in samples) - .35 - drop
    terrace = round(max(max(b.ground(x + nx * 2.5, y + ny * 2.5), b.ground(x - nx * 2.5, y - ny * 2.5)) for x, y in samples), 1) + .15 - drop
    b.ribbon(line, .45, [low, low], [terrace, terrace], "Limestone")
    short = inset(line, .03)   # the courses stop short of the wall's ends, so no end face lies flush with another
    for side in (-1, 1):   # a projecting band on both faces under the balustrade
        o = side * .44
        b.ribbon([(x + nx * o, y + ny * o) for x, y in short], .05, [terrace - .45] * 2, [terrace - .25] * 2, "Limestone Trim")
    b.ribbon(short, .38, [terrace - .05] * 2, [terrace + .2] * 2, "Limestone Trim")            # the balustrade's plinth course
    b.ribbon(inset(line, .06), .42, [terrace + .86] * 2, [terrace + 1.02] * 2, "Limestone Trim")   # its coping
    at_lamps = [min(length, max(0.0, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / length)) for p in lamps]
    regular = [0.0, length] + [length * i / max(1, round(length / 4.4)) for i in range(1, max(1, round(length / 4.4)))]
    piers = sorted(at_lamps + [d for d in regular if all(abs(d - a) > 1.2 for a in at_lamps)])
    if not first:
        piers = [d for d in piers if d > .6]
    for d in piers:
        px, py = x0 + (x1 - x0) * d / length, y0 + (y1 - y0) * d / length
        b.obox(px, py, terrace + .15, terrace + 1.12, .32, .5, yaw, "Limestone")
    for a, c in zip(piers, piers[1:]):
        count = int((c - a - .7) / .32)
        for i in range(count):
            d = a + .35 + (c - a - .7) * (i + .5) / count
            px, py = x0 + (x1 - x0) * d / length, y0 + (y1 - y0) * d / length
            b.lathe(px, py, [(.075, terrace + .18), (.075, terrace + .25), (.05, terrace + .3), (.1, terrace + .48),
                             (.06, terrace + .7), (.045, terrace + .76), (.08, terrace + .8), (.08, terrace + .88)], "Limestone Pale",
                    sides=6)
    return terrace + 1.12


def square(b):
    for outline, pool in ((WEST_BASIN, POOLS[0]), (EAST_BASIN, POOLS[1])):
        fountain(b, outline, pool)
    yaw = -math.pi / 2   # facing frame -y: bearing 163.3, down Whitehall, as Nelson
    for (cx, cy) in (NAPIER, HAVELOCK):
        top = pedestal(b, cx, cy, 1.25, 1.25, 2.0, SOUTH_COURSES)
        figure_at(b, cx, cy, top, yaw)
    for (cx, cy) in (FOURTH, GEORGE):
        top = pedestal(b, cx, cy, 1.4, 2.35, NORTH_PLINTH, NORTH_COURSES)
        if (cx, cy) == GEORGE:
            george(b, cx, cy, top, yaw)
    tops = {}
    for line in TERRACE_WALLS + CHEEKS:
        (x0, y0), (x1, y1) = line
        length = math.dist(*line)
        along = lambda p: ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / length  # noqa: E731
        across = lambda p: abs((p[0] - x0) * (y1 - y0) - (p[1] - y0) * (x1 - x0)) / length  # noqa: E731
        near = [p for p in LAMPS if LAMPS[p] == "wall" and -.5 < along(p) < length + .5 and across(p) < .6]
        top = wall_with_balustrade(b, line, near, drop=.013 if line in CHEEKS else 0, first=line not in CHEEKS)
        for p in near:
            tops[p] = top
    stairs(b)
    for wall in SIDE_WALLS:
        side_wall(b, wall, tops)
    for (x, y), kind in LAMPS.items():
        if kind == "wall":
            lamp(b, x, y, tops[(x, y)], kind)
        else:
            lamp(b, x, y, b.ground(x, y), kind)


def stairs(b):
    """The central flight (OSM 150915471: 16 steps, the lower square to the terrace) and the two corner flights (267217552)."""
    bottom, top = b.ground(.5, 59.6), b.ground(.5, 72.5) + .05
    last = 0.0  # the step below's tread (the first step has none)
    for k in range(16):
        y0 = 60.0 + k * 11.1 / 16
        tread = max(bottom + (k + 1) * (top - bottom) / 16, max(b.ground(x, y) for x in (-11, 0, 12) for y in (y0, y0 + .69)) + .04,
                    (last + .03) if k else 0)
        under = b.lowest([(-11, y0), (12, y0), (12, 71.4), (-11, 71.4)]) - .3 if k == 0 else last - .05
        b.box(-12.2 + .004 * k, 13.7 - .004 * k, y0, 71.4 + .004 * k, under, tread, "Limestone Pale" if k % 2 else "Limestone")
        last = tread
    for sign, x_top, x_bottom, (y0, y1) in ((-1, -38.5, -42.6, (62.4, 70.4)), (1, 40.4, 44.5, (62.4, 70.1))):
        low, high = b.ground(x_bottom + sign * .5, (y0 + y1) / 2), b.ground(x_top - sign * 1.5, (y0 + y1) / 2) + .05
        n = max(3, round((high - low) / .16))
        run = abs(x_top - x_bottom) / n
        last = None
        for k in range(n):
            xa = x_bottom - sign * k * run
            xs = sorted((xa, x_top - sign * (.6 + .004 * k)))
            tread = max(low + (k + 1) * (high - low) / n, max(b.ground(x, y) for x in xs for y in (y0, y1)) + .04,
                        (last + .03) if last is not None else 0)
            under = b.lowest([(xs[0], y0), (xs[1], y0), (xs[1], y1), (xs[0], y1)]) - .3 if last is None else last - .05
            b.box(xs[0], xs[1], y0 + .004 * k, y1 - .004 * k, under, tread, "Limestone Pale" if k % 2 else "Limestone")
            last = tread


def side_wall(b, points, tops):
    """A side wall: a parapet 0.95 m over the higher ground beside it, with a coping and piers at its lamps."""
    bottoms, heights = [], []
    for i, (x, y) in enumerate(points):
        a, c = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        d = math.atan2(c[1] - a[1], c[0] - a[0])
        nx, ny = -math.sin(d), math.cos(d)
        g = [b.ground(x + nx * s, y + ny * s) for s in (-1.4, 1.4)]
        bottoms.append(min(g) - .35)
        heights.append(max(g) + .95)
    b.ribbon(points, .35, bottoms, heights, "Limestone")
    b.ribbon(inset(points, .03), .43, [h - .07 for h in heights], [h + .08 for h in heights], "Limestone Trim")
    for p, kind in LAMPS.items():
        if kind != "wall" or p in tops:
            continue
        i = min(range(len(points)), key=lambda k: math.dist(points[k], p))
        if math.dist(points[i], p) > 1.5:
            continue
        j = min(i + 1, len(points) - 1) if i == 0 else i
        d = math.atan2(points[j][1] - points[j - 1][1], points[j][0] - points[j - 1][0])
        tops[p] = heights[i] + .3
        b.obox(*p, bottoms[i] - .05, heights[i] + .3, .5, .5, d, "Limestone")


# ---- output --------------------------------------------------------------------------------------------------------------------
def statue_manifest():
    """game/assets/manifest/statues-trafalgar.json: Nelson on the drum, the four lions on their plinths, facing outward."""
    spots = []
    for x, y in LIONS:
        e, n = FRAME.bng(x, y)
        bearing = (90 - ANGLE - math.degrees(math.atan2(y, x))) % 360
        spots.append({"e": round(e, 2), "n": round(n, 2), "h": round(G + PODIUM, 2), "bearing": round(bearing, 1)})
    doc = {"dir": "res://assets/models/statues/", "assets": [
        {"name": "nelson", "kit_only": True, "lod1": True,
         "site": {"e": C[0], "n": C[1], "h": round(G + DRUM, 2), "bearing": WHITEHALL}},
        {"name": "landseer-lion", "kit_only": True, "lod1": True, "sites": spots}]}
    path = kit.ROOT / "game/assets/manifest/statues-trafalgar.json"
    rows = ",\n".join("    " + json.dumps(a) for a in doc["assets"])
    path.write_text(f'{{\n  "dir": "{doc["dir"]}",\n  "assets": [\n{rows}\n  ]\n}}\n', encoding="utf-8")
    for name in ("nelson", "landseer-lion"):   # the statue convention: the ring-fenced builds, copied as they are
        for suffix in ("", "-lod1"):
            shutil.copyfile(kit.ROOT / f"tools/assets/statues/{name}/{name}{suffix}.glb",
                            kit.ROOT / f"game/assets/models/statues/{name}{suffix}.glb")


def main():
    kit.reset("OpenBike original geometry from OSM, EA LiDAR and Historic England 1276052")
    b = Batch("nelson-column", C, FRAME)
    column(b)
    b.finish()
    kit.export(b, "OSM/EA LiDAR/Historic England")
    kit.reset("OpenBike original geometry from OSM, EA LiDAR and Historic England list entries for the square")
    b = Batch("trafalgar-square", SQUARE_SITE, FRAME)
    square(b)
    b.finish()
    kit.export(b, "OSM/EA LiDAR/Historic England")
    statue_manifest()


if __name__ == "__main__":
    main()
