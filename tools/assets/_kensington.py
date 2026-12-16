"""Shared plumbing for the 1.6.2 kensington landmarks (tools/assets/kensington_<model>.py; build_assets.py runs each on its own).

A model module defines NAME (a key of lm162_kensington_survey.json), AZ (degrees, counter-clockwise from grid east, of the building's
own main axis: the OSM outline's dominant edges), INSCRIPTIONS (a list of (text, source) pairs; empty: no lettering), PALETTE (its
colours, name: hex), optional TOP ((metres OD, reason) when the model's top is meant to differ from the survey's LiDAR top) and
optional BUDGET (triangles; over 15 000 only with a written reason), and build(p) -> KitMesh, built in the building's frame: x along
AZ, y square to it (north-ish), z metres OD, the origin at the survey site. run() turns the mesh by AZ into the survey frame (bearing
0: x east, y north) and exports game/assets/models/landmarks/<NAME>.glb with two materials, London Finish and Heritage Window (the
panes, which the game's glass class and night windows pick out). Pure Python at import, so the tests read the tables without Blender.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "lm162_kensington_survey.json").read_text(encoding="utf-8"))


def outline(p, az):
    """The survey outline in the building's frame."""
    c, s = math.cos(math.radians(az)), math.sin(math.radians(az))
    return [(x * c + y * s, -x * s + y * c) for x, y in p["outline"]]


def window(m, x, y, z, w, h, trim, arch=0, reveal=.18):
    """A pane in a surround standing reveal proud of the face at y (facing -y), round-headed with arch > 0; the pane is glazing."""
    from civic import opening
    opening(m, x, y, z, w, h, "glass", arch, trim, reveal)
    m.finishes[-1] = ("glass", True)


def hip(m, x0, x1, y0, y1, ze, zr, color, ridge=.2):
    """A hipped roof over a rectangle: eaves at ze, a ridge strip ridge wide along the longer side at zr (a pyramid when square)."""
    from city_landmarks import solid
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    k = min(hx, hy) - ridge / 2
    tx, ty = hx - k, hy - k
    solid(m, [[(x0, y0, ze), (x1, y0, ze), (x1, y1, ze), (x0, y1, ze)],
              [(cx - tx, cy - ty, zr), (cx + tx, cy - ty, zr), (cx + tx, cy + ty, zr), (cx - tx, cy + ty, zr)]], color)


def gable(m, x0, x1, y0, y1, ze, zr, color, along="x"):
    """A pitched roof (a triangular prism) over a rectangle, its ridge along x or y."""
    from city_landmarks import slab_x, slab_y
    if along == "x":
        slab_x(m, [(y0, ze), (y1, ze), ((y0 + y1) / 2, zr)], x0, x1, color)
    else:
        slab_y(m, [(x0, ze), (x1, ze), ((x0 + x1) / 2, zr)], y0, y1, color)


def run(module):
    import bpy
    from city_landmarks import PALETTE as CITY, export
    from district_landmarks import PALETTE as DISTRICT
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for name, value in {**CITY, **DISTRICT, **module.PALETTE}.items():
        COLORS[name] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = SURVEY[module.NAME]
    m = module.build(p)
    c, s = math.cos(math.radians(module.AZ)), math.sin(math.radians(module.AZ))
    m.verts = [(x * c - y * s, x * s + y * c, z) for x, y, z in m.verts]
    export(module.NAME, m, getattr(module, "BUDGET", 15000), p["bearing"])
