"""Road structures (street furniture 1.4): the vehicle restraint barriers and bridge parapets the game tiles along roads and bridges.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/road_structures.py
(or: python tools/assets/build_assets.py road_structures, which also QA's them and renders their review sheets)

Writes to game/assets/models/street/, each as <id>.glb and, where marked, <id>-lod1.glb (same bounds, fewer faces):
  rs-wbeam-2m (LOD1)            galvanised W-beam ("corrugated beam") on a spacer and a Z-section post at x 0
  rs-wbeam-2m-dent (LOD1)       the same with an old impact's shallow crumpled dent mid-unit
  rs-wbeam-end                  4 m ramped terminal: the beam buried at ground level at x 0, flared 0.25 m back, full height by x 3.4
  rs-step-barrier-2m (LOD1)     concrete step barrier for central reserves: 75 mm step, sloped faces, 0.17 m top, joint at x 0
  rs-step-barrier-end           2 m taper from full height at x 2 to 0.3 m at x 0
  rs-parapet-concrete-2m (LOD1) solid concrete bridge parapet, coping overhanging the back, chamfered top, panel joint at x 0
  rs-parapet-concrete-2m-old (LOD1)  the same older: a chipped coping and an exposed-aggregate patch
  rs-parapet-brick-2m (LOD1)    Victorian brick parapet: blue engineering brick plinth and top course, two-tone stock courses, stone coping
  rs-parapet-brick-pier (LOD1)  brick pilaster pier, 0.6 x 0.6 m, with a pyramid stone cap
  rs-parapet-steel-2m (LOD1)    steel vehicle parapet: concrete plinth upstand, three hollow-section rails, a post on a base plate at x 0

The frame (glTF/Godot +Y up; here Blender +Z up and Blender +Y = glTF -Z):
- Every model is one unit of a run along +X: x 0..L from its start, feet at y 0 (the ground or the deck top). Members along X end square
  at x 0 and x L with the same section, so unit k+1 goes at unit k's x L (X may be scaled 0.8-1.25, and each unit yawed and pitched).
  A post or joint sits at x 0 only.
- One-sided pieces (W-beams, parapets): the traffic face is the plane z 0 and the piece runs back into +z (Blender -y); the road is at -z.
  Weathering decals stand 1.5 mm proud of the face they sit on, so the traffic side reaches z -0.0015.
- The step barrier and its end are two-sided, centred on z 0.
- The ends (rs-wbeam-end, rs-step-barrier-end) tile onto their unit at x L; the game mirrors them (scale X -1) for a run's far end.

Paint and state slots (art bible 3, tools/assets/_variation.py): every face is paint slot 0 (fixed) except rs-parapet-steel-2m's rails,
post and base plate, slot 1 (authored white x occlusion, the game tints them). State slots, mask 0b110 = shown in states 1 and 2 (state 0
clean), 0b100 = state 2 only (heavier):
  W-beams     slot 0 grime / road spray low on the beam face; slot 1 rust round the bolt and on the post (state 2: a rust patch on the beam)
  step        slot 0 tyre scuffs and grime low on both faces; slot 1 a darker weathering band on the top
  concrete    slot 0 dark run-off streaks down the back face from the coping; slot 1 grime band (and state 2 moss) at the front face's foot
  brick, pier slot 0 soot blackening high on the brickwork; slot 1 moss at the foot and ivy on the back
  steel       slot 0 rust streaks (post, rails, plinth); slot 1 grime on the plinth
Original geometry (content/road-structures/SOURCES.md). One mesh, London Finish, flat shaded; vertex colour `Finish` (linear) = swatch x
contact occlusion (KitMesh.finish's 0.45 m), cavity 0.88 on undersides. Alpha 1.
"""
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402
import urban  # noqa: E402  (KitMesh, the kit's materials and its GLB check)

