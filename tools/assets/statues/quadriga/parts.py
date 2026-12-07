"""Procedural two-wheeled war chariot for the Wellington Arch quadriga: all three generation attempts gave a four-wheeled cart.

    blender -b --factory-startup --python-exit-code 1 --python quadriga/parts.py

Writes two sources:
- sources/war-chariot.glb: closed meshes built in place, metres, the recipe's axes (-Y front, Z up; the base slab's top is
  z 0.25). One axle with two spoked wheels, a tall D-plan body whose front rises to about the horses' withers, sitting right
  behind their rumps, heaped at the back with trophies: a cannon barrel, two raked standards with draped flags and a cloth
  hung over the open rear. Peace stands on its deck and the a3 boy drives from its front (see recipe.json).
- sources/horse-rearing.glb: the a1 horse (sources/horse.glb) with its concept plinth cut off while it is still level, then
  reared REAR_UP_DEG steeper, so the heads come up and back over the hind legs (facet.py's rotate_deg would tilt the
  plinth with it, and its cut_below_m then leaves a wedge).
"""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import facet  # noqa: E402  (tools/assets/statues/facet.py: import_shape, cut_below, decimate_to, export)

OUT = HERE / "sources"
PLINTH, REAR_UP_DEG, HORSE_TRIS = .046, 15, 12000  # concept plinth (fraction of the horse's height); extra rear; source size
FLOOR = .25                                   # top of the recipe's base slab
FRONT, REAR, HALF_W, NOSE = 1.05, 3.45, 1.15, .8  # body plan: front tip y, open rear y, half width, depth of the front curve
BOTTOM, TOP_FRONT, TOP_REAR = 1.0, 3.75, 3.0     # body underside; deck height at the front tip and at the rear
AXLE_Y, WHEEL_R, WHEEL_X, SPOKES = 2.45, 1.4, 1.42, 8

bm = bmesh.new()


def top(y):
    """Deck height: highest at the front (the dash, about the horses' withers), falling to the open rear."""
    return TOP_FRONT + (y - FRONT) / (REAR - FRONT) * (TOP_REAR - TOP_FRONT)


