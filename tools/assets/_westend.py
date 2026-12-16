"""Shared runner and helpers for the 1.6.2 West End and Marylebone landmarks, one builder module each (tools/assets/westend_<name>.py).

Each module exposes the wave modules' literal tables (MODELS, INSCRIPTIONS, BUDGET, TOPS, FINISH; see
palace_tottenham_court_road_landmarks.py) and ends with `run(MODELS, FINISH, BUDGET)`, so build_assets.py builds it on its own:
  python tools/assets/build_assets.py westend_bt_tower
A builder takes its entry in lm162_westend_survey.json (OSM outline about the site, EA LiDAR heights; bearing 0, so x is east and y
north) and returns a KitMesh in metres OD. Two materials: London Finish and, for the panes, Heritage Window (the rich materials'
glass class and the night's lit windows find it). Survey notes in content/landmarks/SOURCES.md.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import PALETTE, along_edges, export, obox, prism, solid  # noqa: E402,F401 (re-exported for the modules)
from urban import COLORS, MATERIALS, KitMesh, linear, make_material  # noqa: E402,F401

SURVEY = json.loads((HERE / "lm162_westend_survey.json").read_text(encoding="utf-8"))


def run(models, finish, budget=None):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    for name, make in models.items():
        p = SURVEY[name]
        export(name, make(p), (budget or {}).get(name, 15000), p["bearing"])


def ccw(ring):
    ring = [tuple(p) for p in ring]
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    return ring if a > 0 else ring[::-1]


def offset(ring, d):
    """A CCW ring moved d outward (negative: inward), mitred; a sharp corner's mitre is held to about three times d."""
    out = []
    for i in range(len(ring)):
        p0, p1, p2 = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
        l1, l2 = math.dist(p0, p1), math.dist(p1, p2)
        n1 = ((p1[1] - p0[1]) / l1, -(p1[0] - p0[0]) / l1)
        n2 = ((p2[1] - p1[1]) / l2, -(p2[0] - p1[0]) / l2)
        k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .22)
        out.append((p1[0] + (n1[0] + n2[0]) * d / k, p1[1] + (n1[1] + n2[1]) * d / k))
    return out


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours."""
    def seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((seg(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def sheen(m, first, glass):
    """Faces added since index first whose colour is in glass take the window material."""
    for i in range(first, len(m.finishes)):
        if m.finishes[i][0] in glass:
            m.finishes[i] = (m.finishes[i][0], True)


def stack(m, rings, bands, glass=()):
    """A closed solid through rings (equal length, bottom to top); bands[i] colours the faces between ring i and i + 1, the caps
    take the first and last."""
    n = len(rings[0])
    first = len(m.finishes)
    solid(m, rings, [bands[0]] + [c for c in bands for _ in range(n)] + [bands[-1]])
    sheen(m, first, glass)


def circle(x, y, r, sides, phase=None):
    ph = math.pi / sides if phase is None else phase
    return [(x + r * math.cos(ph + a * math.tau / sides), y + r * math.sin(ph + a * math.tau / sides)) for a in range(sides)]


def lathe(m, x, y, levels, sides, glass=()):
    """A solid of revolution from (z, radius, colour of the band above) levels, bottom to top."""
    stack(m, [[(px, py, z) for px, py in circle(x, y, r, sides)] for z, r, _ in levels], [c for _, _, c in levels[:-1]], glass)


def ring_band(m, ring, z0, z1, d, color, glass=()):
    """The outline offset d outward, as a solid from z0 to z1 (a plinth, string course, cornice, spandrel or core)."""
    first = len(m.finishes)
    prism(m, offset(ring, d), z0, z1, color)
    sheen(m, first, glass)


def edges(ring):
    """Each edge of a CCW ring: (a, b, length, unit direction, outward normal)."""
    out = []
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        out.append((a, b, L, d, (d[1], -d[0])))
    return out


def corners(m, ring, z0, z1, c, depth, color, proud=0.0, ell=False, skip=None):
    """A pier at each convex corner of a CCW ring: c along both edges, depth in from the face, its face proud of it. ell: an L in
    plan, depth deep along both faces (the plain quad's inner corner can fall on its diagonal, leaving a degenerate triangle).
    skip(vertex): leave that corner bare."""
    inner, outer = offset(ring, -depth), offset(ring, proud)
    n = len(ring)
    for i in range(n):
        a, v, b = ring[i - 1], ring[i], ring[(i + 1) % n]
        if (v[0] - a[0]) * (b[1] - v[1]) - (v[1] - a[1]) * (b[0] - v[0]) <= 0 or skip and skip(v):
            continue
        l1, l2 = math.dist(a, v), math.dist(v, b)
        if min(l1, l2) < 2 * c:
            continue
        d1 = ((v[0] - a[0]) / l1, (v[1] - a[1]) / l1)
        d2 = ((b[0] - v[0]) / l2, (b[1] - v[1]) / l2)
        n1, n2 = (d1[1] * proud, -d1[0] * proud), (d2[1] * proud, -d2[0] * proud)
        pts = [(v[0] - d1[0] * c + n1[0], v[1] - d1[1] * c + n1[1]), outer[i], (v[0] + d2[0] * c + n2[0], v[1] + d2[1] * c + n2[1]), inner[i]]
        if ell:
            k1, k2 = (d1[1] * depth, -d1[0] * depth), (d2[1] * depth, -d2[0] * depth)
            pts = [(v[0] - d1[0] * c - k1[0], v[1] - d1[1] * c - k1[1])] + pts[:3] + [(v[0] + d2[0] * c - k2[0], v[1] + d2[1] * c - k2[1]), inner[i]]
        prism(m, pts, z0, z1, color)


def offset_edges(ring, ds):
    """A CCW ring with edge i moved ds[i] outward (negative: inward), each corner where its two moved edges meet (parallel
    neighbours keep the vertex moved along their shared normal)."""
    lines = []
    for (a, b, L, d, n), di in zip(edges(ring), ds):
        lines.append(((a[0] + n[0] * di, a[1] + n[1] * di), d))
    out = []
    for i in range(len(ring)):
        (p, d1), (q, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-6:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * d2[1] - (q[1] - p[1]) * d2[0]) / den
        out.append((p[0] + d1[0] * t, p[1] + d1[1] * t))
    return out


def convex(m, faces, colors, glass=()):
    """A convex piece from its faces (lists of 3D points), each wound away from the piece's centre, vertices shared by position."""
    pts = [p for f in faces for p in f]
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    index, verts, out = {}, [], []
    for f in faces:
        fc = [sum(p[i] for p in f) / len(f) for i in range(3)]
        nx = ny = nz = 0.0
        for i, (x, y, z) in enumerate(f):
            x1, y1, z1 = f[(i + 1) % len(f)]
            nx, ny, nz = nx + (y - y1) * (z + z1), ny + (z - z1) * (x + x1), nz + (x - x1) * (y + y1)
        if nx * (fc[0] - c[0]) + ny * (fc[1] - c[1]) + nz * (fc[2] - c[2]) < 0:
            f = f[::-1]
        ids = []
        for p in f:
            key = tuple(round(v, 5) for v in p)
            if key not in index:
                index[key] = len(verts)
                verts.append(p)
            ids.append(index[key])
        out.append(tuple(ids))
    first = len(m.finishes)
    m.add(verts, out, list(colors) if not isinstance(colors, str) else colors)
    sheen(m, first, glass)


def gable(m, a, d, n, u0, u1, z, rise, w0, w1, face, roof):
    """A gable on the edge from a (direction d, outward normal n): its front triangle w0 out from the edge (negative: in), run
    back to w1 in, eaves at z, apex rise over them."""
    def P(u, w, h):
        return (a[0] + d[0] * u - n[0] * w, a[1] + d[1] * u - n[1] * w, h)
    um = (u0 + u1) / 2
    f = [P(u0, -w0, z), P(u1, -w0, z), P(um, -w0, z + rise)]
    b = [P(u0, w1, z), P(u1, w1, z), P(um, w1, z + rise)]
    convex(m, [f, b, [f[0], f[1], b[1], b[0]], [f[1], f[2], b[2], b[1]], [f[2], f[0], b[0], b[2]]], [face, roof, roof, roof, roof])


def inset(ring, d, step=.25):
    """A CCW ring moved d inward in small steps, an edge that would turn over collapsed into its midpoint as it goes (a poor man's
    straight skeleton, for roofs over outlines whose short steps fold a plain offset)."""
    ring = list(ring)
    done = 0.0
    while done < d - 1e-9:
        h = min(step, d - done)
        new = offset(ring, -h)
        keep = []
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            a, b, A, B = ring[i], ring[j], new[i], new[j]
            if (B[0] - A[0]) * (b[0] - a[0]) + (B[1] - A[1]) * (b[1] - a[1]) <= .05 * math.dist(a, b) ** 2 or math.dist(A, B) < .1:
                keep.append(j)   # edge i turns over: its end merges into its start
        if keep and len(ring) - len(keep) >= 3:
            for j in keep:
                i = (j - 1) % len(ring)
                new[i] = ((new[i][0] + new[j][0]) / 2, (new[i][1] + new[j][1]) / 2)
            new = [p for k, p in enumerate(new) if k not in set(keep)]
            ring = [p for k, p in enumerate(ring) if k not in set(keep)]
            continue   # redo this step from the reduced ring
        ring, done = new, done + h
    return ring
