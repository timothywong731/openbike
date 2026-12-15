"""Model the Monico building on the north-west side of Piccadilly Circus, carrying the big curved advertising screen, from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/detail_piccadilly_lights.py

References (content/landmarks/SOURCES.md): the plan is the cached OSM footprint (way 153661809, read from the chunk at build time and
simplified by at most 0.6 m); the eaves height is the chunk's EA LiDAR-derived building height (19.2 m over the ground). The screen is
a run of flat emissive facets wrapping the corner that faces the Circus (the footprint's vertex nearest the Shaftesbury fountain), over
the upper floors from 5.4 m up, filled with abstract colour blocks only: no text, logos or brands.

Frame: x east, y north, z metres OD. Every wall and the screen stand on the simplified footprint; only bands and the screen's frame
stand proud of it (0.3 m at most), so the lane rule's 1.9 m keeps clear of the carriageway.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

NAME, WAY, CHUNK = "piccadilly-lights", "osm-153661809", "1059_361"
ORIGIN, AZIMUTH = (529546.0, 180700.0), 0.0
FOUNTAIN = (529557.7, 180645.8)   # the Shaftesbury Memorial Fountain: the screen's corner is the one facing it
DATA = HERE.parents[1] / "game/world_data/london_p1"
# pale stone and its shades, dark shopfront frames, glass, lead; then the screen's four abstract blocks (magenta, cyan, yellow, blue)
PALETTE = "d3c9b6 dcd4c4 b9ad98 c3b59d 33414e 2c2a2c d9a52a cd673d a85a3c 897f80 b0aeb7 4f9a86 ff2fb0 20d8f0 ffd21f 2f5bff"
STONE, TRIM, SHADE, PLINTH, GLASS, DARK, GILT, BRICK, DBRICK, SLATE, LEAD, COPPER = range(12)
SCREENS = (("Screen magenta", 12), ("Screen cyan", 13), ("Screen yellow", 14), ("Screen blue", 15))

G = 0.0   # unused datum: the ground comes from the terrain under each wall
SHOP, EAVES, ROOF = 4.6, 18.4, 19.2
SCREEN_LO, SCREEN_HI, SCREEN_R = 5.4, 15.4, 16.0
PITCH, REVEAL = 3.4, .3
WINDOWS = {"shop": (.5, 3.9, 2.4), "f1": (5.6, 7.6, 1.3), "f2": (9.2, 11.2, 1.3), "f3": (12.8, 14.8, 1.3), "f4": (16.0, 17.6, 1.1)}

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
def screen(m, E, g, u0, u1, k):
    """The screen's face on one edge: abstract colour blocks about 3 m wide in two rows, each its own emissive part."""
    n = max(1, round((u1 - u0) / 3.0))
    mid = g + (SCREEN_LO + SCREEN_HI) / 2 + (1.2 if k % 2 else -1.0)
    for j in range(n):
        a, b = u0 + (u1 - u0) * j / n, u0 + (u1 - u0) * (j + 1) / n
        for r, (z0, z1) in enumerate(((g + SCREEN_LO, mid), (mid, g + SCREEN_HI))):
            part, tone = SCREENS[(k + j * 3 + r * 2) % 4]
            E.quad(m, a, b, z0, z1, tone, part)
    E.proud(m, u0, u1, g + SCREEN_LO - .25, g + SCREEN_LO, .15, DARK)
    E.proud(m, u0, u1, g + SCREEN_HI, g + SCREEN_HI + .25, .15, DARK)


def build(m):
    ring = simplify(footprint(), .6)
    corner = local(*FOUNTAIN)
    c = min(range(len(ring)), key=lambda i: math.dist(ring[i], corner))
    lows = []
    for i in range(len(ring)):
        E = Edge(ring[i], ring[(i + 1) % len(ring)])
        lows.append(min(grade(*E.p(u, w, 0)[:2]) for u in (.05, E.L / 2, E.L - .05) for w in (.3, -.3)))   # not further out: the Circus's subway stairs dip the terrain
    g = min(low for low in lows if low > 19)   # the frontage; the back's terrain samples dip to 11 m (walls still reach down to it)
    assert 19 < g < 22, g   # the Circus at about 20.5 m OD
    rows = [(None, SHOP, "Stone", DARK, "shop"), (SHOP, 8.2, "Stone", STONE, "f1"), (8.2, 11.8, "Stone", STONE, "f2"),
            (11.8, 15.4, "Stone", STONE, "f3"), (15.4, EAVES, "Stone", STONE, "f4")]
    lit = 0
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        E = Edge(a, b)
        near = math.dist(a, ring[c]) <= SCREEN_R and math.dist(b, ring[c]) <= SCREEN_R and E.L > .3
        if not near:
            wall(m, E, lows[i] - .6, g, rows, quoins=False)
            continue
        wall(m, E, lows[i] - .6, g, rows[:1], quoins=False)
        E.quad(m, 0, E.L, g + SHOP, g + SCREEN_LO - .25, STONE, "Stone")   # the frame closes the rest
        screen(m, E, g, 0, E.L, lit)
        wall(m, E, None, g, [(SCREEN_HI + .25, EAVES, "Stone", STONE, "f4")], quoins=False)
        lit += 1
    assert lit >= 2, lit
    bottom = min(lows) - .6
    band(m, ring, bottom, g + .4, .06, PLINTH)
    band(m, ring, g + SHOP - .1, g + SHOP + .3, .15, DARK)
    band(m, ring, g + EAVES, g + EAVES + .3, .12, SHADE)
    band(m, ring, g + EAVES + .3, g + ROOF, .25, TRIM)
    flat(m, ring, g + ROOF, LEAD, "Lead")
    return ring, g, lit


def main():
    from park_landmarks import Landmark, bvh, write
    m = Landmark(NAME, ORIGIN, AZIMUTH, CHUNK, PALETTE)
    for part in ["Lead"] + [p for p, _ in SCREENS]:
        m.parts[part] = ([], [], [])
    ring, g, lit = build(m)
    _, verts, triangles = bvh(m)
    assert 2000 <= triangles <= 20000, triangles
    top = max(v[2] for v in verts)
    print(f"{NAME}: {triangles} triangles, ground {g:.2f} m OD, top {top:.2f} m OD, {len(ring)} wall edges, {lit} screen facets")
    write(m, _prepare)


def _prepare(mesh):
    """As wellington.prepare_mesh's planar stone coordinates, without its normal recalculation; the screen's parts glow."""
    uv = mesh.uv_layers.new(name="Stone coordinates")
    for p in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y, v.z), (v.x, v.z), (v.x, v.y))[axis]
    for name, tone in SCREENS:
        if mesh.name == name:
            mat = mesh.materials[0]
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            code = PALETTE.split()[tone]
            bsdf.inputs["Emission Color"].default_value = (*(((int(code[i:i + 2], 16) / 255) / 12.92 if int(code[i:i + 2], 16) / 255 <= .04045
                                                             else ((int(code[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4) for i in (0, 2, 4)), 1)
            bsdf.inputs["Emission Strength"].default_value = 2.0
            bsdf.inputs["Roughness"].default_value = .3


if __name__ == "__main__":
    main()
