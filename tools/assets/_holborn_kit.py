"""Shared helpers for the 1.6.3 holborn landmarks (tools/assets/holborn_<name>.py, one standalone builder each): the British Museum,
Freemasons' Hall, Australia House, India House and King's College's King's Building.

Each builder reads its entry of lm163_holborn_survey.json (_landmark_survey.py: the OSM outline about the site, the EA LiDAR ground and
heights, metres OD), builds a KitMesh in the building's own axis frame (u along its main front, v across, z metres OD), turns it into
the survey frame and calls run(). Two materials: London Finish, and Heritage Window for every pane and the glass roofs. The window,
door, feature and plinth helpers are the borough group's (_borough_kit.py); the lane-rule guard is the fleet group's (_fleet_kit.py).

The roofs behind the fronts follow the EA 1 m DSM: `python tools/assets/_holborn_kit.py <name> <th-degrees> <threshold> ... [cut boxes
u0,v0,u1,v1 ...] [floor=<z>: the whole footprint to z first]` (the worldbuild venv: shapely and rasterio) writes the builder's entry
of lm163_holborn_mass.json, the footprint in the axis frame cut into nested blocks at the DSM's levels, less the boxes the builder
models by hand. A block holds the 1 m cells whose DSM reaches its threshold, opened by 2 m (chimneys, plant and tree crowns drop out),
simplified 1.2 m, kept 3 cm inside the block below so no two walls share a plane, and topped at its cells' median height.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "lm163_holborn_survey.json").read_text(encoding="utf-8"))
MASS = HERE / "lm163_holborn_mass.json"


def blocks(name):
    """A builder's DSM blocks: [(z0, z1, rings)]."""
    return json.loads(MASS.read_text(encoding="utf-8"))[name]


def mass(m, table, color, roof=None):
    """The DSM blocks: (z0, z1, rings) rows, each ring a prism from z0 to z1 (its caps ear-clipped, as _borough_kit.plinth), the top
    in the roof colour."""
    from _borough_kit import triangulate
    for z0, z1, rings in table:
        for ring in rings:
            if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) < 0:
                ring = ring[::-1]
            n, tris = len(ring), triangulate(ring)
            faces = [(c, b, a) for a, b, c in tris] + [(a + n, b + n, c + n) for a, b, c in tris]
            faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
            m.add([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring], faces,
                  [color] * len(tris) + [roof or color] * len(tris) + [color] * n)


def column(m, x, y, z0, z1, r, color, sides=12, ionic=True, along_u=True, ang=None):
    """A lean classical column, plinth to abacus (about 150 triangles): a square plinth, a base torus, the tapering shaft, the neck,
    and an Ionic capital (the volutes as a cushion along u or v) or a Doric echinus, under a square abacus. ang: the square parts and
    the volutes turned to a wall running at ang radians (columns along a curved or slanting front)."""
    from city_landmarks import box, lathe, obox
    if ang is None:
        ang = 0.0 if along_u else math.pi / 2
    sq = lambda h, z0_, z1_, a=None, b=None: obox(m, x, y, a or h, b or h, z0_, z1_, ang, color)
    sq(r * 1.35, z0, z0 + .32)
    lathe(m, x, y, [(z0 + .3, r * 1.25), (z0 + .62, r * 1.18), (z0 + .66, r), (z1 - .62, r * .86), (z1 - .5, r * .95)]
          + ([] if ionic else [(z1 - .24, r * 1.18)]), color, sides)
    if ionic:
        sq(0, z1 - .56, z1 - .2, r * 1.5, r * .9)
    sq(r * 1.2, z1 - .22, z1)


def run(name, build, finish, budget=15000):
    """Build one landmark headless and export its GLB."""
    import bpy
    from _borough_kit import GLASS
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


# ---- the DSM blocks (worldbuild venv only) -------------------------------------------------------------------------------------

