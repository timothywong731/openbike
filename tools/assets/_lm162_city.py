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
