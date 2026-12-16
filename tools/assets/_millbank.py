"""Shared helpers for the 1.6.2 Millbank landmarks (tools/assets/millbank_<name>.py, one standalone builder each), along the
chelsea-bridge-westminster ride.

Each builder reads its entry of lm162_millbank_survey.json (_landmark_survey.py with --route chelsea-bridge-westminster: the OSM
outline in the survey frame, x across and +y facing the ride, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh
in that frame (or in a frame turned from it, then turned back) and calls run(). Two materials: London Finish, and Heritage Window for
every pane. The window, column and plinth helpers are the borough group's (_borough_kit.py).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _borough_kit import GLASS, column, door, feat, gable_x, gable_y, plinth, rect, to_uv, triangulate, turn, window   # noqa: E402,F401

SURVEY = json.loads((HERE / "lm162_millbank_survey.json").read_text(encoding="utf-8"))


def prism(m, rings, segs, bottom, top):
    """A closed solid through CCW rings of equal length, bottom to top (segs[i]: the finish between rings i and i+1), its caps
    ear-clipped (the terraces' rings are concave)."""
    n, base = len(rings[0]), len(m.verts)
    tris = triangulate([p[:2] for p in rings[0]])
    m.verts.extend(p for r in rings for p in r)
    top0 = (len(rings) - 1) * n
    faces = [(base + c, base + b, base + a) for a, b, c in tris]
    fin = [bottom] * len(tris)
    for k in range(len(rings) - 1):
        s = base + k * n
        faces += [(s + i, s + (i + 1) % n, s + n + (i + 1) % n, s + n + i) for i in range(n)]
        fin += [segs[k]] * n
    faces += [(base + top0 + a, base + top0 + b, base + top0 + c) for a, b, c in tris]
    fin += [top] * len(tris)
    m.faces.extend(faces)
    m.finishes.extend(fin)


def at(ring, z):
    return [(x, y, z) for x, y in ring]


def run(name, build, finish, budget=15000):
    """Build one landmark headless and export its GLB."""
    import bpy
    from city_landmarks import export
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in (finish | {GLASS: "33414e", "bk-door": "4a3a30"}).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = SURVEY[name]
    m = build(p)
    lo, hi = min(v[2] for v in m.verts), max(v[2] for v in m.verts)
    export(name, m, budget, p["bearing"])
    print(f"{name}: base {lo:.2f} m OD (ground_min {p['ground_min']}), top {hi:.2f} m OD (DSM {p['top']})")
