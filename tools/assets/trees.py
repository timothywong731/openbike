"""One tree style for every tree in the game: seven London species (TreeSizing and TreeSpecies in Core pick them by place).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/trees.py
Writes game/assets/models/urban/tree-<species>-<n>.glb (LOD0) and a far LOD per look, tree-<species>-0-lod1.glb (and the
blossoming cherry's tree-cherry-2-lod1.glb), which the species' variants share (game/assets/manifest/trees.json "far"), so the far
trees of a tile batch by species, not by variant; plus the editable content/urban/london-trees.blend. Each tree is one mesh with one material, unit height, origin at the trunk
base, Blender +Z up (glTF +Y). Vertex colour RGB is the finish; alpha is the sway weight: 0 below 2 m, rising to 1 at
the top, so foliage_sway bends the whole tree from the root and nothing slides off its branch. UV is the leaf mask: u = 1 on
leaf faces (0 on bark) and v a phase per leaf cluster, for the shader's translucency and leaf flutter.

The skeleton is smooth (no per-vertex or radius jitter): one trunk tube, scaffold limbs, and twigs that end inside
the leaf clusters. Its tubes are unioned into one closed mesh. The canopy is faceted low-poly clusters on a crown
envelope, two-tone: yellow-green where it faces the sky, deep green underneath and inside. The crown's habit is a
species parameter: "fork" (a few big limbs leave the trunk near one height: plane, chestnut, oak, cherry, beech) or "spire"
(limbs spiral up a leader: lime, Lombardy poplar). The ornamental cherry's third variant is in pink blossom. Node extras carry the
metric height and the skeleton, which tools/assets/tests/test_trees.py checks.
"""
import json
import math
import random
import struct
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/urban"
SOURCE = ROOT / "content/urban/london-trees.blend"
SWAY_FROM_M = 2.0
BUDGET = {0: 3500, 1: 1200}
UP = Vector((0, 0, 1))
SLIVER_M = 1e-3   # a bark triangle under 1 mm high, or with no edge over 5 mm, is a cut's sliver or speck
QA_EPS = 1e-3     # qa_check's z-fighting rule, in the unit-height GLB: parallel faces within this that overlap


