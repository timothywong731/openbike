"""Nelson: split the a3 TRELLIS source into the admiral and his rope coil, so the recipe can size and place them apart.

    blender -b --factory-startup --python-exit-code 1 --python tools/assets/statues/nelson/parts.py

TRELLIS made the coil a separate island, 1.9 m tall and 1.5 m behind him. On the real statue it is about 1.4 m tall and
stands right against the back of his right leg. This writes sources/figure.glb (the admiral and his sword) and
sources/rope.glb (the coil) in the source's own unit axes; recipe.json scales and places each one.
"""
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

BASE_R, BASE_H, BASE_AT = 1.28, 0.15, (0.10, 0.25)  # metres, recipe axes (-Y front): the feet, coil and sword tip fit inside
HERE = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(HERE / "sources/nelson.glb"))
src = next(o for o in bpy.data.objects if o.type == "MESH")
bm = bmesh.new()
bm.from_mesh(src.data)
bm.transform(src.matrix_world)
bm.faces.ensure_lookup_table()

islands, seen = [], set()
for f in bm.faces:
    if f.index in seen:
        continue
    stack, island = [f], []
    seen.add(f.index)
    while stack:
        g = stack.pop()
        island.append(g.index)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen:
                    seen.add(h.index)
                    stack.append(h)
    islands.append(island)
# ponytail: the tallest island is the admiral, the next biggest the coil; any crumbs are dropped
islands.sort(key=lambda i: max(v.co.z for fi in i for v in bm.faces[fi].verts), reverse=True)
figure = islands[0]
rope = max(islands[1:], key=len)

for name, keep in (("figure", figure), ("rope", rope)):
    part = bm.copy()
    part.faces.ensure_lookup_table()
    keep = set(keep)
    bmesh.ops.delete(part, geom=[f for f in part.faces if f.index not in keep], context="FACES")
    me = bpy.data.meshes.new(name)
    part.to_mesh(me)
    part.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.data.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=str(HERE / f"sources/{name}.glb"), export_format="GLB", use_selection=True,
                              export_materials="NONE", export_normals=False)
    print(name, len(me.polygons), "faces")

# The statue's own low round base, built in place (metres, recipe axes), a 12-sided disc like the game drum it stands on.
# The real drum top is about 2.3 m across in photographs (the game's is 2.24 m); the generated stance and sword are a
# little wider than Baily's, so the disc is 2.56 m: its lip stands about 0.16 m proud of the drum, a moulding from below.
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
disc = bmesh.new()
bmesh.ops.create_cone(disc, cap_ends=True, segments=12, radius1=BASE_R, radius2=BASE_R, depth=BASE_H,
                      matrix=Matrix.Translation((*BASE_AT, BASE_H / 2)))
me = bpy.data.meshes.new("base")
disc.to_mesh(me)
ob = bpy.data.objects.new("base", me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(HERE / "sources/base.glb"), export_format="GLB", use_selection=True,
                          export_materials="NONE", export_normals=False)
print("base", len(me.polygons), "faces")
