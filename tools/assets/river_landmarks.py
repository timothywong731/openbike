"""Thames vessels and City skyline. Metres above local water or ground, bow towards +X.
Rebuild with build_assets.py river_landmarks. See content/landmarks/SOURCES.md.
"""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from city_landmarks import export, lathe, prism, rod, slab_y, solid
from district_landmarks import PALETTE
from street_landmarks import turn
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

SIDES = (-1, 1)


def rail(m, a, b, height=1.05, color="silver"):
    n = max(1, round(math.dist(a, b) / 2.34))

    def point(t, z):
        x, y, h = (p + (q - p) * t for p, q in zip(a, b))
        return x, y, h + z

    for i in range(n):
        rod(m, point(i / n, -0.09), point(i / n, height + 0.024), 0.047, color)
    for z in (height * 0.47, height):
        rod(m, point(0, z), point(1, z), 0.046, color)


def hull(m, length, beam, h, color, deck, dazzle=False):
    # Station widths from stern to stem. Flare the topsides above a narrow boot stripe.
    stations = [(-0.5, 0.05), (-0.477, 0.48), (-0.39, 0.8), (-0.22, 0.976), (0.12, 1), (0.29, 0.874), (0.41, 0.537), (0.5, 0.018)]

    def ring(z, scale):
        edge = [(x * length * scale, y * beam * 0.5 * scale, z) for x, y in stations]
        return edge + [(x, -y, v) for x, y, v in reversed(edge)]

    solid(m, [ring(-0.86, 0.94), ring(0.41, 0.981)], "wine")
    solid(m, [ring(0.34, 0.982), ring(0.79, 0.987)], "iron")
    solid(m, [ring(0.71, 0.985), ring(h, 1)], color)
    solid(m, [ring(h - 0.19, 1.003), ring(h + 0.08, 1.002)], deck)
    for s in SIDES:
        edge = [(x, s * y, z) for x, y, z in ring(h + 0.04, 1)[: len(stations)]]
        for j, (a, b) in enumerate(zip(edge, edge[1:])):
            rail(m, a, b)
            x, y, z = a
            w = math.dist(a, b)
            i = len(m.verts)
            if dazzle:
                # Slanting panels break up the cruiser silhouette on both sides.
                for k in range(3):
                    p, q = w * k / 3, w * (k + 1) / 3
                    slab_y(
                        m,
                        [(p, -0.18), (q - 0.093, -0.18), (q - 0.047, h - 0.38), (p + 0.09, h * (0.45 if k == 1 else 0.78))],
                        min(0.33 * s, -0.113 * s),
                        max(0.33 * s, -0.113 * s),
                        ("slate", "mist", "blue")[(j + k) % 3],
                    )
            for k in range(int(w / 3.62)):
                u = (k + 0.51) * 3.62
                rod(m, (u, -s * 0.55, h - 0.93), (u, s * 0.182, h - 0.93), 0.241, "silver", 10)
                rod(m, (u, s * 0.116, h - 0.93), (u, s * 0.22, h - 0.93), 0.176, "iron", 10)
            turn(m, i, x, y, (b[0] - x) / w, (b[1] - y) / w)


def cabin(m, x, z, w, d, height, color="mist", y=0):
    m.box(x, y, z - 0.19, w, d, height + 0.19, color, 0.51)
    m.box(x, y, z + height - 0.09, w + 0.49, d + 0.49, 0.214, "slate", 0.49)
    for s in SIDES:
        for i in range(int(w / 1.82)):
            cx = x + (i - (int(w / 1.82) - 1) * 0.5) * 1.82
            m.box(cx, y + s * d * 0.5, z + height * 0.41, 1.09, 0.17, height * 0.38, "glass", 0.057, True)
        for i in range(int(d / 1.64)):
            cy = y + (i - (int(d / 1.64) - 1) * 0.5) * 1.64
            m.box(x + s * w * 0.5, cy, z + height * 0.412, 0.18, 1.05, height * 0.36, "navy", 0.039, True)


