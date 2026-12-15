"""Westminster landmarks for the London routes: the Palace of Westminster, Westminster Bridge, the London Eye, County Hall and
Westminster Abbey.
Blender 5.3, metres. Each model is drawn in its own site frame (x across, y along the mapped bearing, z in metres OD) and turned to
BNG on export, so the GLB's origin is its heritage.json site and its heights are above OD (as three_parks.py).
Plans: OpenStreetMap; heights: Environment Agency LiDAR; detail: Historic England list entries and look-only photographs
(content/landmarks/SOURCES.md). Run: blender -b --factory-startup --python-exit-code 1 --python tools/assets/westminster.py
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from urban import COLORS, MATERIALS, KitMesh, make_material, linear

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/landmarks"

# Art bible section 2's swatches by their names there: slate (the Palace's roofs), gilt, asphalt, lantern glass, and Portland at
# 0.78 in linear light as on Admiralty Arch (County Hall's river face meets the golden-hour sun square on); granite is
# _square_kit.py's "Granite Shade". The rest are the photographs' own: the Palace's Anston stone, the bridge's green, the Eye.
PALETTE = dict(
    pstone="d2bf98", pshade="b09c7a", ptrim="dccaa4", slate="897f80", pwin="3f4a50", gilt="d9a52a", dial="ece6d6",
    spire="4e5560", bgreen="5b8a70", bgreen2="6f9c82", lgreen="5f9a87", granite="a59e94", asphalt="807579",
    bsoffit="3e4743", paving="a9a49a", lglass="d6c9a2", ewhite="dedbd4", eglass="8fa7b0", econc="a49d92",
    portland="d3c6af", chroof="7a4636", copper="6fa48f", chwin="4a5258",
    abstone="d3c8ae", abshade="b7aa90", abtrim="dfd5bd", abroof="b0aeb7", abwin="3b4349", abclock="2f3557")


class Kit(KitMesh):
    """KitMesh whose parts are closed solids turned outward by their signed volume (the QA gate flags inside-out parts)."""

    def __init__(self, lod=0):
        super().__init__()
        self.lod = lod

    def solid(self, verts, faces, color, sheen=False, drop=()):
        """drop: faces (by index) left out once the part is turned: a back face buried in the wall it stands against."""
        o = verts[0]
        rel = [(x - o[0], y - o[1], z - o[2]) for x, y, z in verts]   # doubles about the part: float32 loses small parts
        vol = 0.0
        for f in faces:
            ax, ay, az = rel[f[0]]
            for i in range(1, len(f) - 1):
                (bx, by, bz), (cx, cy, cz) = rel[f[i]], rel[f[i + 1]]
                vol += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
        if vol < 0:
            faces = [tuple(reversed(f)) for f in faces]
        if drop:
            keep = [i for i in range(len(faces)) if i not in drop]
            faces = [faces[i] for i in keep]
            color = color if isinstance(color, str) else [color[i] for i in keep]
        self.add(verts, faces, color, sheen)

    def loft(self, rings, color, sheen=False, wrap=False, drop=()):
        """Rings of equal size (or one point, an apex), joined in order; capped unless wrapped round (a torus).
        color: one name, or one per face: the sides ring edge by ring edge, then the first and last caps."""
        verts, idx = [], []
        for r in rings:
            idx.append(list(range(len(verts), len(verts) + len(r))))
            verts.extend(tuple(p) for p in r)
        n = max(len(r) for r in rings)
        faces = []
        for a, b in list(zip(idx, idx[1:])) + ([(idx[-1], idx[0])] if wrap else []):
            for i in range(n):
                j = (i + 1) % n
                if len(a) == 1:
                    faces.append((a[0], b[j], b[i]))
                elif len(b) == 1:
                    faces.append((a[i], a[j], b[0]))
                else:
                    faces.append((a[i], a[j], b[j], b[i]))
        if not wrap:
            if len(idx[0]) > 2:
                faces.append(tuple(reversed(idx[0])))
            if len(idx[-1]) > 2:
                faces.append(tuple(idx[-1]))
        if not isinstance(color, str):
            color = list(color)[:len(faces)] + [color[-1]] * max(0, len(faces) - len(color))
        self.solid(verts, faces, color, sheen, drop)

    def profile(self, rings, color, sheen=False):   # KitMesh.lathe, rectangular, box and beam come through here
        self.loft(rings, color, sheen)

    def prism(self, poly, z0, z1, color, sheen=False, drop=()):
        self.loft([[(x, y, z0) for x, y in poly], [(x, y, z1) for x, y in poly]], color, sheen, drop=drop)

    def box2(self, x0, x1, y0, y1, z0, z1, color, sheen=False):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, color, sheen)

    def obox(self, p, u, a0, a1, b0, b1, z0, z1, color, sheen=False, open=False, sunk=False):
        """A box against a wall: a along the wall from p (direction u), b out from it (to u's right), z up. open: without its
        back face (at b0, buried in the wall), which would share a plane with its neighbours' (the QA gate's z-fighting). The far
        version's thin ones (windows) lose their 17 cm ends as well: nothing at 400 m. sunk: its foot, under the ground, left out."""
        thin = open and self.lod and b1 - b0 < .2
        drop = ((0,) if open else ()) + ((4, 5) if thin else (4,) if sunk else ())
        self.prism([at(p, u, a0, b0), at(p, u, a1, b0), at(p, u, a1, b1), at(p, u, a0, b1)], z0, z1, color, sheen, drop=drop)

    def plate(self, p, u, outline, b0, b1, color, sheen=False):
        """An outline of (a, z) points in a wall's plane, thickened from b0 to b1 out of it; its back face, buried, left out."""
        self.loft([[(*at(p, u, a, b), z) for a, z in outline] for b in (b0, b1)], color, sheen, drop=(len(outline),))

    def spin(self, c, levels, color, sides=8, rot=0.0, sheen=False, drop=()):
        """A solid of revolution about the vertical through c: (z, r) levels, r = 0 for an apex."""
        self.loft([[(c[0], c[1], z)] if r == 0 else
                   [(c[0] + r * math.cos(rot + i * math.tau / sides), c[1] + r * math.sin(rot + i * math.tau / sides), z)
                    for i in range(sides)] for z, r in levels], color, sheen, drop=drop)

    def spike(self, c, r, z0, z1, color, sides=4, rot=math.pi / 4):
        """A pinnacle; every one stands sunk in what carries it, so the far version leaves out its buried base."""
        self.spin(c, [(z0, r), (z1, 0)], color, sides, rot, drop=(sides,) if self.lod else ())

    def gable(self, p, u, a0, a1, b0, b1, eave, ridge, roof, end):
        """A pitched roof along u from a0 to a1, eaves at b0 and b1: its slopes `roof`, its gable ends `end`."""
        m = (b0 + b1) / 2
        rings = [[(*at(p, u, a, b0), eave), (*at(p, u, a, b1), eave), (*at(p, u, a, m), ridge)] for a in (a0, a1)]
        self.loft(rings, [roof, roof, roof, end, end])

    def gable_y(self, x0, x1, y0, y1, eave, ridge, roof="slate", end="pstone"):
        self.gable((0, 0), (0, 1), y0, y1, x0, x1, eave, ridge, roof, end)

    def gable_x(self, x0, x1, y0, y1, eave, ridge, roof="slate", end="pstone"):
        self.gable((0, 0), (1, 0), x0, x1, -y1, -y0, eave, ridge, roof, end)

    def frustum(self, c, levels, color, sheen=False):
        """Square-ish frustum about c: (z, half width x, half width y) levels; a zero half width ends in an apex."""
        self.loft([[(c[0], c[1], z)] if hx == 0 else
                   [(c[0] - hx, c[1] - hy, z), (c[0] + hx, c[1] - hy, z), (c[0] + hx, c[1] + hy, z), (c[0] - hx, c[1] + hy, z)]
                   for z, hx, hy in levels], color, sheen)

    def facade(self, p, q, z0, top, strip, bands, parapet, bay=5.0, proud=.42, pinnacle=2.4, win="pwin", trim="ptrim"):
        """Perpendicular Gothic panelling on the wall from p to q (outward to the right): buttress strips with pinnacles between
        bays, a dark window strip per bay crossed by stone string courses, and a parapet band. The far version keeps all but the
        string courses: the strips, pinnacles and windows are the outline and the tone seen from 400 m."""
        L = math.dist(p, q)
        if L < 6:
            return
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = max(1, round(L / bay))
        step = L / n
        self.obox(p, u, .3, L - .3, -.1, .22, parapet[0], parapet[1], trim, open=True)
        for zb, zt in bands if not self.lod else ():
            self.obox(p, u, .3, L - .3, -.1, .17, zb, zt, trim, open=True)
        for i in range(n):
            a = (i + .5) * step
            self.obox(p, u, a - .26 * step, a + .26 * step, -.1, .07, strip[0], strip[1], win, open=True)
            if 0 < i:
                a = i * step
                self.obox(p, u, a - .35, a + .35, -.15, proud, z0, top, trim, open=True, sunk=True)
                if pinnacle:
                    self.spike(at(p, u, a, proud / 2 - .07), .3, top - .05, top + pinnacle, trim)


def at(p, u, a, b):
    """p + a along u + b to u's right."""
    return (p[0] + u[0] * a + u[1] * b, p[1] + u[1] * a - u[0] * b)


def sides4(cx, cy, hx, hy=None):
    """The four faces of a box about (cx, cy), each (start, direction, length): outward is to the direction's right."""
    hy = hx if hy is None else hy
    return [((cx - hx, cy - hy), (1, 0), 2 * hx), ((cx + hx, cy - hy), (0, 1), 2 * hy),
            ((cx + hx, cy + hy), (-1, 0), 2 * hx), ((cx - hx, cy + hy), (0, -1), 2 * hy)]