def _no_holes(g):
    """A polygon with holes cut into hole-free pieces across each hole's centre, the cut 4 cm wide so no two pieces share a vertex or
    a wall (ponytail: one cut per hole, enough for courtyards)."""
    from shapely.geometry import MultiPolygon, Polygon, box
    if not g.interiors:
        return [g]
    c = g.interiors[0].centroid
    x0, y0, x1, y1 = g.bounds
    cut = g.difference(box(c.x - .02, y0 - 1, c.x + .02, y1 + 1))
    out = []
    for piece in getattr(cut, "geoms", [cut]):
        if isinstance(piece, Polygon) and piece.area > 1:
            out += _no_holes(piece)
    return out


def massing(name, th, thresholds, exclude=(), simp=1.2, min_area=40.0, r_open=2.0, floor=None):
    from shapely.geometry import MultiPolygon, Polygon, box
    from shapely.ops import unary_union
    import numpy as np
    from _city_survey import Frame, Lidar
    p = SURVEY[name]
    f = Frame(p["site"], p["bearing"])
    c, s = math.cos(th), math.sin(th)
    fp = Polygon([(x * c + y * s, -x * s + y * c) for x, y in p["outline"]]).buffer(0)
    for ex in exclude:
        fp = fp.difference(Polygon(ex))
    u0, v0, u1, v1 = fp.bounds
    cells = [(u, v) for u in np.arange(math.floor(u0), u1, 1.0) + .5 for v in np.arange(math.floor(v0), v1, 1.0) + .5
             if fp.contains(box(u - .5, v - .5, u + .5, v + .5).centroid)]
    h = Lidar().at("dsm", [f.world(u * c - v * s, u * s + v * c) for u, v in cells])
    rows, prev, z0 = [], fp, p["ground_min"] - .3
    if floor is not None:                                                   # the whole footprint up to its main cornice first
        rows.append([round(z0, 2), floor, [[[round(x, 2), round(y, 2)] for x, y in list(q.exterior.coords)[:-1]]
                                           for g in getattr(fp, "geoms", [fp]) for q in _no_holes(g.simplify(.05))]])
        z0 = floor - .05
    for k, t in enumerate(thresholds):
        sel = unary_union([box(u - .5, v - .5, u + .5, v + .5) for (u, v), z in zip(cells, h) if z >= t])
        sel = sel.buffer(-r_open, join_style=2).buffer(r_open, join_style=2).intersection(fp).simplify(simp)
        if k or floor is not None:
            sel = sel.intersection(prev.buffer(-.03, join_style=2))
        sel = sel.buffer(-.015, join_style=2)                               # parts that touch at a corner come apart
        parts = [g for g in getattr(sel, "geoms", [sel]) if isinstance(g, Polygon) and g.area >= min_area]
        if not parts:
            break
        sel = MultiPolygon(parts) if len(parts) > 1 else parts[0]
        nxt = thresholds[k + 1] if k + 1 < len(thresholds) else 1e9
        band = [z for (u, v), z in zip(cells, h) if t <= z < nxt and sel.contains(box(u - .1, v - .1, u + .1, v + .1).centroid)]
        z1 = round(float(min(max(np.median(band) if band else t + .5, t), nxt - .3)), 2)
        rings = [[[round(x, 2), round(y, 2)] for x, y in list(q.exterior.coords)[:-1]] for g in parts for q in _no_holes(g.simplify(.05))]
        rows.append([round(z0, 2), z1, rings])
        prev, z0 = sel, z1 - .05
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]   # <name> <th> [floor=<z>] <threshold> ... [u0,v0,u1,v1 ...: boxes the builder models by hand, left out]
    cuts = [[float(q) for q in b.split(",")] for b in a[2:] if "," in b]
    floor = next((float(b[6:]) for b in a[2:] if b.startswith("floor=")), None)
    table = massing(a[0], math.radians(float(a[1])), [float(t) for t in a[2:] if "," not in t and "=" not in t],
                    [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)] for u0, v0, u1, v1 in cuts], floor=floor)
    out = json.loads(MASS.read_text(encoding="utf-8")) if MASS.exists() else {}
    out[a[0]] = table
    MASS.write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in sorted(out.items()))
                    + "\n}\n", encoding="utf-8")
    for z0, z1, rings in table:
        print(f"{z0:6.2f} -> {z1:6.2f}: {len(rings)} blocks, {sum(len(r) for r in rings)} vertices")
