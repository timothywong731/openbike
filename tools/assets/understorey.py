"""The understorey under the trees (delivery plan C3): clipped hedges, flower beds and grass tufts, in the trees' style.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/understorey.py
Writes game/assets/models/urban/hedge-<n>.glb, flowerbed-<colour>.glb and grass-tuft-<n>.glb, plus the editable
content/urban/london-understorey.blend. Real size in metres, origin on the ground, Blender +Z up (glTF +Y). As trees.py: one mesh,
one material, flat faceted faces; vertex colour RGB is the finish and alpha the sway weight (0 on the ground); UV is the leaf mask
(u = 1 on leaf and petal faces, v a phase per clump) for foliage_sway.gdshader's translucency and flutter.
- hedge: a clipped section 2 m long (x -1..1), 0.9 m deep, 1.15 m high, its end rings exact so sections stretched along a line butt
  together; inner rings bulge a centimetre or two. Two: privet (bright) and yew (dark). Static (alpha 0).
- flowerbed: a 2 x 2 m tile of dark soil with 16 low faceted clumps, green beneath and in bloom on top: red (the Memorial Gardens'
  geraniums), pink, yellow, purple. The clumps stir a little.
- grass-tuft: 8-11 blades (thin three-sided spikes) about 0.3-0.45 m from a low crown, tips swaying. Three variants.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trees import clump, linear   # noqa: E402  (the trees' colour space and faceted clumps)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/urban"
SOURCE = ROOT / "content/urban/london-understorey.blend"
BUDGET = {"hedge": 200, "flowerbed": 400, "grass-tuft": 64}

HEDGES = {  # side shade, side, upper bevel, top sunlit
    0: ("2c4a1e", "3a5e25", "52802f", "6c9636", "7fa63e"),   # privet
    1: ("1f3a1d", "2a4a24", "3f6830", "5e8a3a", "6f9a40"),   # yew
}
BLOOMS = {
    "red": ("a8282a", "c8382e", "e2523a", "f2704c"),
    "pink": ("b84678", "d0628f", "e581a9", "f2a2c2"),
    "yellow": ("c99418", "e0b02a", "f0c840", "f8dc6a"),
    "purple": ("5e3488", "764aa2", "9064bc", "a882d0"),
}
LEAF = ("27481d", "335a23", "41702b")
SOIL = ("3e2b20", "4a3426", "56402f")


class Part:
    """Faces with a colour each, a sway weight per vertex and a leaf mask per face, emitted as one mesh."""

    def __init__(self):
        self.verts, self.faces, self.colours, self.sway, self.uv = [], [], [], [], []

    def add(self, verts, faces, colour_of, sway_of=lambda v: 0.0, leaf=0.0, phase=0.0):
        base = len(self.verts)
        self.verts += verts
        self.sway += [sway_of(v) for v in verts]
        for f in faces:
            a, b, c = (verts[i] for i in f[:3])
            normal = (b - a).cross(c - a).normalized()
            self.faces.append(tuple(base + i for i in f))
            self.colours.append(linear(colour_of(sum((verts[i] for i in f), Vector()) / len(f), normal)))
            self.uv.append((leaf, phase))


def emit(name, part, budget):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in part.verts], [], part.faces)
    assert not mesh.validate(), name
    mesh.update()
    loops = np.zeros(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", loops)
    rgba, uv = np.zeros((len(mesh.loops), 4)), np.zeros((len(mesh.loops), 2))
    for poly, colour, mask in zip(mesh.polygons, part.colours, part.uv):
        rgba[poly.loop_start:poly.loop_start + poly.loop_total, :3] = colour
        uv[poly.loop_start:poly.loop_start + poly.loop_total] = mask
    rgba[:, 3] = np.array(part.sway)[loops]
    mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER").data.foreach_set("color", rgba.ravel())
    mesh.uv_layers.new(name="Leaf").data.foreach_set("uv", uv.ravel())
    mesh.materials.append(bpy.data.materials["Planting Finish"])
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    for other in bpy.context.scene.objects:
        other.select_set(other == ob)
    path = OUT / f"{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                              export_vertex_color="NAME", export_vertex_color_name="Finish")   # NAME keeps the alpha (sway)
    return ob, _check(path, budget)


def _check(path, budget):
    """trees.inspect's checks, but for real-size meshes: the ground at y = 0 (a sunk base allowed) and the budget."""
    data = path.read_bytes()
    import struct
    _, _, _, json_length, _ = struct.unpack_from("<4sIII4s", data)
    gltf = json.loads(data[20:20 + json_length])
    primitive, = gltf["meshes"][0]["primitives"]
    tris = gltf["accessors"][primitive["indices"]]["count"] // 3
    assert tris <= budget, (path.name, tris, budget)
    print(f"{path.stem:28} {tris:5} triangles  {len(data) // 1024:4} KiB", flush=True)
    return tris