OUT = urban.ROOT / "game/assets/models/street"
STANDOFF = .0015   # a decal's lift off its face: over qa_check's 1 mm z-fight distance, under its 2 mm contact tolerance
CAVITY = .88
SOME, MORE = 0b110, 0b100   # state masks: shown in states 1 and 2; in state 2 only
SWATCHES = {   # sRGB albedo; London stock brick from the art bible's section 2, the rest warm greys after its advice
    "rs-galv": "9c9a92", "rs-rust": "8a4b2c", "rs-grime": "5d5650", "rs-scuff": "3b3836",
    "rs-concrete": "c9c0ae", "rs-concrete-old": "b9af9c", "rs-coping": "d3cab8", "rs-aggregate": "9b907f", "rs-joint": "5e574f",
    "rs-stain": "7a7267", "rs-moss": "5b6a33", "rs-ivy": "3e5726", "rs-soot": "6a5b4d",
    "rs-stock": "eabe5e", "rs-stock-2": "dcab54", "rs-blue": "4b4a56", "rs-blue-2": "403f4b", "rs-stone": "a99e8e",
    "rs-white": "ffffff",
}
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-in": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})


class Mesh(urban.KitMesh):
    """KitMesh that remembers each face's (paint slot, (state slot, mask) or None) for the Mask UV map."""

    def __init__(self):
        super().__init__()
        self.tags, self.tag = [], (0, None)

    def add(self, verts, faces, color, sheen=False):
        super().add(verts, faces, color, sheen)
        self.tags += [self.tag] * len(faces)


# ---- geometry helpers -------------------------------------------------------------------------------------------------------------

def split(verts, q):
    """A side quad, or its two triangles when the rings make it warped (each facet flat)."""
    a, b, c, d = (Vector(verts[i]) for i in q)
    n = (b - a).cross(c - a)
    return [tuple(q)] if abs(n.normalized().dot(d - a)) < 1e-6 else [(q[0], q[1], q[2]), (q[0], q[2], q[3])]


def sweep(m, rings, col):
    """A solid along +X through rings [(x, rows)], rows [(z, y_back, y_front)] bottom to top, the same count in every ring (the section
    may change between rings: the dent, the ramps, the chip). col(kind, i, band) names a swatch for each face: kind "hi" (the front,
    +y, side) or "lo" (the back) for the facet from row i to i + 1, "top", "bottom", or "cap" (the end faces, quads per row interval)."""
    if isinstance(col, str):
        col = (lambda c: lambda *_: c)(col)
    n = len(rings[0][1])
    kinds = [("hi", i) for i in range(n - 1)] + [("top", n - 1)] + [("lo", i) for i in reversed(range(n - 1))] + [("bottom", 0)]
    verts = []
    for x, rows in rings:
        assert len(rows) == n and all(lo < hi for _, lo, hi in rows) and all(a[0] < b[0] for a, b in zip(rows, rows[1:])), rows
        verts += [(x, hi, z) for z, lo, hi in rows] + [(x, lo, z) for z, lo, hi in reversed(rows)]
    ring, faces, colours = 2 * n, [], []
    for b in range(len(rings) - 1):
        for k in range(ring):
            q = [b * ring + k, b * ring + (k + 1) % ring, (b + 1) * ring + (k + 1) % ring, (b + 1) * ring + k]
            for f in split(verts, q):
                faces.append(f)
                colours.append(col(*kinds[k], b))
    last = (len(rings) - 1) * ring
    for i in range(n - 1):   # caps: front i, front i+1, back i+1, back i is anticlockwise seen from +x
        q = [i, i + 1, ring - 2 - i, ring - 1 - i]
        faces += [tuple(reversed(q)), tuple(last + j for j in q)]
        colours += [col("cap", i, 0), col("cap", i, len(rings) - 2)]
    m.add(verts, faces, colours)


