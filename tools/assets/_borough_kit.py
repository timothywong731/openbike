"""Shared helpers for the 1.6.2 borough landmarks (tools/assets/borough_*.py, one standalone builder per landmark).

Each builder reads its entry of tools/assets/lm162_borough_survey.json (_landmark_survey.py: the OSM outline about the site, x east,
y north, the EA LiDAR ground and heights, metres OD), builds a KitMesh in the building's own axis frame (u along its main axis, v
across, z metres OD), turns it into the survey frame and exports game/assets/models/landmarks/<name>.glb through
city_landmarks.export. Two materials: London Finish, and Heritage Window for the recessed panes (the rich materials' glass and the
night's lit windows find them).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from city_landmarks import pointed, solid   # noqa: E402  (city_landmarks imports bpy)

SURVEY = HERE / "lm162_borough_survey.json"
GLASS = "bk-glass"
PANE = .012


def survey(name):
    return json.loads(SURVEY.read_text(encoding="utf-8"))[name]


def to_uv(pts, th):
    """Survey-frame points into the axis frame whose u axis lies th radians anticlockwise of x (east)."""
    c, s = math.cos(th), math.sin(th)
    return [(x * c + y * s, -x * s + y * c) for x, y in pts]


def turn(m, th):
    """The axis frame's vertices back into the survey frame."""
    c, s = math.cos(th), math.sin(th)
    m.verts = [(u * c - v * s, u * s + v * c, z) for u, v, z in m.verts]


def feat(m, o, ang, sec, n0, n1, color, sheen=False):
    """A section in (a, z) on the wall through o = (u, v) whose outward normal points at ang (a runs 90 degrees anticlockwise of
    the normal), run out from n0 to n1 off the wall (negative: into it)."""
    c, s = math.cos(ang), math.sin(ang)
    pt = lambda a, n, z: (o[0] + n * c - a * s, o[1] + n * s + a * c, z)
    solid(m, [[pt(a, n0, z) for a, z in sec], [pt(a, n1, z) for a, z in sec]], color, sheen)


def rect(a, b, z0, z1):
    return [(a, z0), (b, z0), (b, z1), (a, z1)]


def shape(kind, a, b, z0, z1, d=0.0, n=4, foot=None):
    """An opening's outline in (a, z), anticlockwise, grown by d all round: square, round or
    pointed (an equilateral-ish Gothic head). Same point count for every d. foot: how far the bottom grows (default d)."""
    f = d if foot is None else foot
    if kind == "square":
        return [(a - d, z0 - f), (b + d, z0 - f), (b + d, z1 + d), (a - d, z1 + d)]
    zs = z1 - (b - a) / 2 if kind == "round" else z1 - (b - a) * .72
    return [(a - d, z0 - f), (b + d, z0 - f), (b + d, zs)] + list(reversed(pointed(a - d, b + d, zs, z1 + d, n))) + [(a - d, zs)]


def window(m, o, ang, w, z0, z1, kind="round", frame="stone", fw=.18, proud=.12, depth=.1, pane=GLASS, n=4, lights=1,
           sill=True, foot=None):
    """A recessed window in one solid: a frame fw wide standing proud of the wall, its reveal returning depth behind the wall face,
    and the pane at the back (GLASS: the Heritage Window glazing; another colour for a door leaf or a blind panel). The walls are
    solid, so the pane stands PANE (1.2 cm) proud of the wall face, recessed behind the frame's front by proud - PANE: behind the
    face it would be hidden by the wall. lights > 1 adds stone mullions."""
    c, s = math.cos(ang), math.sin(ang)
    pt = lambda a, nn, z: (o[0] + nn * c - a * s, o[1] + nn * s + a * c, z)
    a, b = -w / 2, w / 2
    outer, inner = shape(kind, a, b, z0, z1, fw, n, foot), shape(kind, a, b, z0, z1, 0, n)
    rings = [[pt(x, -depth - .03, z) for x, z in outer], [pt(x, proud, z) for x, z in outer],
             [pt(x, proud, z) for x, z in inner], [pt(x, PANE, z) for x, z in inner]]
    solid(m, rings, [frame] * (1 + 3 * len(outer)) + [pane])
    if pane == GLASS:
        m.finishes[-1] = (GLASS, True)
    if lights > 1:
        zs = inner[2][1]
        for j in range(1, lights):
            x = a + w * j / lights
            feat(m, o, ang, rect(x - .06, x + .06, z0 - .05, zs + .08), -depth + .02, proud - .05, frame)
    if sill:
        feat(m, o, ang, rect(a - fw - .08, b + fw + .08, z0 - .16, z0 + .01), -.05, proud + .08, frame)


