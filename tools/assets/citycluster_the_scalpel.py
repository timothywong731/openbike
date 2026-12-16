"""The Scalpel, 52 Lime Street (Kohn Pedersen Fox, 2014-18; not listed; OSM way 498820075), from open data and look-only photographs.

python tools/assets/build_assets.py citycluster_the_scalpel

Survey (lm164_citycluster_survey.json "the-scalpel", bearing 0: x east, y north, metres about the outline's centroid; z metres OD).
The EA LiDAR was flown while the tower was being built (the DSM holds the dug site, the rising frame and the cranes), so it gives
only the street round the site (16.4 m OD on Lime Street and Leadenhall Street) and the dug ground the walls run down to (1.8 m OD).
The height is published: Wikipedia's "The Scalpel" gives 190 m and 38 storeys, so the blade's tip is cited at 206.4 m OD (TOPS).

The form is one convex blade, from the look-only Wikimedia Commons photographs "City of London from Petty Wales London England.jpg",
"St Andrew Undershaft, The Scalpel, and 40 Leadenhall Street - 2023-10-09.jpg", "Close-up of a cluster of skyscrapers in the east of
London - August 2022.jpg" and "City of London Eastern Cluster.jpg". The plan is the OSM outline 0.5 m in, squared to a convex pentagon
with its sharp corner to the west. The south, east and north-east walls rise straight; the west corner leans back east as it rises,
so the south-west and north faces each fold into two triangular facets along a crease from a ground corner to the tip, and the top
is one plane cut sloping down from the tip (here 206.4 m OD, over the leaning west corner) to the south-east corner (160 m), faced
in pale louvres. The fold's line, the lean (16 m) and the cut's slope are estimated from the photographs. Blue glass with a light band
at each floor (5 m, estimated), white mullions on the straight walls and a white edge round the cut and down the creases. No
lettering, no logo.

Lane rule: every vertex below 2.3 m over the street stands inside the OSM outline (guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import band, guard, plinth, run   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "the-scalpel"
INSCRIPTIONS = {}
TIP = 206.4
TOPS = {"the-scalpel": (206.4, "Wikipedia, The Scalpel: 190 m, over the 16.4 m street")}
BUDGET = 15000
FINISH = {"sc-glass": "6e93b3", "sc-band": "a7b6c1", "sc-edge": "e6e7e5", "sc-roof": "d9dcdb", "sc-fin": "cfd4d6", "sc-pave": "cfc3ab"}
GLASS, BAND, EDGE, ROOF, FIN, PAVE = FINISH
STREET = 16.4
FLOOR = 5.0
# the plan, CCW: the west tip, the south corner, the south-east and east corners, the north-east corner
PLAN = [(-35.9, 18.0), (-4.1, -22.8), (21.0, -23.75), (21.0, -16.3), (25.5, 17.7)]
LEANS = {0: (-22.0, 10.0)}             # the west tip's top, 16 m east of its foot
# the cut: a plane through the tip (TIP), the north-east corner (176) and the south-east corner (160)
CUT = ((-22.0, 10.0, TIP), (25.5, 17.7, 176.0), (21.0, -23.75, 160.0))


def plane():
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = CUT
    a, b, c, d = x1 - x0, y1 - y0, x2 - x0, y2 - y0
    det = a * d - b * c
    gx = ((z1 - z0) * d - (z2 - z0) * b) / det
    gy = (a * (z2 - z0) - c * (z1 - z0)) / det
    return lambda x, y: z0 + gx * (x - x0) + gy * (y - y0)


def solid(lo):
    """The blade's vertices (the plan at lo, then the cut's ring) and its triangles, each quad side split along the diagonal that keeps
    the solid convex."""
    z = plane()
    n = len(PLAN)
    top = [LEANS.get(i, PLAN[i]) for i in range(n)]
    verts = [(x, y, lo) for x, y in PLAN] + [(x, y, z(x, y)) for x, y in top]
    cx, cy, cz = (sum(v[k] for v in verts) / len(verts) for k in range(3))

    def outward(a, b, c):
        u = [verts[b][k] - verts[a][k] for k in range(3)]
        w = [verts[c][k] - verts[a][k] for k in range(3)]
        nn = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        return nn, sum(nn[k] * (verts[a][k] - (cx, cy, cz)[k]) for k in range(3)) > 0

    def tri(a, b, c):
        return (a, b, c) if outward(a, b, c)[1] else (a, c, b)

    tris, creases = [], []
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = i, j, n + j, n + i
        nn, _ = outward(a, b, c)
        off = sum(nn[k] * (verts[d][k] - verts[a][k]) for k in range(3))
        if abs(off) < 1e-6 * math.sqrt(sum(q * q for q in nn)) * 50:          # planar: one quad, as two triangles
            tris += [tri(a, b, c), tri(a, c, d)]
            continue
        # two options: split a-c or b-d; keep the one whose fourth corner lies inside the other triangle's plane
        t1, t2 = tri(a, b, c), tri(a, c, d)
        nn, _ = outward(*t1)
        if sum(nn[k] * (verts[d][k] - verts[t1[0]][k]) for k in range(3)) <= 0:
            tris += [t1, t2]
            creases.append((a, c))
        else:
            tris += [tri(a, b, d), tri(b, c, d)]
            creases.append((b, d))
    bottom = [tri(0, k, k + 1) for k in range(1, n - 1)]
    roof = [tri(n, n + k, n + k + 1) for k in range(1, n - 1)]
    return verts, tris, bottom, roof, creases, top


def section(verts, edges, h):
    """The solid's convex section at height h, CCW (the hull of where its edges cross h)."""
    pts = []
    for a, b in edges:
        (x0, y0, z0), (x1, y1, z1) = verts[a], verts[b]
        if (z0 - h) * (z1 - h) < 0:
            t = (h - z0) / (z1 - z0)
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    pts.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > .1:
            out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= .1:
        out.pop()
    return out