def prism(m, plan, z0, z1, c):
    """A vertical prism of the (x, y) plan polygon, any winding."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(plan, plan[1:] + plan[:1]))
    plan = plan if area > 0 else plan[::-1]
    m.profile([[(x, y, z) for x, y in plan] for z in (z0, z1)], c)


def chamfered(z0, z1, y0, y1, c):
    """Rows of a box section from z0 to z1, y0 to y1, its four arrises chamfered by c (0: square)."""
    if not c:
        return [(z0, y0, y1), (z1, y0, y1)]
    return [(z0, y0 + c, y1 - c), (z0 + c, y0, y1), (z1 - c, y0, y1), (z1, y0 + c, y1 - c)]


def facet(rows, kind, i):
    """A straight sweep's facet: its start (y, z), unit direction, length and outward normal (y, z)."""
    z0, lo0, hi0 = rows[i]
    if kind == "top":
        a, b = (hi0, z0), (lo0, z0)
    else:
        z1, lo1, hi1 = rows[i + 1]
        a, b = ((hi0, z0), (hi1, z1)) if kind == "hi" else ((lo0, z0), (lo1, z1))
    ey, ez = b[0] - a[0], b[1] - a[1]
    length = math.hypot(ey, ez)
    n = (ez, -ey) if kind != "lo" else (-ez, ey)
    return a, (ey / length, ez / length), length, (0, n[0] / length, n[1] / length)


def on(rows, kind, i, x0, x1, v0=0.0, v1=None):
    """A rectangle on a facet from x0 to x1 and v0 to v1 metres along it (v1 None: to its end): (points, outward normal)."""
    a, d, length, n = facet(rows, kind, i)
    v1 = length if v1 is None else min(v1, length)
    return [(x, a[0] + d[0] * v, a[1] + d[1] * v) for x, v in ((x0, v0), (x1, v0), (x1, v1), (x0, v1))], n


def blob(rows, kind, i, cx, cv, rx, rv, rng, k=6):
    """An irregular k-gon on a facet round (cx, cv metres along it): (points, outward normal)."""
    a, d, length, n = facet(rows, kind, i)
    pts = []
    for j in range(k):
        t, s = math.tau * (j + rng.uniform(-.15, .15)) / k, rng.uniform(.8, 1.0)
        v = min(max(cv + rv * s * math.sin(t), 0.0), length)
        pts.append((cx + rx * s * math.cos(t), a[0] + d[0] * v, a[1] + d[1] * v))
    return pts, n


def wall_blob(y, cx, cz, rx, rz, rng, sign, k=6):
    """An irregular k-gon on the vertical plane y (facing sign: +1 the front, -1 the back) round (cx, cz)."""
    pts = []
    for j in range(k):
        t, s = math.tau * (j + rng.uniform(-.15, .15)) / k, rng.uniform(.8, 1.0)
        pts.append((cx + rx * s * math.cos(t), y, max(cz + rz * s * math.sin(t), 0.0)))
    return pts, (0, sign, 0)


def plane(axis, at, us, vs, hint):
    """A rectangle on the plane axis = at (0 x, 1 y): us along the other horizontal axis, vs along z."""
    pts = []
    for u, v in ((us[0], vs[0]), (us[1], vs[0]), (us[1], vs[1]), (us[0], vs[1])):
        pts.append((at, u, v) if axis == 0 else (u, at, v))
    return pts, hint


def decal(m, shape, colour, state=None, lift=1):
    """A flat weathering decal (an abstract quad or k-gon, no marks) lifted lift x STANDOFF off its face along the face's normal, on
    state (slot, mask), or always shown when state is None. Fixed paint."""
    pts, hint = shape
    p = [Vector(q) for q in pts]
    h = Vector(hint).normalized()
    newell = sum((p[j].cross(p[(j + 1) % len(p)]) for j in range(len(p))), Vector())
    if newell.dot(h) < 0:
        p.reverse()
    keep = m.tag
    m.tag = (0, state)
    m.add([tuple(q + h * STANDOFF * lift) for q in p], [tuple(range(len(p)))], colour)
    m.tag = keep


def cells(rng, n, x0, x1, w):
    """n starts for decals up to w long, one in each of n equal cells of [x0, x1], so random decals never overlap (z-fighting)."""
    step = (x1 - x0) / n
    assert step >= w, (step, w)
    return [x0 + k * step + rng.uniform(0, step - w) for k in range(n)]