def linear(hexcode):
    c = [int(hexcode[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


# Fractions are of the tree's height. fork: where the scaffold limbs leave the trunk; leader: where the trunk ends;
# centre/across/up: the crown envelope (an ellipsoid); low: how far down the envelope the clusters reach (-1 = bottom).
# fork_limbs: (z drop, elevation range, rise, reach, radius ratio) of a fork habit's limbs; spire_limbs: (share of the leader
# they spread over, elevation at the bottom and its rise to the top, rise, reach at the top and its extra at the bottom, radius
# ratio at the bottom and its fall to the top) of a spire habit's; lumpy: each cluster's extra spread in or out of the envelope.
SPECIES = {
    "london-plane": dict(height=18, habit="fork", fork=.30, leader=.74, centre=.63, across=.33, up=.28, low=-.42, limbs=(4, 5, 3),
                         clusters=34, radius=(1.55, 2.05), flat=.78, trunk=.56, flare=.86,
                         leaves=("2b5321", "3a6725", "56882b", "7dac32", "a5c83b", "c4da4a"),
                         bark=("4c3a2a", "5d4632", "6f5640", "866d4f")),
    "lime": dict(height=16, habit="spire", fork=.24, leader=.86, centre=.60, across=.245, up=.36, low=-.55, limbs=(7, 8, 6),
                 clusters=31, radius=(1.35, 1.75), flat=.84, trunk=.46, flare=.68,
                 leaves=("234a26", "31602d", "477a31", "669c37", "8ab942", "a5cb50"),
                 bark=("42342a", "4e3e31", "5a4838", "665241")),
    # A broad, dense dome reaching low; dark rich green, grey-brown bark.
    "horse-chestnut": dict(height=17, habit="fork", fork=.27, leader=.70, centre=.58, across=.37, up=.32, low=-.62, limbs=(5, 6, 6),
                           clusters=30, radius=(1.7, 2.2), flat=.82, trunk=.55, flare=.86, fork_limbs=(.05, (0, .35), 1.0, .64, .66),
                           leaves=("1d4119", "2a5522", "3b6a29", "558534", "7aa43d", "9fc046"),
                           bark=("4b4239", "574d43", "645a4d", "72675a")),
    # Low, wide-spreading limbs and a short leader; an uneven crown in deep olive green, grey fissured bark.
    "oak": dict(height=17, habit="fork", fork=.24, leader=.52, centre=.55, across=.42, up=.27, low=-.40, limbs=(6, 5, 7),
                clusters=30, radius=(1.6, 2.35), flat=.74, trunk=.64, flare=1.0, fork_limbs=(.04, (-.18, .3), .7, .72, .62),
                lumpy=.18, leaves=("25411a", "33561f", "456b25", "5e842c", "819f35", "a3ba40"),
                bark=("4a463f", "57524a", "655f55", "746d61")),
    # A tall narrow column: limbs climb steeply up the leader from low down; bright mid-green.
    "lombardy-poplar": dict(height=22, habit="spire", fork=.08, leader=.95, centre=.55, across=.095, up=.43, low=-.85,
                            limbs=(8, 9, 8), clusters=28, radius=(1.3, 1.6), flat=1.0, trunk=.42, flare=.6,
                            spire_limbs=(.6, -.4, 1.6, 2.2, .85, .1, .5, .2),
                            leaves=("2b5323", "39692a", "4e8031", "6b9a39", "8fb545", "afcb52"),
                            bark=("564b3f", "62564a", "6e6254", "7b6f60")),
    # A small vase: ascending limbs to a wide flat top; reddish bark. Variant 2 is in pink blossom.
    "cherry": dict(height=8, habit="fork", fork=.22, leader=.58, centre=.6, across=.42, up=.3, low=-.55, limbs=(5, 4, 5),
                   clusters=24, radius=(1.0, 1.35), flat=.80, trunk=.22, flare=.32, fork_limbs=(.04, (.15, .55), 1.3, .76, .7),
                   leaves=("2c5420", "3b6827", "4f7f2e", "6c9a36", "8fb541", "b0cb4c"),
                   blossom=("b4507a", "c8668f", "da82a5", "e79dba", "f2b9ce", "fad4e2"),
                   bark=("4a2c26", "58352d", "683f35", "78493e")),
    # A big dome sweeping low; deep purple-brown leaves (saturation held near .43: more reads scarlet under the golden-hour sun),
    # turning coppery brown where they face the sky; smooth grey bark.
    "copper-beech": dict(height=20, habit="fork", fork=.22, leader=.70, centre=.55, across=.37, up=.34, low=-.70, limbs=(6, 7, 5),
                         clusters=31, radius=(1.9, 2.4), flat=.84, trunk=.58, flare=.82, fork_limbs=(.05, (-.05, .4), .9, .66, .64),
                         leaves=("251620", "321c28", "40232f", "4e2b35", "5d343a", "6d3f40"),
                         bark=("6a6a66", "767570", "83817b", "908d86")),
    # 1.4: the silver birch of the heaths, commons and side streets: a light, narrow, open crown of small clusters on limbs climbing a
    # slender leader; fresh yellow-green leaves; white bark with dark fissured patches.
    "silver-birch": dict(height=15, habit="spire", fork=.2, leader=.9, centre=.62, across=.2, up=.36, low=-.6, limbs=(7, 8, 6),
                         clusters=30, radius=(1.05, 1.4), flat=.9, trunk=.3, flare=.44,
                         spire_limbs=(.75, -.3, 1.0, .9, .6, .15, .55, .2),
                         leaves=("2f5a22", "40712a", "588a31", "77a53a", "9bc045", "bdd657"),
                         bark=("3b3530", "cdc8bc", "dcd8ce", "e8e5dc")),
}
PLANE_LIMBS = (.05, (.05, .4), 1.0, .62, .68)          # the London plane's fork_limbs (and the default)
LIME_LIMBS = (.78, -.25, .95, .75, .55, .1, .55, .2)    # the lime's spire_limbs (and the default)


def curve(p0, d0, p3, d3, n, pull=.38):
    """A cubic Bezier from p0 leaving along d0 to p3 arriving along d3, n spans."""
    length = (p3 - p0).length
    p1, p2 = p0 + d0 * length * pull, p3 - d3 * length * pull
    return [p0 * (1-t)**3 + p1 * 3*t*(1-t)**2 + p2 * 3*t*t*(1-t) + p3 * t**3 for t in (i / n for i in range(n + 1))]


def spline(points, start, per_span=2):
    """A Hermite spline through points, leaving the first along start."""
    tangents = [start * (points[1] - points[0]).length]
    tangents += [(points[i+1] - points[i-1]) * .5 for i in range(1, len(points) - 1)]
    tangents.append(points[-1] - points[-2])
    out = [points[0]]
    for a, b, ma, mb in zip(points, points[1:], tangents, tangents[1:]):
        for k in range(1, per_span + 1):
            t = k / per_span
            out.append(a * (2*t**3 - 3*t*t + 1) + ma * (t**3 - 2*t*t + t) + b * (3*t*t - 2*t**3) + mb * (t**3 - t*t))
    return out


def taper(points, r0, r1, power=.85):
    """Radii falling smoothly with arc length from r0 to r1 (never rising: a thin start keeps its radius)."""
    run = [0.0]
    for a, b in zip(points, points[1:]):
        run.append(run[-1] + (b - a).length)
    r1 = min(r0, r1)
    return [r0 + (r1 - r0) * (s / run[-1]) ** power for s in run]


def tube(points, radii, sides):
    """A closed tube: parallel-transported rings, capped at both ends (the boolean union needs closed parts)."""
    n = len(points)
    tangents = [(points[min(i+1, n-1)] - points[max(i-1, 0)]).normalized() for i in range(n)]
    normal = tangents[0].orthogonal().normalized()
    verts = []
    for i, (p, t, r) in enumerate(zip(points, tangents, radii)):
        if i:
            normal = tangents[i-1].rotation_difference(t) @ normal
            normal = (normal - t * normal.dot(t)).normalized()
        side = t.cross(normal)
        verts += [p + (normal * math.cos(a) + side * math.sin(a)) * r for a in (k * math.tau / sides for k in range(sides))]
    faces = [tuple(reversed(range(sides)))]
    for i in range(n - 1):
        s = i * sides
        faces += [(s+k, s+(k+1) % sides, s+sides+(k+1) % sides, s+sides+k) for k in range(sides)]
    faces.append(tuple(range((n-1) * sides, n * sides)))
    return verts, faces


def clump(rng, count):
    """A closed, irregularly faceted ball: the hull of `count` evenly spread, jittered points on the unit sphere (2 * count - 4
    triangles, with no repeating star or geodesic pattern), so every leaf cluster has its own facets."""
    bm = bmesh.new()
    for i in range(count):
        z = max(-1, min(1, 1 - (i + .5 + rng.uniform(-.3, .3)) / count * 2))
        phi = i * 2.39996 + rng.uniform(-.35, .35)
        bm.verts.new((math.sqrt(1 - z * z) * math.cos(phi), math.sqrt(1 - z * z) * math.sin(phi), z))
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    verts, faces = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return _outward(verts, faces)


def _outward(verts, faces):
    out = []
    for f in faces:
        a, b, c = (verts[i] for i in f)
        out.append(f if (b - a).cross(c - a).dot(a + b + c) > 0 else tuple(reversed(f)))
    return verts, out


class Plan:
    """The tree in metres: skeleton branches (points, radii, sides, parent) and leaf clusters (centre, radius, yaw)."""

    def __init__(self, species, variant):
        s = self.s = SPECIES[species]
        self.variant = variant
        rng = random.Random(f"{species}/{variant}")
        H = s["height"]
        self.branches, self.clusters = [], []
        az0 = variant * 2.1 + .4
        lean = Vector((math.cos(az0 + 2), math.sin(az0 + 2), 0)) * H * (.012 + .008 * variant)
        self.centre = centre = Vector((lean.x * 1.4, lean.y * 1.4, s["centre"] * H))
        rx, ry, rz = s["across"] * H * (1 + .05 * (variant - 1)), s["across"] * H * (1 - .04 * (variant - 1)), s["up"] * H

        def envelope(az, elev, k=1.0):
            return centre + Vector((math.cos(az) * math.cos(elev) * rx, math.sin(az) * math.cos(elev) * ry, math.sin(elev) * rz)) * k

        # Trunk and leader: one tube from the ground to the leader tip, flaring at the root.
        fork, top = s["fork"] * H, s["leader"] * H
        r = s["trunk"]
        stem = [Vector((0, 0, 0)), Vector((0, 0, .32)), Vector((0, 0, 1.0))]
        stem += curve(stem[-1], UP, Vector((lean.x, lean.y, fork)), (UP + lean.normalized() * .15).normalized(), 3)[1:]
        stem += curve(stem[-1], (stem[-1] - stem[-2]).normalized(), Vector((lean.x * 1.5, lean.y * 1.5, top)), UP, 4)[1:]
        radii = [s["flare"], r * 1.1, r] + taper(stem[2:], r, .085)[1:]
        self.add(stem, radii, 8)

        def on_trunk(z):
            for (a, ra), (b, rb) in zip(zip(stem, radii), zip(stem[1:], radii[1:])):
                if a.z <= z <= b.z:
                    t = (z - a.z) / (b.z - a.z)
                    return a.lerp(b, t), ra + (rb - ra) * t
            return stem[-1], radii[-1]

        # Scaffold limbs: a fork habit's few big limbs leave near one height; a spire habit's smaller ones spiral up its leader.
        count = s["limbs"][variant % 3]
        scaffolds = [len(self.branches) - 1]
        drop, elevs, frise, freach, frr = s.get("fork_limbs", PLANE_LIMBS)
        span, e0, e1, srise, r0, r1, rr0, rr1 = s.get("spire_limbs", LIME_LIMBS)
        for i in range(count):
            if s["habit"] == "fork":
                az = az0 + i * math.tau / count + rng.uniform(-.3, .3)
                z = fork - rng.uniform(0, drop) * H
                elev = rng.uniform(*elevs)
                rise, reach, rr = frise, freach, frr
            else:
                az = az0 + i * 2.39996
                f = i / (count - 1)
                z = fork + f * (top - fork) * span
                elev = e0 + e1 * f
                rise, reach, rr = srise, r0 + r1 * (1 - f), rr0 - rr1 * f
            root, rt = on_trunk(z)
            out = Vector((math.cos(az), math.sin(az), 0))
            tip = envelope(az, elev, reach)
            d0 = (out * .75 + UP * rise).normalized()
            d3 = ((tip - root).normalized() + out * .35).normalized()
            pts = curve(root, d0, tip, d3, 5)
            self.add(pts, taper(pts, rt * rr, .07), 6, parent=0)
            scaffolds.append(len(self.branches) - 1)

        # Leaf clusters: spread evenly (a Fibonacci spiral) over the envelope above `low`, set a little inside it.
        n = s["clusters"]
        for i in range(n):
            z = 1 - (i + .5) / n * (1 - s["low"])
            phi = az0 + i * 2.39996 + rng.uniform(-.12, .12)
            elev = math.asin(max(-1, min(1, z + rng.uniform(-.04, .04))))
            radius = rng.uniform(*s["radius"])
            k = rng.uniform(.78, .92)
            yaw = rng.uniform(0, math.tau)
            if "lumpy" in s:   # an uneven crown: some clusters stand proud of the envelope, some sit back in it
                k *= 1 + rng.uniform(-s["lumpy"], s["lumpy"])
            at = envelope(phi, elev, k)
            axis, ra = on_trunk(at.z)
            out = Vector((at.x - axis.x, at.y - axis.y, 0))
            if at.z < top and out.length < ra + radius * .6:   # a narrow crown's low cluster: kept off the trunk, so its twig ends in the open
                at = Vector((axis.x, axis.y, at.z)) + (out.normalized() if out.length > 1e-6 else Vector((math.cos(phi), math.sin(phi), 0))) * (ra + radius * .6)
            self.clusters.append([at, radius, yaw])

        # Branches: each scaffold carries chains of up to three clusters. A twig ends in every cluster (each holds a branch tip) and
        # the next twig forks from its middle, outward to the next cluster.
        mine = {k: [] for k in scaffolds}
        for c in self.clusters:
            k = min(scaffolds, key=lambda k: (self.branches[k][0][-1] - c[0]).length)
            mine[k].append(c)
        for k, group in mine.items():
            points, rads = self.branches[k][0], self.branches[k][1]
            tip, back = points[-1], (points[-1] - points[-2]).normalized()
            ref = back.orthogonal().normalized()
            def around(c):
                d = c[0] - tip
                d = d - back * d.dot(back)
                return math.atan2(back.cross(ref).dot(d), ref.dot(d))
            group.sort(key=around)
            chains = max(1, math.ceil(len(group) / 3))
            for j in range(chains):
                chain = sorted(group[j::chains], key=lambda c: (c[0] - tip).length)
                at = -(2 + j) if k else -(3 + j)   # chains leave their limb at different points: no overlapping tubes
                parent, start, rs, heading = k, points[at], rads[at], back
                for c in chain:
                    pts = spline([start, c[0]], (heading + (c[0] - start).normalized()).normalized())
                    radii = taper(pts, min(.085, rs * .8), .028)
                    self.add(pts, radii, 3, parent=parent)   # 3 cm twigs: three sides read round
                    parent, start, rs, heading = len(self.branches) - 1, pts[1], radii[1], (pts[2] - pts[0]).normalized()

    def add(self, points, radii, sides, parent=None):
        self.branches.append((points, radii, sides, parent))


def bark_mesh(plan, lod):
    """The branch tubes as (verts, triangles): unioned into one closed mesh near (LOD0); simply together far (LOD1), where the
    union's cuts would double the triangles and no junction can be seen."""
    tubes = []
    for i, (points, radii, sides, _) in enumerate(plan.branches):
        if lod:
            sides = {8: 6, 6: 4}.get(sides, 3)
            keep = sorted({0, len(points) - 1, *range(0, len(points), 2)})
            points, radii = [points[j] for j in keep], [radii[j] for j in keep]
        verts, faces = tube(points, radii, sides)
        if i == 0:
            verts[:sides] = [Vector((v.x, v.y, 0)) for v in verts[:sides]]   # the trunk stands flat on the ground
        tubes.append((verts, faces))
    if lod:
        verts, tris = [], []
        for v, f in tubes:
            tris += [(len(verts) + p[0], len(verts) + p[k], len(verts) + p[k + 1]) for p in f for k in range(1, len(p) - 1)]
            verts += v
        return verts, tris
    scene = bpy.context.scene
    parts = bpy.data.collections.new("tree-parts")
    scene.collection.children.link(parts)
    objects = []
    for i, (verts, faces) in enumerate(tubes):
        mesh = bpy.data.meshes.new(f"part-{i}")
        mesh.from_pydata([tuple(v) for v in verts], [], faces)
        mesh.validate()
        ob = bpy.data.objects.new(mesh.name, mesh)
        (scene.collection if i == 0 else parts).objects.link(ob)
        objects.append(ob)
    union = objects[0].modifiers.new("union", "BOOLEAN")
    union.operation, union.operand_type, union.collection, union.solver = "UNION", "COLLECTION", parts, "MANIFOLD"
    evaluated = objects[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = bpy.data.meshes.new_from_object(evaluated)
    bm = bmesh.new()
    bm.from_mesh(result)
    # The union's near-tangent cuts leave coincident vertices and zero-area slivers (blender-asset-qa flags both): weld the
    # vertices within 0.1 mm and dissolve the slivers within 1 mm, which no eye can see go.
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-3)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    # Near-tangent branch ends can leave millimetre slivers: back-to-back face pairs that enclose nothing. Drop both.
    twins = {}
    for f in faces:
        twins[frozenset(f)] = twins.get(frozenset(f), 0) + 1
    faces = [f for f in faces if twins[frozenset(f)] == 1]
    for ob in objects:
        mesh = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(mesh)
    bpy.data.meshes.remove(result)
    bpy.data.collections.remove(parts)
    return verts, faces


def collapse(part, f):
    """The part (verts, triangles) with triangle f collapsed along its shortest edge into one end: the faces that lose their area go,
    and so does the vertex."""
    verts, faces = part
    a, b, c = faces[f]
    i, j = min(((a, b), (b, c), (c, a)), key=lambda e: (verts[e[0]] - verts[e[1]]).length)
    faces = [t for t in (tuple(j if k == i else k for k in t) for t in faces) if len(set(t)) == 3]
    return [v for k, v in enumerate(verts) if k != i], [tuple(k - (k > i) for k in t) for t in faces]


def speck(a, b, c):
    """Is the triangle a cut's sliver (under SLIVER_M high) or speck (no edge over 5 SLIVER_M)? Neither can be seen; its normal is noise."""
    return height_of(a, b, c) < SLIVER_M or max((b - a).length, (c - b).length, (a - c).length) < 5 * SLIVER_M


def height_of(a, b, c):
    """A triangle's least height: twice its area over its longest edge."""
    return (b - a).cross(c - a).length / max((b - a).length, (c - b).length, (a - c).length, 1e-12)


def zfighting(verts, tris, eps=QA_EPS):
    """The triangle pairs qa_check may call z-fighting (blender-asset-qa): parallel within 2.5 degrees and within eps, one of the
    first's sample points over the second, each with whether they share a vertex here. qa_check skips a pair that shares a vertex in the
    GLB, where faces share one only if their normal, colour and leaf mask agree too: a pair that shares none here is z-fighting for
    sure, one that shares one may be."""
    bvh = BVHTree.FromPolygons(verts, tris, epsilon=0.0)
    normals = [(verts[b] - verts[a]).cross(verts[c] - verts[a]).normalized() for a, b, c in tris]
    pairs = set()
    for i, (a, b, c) in enumerate(tris):
        n = normals[i]
        if n.length < .5:
            continue
        pa, pb, pc = verts[a], verts[b], verts[c]
        centre = (pa + pb + pc) / 3
        for p in (centre, centre.lerp(pa, .6), centre.lerp(pb, .6), centre.lerp(pc, .6)):
            for _, _, j, _ in bvh.find_nearest_range(p, eps):
                if j is None or j == i or n.dot(normals[j]) < .999:
                    continue
                q = p - normals[j] * normals[j].dot(p - verts[tris[j][0]])
                corners = [verts[k] for k in tris[j]]
                if all((v - u).cross(q - u).dot(normals[j]) >= -1e-9 for u, v in zip(corners, corners[1:] + corners[:1])):
                    pairs.add((min(i, j), max(i, j), bool(set(tris[i]) & set(tris[j]))))
    return pairs


def leaf_mesh(plan, lod):
    """Leaf clusters: 56-facet clumps near, 20-facet far, each its own shape, a little flattened, mild facet variety."""
    rng = random.Random(len(plan.clusters) * 2 + lod)
    verts, faces, owner = [], [], []
    for i, (centre, radius, yaw) in enumerate(plan.clusters):
        shape_verts, shape_faces = clump(rng, 30 if lod == 0 else 12)
        turn = Matrix.Rotation(yaw, 3, "Z")
        grow = 1.0 if lod == 0 else 1.08   # the far clump's fewer facets sit inside the sphere: grow it to the same outline
        base = len(verts)
        for v in shape_verts:
            p = turn @ v * (1 + rng.uniform(-.08, .08))
            verts.append(centre + Vector((p.x, p.y, p.z * plan.s["flat"])) * radius * grow)
        faces += [tuple(base + k for k in f) for f in shape_faces]
        owner += [i] * len(shape_faces)
    return verts, faces, owner


def finish(plan, bark, leaves):
    """Per-face colours: mottled bark, and leaves lit by how much they face the sky and sit high and outside the crown."""
    s = plan.s
    bark_cols = [linear(c) for c in s["bark"]]
    leaf_cols = [linear(c) for c in (s["blossom"] if plan.variant == 2 and "blossom" in s else s["leaves"])]
    lo = min(v.z for v in leaves[0])
    hi = max(v.z for v in leaves[0])
    tint = random.Random(7)
    cluster_tint = [tint.uniform(-.09, .09) for _ in plan.clusters]
    colours = []
    verts, faces = bark
    for f in faces:
        a, b, c = (verts[i] for i in f)
        mid, normal = (a + b + c) / 3, (b - a).cross(c - a).normalized()
        patch = noise.noise(mid * 1.3) * .5 + .5 + normal.z * .12
        col = bark_cols[max(0, min(3, int(patch * 4)))]
        contact = .78 + .22 * min(1, mid.z / .6)
        colours.append(tuple(x * contact for x in col))
    verts, faces, owner = leaves
    for f, i in zip(faces, owner):
        a, b, c = (verts[k] for k in f)
        mid, normal = (a + b + c) / 3, (b - a).cross(c - a).normalized()
        outward = normal.dot((mid - plan.centre).normalized())
        height = (mid.z - lo) / (hi - lo)
        t = .42 * normal.z + .38 * height + .22 * outward + cluster_tint[i] + tint.uniform(-.13, .13) + .12   # speckle
        colours.append(leaf_cols[max(0, min(5, int((t + .28) / 1.25 * 6)))])
    return colours


def far_variant(species, variant):
    """The variant whose far LOD this one shares: its own if it is in blossom, else variant 0's. From 320 m the variants' few per cent
    of crown and lean cannot be told apart, and the cross-fade hides the change."""
    return variant if variant == 2 and "blossom" in SPECIES[species] else 0


def build(species, variant, lod, material, scale=None):
    plan = Plan(species, variant)
    bark = bark_mesh(plan, lod)
    name = f"tree-{species}-{variant}" + ("-lod1" if lod else "")
    # The tree as qa_check sees the GLB (unit height, float32) must have no z-fighting pair. Two causes, both by chance: a bark sliver
    # or speck (a cut along a tube's edge leaves a long thin or a tiny triangle, its normal noise) lying parallel to a neighbour:
    # collapse it along its shortest edge, which moves a corner a centimetre or two; and a leaf clump's facet lying along a limb:
    # turn the clump about its centre (its place, size and branch tip stay; its height too, so the tree's scale does not change).
    for _ in range(12):
        leaves = leaf_mesh(plan, lod)
        verts = bark[0] + leaves[0]
        faces = bark[1] + [tuple(k + len(bark[0]) for k in f) for f in leaves[1]]
        height = scale or max(v.z for v in verts)
        nb = len(bark[1])
        sliver = lambda f: f < nb and speck(*(bark[0][k] for k in bark[1][f]))   # noqa: E731
        pairs = [(i, j) for i, j, shared in zfighting([v / height for v in verts], faces) if not shared or sliver(i) or sliver(j)]
        if not pairs:
            break
        slivers = {f for pair in pairs for f in pair if sliver(f)}
        clumps = {leaves[2][f - nb] for pair in pairs for f in pair if f >= nb}
        assert slivers or clumps, f"{name}: {len(pairs)} bark faces z-fight"
        for f in sorted(slivers, reverse=True)[:1]:   # one at a time: a collapse renumbers the faces
            bark = collapse(bark, f)
        for i in clumps:
            plan.clusters[i][2] += .5
    else:
        raise AssertionError(f"{name}: still z-fights")
    colours = finish(plan, bark, leaves)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v / height) for v in verts], [], faces)
    assert not mesh.validate(), name
    mesh.update()
    mesh.materials.append(material)
    sway = np.array([min(1, max(0, (v.z - SWAY_FROM_M) / (height - SWAY_FROM_M))) ** 1.6 for v in verts])
    loops = np.zeros(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", loops)
    rgba = np.zeros((len(mesh.loops), 4))
    for poly, colour in zip(mesh.polygons, colours):
        rgba[poly.loop_start:poly.loop_start + poly.loop_total, :3] = colour
    rgba[:, 3] = sway[loops]
    attribute = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    attribute.data.foreach_set("color", rgba.ravel())
    # The leaf mask: u = 1 on leaf faces, v = the cluster's phase (golden-ratio steps, so neighbours differ); bark is (0, 0).
    uv = np.zeros((len(mesh.loops), 2))
    for poly in mesh.polygons[len(bark[1]):]:
        cluster = leaves[2][poly.index - len(bark[1])]
        uv[poly.loop_start:poly.loop_start + poly.loop_total] = (1.0, (cluster * .618034) % 1.0)
    mesh.uv_layers.new(name="Leaf").data.foreach_set("uv", uv.ravel())
    ob = bpy.data.objects.new(name, mesh)
    ob["nominal_height_m"] = round(height, 3)
    ob["skeleton"] = json.dumps([{"parent": p, "radii": [round(r / height, 5) for r in radii],
                                  "points": [[round(c / height, 5) for c in pt] for pt in points]}
                                 for points, radii, _, p in plan.branches])
    return ob, height


def make_material():
    material = bpy.data.materials.new("Tree Finish")
    nodes = material.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = .9
    attribute = nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = "Finish"
    material.node_tree.links.new(attribute.outputs["Color"], shader.inputs["Base Color"])
    return material


def inspect(path, budget):
    data = path.read_bytes()
    magic, version, length, json_length, chunk = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, length, chunk) == (b"glTF", 2, len(data), b"JSON"), path.name
    gltf = json.loads(data[20:20 + json_length])
    mesh, = gltf["meshes"]
    primitive, = mesh["primitives"]
    colour = gltf["accessors"][primitive["attributes"]["COLOR_0"]]
    assert colour["type"] == "VEC4", (path.name, colour)
    position = gltf["accessors"][primitive["attributes"]["POSITION"]]
    tris = gltf["accessors"][primitive["indices"]]["count"] // 3
    assert abs(position["min"][1]) < 1e-5 and position["max"][1] <= 1.02, (path.name, position)
    assert tris <= budget, (path.name, tris, budget)
    print(f"{path.stem:28} {tris:5} triangles  {len(data) // 1024:4} KiB", flush=True)
    return tris


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.preferences.filepaths.save_version = 0
    material = make_material()
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    for row, species in enumerate(SPECIES):
        collection = bpy.data.collections.new(species)
        bpy.context.scene.collection.children.link(collection)
        for variant in range(3):
            height = None
            for lod in (0, 1) if far_variant(species, variant) == variant else (0,):
                ob, height = build(species, variant, lod, material, height)
                collection.objects.link(ob)
                for other in bpy.context.scene.objects:
                    other.select_set(other == ob)
                path = OUT / f"{ob.name}.glb"
                bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_extras=True,
                                          export_animations=False, export_vertex_color="NAME",
                                          export_vertex_color_name="Finish")   # NAME keeps the alpha (sway)
                stats[ob.name] = inspect(path, BUDGET[lod])
                ob.select_set(False)
                ob.location = (variant * 16 + lod * 60, -row * 22, 0)
                ob.scale = (height,) * 3   # the .blend shows them full size; the exports are unit height
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE), compress=True)
    print("TREES " + json.dumps(stats), flush=True)


if __name__ == "__main__":
    main()
