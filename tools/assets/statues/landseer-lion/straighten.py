"""Fix the a1 lion's pose: head back in line with its body (the concept looked at the camera), then the Landseer side profile.

    blender -b --factory-startup --python-exit-code 1 --python landseer-lion/straighten.py

Reads sources/lion.glb (the --shrink copy of raw/a1/lion-solid.SaveGLB.glb), stands it at 3.4 m in recipe axes (-Y front)
and twists everything above the chest about a vertical axis through the neck, with a smooth ramp up the mane. Then it
sets the head back over the chest and stretches the forelegs forward (the real paws reach ~1.5 m past the face; a1 had
0.2 m). Every step moves vertices along smooth ramps and keeps y' monotonic in y, so the mesh stays closed and cannot
fold through itself. Writes sources/lion-straight.glb, which recipe.json places like any generated part.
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
HEAD_BACK = 0.65          # m in +Y: a1 snout 0.6 m ahead of the chest; the real face sits over the chest
HEAD_Z = (1.2, 2.0)       # z: lower chest and legs stay, head and upper neck move fully
HEAD_Y = (0.4, -1.6)      # y: back stays, head moves fully; 2 m ramp keeps dy'/dy >= 0.5 (no fold, mane depth ~-20%)
LEG_FWD = 0.5             # m in -Y: forelegs ~0.5 m short of the 1878 profile
LEG_Z = (1.0, 0.7)        # z: chest above stays, forelegs below move fully
LEG_Y = (-1.85, -2.45)    # y: chest stays, paws move fully (a stretch, so no fold)


def ramp(v, none, full):
    """0 at `none`, 1 at `full`, smoothstep between (either direction)."""
    t = np.clip((v - none) / (full - none), 0, 1)
    return t * t * (3 - 2 * t)


bpy.ops.wm.read_factory_settings(use_empty=True)
me = facet.import_shape(HERE / "sources" / "lion.glb")
facet.place(me, {"height_m": 3.4})
co = facet.arrays(me)[0]
a = math.radians(TURN_DEG) * ramp(co[:, 2], *RAMP)
x, y = co[:, 0] - PIVOT[0], co[:, 1] - PIVOT[1]
co[:, 0] = PIVOT[0] + x * np.cos(a) - y * np.sin(a)
co[:, 1] = PIVOT[1] + x * np.sin(a) + y * np.cos(a)
y, z = co[:, 1].copy(), co[:, 2]
co[:, 1] += HEAD_BACK * ramp(z, *HEAD_Z) * ramp(y, *HEAD_Y) - LEG_FWD * ramp(z, *LEG_Z) * ramp(y, *LEG_Y)
me.vertices.foreach_set("co", co.ravel())
me.update()
ob = bpy.data.objects.new("lion-straight", me)
bpy.context.scene.collection.objects.link(ob)
print(facet.export(ob, HERE / "sources" / "lion-straight.glb", export_normals=False, export_texcoords=False,
                   export_materials="NONE"))