def arch(a0, a1, z0, spring, crown):
    """A pointed opening's outline in a wall: (a, z) from the sill, the jambs to the springing, then the point."""
    return [(a0, z0), (a1, z0), (a1, spring), ((a0 + a1) / 2, crown), (a0, spring)]


# ---------------------------------------------------------------------------------------------------------------------------
# The Palace of Westminster. Frame: origin E 530275, N 179495; +y on bearing 5.8 degrees (along the river front), +x toward the
# river. OSM relation 1567699 and its ways (Westminster Hall 367642704, St Stephen's 367642699/700, the Elizabeth Tower 123557148,
# the Victoria Tower 367642689); heights from the EA LiDAR DSM; ground 4.0 m OD, the terrace 5.0 m.
PALACE_SITE, PALACE_BEARING = (530275.0, 179495.0), 5.8
# OSM's outline without the river range (x > 15.5, modelled whole), Westminster Hall's low east cloister and the courts.
CORE = [(-44.9, 79.5), (-44.3, 9.9), (-32.0, 8.6), (-32.1, 6.8), (-23.2, 4.5), (-24.0, -12.6), (-20.8, -12.6),
        (-20.9, -20.6), (-34.7, -20.7), (-35.9, -12.4), (-41.5, -11.6), (-43.2, -7.7), (-47.8, -9.2), (-49.0, -11.6),
        (-48.3, -52.5), (-49.1, -56.5), (-52.5, -55.6), (-53.5, -58.9), (-53.4, -64.9), (-49.0, -64.9), (-48.2, -68.0),
        (-48.6, -112.6), (-46.3, -114.0), (-31.3, -114.0), (-28.8, -112.3), (-27.2, -113.4), (-27.1, -116.0),
        (-28.9, -116.7), (-28.9, -131.7), (-27.3, -133.8), (15.5, -133.7), (15.5, 131.9), (-11.5, 131.1),
        (-12.6, 137.9), (-22.9, 137.8), (-22.5, 87.3), (-25.6, 86.2), (-25.5, 84.6), (-30.2, 85.9), (-34.6, 85.0),
        (-35.2, 86.2), (-35.9, 85.0), (-40.4, 86.4), (-45.3, 85.4)]
# Roofs over the ranges between the courts (DSM ridges 29-31 m, the Royal Gallery 39-40 m): axis, x0, x1, y0, y1, eave, ridge.
RANGES = [("y", -20.6, -3.4, -108.0, 129.0, 24.30, 31.0), ("y", -47.8, -37.6, -111.0, -14.0, 24.28, 38.8),
          ("x", -12.0, 15.2, -88.6, -78.6, 24.26, 30.0), ("x", -12.0, 15.2, -44.0, -29.6, 24.24, 30.0),
          ("x", -12.0, 15.2, -12.2, 8.8, 24.22, 30.6), ("x", -12.0, 15.2, 26.8, 41.2, 24.20, 30.0),
          ("x", -12.0, 15.2, 78.6, 88.4, 24.18, 30.0), ("x", -22.2, 14.6, 122.4, 130.8, 24.16, 29.6),
          ("y", -22.0, -12.2, 88.0, 137.2, 24.14, 30.4), ("x", -26.6, 14.6, -133.0, -124.8, 24.12, 30.0)]
BASE_STRIP, BASE_BANDS, BASE_PARAPET = (6.0, 22.6), [(9.35, 9.75), (14.6, 15.0), (19.8, 20.1)], (23.2, 24.75)
RIVER_STRIP, RIVER_BANDS = (6.6, 23.4), [(10.25, 10.6), (15.2, 15.6), (20.35, 20.7)]


def palace_base(m):
    m.prism(CORE, 1.5, 24.5, "pstone")
    ring = CORE + CORE[:1]
    for p, q in zip(ring, ring[1:]):
        hidden = p[0] == q[0] == 15.5 or (p, q) == ((-44.9, 79.5), (-44.3, 9.9))
        if not hidden and math.dist(p, q) >= 8:
            m.facade(p, q, 2.6, 25.3, BASE_STRIP, BASE_BANDS, BASE_PARAPET)
    for axis, x0, x1, y0, y1, eave, ridge in RANGES:
        (m.gable_y if axis == "y" else m.gable_x)(x0, x1, y0, y1, eave, ridge)


def river_front(m):
    # The river range, its central block and two towered pavilions, between the end blocks; the terrace before it.
    m.box2(14.5, 35.0, -103.4, 99.4, 2.2, 25.0, "pstone")
    m.gable_y(15.1, 34.4, -102.6, 98.6, 24.8, 29.3)
    for y0, y1 in ((-103.4, -40.5), (41.5, 99.4)):
        m.facade((35.0, y0), (35.0, y1), 4.6, 26.0, RIVER_STRIP, RIVER_BANDS, (23.9, 25.35), bay=3.6)
    m.box2(14.6, 35.4, -30.5, 31.5, 2.4, 28.7, "pstone")
    m.frustum((25.0, .5), [(28.5, 10.6, 31.2), (32.2, 6.6, 27.2)], "slate")
    m.facade((35.4, -30.5), (35.4, 31.5), 4.7, 29.6, RIVER_STRIP, RIVER_BANDS, (27.5, 29.05), bay=3.6)
    m.spin((24.0, .5), [(28.0, 2.6), (38.6, 2.6), (38.6, 2.9), (39.4, 2.9), (45.0, 0)], "ptrim", 8, math.pi / 8)
    for y0, y1 in ((-40.5, -30.5), (31.5, 41.5)):
        m.box2(14.7, 36.0, y0, y1, 2.5, 31.0, "pstone")
        m.frustum((30.5, (y0 + y1) / 2), [(30.8, 5.3, 5.0), (40.2, 0, 0)], "slate")
        m.facade((36.0, y0), (36.0, y1), 4.8, 31.8, RIVER_STRIP, RIVER_BANDS + [(25.6, 25.9)], (29.8, 31.3), bay=3.4)
        for x in (25.6, 35.6):
            for y in (y0 + .4, y1 - .4):
                m.spike((x, y), .45, 30.9, 34.6, "ptrim")
        m.spike((30.5, (y0 + y1) / 2), .2, 39.6, 42.4, "gilt", 6, 0)
    # Speaker's House (north) and the Lord Chancellor's (south): parapets 32.7-33 m, gables 37.2 m to the river.
    for y0, y1, z0, gables, south in ((99.0, 133.0, 2.0, ((103.4, 110.6), (124.4, 131.6)), False),
                                      (-133.5, -103.0, 2.05, ((-112.6, -105.4), (-131.6, -124.4)), True)):
        x1 = 48.0 if south else 48.5
        m.box2(14.0, x1, y0, y1, z0, 32.7, "pstone")
        cx, hx, hy = (14.0 + x1) / 2, (x1 - 14.0) / 2, (y1 - y0) / 2
        m.frustum((cx, (y0 + y1) / 2), [(32.5, hx - .4, hy - .4), (35.5, hx - 3.4, hy - 3.4)], "slate")
        for g0, g1 in gables:
            m.gable_x(36.0, x1 + .4, g0, g1, 32.4, 37.2)
        # the river face, the street face (Bridge Street; Victoria Tower Gardens) and the end facing the terrace
        faces = ([((x1, y0), (x1, y1)), ((14.0, y0), (x1, y0)), ((x1, y1), (35.6, y1))] if south else
                 [((x1, y0), (x1, y1)), ((x1, y1), (14.0, y1)), ((35.6, y0), (x1, y0))])
        for p, q in faces:
            m.facade(p, q, 3.0, 33.6, (6.4, 29.4), [(10.2, 10.6), (15.1, 15.5), (20.4, 20.8), (25.3, 25.7)], (31.4, 33.0),
                     bay=3.8)
        for y in (y0, y1):
            m.spin((x1, y), [(3.0, 1.6), (36.0, 1.6), (36.0, 1.95), (36.8, 1.95), (41.6, 0)], "ptrim", 8, math.pi / 8)
    m.box2(34.0, 48.6, -103.2, 99.2, 1.0, 5.0, "pshade")
    m.box2(48.05, 48.95, -103.3, 99.3, 4.6, 6.0, "pstone")