def lerp(a, b, t):
    return tuple(u + (v - u) * t for u, v in zip(a, b))


# ---- W-beam ----------------------------------------------------------------------------------------------------------------------

# The beam's traffic face (z, depth behind the traffic plane), bottom lip to top lip: two ridges at the front, the valley 62 mm back.
W0 = [(.455, .08), (.48, .055), (.51, 0), (.56, 0), (.585, .062), (.635, .062), (.66, 0), (.71, 0), (.74, .055), (.765, .08)]
W1 = [(.455, .08), (.51, 0), (.56, 0), (.61, .062), (.66, 0), (.71, 0), (.765, .08)]
STEEL = .008   # the beam's thickness (back face = front + STEEL in depth)
FULL = (.455, 1.0, 0.0)   # ring parameters: bottom z, z scale, depth offset (flare)
Z_POST = [(-.06, .35), (.006, .35), (.006, .212), (.06, .212), (.06, .2), (-.006, .2), (-.006, .338), (-.06, .338)]   # (x, depth)


def beam_rows(prof, zb, s, doff, push=None):
    push = push or [0] * len(prof)
    return [(zb + (z - .455) * s, -(d + doff + p + STEEL), -(d + doff + p)) for (z, d), p in zip(prof, push)]


def beam_col(prof):
    def col(kind, i, band):
        if kind == "bottom" or (kind in ("hi", "lo") and prof[i + 1][1] < prof[i][1]):
            return "rs-galv-in"   # the lower lip faces down
        return "rs-galv"
    return col


def beam(m, prof, rings):
    """rings: [(x, (zb, s, doff), push per profile point)]."""
    sweep(m, [(x, beam_rows(prof, *p, push)) for x, p, push in rings], beam_col(prof))


def post(m, px, params, lod):
    """The post at px with its spacer and bolt, for a beam section of params (zb, s, doff) there; LOD1 one block for post and spacer."""
    zb, s, doff = params
    top, mid = zb + .31 * s, zb + .155 * s
    h = max(top - .025, .2)
    if lod:
        m.box(px, -(.066 + .35) / 2 - doff, 0, .12, .284, h, "rs-galv")
        return h
    prism(m, [(px + x, -(d + doff)) for x, d in Z_POST], 0, h, "rs-galv")
    sh = .11 * s
    m.box(px, -(.066 + .205) / 2 - doff, mid - sh, .11, .139, 2 * sh, "rs-galv-in")              # spacer, into valley and flange
    m.box(px, -(.05 + .066) / 2 - doff, mid - .014, .028, .016, .028, "rs-galv")                 # the bolt head on the valley
    return h


def post_rust(m, px, doff, h, rng):
    """Rust on the post (slot 1): down the web's +x face and the back flange."""
    decal(m, plane(0, px + .006, (-(.23 + doff), -(.32 + doff)), (.03, h * .6), (1, 0, 0)), "rs-rust", (1, SOME))
    decal(m, plane(1, -(.35 + doff), (px - .055, px - .01), (.02, h * rng.uniform(.4, .7)), (0, -1, 0)), "rs-rust", (1, SOME))


