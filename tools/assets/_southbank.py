"""Shared helpers for the 1.6.2 South Bank landmarks (tools/assets/southbank_<name>.py, one standalone builder each).

Each builder reads its entry of lm162_southbank_survey.json (_landmark_survey.py: the OSM outline, EA LiDAR heights; bearing 0, so the
survey frame is x east, y north, metres from the site, z metres OD), builds a KitMesh and calls run(). The GLB keeps the survey site
as its origin (heritage.json's site) with vertex heights in metres OD, as city_landmarks.export writes them. Two materials only:
London Finish, and Heritage Window for every pane (the rich materials read it as glass and the night lights it).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "lm162_southbank_survey.json").read_text(encoding="utf-8"))


def turn(angle):
    """A frame turned angle degrees anticlockwise from the survey's: (u, v) in it -> survey (x, y)."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda u, v: (u * c - v * s, u * s + v * c)


def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def offset(ring, d):
    """A CCW ring moved d inward (negative: outward), mitred; a sharp corner's mitre is held to three times d (as the 1.5 exemplars)."""
    out = []
    for i in range(len(ring)):
        p0, p1, p2 = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
        l1, l2 = math.dist(p0, p1), math.dist(p1, p2)
        n1 = (-(p1[1] - p0[1]) / l1, (p1[0] - p0[0]) / l1)
        n2 = (-(p2[1] - p1[1]) / l2, (p2[0] - p1[0]) / l2)
        k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .22)
        out.append((p1[0] + (n1[0] + n2[0]) * d / k, p1[1] + (n1[1] + n2[1]) * d / k))
    return out


def stack(m, rings, segments, bottom, top):
    """A closed solid through rings of equal length, each CCW seen from above, bottom to top: segments[i] is the (colour, glass)
    finish of the faces between rings i and i+1 (a ring set in or out at the same height makes a ledge or a soffit); bottom and top
    the caps' finishes."""
    n = len(rings[0])
    faces, fin = [tuple(reversed(range(n)))], [bottom]
    for k in range(len(rings) - 1):
        s = k * n
        faces += [(s + i, s + (i + 1) % n, s + n + (i + 1) % n, s + n + i) for i in range(n)]
        fin += [segments[k]] * n
    faces.append(tuple(range(len(rings) * n - n, len(rings) * n)))
    fin.append(top)
    base = len(m.verts)
    m.verts.extend(p for r in rings for p in r)
    m.faces.extend(tuple(base + i for i in f) for f in faces)
    m.finishes.extend(fin)


def at(ring, z):
    return [(x, y, z) for x, y in ring]


def run(name, build, budget=15000, palette=None, survey=None):
    """Build NAME from its survey entry (in survey, default lm162_southbank_survey.json) and write
    game/assets/models/landmarks/NAME.glb."""
    import bpy
    from city_landmarks import export
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in (palette or {}).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = (survey or SURVEY)[name]
    export(name, build(p), budget, p["bearing"])