def funnel(m, x, z, r, h, color):
    lathe(m, x, 0, [(z - 0.31, r * 1.14), (z + 0.74, r * 1.14), (z + 1, r), (z + h, r)], color, 16)
    for k in (0.38, 0.74):
        lathe(m, x, 0, [(z + h * k, r + 0.086), (z + h * k + 0.135, r + 0.086)], "lead", 16)
    lathe(m, x, 0, [(z + h - 0.85, r + 0.09), (z + h + 0.22, r + 0.09), (z + h + 0.34, r)], "black", 16)
    for s in SIDES:
        rod(m, (x - r, s * 0.52, z + 0.47), (x - r, s * 0.52, z + h - 0.38), 0.167, "silver", 8)
        rod(m, (x, s * 0.49 * r, z + h + 0.29), (x, s * 0.49 * r, z + h + 0.81), r * 0.39, "soot", 10)


def gig(m, x, y, z):
    boat = [(-3.64, -0.42), (-1.94, -1.03), (1.54, -1.01), (3.83, 0), (1.54, 1.01), (-1.94, 1.03), (-3.64, 0.42)]
    solid(m, [[(x + u * k, y + v * k, h) for u, v in boat] for k, h in ((0.71, z), (1, z + 0.96))], "cream")
    prism(m, [(x + u * 0.927, y + v * 0.872) for u, v in boat], z + 0.89, z + 0.99, "umber")
    for side in SIDES:
        xx = x + side * 2.08
        rod(m, (xx, y * 0.76, z - 0.86), (xx, y * 0.76, z + 2.42), 0.097, "silver", 6)
        rod(m, (xx, y * 0.76, z + 2.36), (xx, y, z + 2.21), 0.09, "silver")
        rod(m, (xx, y, z + 2.26), (xx, y, z + 0.38), 0.054, "iron")
    for j in range(-2, 3):
        m.box(x + j * 1.09, y, z + 0.94, 0.28, 1.49, 0.114, "sand")


def lattice(m, x, z, h):
    def corner(i, k):
        angle = math.pi * 0.5 * (i + 0.5)
        r = 2.71 - 2.14 * k / 6
        return x + r * math.cos(angle), r * math.sin(angle), z + h * k / 6

    for i in range(4):
        rod(m, corner(i, 0), corner(i, 6), 0.178, "slate", 6)
        for j in range(6):
            rod(m, corner(i, j), corner(i + 1, j), 0.105, "iron")
            for a, b in ((i, i + 1), (i + 1, i)):
                rod(m, corner(a, j), corner(b, j + 1), 0.093, "lead")
    top = z + h
    for j in (3, 5, 6):
        w = 7.64 - j * 0.51
        m.box(x, 0, z + h * j / 6 - 0.11, w, w, 0.28, "slate", 0.48)
    rod(m, (x, 0, top - 0.12), (x, 0, top + 5.73), 0.15, "iron", 8)
    for v, w in ((top + 1.07, 6.83), (top + 2.93, 4.52), (top - 3.52, 10.43)):
        rod(m, (x, -w, v), (x, w, v), 0.078, "iron")
        for s in SIDES:
            rod(m, (x, 0, v + 2.41), (x, w * s, v), 0.039, "iron")
            rod(m, (x, w * s, v - 0.12), (x, w * s, v + 0.89), 0.061, "silver")
    for j in range(9):
        m.box(x + 0.26, (j - 4) * 0.789, top + 0.95, 0.206, 0.098, 1.72, "iron")
    for j in (0, 1, 2):
        m.box(x + 0.28, 0, top + 1.17 + j * 0.69, 0.19, 6.59, 0.116, "lead")