def wbeam(m, lod, dent=False):
    rng = random.Random(11 if dent else 7)
    prof = W1 if lod else W0
    flat = [0] * len(prof)
    if dent:   # an old impact: the upper ridge took most of it, the beam sagged a little
        weight = [.4, .6, .6, .7, 1, 1, .8] if lod else [.4, .5, .6, .6, .7, .8, 1, 1, .9, .8]
        xs, bumps = ([0, 1.0, 2.0], [0, .045, 0]) if lod else ([0, .6, .8, 1.0, 1.2, 1.4, 2.0], [0, 0, .03, .05, .035, 0, 0])
        rings = [(x, (.455 - .25 * b, 1.0, 0.0), [b * w for w in weight]) for x, b in zip(xs, bumps)]
    else:
        rings = [(0, FULL, flat), (2, FULL, flat)]
    beam(m, prof, rings)
    h = post(m, .1, FULL, lod)
    rows = beam_rows(prof, *FULL)
    ridge = 1 if lod else 2   # the lower ridge's flat face
    spans = [(0, 2)] if not dent else ([] if lod else [(0, .6), (1.4, 2)])
    for x0, x1 in spans:
        decal(m, on(rows, "hi", ridge, x0, x1, 0, .03), "rs-grime", (0, SOME))
        if not lod:
            decal(m, on(rows, "hi", ridge - 1, x0, x1), "rs-grime", (0, SOME))      # the lower lip under it
            decal(m, on(rows, "hi", ridge, x0, x1, .03, .045), "rs-grime", (0, MORE))
    if lod:
        decal(m, plane(0, .16, (-.12, -.3), (.05, .45), (1, 0, 0)), "rs-rust", (1, SOME))
        return
    decal(m, on(rows, "hi", 4, .055, .145, .004, .046), "rs-rust", (1, SOME))   # round the bolt on the valley
    post_rust(m, .1, 0, h, rng)
    decal(m, blob(rows, "hi", 6, rng.uniform(.15, .35) if dent else rng.uniform(.6, 1.6), .025, .12, .02, rng), "rs-rust", (1, MORE))


def wbeam_end(m, lod):
    """4 m: buried at ground level and flared back at x 0, full height and section from x 3.4 (tiles onto rs-wbeam-2m at x 4)."""
    rng = random.Random(5)
    flat = [0] * len(W0)
    stations = [(0, (0, .3, .25)), (1, (.14, .55, .10)), (2, (.29, .8, .02)), (2.8, (.41, .95, 0)), (3.4, FULL), (4, FULL)]
    beam(m, W0, [(x, p, flat) for x, p in stations])
    for px in (.1, 2.1):
        k = max(j for j, (x, _) in enumerate(stations) if x <= px)
        (xa, pa), (xb, pb) = stations[k], stations[k + 1]
        params = lerp(pa, pb, (px - xa) / (xb - xa))
        h = post(m, px, params, lod)
        post_rust(m, px, params[2], h, rng)
    rows = beam_rows(W0, *FULL)
    decal(m, on(rows, "hi", 2, 3.4, 4, 0, .03), "rs-grime", (0, SOME))
    decal(m, on(rows, "hi", 1, 3.4, 4), "rs-grime", (0, SOME))
    decal(m, on(rows, "hi", 2, 3.4, 4, .03, .045), "rs-grime", (0, MORE))


# ---- concrete step barrier ---------------------------------------------------------------------------------------------------------

STEP0 = [(0, -.3, .3), (.075, -.3, .3), (.09, -.285, .285), (.87, -.115, .115), (.9, -.085, .085)]
STEP1 = [(0, -.3, .3), (.075, -.3, .3), (.9, -.1, .1)]
STEP_END = [(0, -.3, .3), (.075, -.3, .3), (.09, -.285, .285), (.27, -.242, .242), (.3, -.212, .212)]


def step_col(joint):
    def col(kind, i, band):
        if joint and band == 0 and kind != "cap":
            return "rs-joint"
        return "rs-concrete-in" if kind == "bottom" else "rs-concrete"
    return col


def step_barrier(m, lod):
    rng = random.Random(3)
    rows = STEP1 if lod else STEP0
    sweep(m, [(0, rows), (2, rows)] if lod else [(0, rows), (.012, rows), (2, rows)], step_col(not lod))
    top = len(rows) - 1
    decal(m, on(rows, "top", top, 0, 2, .01, .16), "rs-grime", (1, SOME))   # weathering on the top
    if lod:
        for kind in ("hi", "lo"):
            decal(m, on(rows, kind, 0, 0, 2), "rs-grime", (0, SOME))
        return
    slope = 2   # the long sloped faces
    for kind in ("hi", "lo"):
        decal(m, on(rows, kind, 0, 0, 2, .005), "rs-grime", (0, SOME))   # spray on the step
        for j, x in enumerate(cells(rng, 3, .05, 1.95, .6)):
            decal(m, on(rows, kind, slope, x, x + rng.uniform(.25, .6), rng.uniform(.0, .04), rng.uniform(.06, .08)), "rs-scuff",
                  (0, SOME if j < 2 else MORE))


