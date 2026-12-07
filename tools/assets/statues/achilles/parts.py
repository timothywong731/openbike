"""Procedural pieces for Achilles, replacing the a2 solid's lowered sword, urn-like armour heaps and short cloak
(recipe.json cuts those out with cut_boxes).

    blender -b --factory-startup --python-exit-code 1 --python achilles/parts.py

Closed meshes built in place, metres, the recipe's placed axes (-Y front, Z up; the rock base's top is about z 0.42):
- sources/sword.glb: a short broad blade rising from the right fist past the shoulder, leaning out and a little back, with
  a crossguard just above the fist and a pommel under it (the real statue holds it upright; the a2 blade pointed down).
- sources/armour.glb: one trophy stack behind the right leg - a cuirass with a flared skirt, a helmet dome and a crest on
  top - reaching mid-thigh, as on the real statue (a2 had two round heaps with necks that read as urns).
- sources/drape.glb: a broad, folded drape that carries the cloak from inside its lower edge down into the rock base beside
  the left leg (a2's cloak stopped about 1 m above the base).
"""
from math import cos, pi, radians, sin, tan
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent / "sources"
FIST = Vector((-.71, -.44, 2.55))           # centre of the right fist (a2 solid, placed)
OUT_DEG, BACK_DEG = 20, 8                    # blade lean: out to the figure's right (-X) and back (+Y)
BLADE, GUARD_AT = 1.4, .15                   # blade length above the guard; guard height above the fist centre
STACK = Vector((-.64, .24, 0))               # armour stack centre, behind and just outside the right leg


def ring_faces(bm, rings, apex=None):
    """Close a stack of equal-length vertex rings: bottom cap, side quads, then an apex fan or a top cap."""
    bm.faces.new(rings[0][::-1])
    n = len(rings[0])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    if apex is None:
        bm.faces.new(rings[-1])
    else:
        a = bm.verts.new(apex)
        for i in range(n):
            bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], a))


def box(bm, centre, u, v, w):
    """A box spanned by the full-length edge vectors u, v, w around centre."""
    m = Matrix.Identity(4)
    for i, col in enumerate((u, v, w)):
        for r in range(3):
            m[r][i] = col[r]
    m.translation = centre
    bmesh.ops.create_cube(bm, size=1, matrix=m)


def sword(bm):
    d = Vector((-tan(radians(OUT_DEG)), tan(radians(BACK_DEG)), 1)).normalized()
    w = Vector((0, 1, 0)).cross(d).normalized()  # across the flat of the blade, which faces the front
    t = d.cross(w)

    def ring(p, hw, ht=.025):
        return [bm.verts.new(p + w * x * hw + t * y * ht) for x, y in ((1, 0), (.5, 1), (-.5, 1), (-1, 0), (-.5, -1), (.5, -1))]

    guard = FIST + d * GUARD_AT
    ring_faces(bm, [ring(FIST - d * .08, .045), ring(guard, .06), ring(guard + d * BLADE * .6, .068)],
               apex=guard + d * BLADE)
    box(bm, guard, w * .34, d * .06, t * .08)
    knob = FIST - d * .15  # pommel under the fist: a small square bipyramid
    tips = [bm.verts.new(FIST - d * .07), bm.verts.new(FIST - d * .24)]
    mid = [bm.verts.new(knob + (w * cos(a) + t * sin(a)) * .055) for a in (2 * pi * k / 4 for k in range(4))]
    for i in range(4):
        bm.faces.new((mid[i], mid[(i + 1) % 4], tips[0]))
        bm.faces.new((mid[(i + 1) % 4], mid[i], tips[1]))


def armour(bm):
    """Cuirass (8-sided, wider than deep: flared skirt, waist, broad flat shoulders) with a crested helmet set askew on it,
    tipped out over the shoulder, so the stack reads as heaped armour rather than a turned vessel."""
    profile = ((.34, .40, .30), (.56, .44, .33), (1.0, .31, .24), (1.5, .37, .27), (1.7, .40, .28), (1.76, .26, .2))
    rings = [[bm.verts.new(STACK + Vector((rx * cos(a), ry * sin(a), z))) for a in (2 * pi * k / 8 + pi / 8 for k in range(8))]
             for z, rx, ry in profile]
    ring_faces(bm, rings)
    tip = Matrix.Translation(STACK + Vector((-.07, .02, 1.7))) @ Matrix.Rotation(radians(-24), 4, "Y")
    helm = [[bm.verts.new(tip @ Vector((r * cos(a), r * sin(a), z))) for a in (2 * pi * k / 8 for k in range(8))]
            for z, r in ((0, .27), (.2, .23))]
    ring_faces(bm, helm, apex=tip @ Vector((0, 0, .33)))
    box(bm, tip @ Vector((0, .03, .34)), tip.to_3x3() @ Vector((.07, 0, 0)), tip.to_3x3() @ Vector((0, .5, 0)),
        tip.to_3x3() @ Vector((0, 0, .2)))  # crest, front to back


def drape(bm):
    """A folded slab about 0.1 m thick, curved in plan: broad across the front behind the left leg, wrapping back at its
    outer edge into the plane of the cloak's hem (a sheet at x 1.9). Its section zig-zags (alternate points pushed out and
    in), so the facets read as hanging folds; three rings from inside the cloak (z 2.2) down into the rock, nearly plumb
    and as wide as the cloak."""
    def ring(z, a, m, b):
        a, m, b = (Vector((x, y, 0)) for x, y in (a, m, b))
        pts = [(1 - s) ** 2 * a + 2 * (1 - s) * s * m + s * s * b for s in (k / 5 for k in range(6))]
        front, back = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, 5)] - pts[max(i - 1, 0)]).normalized()
            n = Vector((-d.y, d.x, 0))
            fold = n * (.045 if i % 2 else -.045) * (0 < i < 5)
            front.append(p + fold - n * .05)
            back.append(p + fold + n * .05)
        return [bm.verts.new((v.x, v.y, z)) for v in front + back[::-1]]

    ring_faces(bm, [ring(.3, (1.22, .07), (1.64, .02), (1.72, -.45)),
                    ring(1.2, (1.3, .06), (1.78, .0), (1.84, -.5)),
                    ring(2.2, (1.44, .04), (1.88, -.04), (1.9, -.55))])


OUT.mkdir(exist_ok=True)
for name, build in (("sword", sword), ("armour", armour), ("drape", drape)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", use_selection=True,
                              export_materials="NONE", export_normals=False)
    print(f"{name}: {sum(len(p.vertices) - 2 for p in me.polygons)} tris")