def belfast(m):
    hull(m, 185.6, 21.32, 5.46, "mist", "deck", True)
    # Raised forecastle, deckhouses and enclosed forward command bridge.
    fore = [(19, -9.98), (51, -9.01), (74, -5.58), (92.68, 0), (74, 5.58), (51, 9.01), (19, 9.98)]
    prism(m, fore, 5.28, 7.92, "mist")
    prism(m, [(x * 1.001, y * 1.009) for x, y in fore], 7.81, 8.07, "deck")
    for s in SIDES:
        for a, b in zip(fore[:3], fore[1:4]):
            rail(m, (a[0], s * a[1], 8.02), (b[0], s * max(0.117, b[1]), 8.02))
        for x in (74, 80, 85):
            lathe(m, x, s * 1.69, [(7.94, 0.69), (8.64, 0.61), (8.78, 0.83)], "iron")
        rod(m, (72, s * 1.86, 8.15), (86, s * 1.65, 8.16), 0.14, "black")
        rod(m, (82, s * 3.65, 6.71), (82, s * 3.61, 4.28), 0.24, "iron")
        rod(m, (80.75, s * 3.73, 5.46), (83.25, s * 3.76, 4.23), 0.19, "iron")
    cabin(m, -8, 5.51, 73, 11.86, 3.04, "lead")
    cabin(m, 29.24, 8.07, 20.31, 13.43, 3.61)
    cabin(m, 27, 11.69, 14.68, 10.21, 3.28, "blue")
    cabin(m, 25, 15.02, 10.7, 13.11, 2.88)
    cabin(m, 25, 18.02, 8.74, 8.17, 2.43, "silver")
    cabin(m, -34, 8.59, 14.5, 10.3, 4.11)
    for x, z in ((25, 20.48), (-34, 12.76)):
        lathe(m, x, 0, [(z - 0.16, 2.59), (z + 1, 2.09), (z + 1.19, 2.47), (z + 2.53, 2.47)], "slate", 12)
        m.box(x, 0, z + 2.31, 2.4, 8.79, 1.07, "mist", 0.29)
        for s in SIDES:
            m.box(x + 0.56, s * 4.11, z + 2.62, 1.64, 0.93, 0.49, "iron")
    for x in (-15, 7):
        funnel(m, x, 8.61, 3.09, 12.64, "mist")
    lattice(m, 16.9, 8.42, 26.29)
    lattice(m, -25, 8.49, 23.13)
    for y in (-1.64, 0, 1.64):
        rod(m, (-25, y, 28.64), (16.9, y, 30.39), 0.041, "iron")
    for s in SIDES:
        rod(m, (89 * s, 0, 8 if s > 0 else 5.41), (89 * s, 0, 14.37), 0.117, "iron")
        rod(m, (89 * s, 0, 14.31), (16.9 if s > 0 else -25, 0, 33 if s > 0 else 30), 0.043, "iron")
        for x in (-11, -1, 9):
            gig(m, x, 7.23 * s, 9.13)
        # Angled derricks and twin secondary mounts.
        rod(m, (-6, s * 4, 8.28), (-6, s * 4, 17.41), 0.29, "lead", 8)
        rod(m, (-6, s * 4, 10.61), (4, s * 9, 15.22), 0.214, "silver", 6)
        rod(m, (-6, s * 4, 17.21), (4, s * 9, 15.19), 0.071, "iron")
        for x in (-36, -24, 25):
            z = 7.42 if x < 0 else 10.02
            lathe(m, x, 7.29 * s, [(5.34, 2.35), (z, 2.49), (z + 0.17, 2.57)], "lead", 12)
            m.box(x, 7.41 * s, z + 0.09, 3.59, 3.1, 1.82, "mist", 0.31)
            for u in (-0.62, 0.62):
                rod(m, (x + u, s * 7.51, z + 1.27), (x + u, s * 11.83, z + 2.76), 0.135, "slate", 8)
    for x, z, d in ((61, 8, 1), (46, 11.83, 1), (-51, 9.45, -1), (-66, 5.52, -1)):
        lathe(m, x, 0, [(5.41, 4.13), (z + 0.72, 4.29), (z + 1.02, 4.51)], "lead", 16)
        m.rectangular(x, 0, [(z + 0.86, 8.89, 9.41), (z + 3.33, 8.84, 9.21), (z + 4.35, 6.49, 8.28)], "mist", 1.17)
        m.box(x - d * 1.6, 0, z + 4.26, 1.37, 5.91, 0.54, "slate")
        for y in (-2.43, 0, 2.43):
            a = (x + d * 3.91, y, z + 2.43)
            tip = (x + d * 13.72, y, z + 4.14)
            rod(m, (x + d * 3.79, y, z + 2.42), (x + d * 6.58, y, z + 2.89), 0.61, "slate", 10)
            m.beam(a, tip, 0.368, "lead", 10, 0.24)
            rod(m, (x + d * 13.65, y, z + 4.13), (tip[0] + d * 0.48, y, tip[2] + 0.08), 0.258, "iron", 10)