def step_end(m, lod):
    sweep(m, [(0, STEP_END), (2, STEP0)], step_col(False))
    for kind, sign in (("hi", 1), ("lo", -1)):
        decal(m, plane(1, sign * .3, (.05, 1.95), (.005, .07), (0, sign, 0)), "rs-grime", (0, SOME))
    a, b = STEP_END[-1], STEP0[-1]   # the top: a flat trapezoid from z .3 at x 0 to z .9 at x 2
    inset = .015
    pts = [(.03, a[1] + inset, a[0] + .009), (1.97, b[1] + inset, b[0] - .009), (1.97, b[2] - inset, b[0] - .009),
           (.03, a[2] - inset, a[0] + .009)]
    decal(m, (pts, (-.6, 0, 2)), "rs-grime", (1, SOME))


# ---- concrete parapet -------------------------------------------------------------------------------------------------------------

CONC = [(0, -.35, 0), (1.08, -.35, 0), (1.10, -.40, 0), (1.21, -.40, 0), (1.25, -.37, -.03)]
CHIPS = {1.0: [(1.17, -.40, 0), (1.245, -.37, -.08)], 1.25: [(1.15, -.40, 0), (1.24, -.37, -.11)]}   # rows 3 and 4 where chipped


def parapet_concrete(m, lod, old=False):
    rng = random.Random(17 if old else 13)
    body = "rs-concrete-old" if old else "rs-concrete"
    rows = CONC
    if old and not lod:
        xs = [0, .012, .9, 1.0, 1.25, 1.35, 2.0]
        chipped = {2, 3, 4}
    elif lod:
        xs, chipped = [0, 2.0], set()
    else:
        xs, chipped = [0, .012, 2.0], set()
    rings = [(x, rows[:3] + CHIPS[x] if x in CHIPS and not lod else rows) for x in xs]

    def col(kind, i, band):
        if band == 0 and len(xs) > 2 and kind != "cap":
            return "rs-joint"
        if band in chipped and kind in ("hi", "top") and i >= 2:
            return "rs-aggregate"
        if kind == "bottom" or (kind == "lo" and i == 1):
            return body + "-in"
        if kind == "hi" and i == 1:
            return "rs-joint"   # the coping's bed line
        return "rs-coping" if i >= 2 or kind == "top" else body
    sweep(m, rings, col)
    # slot 0: dark run-off streaks down the back from the coping's drip
    for j, x in enumerate(cells(rng, 2 if lod else 5, .1, 1.9, .2)):
        decal(m, on(rows, "lo", 0, x, x + rng.uniform(.06, .2), rng.uniform(.3, .8), 1.075), "rs-stain", (0, SOME if j < 3 else MORE))
    # slot 1: grime band at the foot of the front face, and moss on it in state 2
    decal(m, on(rows, "hi", 0, 0, 2, 0, .09), "rs-grime", (1, SOME))
    if lod:
        if old:
            decal(m, blob(rows, "hi", 0, 1.5, .5, .2, .12, rng), "rs-aggregate")
        return
    for x in cells(rng, 2, .1, 1.9, .24):
        decal(m, blob(rows, "hi", 0, x + .12, .15, .12, .05, rng), "rs-moss", (1, MORE))
    if old:   # the exposed patch: aggregate showing through spalled concrete, a rust stain at its bar
        decal(m, blob(rows, "hi", 0, 1.5, .5, .2, .12, rng, 7), "rs-aggregate")
        decal(m, blob(rows, "hi", 0, 1.48, .5, .05, .03, rng, 5), "rs-rust", lift=2)


# ---- brick parapet and pier -------------------------------------------------------------------------------------------------------

COURSE = .075


def course(i, top):
    """Blue engineering brick for the three plinth courses and the top course, two-tone London stock between."""
    blue = i < 3 or i == top
    return ("rs-blue" if i % 2 else "rs-blue-2") if blue else ("rs-stock" if i % 2 else "rs-stock-2")


