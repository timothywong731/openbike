"""Shared bits of the 1.6.2 City landmark builders (tools/assets/city_*.py): their survey, winding and the export.

Each builder reads its entry in lm162_city_survey.json (_landmark_survey.py: OSM outline, EA LiDAR heights; x across, y along the
entry's bearing, z metres OD) and writes game/assets/models/landmarks/<name>.glb through city_landmarks.export, with two materials:
London Finish, and Heritage Window for the glazing (the faces built with sheen=True), so the panes light at night.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "lm162_city_survey.json").read_text(encoding="utf-8"))


def face(m, pts, hint, color, sheen=False):
    """One polygon, wound so its normal (right hand) agrees with hint."""
    n = [0.0, 0.0, 0.0]
    for (x1, y1, z1), (x2, y2, z2) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y1 - y2) * (z1 + z2)
        n[1] += (z1 - z2) * (x1 + x2)
        n[2] += (x1 - x2) * (y1 + y2)
    if sum(a * b for a, b in zip(n, hint)) < 0:
        pts = pts[::-1]
    m.add([tuple(p) for p in pts], [tuple(range(len(pts)))], color, sheen)


def turn(pts, deg):
    """Plan points turned deg anticlockwise about the frame's origin."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def turn_mesh(m, deg):
    """Every vertex of the KitMesh turned deg anticlockwise about the frame's origin (a model built square to its own walls)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m.verts = [(x * c - y * s, x * s + y * c, z) for x, y, z in m.verts]
    return m


def window(m, axis, face, out, c, w, z0, z1, surround, lights=2, transoms=1, rise=.6, arch=True, pane="lm-pane", sheen=True):
    """A window on a wall square to axis ('u': the wall at x = face, 'v': at y = face), out its outward sign: a stone surround 0.14 m
    wider, the pane 0.04 m proud of it (Heritage Window glass), mullions and transoms standing over the pane. arch: a pointed head
    rising rise x the width (0.5 is round); else square."""
    from city_landmarks import box, pointed, slab_x, slab_y
    a, b = c - w / 2, c + w / 2
    zs = z1 - rise * w if arch else z1
    slab = slab_y if axis == "v" else slab_x
    for d, n0, n1, color, gl in ((.14, -.06, .03, surround, False), (0, -.07, .05, pane, sheen)):
        head = list(reversed(pointed(a - d, b + d, zs, z1 + d, 3))) if arch else []
        pts = [(a - d, z0 - d), (b + d, z0 - d), (b + d, zs + (0 if arch else d))] + head + [(a - d, zs + (0 if arch else d))]
        lo, hi = sorted((face + out * n0, face + out * n1))
        slab(m, pts, lo, hi, color)
        if gl:
            m.finishes[-len(pts) - 2:] = [(color, True)] * (len(pts) + 2)

    def bar(s0, s1, h0, h1, d0=-.05, d1=.09):
        n0, n1 = sorted((face + out * d0, face + out * d1))
        if axis == "v":
            box(m, s0, s1, n0, n1, h0, h1, surround)
        else:
            box(m, n0, n1, s0, s1, h0, h1, surround)
    for i in range(1, lights):
        s = a + w * i / lights
        bar(s - .06, s + .06, z0 + .03, zs + .25 * (z1 - zs) if arch else z1 + .07)
    for j in range(1, transoms + 1):
        zt = z0 + (zs - z0) * j / (transoms + 1)
        bar(a + .05, b - .05, zt - .06, zt + .06, -.04, .075)


def pinnacle(m, x, y, z0, half, shaft, spire, color, tip=None):
    """A square pinnacle: its shaft, a pyramid spire and a small finial knob."""
    from city_landmarks import box, lathe
    box(m, x - half, x + half, y - half, y + half, z0, z0 + shaft, color)
    lathe(m, x, y, [(z0 + shaft - .02, half * 1.2 * math.sqrt(2)), (z0 + shaft + spire, .03)], color, 4)
    lathe(m, x, y, [(z0 + shaft + spire * .8, .001 + half * .35), (z0 + shaft + spire * 1.08, .02)], tip or color, 6)


def run(name, build, finish, budget=15000):
    """Build name from its survey entry and export it (Blender only)."""
    import bpy
    from city_landmarks import export
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in finish.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = SURVEY[name]
    export(name, build(p), budget, p["bearing"])