def elizabeth(m):
    """The Elizabeth Tower (OSM 123557148): 12 m shaft, clock stage with four 7 m dials at 59.3 m OD, belfry, iron roof and spire to
    the 100 m finial (96 m over the yard)."""
    cx, cy, s = -18.0, 144.95, 6.0
    m.box2(cx - s, cx + s, cy - s, cy + s, 2.0, 54.4, "pstone")
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (cx + sx * (s - .3), cy + sy * (s - .3))
            m.box2(c[0] - .65, c[0] + .65, c[1] - .65, c[1] + .65, 2.4, 55.6, "ptrim")
            m.spike(c, .55, 55.5, 58.4, "ptrim")
    m.frustum((cx, cy), [(52.6, s + .05, s + .05), (54.0, 6.65, 6.65)], "ptrim")
    m.box2(cx - 6.6, cx + 6.6, cy - 6.6, cy + 6.6, 53.8, 65.0, "pstone")
    m.box2(cx - 6.85, cx + 6.85, cy - 6.85, cy + 6.85, 64.9, 65.8, "gilt")
    m.box2(cx - 5.8, cx + 5.8, cy - 5.8, cy + 5.8, 65.6, 71.2, "pstone")
    for p, u, L in sides4(cx, cy, s):
        for a0, a1 in ((1.7, 4.3), (4.9, 7.1), (7.7, 10.3)):
            for z0, z1 in ((6.0, 11.6), (13.4, 21.8), (23.6, 31.8), (33.6, 41.8), (43.6, 51.6)):
                dark = a0 == 4.9 and z0 > 20   # the far version keeps the dark windows: the shaft's tone from 400 m
                if dark or not m.lod:
                    m.obox(p, u, a0, a1, -.1, .07, z0, z1, "pwin" if dark else "pshade", open=True)
        if not m.lod:
            for a0 in (4.45, 7.25):
                m.obox(p, u, a0, a0 + .3, -.1, .2, 5.0, 53.4, "ptrim", open=True)
            for z0 in (12.2, 22.3, 32.3, 42.3):
                m.obox(p, u, 1.4, L - 1.4, -.1, .3, z0, z0 + .6, "ptrim", open=True)
    for p, u, L in sides4(cx, cy, 6.6):
        a = L / 2
        sides = 8 if m.lod else 24
        m.obox(p, u, a - 4.3, a + 4.3, -.1, .06, 55.0, 63.6, "gilt", open=True)
        m.plate(p, u, [(a + 3.45 * math.cos(i * math.tau / sides), 59.3 + 3.45 * math.sin(i * math.tau / sides))
                       for i in range(sides)], -.1, .16, "dial")
        if m.lod:
            continue
        for turn, length, width, front in ((304 / 360, 2.1, .32, .26), (48 / 360, 3.0, .22, .3)):
            d = (math.sin(turn * math.tau), math.cos(turn * math.tau))
            w = (d[1] * width / 2, -d[0] * width / 2)
            m.plate(p, u, [(a - d[0] * .4 - w[0], 59.3 - d[1] * .4 - w[1]), (a - d[0] * .4 + w[0], 59.3 - d[1] * .4 + w[1]),
                           (a + d[0] * length + w[0], 59.3 + d[1] * length + w[1]),
                           (a + d[0] * length - w[0], 59.3 + d[1] * length - w[1])], .12, front, "ink")
        for h in range(12):
            d = (math.sin(h * math.tau / 12), math.cos(h * math.tau / 12))
            w = (d[1] * .09, -d[0] * .09)
            r0, r1 = 2.62, 3.12
            m.plate(p, u, [(a + d[0] * r0 - w[0], 59.3 + d[1] * r0 - w[1]), (a + d[0] * r0 + w[0], 59.3 + d[1] * r0 + w[1]),
                           (a + d[0] * r1 + w[0], 59.3 + d[1] * r1 + w[1]), (a + d[0] * r1 - w[0], 59.3 + d[1] * r1 - w[1])],
                    .1, .2, "ink")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.spike((cx + sx * 6.45, cy + sy * 6.45), .45, 65.6, 69.8, "ptrim")
            m.spike((cx + sx * 5.6, cy + sy * 5.6), .4, 70.9, 74.6, "ptrim")
            m.spike((cx + sx * 2.6, cy + sy * 2.6), .3, 82.1, 85.6, "gilt")
    for p, u, L in sides4(cx, cy, 5.8):
        for a0 in (1.4, 4.75, 8.1):
            m.plate(p, u, arch(a0, a0 + 2.3, 66.4, 69.2, 70.5), -.1, .06, "pwin")
    m.frustum((cx, cy), [(71.0, 5.9, 5.9), (78.2, 3.2, 3.2)], "spire")
    m.box2(cx - 2.7, cx + 2.7, cy - 2.7, cy + 2.7, 78.0, 82.4, "spire")
    for p, u, L in sides4(cx, cy, 2.7):
        m.obox(p, u, 1.0, L - 1.0, -.1, .06, 78.8, 81.8, "lglass", sheen=True, open=True)
    m.frustum((cx, cy), [(82.2, 2.6, 2.6), (96.4, .3, .3)], "spire")
    for z0 in (85.6, 90.4):
        w0, w1 = (2.6 - 2.3 * (z - 82.2) / 14.2 + .14 for z in (z0, z0 + .5))
        m.frustum((cx, cy), [(z0, w0, w0), (z0 + .5, w1, w1)], "gilt")
    m.spin((cx, cy), [(96.2, .45), (97.0, .45), (97.2, .12), (100.0, 0)], "gilt", 6)


def victoria(m):
    """The Victoria Tower (OSM 367642689): 21.6 m square to the 77-79 m parapet, octagonal corner turrets to 98 m, the iron crown and
    the flagstaff to 101.8 m; the Sovereign's Entrance arch in its south face."""
    cx, cy, h = -38.65, -124.1, 10.8
    m.box2(cx - h, cx + h, cy - h, cy + h, 2.0, 77.6, "pstone")
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (cx + sx * (h - .1), cy + sy * (h - .1))
            m.spin(c, [(2.5, 2.3), (86.4, 2.3), (86.4, 2.6), (87.4, 2.6), (87.4, 2.1), (95.6, 0)], "ptrim", 8, math.pi / 8)
            m.spin(c, [(95.0, .3), (98.0, 0)], "gilt", 6)
    m.box2(cx - 11.2, cx + 11.2, cy - 11.2, cy + 11.2, 76.6, 78.9, "ptrim")
    m.frustum((cx, cy), [(78.7, 10.5, 10.5), (89.5, 2.0, 2.0)], "spire")
    m.box2(cx - .7, cx + .7, cy - .7, cy + .7, 89.3, 92.0, "spire")
    m.spin((cx, cy), [(91.8, .22), (101.8, .12)], "ewhite", 6)
    m.spin((cx, cy), [(101.6, .3), (102.1, 0)], "gilt", 6)
    for k, (p, u, L) in enumerate(sides4(cx, cy, h)):
        for a in (L / 2 - 3.6, L / 2 + 3.6):
            m.obox(p, u, a - .5, a + .5, -.1, .6, 3.0, 80.2, "ptrim", open=True)
            m.spike(at(p, u, a, .25), .45, 80.1, 84.6, "ptrim")
        for a in (2.7, 5.4, 8.1, 10.8, 13.5, 16.2, 18.9):
            m.spike(at(p, u, a, .1), .3, 78.8, 81.6, "ptrim")
        for a in (L / 2 - 7.2, L / 2, L / 2 + 7.2):
            for z0, z1 in ((22.0, 33.0), (36.0, 47.0), (50.0, 61.0), (63.5, 74.5)):
                if k == 0 and a == L / 2 and z0 < 30 or m.lod and z0 < 45:   # the far version: the dark windows only
                    continue
                m.obox(p, u, a - 1.4, a + 1.4, -.1, .08, z0, z1, "pwin" if z0 > 45 else "pshade", open=True)
        if m.lod:
            continue
        for z0 in (20.6, 34.4, 48.4, 62.0, 75.6):
            m.obox(p, u, 2.6, L - 2.6, -.1, .25, z0, z0 + .7, "ptrim", open=True)
    p, u, L = sides4(cx, cy, h)[0]
    m.plate(p, u, arch(L / 2 - 4.6, L / 2 + 4.6, 3.6, 13.6, 19.8), -.1, .06, "ptrim")
    m.plate(p, u, arch(L / 2 - 3.4, L / 2 + 3.4, 3.8, 13.0, 18.2), -.1, .12, "pwin")


def central_tower(m):
    c, rot = (-12.0, -2.0), math.pi / 8
    m.spin(c, [(20.0, 9.0), (44.6, 9.0)], "pstone", 8, rot)
    m.spin(c, [(43.8, 9.4), (44.9, 9.4)], "ptrim", 8, rot)
    m.spin(c, [(44.7, 7.4), (88.0, 0)], "ptrim", 8, rot)
    m.spin(c, [(86.6, .35), (90.4, 0)], "gilt", 6)
    pts = [(c[0] + 9.0 * math.cos(rot + i * math.tau / 8), c[1] + 9.0 * math.sin(rot + i * math.tau / 8)) for i in range(8)]
    for i in range(8):
        p, q = pts[i], pts[(i + 1) % 8]
        L = math.dist(p, q)
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        m.plate(p, u, arch(2.0, L - 2.0, 29.0, 38.6, 41.4), -.1, .08, "pwin")
        m.spike(p, .55, 44.4, 50.0, "ptrim", 6, 0)


def westminster_hall(m):
    """Westminster Hall (OSM 367642704): walls to 15.4 m, the roof to its 30 m ridge (DSM 29-30), the north front's great window
    between two towers; the low range along its west side and the cloister on its east."""
    m.box2(-75.5, -49.5, 8.0, 85.5, 2.1, 15.4, "pstone")
    m.gable_y(-76.1, -48.9, 8.4, 85.2, 15.0, 30.0)
    m.box2(-76.3, -48.7, 85.0, 86.6, 2.2, 14.8, "pstone")
    m.gable_y(-76.3, -48.7, 85.0, 86.6, 14.6, 31.2, "pstone", "pstone")
    p, u = (-48.7, 86.6), (-1, 0)
    a = 13.8
    m.plate(p, u, arch(a - 4.6, a + 4.6, 12.5, 22.0, 27.4), -.1, .08, "pwin")
    if not m.lod:
        for da in (-2.3, 0, 2.3):
            m.plate(p, u, [(a + da - .13, 12.6), (a + da + .13, 12.6), (a + da + .13, 26.6 - abs(da) * 1.5),
                           (a + da - .13, 26.6 - abs(da) * 1.5)], -.1, .14, "ptrim")
        m.plate(p, u, [(a - 4.5, 17.2), (a + 4.5, 17.2), (a + 4.5, 17.5), (a - 4.5, 17.5)], -.1, .13, "ptrim")
    m.plate(p, u, arch(a - 2.8, a + 2.8, 3.8, 9.0, 11.8), -.1, .05, "ptrim")
    m.plate(p, u, arch(a - 2.0, a + 2.0, 4.0, 8.5, 10.6), -.1, .1, "pwin")
    for x0 in (-77.4, -54.0):
        m.box2(x0, x0 + 6.4, 83.8, 91.2, 2.3, 30.2, "pstone")
        m.box2(x0 - .3, x0 + 6.7, 83.5, 91.5, 29.4, 31.0, "ptrim")
        for x in (x0 + .3, x0 + 6.1):
            for y in (84.1, 90.9):
                m.spike((x, y), .4, 30.8, 34.0, "ptrim")
        if not m.lod:
            for z0 in (6.0, 13.0, 20.0):
                m.obox((x0 + 6.4, 91.2), (-1, 0), 2.2, 4.2, -.1, .07, z0, z0 + 4.4, "pwin", open=True)
    m.spin((-62.5, 46.8), [(28.0, 2.2), (32.4, 2.2), (32.4, 2.6), (33.2, 2.6), (37.5, 0)], "slate", 6)
    m.box2(-83.0, -75.2, 12.0, 80.0, 2.2, 11.0, "pstone")
    m.gable_y(-83.4, -74.8, 12.4, 79.6, 10.8, 13.4)
    m.facade((-83.0, 80.0), (-83.0, 12.0), 2.6, 11.6, (4.4, 9.4), [(7.1, 7.4)], (9.8, 11.25), bay=4.8, pinnacle=1.6)
    m.box2(-49.8, -44.7, 9.6, 79.4, 2.3, 12.8, "pstone")


