"""Model the Old Admiralty Building (the Admiralty Extension, Leeming & Leeming, 1894-95) at its OS grid position, from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/whitehall_old_admiralty.py

References (content/landmarks/SOURCES.md): the plan is the cached OSM footprint (way 20350084, read from the chunk at build time and
simplified by at most 0.6 m); the heights are the EA LiDAR 1 m DSM over it (the ground at 3.5 m OD, the eaves 21-21.5, the slate roofs
to about 25.5, and four tower tops: 40.6 and 37.1 m OD over the two square-domed towers, 37.9 and 36.8 over the two cupola steeples
of the Mall front); the composition is Historic England's list entry 1231303 (red brick with Portland stone dressings, slate and lead
roofs; three storeys and an attic; a channelled stone ground floor with flat-arched openings; architraved windows, pedimented on the
first floor, with rusticated blocking on the second; pedimented pavilions; corner towers under French square domes with copper
cresting; square towers with Wren-like cupola steeples on the Mall front).

Frame: x along the Mall and Parade ranges' long fronts (azimuth 14.2 degrees, the OSM edges' bearing), y across them, z metres OD.
Every wall stands on the simplified footprint; only bands, cornices and window dressings stand proud of it (0.45 m at most), so the
lane rule's 1.9 m keeps clear of the nearest carriageway (3.6 m from the footprint). Windows are recessed 0.3 m with stone reveals and
glass at the back, so the rich materials' glass class and the night's lit windows find them.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

NAME, WAY, CHUNK = "old-admiralty", "osm-20350084", "1059_360"
ORIGIN, AZIMUTH = (529981.0, 180210.0), 14.2
DATA = HERE.parents[1] / "game/world_data/london_p1"
# Portland stone and its shades at 0.70 in linear light as Horse Guards' (its neighbour on the Parade), red brick, glass, slate, lead
# and copper's verdigris from the art bible's palette: the rich materials read stone, brick, glass, slate and metal from these.
PALETTE = "c9bda7 cfc6b5 b4a790 c3b59d 33414e 59504e d9a52a cd673d a85a3c 897f80 b0aeb7 4f9a86"
STONE, TRIM, SHADE, PLINTH, GLASS, DARK, GILT, BRICK, DBRICK, SLATE, LEAD, COPPER = range(12)

# Storeys, metres above the ground datum G (LiDAR: eaves 17.5-18 above the Parade, the mansards' tops about 21.6)
# The storeys' datum, m OD: the LiDAR eaves at 21.5-22 m OD less the storeys below (the ground falls from 7 m OD on the Mall to 2 on the
# Parade's side, so the ground floor is raised over its basement there)
G = 4.2
GROUND, FIRST, SECOND, CORNICE, ATTIC, COPING, MANSARD = 5.0, 9.6, 13.6, 14.4, 17.5, 18.0, 21.6
PITCH, REVEAL = 3.4, .3
# (sill, head, width, dressing) per storey
WINDOWS = {"ground": (1.3, 3.9, 1.4), "first": (6.0, 8.7, 1.4), "second": (10.3, 12.7, 1.3), "attic": (15.0, 16.8, 1.1)}
# The towers from the LiDAR peaks: centre (BNG), half width, top of the body above G, top of the finial m OD
DOMED = (((529972.2, 180160.6), 4.5, 24.0, 37.1), ((529990.0, 180229.0), 5.5, 25.5, 40.6))
STEEPLES = (((529937.6, 180239.6), 2.6, 24.5, 37.9), ((530019.8, 180260.1), 2.6, 24.5, 36.8))


# ---- plane geometry, pure Python ---------------------------------------------------------------------------------------------
def local(e, n):
    a = math.radians(AZIMUTH)
    e, n = e - ORIGIN[0], n - ORIGIN[1]
    return e * math.cos(a) + n * math.sin(a), -e * math.sin(a) + n * math.cos(a)


def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours (the OSM ring's rounded corners and stubs)."""
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((seg_dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def offset(ring, d):
    """A CCW ring moved d inward (negative: outward), mitred; a sharp corner's mitre is held to three times d."""
    out = []
    for i in range(len(ring)):
        p0, p1, p2 = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
        l1, l2 = math.dist(p0, p1), math.dist(p1, p2)
        n1 = (-(p1[1] - p0[1]) / l1, (p1[0] - p0[0]) / l1)
        n2 = (-(p2[1] - p1[1]) / l2, (p2[0] - p1[0]) / l2)
        k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .22)
        out.append((p1[0] + (n1[0] + n2[0]) * d / k, p1[1] + (n1[1] + n2[1]) * d / k))
    return out


def simple(ring):
    """No two edges of the ring cross (an offset folded over a narrow wing would)."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    n = len(ring)
    for i in range(n):
        for j in range(i + 2, n - (i == 0)):
            a, b, c, d = ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]
            if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
                return False
    return True


def inside(p, ring):
    hit = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def triangulate(poly):
    """Ear clipping of a simple CCW polygon: index triples."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def within(p, a, b, c):
        return cross(a, b, p) > 1e-9 and cross(b, c, p) > 1e-9 and cross(c, a, p) > 1e-9
    idx, tris = list(range(len(poly))), []
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-6 or any(within(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            raise ValueError("no ear: the ring is not simple")
    tris.append(tuple(idx))
    return tris


_GRIDS = {}


def grade(x, y):
    """The game's terrain, m OD, at a local point, from whichever chunk holds it (the building straddles E 530000)."""
    import struct
    a = math.radians(AZIMUTH)
    e, n = ORIGIN[0] + x * math.cos(a) - y * math.sin(a), ORIGIN[1] + x * math.sin(a) + y * math.cos(a)
    key = f"{int(e) // 500}_{int(n) // 500}"
    if key not in _GRIDS:
        folder = DATA / "chunks" / key
        g = json.loads((folder / "world.json").read_bytes())["terrain"]
        _GRIDS[key] = g, [h for (h,) in struct.iter_unpack("<f", (folder / g["file"]).read_bytes())]
    g, h = _GRIDS[key]
    q, r = (e - g["e0"]) / g["cell_m"], (n - g["n0"]) / g["cell_m"]
    i, j = math.floor(q), math.floor(r)
    assert 0 <= i < g["cols"] - 1 and 0 <= j < g["rows"] - 1, (e, n)
    k, p, t = i + j * g["cols"], q - i, r - j
    return ((1 - p) * h[k] + p * h[k + 1]) * (1 - t) + ((1 - p) * h[k + g["cols"]] + p * h[k + g["cols"] + 1]) * t


def footprint():
    world = json.loads((DATA / "chunks" / CHUNK / "world.json").read_bytes())
    ring = [local(e, n) for e, n in next(b for b in world["buildings"] if b["id"] == WAY)["footprint"]]
    if ring[0] == ring[-1]:
        ring.pop()
    if area(ring) < 0:
        ring.reverse()
    return ring


# ---- faces ---------------------------------------------------------------------------------------------------------------------
def face(m, pts, hint, tone, part):
    """One polygon, wound so its normal (right hand) agrees with hint."""
    nx = ny = nz = 0.0
    for i, (x, y, z) in enumerate(pts):
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y - y1) * (z + z1)
        ny += (z - z1) * (x + x1)
        nz += (x - x1) * (y + y1)
    if nx * hint[0] + ny * hint[1] + nz * hint[2] < 0:
        pts = pts[::-1]
    m.add(list(pts), [tuple(range(len(pts)))], tone, part)


def solid(m, faces, tone, part):
    """A convex piece's faces, each wound away from the piece's centre (an open back stays open)."""
    pts = [p for f in faces for p in f]
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    for f in faces:
        fc = [sum(p[i] for p in f) / len(f) for i in range(3)]
        face(m, f, [fc[i] - c[i] for i in range(3)], tone, part)


class Edge:
    """A wall along a ring edge: u along it, w inward from its face, z up."""
    def __init__(self, a, b):
        self.a, self.L = a, math.dist(a, b)
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])   # outward for a CCW ring

    def p(self, u, w, z):
        return (self.a[0] + self.d[0] * u - self.n[0] * w, self.a[1] + self.d[1] * u - self.n[1] * w, z)

    def quad(self, m, u0, u1, z0, z1, tone, part, w=0.0):
        if u1 - u0 > 1e-3 and z1 - z0 > 1e-3:
            face(m, [self.p(u0, w, z0), self.p(u1, w, z0), self.p(u1, w, z1), self.p(u0, w, z1)], (*self.n, 0), tone, part)

    def proud(self, m, u0, u1, z0, z1, p, tone=TRIM, part="Stone"):
        """A block standing p proud of the face, open at the back."""
        P = self.p
        solid(m, [[P(u0, -p, z0), P(u1, -p, z0), P(u1, -p, z1), P(u0, -p, z1)],
                  [P(u0, 0, z1), P(u1, 0, z1), P(u1, -p, z1), P(u0, -p, z1)],
                  [P(u0, 0, z0), P(u1, 0, z0), P(u1, -p, z0), P(u0, -p, z0)],
                  [P(u0, 0, z0), P(u0, -p, z0), P(u0, -p, z1), P(u0, 0, z1)],
                  [P(u1, 0, z0), P(u1, -p, z0), P(u1, -p, z1), P(u1, 0, z1)]], tone, part)

    def gable(self, m, u0, u1, z, rise, w0, w1, tone=STONE, part="Stone"):
        """A triangular prism (a pediment) from w0 to w1 behind the face."""
        P, um = self.p, (u0 + u1) / 2
        f, b = [P(u0, w0, z), P(u1, w0, z), P(um, w0, z + rise)], [P(u0, w1, z), P(u1, w1, z), P(um, w1, z + rise)]
        solid(m, [f, b, [f[0], f[1], b[1], b[0]], [f[1], f[2], b[2], b[1]], [f[2], f[0], b[0], b[2]]], tone, part)

    def window(self, m, c, z0, kind):
        sill, head, ww = WINDOWS[kind]
        s, h, a, b, D, P = z0 + sill, z0 + head, c - ww / 2, c + ww / 2, REVEAL, self.p
        d = (*self.d, 0)
        face(m, [P(a, 0, s), P(a, D, s), P(a, D, h), P(a, 0, h)], d, SHADE, "Stone")
        face(m, [P(b, 0, s), P(b, D, s), P(b, D, h), P(b, 0, h)], (-d[0], -d[1], 0), SHADE, "Stone")
        face(m, [P(a, 0, s), P(b, 0, s), P(b, D, s), P(a, D, s)], (0, 0, 1), TRIM, "Stone")
        face(m, [P(a, 0, h), P(b, 0, h), P(b, D, h), P(a, D, h)], (0, 0, -1), SHADE, "Stone")
        self.quad(m, a, b, s, h, GLASS, "Lantern glass", w=D)
        if kind in ("ground", "raised"):     # a flat arch's keystone
            self.proud(m, c - .28, c + .28, h, h + .75, .1)
        elif kind == "first":    # an architrave, a pediment and a sill
            self.proud(m, a - .17, a, s, h, .1)
            self.proud(m, b, b + .17, s, h, .1)
            self.proud(m, a - .17, b + .17, h, h + .22, .12)
            solid(m, _pediment(self, a - .38, b + .38, h + .22, .5, .24), TRIM, "Stone")
            self.proud(m, a - .3, b + .3, s - .16, s, .14)
        elif kind == "second":   # rusticated blocking either side and a sill
            for j, (z1, z2) in enumerate(((s, s + .8), (s + .8, s + 1.6), (s + 1.6, h))):
                p, wide = (.14, .42) if j % 2 == 0 else (.08, .28)
                self.proud(m, a - wide, a, z1, z2, p)
                self.proud(m, b, b + wide, z1, z2, p)
            self.proud(m, a - .46, b + .46, h, h + .3, .16)
            self.proud(m, a - .25, b + .25, s - .14, s, .12)
        else:
            self.proud(m, a - .15, b + .15, s - .12, s, .1)