def wellington(m):
    hull(m, 83.24, 10.05, 3.54, "white", "deck")
    cabin(m, -3, 3.59, 39, 7.44, 2.52, "white")
    cabin(m, 9, 6.28, 12.76, 8.34, 2.61, "cream")
    cabin(m, 10, 8.94, 8, 6.17, 2.1, "white")
    funnel(m, -3, 6.19, 1.69, 8.51, "sand")
    for s in SIDES:
        gig(m, -13, 4.14 * s, 6.68)
        rail(m, (-21, 3.68 * s, 6.19), (2, 3.68 * s, 6.19), 0.97, "cream")
        rod(m, (4, 3.61 * s, 6.09), (4, s * 0.07, 19.93), 0.065, "iron")
        for i in range(7):
            x = -32.93 + i * 1.72
            rod(m, (x, s * 2.53, 3.59), (x, s * 2.53, 6.31), 0.055, "cream")
        rod(m, (29, s * 2.61, 3.51), (28, s * 2.32, 4.64), 0.25, "iron")
    m.box(-27.67, 0, 6.15, 11.55, 5.63, 0.32, "white", 0.22)
    for x, z, h in ((3.83, 8.79, 22.64), (-19, 6, 16.33)):
        m.beam((x, 0, z), (x, 0, h), 0.264, "sand", 8, 0.119)
        for k in (0, 1):
            w = 3.61 - 1.11 * k
            rod(m, (x, -w, h - 5 + k * 3), (x, w, h - 5 + k * 3), 0.084, "white")
            for s in SIDES:
                rod(m, (x, s * w, h - 5 + k * 3), (x, 0.071 * s, h - 2 + k * 2), 0.043, "iron")
    rod(m, (-19, 0, 16.31), (3.83, 0, 22.61), 0.051, "iron")
    for x in (-37, 38):
        rod(m, (x, 0, 3.42), (x, 0, 9.13), 0.089, "white")
    lathe(m, 23, 0, [(3.51, 1.39), (4.36, 1.31), (4.47, 1.59)], "lead", 12)
    m.box(23, 0, 4.41, 2.07, 2.44, 1.49, "mist", 0.29)
    rod(m, (23, 0, 5.2), (27.24, 0, 6.43), 0.159, "slate", 8)


def tattershall(m):
    hull(m, 63.31, 10.01, 2.58, "navy", "deck")
    cabin(m, -1, 2.64, 38.67, 8.31, 2.47, "cream")
    cabin(m, 7, 5.13, 5.87, 8.51, 2.19, "umber")
    funnel(m, -2.61, 5.2, 1.63, 7.41, "gold")
    for s in SIDES:
        # Paddle boxes with fanlight spokes and a curved rubbing strip.
        arc = [(3.94 * math.cos(j * math.pi / 20), 1.27 + 3.94 * math.sin(j * math.pi / 20)) for j in range(21)]
        slab_y(m, arc, 4.01 * s, 7.81 * s, "white")
        for a, b in zip(arc, arc[1:]):
            rod(m, (a[0], s * 7.84, a[1]), (b[0], s * 7.84, b[1]), 0.107, "red", 6)
        for i in range(15):
            angle = (i + 1) * math.pi / 16
            u, v = math.cos(angle), math.sin(angle)
            rod(m, (u * 0.98, 7.82 * s, 1.26 + v * 0.98), (u * 3.51, 7.82 * s, 1.26 + 3.51 * v), 0.129, "navy", 6)
        rod(m, (0, 7.68 * s, 1.27), (0, s * 7.96, 1.27), 0.86, "gold", 16)
        rail(m, (-19.89, s * 4.04, 5.17), (18.23, s * 4.04, 5.17), 1.11, "white")
        for j in range(9):
            x = -17.11 + 2.01 * j
            rod(m, (x, s * 3.81, 5.19), (x, s * 3.81, 7.38), 0.079, "white")
        for j in range(11):
            x = -16.81 + 1.47 * j
            rod(m, (x, s * 3.79, 7.28), (x, s * 3.79, 6.98), 0.104, "light", 8)
    m.rectangular(-9.13, 0, [(7.21, 17.41, 8.01), (7.81, 17.38, 0.36)], "wine")
    for x in (-23, 21):
        m.beam((x, 0, 2.59), (x, 0, 13.98), 0.22, "cream", 8, 0.097)
        rod(m, (x, -3, 11.62), (x, 3, 11.62), 0.09, "cream")
        for s in SIDES:
            rod(m, (x, s * 3, 11.63), (x, 0.063 * s, 13.77), 0.036, "iron")
            rod(m, (x, 0, 12.51), (x, s * 3.51, 2.59), 0.051, "iron")


