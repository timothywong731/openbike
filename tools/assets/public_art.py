"""Street sculpture, fountains and commemorative plaques. Local metres, front towards -Y."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from _lettering import inscription
from city_details import figure
from city_landmarks import solid, arcade, export, lathe, rod, slab_y
from district_landmarks import PALETTE, arch, pediment
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

D, L = "patina", "verdigris"
SIDES = (-1, 1)


def boss(m, x, y, z, r, depth, color):
    rod(m, (x, y + depth, z), (x, y, z), r, color, 24)


def ring(m, x, y, z, r, wire, color, spokes=0):
    for i in range(24):
        a, b = math.tau * i / 24, math.tau * (i + 1) / 24
        rod(
            m,
            (x + r * math.cos(a), y, z + r * math.sin(a)),
            (x + r * math.cos(b), y, z + r * math.sin(b)),
            wire,
            color,
            7,
        )
        if spokes and i % (24 // spokes) == 0:
            rod(
                m,
                (x + 0.023 * math.cos(a), y, z + 0.023 * math.sin(a)),
                (x + 1.22 * r * math.cos(a), y, z + 1.22 * r * math.sin(a)),
                wire * 0.79,
                color,
                8,
            )


def plaque(m, label, z):
    color = "wine" if label[1] == "CABLE ST" else "enamel"
    boss(m, 0, -0.8, z, 0.526, 1.04, "iron")
    boss(m, 0, -0.88, z, 0.644, 0.156, "white")
    boss(m, 0, -0.901, z, 0.618, 0.068, color)
    ring(m, 0, -0.907, z, 0.578, 0.014, "white")
    for s in SIDES:
        boss(m, s * 0.54, -0.933, z, 0.017, 0.041, "gold")
        for j in range(3):
            rod(
                m,
                (s * (0.116 + j * 0.067), -0.91, z + 0.364),
                (s * (0.08 + j * 0.069), -0.91, z + 0.408),
                0.009,
                "white",
                6,
            )
    # Small enamel emblems above the names.
    top = z + 0.396
    mark = label[1]
    if mark == "LOVELACE":
        ring(m, 0, -0.919, top, 0.061, 0.012, "white", 8)
    elif mark in ("JEROME", "TURNER"):
        slab_y(
            m,
            [(-0.09, top - 0.026), (0.084, top - 0.026), (0.048, top - 0.062), (-0.052, top - 0.062)],
            -0.926,
            -0.892,
            "white",
        )
        slab_y(m, [(-0.041, top - 0.012), (0.047, top - 0.012), (-0.041, top + 0.085)], -0.931, -0.889, "white")
    elif mark == "BELL":
        ring(m, 0, -0.918, top, 0.073, 0.009, "white")
        for s in SIDES:
            slab_y(
                m,
                [(-0.024, top + 0.004 * s), (0.024, top + 0.004 * s), (0.029 * s, top + 0.089 * s)],
                -0.93,
                -0.886,
                "white",
            )
    elif mark in ("FORSTER", "FIELDING", "MILTON"):
        for s in SIDES:
            slab_y(
                m,
                [(s * 0.009, top - 0.048), (s * 0.082, top - 0.031), (s * 0.082, top + 0.043), (s * 0.009, top + 0.023)],
                -0.924,
                -0.892,
                "white",
            )
    elif mark == "WELLS":
        boss(m, 0, -0.927, top, 0.052, 0.054, "white")
        rod(m, (-0.094, -0.936, top - 0.029), (0.094, -0.936, top + 0.029), 0.012, "white", 7)
    else:
        for i in range(5):
            a = math.tau * i / 5
            m.beam((0, -0.91, top), (0.066 * math.sin(a), -0.913, top + 0.066 * math.cos(a)), 0.013, "white", 7, 0.024)
        boss(m, 0, -0.948, top, 0.026, 0.057, color)
    for words, dz, span, cap in zip(label, (0.183, -0.029, -0.27), (0.982, 1.045, 0.937), (0.151, 0.178, 0.113)):
        inscription(m, words, span, -0.903, z + dz, "white", cap=cap, font="roman" if words == "TRAVELLER" else "sans")
    for j in range(3):
        boss(m, (j - 1) * 0.063, -0.926, z - 0.41, 0.014, 0.036, "white")


def pedestal(m, w, h, title, stone="limestone"):
    for z, width, top, c in [
        (-0.66, 1.38, 0.13, "flint"),
        (0.095, 1.27, 0.232, stone),
        (0.19, 1.14, 0.322, "sand"),
        (0.292, 1, h - 0.127, stone),
        (h - 0.19, 1.069, h - 0.09, "flint"),
        (h - 0.114, 1.18, h, stone),
    ]:
        m.box(0, 0, z, w * width, w * width * 0.83, top - z, c, 0.054)
    if title:
        cy = -0.415 * w
        mid = h * 0.5 + 0.092
        m.box(0, cy, mid - 0.158, w * 0.889, 0.069, 0.316, "bronze", 0.019)
        m.box(0, cy - 0.039, mid - 0.138, w * 0.855, 0.047, 0.276, D, 0.013)
        inscription(m, title, w * 0.79, cy - 0.064, mid, "light", cap=0.167)


def dog(m, x, y, z, size, color):
    start = len(m.verts)
    for s in SIDES:
        for j in SIDES:
            rod(m, (0.13 * s, 0.215 * j, 0.015), (0.121 * s, 0.18 * j, 0.413), 0.064, color, 7)
            m.box(0.13 * s, 0.215 * j - 0.03, 0, 0.135, 0.21, 0.076, color, 0.036)
        rod(m, (s * 0.117, -0.31, 0.739), (s * 0.183, -0.297, 0.858), 0.063, color, 6)
        boss(m, s * 0.072, -0.452, 0.696, 0.026, 0.102, "black")
    rod(m, (0, 0.279, 0.404), (0, -0.234, 0.438), 0.201, color, 11)
    rod(m, (0, 0.218, 0.453), (0, 0.478, 0.747), 0.041, color, 7)
    lathe(m, 0, -0.271, [(0.393, 0.156), (0.565, 0.134), (0.673, 0.191), (0.777, 0.151), (0.814, 0.067)], color, 10)
    boss(m, 0, -0.524, 0.617, 0.097, 0.224, color)
    boss(m, 0, -0.549, 0.652, 0.051, 0.056, "black")
    m.verts[start:] = [(x + u * size, y + v * size, z + w * size) for u, v, w in m.verts[start:]]


def portrait(m, key, z, y, metal, relief):
    lathe(
        m,
        0,
        y,
        [(z - 0.168, 0.094), (z - 0.028, 0.081), (z + 0.028, 0.123), (z + 0.167, 0.146), (z + 0.25, 0.098)],
        metal,
        12,
    )
    m.beam((0, y - 0.123, z + 0.139), (0, y - 0.184, z + 0.068), 0.018, relief, 7, 0.035)
    rod(m, (-0.042, y - 0.118, z + 0.036), (0.042, y - 0.118, z + 0.034), 0.011, relief, 6)
    for s in SIDES:
        boss(m, s * 0.057, y - 0.141, z + 0.11, 0.017, 0.046, metal)
        rod(m, (s * 0.02, y - 0.137, z + 0.144), (s * 0.103, y - 0.093, z + 0.152), 0.011, relief, 6)
        rod(m, (s * 0.13, y, z + 0.065), (s * 0.139, y, z + 0.132), 0.028, metal, 7)
    lathe(m, 0, y + 0.016, [(z + 0.16, 0.148), (z + 0.224, 0.145), (z + 0.273, 0.088), (z + 0.282, 0.028)], relief, 12)
    long = key in ("wilde-head", "byron", "hogarth-chiswick", "john-donne", "victoria-kensington", "venus-fountain")
    for i in range(-5, 6):
        a = i * 0.437
        u, v = math.sin(a), math.cos(a)
        end = (-0.073 + 0.057 * math.cos(3 * a)) if long else 0.122 - 0.035 * v
        m.beam(
            (u * 0.094, y + v * 0.11, z + 0.226 + i * 0.004),
            (u * 0.147, y + v * 0.131, z + end + i * 0.004),
            0.058,
            relief,
            7,
            0.034,
        )
    if key in ("tyndale", "st-volodymyr", "rossetti-fountain", "samuel-plimsoll", "john-donne"):
        m.beam((0, y - 0.079, z + 0.019), (0, y - 0.133, z - 0.125), 0.089, relief, 10, 0.019)
        for s in SIDES:
            rod(m, (0, y - 0.15, z + 0.059), (0.093 * s, y - 0.106, z + 0.015), 0.018, relief, 7)
    if key in ("brunel", "in-pensioner", "john-newman", "tyndale", "st-volodymyr"):
        h = {"brunel": 0.286, "in-pensioner": 0.126, "st-volodymyr": 0.192}.get(key, 0.078)
        lathe(m, 0, y, [(z + 0.192, 0.206), (z + 0.22, 0.217), (z + 0.235, 0.146), (z + 0.23 + h, 0.158)], metal, 16)
        lathe(m, 0, y, [(z + 0.238, 0.153), (z + 0.268, 0.155)], relief, 16)
        if key == "in-pensioner":
            boss(m, 0, y - 0.164, z + 0.293, 0.034, 0.054, "gold")
    if key == "victoria-kensington":
        lathe(m, 0, y, [(z + 0.219, 0.127), (z + 0.29, 0.158), (z + 0.346, 0.072)], "gold", 10)
        for i in range(10):
            a = math.tau * i / 10
            rod(
                m,
                (0.13 * math.cos(a), y + 0.13 * math.sin(a), z + 0.256),
                (0.164 * math.cos(a), y + 0.164 * math.sin(a), z + 0.344),
                0.021,
                metal,
                6,
            )


def bronze(m, key, scale, base, *, bust=False):
    """Pose limbs relative to the hips so that seated figures meet both the seat and the footrest."""
    start = len(m.verts)
    stone = key in ("victoria-kensington", "john-newman")
    c, trim = ("limestone", "cream") if stone else (D, L)
    seated = key in ("byron", "brunel", "victoria-kensington")
    hip = 0.56 if seated else 0 if bust else 0.914
    y = 0.2 if seated else 0
    lathe(
        m,
        0,
        y,
        [(hip - 0.054, 0.221), (hip + 0.216, 0.177), (hip + 0.398, 0.247), (hip + 0.497, 0.216), (hip + 0.554, 0.089)],
        c,
        12,
    )
    portrait(m, key, hip + 0.604, y, c, trim)
    for s in SIDES:
        rod(m, (0, y - 0.183, hip + 0.241), (0.155 * s, y - 0.17, hip + 0.505), 0.039, trim, 6)
        if bust:
            rod(m, (s * 0.184, 0, 0.425), (s * 0.265, 0, 0.239), 0.096, c, 8)
            continue
        knee = (s * 0.133, -0.28 if seated else -0.058, 0.499)
        ankle = (s * 0.148, -0.24 + 0.092 * s if seated else 0.119 * s, 0.086)
        rod(m, (s * 0.1, y, hip), knee, 0.132, c, 10)
        rod(m, knee, ankle, 0.092, trim, 9)
        m.box(ankle[0], ankle[1] - 0.061, 0, 0.178, 0.327, 0.126, c, 0.044)
        elbow = (s * 0.337, y - 0.055, hip + 0.191)
        hand = (s * 0.187, y - 0.331, hip + 0.149)
        if key == "trajan" and s == 1:
            elbow = (0.457, -0.105, hip + 0.613)
            hand = (0.69, -0.242, hip + 0.754)
        if key == "helmsman":
            hand = (s * 0.298, -0.39, hip + 0.241)
        if key == "boy-david":
            hand = (s * 0.329, -0.17, hip - 0.104)
        if key == "st-volodymyr" and s < 0:
            hand = (-0.446, -0.218, hip + 0.424)
        if key == "fenner-brockway":
            hand = (-s * 0.15, -0.239, hip + 0.289 + s * 0.045)
        rod(m, (s * 0.18, y, hip + 0.428), elbow, 0.103, c, 9)
        rod(m, elbow, hand, 0.079, trim, 9)
        x1, y1, z1 = hand
        lathe(m, x1, y1, [(z1 - 0.079, 0.05), (z1, 0.083), (z1 + 0.064, 0.052)], c, 9)
    if bust:
        lathe(m, 0, 0, [(-0.09, 0.249), (0.059, 0.275), (0.085, 0.163), (0.221, 0.114)], trim, 16)
    elif seated:
        m.box(0, 0.24, -0.014, 0.667, 0.546, 0.542, c, 0.08)
        m.box(0, 0.467, 0.19, 0.691, 0.173, 0.89, trim, 0.038)
        if key == "byron":
            dog(m, -0.519, -0.115, -0.009, 1.12, c)
        if key == "brunel":
            rod(m, (-0.29, -0.163, 0.667), (0.39, -0.147, 0.734), 0.066, c, 10)
            for x in (-0.211, 0.327):
                rod(m, (x, -0.163, 0.662), (x + 0.028, -0.162, 0.689), 0.073, trim, 10)
        if stone:
            lathe(m, 0, -0.096, [(0.014, 0.426), (0.512, 0.351), (0.799, 0.213)], c, 14)
            rod(m, (0.174, -0.151, 0.092), (0.213, -0.167, 1.187), 0.022, "gold", 8)
            boss(m, 0.208, -0.201, 1.159, 0.053, 0.083, "gold")
    elif key in ("st-volodymyr", "john-newman", "tyndale", "in-pensioner"):
        low = 0.312 if key == "in-pensioner" else 0.053
        lathe(m, 0, 0, [(low, 0.342), (0.512, 0.29), (1.24, 0.177)], c, 14)
        for j in range(13):
            a = j * math.tau / 13
            rod(
                m,
                (0.324 * math.sin(a), 0.324 * math.cos(a), low + 0.026),
                (0.183 * math.sin(a + 0.245), 0.183 * math.cos(a + 0.245), 1.121),
                0.031,
                trim,
                6,
            )
        if key == "st-volodymyr":
            rod(m, (-0.443, -0.223, 0.012), (-0.443, -0.223, 2.18), 0.038, "bronze", 8)
            rod(m, (-0.644, -0.223, 1.937), (-0.241, -0.223, 1.937), 0.036, "gold", 8)
        elif key == "in-pensioner":
            rod(m, (-0.19, -0.32, 0.006), (-0.191, -0.331, 1.103), 0.023, "bronze", 8)
            for i in range(4):
                boss(m, 0.041 + i * 0.043, -0.218, 1.297, 0.019, 0.135, "gold")
        else:
            for s in SIDES:
                m.box(0.108 * s, -0.304, 0.996, 0.213, 0.117, 0.305, trim, 0.019)
                m.box(0.111 * s, -0.365, 1.019, 0.192, 0.032, 0.254, "sand")
                for i in range(5):
                    m.box(0.112 * s, -0.383, 1.05 + i * 0.042, 0.139, 0.014, 0.008, "bronze")
            if key == "tyndale":
                m.box(-0.456, 0.09, -0.019, 0.32, 0.412, 0.705, c, 0.023)
                for i in range(4):
                    m.box(-0.427, 0.059, 0.67 + i * 0.089, 0.376, 0.439, 0.096, trim if i % 2 else c, 0.017)
    elif key == "helmsman":
        ring(m, 0, -0.414, 1.091, 0.318, 0.041, "bronze", 8)
        rod(m, (0, -0.414, -0.029), (0, -0.414, 1.104), 0.058, c, 9)
        boss(m, 0, -0.482, 1.091, 0.083, 0.15, trim)
    elif key == "hogarth-chiswick":
        dog(m, 0.394, -0.128, -0.012, 0.636, c)
        boss(m, 0.113, -0.394, 1.053, 0.168, 0.092, trim)
        for i in range(4):
            rod(
                m,
                (-0.202 - i * 0.009, -0.343 - i * 0.004, 0.875 + i * 0.018),
                (-0.194 - i * 0.044, -0.329, 1.34 + 0.041 * i),
                0.014,
                "bronze",
                6,
            )
    elif key == "trajan":
        for i in range(16):
            a = i * math.tau / 16
            rod(
                m,
                (0.188 * math.sin(a), 0.188 * math.cos(a), 1.106),
                (0.315 * math.sin(a), 0.315 * math.cos(a), 0.673),
                0.051,
                trim,
                6,
            )
        lathe(m, 0, 0, [(0.989, 0.241), (1.074, 0.243)], "bronze", 16)
        boss(m, 0, -0.246, 1.33, 0.092, 0.13, "bronze")
    elif key == "boy-david":
        rod(m, (0.322, -0.176, 0.621), (0.322, -0.176, 0.943), 0.04, "bronze", 8)
        rod(m, (0.194, -0.176, 0.906), (0.46, -0.176, 0.906), 0.026, "bronze", 8)
        m.beam((0.321, -0.176, 0.919), (0.262, -0.197, 1.738), 0.055, trim, 6, 0.007)
    m.verts[start:] = [(x * scale, y * scale, base + z * scale) for x, y, z in m.verts[start:]]


def cannon(m):
    m.box(0, 0, -0.55, 3.54, 1.81, 0.673, "flint", 0.065)
    for s in SIDES:
        y = s * 0.43
        slab_y(
            m,
            [(-0.872, 0.296), (0.951, 0.296), (0.887, 0.621), (0.391, 0.716), (0.218, 1.043), (-0.789, 1.043)],
            y - 0.085,
            y + 0.085,
            "umber",
        )
        for x in (-0.641, 0.688):
            boss(m, x, y - 0.096, 0.435, 0.047, 0.211, "iron")
            if s == 1:
                rod(m, (x, -0.641, 0.417), (x, 0.641, 0.417), 0.073, "black", 10)
            rod(m, (x, s * 0.514, 0.417), (x, s * 0.739, 0.417), 0.308, "bronze", 14)
            rod(m, (x, s * 0.717, 0.417), (x, s * 0.766, 0.417), 0.102, "iron", 12)
    rod(m, (-0.29, -0.557, 0.957), (-0.29, 0.557, 0.957), 0.128, "black", 10)
    m.beam((-0.97, 0, 0.961), (1.682, 0, 1.219), 0.268, "iron", 16, 0.183)
    for i, x in enumerate((-0.939, -0.836, -0.491, 0.146, 0.237, 1.486, 1.632)):
        z = 1.056 + x * 0.097
        rod(m, (x - 0.045, 0, z - 0.004), (x + 0.045, 0, z + 0.004), 0.299 - 0.032 * (x + 1), "black" if i % 2 else D, 16)
    rod(m, (1.631, 0, 1.214), (1.7, 0, 1.221), 0.123, "black", 16)
    rod(m, (-1.16, 0, 0.941), (-0.849, 0, 0.972), 0.115, "iron", 10)
    for j in range(3):
        lathe(m, -1.34, 0.27 * j - 0.26, [(0.095, 0.062), (0.221, 0.127), (0.311, 0.085), (0.34, 0.029)], "iron", 10)


def temple(m):
    slab_y(m, arcade(-2.41, 2.41, -0.66, 4.632, [(-1.32, 1.32, 2.291, 3.611)], 18), -0.506, 0.506, "limestone")
    for s in SIDES:
        for i in range(6):
            m.box(1.861 * s, 0, i * 0.37, 1.115, 1.147, 0.356, "sand" if i == 0 else "cream", 0.036)
        m.box(1.901 * s, 0, 2.196, 1.342, 1.31, 0.174, "sand", 0.043)
        m.box(2.29 * s, 0, 2.33, 0.429, 1.151, 2.256, "cream")
    for i in range(17):
        slab_y(
            m,
            [
                (r * math.cos(a), 2.291 + r * math.sin(a))
                for r, a in [
                    (1.317, (i + 0.023) * math.pi / 17),
                    (1.694, (i + 0.023) * math.pi / 17),
                    (1.694, (i + 0.977) * math.pi / 17),
                    (1.317, (i + 0.977) * math.pi / 17),
                ]
            ],
            -0.685 if i == 8 else -0.582,
            0.563,
            "sand" if i == 8 else "cream",
        )
    m.box(0, 0, 4.467, 5.25, 1.416, 0.286, "cream", 0.058)
    inscription(m, "TEMPLE STAIRS", 3.42, -0.512, 4.247, "bronze", cap=0.273)
    pediment(m, 0, -0.423, 4.691, 5.064, 0.974)
    boss(m, 0, -0.804, 5.069, 0.214, 0.276, "bronze")
    for s in SIDES:
        lathe(m, 2.234 * s, 0, [(4.701, 0.14), (4.859, 0.223), (5.014, 0.085)], "sand", 10)


def basin(m, x, y, z, r):
    lathe(m, x, y, [(z - r * 0.51, r * 0.35), (z - r * 0.25, r * 0.87), (z - 0.074, r), (z, r * 0.984)], "limestone", 20)
    lathe(m, x, y, [(z - 0.062, r * 0.923), (z + 0.012, r * 0.929)], "sky", 20, True)


def gothic(m, fountain):
    stone = "limestone" if fountain else "sand"
    lathe(
        m,
        0,
        0,
        [
            (-0.65, 1.6),
            (0.2, 1.6),
            (0.253, 1.34),
            (0.416, 1.34),
            (0.467, 1.17),
            (1.564, 1.17),
            (1.609, 1.262),
            (1.774, 1.262),
        ],
        stone,
    )
    if fountain:
        for s in SIDES:
            lathe(m, 0, s * 1.314, [(0.19, 0.374), (0.313, 0.356), (0.726, 0.221), (0.923, 0.344)], "stone-pink")
            basin(m, 0, s * 1.314, 1.063, 0.545)
            rod(m, (0, s * 1.008, 1.369), (0, s * 1.311, 1.369), 0.055, "bronze", 10)
            rod(m, (0, s * 1.29, 1.379), (0, s * 1.29, 1.263), 0.05, "gold", 8)
    else:
        lathe(
            m,
            0,
            0,
            [(1.64, 0.752), (1.866, 0.798), (2.016, 0.624), (6.641, 0.475), (6.754, 0.692), (6.963, 0.713)],
            "stone-pink",
            16,
        )
        inscription(m, "WESTMINSTER", 0.986, -1.084, 1.141, "bronze", cap=0.172)
        inscription(m, "SCHOLARS", 0.948, -1.086, 0.837, "bronze", cap=0.161)
    z = 1.73 if fountain else 6.91
    lathe(
        m,
        0,
        0,
        [
            (z - 0.129, 0.954),
            (z + 0.064, 0.99),
            (z + 0.137, 0.633),
            (z + 2.139, 0.619),
            (z + 2.298, 0.873),
            (z + 2.466, 0.856),
        ],
        stone,
    )
    for j in range(8):
        a = (j + 0.5) * math.pi / 4
        x, y = 0.842 * math.cos(a), 0.842 * math.sin(a)
        lathe(
            m,
            x,
            y,
            [
                (z, 0.142),
                (z + 0.331, 0.126),
                (z + 0.422, 0.093),
                (z + 1.843, 0.093),
                (z + 1.955, 0.148),
                (z + 2.513, 0.136),
                (z + 3.309, 0.019),
            ],
            "cream",
        )
        for k in range(3):
            r = 0.141 - k * 0.027
            lathe(m, x, y, [(z + 2.52 + 0.187 * k, r), (z + 2.58 + 0.187 * k, r * 1.19)], "sand")
    for s in SIDES:
        figure(m, 0, s * 0.723, z + 0.086, 0.869, "art" if s == 1 else "science")
    for i in range(4):
        a = i * math.pi / 2
        for s in SIDES:
            rod(
                m,
                (s * 0.392 * math.cos(a) + 0.756 * math.sin(a), s * 0.392 * math.sin(a) - 0.756 * math.cos(a), z + 1.701),
                (0.796 * math.sin(a), -0.796 * math.cos(a), z + 2.369),
                0.074,
                "cream",
                7,
            )
    top = z + (5.717 if fountain else 6.382)
    lathe(
        m,
        0,
        0,
        [(z + 2.384, 0.721), (z + 2.571, 0.774), (top - 0.99, 0.116), (top - 0.837, 0.141), (top - 0.711, 0.074)],
        stone,
    )
    for j in range(8):
        a = (j + 0.5) * math.pi / 4
        rod(
            m,
            (0.771 * math.sin(a), 0.771 * math.cos(a), z + 2.488),
            (0.123 * math.sin(a), 0.123 * math.cos(a), top - 0.98),
            0.047,
            "cream",
            6,
        )
    rod(m, (0, 0, top - 0.882), (0, 0, top), 0.064, "bronze", 8)
    rod(m, (-0.277, 0, top - 0.267), (0.277, 0, top - 0.267), 0.059, "bronze", 8)


def wreath(m, x, y, z, r):
    ring(m, x, y, z, r, 0.053, D)
    for i in range(20):
        a = i * math.tau / 20
        p = x + r * math.cos(a)
        q = z + r * math.sin(a)
        m.beam(
            (p, y, q), (p + 0.108 * math.cos(a + 0.954), y - 0.058, q + 0.108 * math.sin(a + 0.954)), 0.048, L, 7, 0.011
        )
        if i % 4 == 0:
            boss(m, p, y - 0.086, q, 0.046, 0.069, "red")


def memorial(m, key):
    if key == "falklands-memorial":
        lathe(
            m,
            0,
            0,
            [
                (-0.66, 1.443),
                (0.221, 1.443),
                (0.262, 1.251),
                (0.41, 1.251),
                (0.48, 0.949),
                (0.822, 0.949),
                (0.891, 1.022),
            ],
            "flint",
            32,
        )
        lathe(m, 0, 0, [(0.843, 0.972), (0.949, 0.963)], "limestone", 32)
        for i in range(48):
            a = math.tau * i / 48
            end = 0.221 if i % 6 == 0 else 0.704
            rod(
                m,
                (end * math.cos(a), end * math.sin(a), 0.945),
                (0.944 * math.cos(a), 0.944 * math.sin(a), 0.945),
                0.018 if i % 6 else 0.039,
                "bronze",
                7,
            )
        slab_y(m, [(-0.611, 0.917), (0.591, 0.917), (0.587, 2.38)], -0.049, 0.049, D)
        inscription(m, "FALKLANDS", 1.318, -0.955, 0.655, "gold", cap=0.178)
        m.box(0, -0.871, 0.504, 1.5, 0.136, 0.303, D, 0.014)
    elif key == "submarine-memorial":
        m.box(0, 0, -0.622, 5.832, 1.55, 0.987, "flint", 0.08)
        m.box(0, 0, 0.26, 5.188, 0.619, 2.844, "limestone", 0.06)
        m.box(0, 0, 3.015, 5.549, 0.871, 0.223, "sand", 0.073)
        m.box(0, -0.27, 0.691, 3.593, 0.297, 1.755, D, 0.04)
        for s in SIDES:
            m.box(2.16 * s, -0.297, 0.629, 0.639, 0.178, 2.116, D, 0.021)
            for i in range(13):
                m.box(2.16 * s, -0.388, 0.854 + 0.127 * i, 0.41, 0.026, 0.021, "bronze")
            wreath(m, s * 1.976, -0.401, 1.769, 0.269)
        for i in range(-2, 3):
            figure(m, i * 0.634, -0.443, 0.809, 0.757, "hill" if i % 2 else "soldier")
        for z in (0.816, 2.253):
            rod(m, (-1.705, -0.412, z), (1.705, -0.412, z), 0.075, L, 10)
        inscription(m, "SUBMARINERS", 3.185, -0.321, 2.726, D, cap=0.267)
    elif key == "hammersmith-memorial":
        pedestal(m, 1.622, 3.319, "VICTORY")
        wreath(m, 0, -0.688, 2.593, 0.379)
        figure(m, 0, 0, 3.299, 1.28, "angel")
        for s in SIDES:
            for i in range(9):
                m.beam(
                    (s * 0.19, 0.112 + i * 0.012, 4.782 - i * 0.038),
                    (s * (1.343 - i * 0.079), 0.435, 5.817 - i * 0.161),
                    0.108,
                    D if i % 2 else L,
                    7,
                    0.026,
                )
        wreath(m, 0.462, -0.339, 4.485, 0.253)
    elif key == "chiswick-memorial":
        pedestal(m, 2.195, 2.312, "CHISWICK")
        solid(
            m,
            [
                [(x * r, y * r, z) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
                for r, z in [(0.823, 2.214), (0.379, 7.672), (0.014, 8.291)]
            ],
            "limestone",
        )
        wreath(m, 0, -0.719, 3.261, 0.469)
    else:
        lime = key == "limehouse-memorial"
        w = 1.647 if lime else 2.19
        pedestal(m, w, 1.92, "LIMEHOUSE" if lime else "CHELSEA", "limestone" if lime else "sand")
        top = 5.918 if lime else 7.47
        slab_y(
            m,
            [(-0.536, 1.892), (0.536, 1.892), (0.201, 2.585), (0.173, top), (-0.173, top), (-0.201, 2.585)],
            -0.182,
            0.182,
            "cream",
        )
        m.box(0, 0, top - 1.159, 2.039, 0.415, 0.351, "limestone", 0.037)
        if lime:
            for i in range(11):
                x = 0.086 * (-1) ** i
                z = 2.67 + 0.277 * i
                rod(m, (x, -0.185, z), (-x, -0.184, z + 0.279), 0.029, "sand", 6)
                boss(m, x, -0.242, z, 0.069, 0.077, "sand")
                boss(m, x, -0.26, z, 0.027, 0.035, "flint")
        else:
            ring(m, 0, -0.09, top - 0.974, 0.642, 0.094, "sand")
            wreath(m, 0, -0.203, 2.673, 0.375)
            for i in SIDES:
                boss(m, 0.811 * i, -0.268, top - 0.989, 0.126, 0.112, "sand")


def fountain(m, key):
    if key == "venus-fountain":
        lathe(m, 0, 0, [(-0.661, 2.685), (0.169, 2.685), (0.214, 2.464), (0.427, 2.531), (0.49, 2.485)], "limestone", 32)
        lathe(m, 0, 0, [(0.461, 2.302), (0.498, 2.309)], "sky", 32, True)
        lathe(m, 0, 0, [(0.402, 0.788), (0.681, 0.621), (1.22, 0.37), (1.534, 0.398)], D, 12)
        basin(m, 0, 0, 1.672, 1.233)
        for i in range(12):
            a = i * math.pi / 6
            rod(
                m,
                (0.572 * math.sin(a), 0.572 * math.cos(a), 1.566),
                (1.32 * math.sin(a), 1.32 * math.cos(a), 1.449),
                0.038,
                "bronze",
                7,
            )
        bronze(m, key, 1.193, 1.668)
    elif key == "rossetti-fountain":
        m.box(0, 0, -0.667, 2.131, 0.981, 1.064, "flint", 0.04)
        arch(m, 0, 0.312, 0.238, 1.748, 2.962, 0.64, "flint")
        arch(m, 0, -0.273, 1.389, 1.225, 1.585, 0.182, D)
        arch(m, 0, -0.39, 1.467, 1.096, 1.391, 0.099, "lead")
        start = len(m.verts)
        bronze(m, key, 1.156, 1.596, bust=True)
        m.verts[start:] = [(x, y - 0.523, z) for x, y, z in m.verts[start:]]
        inscription(m, "ROSSETTI", 1.237, -0.342, 1.182, "light", cap=0.154)
        basin(m, 0, -0.487, 0.804, 0.636)
        boss(m, 0, -0.587, 1.007, 0.068, 0.302, "bronze")
    else:
        m.box(0, 0, -0.658, 2.649, 1.239, 0.876, "flint", 0.048)
        for s in SIDES:
            lathe(m, s * 0.751, 0, [(0.156, 0.264), (0.293, 0.253), (0.531, 0.195), (0.645, 0.265)], "stone-pink")
        m.box(0, 0, 0.553, 2.515, 1.113, 0.487, "stone-pink", 0.074)
        m.box(0, 0, 1.033, 2.261, 0.898, 0.027, "sky", 0.081)
        lathe(
            m,
            0,
            0.31,
            [
                (0.814, 0.229),
                (1.34, 0.192),
                (1.397, 0.23),
                (1.443, 0.139),
                (1.953, 0.114),
                (2.062, 0.172),
                (2.256, 0.038),
            ],
            D,
            12,
        )
        for s in SIDES:
            rod(m, (0, 0.301, 1.722), (0.508 * s, 0.259, 1.639), 0.057, "bronze", 8)
            rod(m, (0.493 * s, 0.253, 1.654), (0.494 * s, 0.251, 1.462), 0.051, D, 9)
            ring(m, s * 0.352, 0.249, 1.576, 0.254, 0.028, D)
        basin(m, 0, -0.642, 0.244, 0.381)
        inscription(m, "RSPCA", 1.438, -0.565, 0.804, "cream", cap=0.218)


def eagle(m):
    for i in range(7):
        a = math.tau * i / 7
        lathe(
            m,
            0.517 * math.cos(a),
            0.517 * math.sin(a),
            [(-1.46 + 0.039 * i, 0.651), (0.465 + 0.008 * i, 0.561), (0.831 + 0.23 * math.cos(3 * a), 0.118)],
            "flint" if i % 2 else "slate",
            7,
        )
    lathe(m, 0, 0, [(-0.254, 0.75), (0.749, 0.491), (1.504, 0.239), (1.689, 0.087)], "flint", 7)
    for s in SIDES:
        rod(m, (s * 0.133, 0, 1.419), (s * 0.158, -0.14, 1.931), 0.079, "bronze", 7)
        for j in range(3):
            rod(m, (s * 0.133, 0, 1.497), (s * (0.071 + 0.065 * j), -0.296, 1.346), 0.028, "bronze", 6)
        for i in range(13):
            m.beam(
                (s * 0.182, 0.044 + i * 0.028, 2.329 - i * 0.043),
                (s * (2.069 - 0.064 * i), 0.161 + i * 0.049, 3.381 - 0.068 * i - 0.006 * i * i),
                0.138 - 0.002 * i,
                D if i % 2 else L,
                8,
                0.029,
            )
        for j in range(6):
            m.beam(
                (s * 0.124, 0.047 - j * 0.016, 2.375 - j * 0.074),
                (s * (1.298 - 0.083 * j), -0.057 - 0.014 * j, 2.939 - j * 0.142),
                0.139 + 0.002 * j,
                L,
                9,
                0.035,
            )
    m.beam((0, -0.28, 2.338), (0, 0.843, 1.537), 0.356, D, 11, 0.166)
    rod(m, (0, -0.258, 2.263), (0, -0.393, 2.599), 0.206, L, 10)
    m.beam((0, -0.441, 2.604), (0, -0.839, 2.551), 0.102, "bronze", 8, 0.043)
    rod(m, (0, -0.826, 2.558), (0, -0.799, 2.432), 0.042, "bronze", 6)
    for s in SIDES:
        boss(m, s * 0.122, -0.552, 2.63, 0.036, 0.122, "gold")


STATUES = {
    # Pedestal width, height, figure scale, inscription
    "hogarth-chiswick": (1.044, 0.811, 1.135, "HOGARTH"),
    "st-volodymyr": (1.504, 1.923, 1.459, "VOLODYMYR"),
    "boy-david": (1.692, 1.914, 1.312, "DAVID"),
    "fenner-brockway": (1.118, 0.749, 1.132, "BROCKWAY"),
    "john-newman": (1.518, 1.942, 1.382, "NEWMAN"),
    "victoria-kensington": (2.477, 2.447, 1.69, "VICTORIA"),
    "helmsman": (1.226, 0.569, 1.195, ""),
    "in-pensioner": (0.964, 0.484, 1.061, ""),
    "byron": (2.441, 2.206, 1.788, "BYRON"),
    "trajan": (1.267, 1.183, 1.315, "TRAIANVS"),
    "brunel": (2.124, 1.685, 1.691, "BRUNEL"),
    "tyndale": (1.986, 2.282, 1.493, "TYNDALE"),
}
BUSTS = {
    "wilde-head": (1.054, 0.924, 1.972, "WILDE"),
    "samuel-plimsoll": (1.551, 2.341, 1.584, "PLIMSOLL"),
    "vaughan-williams": (1.738, 1.664, 1.363, "VAUGHAN WILLIAMS"),
    "john-donne": (1.133, 1.713, 1.296, "DONNE"),
}


def model(key, site):
    m = KitMesh()
    if "plaque" in site:
        plaque(m, site["plaque"], site.get("mount", 3.65))
    elif key in STATUES or key in BUSTS:
        w, h, scale, title = (STATUES | BUSTS)[key]
        pedestal(
            m,
            w,
            h,
            title,
            "stone-pink"
            if key in ("tyndale", "vaughan-williams", "byron")
            else "flint"
            if key in ("wilde-head", "trajan", "brunel")
            else "limestone",
        )
        bronze(m, key, scale, h - 0.016, bust=key in BUSTS)
        if key == "samuel-plimsoll":
            ring(m, 0, -0.669, 1.743, 0.236, 0.029, D)
            rod(m, (-0.367, -0.671, 1.743), (0.367, -0.671, 1.743), 0.029, D, 7)
            for s in SIDES:
                ring(m, s * 0.773, 0, 1.642, 0.481, 0.071, "bronze", 8)
        if key == "boy-david":
            for s in SIDES:
                m.box(1.686 * s, 0, -0.641, 1.394, 1.254, 1.659, "limestone", 0.056)
                rod(m, (1.686 * s, 0.038, 1.166), (1.686 * s, -0.727, 1.411), 0.123, D, 10)
                m.box(1.686 * s, 0, 0.936, 0.531, 0.605, 0.357, D, 0.069)
                wreath(m, 1.686 * s, -0.437, 1.286, 0.347)
    elif key == "iron-gun":
        cannon(m)
    elif key == "temple-stairs":
        temple(m)
    elif key in ("lawrence-fountain", "westminster-scholars"):
        gothic(m, key == "lawrence-fountain")
    elif key in ("venus-fountain", "rossetti-fountain", "rspca-richmond"):
        fountain(m, key)
    elif key == "japanese-eagle":
        eagle(m)
    elif key == "brown-dog":
        lathe(
            m,
            0,
            0,
            [(-0.682, 0.81), (0.201, 0.81), (0.32, 0.566), (1.049, 0.534), (1.128, 0.655), (1.218, 0.655)],
            "flint",
            16,
        )
        m.box(0, -0.47, 0.431, 0.843, 0.156, 0.472, D, 0.021)
        inscription(m, "BROWN", 0.729, -0.55, 0.769, "gold", cap=0.137)
        inscription(m, "DOG", 0.638, -0.55, 0.571, "gold", cap=0.129)
        dog(m, 0, 0, 1.204, 1.013, "bronze")
    elif key == "boat-race-stone":
        m.box(0, 0, -0.652, 1.846, 0.932, 0.827, "flint", 0.046)
        arch(m, 0, 0.283, 0.071, 1.372, 1.28, 0.615, "limestone")
        for words, z in [("UNIVERSITY", 0.756), ("BOAT RACE", 0.517), ("STONE", 0.307)]:
            inscription(m, words, 1.151, -0.337, z, "iron", cap=0.148)
        for s in SIDES:
            rod(m, (s * 0.224, -0.345, 0.917), (-s * 0.236, -0.345, 1.192), 0.022, "blue" if s == 1 else "navy", 6)
    elif key == "tyburn-tree":
        lathe(m, 0, 0, [(-0.681, 1.248), (0.211, 1.248), (0.254, 1.104)], "limestone", 32)
        lathe(m, 0, 0, [(0.223, 0.992), (0.267, 0.992)], D, 32)
        start = len(m.verts)
        for words, z in [("THE SITE OF", 0.259), ("TYBURN", 0), ("TREE", -0.244)]:
            inscription(m, words, 1.461, -0.269, z, "light", cap=0.193)
        m.verts[start:] = [(x, z, -y) for x, y, z in m.verts[start:]]
        for x, y in [(-0.575, -0.469), (0.575, -0.469), (0, 0.597)]:
            lathe(m, x, y, [(0.234, 0.137), (0.29, 0.135)], "gold", 12)
            lathe(m, x, y, [(0.281, 0.104), (0.303, 0.104)], L, 6)
    elif key == "aldgate-police":
        lathe(
            m,
            0,
            0,
            [
                (-0.63, 0.469),
                (0.171, 0.469),
                (0.213, 0.361),
                (0.362, 0.349),
                (0.428, 0.286),
                (1.167, 0.286),
                (1.233, 0.392),
            ],
            "enamel",
            4,
        )
        m.box(0, 0, 1.198, 0.596, 0.596, 0.756, "navy", 0.035)
        for s in SIDES:
            for j in SIDES:
                rod(m, (s * 0.276, j * 0.276, 1.219), (s * 0.276, j * 0.276, 2.023), 0.036, "enamel", 8)
        lathe(m, 0, 0, [(1.921, 0.497), (2.018, 0.497), (2.153, 0.151)], "enamel", 4)
        lathe(m, 0, 0, [(2.116, 0.115), (2.306, 0.103), (2.352, 0.058)], "sky", 12, True)
        m.box(0, -0.291, 1.313, 0.474, 0.075, 0.363, "enamel", 0.017)
        boss(m, 0.141, -0.372, 1.472, 0.036, 0.082, "bronze")
        inscription(m, "POLICE", 0.543, -0.303, 1.81, "white", cap=0.103, font="sans")
        for j in range(5):
            m.box((j - 2) * 0.07, -0.203, 0.523, 0.036, 0.039, 0.517, "navy")
    else:
        assert key in (
            "chiswick-memorial",
            "limehouse-memorial",
            "chelsea-memorial",
            "falklands-memorial",
            "submarine-memorial",
            "hammersmith-memorial",
        ), key
        memorial(m, key)
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("Memorial stone", 0.76, 0.045)
    MATERIALS[True] = make_material("Water", 0.28, 0.04)
    palette = PALETTE | {"patina": "293938", "verdigris": "54776b", "stone-pink": "b78173", "enamel": "1454a2"}
    for key, value in palette.items():
        COLORS[key] = tuple(linear(int(value[i : i + 2], 16) / 255) for i in (0, 2, 4))
    manifest = Path(__file__).resolve().parents[2] / "game/assets/manifest/heritage.json"
    for entry in json.loads(manifest.read_bytes())["assets"]:
        site = entry["site"]
        if "artNode" in site:
            name = entry["name"]
            m = model(name, site)
            m.verts = [(x, y, z + site["ground"]) for x, y, z in m.verts]
            export(name, m, 36000, site["bearing"])
