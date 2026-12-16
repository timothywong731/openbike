"""Shared helpers for the 1.6.2 strand landmarks (tools/assets/strand_*.py): the survey frame, OSM footprints and the game's terrain in
it, edge-aligned solids, recessed windows and the two-material export (London Finish, Heritage Window).

Frame (lm162_strand_survey.json, as _city_survey.Frame): origin the entry's site, x across and y along its bearing, z metres OD.
A CCW ring's edge a->b has its outward normal on the right: n = (dy, -dx).
"""
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import PALETTE, export, prism, solid  # noqa: E402
from urban import COLORS, MATERIALS, KitMesh, linear, make_material  # noqa: E402

DATA = HERE.parents[1] / "game/world_data/london_p1"
SURVEY = json.loads((HERE / "lm162_strand_survey.json").read_text(encoding="utf-8"))
# Art bible swatches: cleaned Portland scaled for a landmark facing the sun (0.78, section 2), its shades, lead, slate, window glass
BASE = {"st": "d6cab3", "st-light": "ddd2bd", "st-shade": "c4b8a1", "st-deep": "a99e8a", "lead": "b0aeb7", "slate": "897f80",
        "glass": "3b515c", "iron": "3a3a3e"}


class Site:
    def __init__(self, name):
        self.name, self.p = name, SURVEY[name]
        self.e0, self.n0 = self.p["site"]
        b = math.radians(self.p["bearing"])
        self.c, self.s = math.cos(b), math.sin(b)
        self._grids = {}

    def local(self, e, n):
        de, dn = e - self.e0, n - self.n0
        return de * self.c - dn * self.s, de * self.s + dn * self.c

    def world(self, x, y):
        return self.e0 + x * self.c + y * self.s, self.n0 - x * self.s + y * self.c

    def footprint(self, oid, tol=0.0):
        """The OSM way's footprint from the chunks, CCW in the frame, closing vertex dropped, simplified by tol."""
        oid = oid if str(oid).startswith("osm-") else f"osm-{oid}"
        for f in sorted((DATA / "chunks").glob("*/world.json")):
            text = f.read_text(encoding="utf-8")
            if f'"{oid}"' not in text:
                continue
            fp = next(b for b in json.loads(text)["buildings"] if b["id"] == oid)["footprint"]
            ring = [self.local(e, n) for e, n in fp]
            if ring[0] == ring[-1]:
                ring.pop()
            if area(ring) < 0:
                ring.reverse()
            return simplify(ring, tol) if tol else ring
        raise KeyError(oid)

    def grade(self, x, y):
        """The game's terrain, m OD, under a frame point (bilinear in its chunk's grid)."""
        e, n = self.world(x, y)
        key = f"{int(e) // 500}_{int(n) // 500}"
        if key not in self._grids:
            folder = DATA / "chunks" / key
            g = json.loads((folder / "world.json").read_bytes())["terrain"]
            self._grids[key] = g, [h for (h,) in struct.iter_unpack("<f", (folder / g["file"]).read_bytes())]
        g, h = self._grids[key]
        q, r = (e - g["e0"]) / g["cell_m"], (n - g["n0"]) / g["cell_m"]
        i, j = min(max(math.floor(q), 0), g["cols"] - 2), min(max(math.floor(r), 0), g["rows"] - 2)
        k, p, t = i + j * g["cols"], q - i, r - j
        return ((1 - p) * h[k] + p * h[k + 1]) * (1 - t) + ((1 - p) * h[k + g["cols"]] + p * h[k + g["cols"] + 1]) * t

    def lowest(self, ring, step=2.0):
        """The lowest game terrain along a ring and just outside it, and the survey's lowest DTM: the base must reach it."""
        lows = [self.p["ground_min"]]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            E = Edge(a, b)
            for k in range(int(E.L // step) + 1):
                for w in (0.0, 0.5):
                    lows.append(self.grade(*E.at(min(k * step, E.L), w)))
        return min(lows)


# ---- plane geometry ---------------------------------------------------------------------------------------------------------------
def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours."""
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((seg_dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def offset(ring, d):
    """A CCW ring moved d outward (negative: inward), mitred; sharp mitres held to about three times d."""
    out = []
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        n1, n2 = (p[1] - a[1], a[0] - p[0]), (b[1] - p[1], p[0] - b[0])
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / max(.3, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    return out


class Edge:
    """A wall along a CCW ring's edge a->b: u along it from a, w outward from the face, z up."""

    def __init__(self, a, b):
        self.a, self.b, self.L = a, b, math.dist(a, b)
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])
        self.mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    def at(self, u, w=0.0):
        return (self.a[0] + self.d[0] * u + self.n[0] * w, self.a[1] + self.d[1] * u + self.n[1] * w)

    def box(self, m, u0, u1, w0, w1, z0, z1, color, sheen=False):
        prism(m, [self.at(u0, w0), self.at(u1, w0), self.at(u1, w1), self.at(u0, w1)], z0, z1, color, sheen)

    def slab(self, m, section, w0, w1, color, sheen=False):
        """A section in the edge's (u, z) run from w0 to w1 out of the face."""
        solid(m, [[(*self.at(u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)

    def window(self, m, u, z0, z1, width, frame="st-shade", sill=None, head=True, glass="glass", w=0.0):
        """A recessed pane: the glass 0.03 proud of the face (the face w out of the edge), a head (or, without one, a sill) standing
        0.14 proud of it (1 cm overlaps, no shared planes), so the pane reads set back behind it."""
        sill = not head if sill is None else sill
        a, b = u - width / 2, u + width / 2
        self.box(m, a, b, w - .2, w + .03, z0, z1, glass, True)
        if sill:
            self.box(m, a - .12, b + .12, w - .1, w + .14, z0 - .16, z0 + .01, frame)
        if head:
            self.box(m, a - .14, b + .14, w - .1, w + .15, z1 - .01, z1 + .22, frame)

    def ground(self, site, step=2.0):
        """The lowest game terrain along the wall's foot and 1 m out from it."""
        n = max(1, int(self.L // step))
        return min(site.grade(*self.at(self.L * k / n, w)) for k in range(n + 1) for w in (.2, 1.0))

    def arched(self, m, u, z0, zs, width, w0, w1, color, n=6, sheen=False):
        """A round-headed opening's fill from z0 to the springing zs and over its semicircle, run from w0 to w1."""
        h = width / 2
        sec = [(u - h, z0), (u + h, z0)] + [(u + h * math.cos(math.pi * k / n), zs + h * math.sin(math.pi * k / n)) for k in range(n + 1)]
        self.slab(m, sec, w0, w1, color, sheen)

    def ring_arch(self, m, u, zs, r0, r1, w0, w1, color, n=6):
        """A round arch's surround (voussoirs) in the edge's plane: radii r0 to r1 about (u, zs)."""
        sec = ([(u + r1 * math.cos(math.pi * k / n), zs + r1 * math.sin(math.pi * k / n)) for k in range(n + 1)]
               + [(u + r0 * math.cos(math.pi * k / n), zs + r0 * math.sin(math.pi * k / n)) for k in range(n, -1, -1)])
        self.slab(m, sec, w0, w1, color)

    def column(self, m, u, w, z0, z1, r, color="st", sides=10, base="st-shade", cap="st-shade"):
        """A free or attached column w out from the face: square plinth, base, tapering shaft, capital block, abacus."""
        x, y = self.at(u, w)
        ang = math.atan2(self.d[1], self.d[0])
        rect(m, x, y, r * 1.15, r * 1.15, z0, z0 + .45, ang, base)
        m.lathe(x, y, [(z0 + .43, r * 1.05), (z0 + .7, r), (z1 - .9, r * .86), (z1 - .3, r * 1.12)], color, sides)
        rect(m, x, y, r * 1.2, r * 1.2, z1 - .32, z1, ang, cap)

    def pediment(self, m, u0, u1, z, rise, w0, w1, color="st"):
        """A triangular pediment from w0 to w1 out of the face."""
        self.slab(m, [(u0, z), (u1, z), ((u0 + u1) / 2, z + rise)], w0, w1, color)


def rect(m, cx, cy, hu, hv, z0, z1, ang, color, sheen=False):
    """A box turned ang in plan, half sizes hu along it and hv across."""
    c, s = math.cos(ang), math.sin(ang)
    prism(m, [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv))], z0, z1, color, sheen)


def bays(L, pitch, margin=1.2):
    """Window centres along an edge of length L: as many pitch-wide bays as fit, centred."""
    n = int((L - 2 * margin) // pitch)
    return [L / 2 + (k - (n - 1) / 2) * pitch for k in range(n)] if n > 0 else []


def edges(ring):
    return [Edge(a, b) for a, b in zip(ring, ring[1:] + ring[:1]) if math.dist(a, b) > 1e-6]


def build(name, make, budget=15000, finish=None):
    """Blender: set the two materials and the palette, build make(site) -> KitMesh and export it at the survey's bearing."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | BASE | (finish or {})).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    site = Site(name)
    m = make(site)
    top = max(v[2] for v in m.verts)
    low = min(v[2] for v in m.verts)
    print(f"{name}: base {low:.2f} m OD, top {top:.2f} m OD (DSM top {site.p['top']}), ground_min {site.p['ground_min']}")
    export(name, m, budget, site.p["bearing"])
    return m


__all__ = ["Site", "Edge", "KitMesh", "area", "offset", "simplify", "rect", "bays", "edges", "build", "prism", "solid"]