def hinde(m):
    hull(m, 32, 8.08, 3.32, "umber", "deck")
    for x, z, w, d in ((-10.61, 3.34, 9.23, 6.93), (-12.2, 5.53, 6.31, 6.44), (10, 3.33, 6.59, 5.7)):
        cabin(m, x, z, w, d, 2.19, "umber")
        for s in SIDES:
            rail(m, (x - w * 0.44, s * d / 2, z + 2.25), (x + w * 0.44, s * d / 2, z + 2.25), 0.88, "sand")
            for i in range(12):
                u = x + w * (i / 12 - 0.5)
                slab_y(
                    m,
                    [(u, z + 0.11), (u + w * 0.079, z + 0.11), (u + w * 0.04, z + 0.79)],
                    s * (d / 2 - 0.23),
                    s * (d / 2 + 0.116),
                    ("red", "jade", "gold")[i % 3],
                )
    for s in SIDES:
        for i in range(-4, 5):
            x = i * 2.37
            y = s * (4.02 - 0.007 * x * x)
            m.box(x, y, 1.51, 1.08, 0.72, 0.92, "iron")
            m.box(x, y, 2.39, 1.28, 1.16, 0.17, "wine")
            rod(m, (x, y - 0.28 * s, 2.06), (x, y + 0.91 * s, 2.19), 0.169, "bronze", 8)
        for z in (1.13, 2.97):
            for x1, x2 in ((-11, -6), (-6, 4), (4, 10)):
                rod(m, (x1, s * (4.19 - 0.006 * x1 * x1), z), (x2, s * (4.19 - 0.006 * x2 * x2), z), 0.12, "gold", 6)
    # Furled canvas, fighting tops, shrouds, ratlines and stays.
    for x, h in ((-10, 17.73), (-1, 25.89), (8, 21.14)):
        m.beam((x, 0, 3.17), (x, 0, h), 0.353, "umber", 10, 0.119)
        z = h * 0.676
        lathe(m, x, 0, [(z - 0.65, 0.4), (z, 1.04), (z + 0.74, 1.12)], "soot", 12)
        for s in SIDES:
            for j in range(-2, 3):
                rod(m, (x + j * 0.71, 3.23 * s, 3.24), (x + j * 0.11, s * 0.63, z), 0.039, "iron")
            for j in range(1, 20):
                f = j / 20
                y = s * (3.23 - 2.6 * f)
                r = 1.42 - 1.2 * f
                rod(m, (x - r, y, 3.24 + (z - 3.24) * f), (x + r, y, 3.24 + (z - 3.24) * f), 0.024, "soot")
        for f in (0.56, 0.84):
            w = h * (1.17 - f) * 0.41
            rod(m, (x + 0.19, -w, h * f), (x + 0.19, w, h * f), 0.151, "stock", 8)
            for s in SIDES:
                rod(m, (x + 0.19, s * w, h * f), (x, 0.071 * s, h * (f + 0.145)), 0.044, "iron")
            for j in range(8):
                rod(
                    m,
                    (x + 0.19, 0.04 + w * (j / 4 - 1), h * f - 0.164),
                    (x + 0.19, w * ((j + 1) / 4 - 1) - 0.047, h * f - 0.19),
                    0.22,
                    "cream",
                    8,
                )
        slab_y(m, [(x, h - 0.97), (x, h - 0.06), (x - 3.66, h - 0.55)], -0.073, 0.066, "wine")
    rod(m, (12, 0, 4.62), (21.72, 0, 8.48), 0.243, "umber", 8)
    for a, b in (((-10, 0, 17.64), (-1, 0, 25.61)), ((-1, 0, 25.61), (8, 0, 21.11)), ((8, 0, 21.11), (21.71, 0, 8.49))):
        rod(m, a, b, 0.059, "iron")