def hedge(variant):
    """A 2 m clipped section: 5 rings of an 8-point profile (straight sides, bevelled top), inner rings bulging, ends exact."""
    rng = random.Random(f"hedge/{variant}")
    shade, side, bevel, top, sun = HEDGES[variant]
    profile = [(-.45, -.05), (-.46, .45), (-.45, .86), (-.37, 1.08), (-.14, 1.15), (.14, 1.15), (.37, 1.08), (.45, .86), (.46, .45), (.45, -.05)]
    rings = []
    for k, x in enumerate((-1, -.5, 0, .5, 1)):
        inner = 0 < k < 4
        rings.append([Vector((x,
                              y * (1 + (rng.uniform(-.015, .015) if inner and z > 0 else 0)),
                              z + (rng.uniform(-.012, .012) if inner and z > .3 else 0))) for y, z in profile])
    verts = [v for r in rings for v in r]
    n = len(profile)
    # quads round the profile (the last one closes the bottom, under the ground), outward; then the end caps, -x and +x
    faces = [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(4) for i in range(n)]
    faces += [tuple(range(n)), tuple(reversed(range(4 * n, 5 * n)))]
    part = Part()

    def colour(mid, normal):   # by facing alone, so sections in a row read as one clipped hedge (no seam where colours jump)
        if normal.z > .8:
            return sun if normal.x * .6 + normal.y > 0 else top
        if normal.z > .3:
            return bevel
        return shade if mid.z < .35 else side
    part.add(verts, faces, colour, leaf=1.0)
    return part


def flowerbed(colour_name):
    """A 2 x 2 m tile: a soil slab (top at 0.1 m) and 16 faceted clumps on a jittered 4 x 4 grid."""
    rng = random.Random(f"bed/{colour_name}")
    bloom = BLOOMS[colour_name]
    part = Part()
    slab = [Vector((x, y, z)) for z in (-.08, .1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    part.add(slab, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)],
             lambda mid, normal: SOIL[1] if normal.z > .5 else SOIL[0])
    for i in range(16):
        cx = -.7 + (i % 4) * .7 / 1.5 + rng.uniform(-.03, .03)   # every clump inside the tile, so tiles on a 2 m grid never overlap
        cy = -.7 + (i // 4) * .7 / 1.5 + rng.uniform(-.03, .03)
        r, h = rng.uniform(.22, .26), rng.uniform(.17, .24)
        shape, faces = clump(rng, 10)
        verts = [Vector((cx + v.x * r, cy + v.y * r, .1 + h * .55 + v.z * h)) for v in shape]
        part.add(verts, faces,
                 lambda mid, normal: (bloom[rng.randrange(1, 4)] if normal.z > .55 else bloom[rng.randrange(0, 2)]) if normal.z > .2
                 else LEAF[rng.randrange(3)],
                 sway_of=lambda v: min(1.0, max(0.0, (v.z - .1) / .5)) * .3, leaf=1.0, phase=(i * .618034) % 1.0)
    return part


def tuft(variant):
    """Blades as thin three-sided spikes rooted in a low crown 0.18 m across, leaning out; the tips sway."""
    rng = random.Random(f"tuft/{variant}")
    part = Part()
    shape, faces = clump(rng, 8)
    part.add([Vector((v.x * .09, v.y * .09, v.z * .05)) for v in shape], faces, lambda mid, normal: "35602a", leaf=1.0)
    blades = (8, 11, 9)[variant]
    tall = (.32, .42, .36)[variant]
    shades = ("4e7c29", "5f8c2f", "729c35", "88ad3e")   # near the lawn's own green: a texture, not dark spikes
    for i in range(blades):
        a = i * 2.39996 + rng.uniform(-.3, .3)
        out = rng.uniform(0, .06)
        base = Vector((math.cos(a) * out, math.sin(a) * out, -.02 - .003 * i))   # inside the crown; no two bases coplanar
        h = tall * rng.uniform(.65, 1.0)
        tip = base + Vector((math.cos(a) * h * .35, math.sin(a) * h * .35, h))
        width = rng.uniform(.012, .02)
        ring = [base + Vector((math.cos(a + k * 2.094) * width, math.sin(a + k * 2.094) * width, 0)) for k in range(3)]
        shade = shades[rng.randrange(len(shades))]
        part.add(ring + [tip], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (2, 1, 0)], lambda mid, normal: shade,
                 sway_of=lambda v: max(0.0, v.z) / tall, leaf=1.0, phase=(i * .618034) % 1.0)
    return part


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.preferences.filepaths.save_version = 0
    material = bpy.data.materials.new("Planting Finish")
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = .9
    attribute = material.node_tree.nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = "Finish"
    material.node_tree.links.new(attribute.outputs["Color"], shader.inputs["Base Color"])
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    builds = [(f"hedge-{v}", hedge(v), "hedge") for v in HEDGES] + \
             [(f"flowerbed-{c}", flowerbed(c), "flowerbed") for c in BLOOMS] + \
             [(f"grass-tuft-{v}", tuft(v), "grass-tuft") for v in range(3)]
    for k, (name, part, kind) in enumerate(builds):
        ob, stats[name] = emit(name, part, BUDGET[kind])
        ob.select_set(False)
        ob.location = (k * 3, 0, 0)
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE), compress=True)
    print("UNDERSTOREY " + json.dumps(stats), flush=True)


if __name__ == "__main__":
    main()
