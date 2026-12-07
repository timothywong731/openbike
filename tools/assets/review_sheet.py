"""Render a review sheet per GLB in headless Blender 5.3 (art bible section 8; build_assets.py calls it).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/review_sheet.py -- <out dir> <glb> [<glb> ...]

Writes <out dir>/<folder>--<stem>.png for each GLB: a 2 x 2 sheet, front | side over top | three-quarter, 640 px a view. Front, side
and top are orthographic (true proportions); the three-quarter view is a 50 mm perspective. The light is the golden-hour rig's
(docs/art/light-and-palette.md): a warm sun (#ffdcb0) 28 degrees up from the front right, a blue sky fill, AgX, EEVEE with shadows.
The asset stands on a neutral grey ground beside a 1.8 m figure (front left of it) for scale. The GLB's vertex colour drives the base
colour, as in game.
"""
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

RES = 640
FIGURE_M = 1.8
VIEWS = (("front", (0, 1, .12), True), ("side", (1, 0, .12), True), ("top", (0, -1e-4, 1), True), ("three-quarter", (1, 1, .75), False))


def linear(hexcode):
    c = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def material(name, hexcode, roughness=.9):
    m = bpy.data.materials.new(name)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*linear(hexcode), 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return m


def box(name, x, y, z0, w, d, h, mat):
    me = bpy.data.meshes.new(name)
    v = [(x + sx * w / 2, y + sy * d / 2, z0 + sz * h) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]
    me.from_pydata(v, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def figure(x, y):
    """A plain 1.8 m mannequin: legs, torso, arms and a faceted head, feet at z = 0."""
    mat = material("Figure", "5b6f8a")
    parts = [box("FigLeg", x + s * .1, y, 0, .14, .16, .85, mat) for s in (-1, 1)]
    parts.append(box("FigTorso", x, y, .85, .42, .24, .62, mat))
    parts += [box("FigArm", x + s * .27, y, .82, .1, .12, .66, mat) for s in (-1, 1)]
    parts.append(box("FigNeck", x, y, 1.47, .1, .1, .1, mat))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.12, location=(x, y, FIGURE_M - .12))
    head = bpy.context.active_object
    head.data.materials.append(mat)
    return parts + [head]


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.eevee.taa_render_samples = 32
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):   # the game's AgX contrast 1.3; the name varies by version
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    world = bpy.data.worlds.new("Sky")
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*linear("86b4e6"), 1)
    bg.inputs["Strength"].default_value = .5
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 6.0
    sun.data.color = linear("ffdcb0")
    sun.data.angle = math.radians(1.5)
    up, az = math.radians(28), math.radians(35)   # from the front right: lights the front and three-quarter faces
    to_sun = Vector((math.sin(az) * math.cos(up), math.cos(az) * math.cos(up), math.sin(up)))
    sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("Ground")
    me.from_pydata([(-80, -80, -.002), (80, -80, -.002), (80, 80, -.002), (-80, 80, -.002)], [], [(0, 1, 2, 3)])
    me.materials.append(material("Ground", "9a948c"))
    sc.collection.objects.link(bpy.data.objects.new("Ground", me))


def import_asset(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for ob in obs:   # COLOR_0 is the finish: wire it into the base colour, as Godot's vertex_color_use_as_albedo does
        if not ob.data.color_attributes:
            continue
        layer = ob.data.color_attributes[0].name
        for slot in ob.material_slots:
            m = slot.material
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m else None
            if bsdf is None or bsdf.inputs["Base Color"].is_linked:
                continue
            vc = m.node_tree.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = layer
            m.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    return obs


def bounds(obs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def sheet(path, out_dir):
    stage()
    asset = import_asset(path)
    lo, hi = bounds(asset)
    people = figure(lo.x - .75, hi.y + .7)   # front left: beside the asset in the front, side and top views
    lo, hi = bounds(asset + people)
    centre, size = (lo + hi) / 2, hi - lo
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    tiles = []
    for name, direction, ortho in VIEWS:
        d = Vector(direction).normalized()
        if ortho:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = max(size) * 1.18   # one scale for the three: the figure measures every view alike
            dist = size.length + 10
        else:
            cam.data.type = "PERSP"
            cam.data.lens = 50
            fov = 2 * math.atan(cam.data.sensor_width / (2 * cam.data.lens))
            dist = (size.length / 2) / math.sin(fov / 2) * 1.02
        cam.data.clip_end = dist * 4
        cam.data.clip_start = .05
        cam.location = centre + d * dist
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        shot = os.path.join(tempfile.gettempdir(), f"review-{os.getpid()}-{name}.png")
        bpy.context.scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(shot, check_existing=False)
        a = np.empty(RES * RES * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(RES, RES, 4))
        bpy.data.images.remove(im)
        os.remove(shot)
    grid = np.empty((2 * RES, 2 * RES, 4), dtype=np.float32)
    for i, a in enumerate(tiles):   # pixel rows run bottom-up: front and side on the top row
        r, c = 1 - i // 2, i % 2
        grid[r * RES:(r + 1) * RES, c * RES:(c + 1) * RES] = a
    out = os.path.join(out_dir, f"{os.path.basename(os.path.dirname(path))}--{os.path.splitext(os.path.basename(path))[0]}.png")
    im = bpy.data.images.new("Sheet", 2 * RES, 2 * RES, alpha=True)
    im.pixels.foreach_set(grid.ravel())
    im.filepath_raw = out
    im.file_format = "PNG"
    im.save()
    print(f"[review] {out}", flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(args[0])
    os.makedirs(out_dir, exist_ok=True)
    for path in args[1:]:
        sheet(os.path.abspath(path), out_dir)


if __name__ == "__main__":
    main()