def rod(a, b, r1, r2=None, segs=8):
    """A closed (tapered) cylinder from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    m = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r1 if r2 is None else r2,
                          depth=d.length, matrix=m)


def slab(p, q, w, t):
    """A thin box from p to q (8% overlap at each joint), w wide along vector w, t thick: one panel of a drape."""
    p, q, w = Vector(p), Vector(q), Vector(w)
    d = q - p
    m = Matrix.Identity(4)
    for i, col in enumerate((d * 1.08, w, d.cross(w).normalized() * t)):
        for r in range(3):
            m[r][i] = col[r]
    m.translation = (p + q) / 2
    bmesh.ops.create_cube(bm, size=1, matrix=m)


def drape(points, w, t=.07):
    for p, q in zip(points, points[1:]):
        slab(p, q, w, t)


def body():
    """D-plan prism, straight sides and open (flat) rear, its sloped deck planar so the top n-gon stays flat.

    Every rim and corner gets a RIM-wide strip (side bands, corner columns, a deck border), so facet.py's convexity
    colouring sees flat vertices on the big panels (patina body colour, verdigris on the deck) and keeps its light worn
    colour for the strips; a plain box has only corner vertices and would come out all worn highlight."""
    RIM = .12
    plan = [(HALF_W, REAR), (HALF_W - RIM, REAR), (-HALF_W + RIM, REAR), (-HALF_W, REAR), (-HALF_W, REAR - RIM)]
    plan += [(HALF_W * cos(a), FRONT + NOSE + NOSE * sin(a)) for a in (pi + pi * k / 10 for k in range(11))]
    plan += [(HALF_W, REAR - RIM)]
    rings = [[bm.verts.new((x, y, z(y))) for x, y in plan]
             for z in (lambda y: BOTTOM, lambda y: BOTTOM + RIM, lambda y: top(y) - RIM, top)]
    cy = (FRONT + REAR) / 2  # the deck border: the plan scaled RIM in towards its middle, on the sloped deck plane
    inset = [bm.verts.new((x - RIM * x / HALF_W, y2, top(y2)))
             for x, y in plan for y2 in [y - RIM * (y - cy) / ((REAR - FRONT) / 2)]]
    bm.faces.new(rings[0][::-1])
    bm.faces.new(inset)
    for lo, hi in zip(rings, rings[1:] + [inset]):
        for i in range(len(plan)):
            j = (i + 1) % len(plan)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    # a raised lip round the front curve: the chariot's rim, so the dash reads above the horses' backs
    for k in range(6):
        a0, a1 = pi + pi * k / 6, pi + pi * (k + 1) / 6
        p0 = Vector((HALF_W * cos(a0), FRONT + NOSE + NOSE * sin(a0), 0))
        p1 = Vector((HALF_W * cos(a1), FRONT + NOSE + NOSE * sin(a1), 0))
        p0.z, p1.z = top(p0.y) + .12, top(p1.y) + .12
        slab(p0, p1, (0, 0, .34), .16)


def wheel(x):
    """Rim (square section), hub and spokes on the axle at AXLE_Y; the rim stands on the base slab."""
    cz, r_out, r_in, hw, segs = FLOOR - .03 + WHEEL_R, WHEEL_R, WHEEL_R - .14, .09, 18
    rings = []
    for k in range(segs):
        a = 2 * pi * k / segs
        rings.append([bm.verts.new((x + dx, AXLE_Y + r * cos(a), cz + r * sin(a)))
                      for r, dx in ((r_out, -hw), (r_out, hw), (r_in, hw), (r_in, -hw))])
    for k in range(segs):
        A, B = rings[k], rings[(k + 1) % segs]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((A[i], A[j], B[j], B[i]))
    rod((x - .2, AXLE_Y, cz), (x + .2, AXLE_Y, cz), .22)
    for k in range(SPOKES):
        a = 2 * pi * (k + .5) / SPOKES
        rod((x, AXLE_Y + .15 * cos(a), cz + .15 * sin(a)), (x, AXLE_Y + (r_in + .04) * cos(a), cz + (r_in + .04) * sin(a)),
            .055, segs=4)
    return cz


def trophies():
    # a cannon barrel across the back, breech out over the left wheel, muzzle swell and cascabel knob
    a, b = Vector((-1.4, REAR - .25, top(REAR - .25) + .18)), Vector((1.0, REAR - .65, top(REAR - .65) + .32))
    rod(a, b, .21, .15)
    d = (b - a).normalized()
    rod(b - d * .25, b + d * .02, .19)
    rod(a - d * .22, a + d * .02, .1, .14, segs=6)
    # two captured standards raked back from the rear corners, each flag draped down over the corner
    for side, rise, lean in ((-1, 2.0, .45), (1, 1.75, .4)):
        foot = Vector((side * .8, REAR - .15, top(REAR - .15) - .3))
        tip = Vector((side * (.8 + lean), REAR + .85, TOP_REAR + rise))
        rod(foot, tip, .07, .06, segs=6)
        pole = (tip - foot).normalized()
        rod(tip - pole * .1, tip + pole * .35, .12, .02, segs=6)  # spear-head finial, sunk into the pole (no coplanar caps)
        hang = tip - pole * .55
        out = Vector((side * .5, .55, 0))
        drape([hang, hang + out * .6 + Vector((0, 0, -.5)), hang + out * .85 + Vector((0, 0, -1.2)),
               hang + out * .75 + Vector((0, -.2, -1.7))], pole * .8)
    # a cloth hung over the open rear of the body
    drape([(0, REAR - .45, top(REAR - .45) + .12), (0, REAR + .06, TOP_REAR + .02), (0, REAR + .2, TOP_REAR - .7),
           (0, REAR + .12, BOTTOM + .25)], (1.0, 0, 0), .08)


def rearing_horse():
    me = facet.import_shape(OUT / "horse.glb")
    z = facet.arrays(me)[0][:, 2]
    facet.cut_below(me, z.min() + PLINTH * (z.max() - z.min()))
    me.transform(Matrix.Rotation(radians(-REAR_UP_DEG), 4, "X"))  # head (-Y, top) up and back
    ob = bpy.data.objects.new("horse-rearing", facet.decimate_to(me, HORSE_TRIS))
    bpy.context.scene.collection.objects.link(ob)
    print("horse-rearing:", facet.export(ob, OUT / "horse-rearing.glb", export_normals=False, export_texcoords=False,
                                          export_materials="NONE"))
    bpy.data.objects.remove(ob)


bpy.ops.wm.read_factory_settings(use_empty=True)
rearing_horse()
body()
cz = wheel(-WHEEL_X)
wheel(WHEEL_X)
rod((-WHEEL_X - .1, AXLE_Y, cz), (WHEEL_X + .1, AXLE_Y, cz), .09)  # ends inside the hubs: no coplanar caps
trophies()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

me = bpy.data.meshes.new("war-chariot")
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new("war-chariot", me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
OUT.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT / "war-chariot.glb"), export_format="GLB", use_selection=True,
                          export_materials="NONE", export_normals=False)
print("war-chariot:", sum(len(p.vertices) - 2 for p in me.polygons), "tris")
