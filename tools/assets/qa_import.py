"""Load one GLB, welded, into an empty headless Blender for qa_check.py (see README.md).

The glTF importer splits every corner by normal, so each face would be its own island and floating parts would pass unseen.
The GLB's path comes in QA_GLB, because qa_check.py parses every flag after `--` itself.
"""
import os

import bmesh
import bpy

for ob in list(bpy.data.objects):  # the factory scene's cube, camera and light are not part of the asset
    bpy.data.objects.remove(ob)
bpy.ops.import_scene.gltf(filepath=os.environ["QA_GLB"])
for ob in bpy.context.selected_objects:
    if ob.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(ob.data)
        bm.free()