def blackfriars(m):
    # A canted oval shell whose waist, shoulders and crown are different ellipses.
    levels = [
        (0, 13, 9, 3),
        (10, 15, 10, 3),
        (55, 20, 13, 1),
        (107, 25, 16, -1.2),
        (138, 26, 17, -0.37),
        (156, 24, 16, 1.52),
        (164, 21, 14, 2.4),
    ]

    def ring(z, extra=0):
        for a, b in zip(levels, levels[1:]):
            if z <= b[0]:
                f = (z - a[0]) / (b[0] - a[0])
                u, v, x = [p + (q - p) * f for p, q in zip(a[1:], b[1:])]
                return [
                    (x + (u + extra) * math.cos(t), (v + extra) * math.sin(t), z) for t in (math.tau * j / 40 for j in range(40))
                ]

    m.box(0, 0, -1.53, 31, 20, 9.43, "teal", 3, True)
    solid(m, [ring(z) for z, *_ in levels], "ocean", True)
    for j in range(49):
        z = 6.31 + j * 3.18
        solid(m, [ring(z, 0.138), ring(z + 0.36, 0.138)], "sky" if j % 4 else "silver", True)
    for j in range(40):
        points = [ring(z, 0.19)[j] for z, *_ in levels]
        for a, b in zip(points, points[1:]):
            rod(m, a, b, 0.155, "silver" if j % 5 == 0 else "teal", 6)
    for j in range(10):
        theta = j * math.pi / 5
        rod(
            m,
            (17.1 * math.cos(theta), 11.38 * math.sin(theta), -0.79),
            (14 * math.cos(theta), 9.78 * math.sin(theta), 9.5),
            0.44,
            "silver",
            8,
        )
    solid(m, [ring(161, 0.27), ring(163.9, 0.27)], "teal")
    m.box(0, 0, 163.7, 21.64, 12.41, 1.6, "lead", 1.3)


def mary_axe(m):
    # Arched end walls and parallel fins folded over the roof.
    arc = [(24.01 * math.cos(j * math.pi / 26), 58 + 32.5 * math.sin(j * math.pi / 26)) for j in range(27)]
    section = [(19.8, -1.34), (24.01, 33)] + arc + [(-24.01, 33), (-19.8, -1.34)]
    slab_y(m, section, -20.47, 20.47, "ocean")
    for j in range(23):
        y = (j - 11) * 1.84
        for a, b in zip(section, section[1:]):
            rod(m, (a[0], y, a[1]), (b[0], y, b[1]), 0.32, "soot", 6)
    for s in SIDES:
        for i in range(-10, 11):
            x = i * 2.15
            height = 58 + 32.5 * math.sqrt(1 - (x / 24.01) ** 2)
            m.box(
                x, s * 20.52, 17.92 if abs(i) == 10 else -0.88, 0.19, 0.39, height - (17.92 if abs(i) == 10 else -0.88), "silver"
            )
        for i in range(21):
            z = 5.41 + 4.03 * i
            w = 19.8 + min(1, z / 33) * 4.21 if z <= 58 else 24.01 * math.sqrt(1 - ((z - 58) / 32.5) ** 2)
            m.box(0, s * 20.46, z, 2 * w + 0.15, 0.52, 0.38, "teal")
        m.box(0, s * 20.61, 4.82, 19, 3.54, 0.56, "silver", 0.37)
        for j in (-1, 0, 1):
            m.box(j * 5.82, s * 20.51, 0.1, 5.23, 0.71, 4.81, "glass", 0.25, True)


