"""Shared helpers for the 1.6.3 westmin landmarks (tools/assets/westmin_<name>.py, one standalone builder each): St Margaret's
Westminster, the Apollo Victoria, The Dorchester, St Marylebone Parish Church and RIBA at 66 Portland Place.

Each builder reads its entry of lm163_westmin_survey.json (_landmark_survey.py, each facing its nearest ride: the OSM outline in the
survey frame, x across and +y facing the ride, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh in that frame
and calls run(). Two materials: London Finish, and Heritage Window for every pane. The window, column, plinth and prism helpers are
the borough and millbank groups' (_borough_kit.py, _millbank.py).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _borough_kit import GLASS, column, door, feat, gable_x, gable_y, plinth, rect, to_uv, triangulate, turn, window   # noqa: E402,F401
from _millbank import at, prism   # noqa: E402,F401

SURVEY = json.loads((HERE / "lm163_westmin_survey.json").read_text(encoding="utf-8"))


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
