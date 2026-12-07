"""The Mall's garden walls: one 4 m module UrbanDressing repeats along OSM ways 868706040 (wall=brick, height 2.5 m) and 868706035
(2.12 m, the module scaled), the Lancaster House and Clarence House grounds' boundary to the Mall.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_walls.py

References (content/urban/SOURCES.md): the OSM ways; Historic England list entry 1236547 (Lancaster House boundary wall, c. 1833:
stock brick with Portland stone coping). Art bible palette: London stock brick #eabe5e, laid in panels of three weathered shades, a
darker footing; Portland stone #ebddc4 for the saddleback coping and its drip.
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import urban

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/urban"
LENGTH, THICK, HEIGHT = 4.0, .44, 2.5
SWATCHES = {"stock": "eabe5e", "stock-weathered": "e0b55d", "stock-pale": "edc46c", "stock-footing": "b98f4d",
            "portland": "ebddc4"}
for key, hexcode in SWATCHES.items():
    urban.COLORS[key] = tuple(urban.linear(int(hexcode[i:i + 2], 16) / 255) for i in (0, 2, 4))


def wall(mesh):
    coping = HEIGHT - .14
    mesh.box(0, 0, 0, LENGTH, THICK, .34, "stock-footing", bevel=.01)
    # The face in three uneven patches of weathering, a shade apart (at five even panels and twice the spread, the first game
    # capture read as a striped hoarding), standing 4 mm proud of the core so their joins break the module's repeat
    mesh.box(0, 0, .34, LENGTH, THICK - .008, coping - .34, "stock")
    x = -LENGTH / 2
    for width, shade in ((1.5, "stock-weathered"), (1.1, "stock"), (1.4, "stock-pale")):
        mesh.box(x + width / 2, 0, .36, width - .02, THICK, coping - .38, shade)
        x += width
    # The saddleback coping, its drip 5 cm proud each side
    mesh.rectangular(0, 0, [(coping, LENGTH, THICK + .1), (coping + .09, LENGTH, THICK + .1), (HEIGHT, LENGTH, .06)], "portland")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    urban.MATERIALS[False] = urban.make_material("London Brick", .9, 0)
    geometry = urban.KitMesh()
    wall(geometry)
    ob = geometry.finish("mall-garden-wall", 400)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    path = OUT / "mall-garden-wall.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                              export_vertex_color="NAME", export_vertex_color_name="Finish")
    bounds = urban.inspect_glb(path, ob)
    assert abs(bounds[1][1] - HEIGHT) < .005 and abs(bounds[1][0] - LENGTH / 2) < .005, bounds


if __name__ == "__main__":
    main()
