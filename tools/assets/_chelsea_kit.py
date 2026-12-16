"""Shared helpers for the 1.6.2 Chelsea landmark builders (tools/assets/chelsea_*.py; build_assets.py runs those, never this).

Each builder reads its entry of lm162_chelsea_survey.json (_landmark_survey.py: the OSM outline about the site, counter-clockwise,
x east and y north as the survey ran without a route, so its bearing is 0; heights metres OD), builds a KitMesh in that frame and
exports it with city_landmarks.export: two materials, London Finish (vertex colour) and Heritage Window (the panes, so the rich
materials read glass and the night lights them). Bands and cornices are rings round the whole outline grown outward, so corners need no
mitring of their own; front detail is built in civic.wall's edge frame (x along the edge from its midpoint, negative y outward).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "lm162_chelsea_survey.json").read_text(encoding="utf-8"))

# Art bible section 2 swatches (named after its table) and their shades; brick stays lighter than #5a3b30 so it never reads as glass.
TONES = {
    "c-portland": "e3d5bc", "c-portland-shade": "cfc1a8", "c-stucco": "e8dfcb", "c-red-brick": "cd673d", "c-red-brick-dark": "b0563d",
    "c-stock": "d8aa62", "c-stock-dark": "bb9252", "c-slate": "7e7371", "c-lead": "b0aeb7", "c-lead-dark": "8c8a93",
    "c-ragstone": "b3ab98", "c-ragstone-shade": "9d957f", "c-glass": "3b515c", "c-door": "4a3a2e", "c-gilt": "d9a52a",
    "c-iron": "30363e", "c-copper": "4f9a86",
}


# ---- plan geometry ------------------------------------------------------------------------------------------------------------
def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours."""
    ring = [tuple(p) for p in ring]
    while len(ring) > 4:
        d, i = min((seg_dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def offset(ring, d):
    """A CCW ring moved d inward (negative: outward), mitred; a sharp corner's mitre is held to about four times d."""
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


def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def edges(ring):
    return [(i, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]


# ---- masses -------------------------------------------------------------------------------------------------------------------
def ring_solid(m, ring, z0, z1, color, d=0.0):
    """The ring grown outward by d (inset when negative), as a prism from z0 to z1."""
    from city_landmarks import prism
    r = offset(ring, -d) if d else ring
    assert simple(r), ("ring folds over itself", d)
    prism(m, r, z0, z1, color)


def hip(m, ring, z0, z1, inset, color):
    """A mansard or hipped slope: the ring at z0, the ring inset by `inset` at z1, capped flat."""
    from city_landmarks import solid
    top = offset(ring, inset)
    assert simple(top), ("roof inset folds", inset)
    solid(m, [[(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in top]], color)


def scaled_solid(m, quad, levels, color):
    """A solid of rings: the plan polygon scaled about its centroid by s at each (z, s) level (a square dome, a spire, a cap)."""
    from city_landmarks import solid
    cx, cy = sum(p[0] for p in quad) / len(quad), sum(p[1] for p in quad) / len(quad)
    solid(m, [[(cx + s * (x - cx), cy + s * (y - cy), z) for x, y in quad] for z, s in levels], color)


def corner_quad(a, corner, b, da, db, inset=.1):
    """The plan of a corner pavilion: a parallelogram in the corner between the edges towards a and towards b, da and db along them,
    held `inset` inside both faces."""
    ua = ((a[0] - corner[0]) / math.dist(a, corner), (a[1] - corner[1]) / math.dist(a, corner))
    ub = ((b[0] - corner[0]) / math.dist(b, corner), (b[1] - corner[1]) / math.dist(b, corner))
    p0 = (corner[0] + (ua[0] + ub[0]) * inset * 1.4, corner[1] + (ua[1] + ub[1]) * inset * 1.4)
    p1 = (p0[0] + ua[0] * da, p0[1] + ua[1] * da)
    p3 = (p0[0] + ub[0] * db, p0[1] + ub[1] * db)
    quad = [p0, p3, (p1[0] + p3[0] - p0[0], p1[1] + p3[1] - p0[1]), p1]
    return quad if area(quad) > 0 else quad[::-1]


def window(m, x, z, w, h, arch=0, trim="c-portland", reveal=.2, y=0.0):
    """civic.opening: a surround standing `reveal` proud of the wall at y, the pane set back in it on the Heritage Window material."""
    from civic import opening
    opening(m, x, y, z, w, h, "c-glass", arch, trim, reveal)
    m.finishes[-1] = ("c-glass", True)


def lancet(m, x, z, w, h, trim="c-portland", reveal=.2, y=0.0, n=4):
    """A pointed (equilateral) arched window, as civic.opening: a surround standing `reveal` proud of the wall at y, its chamfered
    inner face stepping back to the pane on the Heritage Window material. z is the sill, h the height to the apex."""
    from city_landmarks import pointed

    def course(d, depth):
        a, b, zs, top = x - w / 2 + d, x + w / 2 - d, z + h - w * .87, z + h - d
        arch = pointed(a, b, zs, max(top, zs + (b - a) / 2 + .01), n)
        return [(u, y - depth, v) for u, v in [(a, z + d), (b, z + d), (b, zs)] + arch[::-1] + [(a, zs)]]
    rings = [course(0, -.09), course(0, reveal), course(min(.14, w * .12), .055)]
    k = len(rings[0])
    m.profile(rings, [trim] * (2 * k + 1) + ["c-glass"])
    m.finishes[-1] = ("c-glass", True)


def row(L, pitch, margin=1.0):
    """Centres of windows pitch apart along an edge of length L (edge frame: x from -L/2), clear of the ends by margin."""
    n = int((L - 2 * margin) // pitch)
    return [(k - (n - 1) / 2) * pitch for k in range(n)] if n > 0 else []


def balustrade(m, x0, x1, z, h, color, y=-.12, depth=.26, pitch=.32):
    """A plinth, square balusters and a rail from x0 to x1 standing on z (edge frame)."""
    m.box((x0 + x1) / 2, y, z, x1 - x0, depth, .16, color)
    n = max(1, int((x1 - x0 - .2) / pitch))
    for k in range(n):
        m.box(x0 + .1 + (x1 - x0 - .2) * (k + .5) / n, y, z + .15, .13, .13, h - .3, color)
    m.box((x0 + x1) / 2, y, z + h - .16, x1 - x0 + .02, depth + .04, .16, color)


def section_slab(m, section, y0, y1, color):
    """A section in the edge frame's x-z, run from y0 to y1 (city_landmarks.slab_y)."""
    from city_landmarks import slab_y
    slab_y(m, section, y0, y1, color)


def glass(m, section, y0, y1):
    """A pane: a section in the edge frame's x-z run from y0 to y1, all of it on the Heritage Window material."""
    n = len(m.finishes)
    section_slab(m, section, y0, y1, "c-glass")
    m.finishes[n:] = [("c-glass", True)] * (len(m.finishes) - n)


def oculus(m, x, z, w, h, trim="c-portland", y=0.0, frame=.2, sides=16):
    """An oval window: a stone frame standing 0.14 m proud of the wall at y, the pane in it (centre x, z; overall w by h)."""
    ring = lambda a, b: [(x + a * math.cos(math.tau * k / sides), z + b * math.sin(math.tau * k / sides)) for k in range(sides)]
    section_slab(m, ring(w / 2, h / 2), y - .14, y + .1, trim)
    glass(m, ring(w / 2 - frame, h / 2 - frame), y - .17, y - .1)


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cz + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


# ---- build and export ---------------------------------------------------------------------------------------------------------
def main(name, build, budget=15000):
    """Build one model from its survey entry and export game/assets/models/landmarks/<name>.glb."""
    import bpy
    from city_landmarks import export
    from urban import COLORS, MATERIALS, KitMesh, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = SURVEY[name]
    m = KitMesh()
    build(m, p)
    lo = min(v[2] for v in m.verts)
    assert lo <= p["ground_min"] + .05, (name, "base above the lowest ground", lo, p["ground_min"])
    export(name, m, budget, p["bearing"])
