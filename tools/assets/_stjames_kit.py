"""Shared helpers for the 1.6.3 St James's landmarks (tools/assets/stjames_<name>.py, one standalone builder each): St James's
Palace, Marlborough House, the Reform Club, the Athenaeum and the London Coliseum.

Each builder reads its entry of lm163_stjames_survey.json (_landmark_survey.py, no --route: no ride passes within 60 m, so the
survey frame is x east, y north, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh in the building's own
axis frame (u along its main front, v across, z metres OD), turns it back into the survey frame and calls run(). Two materials:
London Finish, and Heritage Window for every pane. The window, door, column and plinth helpers are the borough group's
(_borough_kit.py).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _borough_kit import GLASS, column, door, feat, gable_x, gable_y, plinth, rect, to_uv, turn, window   # noqa: E402,F401
from city_landmarks import box, lathe, obox, prism, solid   # noqa: E402,F401

SURVEY = json.loads((HERE / "lm163_stjames_survey.json").read_text(encoding="utf-8"))


def normal(p0, p1):
    """The outward normal's angle of a wall running p0 -> p1 along a counter-clockwise ring (the right-hand side)."""
    return math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])


def spots(p0, p1, pitch, margin=1.5):
    """Points evenly spaced along p0 -> p1, about pitch apart, margin clear of each end."""
    d = math.dist(p0, p1) - 2 * margin
    if d <= 0:
        return []
    n = max(1, round(d / pitch) + 1)
    ts = [.5] if n == 1 else [k / (n - 1) for k in range(n)]
    f = lambda t: (margin + t * d) / math.dist(p0, p1)
    return [(p0[0] + f(t) * (p1[0] - p0[0]), p0[1] + f(t) * (p1[1] - p0[1])) for t in ts]


def windows(m, p0, p1, pitch, rows, frame, margin=1.5, kind="square", lights=1, fw=.14, proud=.1, depth=.12, skip=()):
    """A row of windows on each tier (z0, z1, w) along the wall p0 -> p1 (counter-clockwise: the panes face out). skip: positions along
    the wall (index) left blank."""
    ang = normal(p0, p1)
    for i, o in enumerate(spots(p0, p1, pitch, margin)):
        if i in skip:
            continue
        for z0, z1, w in rows:
            window(m, o, ang, w, z0, z1, kind, frame, fw=fw, proud=proud, depth=depth, lights=lights)


def merlons(m, p0, p1, z, color, pitch=1.2, w=.6, h=.6, t=.3, proud=.03):
    """Battlements along the parapet whose outer face runs p0 -> p1 (counter-clockwise) and whose top is z: merlons pitch apart, their
    feet sunk 2 cm into the parapet, their faces proud of the wall so no face shares its plane."""
    ang = normal(p0, p1)
    c, s = math.cos(ang), math.sin(ang)
    for x, y in spots(p0, p1, pitch, w):
        obox(m, x + (proud - t / 2) * c, y + (proud - t / 2) * s, w / 2, t / 2, z - .02, z + h, ang + math.pi / 2, color)


def ring_merlons(m, x, y, r, z, color, h=.7, sides=8, t=.34):
    """One merlon on each face of a lathe()'s polygon of circumradius r (flats square to the axes), proud by 2 cm."""
    ap = r * math.cos(math.pi / sides)
    side = 2 * r * math.sin(math.pi / sides)
    for k in range(sides):
        a = k * math.tau / sides
        d = ap + .02 - t / 2
        obox(m, x + d * math.cos(a), y + d * math.sin(a), side * .3, t / 2, z - .02, z + h, a + math.pi / 2, color)


def disc(m, o, ang, cz, r, n0, n1, color, sides=16, sheen=False):
    """A disc of radius r centred at height cz on the wall through o whose outward normal points at ang, from n0 to n1 off the wall."""
    feat(m, o, ang, [(r * math.cos(a * math.tau / sides), cz + r * math.sin(a * math.tau / sides)) for a in range(sides)], n0, n1, color,
         sheen)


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