def louvres(m, top, zcut, pitch=2.5):
    """The cut's louvres: slats running down its slope every pitch metres, 0.6 m in from its edge, lying in it."""
    x0, y0, _ = CUT[0]
    gx, gy = zcut(x0 + 1, y0) - zcut(x0, y0), zcut(x0, y0 + 1) - zcut(x0, y0)
    k = math.hypot(gx, gy)
    d = (-gx / k, -gy / k)                                    # down the slope, in plan
    q = (-d[1], d[0])
    ring = list(top)
    cx, cy = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
    ring = [(cx + (x - cx) * .96, cy + (y - cy) * .96) for x, y in ring]  # held in from the white edge
    span = [sum((p[i] - cx) * q[i] for i in range(2)) for p in ring]
    s = min(span) + pitch / 2
    while s < max(span):
        o = (cx + q[0] * s, cy + q[1] * s)
        lo, hi = -1e9, 1e9                                    # clip the line o + t d to the convex ring
        for a, b in zip(ring, ring[1:] + ring[:1]):
            nx, ny = b[1] - a[1], a[0] - b[0]                  # outward for a CCW ring
            den = nx * d[0] + ny * d[1]
            num = nx * (a[0] - o[0]) + ny * (a[1] - o[1])
            if abs(den) < 1e-9:
                if num < 0:
                    lo, hi = 1, 0
                continue
            t = num / den
            lo, hi = (max(lo, t), hi) if den < 0 else (lo, min(hi, t))
        if hi - lo > 2.0:
            a = (o[0] + d[0] * lo, o[1] + d[1] * lo)
            b = (o[0] + d[0] * hi, o[1] + d[1] * hi)
            m.beam((*a, zcut(*a) + .04), (*b, zcut(*b) + .04), .1, EDGE, 4)
        s += pitch


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    verts, tris, bottom, roof, creases, top = solid(lo)
    plinth(m, [tuple(q) for q in p["outline"]], lo - .02, STREET - .05, PAVE)   # the ground round the blade, to the street
    base = len(m.verts)
    m.verts.extend(verts)
    m.faces.extend(tuple(base + i for i in t) for t in tris + bottom + roof)
    m.finishes.extend([(GLASS, True)] * len(tris) + [(GLASS, True)] * len(bottom) + [(ROOF, False)] * len(roof))
    edges = {tuple(sorted((t[k], t[(k + 1) % 3]))) for t in tris + bottom + roof for k in range(3)}
    zcut = plane()
    h = STREET + 8.0
    while h < TIP - 3.0:
        ring = section(verts, edges, h + .35)
        if len(ring) >= 3 and abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))) > 20:
            band(m, ring, h - .25, h + .25, .08, BAND)
        h += FLOOR
    n = len(PLAN)
    for i in range(n):                                     # the white edge round the cut
        a, b = verts[n + i], verts[n + (i + 1) % n]
        m.beam(a, b, .2, EDGE, 4)
    for a, b in creases:                                   # and down the creases
        m.beam(verts[a], verts[b], .2, EDGE, 4)
    louvres(m, top, zcut)
    for i in range(n):                                     # mullions every 3 m on the straight walls, up to the cut
        j = (i + 1) % n
        if i in LEANS or j in LEANS:
            continue
        (x0, y0), (x1, y1) = PLAN[i], PLAN[j]
        L = math.dist(PLAN[i], PLAN[j])
        nx, ny = (y1 - y0) / L * .06, -(x1 - x0) / L * .06
        for k in range(1, int(L // 3.0)):
            t = k * 3.0 / L
            x, y = x0 + (x1 - x0) * t + nx, y0 + (y1 - y0) * t + ny
            m.beam((x, y, STREET + 4.0), (x, y, zcut(x, y) - .6), .1, FIN, 4)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
