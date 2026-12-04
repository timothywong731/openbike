"""Builds OpenBike's people from Kenney's Animated Characters (Protagonists), CC0 (https://kenney.nl/assets/animated-characters-1).

Run headless with Blender 4.2:
  blender -b --factory-startup -P tools/assets/people.py -- <unzipped pack dir> game/assets/models/people [preview dir]

Writes, for each body:
  walker-<body>.glb      the skinned body (1.5-1.8k triangles, so no decimation) with the pack's walk and idle clips, in metres
  spectator-<body>.glb   the same body baked into a static cheering pose (arms raised) for the gantry crowd's MultiMesh
and six skins (512 px; two are recoloured copies). It prints each body's natural walking speed (Walkers.cs needs it). The game pairs
bodies and skins in Crowd.Variants.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

PACK, OUT = (os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:2])
PREVIEW = (sys.argv[sys.argv.index("--") + 1:] + [None])[2]
# The pack's bodies are all 3.1-3.8 units tall at rest; "small" has a big head, so it makes a child. ("medium" is an adult-sized
# bobblehead, so it is left out.)
HEIGHT_M = {"large": 1.78, "feminine": 1.68, "small": 1.25}
SKIN_TONE = np.array([0.965, 0.580, 0.455])  # the pack's skin colour (sRGB), shared by every skin
# (output name, pack skin, skin tone or None, swap the red clothes to blue)
SKINS = [
    ("criminal-masculine", "criminal-masculine", None, False),
    ("adventurer", "adventurer", None, False),
    ("skater-feminine", "skater-feminine", None, False),
    ("skater-masculine", "skater-masculine", None, False),
    ("skater-feminine-b", "skater-feminine", (0.56, 0.36, 0.25), True),   # brown skin, blue jacket
    ("adventurer-b", "adventurer", (0.38, 0.24, 0.17), False),            # dark skin
]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    helpers = [o for o in new if o.type == "MESH" and o.parent is None]  # the importer's bone-shape sphere
    for o in helpers:
        bpy.data.objects.remove(o, do_unlink=True)
    return [o for o in new if o not in helpers]


def clip(name):
    """The pack's clip from Animations/GLB format/<name>.glb, renamed to name; the clip's own character is deleted."""
    objs = import_glb(os.path.join(PACK, "Animations", "GLB format", name + ".glb"))
    act = next(a for a in bpy.data.actions if a.name.lower().startswith(name + "_"))   # "Walk_Root", "Idle_Root.001", ...
    act.name = name
    act.use_fake_user = True
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in [a for a in bpy.data.actions if a.name.startswith("0.")]:   # the pack's rest pose clip
        bpy.data.actions.remove(a)
    return act


def triangles(objs):
    n = 0
    for o in objs:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def cheer(arm):
    """Arms raised in a V with the forearms bent in: the crowd's cheering pose (the rest pose is a T-pose)."""
    for side, s in (("Left", 1), ("Right", -1)):
        for bone, deg in ((side + "Arm", 62), (side + "ForeArm", 28)):
            pb = arm.pose.bones[bone]
            rest = pb.bone.matrix_local.to_quaternion()
            q = Quaternion(Vector((0, 1, 0)), -s * deg * 3.14159 / 180)   # about the armature's front axis: up and over
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = rest.inverted() @ q @ rest


def natural_speed(arm, walk):
    """How fast the in-place walk would move over the ground: the planted foot's speed backwards (m/s)."""
    scene = bpy.context.scene
    arm.animation_data.action = walk
    f0, f1 = (int(f) for f in walk.frame_range)
    pts = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        pts.append(arm.matrix_world @ arm.pose.bones["LeftFoot"].head)
    low = min(p.z for p in pts)
    fps = scene.render.fps / scene.render.fps_base
    v = [abs(b.y - a.y) * fps for a, b in zip(pts, pts[1:]) if max(a.z, b.z) < low + 0.02]
    arm.animation_data.action = None
    return sum(v) / len(v)


