"""Shared helpers for the 1.6.4 memwest memorials round Hyde Park Corner, Green Park and Park Lane (tools/assets/memwest_<name>.py,
one standalone builder each; build_assets.py runs those, never this).

Each builder reads its entry of lm164_memwest_survey.json (no --route: the survey frame is x east, y north, metres from the site,
z metres OD). Memorials OSM maps as a building (the Bomber Command pavilion, the Wellington statue) were surveyed by
_landmark_survey.py from their chunk footprints; the ones OSM maps only as a node or a non-building area were surveyed the same way
from the outline their builder declares (OUTLINE_BNG, British National Grid), so the survey's LiDAR ground and top mean the same
thing for every entry. Builders keep their own BNG anchors and turn them into the survey frame with local().

The figures (soldiers, riders, horses, mules, a dog) are built procedurally as simple faceted forms (the 1.6.3 figure rule: no
image pipeline), in a figure frame facing +y, x to the figure's right, z up from its feet, life size; put() scales, turns and
places them. Two materials, as the other landmark kits: London Finish, and Heritage Window for glazing (none here).
"""
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _stjames_kit   # noqa: E402
from city_landmarks import lathe, prism, solid   # noqa: E402,F401
from urban import KitMesh   # noqa: E402,F401

SURVEY_PATH = HERE / "lm164_memwest_survey.json"
SURVEY = json.loads(SURVEY_PATH.read_text(encoding="utf-8"))
# ponytail: _stjames_kit.run reads its module SURVEY dict, so this group's entries join it rather than copying run().
_stjames_kit.SURVEY.update(SURVEY)
DATA = HERE.parents[1] / "game/world_data/london_p1"
_GRIDS = {}


def run(name, build, finish, budget=15000):
    _stjames_kit.run(name, build, finish, budget)


def local(p, e, n):
    """A BNG point in the survey frame of entry p (bearing 0: x east, y north)."""
    assert p["bearing"] == 0.0, p["bearing"]
    return e - p["site"][0], n - p["site"][1]


def grade(p, x, y):
    """The game's terrain, m OD, under a survey-frame point (the chunk's terrain grid, bilinear)."""
    e, n = x + p["site"][0], y + p["site"][1]
    key = f"{int(e) // 500}_{int(n) // 500}"
    if key not in _GRIDS:
        folder = DATA / "chunks" / key
        g = json.loads((folder / "world.json").read_text(encoding="utf-8"))["terrain"]
        _GRIDS[key] = g, [h for (h,) in struct.iter_unpack("<f", (folder / g["file"]).read_bytes())]
    g, h = _GRIDS[key]
    q, r = (e - g["e0"]) / g["cell_m"], (n - g["n0"]) / g["cell_m"]
    i, j = math.floor(q), math.floor(r)
    k, a, t = i + j * g["cols"], q - i, r - j
    return ((1 - a) * h[k] + a * h[k + 1]) * (1 - t) + ((1 - a) * h[k + g["cols"]] + a * h[k + g["cols"] + 1]) * t


def low(p, x, y, r):
    """The lowest game terrain over a square of half side r about (x, y)."""
    return min(grade(p, x + dx * r, y + dy * r) for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def put(dst, src, ang, dx, dy, dz=0.0, k=1.0):
    """src scaled by k, turned ang (radians anticlockwise) about z and moved to (dx, dy, dz), appended to dst."""
    c, s = math.cos(ang), math.sin(ang)
    base = len(dst.verts)
    dst.verts += [(dx + k * (x * c - y * s), dy + k * (x * s + y * c), dz + k * z) for x, y, z in src.verts]
    dst.faces += [tuple(base + i for i in f) for f in src.faces]
    dst.finishes += src.finishes


def obox(m, cx, cy, hu, hv, z0, z1, ang, color):
    """A box of half sizes hu (along ang) and hv (across) about (cx, cy) from z0 to z1."""
    c, s = math.cos(ang), math.sin(ang)
    prism(m, [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv))], z0, z1, color)