def _pediment(E, u0, u1, z, rise, p):
    P, um = E.p, (u0 + u1) / 2
    f, b = [P(u0, -p, z), P(u1, -p, z), P(um, -p, z + rise)], [P(u0, 0, z), P(u1, 0, z), P(um, 0, z + rise)]
    return [f, [f[0], f[1], b[1], b[0]], [f[1], f[2], b[2], b[1]], [f[2], f[0], b[0], b[2]]]


def wall(m, E, bottom, g, rows, quoins, outside=None):
    """An edge's wall in storey rows (z0, z1, part, tone, window kind or None), the windows centred PITCH apart. outside: the game's
    ground in front of it, m OD: a ground-floor sill stands at least 0.4 m over it, and a storey it buries has no windows."""
    bays = int((E.L - 1.4) // PITCH) if E.L >= 2.8 else 0
    every = [E.L / 2 + (k - (bays - 1) / 2) * PITCH for k in range(bays)]
    for z0, z1, part, tone, kind in rows:
        centres = every
        if kind == "ground" and outside is not None:
            sill, head, ww = WINDOWS["ground"]
            WINDOWS["raised"] = (max(sill, outside - g + .4), head, ww)
            kind = "raised"
            if head - WINDOWS["raised"][0] < 1.2:
                centres = []
        z0 = bottom if z0 is None else g + z0
        z1 = g + z1
        if kind is None or not centres:
            spans = [(0, E.L)]
        else:
            ww = WINDOWS[kind][2]
            edges = [0] + [x for c in centres for x in (c - ww / 2, c + ww / 2)] + [E.L]
            spans = list(zip(edges[::2], edges[1::2]))
            sill, head, _ = WINDOWS[kind]
            for c in centres:
                E.quad(m, c - ww / 2, c + ww / 2, z0, g + sill, tone, part)
                E.quad(m, c - ww / 2, c + ww / 2, g + head, z1, tone, part)
                E.window(m, c, g, kind)
        for k, (u0, u1) in enumerate(spans):
            if part == "Stone" and kind in ("ground", "raised"):     # channelled courses
                z = z0
                while z < z1 - 1e-3:
                    top = min(z1, max(z + .56, g + .9) if z == z0 else z + .56)
                    E.quad(m, u0, u1, z, top, STONE, part)
                    if top < z1 - 1e-3:
                        E.quad(m, u0, u1, top, min(z1, top + .06), SHADE, part)
                    z = top + .06
                continue
            q0 = quoins and part == "Brick" and k == 0
            q1 = quoins and part == "Brick" and k == len(spans) - 1
            if not (q0 or q1):
                E.quad(m, u0, u1, z0, z1, tone, part)
                continue
            z, j = z0, 0
            while z < z1 - 1e-3:
                top = min(z1, z + .55)
                qw = .95 if j % 2 == 0 else .58
                a = u0 + (min(qw, (u1 - u0) / 2 - .05) if q0 else 0)
                b = u1 - (min(qw, (u1 - u0) / 2 - .05) if q1 else 0)
                if q0:
                    E.quad(m, u0, a, z, top, TRIM, "Stone")
                E.quad(m, a, b, z, top, tone, part)
                if q1:
                    E.quad(m, b, u1, z, top, TRIM, "Stone")
                z, j = top, j + 1


def band(m, ring, z0, z1, p, tone=TRIM, part="Stone"):
    """A mitred band round a ring, standing p proud of it, open at the back."""
    out = offset(ring, -p)
    for i in range(len(ring)):
        a, b, A, B = ring[i], ring[(i + 1) % len(ring)], out[i], out[(i + 1) % len(ring)]
        e = Edge(a, b)
        face(m, [(*a, z1), (*b, z1), (*B, z1), (*A, z1)], (0, 0, 1), tone, part)
        face(m, [(*a, z0), (*b, z0), (*B, z0), (*A, z0)], (0, 0, -1), tone, part)
        face(m, [(*A, z0), (*B, z0), (*B, z1), (*A, z1)], (*e.n, 0), tone, part)


def flat(m, ring, z, tone, part):
    for t in triangulate(ring):
        face(m, [(*ring[i], z) for i in t], (0, 0, 1), tone, part)


def lathe(m, cx, cy, profile, sides, tone, part, phase=0.0):
    """A closed solid of revolution, profile (z, circumradius) bottom to top; four sides at phase pi/4 make a square dome."""
    rings = [[(cx + r * math.cos(phase + math.tau * i / sides), cy + r * math.sin(phase + math.tau * i / sides), z)
              for i in range(sides)] for z, r in profile]
    for (z0, r0), (z1, r1), lo, hi in zip(profile, profile[1:], rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            mx, my = (lo[i][0] + lo[j][0]) / 2 - cx, (lo[i][1] + lo[j][1]) / 2 - cy
            radial = math.hypot(mx, my) or 1
            # the profile segment's outward normal in (r, z): (dz, -dr); a flat step faces up or down
            face(m, [lo[i], lo[j], hi[j], hi[i]], (mx / radial * (z1 - z0), my / radial * (z1 - z0), r0 - r1), tone, part)
    face(m, rings[0], (0, 0, -1), tone, part)
    face(m, rings[-1], (0, 0, 1), tone, part)


def square(c, h):
    x, y = local(*c)
    return [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]


# ---- the building --------------------------------------------------------------------------------------------------------------
def ranges(m, ring, g, grade):
    # No wall behind the cornice and the coping: their bands close the face there (a wall face sharing an edge with a band's back
    # would wind against it)
    rows = [(None, GROUND, "Stone", STONE, "ground"), (GROUND, FIRST, "Brick", BRICK, "first"),
            (FIRST, SECOND, "Brick", BRICK, "second"), (CORNICE, ATTIC, "Brick", BRICK, "attic")]
    bottom = min(low for low, _ in grade) - .6
    for i, (low, outside) in enumerate(grade):
        E = Edge(ring[i], ring[(i + 1) % len(ring)])
        wall(m, E, low - .6, g, rows, quoins=E.L >= 6, outside=outside)
    band(m, ring, bottom, g + .88, .08, PLINTH)
    band(m, ring, g + GROUND - .05, g + GROUND + .25, .15)
    band(m, ring, g + FIRST - .05, g + FIRST + .15, .1)
    for z0, z1, p, tone in ((SECOND, SECOND + .2, .12, SHADE), (SECOND + .2, SECOND + .45, .3, STONE), (SECOND + .45, CORNICE, .45, TRIM)):
        band(m, ring, g + z0, g + z1, p, tone)
    band(m, ring, g + ATTIC, g + ATTIC + .25, .12)
    band(m, ring, g + ATTIC + .25, g + COPING, .2)
    flat(m, ring, g + COPING, LEAD, "Lead")
    # The pedimented pavilions: the fronts that step forward between short returns
    for i in range(len(ring)):
        E = Edge(ring[i], ring[(i + 1) % len(ring)])
        before, after = ring[i - 1], ring[(i + 2) % len(ring)]
        step_out = (ring[i][0] - before[0]) * E.n[0] + (ring[i][1] - before[1]) * E.n[1]
        step_in = (after[0] - ring[(i + 1) % len(ring)][0]) * E.n[0] + (after[1] - ring[(i + 1) % len(ring)][1]) * E.n[1]
        if 6.5 <= E.L <= 16 and math.dist(before, ring[i]) < 1.8 and math.dist(ring[(i + 1) % len(ring)], after) < 1.8 \
                and step_out > .3 and step_in < -.3:
            rise = min(.2 * E.L, 2.6)
            E.gable(m, .15, E.L - .15, g + COPING, rise, 0, .9)
            for u in (.15, E.L - .15):   # the raking cornices
                _rib(m, E.p(u, -.05, g + COPING + .05), E.p(E.L / 2, -.05, g + COPING + rise + .05), .3, TRIM, "Stone")
            # the attached Ionic portico: engaged columns through the first and second floors, between and beside the windows
            for u in (E.L / 2 - PITCH, E.L / 2, E.L / 2 + PITCH):
                if .6 < u < E.L - .6:
                    x, y, _ = E.p(u, -.2, 0)
                    z0, z1 = g + GROUND + .25, g + SECOND
                    lathe(m, x, y, [(z0, .55), (z0 + .45, .55), (z0 + .45, .4), (z1 - .75, .34), (z1 - .75, .5), (z1, .5)], 10, STONE, "Stone")
    # The slate mansards over the ranges and their lead flats
    roof = simplify(ring, 2.0)
    low, high = offset(roof, 2.6), offset(roof, 5.8)
    assert simple(low) and simple(high) and all(inside(p, ring) for p in low), "the mansard's rings"
    for i in range(len(roof)):
        j = (i + 1) % len(roof)
        e = Edge(roof[i], roof[j])
        face(m, [(*low[i], g + COPING), (*low[j], g + COPING), (*high[j], g + MANSARD), (*high[i], g + MANSARD)],
             (e.n[0], e.n[1], 1), SLATE, "Slate")
    flat(m, high, g + MANSARD, SLATE, "Slate")
    return roof, low, high


def tower_body(m, sq, g, top):
    WINDOWS["tower"] = (top - 4.2, top - 1.1, 1.3)
    for i in range(4):
        wall(m, Edge(sq[i], sq[(i + 1) % 4]), None, g, [(COPING, top + .7, "Brick", BRICK, "tower")], quoins=True)
    for z0, z1, p, tone in ((top, top + .25, .12, SHADE), (top + .25, top + .7, .32, TRIM)):
        band(m, sq, g + z0, g + z1, p, tone)


def domed(m, centre, half, g, top, finial):
    sq = square(centre, half)
    tower_body(m, sq, g, top)
    x, y = local(*centre)
    zb = g + top + .7
    lantern = 2.2
    H = finial - zb - lantern - 2.0
    r = half * math.sqrt(2)
    lathe(m, x, y, [(zb, r), (zb + .15 * H, r * .97), (zb + .4 * H, r * .85), (zb + .65 * H, r * .62), (zb + .85 * H, r * .38),
                    (zb + H, r * .2)], 4, LEAD, "Lead", math.pi / 4)
    # copper cresting along the hips and round the crown
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        prof = [(zb, 1), (zb + .15 * H, .97), (zb + .4 * H, .85), (zb + .65 * H, .62), (zb + .85 * H, .38), (zb + H, .2)]
        pts = [(x + r * s * math.cos(a), y + r * s * math.sin(a), z) for z, s in prof]
        for p, q in zip(pts, pts[1:]):
            _rib(m, p, q, .16, COPPER)
    zt = zb + H
    lathe(m, x, y, [(zt, r * .21), (zt + .3, r * .21)], 4, COPPER, "Lead", math.pi / 4)
    s = min(r * .2, 1.1)
    lathe(m, x, y, [(zt + .3, s), (zt + lantern, s)], 4, STONE, "Stone", math.pi / 4)
    lathe(m, x, y, [(zt + lantern, s * 1.15), (zt + lantern + .25, s * 1.15), (zt + lantern + .9, s * .3), (finial - .35, .12)],
          4, LEAD, "Lead", math.pi / 4)
    lathe(m, x, y, [(finial - .35, .16), (finial, .05)], 6, COPPER, "Lead")


def _rib(m, p, q, w, tone, part="Lead"):
    """A copper roll along a dome's hip: a square-section bar from p to q (a beam)."""
    ax = [q[i] - p[i] for i in range(3)]
    ln = math.sqrt(sum(c * c for c in ax))
    ax = [c / ln for c in ax]
    side = [-ax[1], ax[0], 0]
    sl = math.hypot(side[0], side[1]) or 1
    side = [c / sl * w / 2 for c in side]
    up = [ax[1] * side[2] - ax[2] * side[1], ax[2] * side[0] - ax[0] * side[2], ax[0] * side[1] - ax[1] * side[0]]
    ul = math.sqrt(sum(c * c for c in up)) or 1
    up = [c / ul * w / 2 for c in up]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ends = [[tuple(o[k] + i * side[k] + j * up[k] for k in range(3)) for i, j in corners] for o in (p, q)]
    a, b = ends
    solid(m, [[a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for i in range(4)], tone, part)   # open ends, sunk in what it joins


def steeple(m, centre, half, g, top, finial):
    """A Wren-like cupola steeple: a square stage, an octagonal drum, a lead cupola, a lantern and a spire."""
    sq = square(centre, half)
    WINDOWS["belfry"] = (COPING + 1.8, top - .9, 1.5)
    for i in range(4):
        E = Edge(sq[i], sq[(i + 1) % 4])
        wall(m, E, None, g, [(COPING, top, "Stone", STONE, "belfry")], quoins=False)
    for z0, z1, p, tone in ((top, top + .25, .12, SHADE), (top + .25, top + .7, .3, TRIM)):
        band(m, sq, g + z0, g + z1, p, tone)
    flat(m, sq, g + top + .7, LEAD, "Lead")
    x, y = local(*centre)
    z = g + top + .7
    span = finial - z
    drum, cup = .28 * span, .2 * span
    lathe(m, x, y, [(z, half * .95), (z + drum, half * .95), (z + drum, half * 1.05), (z + drum + .35, half * 1.05)], 8, STONE, "Stone",
          math.pi / 8)
    z += drum + .35
    lathe(m, x, y, [(z, half * .9), (z + cup * .35, half * .8), (z + cup * .7, half * .5), (z + cup, half * .22)], 8, LEAD, "Lead",
          math.pi / 8)
    z += cup
    lathe(m, x, y, [(z, half * .3), (z + .22 * span * .6, half * .3), (z + .22 * span * .6, half * .36), (z + .22 * span * .6 + .2, half * .36)],
          8, STONE, "Stone", math.pi / 8)
    z += .22 * span * .6 + .2
    lathe(m, x, y, [(z, half * .3), (finial - .3, .06)], 8, LEAD, "Lead", math.pi / 8)
    lathe(m, x, y, [(finial - .3, .14), (finial, .04)], 6, COPPER, "Lead")


def build(m):
    ring = simplify(footprint(), .6)
    grade = []   # per wall: the game's lowest ground along its foot, and its ground 1.5 m out at its middle
    for i in range(len(ring)):
        E = Edge(ring[i], ring[(i + 1) % len(ring)])
        low = min(globals()["grade"](*E.p(u, w, 0)[:2]) for u in (.05, E.L / 2, E.L - .05) for w in (-.3, -1.5))
        grade.append((low, globals()["grade"](*E.p(E.L / 2, -1.5, 0)[:2])))
    assert -3 < min(low for low, _ in grade), grade
    g = G
    roof, low, high = ranges(m, ring, g, grade)
    for centre, half, top, finial in DOMED:
        assert all(inside(p, ring) for p in square(centre, half)), centre
        domed(m, centre, half, g, top, finial)
    for centre, half, top, finial in STEEPLES:
        assert all(inside(p, ring) for p in square(centre, half)), centre
        steeple(m, centre, half, g, top, finial)
    return ring, g


def main():
    from park_landmarks import Landmark, bvh, write
    m = Landmark(NAME, ORIGIN, AZIMUTH, CHUNK, PALETTE)
    for part in ("Brick", "Slate", "Lead"):
        m.parts[part] = ([], [], [])
    ring, g = build(m)
    _, verts, triangles = bvh(m)
    assert 8000 <= triangles <= 50000, triangles   # hero landmark LOD0 (art bible section 5)
    top = max(v[2] for v in verts)
    assert abs(top - 40.6) < .1, top
    print(f"{NAME}: {triangles} triangles, ground {g} m OD, top {top:.2f} m OD, {len(ring)} wall edges")
    write(m, _uv)


def _uv(mesh):
    """As wellington.prepare_mesh's planar stone coordinates, without its normal recalculation (the faces are wound already, and
    recalculating open walls could turn them inside out)."""
    uv = mesh.uv_layers.new(name="Stone coordinates")
    for p in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y, v.z), (v.x, v.z), (v.x, v.y))[axis]


if __name__ == "__main__":
    main()
