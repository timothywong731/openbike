"""Shared by the hero bridges (1.6.2: bridges_chelsea_bridge.py, bridges_london_bridge.py; 1.6.4: Waterloo, Blackfriars and Kew
Bridges): the ridden road's heights along a bridges.SPANS frame, sweeps that follow them, arch barrels, and the export. Local x runs
across the span (east of the bearing), y along it, z m OD.

The deck follows the graph's own road (game/world_data/london_p1/graph.json), not the SPANS knots alone: bridges.fit_decks feathers
the knots onto each approach over 40 m, so off the knots' ends the road runs up to 0.5 m under them. Reading the road keeps the
model's carriageway exactly under the ride's ribbon (RideableLift 0.15 m over the road; the model's surface 0.06 m over it).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import PALETTE, export, lathe, rod, solid
from urban import COLORS, MATERIALS, KitMesh, linear, make_material
from worldbuild.bridges import SPANS

GRAPH = HERE.parents[1] / "game/world_data/london_p1/graph.json"
TOP = .06   # the model's road surface over the ridden road: under the ribbon (0.15), over nothing of its own


def ridden(span, edges, half=10.0):
    """road(y): the ridden road's height at station y of SPANS[span], from the graph points of `edges` within `half` m of its axis."""
    e, n, bearing, _ = SPANS[span]
    b = math.radians(bearing)
    pts = []
    for edge in json.loads(GRAPH.read_text(encoding="utf-8"))["edges"]:
        if edge["id"] in edges:
            for p in edge["points"]:
                dx, dy = p["e"] - e, p["n"] - n
                if abs(dx * math.cos(b) - dy * math.sin(b)) < half:
                    pts.append((dx * math.sin(b) + dy * math.cos(b), p["h"]))
    y, h = np.array(sorted(pts)).T
    return lambda s: float(np.interp(s, y, h))


def sweep(m, stations, road, x0, x1, z0, z1, colour, lo, hi, inset=0.0):
    """A box section from x0 to x1, z0 to z1 over the road (numbers or functions of y), swept along the stations within
    [lo + inset, hi - inset]. A distinct inset per piece keeps the end caps of overlapping pieces off one plane."""
    at = lambda v, y: v(y) if callable(v) else v
    ys = np.unique(np.clip(stations, lo + inset, hi - inset))
    solid(m, [[(at(x, y), y, road(y) + at(z, y)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))] for y in ys], colour)


def arch(a, b, spring, crown, elliptic=False):
    """soffit(y): an arch's underside from its springing at stations a and b (height spring, m OD) to crown at mid span, segmental
    (a parabola, close to a flat segment) or elliptic."""
    def soffit(y):
        t = min(1.0, abs(2 * (y - a) / (b - a) - 1))
        return spring + (crown - spring) * (math.sqrt(1 - t * t) if elliptic else 1 - t * t)
    return soffit


def vault(m, ys, lower, upper, x0, x1, colour, flat=False):
    """A solid between heights lower(y) and upper(y) (m OD) over the stations ys, from x0 to x1 across (numbers or functions of y):
    an arch's barrel from its soffit up into the deck, or the ring along its face. flat: the top is straight between the ends (a
    barrel's top, buried in the slab), so its section has no run of nearly collinear points."""
    at = lambda v, y: v(y) if callable(v) else v
    section = [(y, lower(y)) for y in ys] + [(y, upper(y)) for y in (ys[::-1] if not flat else (ys[-1], ys[0]))]
    solid(m, [[(at(x, y), y, z) for y, z in section] for x in (x0, x1)], colour)


def build(name, make, finish, budget=15000):
    """Blender main: the shared palettes plus `finish`, one London Finish material, the GLB at the SPANS origin, yawed by its bearing."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    export(name, make(), budget, SPANS[name][2])


__all__ = ["SPANS", "KitMesh", "TOP", "ridden", "sweep", "arch", "vault", "build", "lathe", "rod", "solid"]
