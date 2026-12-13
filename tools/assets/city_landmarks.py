"""The City and Tower Bridge landmarks of the nine routes: Tower Bridge, the Tower of London, St Paul's Cathedral, the Royal Exchange,
the Bank of England and the Shard, each but the Shard with its far LOD (<name>-lod1.glb). Blender 5.3, metres, vertex heights OD.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_landmarks.py

Original geometry from measured data only: tools/assets/city_survey.json (_city_survey.py: OSM outlines, EA LiDAR heights). Each GLB's
origin is its survey origin (heritage.json's site) at 0 m OD; a model is built in its survey frame (x across, y along its axis) and
yawed by the frame's bearing, so +X is east and +Y north in the GLB. Sources: content/landmarks/SOURCES.md.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).parent))
from urban import COLORS, MATERIALS, KitMesh, make_material, linear

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/landmarks"
SURVEY = json.loads((Path(__file__).parent / "city_survey.json").read_text(encoding="utf-8"))
PALETTE = {
    "portland": "e3d5bc", "portland-shade": "cfc1a8", "granite": "a8a397", "slate": "6f6769", "lead": "b0aeb7",
    "lead-dark": "8c8a93", "gilt": "d9a52a", "tb-blue": "6c98c6", "tb-white": "e6e4dd", "tb-glass": "4a5d6a",
    "ragstone": "a49b87", "caen": "d8cfb8", "shard-glass": "8199ad", "shard-band": "5f7385",
}
BUDGET = (20000, 4000)   # art bible section 5, hero landmark: LOD0 (under the bible's 50 000 to keep the GLBs small), LOD1


# ---- geometry ----------------------------------------------------------------------------------------------------------------

def newell(ring):
    n = [0.0, 0.0, 0.0]
    for (x1, y1, z1), (x2, y2, z2) in zip(ring, ring[1:] + ring[:1]):
        n[0] += (y1 - y2) * (z1 + z2)
        n[1] += (z1 - z2) * (x1 + x2)
        n[2] += (x1 - x2) * (y1 + y2)
    return n


def solid(m, rings, color, sheen=False):
    """A closed solid through rings of equal length (KitMesh.profile), turned outward whichever way the rings run."""
    mid = lambda r: [sum(p[i] for p in r) / len(r) for i in range(3)]
    a, b, n = mid(rings[0]), mid(rings[-1]), newell(rings[-1])
    if sum(n[i] * (b[i] - a[i]) for i in range(3)) < 0:
        rings = [r[::-1] for r in rings]
    m.profile(rings, color, sheen)


def prism(m, pts, z0, z1, color, sheen=False):
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def slab_y(m, section, y0, y1, color):
    """A section in x-z, run along y from y0 to y1."""
    solid(m, [[(x, y0, z) for x, z in section], [(x, y1, z) for x, z in section]], color)


def slab_x(m, section, x0, x1, color):
    """A section in y-z, run along x from x0 to x1."""
    solid(m, [[(x0, y, z) for y, z in section], [(x1, y, z) for y, z in section]], color)


def box(m, x0, x1, y0, y1, z0, z1, color, sheen=False):
    prism(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, color, sheen)


def obox(m, cx, cy, along, across, z0, z1, ang, color):
    """A box turned ang (radians) in plan: half its length along the turned x, half its depth across."""
    c, s = math.cos(ang), math.sin(ang)
    prism(m, [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-along, -across), (along, -across), (along, across), (-along, across))],
          z0, z1, color)


def lathe(m, x, y, levels, color, sides=8, sheen=False):
    """Rings about (x, y) at (z, radius) levels; an octagon has flats square to the axes."""
    ph = math.pi / sides
    solid(m, [[(x + r * math.cos(ph + a * math.tau / sides), y + r * math.sin(ph + a * math.tau / sides), z) for a in range(sides)]
              for z, r in levels], color, sheen)


def rod(m, a, b, r, color, sides=4):
    m.beam(a, b, r, color, sides)


def pointed(a, b, zs, za, n):
    """An arch's soffit from (a, zs) over its apex to (b, zs), the springings left out: two arcs meeting at the apex
    (za - zs >= half the span; equal is a round arch)."""
    w, h = (b - a) / 2, za - zs
    r = (w * w + h * h) / (2 * w)
    t0 = math.atan2(h, w - r)
    left = [(a + r + r * math.cos(math.pi + (t0 - math.pi) * i / n), zs + r * math.sin(math.pi + (t0 - math.pi) * i / n))
            for i in range(1, n + 1)]
    return left + [(a + b - x, z) for x, z in reversed(left[:-1])]


def arcade(x0, x1, z0, z1, arches, n):
    """A wall's section in x-z from x0 to x1 and z0 to z1, with arched openings (a, b, springing, apex) from its foot."""
    pts = [(x0, z0)]
    for a, b, zs, za in arches:
        pts += [(a, z0), (a, zs)] + pointed(a, b, zs, za, n) + [(b, zs), (b, z0)]
    return pts + [(x1, z0), (x1, z1), (x0, z1)]