def st_stephens(m):
    """St Stephen's Porch (OSM 367642700) and Hall (367642699): ridges 37-38.5 m; the porch's great west window on Old Palace Yard."""
    m.box2(-85.0, -52.0, -9.6, 10.2, 2.0, 33.6, "pstone")
    m.gable_x(-84.6, -52.4, -10.0, 10.6, 33.4, 38.6)
    m.gable_x(-85.6, -84.2, -10.2, 10.8, 33.0, 39.4, "pstone", "pstone")
    p, u = (-85.0, 10.2), (0, -1)
    a = 9.9
    m.plate(p, u, arch(a - 6.0, a + 6.0, 14.0, 26.5, 32.0), -.1, .1, "pwin")
    if not m.lod:
        for da in (-4.0, -2.0, 0, 2.0, 4.0):
            m.plate(p, u, [(a + da - .14, 14.1), (a + da + .14, 14.1), (a + da + .14, 30.8 - abs(da) * 1.1),
                           (a + da - .14, 30.8 - abs(da) * 1.1)], -.1, .16, "ptrim")
        m.plate(p, u, [(a - 5.9, 20.6), (a + 5.9, 20.6), (a + 5.9, 20.95), (a - 5.9, 20.95)], -.1, .15, "ptrim")
    m.plate(p, u, arch(a - 2.6, a + 2.6, 4.0, 9.5, 12.0), -.1, .14, "pwin")
    for y in (-10.2, 10.8):
        m.spin((-85.6, y), [(2.4, 1.7), (36.2, 1.7), (36.2, 2.0), (37.0, 2.0), (43.5, 0)], "ptrim", 8, math.pi / 8)
    m.facade((-85.0, -9.6), (-52.0, -9.6), 2.6, 34.4, (6.0, 30.6), [(12.6, 13.0), (20.2, 20.55)], (32.4, 33.9), bay=4.2)
    m.box2(-52.6, -22.8, -8.4, 8.0, 2.2, 31.2, "pstone")
    m.gable_x(-52.2, -23.4, -8.8, 8.4, 31.0, 37.2)
    m.facade((-52.0, -8.4), (-22.8, -8.4), 2.7, 32.0, (8.0, 28.6), [(15.2, 15.6)], (29.9, 31.45), bay=4.2)


def palace(lod):
    m = Kit(lod)
    palace_base(m)
    river_front(m)
    elizabeth(m)
    victoria(m)
    central_tower(m)
    westminster_hall(m)
    st_stephens(m)
    return m


# ---------------------------------------------------------------------------------------------------------------------------
# Westminster Bridge (Thomas Page, 1862): seven graduated segmental cast-iron arches on granite piers with pointed cutwaters,
# half-octagonal pilasters over the piers carrying triple lamp standards, an iron parapet. Frame: origin E 530464.65, N 179663.1;
# +x along the bridge eastward (bearing 91.47), +y upstream (north). Not structure only: the model carries the outer carriageway
# (asphalt slabs from 2.6 to 8.62 m either side of OSM's centreline) and the footways on deck(x), so the network's 5.5 m road
# must follow deck(x) to meet them. Within 2.6 m of the centreline nothing stands above the piers' 4.2 m tops, so the ridden road
# clears the lane rule whatever its profile.
BRIDGE_SITE, BRIDGE_BEARING = (530464.65, 179663.1), 1.47
# OSM's carriageway (ways 1254907848, 920237507, 920237508, 216998718) in the frame: x, y.
BRIDGE_LINE = [(-124.4, 0.0), (-87.1, -.74), (-57.9, -1.39), (-20.0, -1.11), (-13.5, -1.04), (124.4, 0.0)]
GAP = 2.6                     # half width of the carriageway strip kept clear above the piers
SPRING, PIER_TOP = 4.1, 4.2   # the arches spring just above the 3.2 m OD water
WEST, EAST, PIER = -127.5, 119.5, 3.2
SPANS_FT = (94, 107, 114, 120, 114, 107, 94)   # Page's graduated spans


def deck(x):
    """The deck over the carriageway's crown, from the LiDAR DSM: 8.8 m OD at the abutments, 10.6 m at mid-river."""
    return 10.57 - 1.12e-4 * x * x


def centre_y(x):
    pts = BRIDGE_LINE
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def spans():
    scale = (EAST - WEST - PIER * (len(SPANS_FT) - 1)) / sum(SPANS_FT)
    x, out = WEST, []
    for ft in SPANS_FT:
        out.append((x, x + ft * scale))
        x += ft * scale + PIER
    return out


def inner_y(side, x0, x1, clear=GAP):
    ys = [centre_y(x0 + (x1 - x0) * t / 20) for t in range(21)]
    return max(ys) + clear if side > 0 else min(ys) - clear


def bridge(lod):
    m = Kit(lod)
    xs_long = [-135.0] + [x for x in range(-130, 130, 10)] + [128.0]
    for k, (x0, x1) in enumerate(spans()):
        xm, c = (x0 + x1) / 2, (x1 - x0) / 2
        crown = deck(xm) - 1.55
        rise = crown - SPRING
        R = (c * c + rise * rise) / (2 * rise)
        half = math.asin(c / R)
        n = 8 if lod else 16
        arc = [(xm + R * math.sin(-half + 2 * half * i / n), crown - R + R * math.cos(-half + 2 * half * i / n)) for i in range(n + 1)]
        e = 2.0
        top = .25 if k % 2 else .30
        k_n = max(2, round((x1 - x0 + 2 * e) / 5))
        tops = [x1 + e - (x1 - x0 + 2 * e) * j / k_n for j in range(k_n + 1)]
        outline = [(x0 - e, SPRING - .1)] + arc + [(x1 + e, SPRING - .1)] + [(x, deck(x) - top) for x in tops]
        # colour per face: the soffit (the arc's faces) dark, the rest painted green
        faces = ["bgreen"] + ["bsoffit"] * n + ["bgreen"] * (len(outline) - n - 1)
        for side in (-1, 1):
            # neighbouring spans overlap over the piers: their faces stand 2 cm apart, and 15 cm off the deck's inner edge
            yi = inner_y(side, x0 - e, x1 + e, GAP + .15 + .02 * (k % 2))
            yo = side * (12.8 - .02 * (k % 2))
            m.loft([[(x, y, z) for x, z in outline] for y in (yi, yo)], faces + ["bgreen", "bgreen"])
            if lod:
                continue
            ring_out = [(xm + (R + .95) * math.sin(-half + 2 * half * i / n), crown - R + (R + .95) * math.cos(-half + 2 * half * i / n))
                        for i in range(n + 1)]
            ring_in = [(xm + (R - .08) * math.sin(-half + 2 * half * i / n), crown - R + (R - .08) * math.cos(-half + 2 * half * i / n))
                       for i in range(n + 1)]
            band = ring_in + ring_out[::-1]
            m.loft([[(x, y, z) for x, z in band] for y in (side * 12.7, side * 13.0)], "bgreen2")
            # roundels in the spandrels, as the pierced quatrefoil panels read from the river
            for t in (.18, .82):
                rx = x0 + (x1 - x0) * t
                rz = (crown - R + math.sqrt(max(0, R * R - (rx - xm) ** 2)) + .95 + deck(rx) - .8) / 2
                if deck(rx) - .8 - (rz) > .5:
                    rr = min(.75, (deck(rx) - .8 - rz) * .8)
                    m.loft([[(rx + rr * math.cos(i * math.tau / 10), y, rz + rr * math.sin(i * math.tau / 10)) for i in range(10)]
                            for y in (side * 12.7, side * 12.98)], "bgreen2")
    # piers with pointed cutwaters, the pilasters over them and the abutments
    piers = [x1 + PIER / 2 for x0, x1 in spans()[:-1]]
    for xp in piers:
        h = PIER / 2
        m.prism([(xp - h, -14.6), (xp, -18.2), (xp + h, -14.6), (xp + h, 14.6), (xp, 18.2), (xp - h, 14.6)], -1.5, PIER_TOP, "granite")
        for side in (-1, 1):
            m.spin((xp, side * 13.0), [(3.6, 1.75), (deck(xp) + 1.25, 1.75)], "granite", 8, math.pi / 8)
            m.spin((xp, side * 13.0), [(3.75, 2.05), (4.6, 2.05)], "granite", 8, math.pi / 8)
    for xa0, xa1 in ((-140.0, WEST + 1.0), (EAST - 1.0, 131.0)):
        for side in (-1, 1):
            yi = inner_y(side, xa0, xa1, GAP + .25)
            ys = sorted((yi, side * 14.6))
            m.loft([[(x, ys[0], 1.0), (x, ys[1], 1.0), (x, ys[1], deck(x) - .9), (x, ys[0], deck(x) - .9)] for x in (xa0, xa1)],
                   "granite")
    # deck structure, footways, cornice and parapet, lofted along the profile
    for side in (-1, 1):
        def run(y0, y1, z0, z1, color, inner=False, end=0.0):
            rings = []   # each run ends a little apart from the others: no two end faces share a plane
            for x in [xs_long[0] - end] + xs_long[1:-1] + [xs_long[-1] + end]:
                a = centre_y(x) + side * GAP if inner else y0
                ya, yb = sorted((a, y1))
                rings.append([(x, ya, deck(x) + z0), (x, yb, deck(x) + z0), (x, yb, deck(x) + z1), (x, ya, deck(x) + z1)])
            m.loft(rings, color)
        run(None, side * 8.62, -.68, -.08, "asphalt", inner=True)
        run(side * 8.55, side * 12.6, -.40, .12, "paving", end=.1)
        run(side * 12.62, side * 13.18, -.78, -.34, "bgreen", end=.2)
        run(side * 12.58, side * 12.96, -.32, 1.10, "bgreen", end=.3)
        if not lod:
            run(side * 12.52, side * 13.02, 1.04, 1.17, "bgreen2", end=.4)
    # triple lamp standards on the pilasters and at the ends
    for xp in piers + [WEST - 4.0, EAST + 4.0]:
        for side in (-1, 1):
            lamp(m, (xp, side * 13.0), deck(xp) + (1.25 if xp in piers else 1.12))
    return m