def ribbon(m, line, t0, t1, z0, z1, color):
    """A closed wall along the polyline line (open, at least two points), from t0 to t1 off it on its left (t0 < t1), from z0 to
    z1 (numbers, or one per point); corners mitred. Each face is wound away from its own segment's middle."""
    n = len(line)
    zb = z0 if isinstance(z0, (list, tuple)) else [z0] * n
    zt = z1 if isinstance(z1, (list, tuple)) else [z1] * n
    norms = []
    for i in range(n):
        a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        d = math.dist(a, b)
        norms.append((-(b[1] - a[1]) / d, (b[0] - a[0]) / d))
    def off(i, t):
        nx, ny = norms[i]
        if 0 < i < n - 1:   # mitre: the corner moves so each side stands t off its own segment
            a, b = line[i - 1], line[i]
            d = math.dist(a, b)
            sx, sy = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
            k = max(nx * sx + ny * sy, .5)
            return line[i][0] + nx * t / k, line[i][1] + ny * t / k
        return line[i][0] + nx * t, line[i][1] + ny * t
    P = [[(*off(i, t0), zb[i]), (*off(i, t1), zb[i]), (*off(i, t1), zt[i]), (*off(i, t0), zt[i])] for i in range(n)]
    faces = []
    for i in range(n - 1):
        for k in range(4):
            faces.append([P[i][k], P[i + 1][k], P[i + 1][(k + 1) % 4], P[i][(k + 1) % 4]])
    faces += [P[0][::-1], P[-1]]
    centre = [sum(q[j] for r in P for q in r) / (4 * n) for j in range(3)]
    for i, f in enumerate(faces):
        seg = i // 4 if i < 4 * (n - 1) else (0 if i == 4 * (n - 1) else n - 2)
        mid = [sum(q[j] for q in P[seg] + P[seg + 1]) / 8 for j in range(3)]
        fc = [sum(q[j] for q in f) / 4 for j in range(3)]
        hint = [fc[j] - mid[j] for j in range(3)]
        if i >= 4 * (n - 1):   # the end caps face along the line
            hint = [fc[j] - centre[j] for j in range(3)]
        _face(m, f, hint, color)


def _face(m, pts, hint, color):
    nx = ny = nz = 0.0
    for i, (x, y, z) in enumerate(pts):
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y - y1) * (z + z1)
        ny += (z - z1) * (x + x1)
        nz += (x - x1) * (y + y1)
    if nx * hint[0] + ny * hint[1] + nz * hint[2] < 0:
        pts = pts[::-1]
    m.add(list(pts), [tuple(range(len(pts)))], color)


def arc(c, r, a0, a1, n):
    """n + 1 points on the circle about c of radius r from angle a0 to a1 (radians)."""
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def circle(p0, p1, p2):
    """The centre and radius of the circle through three points."""
    (ax, ay), (bx, by), (cx, cy) = p0, p1, p2
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.dist((ux, uy), p0)


# ---- figures (life size, facing +y, x to the right, feet on z = 0) ---------------------------------------------------------------

def man(t, c, hat="cap", coat=.62, arms=None, kilt=False, nude=False):
    """A standing man about 1.8 m: legs, a coat's skirt down to coat (m), torso, neck, head and a hat; arms is a list of
    (shoulder-relative hand points) for the right arm then the left, each a polyline from the shoulder."""
    for x in (-.11, .11):
        t.beam((x, 0, .02), (x * .95, 0, .86), .085 if not nude else .075, c, 6, tip=.065)
        t.box(x, .05, -.01, .11, .26, .1, c)                                          # the boots or feet
    if kilt:
        lathe(t, 0, 0, [(.55, .25), (.95, .2)], c, 8)
    elif not nude:
        lathe(t, 0, 0, [(coat, .25), (.95, .2)], c, 8)                               # the coat's skirt
    else:
        lathe(t, 0, 0, [(.82, .16), (.98, .18)], c, 8)                               # the hips
    t.rectangular(0, 0, [(.92, .36, .22), (1.3, .42, .25), (1.47, .4, .22)], c)        # the torso
    lathe(t, 0, .01, [(1.44, .055), (1.53, .06)], c, 6)                              # the neck
    lathe(t, 0, .02, [(1.52, .08), (1.58, .1), (1.68, .1), (1.75, .06)], c, 8)       # the head
    if hat == "bearskin":
        lathe(t, 0, .02, [(1.66, .12), (1.85, .14), (2.02, .11), (2.08, .05)], c, 8)
    elif hat == "bonnet":       # the Highlander's feather bonnet
        lathe(t, 0, 0, [(1.65, .12), (1.8, .15), (1.92, .13), (1.97, .06)], c, 8)
        t.beam((.08, -.02, 1.85), (.12, -.06, 2.0), .04, c, 4, tip=.02)
    elif hat == "helmet":       # a dragoon's helmet and plume
        lathe(t, 0, .02, [(1.66, .115), (1.75, .12), (1.82, .08)], c, 8)
        t.beam((0, .0, 1.8), (0, -.18, 1.96), .035, c, 4, tip=.015)
    elif hat == "cap":          # a fusilier's fur cap, shorter
        lathe(t, 0, .02, [(1.66, .12), (1.82, .13), (1.9, .06)], c, 8)
    elif hat == "flying":       # an airman's flying helmet
        lathe(t, 0, .02, [(1.6, .11), (1.7, .115), (1.77, .07)], c, 8)
    for side, arm in zip((1, -1), arms or [[(.25, 0, 1.42), (.3, .02, 1.1), (.28, .06, .86)]] * 2):
        for a, b in zip(arm, arm[1:]):
            t.beam((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), .055, c, 5)


def figure(c, **kw):
    t = KitMesh()
    man(t, c, **kw)
    return t


