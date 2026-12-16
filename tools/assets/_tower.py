"""Shared helpers for the 1.6.3 Tower Hill and City landmarks (tools/assets/tower_<name>.py, one standalone builder each), along the
royal-exchange and palace-limehouse rides.

Each builder reads its entry of lm163_tower_survey.json (_landmark_survey.py: the OSM outline in the survey frame, x across and +y
facing the ride, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh in that frame (or in a frame turned from it,
then turned back) and calls run(). Two materials: London Finish, and Heritage Window for every pane. The window, column and plinth
helpers are the borough group's (_borough_kit.py).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _borough_kit import GLASS, door, feat, plinth, rect, to_uv, triangulate, turn, window   # noqa: E402,F401

SURVEY = json.loads((HERE / "lm163_tower_survey.json").read_text(encoding="utf-8"))


def ccw(ring):
    return ring if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) > 0 else ring[::-1]


def grow(ring, d):
    """The ring offset by d metres (out for d > 0), mitred: each vertex where its two offset edges cross."""
    ring = ccw(ring)
    n, out = len(ring), []
    for i in range(n):
        p0, p1, p2 = ring[i - 1], ring[i], ring[(i + 1) % n]
        lines = []
        for a, b in ((p0, p1), (p1, p2)):
            L = math.dist(a, b)
            nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
            lines.append(((a[0] + nx * d, a[1] + ny * d), (b[0] - a[0], b[1] - a[1])))
        (q, r), (s, t) = lines
        den = r[0] * t[1] - r[1] * t[0]
        if abs(den) < 1e-6 * math.hypot(*r) * math.hypot(*t):   # collinear edges: the vertex moves straight out
            out.append(s)
            continue
        k = ((s[0] - q[0]) * t[1] - (s[1] - q[1]) * t[0]) / den
        out.append((q[0] + r[0] * k, q[1] + r[1] * k))
    return out


def section(m, poly, n0, n1, to, color, sheen=False):
    """A (possibly concave) section poly in (a, z), extruded from n0 to n1 through to(a, z, n) -> (x, y, z); caps ear-clipped."""
    poly = ccw(poly)
    k, base = len(poly), len(m.verts)
    tris = triangulate(poly)
    m.verts.extend(to(a, z, n) for n in (n0, n1) for a, z in poly)
    faces = [(base + c, base + b, base + a) for a, b, c in tris]
    faces += [(base + i, base + (i + 1) % k, base + k + (i + 1) % k, base + k + i) for i in range(k)]
    faces += [(base + k + a, base + k + b, base + k + c) for a, b, c in tris]
    # the winding above assumes to() is right-handed (a, z, n); flip when it is not
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (to(1, 0, 0), to(0, 1, 0), to(0, 0, 1))
    o = to(0, 0, 0)
    e = [(ax - o[0], ay - o[1], az - o[2]), (bx - o[0], by - o[1], bz - o[2]), (cx - o[0], cy - o[1], cz - o[2])]
    det = (e[0][0] * (e[1][1] * e[2][2] - e[1][2] * e[2][1]) - e[0][1] * (e[1][0] * e[2][2] - e[1][2] * e[2][0])
           + e[0][2] * (e[1][0] * e[2][1] - e[1][1] * e[2][0]))
    if (det < 0) == (n1 > n0):
        faces = [f[::-1] for f in faces]
    m.faces.extend(faces)
    m.finishes.extend([(color, sheen)] * len(faces))


def loft(m, rings, color, top=None):
    """A closed solid through CCW rings of equal length, bottom to top, each cap ear-clipped on its own ring (a mansard: the top ring
    is the bottom ring grown inward)."""
    n, base = len(rings[0]), len(m.verts)
    m.verts.extend(p for r in rings for p in r)
    t0 = (len(rings) - 1) * n
    faces = [(base + c, base + b, base + a) for a, b, c in triangulate([p[:2] for p in rings[0]])]
    for k in range(len(rings) - 1):
        s = base + k * n
        faces += [(s + i, s + (i + 1) % n, s + n + (i + 1) % n, s + n + i) for i in range(n)]
    cap = [(base + t0 + a, base + t0 + b, base + t0 + c) for a, b, c in triangulate([p[:2] for p in rings[-1]])]
    m.faces.extend(faces + cap)
    m.finishes.extend([(color, False)] * len(faces) + [(top or color, False)] * len(cap))


def cross(p, d, q, e):
    """Where the line through p along d meets the line through q along e."""
    den = d[0] * e[1] - d[1] * e[0]
    k = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + d[0] * k, p[1] + d[1] * k)


def face(m, pts, hint, color, sheen=False):
    """One planar polygon, wound so its normal (right hand) agrees with hint (the 1.6.2 City group's)."""
    n = [0.0, 0.0, 0.0]
    for (x1, y1, z1), (x2, y2, z2) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y1 - y2) * (z1 + z2)
        n[1] += (z1 - z2) * (x1 + x2)
        n[2] += (x1 - x2) * (y1 + y2)
    if sum(a * b for a, b in zip(n, hint)) < 0:
        pts = pts[::-1]
    m.add([tuple(p) for p in pts], [tuple(range(len(pts)))], color, sheen)


def place(m, sub, th, ox, oy):
    """sub's vertices turned th radians anticlockwise and moved to (ox, oy), appended to m."""
    c, s = math.cos(th), math.sin(th)
    base = len(m.verts)
    m.verts.extend((ox + x * c - y * s, oy + x * s + y * c, z) for x, y, z in sub.verts)
    m.faces.extend(tuple(base + i for i in f) for f in sub.faces)
    m.finishes.extend(sub.finishes)


def giant(m, x, y, z0, z1, r, color, cap, sides=8):
    """A giant Corinthian column, lean: a base, the tapering shaft, a bell of leaves and the abacus."""
    from city_landmarks import box, lathe
    lathe(m, x, y, [(z0, r * 1.18), (z0 + .45, r * 1.18), (z0 + .5, r), (z1 - 1.35, r * .88), (z1 - 1.3, r * .9),
                    (z1 - .32, r * 1.22)], color, sides)
    q = r * 1.3
    box(m, x - q, x + q, y - q, y + q, z1 - .34, z1, cap)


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