def export(objs, path, animations):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_animations=animations,
                              export_animation_mode="ACTIONS", export_skins=animations, export_materials="EXPORT",
                              export_image_format="NONE", export_yup=True)


def body(name):
    reset()
    objs = import_glb(os.path.join(PACK, "Models", "GLB format", f"character-{name}.glb"))
    arm = next(o for o in objs if o.type == "ARMATURE")
    mesh = next(o for o in objs if o.type == "MESH")
    tris = triangles([mesh])
    scale = HEIGHT_M[name] / max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
    walk, idle = clip("walk"), clip("idle")
    arm.scale = (scale, scale, scale)
    ad = arm.animation_data or arm.animation_data_create()
    speed = natural_speed(arm, walk)
    for act in (walk, idle):
        ad.nla_tracks.new().strips.new(act.name, 1, act)
    ad.action = None
    export([arm, mesh], os.path.join(OUT, f"walker-{name}.glb"), True)

    # the spectator: the cheering pose baked into a plain mesh, in metres, feet at y = 0. A second UV map tells crowd.gdshader which
    # vertices are arms (u: the weight on the arm and hand bones) and how high above the shoulder they are (v: metres; glTF flips v).
    for t in ad.nla_tracks:
        t.mute = True
    cheer(arm)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(mesh.matrix_world)
    low = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        v.co.z -= low
    arms = {g.index for g in mesh.vertex_groups if "Arm" in g.name or "Hand" in g.name}   # LeftArm, LeftForeArm, LeftHand*, Right...
    weight = [sum(g.weight for g in v.groups if g.group in arms) for v in mesh.data.vertices]
    shoulder = (arm.matrix_world @ arm.pose.bones["LeftArm"].head).z - low
    lift = me.uv_layers.new(name="arms")
    for lp in me.loops:
        lift.data[lp.index].uv = (min(1.0, weight[lp.vertex_index]), 1 - max(0.0, me.vertices[lp.vertex_index].co.z - shoulder))
    st = bpy.data.objects.new(f"spectator-{name}", me)
    bpy.context.scene.collection.objects.link(st)
    export([st], os.path.join(OUT, f"spectator-{name}.glb"), False)
    h = max(v.co.z for v in me.vertices)
    print(f"[people] {name}: {tris} triangles, scale {scale:.3f}, walk {walk.frame_range[1] - walk.frame_range[0]:.0f} frames at {speed:.2f} m/s, "
          f"idle {idle.frame_range[1] - idle.frame_range[0]:.0f} frames, spectator {h:.2f} m tall, shoulders at {shoulder:.2f} m")
    if PREVIEW:
        preview(st, os.path.join(PREVIEW, f"spectator-{name}.png"))


def preview(obj, path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 400, 500
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.location = (0, -6, 1.1)
    cam.rotation_euler = (1.5708, 0, 0)
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def skins():
    for out, src, tone, blue in SKINS:
        img = bpy.data.images.load(os.path.join(PACK, "Skins", src + ".png"))
        img.scale(512, 512)
        px = np.empty(512 * 512 * 4, np.float32)
        img.pixels.foreach_get(px)
        rgb = px.reshape(-1, 4)[:, :3]
        if tone is not None:
            skin = np.linalg.norm(rgb - SKIN_TONE, axis=1) < 0.12
            rgb[skin] *= np.array(tone) / SKIN_TONE   # keeps the pack's shading on the skin
        if blue:
            red = (rgb[:, 0] > 0.6) & (rgb[:, 1] < 0.4) & (rgb[:, 2] < 0.4)
            rgb[red] = rgb[red][:, [2, 1, 0]] * np.array([0.6, 1.0, 1.0])   # red clothes become blue
        px.reshape(-1, 4)[:, :3] = np.clip(rgb, 0, 1)
        img.pixels.foreach_set(px)
        img.filepath_raw = os.path.join(OUT, f"skin-{out}.png")
        img.file_format = "PNG"
        img.save()
        print(f"[people] skin-{out}.png")


os.makedirs(OUT, exist_ok=True)
for b in HEIGHT_M:
    body(b)
reset()
skins()
