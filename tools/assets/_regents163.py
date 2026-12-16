"""Shared set-up for the 1.6.3 regents landmark builders (tools/assets/regents_<name>.py, one standalone builder each): the Royal
Academy of Music, the former Planetarium dome and St John's Wood Church. Cumberland Terrace, Chester Terrace and Park Crescent are
the M11 Regent's Park kit's (regents.py, regents.json), so this wave leaves them alone.

Each builder reads its entry of lm163_regents_survey.json (_landmark_survey.py with --route regents-park-outer-circle: the OSM outline
in the survey frame, x across and +y facing the ride, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh in the
building's own axis frame (u along its main front, v across, the front facing -v), turns it back into the survey frame and calls
run(). Two materials: London Finish, and Heritage Window for every pane. The window, door, column and plinth helpers are the borough
group's (_borough_kit.py), the wall-run helpers the stjames group's (_stjames_kit.py), the ring offset and loft the tower group's.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _borough_kit import GLASS, column, door, feat, plinth, rect, to_uv, turn, window   # noqa: E402,F401
from _stjames_kit import disc, normal, spots, windows   # noqa: E402,F401
from _tower import ccw, grow, loft   # noqa: E402,F401
from city_landmarks import box, lathe, obox, prism, solid   # noqa: E402,F401

SURVEY = json.loads((HERE / "lm163_regents_survey.json").read_text(encoding="utf-8"))
S = -math.pi / 2   # the outward normal of a front facing -v


def front_angle(ring, i):
    """The angle (radians, anticlockwise of x) of the outline's edge i -> i + 1: the axis frame's u."""
    (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]
    return math.atan2(y1 - y0, x1 - x0)


def figure(m, x, y, z, length, color, facing=1):
    """A stylised reclining figure on a ledge at z, lying along u from x (its head end at x + facing * length): a draped body, a
    raised torso and a head. After the art bible's statuary rule: no faces, only the pose's silhouette."""
    h = x + facing * length
    m.beam((x, y, z + .3), (x + facing * length * .55, y, z + .32), .32, color, 6, tip=.4)
    m.beam((x + facing * length * .5, y, z + .3), (h - facing * .35, y + .05, z + 1.05), .36, color, 6, tip=.3)
    lathe(m, h - facing * .42, y + .05, [(z + 1.0, .12), (z + 1.3, .2), (z + 1.55, .18), (z + 1.65, .06)], color, sides=6)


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