def interp(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + (ys[i] - ys[i - 1]) * t
    return ys[-1]


def inside(p, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def along_edges(m, pts, pitch, half, depth, proud, z0, z1, color, min_edge=0.0, margin=1.2, keep=None):
    """Boxes along a counter-clockwise outline's edges (windows, merlons, blind panels): pitch apart, margin clear of the corners,
    their outer face proud of the wall. keep(mid, normal) picks the edges."""
    count = 0
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        length = math.dist(a, b)
        usable = length - 2 * margin
        if length < min_edge or usable < 2 * half:
            continue
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        nx, ny = dy, -dx                                   # outward: right of a counter-clockwise edge
        if keep and not keep(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (nx, ny)):
            continue
        k = max(1, int(usable // pitch))
        for j in range(k):
            t = margin + usable * (j + .5) / k
            cx, cy = a[0] + dx * t + nx * (proud - depth / 2), a[1] + dy * t + ny * (proud - depth / 2)
            obox(m, cx, cy, half, depth / 2, z0, z1, math.atan2(dy, dx), color)
            count += 1
    return count


def clip(pts, side):
    """A polygon cut to where side(p) >= 0, side linear in p (Sutherland-Hodgman)."""
    out = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        a, b = side(p), side(q)
        if a >= 0:
            out.append(p)
        if a * b < 0:
            out.append((p[0] + a / (a - b) * (q[0] - p[0]), p[1] + a / (a - b) * (q[1] - p[1])))
    return out


def ccw(pts):
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    return pts if area > 0 else pts[::-1]


def scaled(pts, k):
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


# ---- Tower Bridge (Historic England 1357515, 1385980) -------------------------------------------------------------------------
# Structure only: piers, the two main towers with their carriageway and footway arches, the high walkways, the side spans' suspension
# chains and hangers, the deck's edge girders with parapets and lamps, the shore towers. No deck: the road ribbon is the road's. In the
# lane corridor (1.9 m either side of OSM's centreline, which runs 1.2-5 m east of the bridge's axis) nothing stands 0.15-2.3 m above
# the deck: the piers and abutments stop 0.4-0.5 m under it and the arches open 5.6 m (main towers) and 6.6 m (shore towers) either side.
# For the network's deck (not built here): snap the bridge's road to this axis, as on OSM's line a 10 m ribbon runs into the north tower's
# east arch jamb and past the east girder, and oncoming traffic meets the piers between the arches; fill the deck to the girders (9.3 m
# either side); carry the approaches on past the shore towers at the DSM deck's 10-11 m OD (the DTM there is the ground, 4-5 m).

TB_BASE = -1.0          # the piers' foot, under the river (the DSM's water: 3.1 m OD)
TB_HALF = (10.4, 6.8)   # a main tower's body (DSM over 53 m: +-10.6 across, +-7 along)


def tower_bridge(far):
    s = SURVEY["tower-bridge"]
    m = KitMesh()
    ys, hs = [p[0] for p in s["deck"]], [p[1] for p in s["deck"]]
    deck = lambda y: interp(y, ys, hs)
    sides = 6 if far else 8
    w, t = TB_HALF
    for (_, ty), pier in zip(s["towers"], s["piers"]):
        prism(m, ccw([tuple(p) for p in pier]), TB_BASE, 8.6, "granite")
        box(m, -16, 19.5, ty - 9.6, ty + 9.6, 8.4, 12.6, "granite")             # the pier's top, 0.4 m under the deck
        # The tower's foot: the carriageway's pointed arch, a footway arch either side
        n = 2 if far else 5
        slab_y(m, arcade(-w, w, 12.5, 30.0, [(-8.2, -6.2, 15.6, 18.2), (-5.6, 5.6, 18.4, 24.8), (6.2, 8.2, 15.6, 18.2)], n),
               ty - t, ty + t, "portland")
        box(m, -w - .25, w + .25, ty - t - .25, ty + t + .25, 29.7, 30.4, "portland-shade")
        box(m, -w + .2, w - .2, ty - t + .2, ty + t - .2, 29.9, 55.6, "portland")
        box(m, -w - .05, w + .05, ty - t - .05, ty + t + .05, 42.0, 42.6, "portland-shade")
        box(m, -w - .15, w + .15, ty - t - .15, ty + t + .15, 55.2, 55.9, "portland-shade")
        m.rectangular(0, ty, [(55.8, 2 * w - 1.6, 2 * t - 1.6), (66.0, 2.4, 2.4)], "slate")
        lathe(m, 0, ty, [(65.9, 1.1), (67.4, 1.1), (70.6, .06)], "slate", 4 if far else 8)
        if not far:
            lathe(m, 0, ty, [(70.3, .12), (70.6, .22), (71.2, .03)], "gilt", 6)
            for sx in (-1, 1):                                                    # dormers on the roof's four faces
                box(m, sx * 8.0 - .9, sx * 8.0 + .9, ty - .9, ty + .9, 57.0, 59.2, "portland")
                slab_x(m, [(ty - 1.1, 59.1), (ty + 1.1, 59.1), (ty, 60.4)], sx * 8.0 - 1.0, sx * 8.0 + 1.0, "slate")
            for sy in (-1, 1):
                box(m, -.9, .9, ty + sy * 5.0 - .9, ty + sy * 5.0 + .9, 57.0, 59.2, "portland")
                slab_y(m, [(-1.1, 59.1), (1.1, 59.1), (0, 60.4)], ty + sy * 5.0 - 1.0, ty + sy * 5.0 + 1.0, "slate")
            # Lancet windows: three a row on the river faces, two on the flanks
            for z in (32.6, 37.4, 45.4, 50.0):
                for x in (-4.2, 0, 4.2):
                    for sy in (-1, 1):
                        box(m, x - .55, x + .55, ty + sy * (t - .2) - .1, ty + sy * (t - .2) + .1 + sy * .04, z, z + 2.8, "window-dark")
                for y in (-2.6, 2.6):
                    for sx in (-1, 1):
                        box(m, sx * (w - .2) - .1 + sx * .04, sx * (w - .2) + .1 + sx * .04, ty + y - .55, ty + y + .55, z, z + 2.8,
                            "window-dark")
        for sx in (-1, 1):                                                        # the corner turrets and their spirelets
            for sy in (-1, 1):
                x, y = sx * (w - .4), ty + sy * (t - .9)
                lathe(m, x, y, [(12.4, 1.7), (58.6, 1.7)] if far else [(12.4, 1.6), (58.0, 1.6), (58.0, 1.9), (58.6, 1.9)], "portland", sides)
                lathe(m, x, y, [(58.5, 1.6 if far else 1.75), (66.6, .1)], "slate", sides)
                if not far:
                    lathe(m, x, y, [(66.4, .07), (66.7, .18), (67.3, .03)], "gilt", 4)
    # The high walkways: lattice girders round a glazed box, from tower to tower
    y1 = s["towers"][1][1] - t + .4
    for sx in (-1, 1):
        xc = sx * 7.7
        if far:
            box(m, xc - 2.5, xc + 2.5, -y1, y1, 45.0, 50.9, "tb-blue")
            continue
        box(m, xc - 2.3, xc + 2.3, .15 - y1, y1 - .15, 45.6, 50.3, "tb-glass")
        box(m, xc - 2.55, xc + 2.55, -y1, y1, 50.2, 50.9, "tb-white")
        box(m, xc - 2.55, xc + 2.55, .05 - y1, y1 - .05, 45.0, 45.7, "tb-blue")
        panels = 20
        for face in (xc - 2.42, xc + 2.42):
            for i in range(panels + 1):
                y = -y1 + .4 + (2 * y1 - .8) * i / panels
                rod(m, (face, y, 45.5), (face, y, 50.4), .13, "tb-blue")
                if i < panels:
                    yn = -y1 + .4 + (2 * y1 - .8) * (i + 1) / panels
                    rod(m, (face, y, 45.55 if i % 2 else 50.35), (face, yn, 50.35 if i % 2 else 45.55), .1, "tb-blue")
    # The side spans' suspension chains (the DSM's chain tops fit 15.6 m + 0.0094 (|y| - 104)^2), hung over the deck's edge girders
    top = lambda y: 15.6 + .0094 * (abs(y) - 104) ** 2
    depth = lambda y: 1.1 + 1.5 * min(1, max(0, (104 - abs(y)) / 57)) ** 1.5 + .7 * min(1, max(0, (abs(y) - 104) / 31))
    step = 8.0 if far else 4.0
    for sy in (-1, 1):
        ys_ = [sy * (46.6 + (135.2 - 46.6) * i / round(88.6 / step)) for i in range(round(88.6 / step) + 1)]
        for sx in (-1, 1):
            x = sx * 9.4
            if far:
                solid(m, [[(x - .4, y, top(y) - depth(y)), (x + .4, y, top(y) - depth(y)), (x + .4, y, top(y)), (x - .4, y, top(y))]
                          for y in ys_], "tb-blue")
                continue
            for z0, z1, color in ((lambda y: top(y) - .55, top, "tb-white"),
                                  (lambda y: top(y) - depth(y), lambda y: top(y) - depth(y) + .55, "tb-blue")):
                solid(m, [[(x - .45, y, z0(y)), (x + .45, y, z0(y)), (x + .45, y, z1(y)), (x - .45, y, z1(y))] for y in ys_], color)
            for i, y in enumerate(ys_[1:-1], 1):
                rod(m, (x, y, top(y) - depth(y) + .3), (x, y, top(y) - .3), .09, "tb-blue")
                yn = ys_[i + 1]
                if i % 2:
                    rod(m, (x, y, top(y) - depth(y) + .3), (x, yn, top(yn) - .3), .08, "tb-blue")
                else:
                    rod(m, (x, y, top(y) - .3), (x, yn, top(yn) - depth(yn) + .3), .08, "tb-blue")
            for y in [sy * v for v in range(53, 132, 6)]:                            # hangers into the edge girder
                if top(y) - depth(y) - deck(y) > .8:
                    rod(m, (sx * 9.55, y, top(y) - depth(y) + .2), (sx * 9.55, y, deck(y) - .3), .07, "tb-blue")
    # The deck's edge girders and parapets, end to end, 9.3-9.9 m either side of the axis
    gy = [-162 + 324 * i / (32 if far else 64) for i in range((32 if far else 64) + 1)]
    # Carry the outer walks under the network's offset road. The survey includes two
    # vehicle returns near the middle, so use the unobstructed deck stations here.
    walk = lambda y: interp(y, [-162, -100, -50, 0, 50, 110, 162], [10, 11.69, 12.95, 13.65, 12.99, 12.04, 11.32])
    solid(m, [[(x, y, walk(y) + z) for x, z in ((-9.48, -1.14), (9.48, -1.14), (9.48, -.32), (-9.48, -.32))]
              for y in gy[::2][1:-1]], "granite")
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 9.3, sx * 9.9))
        solid(m, [[(x0, y, deck(y) - 1.8), (x1, y, deck(y) - 1.8), (x1, y, deck(y) + 1.15), (x0, y, deck(y) + 1.15)] for y in gy], "tb-blue")
        if not far:
            for y in (-158, -150, -126, -114, -102, -90, -78, -66, -54, -24, -8, 8, 24, 54, 66, 78, 90, 102, 114, 126, 150, 158):
                z = deck(y) + 1.05
                lathe(m, sx * 9.6, y, [(z, .16), (z + .5, .16), (z + .6, .09), (z + 3.6, .07), (z + 3.7, .2), (z + 4.3, .24),
                                       (z + 4.6, .05)], "iron", 6)
                lathe(m, sx * 9.6, y, [(z + 3.75, .25), (z + 4.25, .27)], "warm-glass", 6)
    # The shore towers on their abutments, the road through a round arch
    for (cx, hw), shore in (((0.0, 13.0), s["shore"][0]), ((1.5, 12.0), s["shore"][1])):
        yl = [p[1] for p in shore]
        yc, hd = (min(yl) + max(yl)) / 2, (max(yl) - min(yl)) / 2 - .3
        d = deck(yc)
        top_ = s["tops"]["south_shore" if yc < 0 else "north_shore"]
        box(m, cx - hw - .6, cx + hw + .6, yc - hd - 1.0, yc + hd + 1.0, TB_BASE, d - .5, "granite")
        slab_y(m, arcade(cx - hw, cx + hw, d - .6, 30.6, [(cx - 6.6, cx + 6.6, d + 3.0, d + 9.6)], 3 if far else 7), yc - hd, yc + hd,
               "portland")
        box(m, cx - hw - .25, cx + hw + .25, yc - hd - .25, yc + hd + .25, 30.3, 30.9, "portland-shade")
        slab_x(m, [(yc - hd + .2, 30.5), (yc + hd - .2, 30.5), (yc, 33.6)], cx - hw + .5, cx + hw - .5, "slate")
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * (hw - .3), yc + sy * (hd - .3)
                lathe(m, x, y, [(d - .7, 1.4), (31.3, 1.4)], "portland", sides)
                lathe(m, x, y, [(31.2, 1.55), (top_ - .2, .1)], "slate", sides)
        if not far:
            for sy in (-1, 1):
                for x in (cx - 3.2, cx, cx + 3.2):
                    box(m, x - .55, x + .55, yc + sy * hd - .1, yc + sy * hd + .1 + sy * .04, 22.8, 26.4, "window-dark")
    return m


# ---- The Tower of London (scheduled monument 1002061) -------------------------------------------------------------------------
# The White Tower, its turrets and lead cupolas; the inner and outer curtain walls and their towers as OSM maps them, each to its LiDAR
# height, battlemented on the faces looking out. All stand on one footing under the ground, so the parts are one piece.

def tower_of_london(far):
    s = SURVEY["tower-of-london"]
    m = KitMesh()
    floor = min(p["base"] for p in s["parts"]) - .8
    prism(m, ccw([tuple(p) for p in s["hull"]]), floor - .5, floor, "ragstone")
    outlines = [ccw([tuple(q) for q in p["footprint"]]) for p in s["parts"]]

    def outward(mid, n, own):   # an edge facing out of the castle, not into another part
        probe = (mid[0] + n[0] * .3, mid[1] + n[1] * .3)
        return not any(inside(probe, o) for o in outlines if o is not own)

    for k, (p, pts) in enumerate(zip(s["parts"], outlines)):
        bottom = floor - .05 - .004 * k
        lift = .6 if far else 0
        stone = "caen" if p["kind"] in ("keep", "stair") else "ragstone"
        if p["kind"] == "keep":
            top = s["keep_parapet"]
            prism(m, pts, bottom, top - .6 + lift, stone)
            if not far:
                along_edges(m, pts, 1.9, .5, .45, .06, top - .7, top + .3, stone, margin=1.0)
                for z in (p["ground"] + 8.5, p["ground"] + 14.5, p["ground"] + 19.5):
                    along_edges(m, pts, 5.2, .55, .2, .04, z, z + 2.4, "window-dark", min_edge=6.0, margin=2.5)
            continue
        if p["kind"] == "bridge":
            prism(m, pts, p["ground"] + p["min_height"], p["top"] + .003 * k + lift, stone)
            continue
        top = p["top"] + .003 * k
        prism(m, pts, bottom, top + lift, stone)
        if not far and p["kind"] in ("tower", "wall"):
            if p["kind"] == "tower":
                pick = lambda mid, n, own=pts: outward(mid, n, own)
            else:   # a curtain: its faces away from the keep
                pick = lambda mid, n, own=pts: (mid[0] * n[0] + mid[1] * n[1]) > 0 and outward(mid, n, own)
            along_edges(m, pts, 2.6, .55, .5, .06, top - .12, top + .95, stone, keep=pick)
    # The keep's turrets: three square, the round one in the north-east, each under a lead ogee cupola and a gilt vane
    cap = s["keep_parapet"] + 4.8
    for x, y, r in s["turrets"]:
        if r:
            lathe(m, x, y, [(floor - .1, 3.6), (cap, 3.6)], "caen", 8 if far else 16)
        else:
            box(m, x - 2.6, x + 2.6, y - 2.6, y + 2.6, floor - .1, cap, "caen")
        if not far:
            lathe(m, x, y, [(cap - .1, 2.9), (cap + .4, 2.9)], "caen", 8)
        lathe(m, x, y, [(cap - .05, 2.5), (cap + 1.4, 2.7), (cap + 3.0, 2.0), (cap + 4.2, 1.0), (cap + 5.0, .4), (cap + 5.5, .1)],
              "lead-dark", 6 if far else 12)
        if not far:
            rod(m, (x, y, cap + 5.3), (x, y, s["turret_top"]), .05, "gilt")
            rod(m, (x - .5, y, s["turret_top"] - .7), (x + .5, y, s["turret_top"] - .7), .04, "gilt")
    return m


# ---- St Paul's Cathedral (Historic England 1079157) ---------------------------------------------------------------------------
# The OSM outline to the screen walls' balustrade, the nave, choir and transept roofs, the dome on its peristyle drum (the DSM's
# profile), the lantern, ball and cross; the west front's two-storey portico and pediment between its two towers.

SP_AXIS = -0.6   # the nave's axis, x: midway between the west towers in the DSM (the dome's centre is the frame's origin)


def st_pauls(far):
    s = SURVEY["st-pauls"]
    m = KitMesh()
    base = s["base"] - .4
    fp, cornice, balustrade = (ccw([tuple(p) for p in s[k]]) for k in ("footprint", "cornice", "balustrade"))
    prism(m, fp, base, 46.3, "portland")
    prism(m, cornice, 45.5, 46.4, "portland-shade")
    prism(m, balustrade, 46.35, 47.4, "portland")
    if not far:
        g = s["ground"]
        for z in (g + 5.5, g + 18.5):
            along_edges(m, fp, 6.5, .9, .2, .04, z, z + 4.2, "window-dark", min_edge=5.0, margin=1.6)
    ax = SP_AXIS
    slab_y(m, [(ax - 9.0, 47.3), (ax + 9.0, 47.3), (ax, 51.8)], -72.0, 64.0, "lead")
    slab_x(m, [(-9.0, 47.25), (9.0, 47.25), (0, 51.75)], -38.0, 38.0, "lead")
    # The dome: drum, peristyle, Stone Gallery, attic, lead dome, Golden Gallery, lantern, ball and cross
    sides = 12 if far else 24
    drum = [(47.0, 23.6), (52.0, 23.6), (52.0, 21.2 if far else 19.6), (66.6, 21.2 if far else 19.6), (66.6, 22.6), (68.4, 22.6),
            (68.4, 21.4), (70.6, 21.4), (70.6, 17.9), (78.6, 17.9), (78.6, 18.3), (79.4, 18.3), (79.4, 17.6)]
    lathe(m, 0, 0, drum, "portland", sides)
    dome = [(79.3, 17.35), (83.5, 16.3), (87.0, 15.2), (90.6, 14.0), (93.4, 12.6), (95.6, 11.0), (97.4, 9.2), (98.8, 7.2), (99.9, 5.2),
            (100.5, 4.0)]
    lathe(m, 0, 0, dome[::2] + [dome[-1]] if far else dome, "lead", sides)
    lathe(m, 0, 0, [(100.3, 3.6), (109.6, 3.6), (109.6, 3.95), (110.4, 3.95), (110.4, 3.3), (113.5, 2.4), (115.8, 1.2), (117.0, .55)],
          "portland", 8 if far else 16)
    lathe(m, 0, 0, [(116.9, .5), (117.2, .85), (118.0, 1.05), (118.8, .85), (119.05, .3)], "gilt", 6 if far else 10)
    rod(m, (0, 0, 118.9), (0, 0, 126.0), .22, "gilt")
    rod(m, (0, -1.1, 124.4), (0, 1.1, 124.4), .2, "gilt")
    if not far:
        lathe(m, 0, 0, [(100.2, 4.5), (100.9, 4.5)], "portland", 16)                    # the Golden Gallery
        for i in range(32):                                                              # the peristyle
            a = math.tau * (i + .5) / 32
            lathe(m, 21.5 * math.cos(a), 21.5 * math.sin(a), [(51.9, .78), (66.7, .7)], "portland", 8)
    # The west towers: square, a columned belfry drum, a lead cupola and a gilt finial
    for sx in (-1, 1):
        x, y = ax + sx * 20.4, -78.3
        box(m, x - 4.7, x + 4.7, y - 4.7, y + 4.7, 44.0, 57.8, "portland")
        box(m, x - 5.1, x + 5.1, y - 5.1, y + 5.1, 57.6, 58.4, "portland-shade")
        lathe(m, x, y, [(58.3, 4.2), (66.8, 4.2), (66.8, 4.7), (67.6, 4.7), (67.6, 3.4), (71.6, 3.4), (71.6, 3.6), (72.0, 3.6)],
              "portland", 8 if far else 16)
        lathe(m, x, y, [(71.95, 3.05), (74.5, 2.6), (76.4, 1.3), (77.2, .5)], "lead", 8 if far else 16)
        lathe(m, x, y, [(77.1, .45), (78.2, .6), (79.4, .3), (80.4, .05)], "gilt", 6)
        if not far:
            for i in range(8):
                a = math.tau * (i + .5) / 8
                lathe(m, x + 4.35 * math.cos(a), y + 4.35 * math.sin(a), [(58.45, .38), (66.9, .34)], "portland", 6)
            for cx in (x - 4.4, x + 4.4):
                for cy in (y - 4.4, y + 4.4):
                    lathe(m, cx, cy, [(58.3, .5), (59.2, .5), (59.9, .2), (60.4, .05)], "portland", 6)
    # The west portico: twelve paired columns below, eight above, the pediment, the steps
    for i, (y0, z1) in enumerate(((-90.6, 17.6), (-89.4, 18.5), (-88.2, 19.5))):
        box(m, ax - 15.5 + .4 * i, ax + 15.5 - .4 * i, y0, -83.0 + .15 * i, base + .1 + .1 * i, z1, "portland-shade")
    box(m, ax - 13.2, ax + 13.2, -86.3, -82.5, 32.5, 34.6, "portland")
    box(m, ax - 9.3, ax + 9.3, -86.1, -82.5, 45.1, 47.0, "portland")
    slab_y(m, [(ax - 9.6, 46.95), (ax + 9.6, 46.95), (ax, 52.3)], -86.3, -80.0, "portland")
    if far:
        box(m, ax - 12.8, ax + 12.8, -85.4, -82.8, 19.4, 32.6, "portland-shade")
        box(m, ax - 8.9, ax + 8.9, -85.2, -82.8, 34.5, 45.2, "portland-shade")
    else:
        for c in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5):
            for dx in (-.9, .9):
                lathe(m, ax + c + dx, -85.4, [(19.4, .72), (32.6, .62)], "portland", 10)
        for c in (-6.3, -2.1, 2.1, 6.3):
            for dx in (-.85, .85):
                lathe(m, ax + c + dx, -85.2, [(34.5, .62), (45.2, .54)], "portland", 10)
    return m


# ---- The Royal Exchange (Historic England 1064713) ----------------------------------------------------------------------------
# The OSM outline to its cornice, the set-back attic and the glazed court roof (the DSM: 35, 41 and 45 m OD), the octastyle
# Corinthian portico on Bank junction with its pediment, the east tower and its lantern.

def royal_exchange(far):
    s = SURVEY["royal-exchange"]
    m = KitMesh()
    base = s["base"] - .4
    fp, cornice, attic = (ccw([tuple(p) for p in s[k]]) for k in ("footprint", "cornice", "attic"))
    prism(m, fp, base, 34.6, "portland")
    prism(m, cornice, 34.2, 35.3, "portland-shade")
    # The attic narrows behind the portico: the DSM keeps its 40.8 m only from x -11 to 10.5 west of y 33, so the pediment shows
    # against the sky from the junction
    prism(m, clip(attic, lambda p: 33.0 - p[1]), 35.2, 40.6, "portland")
    box(m, -11.2, 10.6, 32.0, 40.5, 35.15, 40.5, "portland")
    box(m, -7.5, 7.5, -20.5, 24.5, 40.5, 44.9, "tb-glass", sheen=True)
    if not far:
        g = s["ground"]
        for z in (g + 5.5, g + 12.0):
            along_edges(m, fp, 4.2, .7, .2, .04, z, z + 3.0, "window-dark", min_edge=4.0, margin=1.2)
    # The podium under the whole colonnade, eight steps down to the street in front (the DSM is the street's from 56.5 m out); OSM's
    # portico is its roof, open between the columns
    steps = [(43.4, base + .01), (56.8, base + .01)]
    for k in range(1, 9):   # 0.3 m risers and treads; the top one runs back to the building
        z = s["west_ground"] + .3 * k
        steps += [(56.8 - .3 * (k - 1), z), (56.8 - .3 * k if k < 8 else 43.4, z)]
    slab_x(m, steps, -14.2, 14.2, "portland-shade")
    box(m, -14.0, 14.0, 44.0, 54.4, 30.5, 32.8, "portland")
    slab_y(m, [(-14.2, 32.75), (14.2, 32.75), (0, 37.4)], 44.2, 54.5, "portland")
    slab_y(m, [(-10.84, 33.3), (10.84, 33.3), (0, 36.85)], 54.45, 54.56, "portland-shade")   # the tympanum, in shadow under its cornices
    if far:
        box(m, -12.9, 12.9, 52.6, 53.9, s["west_ground"] + 2.3, 30.6, "portland-shade")
    else:
        for i in range(8):
            for y in (53.3, 49.0) if i in (0, 7) else (53.3,):
                lathe(m, -12.25 + 3.5 * i, y, [(s["west_ground"] + 2.3, .8), (30.6, .68)], "portland", 10)
    box(m, -3.7, 3.7, -36.2, -28.8, 34.0, 50.5, "portland")
    box(m, -4.0, 4.0, -36.5, -28.5, 50.4, 51.0, "portland-shade")
    lathe(m, 0, -32.5, [(50.9, 2.9), (56.0, 2.9), (56.0, 3.2), (56.6, 3.2), (56.6, 2.4), (59.6, 1.2), (61.4, .35)], "portland",
          8 if far else 12)
    rod(m, (0, -32.5, 61.2), (0, -32.5, 65.0), .12, "gilt")
    return m


# ---- The Bank of England (Historic England 1079134) ---------------------------------------------------------------------------
# Soane's windowless screen wall round the whole block (OSM's outline, the DSM's 10.4 m), blind panels along it and the columns of
# the Tivoli Corner; Baker's superstructure set back behind it (the DSM 15 m in, 48.6 m OD).

def bank_of_england(far):
    s = SURVEY["bank-of-england"]
    m = KitMesh()
    floor = min(s["ground"]) - .6
    top = s["wall_top"]
    outline, cornice, core = (ccw([tuple(p) for p in s[k]]) for k in ("outline", "cornice", "core"))
    prism(m, outline, floor, top - .6, "portland")
    prism(m, cornice, top - 1.2, top, "portland-shade")
    prism(m, core, top - 1.0, s["core_top"] - 1.0, "portland")
    prism(m, scaled(core, 1.012), s["core_top"] - 1.6, s["core_top"] - .9, "portland-shade")
    prism(m, scaled(core, .985), s["core_top"] - .95, s["core_top"], "slate")
    if not far:
        g = sum(s["ground"]) / len(s["ground"])
        along_edges(m, outline, 6.0, 1.1, .2, .03, g + 3.2, g + 7.4, "portland-shade", min_edge=7.0, margin=2.0)
        for z in (top + 2.5, top + 7.5, top + 12.5, top + 17.5):
            if z + 3 < s["core_top"] - 2:
                along_edges(m, core, 3.6, .7, .2, .04, z, z + 2.8, "window-dark", min_edge=6.0, margin=1.5)
        # The Tivoli Corner: columns round the outline's rounded north-west corner
        arc = [p for p in outline if p[0] < -74 and p[1] > 43]
        cx, cy = sum(p[0] for p in arc) / len(arc), sum(p[1] for p in arc) / len(arc)
        for (x1, y1), (x2, y2) in zip(arc, arc[1:]):
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            d = math.hypot(mx - cx, my - cy) or 1
            lathe(m, mx + (mx - cx) / d * .35, my + (my - cy) / d * .35, [(floor + .2, .5), (top - 1.3, .44)], "portland", 8)
    return m


# ---- The Shard ----------------------------------------------------------------------------------------------------------------
# Eight glass planes leaning in to 310 m above the ground (OSM's height), on the DSM's axis, their tops splintering short of a point.

def the_shard(far):
    s = SURVEY["the-shard"]
    m = KitMesh()
    ax, ay = s["axis"]
    z0, z1 = s["ground"] - .6, s["ground"] + s["height"]
    r0, apex = 28.5, z1 + 8.0
    r = lambda z: r0 * (apex - z) / (apex - z0)
    foot = s["base"] - .5          # under the lowest ground round the plot: the DTM dips to -1.5 m OD under the south-west plates
    lathe(m, ax, ay, [(foot + .3, r(foot + .3) - .4), (z1 - 48, r(z1 - 48) - .4)], "shard-band", 8)
    tops = [z1 - 2, z1 - 14, z1 - 6, z1 - 20, z1, z1 - 10, z1 - 4, z1 - 16]
    for k in range(8):
        a0, a1 = math.tau * (k + .5) / 8, math.tau * (k + 1.5) / 8                 # the core's corners
        out = .25 if k % 2 else 1.0
        zt = tops[k]

        def corner(a, z, d):
            rr = r(z) + d
            return (ax + rr * math.cos(a), ay + rr * math.sin(a), z)
        outer = [corner(a0, foot, out), corner(a1, foot, out), corner(a1, zt, out), corner(a0, zt, out)]
        inner = [corner(a0, foot, out - .9), corner(a1, foot, out - .9), corner(a1, zt, out - .9), corner(a0, zt, out - .9)]
        solid(m, [outer, inner], "shard-glass", sheen=True)
    return m   # no far LOD (main): 124 triangles need none, the one mesh shows out to the skyline cull


LANDMARKS = [("tower-bridge", "tower-bridge", tower_bridge), ("tower-of-london", "tower-of-london", tower_of_london),
             ("st-pauls-cathedral", "st-pauls", st_pauls), ("royal-exchange", "royal-exchange", royal_exchange),
             ("bank-of-england", "bank-of-england", bank_of_england), ("the-shard", "the-shard", the_shard)]


def export(name, m, budget, bearing):
    lo = min(v[2] for v in m.verts)
    m.verts = [(x, y, z - lo) for x, y, z in m.verts]
    ob = m.finish(name, budget)
    ob.data.transform(Matrix.Translation((0, 0, lo)) @ Matrix.Rotation(-math.radians(bearing), 4, "Z"))
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / (name + ".glb")), use_selection=True, export_yup=True, export_animations=False)
    ob.select_set(False)
    print(f"{name:24} {len(ob.data.loop_triangles):6} triangles")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("City Glass", .3, .1)
    for name, value in PALETTE.items():
        COLORS[name] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name, key, make in LANDMARKS:
        if only and name not in only:
            continue
        for far, suffix, budget in ((False, "", BUDGET[0]), (True, "-lod1", BUDGET[1])):
            if far and name == "the-shard":
                continue
            export(name + suffix, make(far), budget, SURVEY[key]["bearing"])


if __name__ == "__main__":
    main()