def helens(m):
    # Deep perimeter columns and projecting mechanical bands on the former CU tower.
    m.box(0, 0, -1.12, 26, 26, 119.21, "glass", 0.14, True)
    m.box(0, 0, 6.51, 33.6, 33.6, 108.23, "teal", 0.32, True)
    for i in range(4):
        start = len(m.verts)
        for j in range(-8, 9):
            m.box(1.95 * j, -16.79, 6.64, 0.15, 0.41, 107.81, "silver")
        for j in range(28):
            m.box(0, -16.82, 7.89 + j * 3.92, 33.49, 0.62, 0.51, "lead")
        for j in range(-2, 3):
            m.box(7.21 * j, -17.42, -0.57, 0.82, 2.11, 118.19, "limestone", 0.14)
        for z in (6.14, 56.84, 112.52):
            m.box(0, -17.01, z, 34.34, 1.47, 4.16, "silver")
            for j in range(6):
                m.box(0, -17.72, z + 0.21 + j * 0.66, 34.52, 0.39, 0.25, "slate")
        turn(m, start, 0, 0, math.cos(i * math.pi / 2), math.sin(i * math.pi / 2))


def shard_place(m):
    # Three faceted wings with inset winter gardens wrapping the central spine.
    m.box(0, 0, -1.36, 20, 24, 96.14, "teal", 0.6, True)
    for j, (cx, cy, w, d, top, ang) in enumerate(((0, 12, 30, 12, 96, 0), (2, -9, 29, 13, 92, 0.29), (-13, 4, 10, 16, 89, 0.06))):
        start = len(m.verts)
        m.box(0, 0, -1.21 - j * 0.069, w, d, top + 1.23 + j * 0.069, "ocean" if j != 2 else "blue", 0.39, True)
        corners = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        solid(
            m,
            [[(x * 1.005, y * 1.005, top - 0.53) for x, y in corners], [(x, y, top + 1.39 + x * 0.084) for x, y in corners]],
            "sky",
            True,
        )
        for side in SIDES:
            for i in range(15):
                m.box((i - 7) * w / 15, side * d / 2, 0.12, 0.142, 0.394, top - 0.31, "silver")
            for i in range(7):
                m.box(side * w / 2, (i - 3) * d / 7, 0.18, 0.371, 0.159, top - 0.51, "lead")
            for i in range(26):
                z = 5.82 + i * (top - 6) / 26
                m.box(0, side * (d / 2 + 0.103), z, w - 0.46, 0.36, 0.19, "teal")
                m.box(side * (w / 2 + 0.128), 0, z + 0.073, 0.43, d - 0.58, 0.27, "sky")
        turn(m, start, cx, cy, math.cos(ang), math.sin(ang))
    for j in range(23):
        m.box(13.71, 0.64, 9.3 + 3.45 * j, 6.7, 11.31, 0.53, "silver", 0.31)
        m.box(16.81, 0.68, 9.72 + 3.45 * j, 0.23, 10.82, 1.41, "sky", sheen=True)


SITES = json.loads((Path(__file__).resolve().parents[2] / "game/assets/manifest/heritage.json").read_bytes())["assets"]
BUILDERS = {
    "hms-belfast": belfast,
    "hqs-wellington": wellington,
    "tattershall-castle": tattershall,
    "golden-hinde": hinde,
    "one-blackfriars": blackfriars,
    "seventy-st-mary-axe": mary_axe,
    "st-helens-tower": helens,
    "shard-place": shard_place,
}
FINISHES = PALETTE | {"mist": "b9c9d0", "deck": "92765b", "ocean": "497a92", "teal": "225069"}


def model(name, site):
    m = KitMesh()
    BUILDERS[name](m)
    m.verts = [(x, y, z + site["ground"]) for x, y, z in m.verts]
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("River", 0.75, 0.035)
    MATERIALS[True] = make_material("River Glass", 0.28, 0.04)
    for name, value in FINISHES.items():
        COLORS[name] = tuple(linear(int(value[i : i + 2], 16) / 255) for i in (0, 2, 4))
    for row in SITES:
        name, site = row["name"], row.get("site")
        if name in BUILDERS:
            export(name, model(name, site), 36000, site["bearing"])