def horse(c, gait="stand", neck_up=.0, tail=True):
    """A horse about 1.62 m at the withers, facing +y. gait: stand (all four hooves down), rear (forelegs raised: the hind legs
    carry it) or climb (the near fore raised a step)."""
    t = KitMesh()

    def ring(y, w, h, z):
        return [(-w, y, z - h * .45), (w, y, z - h * .45), (w * 1.05, y, z + h * .1), (w * .7, y, z + h * .5), (-w * .7, y, z + h * .5),
                (-w * 1.05, y, z + h * .1)]
    lift = .45 if gait == "rear" else 0.0
    pitch = lambda y: lift * (y + .9) / 1.8                                          # the body tips up toward the head
    body = [(-.98, .2, .44, 1.22), (-.75, .3, .6, 1.27), (-.25, .32, .66, 1.24), (.25, .31, .64, 1.24), (.6, .29, .66, 1.3),
            (.88, .2, .52, 1.44)]
    solid(t, [ring(y, w, h, z + pitch(y)) for y, w, h, z in body], c)
    nb, nt = (0, .78, 1.42 + pitch(.78)), (0, 1.12, 1.98 + neck_up + pitch(1.12))
    t.beam(nb, nt, .24, c, 6, tip=.14)                                                  # the neck
    t.beam((0, nt[1] - .05, nt[2] + .05), (0, nt[1] + .38, nt[2] - .32), .13, c, 6, tip=.08)   # the head
    for s in (-1, 1):
        t.beam((s * .06, nt[1] - .04, nt[2] + .08), (s * .07, nt[1] - .08, nt[2] + .22), .03, c, 4, tip=.01)   # the ears
    t.beam((0, nt[1] - .15, nt[2] + .02), (0, .62, 1.62 + pitch(.62)), .05, c, 4)      # the mane's crest
    if tail:
        t.beam((0, -.95, 1.32 + pitch(-.95)), (0, -1.12, .62), .09, c, 5, tip=.05)
    for s in (-1, 1):
        for y, fore in ((.62, True), (-.72, False)):
            top = (s * .17, y, 1.0 + pitch(y))
            if gait == "rear" and fore:
                knee = (s * .17, y + .3, .95 + lift)
                foot = (s * .17, y + .15 + (.08 if s > 0 else 0), .6 + lift)
            elif gait == "climb" and fore and s > 0:
                knee = (s * .17, y + .25, .62)
                foot = (s * .17, y + .3, .3)
            else:
                knee = (s * .16, y + (.02 if fore else -.1), .5)
                foot = (s * .16, y + (.0 if fore else .02), .03)
            t.beam(top, knee, .11, c, 5, tip=.07)
            t.beam(knee, foot, .06, c, 5, tip=.055)
            t.box(foot[0], foot[1] + .02, foot[2] - .04, .12, .15, .08, c)            # the hoof
    return t


def rider(t, c, seat_y=-.05, seat_z=1.55, hat="bicorne", right=None, left=None, cloak=False):
    """A rider seated astride at (0, seat_y, seat_z) of a horse() frame: thighs and boots down the flanks, torso, head and hat;
    right / left: the arm's polylines from the shoulder (figure frame, absolute)."""
    for s in (-1, 1):
        t.beam((s * .16, seat_y + .05, seat_z + .05), (s * .32, seat_y + .35, seat_z - .25), .09, c, 5, tip=.075)
        t.beam((s * .32, seat_y + .35, seat_z - .25), (s * .3, seat_y + .25, seat_z - .7), .065, c, 5, tip=.055)
    if cloak:
        lathe(t, 0, seat_y - .05, [(seat_z - .1, .3), (seat_z + .5, .24)], c, 8)
    t.rectangular(0, seat_y, [(seat_z - .02, .34, .24), (seat_z + .38, .38, .24), (seat_z + .56, .36, .22)], c)
    lathe(t, 0, seat_y + .01, [(seat_z + .53, .055), (seat_z + .62, .06)], c, 6)
    lathe(t, 0, seat_y + .02, [(seat_z + .6, .08), (seat_z + .66, .1), (seat_z + .76, .1), (seat_z + .83, .06)], c, 8)
    z = seat_z + .78
    if hat == "bicorne":       # worn athwart
        t.beam((-.25, seat_y + .02, z), (.25, seat_y + .02, z), .07, c, 4, tip=.02)
        t.box(0, seat_y + .02, z - .02, .3, .16, .14, c)
    elif hat == "helm":
        lathe(t, 0, seat_y + .02, [(z - .08, .12), (z + .06, .11), (z + .16, .03)], c, 8)
    for side, arm in ((1, right), (-1, left)):
        arm = arm or [(.24, seat_y, seat_z + .5), (.28, seat_y + .2, seat_z + .25), (.12, seat_y + .45, seat_z + .2)]
        for a, b in zip(arm, arm[1:]):
            t.beam((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), .055, c, 5)