def door(m, o, ang, w, z0, z1, kind="pointed", frame="stone", leaf="bk-door", n=4):
    """A doorway: a deep moulded frame and a dark leaf at the back of its reveal (no glass). Its threshold stands 2 cm over z0, so
    the reveal's floor never lies in the plinth's top, and the frame stops 1 cm under z0 rather than running down into the plinth."""
    window(m, o, ang, w, z0 + .02, z1, kind, frame, fw=.32, proud=.13, depth=.25, pane=leaf, n=n, sill=False, foot=.03)


def triangulate(poly):
    """Ear clipping of a simple anticlockwise polygon: index triples (a long concave OSM ring's n-gon cap can tessellate into
    overlapping triangles)."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    idx, tris = list(range(len(poly))), []
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-9 or any(cross(a, b, poly[j]) > -1e-9 and cross(b, c, poly[j]) > -1e-9
                                             and cross(c, a, poly[j]) > -1e-9 for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            raise ValueError("no ear: the ring is not simple")
    return tris + [tuple(idx)]


def plinth(m, ring, z0, z1, color):
    """A prism on a (possibly concave) ring, its caps ear-clipped: the base that meets the ground over the whole footprint."""
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    tris = triangulate(ring)
    faces = [(c, b, a) for a, b, c in tris] + [(a + n, b + n, c + n) for a, b, c in tris]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    m.add(verts, faces, color)


def gable_x(m, u0, u1, v0, v1, eave, ridge, color, ov=.3):
    """A pitched roof running along u from u0 to u1 over v0..v1, its eaves ov out."""
    from city_landmarks import slab_x
    slab_x(m, [(v0 - ov, eave), (v1 + ov, eave), ((v0 + v1) / 2, ridge)], u0, u1, color)


def gable_y(m, v0, v1, u0, u1, eave, ridge, color, ov=.3):
    """A pitched roof running along v from v0 to v1 over u0..u1."""
    from city_landmarks import slab_y
    slab_y(m, [(u0 - ov, eave), (u1 + ov, eave), ((u0 + u1) / 2, ridge)], v0, v1, color)


def column(m, x, y, z0, z1, r, color, along_u=True, ionic=True, sides=12):
    """A classical column from z0 to z1 (abacus top): a square plinth, a moulded base, the shaft with its taper, and an Ionic
    capital (volutes as a cushion running along u or v) or a Doric/Tuscan one."""
    from city_landmarks import box, lathe
    q = r * 1.4
    box(m, x - q, x + q, y - q, y + q, z0, z0 + .3, color)
    levels = [(z0 + .3, r * 1.3), (z0 + .5, r * 1.3), (z0 + .55, r * 1.12), (z0 + .75, r * 1.08), (z0 + .8, r), (z1 - .75, r * .86),
              (z1 - .62, r * .96), (z1 - .45, r * .96)]
    lathe(m, x, y, levels + ([] if ionic else [(z1 - .2, r * 1.15)]), color, sides)
    if ionic:
        a, b = (r * 1.45, r * .95) if along_u else (r * .95, r * 1.45)
        box(m, x - a, x + a, y - b, y + b, z1 - .58, z1 - .22, color)
    q = r * 1.22
    box(m, x - q, x + q, y - q, y + q, z1 - .22, z1, color)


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
    p = survey(name)
    m = build(p)
    lo, hi = min(v[2] for v in m.verts), max(v[2] for v in m.verts)
    export(name, m, budget, p["bearing"])
    print(f"{name}: base {lo:.2f} m OD (ground_min {p['ground_min']}), top {hi:.2f} m OD (DSM {p['top']})")