def lamp(m, c, z):
    """A triple lamp standard (HE 1066172): plinth, clustered column, twin bracketed lanterns and a crowning one. The far version
    keeps all three lanterns, square: their spread is the lamp's outline."""
    sides = 4 if m.lod else 6
    m.spin(c, [(z - .1, .55), (z + .9, .5), (z + .9, .38), (z + 1.2, .3), (z + 1.2, .25), (z + 4.1, .2), (z + 4.1, .36),
               (z + 4.45, .36)], "lgreen", sides)
    lantern(m, c, z + 4.35, 1.0, sides)
    for d in (-1, 1):
        q = (c[0] + d * 1.15, c[1])
        m.beam((c[0] + d * .05, c[1], z + 3.55), (q[0], q[1], z + 3.95), .07, "lgreen", 4)
        lantern(m, q, z + 3.85, .8, sides)


def lantern(m, c, z, s, sides=6):
    """An octagonal-capped lantern: base, glass, roof and gilt finial in one piece, coloured by band."""
    levels = [(z, .18), (z + .22, .38), (z + .3, .34), (z + 1.0, .42), (z + 1.05, .5), (z + 1.15, .5), (z + 1.5, .08), (z + 1.85, 0)]
    bands = ["lgreen", "lgreen", "lglass", "lgreen", "lgreen", "lgreen", "gilt"]
    m.spin(c, [(z + (h - z) * s, r * s) for h, r in levels], [b for b in bands for _ in range(sides)] + ["lgreen"], sides)


# ---------------------------------------------------------------------------------------------------------------------------
# The London Eye: a 120 m rim on a cantilevered spindle carried by the A-frame on the land side, 32 capsules outside the rim.
# Frame: origin E 530604.1, N 179943.3 (OSM 204068874's centre); +y on bearing 5.8 (along the river), +x inland, the axle.
# The DSM puts the wheel's plane about 2 m riverward of OSM's outline and the top capsule at 137.4 m OD; OSM 1133007198 the
# legs' feet; 153273222 the boarding pier, whose deck the bottom capsule reaches.
EYE_SITE, EYE_BEARING = (530604.1, 179943.3), 5.8
# The pier as boxes (OSM 153273222 has 40 corners): the deck east of the wheel and the two arms round its frames' openings.
PLATFORM = [(3.9, 12.9, -31.8, 29.2), (-8.7, 4.2, -31.2, -28.3), (-8.6, -4.2, -28.4, -17.2), (-4.3, 4.2, -21.9, -17.2),
            (-8.6, 4.2, 28.1, 31.0), (-8.6, -4.2, 17.0, 28.2), (-4.3, 4.2, 17.0, 21.6)]
WHEEL_X, HUB_Z, RIM, CHORD_IN, CAPSULE_R = -2.0, 71.6, 60.5, 57.6, 64.0


def wheel_point(x, r, t, z=HUB_Z):
    return (x, r * math.cos(t), z + r * math.sin(t))


def chord(m, x, r, half, count, color):
    """A rim chord: a square tube round the hub."""
    rings = []
    for i in range(count):
        t = i * math.tau / count
        rad, ax = Vector((0, math.cos(t), math.sin(t))), Vector((1, 0, 0))
        c = Vector(wheel_point(x, r, t))
        rings.append([tuple(c + rad * dr + ax * dx) for dr, dx in ((-half, -half), (half, -half), (half, half), (-half, half))])
    m.loft(rings, color, wrap=True)


def tube_x(m, levels, color, sides=12):
    """A solid of revolution about the axle: (x, r) levels."""
    m.loft([[(x, r * math.cos(i * math.tau / sides), HUB_Z + r * math.sin(i * math.tau / sides)) for i in range(sides)]
            for x, r in levels], color)


def eye(lod):
    m = Kit(lod)
    for k, (x0, x1, y0, y1) in enumerate(PLATFORM):
        m.box2(x0, x1, y0, y1, .5 + .02 * k, 5.6 + .02 * k, "econc")   # overlapping boxes: no two tops in one plane
    n = 32 if lod else 64
    chord(m, WHEEL_X, CHORD_IN, .55, n, "ewhite")
    for dx in (-1.5, 1.5):
        chord(m, WHEEL_X + dx, RIM, .45, n, "ewhite")
    tube_x(m, [(-9.0, .9), (-8.0, 1.6), (9.0, 1.6), (10.0, 1.0)], "ewhite", 8 if lod else 12)
    for fx in (-6.5, 2.5):
        tube_x(m, [(fx - .4, 3.2), (fx + .4, 3.2)], "ewhite", 8 if lod else 12)
    caps = 32
    for i in range(n // 2 if lod else n):
        t = (i + .5) * math.tau / (n // 2 if lod else n)
        fx = -6.5 if i % 2 else 2.5
        m.beam(wheel_point(fx, 2.6, t), wheel_point(WHEEL_X, CHORD_IN, t), .14 if lod else .16, "ewhite", 4)
    if not lod:
        for i in range(n):
            t0, t1 = i * math.tau / n, (i + .5) * math.tau / n
            dx = 1.5 if i % 2 else -1.5
            m.beam(wheel_point(WHEEL_X, CHORD_IN, t0), wheel_point(WHEEL_X + dx, RIM, t1), .12, "ewhite", 4)
            m.beam(wheel_point(WHEEL_X + dx, RIM, t1), wheel_point(WHEEL_X, CHORD_IN, (i + 1) * math.tau / n), .12, "ewhite", 4)
    for k in range(caps):
        t = -math.pi / 2 + k * math.tau / caps
        cy, cz = CAPSULE_R * math.cos(t), HUB_Z + CAPSULE_R * math.sin(t)
        sides = 6 if lod else 8
        levels = [(-4.0, 0), (-3.6, 1.15), (-2.6, 1.9), (0, 2.1), (2.6, 1.9), (3.6, 1.15), (4.0, 0)]
        rings = [[(WHEEL_X + x, cy, cz)] if r == 0 else
                 [(WHEEL_X + x, cy + r * math.cos(j * math.tau / sides), cz + r * math.sin(j * math.tau / sides)) for j in range(sides)]
                 for x, r in levels]
        m.loft(rings, ["ewhite"] * sides + ["eglass"] * sides * 4 + ["ewhite"] * sides)
        for dx in (-1.5, 1.5):
            m.beam(wheel_point(WHEEL_X + dx, RIM - .1, t), wheel_point(WHEEL_X + dx, CAPSULE_R - .3, t), .22, "ewhite", 4)
    for s in (-1, 1):
        foot = (38.6, s * 13.4, 4.2)
        m.box2(foot[0] - 2.2, foot[0] + 2.2, foot[1] - 2.2, foot[1] + 2.2, 3.4, 6.2, "econc")
        m.beam(foot, (5.0, s * .6, HUB_Z), 1.15, "ewhite", 8 if not lod else 6, tip=.8)
    # the landing under the bottom capsule, between the pier's two arms (the capsule rests on it)
    m.box2(WHEEL_X - 5.0, 4.3, -7.5, 7.5, .6, HUB_Z - CAPSULE_R - 2.1 + .02, "econc")
    return m


# ---------------------------------------------------------------------------------------------------------------------------
# County Hall (Ralph Knott, 1911-33; HE 1358192): five storeys of Portland stone over a rusticated ground floor, the steep tiled
# mansard with dormers, the concave crescent to the river with its giant Ionic order, a copper lantern over it, tall chimneys.
# Frame: origin E 530660, N 179795; +y on bearing 6 (the river face), +x inland. OSM relation 1789966 (simplified, the courts
# left out: they are not seen from a street) and the crescent's forecourt building 315860437; heights from the DSM: cornice
# 27-28 m, the mansard's crest 36-38 m, the lantern 53 m.
CH_SITE, CH_BEARING = (530660.0, 179795.0), 6.0
CH_RING = [(-46.8, -28.3), (-46.8, -41.8), (-41.1, -43.3), (-41.7, -113.2), (35.7, -118.0), (63.4, 106.5), (-42.7, 112.8),
           (-42.4, 41.3), (-46.9, 41.3), (-46.9, 28.2), (-40.8, 25.9), (-36.6, 23.4), (-32.0, 19.9), (-28.2, 16.0), (-25.9, 12.1),
           (-24.5, 8.6), (-23.1, 4.6), (-22.6, 0.4), (-22.7, -3.8), (-23.3, -8.6), (-24.9, -12.9), (-26.5, -16.4),
           (-28.3, -19.8), (-31.0, -23.0), (-34.1, -26.1), (-37.5, -28.0)]
CRESCENT = CH_RING[10:]
FORECOURT = [(-49.3, -24.6), (-44.3, -24.6), (-44.2, -26.0), (-37.9, -27.5), (-34.1, -26.1), (-28.3, -19.8), (-24.9, -12.9),
             (-23.3, -8.6), (-22.6, 0.4), (-23.1, 4.6), (-25.9, 12.1), (-28.2, 16.0), (-32.0, 19.9), (-40.8, 25.9),
             (-44.0, 26.0), (-44.2, 20.8), (-48.9, 20.9)]


def inset(ring, d):
    """The ring moved d inward (anticlockwise ring: inward is left), each corner on its edges' offsets."""
    out = []
    for i in range(len(ring)):
        p0, p1, p2 = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % len(ring)])
        e0, e1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        l0, l1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        b = (l0 + l1).normalized()
        out.append(tuple(p1 + b * d / max(.3, b.dot(l0))))
    return out