def brick_rows(lod, back, top_z):
    zs = [0, 3 * COURSE, top_z - COURSE, top_z] if lod else [i * COURSE for i in range(round(top_z / COURSE) + 1)]
    return [(z, back, 0) for z in zs]


def brick_col(zs, lod, courses):
    def col(kind, i, band):
        if kind == "bottom":
            return "rs-blue-in"
        if kind == "top" or i >= courses:
            return "rs-stone-in" if kind == "lo" and i == courses else "rs-stone"
        if lod:
            return ("rs-blue", "rs-stock", "rs-blue")[i]
        return course(i, courses - 1)
    return col


def parapet_brick(m, lod):
    rng = random.Random(23)
    body = brick_rows(lod, -.45, 1.125)
    rows = body + [(1.135, -.50, 0), (1.20, -.50, 0), (1.30, -.27, -.23)]   # saddleback stone coping, overhanging the back
    courses = len(body) - 1
    sweep(m, [(0, rows), (2, rows)], brick_col(rows, lod, courses))
    front = (0, 1, 0)
    # slot 0: soot over the upper brickwork, its lower edge ragged; state 2 also on the coping
    soot = [(0, 0, 1.19), (2, 0, 1.19), (2, 0, 1.0), (1.6, 0, .95), (1.1, 0, 1.03), (.6, 0, .94), (0, 0, 1.0)]
    decal(m, (soot, front), "rs-soot", (0, SOME))
    if not lod:
        decal(m, plane(1, -.45, (0, 2), (.8, 1.12), (0, -1, 0)), "rs-soot", (0, MORE))
    # slot 1: moss at the front's foot, ivy on the back
    decal(m, wall_blob(-.45, rng.uniform(.6, 1.4), .45, .35, .3, rng, -1, 7), "rs-ivy", (1, SOME))
    if lod:
        return
    for j, x in enumerate(cells(rng, 3, .05, 1.95, .4)):
        decal(m, wall_blob(0, x + .2, .06 if j < 2 else .1, .12 if j < 2 else .2, .05 if j < 2 else .08, rng, 1), "rs-moss",
              (1, SOME if j < 2 else MORE))


def parapet_brick_pier(m, lod):
    rng = random.Random(29)
    rows = brick_rows(lod, -.57, 1.35)
    sweep(m, [(.03, rows), (.57, rows)], brick_col(rows, lod, len(rows) - 1))
    m.rectangular(.3, -.3, [(1.35, .6, .6), (1.42, .6, .6), (1.5, .3, .3)], "rs-stone")   # the cap, flush with the front
    decal(m, ([(.03, 0, 1.33), (.57, 0, 1.33), (.57, 0, 1.12), (.4, 0, 1.06), (.22, 0, 1.15), (.03, 0, 1.08)], (0, 1, 0)), "rs-soot",
          (0, SOME))
    decal(m, wall_blob(0, .3, .1, .15, .08, rng, 1), "rs-moss", (1, SOME))
    if not lod:
        decal(m, ([(.57, -.02, 1.33), (.57, -.55, 1.33), (.57, -.55, 1.15), (.57, -.3, 1.2), (.57, -.02, 1.1)], (1, 0, 0)), "rs-soot",
              (0, MORE))
        decal(m, plane(0, .03, (-.1, -.4), (.02, .2), (-1, 0, 0)), "rs-moss", (1, MORE))


# ---- steel parapet ----------------------------------------------------------------------------------------------------------------

RAILS = [(.40, .50), (.70, .80), (1.05, 1.15)]   # rectangular hollow sections, 100 x 80, fronts on the traffic plane
PLINTH0 = [(0, -.35, 0), (.13, -.35, 0), (.15, -.33, -.02)]
PLINTH1 = [(0, -.35, 0), (.15, -.35, 0)]


