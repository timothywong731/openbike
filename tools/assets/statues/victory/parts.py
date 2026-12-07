"""Victory's globe: a closed icosphere in place (metres, recipe axes, base at z=0), written to sources/globe.glb.

    blender -b --factory-startup --python-exit-code 1 --python victory/parts.py
"""
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

R = 0.45  # globe 0.9 m across, scaled from photos against the 4.1 m figure (no published size)
OUT = Path(__file__).resolve().parent / "sources"
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R, matrix=Matrix.Translation((0, 0, R)))  # 320 tris (bmesh counts the bare icosahedron as 1), ~0.16 m facets
me = bpy.data.meshes.new("globe")
bm.to_mesh(me)
ob = bpy.data.objects.new("globe", me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
OUT.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT / "globe.glb"), export_format="GLB", use_selection=True,
                          export_materials="NONE", export_normals=False)