def along(line, out, count):
    """count points evenly along a polyline, `out` metres to its right."""
    lengths = [math.dist(p, q) for p, q in zip(line, line[1:])]
    total, pts = sum(lengths), []
    for k in range(count):
        s = total * (k + .5) / count
        for (p, q), L in zip(zip(line, line[1:]), lengths):
            if s <= L:
                t = s / L
                pts.append((p[0] + (q[0] - p[0]) * t + (q[1] - p[1]) / L * out, p[1] + (q[1] - p[1]) * t - (q[0] - p[0]) / L * out))
                break
            s -= L
    return pts


def county_hall(lod):
    m = Kit(lod)
    m.prism(CH_RING, 1.2, 27.5, "portland")
    lo, hi = inset(CH_RING, .3), inset(CH_RING, 4.0)
    m.loft([[(x, y, 27.3) for x, y in lo], [(x, y, 36.4) for x, y in hi]], "chroof")
    ring = CH_RING + CH_RING[:1]
    for i, (p, q) in enumerate(zip(ring, ring[1:])):
        L = math.dist(p, q)
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        m.obox(p, u, .3, L - .3, -.1, .55, 25.8, 27.7, "portland", open=True)
        if not lod:   # the far version keeps the windows, dormers and chimneys: only the string courses go
            m.obox(p, u, .3, L - .3, -.1, .3, 10.4, 11.3, "portland", open=True)
            m.obox(p, u, .3, L - .3, -.1, .16, 5.1, 5.5, "portland", open=True)
            for z0 in (15.9, 19.7):
                m.obox(p, u, .3, L - .3, -.1, .16, z0, z0 + .32, "portland", open=True)
        bays = max(1, round(L / 4.2))
        step = L / bays
        for k in range(bays):
            a = (k + .5) * step
            w = min(1.0, .27 * step)
            m.obox(p, u, a - w, a + w, -.1, .07, 6.4, 9.6, "chwin", open=True)
            m.obox(p, u, a - w, a + w, -.1, .07, 12.4, 24.4, "chwin", open=True)
            if L > 8 and 3.0 < a < L - 3.0:   # none in the corner bays, where two faces' dormers would meet
                for b0, z0, z1, wd in ((-4.4, 28.3 + .03 * (i % 2), 31.1 + .03 * (i % 2), .8),
                                       (-5.8, 32.0 + .03 * (i % 2), 34.2 + .03 * (i % 2), .6)):
                    if b0 < -5 and k % 2:
                        continue
                    front = b0 + 3.5
                    m.obox(p, u, a - wd, a + wd, b0, front, z0, z1, ["portland", "portland", "chwin", "portland", "chroof", "chroof"],
                           open=True)
        for t in range(1, int(L // 22) + 1):
            a = L * t / (int(L // 22) + 1)
            m.obox(p, u, a - 1.6, a + 1.6, -5.6, -4.2, 34.0, 40.6, "portland")
    m.prism([(x, y) for x, y in hi], 36.2, 36.8, "chroof")
    # the forecourt building and the crescent's giant order, entablature and lantern
    m.prism(FORECOURT, 1.4, 10.6, "portland")
    cres = CRESCENT
    for c in along(cres, 1.7, 20 if not lod else 7):
        m.spin(c, [(10.5, .78), (11.2, .78), (11.2, .62), (23.6, .5), (23.6, .82), (24.3, .82)], "portland", 8 if not lod else 6)
    band_out, band_in = [], []
    for (x0, y0), (x1, y1) in zip(cres, cres[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        band_out.append(((x0 + x1) / 2 + nx * 2.6, (y0 + y1) / 2 + ny * 2.6))
        band_in.append(((x0 + x1) / 2 - nx * .3, (y0 + y1) / 2 - ny * .3))
    m.prism(band_in + band_out[::-1], 24.2, 25.9, "portland")
    c = (-18.0, -1.5)
    m.frustum(c, [(27.0, 3.4, 3.4), (41.2, 3.4, 3.4)], "portland")
    m.spin(c, [(41.0, 2.9), (46.4, 2.9), (46.4, 3.2), (47.2, 3.2), (49.5, 2.0), (53.6, 0)], "copper", 8, math.pi / 8)
    return m


# ---------------------------------------------------------------------------------------------------------------------------
# Westminster Abbey (the church: OSM way 364313092). Frame: origin E 530080, N 179491; +x east along the church's axis (bearing
# 94 degrees), +y north. DSM: the west towers' roofs 63-64 m OD, the high roofs' ridges 45-47, the clerestory eaves about 34, the
# aisles 25-28, the crossing's lantern 51-53, Henry VII's chapel 27-31, the ground 4-5. The plan's parts follow the OSM outline:
# the towers x -78..-69, the nave to the crossing (x -4..10), the north transept's front at y 36, Henry VII's chapel to x 80.
ABBEY_SITE, ABBEY_BEARING = (530080.0, 179491.0), 4.0
NAVE_PIERS = (-60.5, -54.7, -49.0, -42.8, -37.1, -31.3, -25.6, -19.9, -14.1)   # the north aisle's buttresses (OSM)
CHAPELS = [(18.4, -18.3), (23.8, -18.0), (24.5, -16.4), (25.8, -19.4), (30.8, -21.1), (34.9, -19.8), (36.2, -15.2), (41.3, -16.6),
           (44.0, -14.2), (44.8, -15.0), (46.4, -10.9), (45.5, 15.8), (40.7, 18.0), (37.1, 15.9), (35.3, 20.1), (30.6, 22.3),
           (25.7, 20.6), (25.6, 19.1), (18.4, 19.5)]
HENRY7 = [(45.2, -11.9), (46.4, -10.9), (48.6, -11.5), (50.2, -10.8), (52.8, -11.4), (54.5, -10.6), (57.2, -11.3), (60.7, -10.6),
          (61.4, -11.2), (65.0, -10.5), (66.7, -11.1), (67.7, -10.0), (70.1, -10.3), (71.8, -9.1), (73.9, -9.8), (74.9, -7.5),
          (77.4, -6.8), (78.0, -4.4), (80.2, -3.4), (79.2, -1.3), (80.4, 1.0), (79.2, 3.3), (80.1, 5.4), (77.9, 6.4), (77.3, 8.7),
          (74.8, 9.5), (73.8, 11.6), (72.1, 11.5), (70.2, 12.6), (67.6, 12.1), (66.4, 13.0), (64.8, 12.2), (62.1, 12.9), (60.4, 12.2),
          (57.8, 12.9), (54.3, 12.2), (53.6, 12.8), (51.9, 12.1), (49.4, 12.7), (46.1, 11.9), (45.2, 12.6)]


_bases = [0]


def base():
    """A buried footing's height, a few millimetres lower for each part, so no two parts' bottoms share a plane (the QA gate's
    z-fighting); every one is under the 4-5 m OD ground."""
    _bases[0] += 1
    return 3.0 - .004 * _bases[0]


def lancets(m, p, u, L, n, z0, spring, crown, frac=.5, color="abwin", a0=0.0):
    """n pointed windows evenly along a wall's length L from a0 (outward to u's right), each frac of its bay wide."""
    step = L / n
    for i in range(n):
        a = a0 + (i + .5) * step
        opening(m, p, u, a - frac * step / 2, a + frac * step / 2, z0, spring, crown, w=.22, glass=color)


def head(a0, a1, spring, crown, a):
    """The height of a pointed head (arch's straight-sided point) over a, between its jambs a0 and a1."""
    mid = (a0 + a1) / 2
    return spring + (crown - spring) * (1 - abs(a - mid) / (mid - a0))


def opening(m, p, u, a0, a1, z0, spring, crown, lights=2, transoms=(), glass="abwin", lit=True, w=.3, d=.32):
    """A recessed pointed opening (1.5): the glass set back just proud of the wall's face (on the glazing material when lit, so the
    rich glass and the night windows take it) inside a stone surround standing d out of the wall: jambs, a sill and a hood over the
    point; mullions run up into the head as its tracery and transoms cross the lights. Every front lies on its own plane (glass .03,
    transoms .13, mullions .16, jambs d, the sill d + .04, the hood d + .06), so none z-fights; backs are buried in the wall."""
    e, mid = .06, (a0 + a1) / 2
    m.plate(p, u, arch(a0 - e, a1 + e, z0 - e, spring, crown + e), -.1, .03, glass, sheen=lit)
    for j0, j1 in ((a0 - w, a0), (a1, a1 + w)):
        m.obox(p, u, j0, j1, -.1, d, z0 - .15, spring + .12, "abtrim", open=True)
    m.obox(p, u, a0 - w - .1, a1 + w + .1, -.1, d + .04, z0 - .3, z0, "abtrim", open=True)
    # the hood: a label a little wider than the jambs (so no side shares their plane), its halves crossing at the point by 1 cm a
    # side and standing 2 cm apart, so they share no vertex or face
    h, o = w * 1.5, w + .03
    m.plate(p, u, [(a0 - o, spring), (a0, spring), (mid + .01, crown), (mid + .01, crown + h), (a0 - o, spring + h)], -.1, d + .06,
            "abtrim")
    m.plate(p, u, [(mid - .01, crown + h), (mid - .01, crown), (a1, spring), (a1 + o, spring), (a1 + o, spring + h)], -.1, d + .08,
            "abtrim")
    t = min(.11, (a1 - a0) / lights * .12)
    for k in range(1, lights):
        a = a0 + k * (a1 - a0) / lights
        m.plate(p, u, [(a - t, z0 - .05), (a + t, z0 - .05), (a + t, head(a0, a1, spring, crown, a + t) - .02),
                       (a - t, head(a0, a1, spring, crown, a - t) - .02)], -.1, .16, "abtrim")
    for z in transoms:
        m.obox(p, u, a0 - .02, a1 + .02, -.1, .13, z - .09, z + .09, "abtrim", open=True)


def lean_to(m, x0, x1, y_in, y_out, z_in, z_out, color="abroof"):
    """An aisle's lean-to roof from the clerestory (y_in, z_in) down to the aisle wall (y_out, z_out), from x0 to x1."""
    t = .3 if y_out > y_in else -.3
    y_out -= t / 2                      # inside the aisle wall, and its ends inside the aisle's, so no face lies in theirs
    x0, x1 = x0 + .2, x1 - .2
    prof = [(y_in, z_out - .4), (y_out, z_out - .4), (y_out, z_out), (y_out - t, z_out + .05), (y_in, z_in)]
    m.loft([[(x, y, z) for y, z in prof] for x in (x0, x1)], color)


def abbey_tower(m, x0, x1, y0, y1, north):
    lod = m.lod
    m.box2(x0, x1, y0, y1, base(), 63.6, "abstone")
    m.box2(x0 - .35, x1 + .35, y0 - .35, y1 + .35, 62.7, 64.5, "abtrim")   # the pierced parapet's band
    for cx, sx in ((x0, -1), (x1, 1)):
        for cy, sy in ((y0, -1), (y1, 1)):
            xs, ys = sorted((cx - sx * .7, cx + sx * .9)), sorted((cy - sy * .7, cy + sy * .9))
            m.box2(*xs, *ys, base(), 57.8, "abstone")                            # clasping buttresses, set back near the top
            xs, ys = sorted((cx - sx * .5, cx + sx * .62)), sorted((cy - sy * .5, cy + sy * .62))
            m.box2(*xs, *ys, 57.6, 63.9, "abtrim")
            c = (cx + sx * .12, cy + sy * .12)
            m.spin(c, [(63.7, .95), (66.9, .95), (66.9, 1.12), (67.5, 1.12), (67.5, .7), (71.2, 0)], "abtrim", 8 if not lod else 6)
            if not lod:
                for k in range(4):
                    a = k * math.pi / 2 + math.pi / 4
                    m.spike((c[0] + 1.0 * math.cos(a), c[1] + 1.0 * math.sin(a)), .14, 66.8, 68.4, "abtrim")
                for z in (68.3, 69.6):   # crockets up the spire's eight arrises (1.5)
                    r = .7 * (71.2 - z) / 3.7
                    for k in range(8):
                        a = k * math.tau / 8
                        m.spike((c[0] + r * math.cos(a), c[1] + r * math.sin(a)), .09, z, z + .45, "abtrim")
    for p, u, L in sides4((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2):
        if not lod:
            for a in (L * .3, L * .5, L * .7):   # the parapet's pinnacles between the corner turrets (1.5)
                m.spike(at(p, u, a, .12), .17, 64.4, 66.3, "abtrim")
        if u[1] == 0 and abs(p[1]) < 10:   # the face against the nave
            continue
        mid = L / 2
        # the belfry's louvred two-light opening and the windows below it
        opening(m, p, u, mid - 1.9, mid + 1.9, 50.2, 57.8, 60.6, transoms=(54.0,), lit=False, w=.25)   # louvres, unlit
        if lod:
            continue
        for z0 in (32.6, 40.8, 49.2):
            m.obox(p, u, .2, L - .2, -.1, .3, z0, z0 + .55, "abtrim", open=True)
        for a in (L * .22, L * .78):
            m.obox(p, u, a - .3, a + .3, -.1, .24, 33.2, 62.6, "abtrim", open=True)   # panel buttresses
        if u != (0, 1):   # not the east face, buried in the aisle's roof
            opening(m, p, u, mid - 1.5, mid + 1.5, 19.5, 28.6, 31.4, transoms=(24.0,))
        if u == (0, -1):   # the west faces: the clock on the north tower, a roundel on the south
            ring = [(mid + 1.75 * math.cos(t * math.tau / 16), 45.0 + 1.75 * math.sin(t * math.tau / 16)) for t in range(16)]
            dial = [(mid + 1.45 * math.cos(t * math.tau / 16), 45.0 + 1.45 * math.sin(t * math.tau / 16)) for t in range(16)]
            m.plate(p, u, ring, -.1, .1, "gilt" if north else "abtrim")
            m.plate(p, u, dial, -.1, .16, "abclock" if north else "abwin")


def abbey(lod):
    m = Kit(lod)
    _bases[0] = 0
    # the nave, transept and choir's high vessels, their aisles and the crossing's lantern
    m.box2(-78.0, -4.0, -6.6, 6.6, base(), 34.6, "abstone")
    m.gable_x(-78.0, -3.0, -6.6, 6.6, 34.4, 45.8, "abroof", "abstone")   # into the crossing's lantern
    m.box2(-4.2, 10.2, -31.0, 35.4, base(), 34.7, "abstone")
    m.gable_y(-4.2, 10.2, -31.0, 35.4, 34.5, 46.6, "abroof", "abstone")
    m.box2(9.8, 31.2, -6.6, 6.6, base(), 34.5, "abstone")
    m.gable_x(9.0, 31.0, -6.6, 6.6, 34.3, 45.2, "abroof", "abstone")
    apse = [(31.0, -6.6), (34.2, -4.6), (35.6, 0.0), (34.2, 4.6), (31.0, 6.6)]
    m.prism(apse, base(), 34.4, "abstone")
    m.loft([[(30.6 if x < 31.5 else x, y, 34.2) for x, y in apse], [(30.6, 0.0, 45.0)]], "abroof")   # its back inside the choir's roof
    m.box2(-69.4, -8.9, 6.0, 13.6, base(), 25.0, "abstone")       # north aisle
    m.box2(-69.4, -8.9, -12.6, -6.0, base(), 25.3, "abstone")     # south aisle
    m.box2(-65.0, -8.8, -16.4, -12.3, base(), 14.2, "abshade")    # the cloister's north walk against it
    for x0, x1, y0, y1, top in ((-9.1, -3.8, 12.9, 35.9, 25.6), (9.8, 18.6, 12.7, 36.0, 25.5),
                                (-9.0, -3.8, -31.4, -12.0, 25.6), (9.8, 18.8, -31.4, -12.0, 25.5), (9.6, 31.0, -12.9, 12.9, 25.2)):
        m.box2(x0, x1, y0, y1, base(), top, "abstone")
    m.prism(CHAPELS, base(), 20.8, ["abstone"] * len(CHAPELS) + ["abroof", "abroof"])
    lean_to(m, -69.4, -8.9, 6.5, 13.6, 28.4, 25.08)
    lean_to(m, -69.4, -8.9, -6.5, -12.6, 28.2, 25.38)
    m.box2(-3.4, 9.4, -6.8, 6.8, 30.0, 51.4, "abstone")
    m.box2(-3.75, 9.75, -7.15, 7.15, 50.6, 52.2, "abtrim")
    for cx in (-3.4, 9.4):
        for cy in (-6.8, 6.8):
            m.spin((cx, cy), [(50.0, .8), (53.3, .8), (55.6, 0)], "abtrim", 8 if not lod else 4)
    # Henry VII's chapel: its bays' polygonal windows between octagonal turrets with ogee caps, a clerestory over them
    m.prism(HENRY7, base(), 26.8, ["abstone"] * len(HENRY7) + ["abroof", "abroof"])
    m.box2(46.0, 77.0, -5.6, 5.6, 20.0, 30.4, ["abstone"] * 4 + ["abroof", "abroof"])
    n = len(HENRY7)
    for i, (x, y) in enumerate(HENRY7):
        (xa, ya), (xb, yb) = HENRY7[i - 1], HENRY7[(i + 1) % n]
        if x > 47 and (x - xa) * (yb - y) - (y - ya) * (xb - x) > .5:   # the bays' outer corners
            m.spin((x, y), [(base(), .8), (29.4, .8), (29.4, .98), (30.2, .98), (30.2, .7), (32.8, 0)], "abtrim", 8 if not lod else 4)
    for i in range(n):
        (x0, y0), (x1, y1) = HENRY7[i], HENRY7[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        if not lod and L > 2.2 and x0 > 46.5 and x1 > 46.5:
            u = ((x1 - x0) / L, (y1 - y0) / L)
            m.obox((x0, y0), u, .45, L - .45, -.1, .07, 6.5, 23.5, "abwin", sheen=True, open=True)
            for k in (1, 2):   # its mullions and transoms (1.5)
                a = .45 + (L - .9) * k / 3
                m.obox((x0, y0), u, a - .08, a + .08, -.1, .16, 6.4, 23.6, "abtrim", open=True)
            for z in (12.2, 17.9):
                m.obox((x0, y0), u, .43, L - .43, -.1, .13, z - .08, z + .08, "abtrim", open=True)
    # the west front: the towers, the great west window under the gable, the porch and its door
    abbey_tower(m, -78.2, -69.2, 5.5, 15.6, True)
    abbey_tower(m, -78.2, -69.2, -15.6, -5.5, False)
    west = ((-78.0, 6.6), (0, -1))
    opening(m, *west, 2.6, 10.6, 17.5, 31.2, 37.6, lights=6, transoms=(21.6, 25.8), w=.4, d=.45)   # the great west window
    for k in range(8):   # the niches of the west front over the porch
        a = 2.45 + k * 1.1
        opening(m, *west, a, a + .6, 14.0, 15.9, 16.6, lights=1, glass="abshade", lit=False, w=.14, d=.24)
    m.obox(*west, .2, 13.0, -.1, .3, 34.0, 35.0, "abtrim", open=True)
    m.box2(-80.3, -77.6, -6.0, 6.0, base(), 13.6, "abshade")
    opening(m, (-80.3, 6.0), (0, -1), 3.8, 8.2, 3.2, 8.4, 11.2, lights=2, lit=False, w=.5, d=.5)   # the west door
    for a in (1.2, 2.3, 9.1, 10.2):   # the porch's niches either side of it
        opening(m, (-80.3, 6.0), (0, -1), a, a + .6, 5.0, 8.6, 9.4, lights=1, glass="abshade", lit=False, w=.14, d=.24)
    # the north transept's front: its rose under the gable, the porches below, the turrets either side
    front = ((10.2, 35.4), (-1, 0))
    rose = [(7.2 + 4.8 * math.cos(t * math.tau / 24), 36.2 + 4.8 * math.sin(t * math.tau / 24)) for t in range(24)]
    m.plate(*front, rose, -.1, .08, "abwin", sheen=True)
    opening(m, *front, 4.9, 9.5, 3.5, 11.2, 14.6, lit=False, w=.45, d=.4)   # the portals, recessed in their orders (1.5)
    opening(m, (-3.8, 35.9), (-1, 0), 2.3, 4.3, 3.5, 9.0, 11.2, lights=1, lit=False, w=.3)
    opening(m, (18.6, 36.0), (-1, 0), 2.2, 6.6, 3.5, 9.6, 12.6, lit=False, w=.3)
    for c, r, top, tip in (((-4.4, 35.6), 1.4, 46.2, 54.0), ((10.4, 35.6), 1.4, 46.2, 54.0), ((-9.3, 35.7), 1.0, 37.0, 43.2),
                           ((18.4, 35.8), 1.0, 37.0, 43.2)):
        m.spin(c, [(base(), r), (top, r), (top, r + .2), (top + .7, r + .2), (top + .7, r * .78), (tip, 0)], "abstone",
               8 if not lod else 6, math.pi / 8)
    if not lod:
        for t in range(12):   # the rose's spokes and boss
            a = t * math.tau / 12
            ca, sa = math.cos(a), math.sin(a)
            m.plate(*front, [(7.2 + 1.0 * ca - .12 * sa, 36.2 + 1.0 * sa + .12 * ca), (7.2 + 4.75 * ca - .12 * sa, 36.2 + 4.75 * sa + .12 * ca),
                             (7.2 + 4.75 * ca + .12 * sa, 36.2 + 4.75 * sa - .12 * ca), (7.2 + 1.0 * ca + .12 * sa, 36.2 + 1.0 * sa - .12 * ca)],
                    -.1, .15, "abtrim")
        m.plate(*front, [(7.2 + 1.1 * math.cos(t * math.tau / 12), 36.2 + 1.1 * math.sin(t * math.tau / 12)) for t in range(12)],
                -.1, .2, "abtrim")
        m.plate(*front, [(3.8, 14.0), (10.6, 14.0), (7.2, 20.4)], -.1, .5, "abtrim")   # the porch's gable
        # the rose's moulded ring (1.5), proud of the wall round the glass
        ring = [[(*at(front[0], front[1], 7.2 + r * math.cos(t * math.tau / 24), b), 36.2 + r * math.sin(t * math.tau / 24))
                 for r, b in ((4.7, .36), (5.5, .36), (5.5, -.1), (4.7, -.1))] for t in range(24)]
        m.loft(ring, "abtrim", wrap=True)
        for k in range(5):   # the arcade under the rose
            opening(m, *front, 1.7 + k * 2.24, 3.3 + k * 2.24, 25.2, 27.9, 28.8, lights=1, w=.16)
        for p, a in (((-3.8, 35.9), 3.3), ((18.6, 36.0), 2.4), ((18.6, 36.0), 5.4)):
            opening(m, p, (-1, 0), a - .8, a + .8, 16.5, 22.0, 24.6, lights=1, w=.2)
    # buttresses, flyers and windows along the nave's north and south sides, the transept's and the choir's
    piers = [(x, 13.4, 16.9, 28.6, 13.6, 6.75) for x in NAVE_PIERS] + [(x, -12.4, -16.6, 28.2, -12.8, -6.75) for x in NAVE_PIERS]
    for x, y_in, y_out, top, y_flyer, y_wall in piers:
        ys = sorted((y_in, y_out))
        m.box2(x - .7, x + .7, *ys, base(), top, "abstone")
        m.spike((x, (y_in + y_out) / 2), .62, top - .1, top + 4.6, "abtrim")
        m.beam((x, y_flyer, top - .7), (x, y_wall, 32.3), .4, "abstone", 4)
    for x, y in ((-10.6, 18.7), (-10.6, 24.7), (-10.6, 31.8), (20.1, 24.7), (20.1, 31.9), (-10.5, -23.1), (-10.5, -30.0),
                 (20.1, -23.0), (19.6, -30.5)):
        x0, x1 = (-12.1, -8.6) if x < 0 else (18.2, 21.6)
        m.box2(x0, x1, y - .65, y + .65, base(), 27.4, "abstone")
        m.spike(((x0 + x1) / 2, y), .55, 27.3, 31.6, "abtrim")
    bays = [-69.4] + list(NAVE_PIERS) + [-8.9]
    for xa, xb in zip(bays, bays[1:]):   # the nave's windows, in the far version too: its tone from Whitehall
        L = xb - xa
        opening(m, (xb, 6.6), (-1, 0), .24 * L, .76 * L, 28.8, 32.2, 33.8, w=.22)           # clerestory, two lights
        opening(m, (xa, -6.6), (1, 0), .24 * L, .76 * L, 28.8, 32.2, 33.8, w=.22)
        opening(m, (xb, 13.6), (-1, 0), .22 * L, .78 * L, 7.5, 17.2, 21.2, transoms=(12.4,), w=.24)   # north aisle
    if lod:
        return m
    lancets(m, (31.2, 6.6), (-1, 0), 21.4, 4, 25.8, 31.2, 33.4)          # choir clerestory
    lancets(m, (9.8, -6.6), (1, 0), 21.4, 4, 25.8, 31.2, 33.4)
    lancets(m, (-4.2, 35.4), (0, -1), 22.4, 4, 25.8, 31.2, 33.4, a0=0)   # the transept's clerestories above the aisles
    lancets(m, (10.2, 12.9), (0, 1), 22.5, 4, 25.8, 31.2, 33.4)
    for y in (15.8, 21.7, 28.25):   # the transept aisles' windows between their buttresses
        opening(m, (-9.1, 35.9), (0, -1), 35.9 - y - 1.2, 35.9 - y + 1.2, 8.0, 17.6, 21.6, transoms=(12.8,), w=.24)
    opening(m, (18.6, 12.7), (0, 1), 28.3 - 12.7 - 1.2, 28.3 - 12.7 + 1.2, 8.0, 17.6, 21.6, transoms=(12.8,), w=.24)
    for p, u, L in sides4(3.0, 0.0, 6.4, 6.8):     # the lantern's windows, above the high roofs
        lancets(m, p, u, L, 2, 43.0, 48.2, 50.2, .42)
    for p, u, L in sides4(-41.0, 0.0, 37.0, 6.6):   # the clerestory's parapet
        if u[0] != 0:
            m.obox(p, u, .2, L - .2, -.1, .25, 34.0, 34.9, "abtrim")
    return m


# ---------------------------------------------------------------------------------------------------------------------------
def lane_check(m):
    """Westminster Bridge keeps the ridden carriageway clear: no face within GAP - .05 of OSM's centreline rises above the piers."""
    for f in m.faces:
        ps = [m.verts[i] for i in f]
        if max(p[2] for p in ps) <= PIER_TOP + 1e-6:
            continue
        offs = [p[1] - centre_y(p[0]) for p in ps]
        assert min(abs(o) for o in offs) >= GAP - .05 and (min(offs) > 0 or max(offs) < 0), ("bridge in the lane", ps)


def export(name, m, site, bearing, budget):
    zmin = min(v[2] for v in m.verts)
    m.verts = [(x, y, z - zmin) for x, y, z in m.verts]
    ob = m.finish(name, budget)
    ob.data.transform(Matrix.Translation((0, 0, zmin)) @ Matrix.Rotation(math.radians(-bearing), 4, "Z"))
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), use_selection=True, export_yup=True, export_animations=False)
    print(f"{name}: {len(ob.data.loop_triangles)} triangles, {(OUT / f'{name}.glb').stat().st_size // 1024} KB")
    bpy.data.objects.remove(ob)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("London Glazing", .33, .08)
    for name, value in PALETTE.items():
        COLORS[name] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name, make, site, bearing, budget in (("palace-of-westminster", palace, PALACE_SITE, PALACE_BEARING, 40000),
                                               ("westminster-bridge", bridge, BRIDGE_SITE, BRIDGE_BEARING, 16000),
                                               ("london-eye", eye, EYE_SITE, EYE_BEARING, 16000),
                                               ("county-hall", county_hall, CH_SITE, CH_BEARING, 16000),
                                               ("westminster-abbey", abbey, ABBEY_SITE, ABBEY_BEARING, 24000)):
        if only and name not in only:
            continue
        m = make(0)
        if make is bridge:
            lane_check(m)
        export(name, m, site, bearing, budget)


if __name__ == "__main__":
    main()