def parapet_steel(m, lod):
    rng = random.Random(31)
    plinth = PLINTH1 if lod else PLINTH0
    sweep(m, [(0, plinth), (2, plinth)], lambda kind, i, b: "rs-concrete-in" if kind == "bottom" else "rs-concrete")
    m.tag = (1, None)   # painted steel: white x occlusion, tinted in game
    rails = []
    for z0, z1 in RAILS:
        rows = chamfered(z0, z1, -.08, 0, 0 if lod else .008)
        rails.append(rows)
        sweep(m, [(0, rows), (2, rows)], lambda kind, i, b: "rs-white-in" if kind == "bottom" or (not lod and kind in ("hi", "lo") and i == 0) else "rs-white")
    m.box(.08, -.125, .145 if lod else .16, .1, .1, .975 if lod else .96, "rs-white")             # the post, behind the rails
    if not lod:
        m.box(.08, -.13, .145, .15, .2, .02, "rs-white")                                     # base plate on the plinth
    m.tag = (0, None)
    # slot 0: rust streaks
    decal(m, on(rails[2], "hi", 0 if lod else 1, 0, .2), "rs-rust", (0, SOME))
    decal(m, on(plinth, "hi", 0, .06, .1, .02, .13), "rs-rust", (0, SOME), lift=2)                # bled down the plinth under the post
    if not lod:
        decal(m, plane(0, .13, (-.09, -.16), (.2, .65), (1, 0, 0)), "rs-rust", (0, MORE))
        x = rng.uniform(.6, 1.6)
        decal(m, on(rails[1], "hi", 1, x, x + .15), "rs-rust", (0, MORE))
    # slot 1: grime on the plinth
    decal(m, on(plinth, "hi", 0, 0, 2, 0, .08), "rs-grime", (1, SOME))
    if not lod:
        decal(m, on(plinth, "top", len(plinth) - 1, .2, 1.8, .01, .12), "rs-grime", (1, MORE))


# ---- build ------------------------------------------------------------------------------------------------------------------------

KIT = [   # id, builder, LOD1, LOD0 budget
    ("rs-wbeam-2m", lambda m, lod: wbeam(m, lod), True, 400),
    ("rs-wbeam-2m-dent", lambda m, lod: wbeam(m, lod, dent=True), True, 400),
    ("rs-wbeam-end", wbeam_end, False, 450),
    ("rs-step-barrier-2m", step_barrier, True, 400),
    ("rs-step-barrier-end", step_end, False, 400),
    ("rs-parapet-concrete-2m", lambda m, lod: parapet_concrete(m, lod), True, 400),
    ("rs-parapet-concrete-2m-old", lambda m, lod: parapet_concrete(m, lod, old=True), True, 400),
    ("rs-parapet-brick-2m", parapet_brick, True, 400),
    ("rs-parapet-brick-pier", parapet_brick_pier, True, 400),
    ("rs-parapet-steel-2m", parapet_steel, True, 400),
]
LOD1_BUDGET = 120


def export(m, name, budget):
    ob = m.finish(name, budget)
    mesh = ob.data
    var.paint(mesh, 0)   # every face: the Mask map, fixed paint, always shown
    groups = defaultdict(list)
    for f, tag in enumerate(m.tags):
        groups[tag].append(f)
    for (paint, state), faces in groups.items():
        if paint:
            var.paint(mesh, paint, faces=faces)
        if state:
            var.state(mesh, *state, faces=faces)
    bpy.context.scene.collection.objects.link(ob)
    for other in bpy.context.scene.objects:
        other.select_set(other == ob)
    path = OUT / f"{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                              export_vertex_color="NAME", export_vertex_color_name="Finish")
    urban.inspect_glb(path, ob)
    return len(mesh.loop_triangles)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, build, lod1, budget in KIT:
        tris = []
        for lod in ((0, 1) if lod1 else (0,)):
            m = Mesh()
            build(m, lod)
            tris.append(export(m, name + ("-lod1" if lod else ""), LOD1_BUDGET if lod else budget))
        print(f"{name:28} LOD0 {tris[0]:4}" + (f"  LOD1 {tris[1]:4}" if lod1 else ""))
        assert len(tris) == 1 or tris[1] < tris[0], (name, tris)


if __name__ == "__main__":
    main()
