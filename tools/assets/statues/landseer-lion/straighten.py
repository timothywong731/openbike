"""Turn the a1 lion's head back in line with its body (the concept looked at the camera; the real lions look straight ahead).

    blender -b --factory-startup --python-exit-code 1 --python landseer-lion/straighten.py

Reads sources/lion.glb (the --shrink copy of raw/a1/lion-solid.SaveGLB.glb), stands it at 3.4 m in recipe axes (-Y front)
and twists everything above the chest about a vertical axis through the neck, with a smooth ramp up the mane, so the
mesh stays closed. Writes sources/lion-straight.glb, which recipe.json places like any generated part.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import facet  # noqa: E402

TURN_DEG = -25            # measured: nose ~0.45 m to the lion's left of the neck line, 1.3 m ahead of the pivot; -19 left it 0.15 m off
PIVOT = (-0.17, -1.3)     # neck axis (x, y) at 3.4 m tall, from slices of the placed mesh
RAMP = (1.5, 2.4)         # z: untouched below (back, legs), fully turned above (head)

bpy.ops.wm.read_factory_settings(use_empty=True)
me = facet.import_shape(HERE / "sources" / "lion.glb")
facet.place(me, {"height_m": 3.4})
co = facet.arrays(me)[0]
t = np.clip((co[:, 2] - RAMP[0]) / (RAMP[1] - RAMP[0]), 0, 1)
a = math.radians(TURN_DEG) * t * t * (3 - 2 * t)          # smoothstep
x, y = co[:, 0] - PIVOT[0], co[:, 1] - PIVOT[1]
co[:, 0] = PIVOT[0] + x * np.cos(a) - y * np.sin(a)
co[:, 1] = PIVOT[1] + x * np.sin(a) + y * np.cos(a)
me.vertices.foreach_set("co", co.ravel())
me.update()
ob = bpy.data.objects.new("lion-straight", me)
bpy.context.scene.collection.objects.link(ob)
print(facet.export(ob, HERE / "sources" / "lion-straight.glb", export_normals=False, export_texcoords=False,
                   export_materials="NONE"))
