"""The people on the pavements (delivery plan G2): ten adults and two children, each outfit its own skinned GLB with a walk and
an idle clip, scripted here from nothing (no character pack), so they rebuild from the repository alone.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pedestrians.py
(or: python tools/assets/build_assets.py pedestrians, which also QA's them and renders their review sheets)

Writes game/assets/models/pedestrians/pedestrian-<name>.glb. A figure is rigid parts (shoes, legs, pelvis or skirt or coat tails,
torso, arms, hands, neck, head, hair or hat, a bag), each weighted wholly to one bone of a twelve-bone rig (root, hips, spine, head,
thigh/shin, upper arm/forearm each side), so the walk bends it only at the joints. Proportions by height (hip joint at 0.53 of it,
shoulders 0.82); children have bigger heads. Colours from the clothing palette below: warm, saturated enough to read at riding
distance, every outfit different.

The walk is in place (Walkers moves the figure), one cycle, keyed every frame (LINEAR), first frame equal to the last: hips swing the
thighs +-theta, knees fold in the swing, arms counter-swing, the torso twists a little and the hips sit at the height that keeps the
lower foot on the ground. Every walk is calibrated to the same natural speed, WALK_MPS (1.4 m/s), at speed scale 1: theta is solved so
the planted foot slides back exactly WALK_MPS x the cycle (a child takes quicker steps), so Walkers plays every figure at one stride.
The idle is a 3 s weight shift and breath. Both clips are actions (NLA strips) exported by name: walk, idle.

Conventions (art bible): metres; Blender +Z up; the front faces +Y (glTF and Godot -Z); the pivot is between the feet on the ground.
Vertex colour Finish (linear): the swatches x contact occlusion (KitMesh's), alpha 1; one material, London Finish. Budget: a person,
<= 800 triangles (the art bible's LOD1 budget, so there is no LOD1).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urban  # noqa: E402  (KitMesh, the kit's materials)

OUT = urban.ROOT / "game/assets/models/pedestrians"
BUDGET = 800
WALK_MPS = 1.4
FPS = 30
SWATCHES = {
    "skin-1": "f1c7a5", "skin-2": "d9a27e", "skin-3": "b97a55", "skin-4": "8d5a3b", "skin-5": "5e3a28",
    "hair-black": "2a2220", "hair-brown": "5a3a26", "hair-blonde": "c8a061", "hair-grey": "a49d98", "hair-auburn": "7e3b22",
    "navy": "2c3a5c", "charcoal": "3b3a3f", "camel": "b88a55", "olive": "6b6b3a", "burgundy": "7a2b35", "mustard": "d1a03a",
    "teal": "2f6f6e", "stone": "c9bfae", "denim": "4a6488", "black": "1f1d22", "white": "e8e2d6", "red": "b8352c", "coral": "e0775a",
    "sky": "7fa7c9", "forest": "2f5a3f", "plum": "5e3a5e", "khaki": "9a8c66",
    "shoe-dark": "2a2626", "shoe-white": "e2ddd2", "shoe-brown": "6a4630",
}
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})

# name, height (m), build (shoulder scale), skin, hair, hair style (short/long/bun/hat:<colour>/bald), top, sleeves (long/short),
# bottom, style (trousers/skirt/dress/coat/shorts), shoes, bag (none/backpack:<colour>/shoulder:<colour>/tote:<colour>)
OUTFITS = [
    ("commuter", 1.80, 1.08, "skin-2", "hair-brown", "short", "navy", "long", "charcoal", "coat", "shoe-dark", "shoulder:black"),
    ("student", 1.72, 1.00, "skin-4", "hair-black", "short", "mustard", "long", "denim", "trousers", "shoe-white", "backpack:teal"),
    ("shopper", 1.66, .94, "skin-1", "hair-blonde", "long", "coral", "long", "stone", "skirt", "shoe-brown", "tote:camel"),
    ("tourist", 1.76, 1.05, "skin-3", "hair-black", "hat:red", "sky", "short", "khaki", "shorts", "shoe-white", "backpack:red"),
    ("officer", 1.84, 1.10, "skin-5", "hair-black", "bald", "white", "long", "black", "trousers", "shoe-dark", "none"),
    ("walker", 1.63, .92, "skin-2", "hair-auburn", "bun", "forest", "long", "black", "trousers", "shoe-dark", "shoulder:burgundy"),
    ("elder", 1.70, 1.00, "skin-1", "hair-grey", "short", "camel", "long", "navy", "coat", "shoe-brown", "none"),
    ("artist", 1.68, .95, "skin-4", "hair-black", "long", "plum", "long", "plum", "dress", "shoe-dark", "tote:stone"),
    ("runner", 1.78, 1.02, "skin-3", "hair-brown", "hat:navy", "red", "short", "charcoal", "shorts", "shoe-white", "none"),
    ("visitor", 1.65, .96, "skin-5", "hair-black", "bun", "teal", "long", "stone", "trousers", "shoe-brown", "shoulder:mustard"),
    ("child-a", 1.18, .90, "skin-2", "hair-blonde", "short", "red", "short", "denim", "trousers", "shoe-white", "backpack:sky"),
    ("child-b", 1.32, .90, "skin-4", "hair-black", "bun", "mustard", "long", "navy", "skirt", "shoe-dark", "none"),
]


class Figure:
    """One outfit's proportions (metres, Blender axes, facing +Y, its left is -X)."""

    def __init__(self, height, build, child):
        h = self.h = height
        self.child = child
        self.hip_z, self.knee_z, self.ankle_z = .53 * h, .285 * h, .045 * h
        self.hip_x = .055 * h * build
        self.shoulder_z, self.shoulder_x = .80 * h, .125 * h * build
        self.elbow_z, self.wrist_z = .63 * h, .49 * h
        self.head = (1.25 if child else 1.0)   # head scale
        self.neck_z = h - .145 * h * self.head
        self.thigh, self.shin = self.hip_z - self.knee_z, self.knee_z - self.ankle_z


# ---------------------------------------------------------------- geometry
def parts(fig, outfit):
    """The figure as a KitMesh and, per bone, the vertex range of each of its parts."""
    _, _, build, skin, hair, style_hair, top, sleeves, bottom, style, shoes, bag = outfit
    h, f, m = fig.h, fig, urban.KitMesh()
    ranges = []

    def part(bone, build_part):
        start = len(m.verts)
        build_part()
        ranges.append((bone, start, len(m.verts)))

    leg = skin if style in ("skirt", "dress", "shorts") else bottom
    for side, tag in ((-1, "L"), (1, "R")):
        x = side * f.hip_x
        # Contrast sole and a narrower ankle above the toe box.
        part(f"shin.{tag}", lambda x=x: (
            m.box(x, .035 * h, 0, .059 * h, .155 * h, .012 * h, "charcoal" if shoes == "shoe-white" else "stone", .012 * h),
            m.rectangular(x, .035 * h, [(.010*h, .058*h, .153*h), (.032*h, .056*h, .147*h),
                                        (f.ankle_z + .006*h, .049*h, .079*h)], shoes, .015*h),
            m.beam((x, 0, f.ankle_z), (x, 0, f.knee_z + .006 * h), .030 * h, leg if style != "shorts" else skin, 6, .040 * h)))
        thigh = bottom if style in ("trousers", "coat", "shorts") else skin
        top_z = f.hip_z + (.008 if side < 0 else .012) * h   # the two thighs' top caps overlap in the middle: not at one height
        part(f"thigh.{tag}", lambda x=x, thigh=thigh, top_z=top_z: m.beam((x, 0, f.knee_z), (x, 0, top_z), .042 * h, thigh, 6, .060 * h)
             if style != "shorts" else (m.beam((x, 0, f.knee_z), (x, 0, f.knee_z + .09 * h), .042 * h, skin, 6, .048 * h),
                                        m.beam((x, 0, f.knee_z + .09 * h), (x, 0, top_z), .052 * h, bottom, 6, .062 * h)))
    # pelvis (or a skirt, a dress's or a coat's tails), on the hips
    hips_colour = top if style == "dress" else bottom
    if style in ("skirt", "dress"):
        part("hips", lambda: m.lathe(0, 0, [(.33 * h, .135 * h * build), (.49 * h, .105 * h * build), (.575 * h, .092 * h * build)],
                                     hips_colour, 8))
    elif style == "coat":
        part("hips", lambda: m.lathe(0, 0, [(.40 * h, .118 * h * build), (.575 * h, .10 * h * build)], top, 8))
    else:
        part("hips", lambda: m.rectangular(0, 0, [(.48 * h, .19 * h * build, .114 * h), (.575 * h, .185 * h * build, .114 * h)],
                                           hips_colour, .02 * h))
    # torso, neck, head and hair or a hat
    part("spine", lambda: m.rectangular(0, 0, [(.56 * h, .185 * h * build, .118 * h), (.70 * h, .20 * h * build, .128 * h),
                                               (.785 * h, .245 * h * build, .122 * h), (.815 * h, .19 * h * build, .10 * h)],
                                        top, .025 * h))
    if not fig.child:
        part("spine", lambda: m.lathe(0, 0, [(.803*h, .052*h), (.828*h, .039*h)],
                                      "stone" if style == "coat" else top, 6))
    if bag.startswith("backpack"):
        for sign in (-1, 1):
            part("spine", lambda s=sign: m.beam((s*.083*h*build, .045*h, .65*h),
                                                (s*.079*h*build, .052*h, .81*h), .011*h, bag.split(":")[1], 4))
        part("spine", lambda: m.box(0, -.095 * h, .60 * h, .15 * h * build, .07 * h, .17 * h, bag.split(":")[1], .015 * h))
    elif bag.startswith("shoulder"):
        # on the right hip, clear of the swinging arm, its strap from the bag's top across the chest to the left shoulder
        part("spine", lambda: (m.box(.165 * h * build, -.03 * h, .50 * h, .035 * h, .11 * h, .09 * h, bag.split(":")[1], .008 * h),
                               m.beam((.165 * h * build, -.03 * h, .58 * h), (-.06 * h * build, 0, .815 * h), .006 * h, bag.split(":")[1], 4)))
    hd = .06 * h * f.head
    part("head", lambda: m.lathe(0, 0, [(.80 * h, .026 * h), (f.neck_z + .02 * h, .028 * h)], skin, 6))   # the neck, from inside the torso
    z0 = f.neck_z + .015 * h
    part("head", lambda: m.lathe(0, .005 * h, [(z0, .55 * hd), (z0 + .45 * hd, .95 * hd), (z0 + 1.15 * hd, hd),
                                               (z0 + 1.75 * hd, .82 * hd), (z0 + 2.1 * hd, .42 * hd)], skin, 8))
    # The face follows the head joint. Hair starts above the brows, leaving a clear eye line.
    for sign in (-1, 1):
        part("head", lambda s=sign: (
            m.box(s*.35*hd, .94*hd, z0+.88*hd, .135*hd, .17*hd, .16*hd, "hair-black"),
            m.lathe(s*.935*hd, 0, [(z0+.60*hd, .084*hd), (z0+.98*hd, .155*hd)], skin, 5)))
    part("head", lambda: (
        m.lathe(0, 1.02*hd, [(z0+.61*hd, .15*hd), (z0+.95*hd, .053*hd)], skin, 5),
        m.box(0, .975*hd, z0+.408*hd, .34*hd, .10*hd, .041*hd, "hair-brown")))
    top_z = z0 + 2.1 * hd
    if style_hair.startswith("hat"):
        colour = style_hair.split(":")[1]
        part("head", lambda: (m.lathe(0, 0, [(z0 + 1.35 * hd, 1.07 * hd), (z0 + 1.85 * hd, .95 * hd), (top_z + .01 * h, .5 * hd)], colour, 8),
                              m.box(0, .9 * hd, z0 + 1.38 * hd, 1.1 * hd, .9 * hd, .02 * h, colour)))   # the peak, above the crown's foot
    elif style_hair != "bald":
        part("head", lambda: m.lathe(0, -.006 * h, [(z0 + 1.05 * hd, 1.05 * hd), (z0 + 1.6 * hd, .97 * hd), (top_z + .008 * h, .5 * hd)],
                                     hair, 8))
        if style_hair == "long":
            part("head", lambda: m.box(0, -.55 * hd, f.neck_z - .03 * h, 1.7 * hd, .9 * hd, 1.7 * hd, hair, .01 * h))
        elif style_hair == "bun":
            part("head", lambda: m.lathe(0, -.95 * hd, [(z0 + 1.2 * hd, .3 * hd), (z0 + 1.5 * hd, .42 * hd), (z0 + 1.8 * hd, .28 * hd)], hair, 6))
    # arms and hands, hanging a little out from the sides
    sleeve = top
    for side, tag in ((-1, "L"), (1, "R")):
        sx, ex, wx = side * f.shoulder_x, side * (f.shoulder_x + .01 * h), side * (f.shoulder_x + .015 * h)
        part(f"upper_arm.{tag}", lambda sx=sx, ex=ex: m.beam((ex, 0, f.elbow_z - .006 * h), (sx, 0, f.shoulder_z + .01 * h),
                                                             .029 * h, sleeve, 6, .036 * h))
        fore = sleeve if sleeves == "long" else skin
        part(f"forearm.{tag}", lambda ex=ex, wx=wx, fore=fore: (
            m.beam((wx, 0, f.wrist_z), (ex, 0, f.elbow_z), .023 * h, fore, 6, .027 * h),
            m.box(wx, 0, f.wrist_z - .06 * h, .022 * h, .045 * h, .066 * h, skin, .006 * h)))
        if bag.startswith("tote") and side == 1:
            part(f"forearm.{tag}", lambda wx=wx: (m.box(wx, 0, .36 * h, .03 * h, .16 * h, .13 * h, bag.split(":")[1], .006 * h),
                                                  m.beam((wx, .03 * h, .49 * h), (wx, -.03 * h, .49 * h), .008 * h, bag.split(":")[1], 4)))
    return m, ranges


# ---------------------------------------------------------------- the rig and the clips
BONES = {   # name: (head, tail, parent) as functions of the figure
    "root": (lambda f: (0, 0, 0), lambda f: (0, .1 * f.h, 0), None),
    "hips": (lambda f: (0, 0, f.hip_z), lambda f: (0, 0, f.hip_z + .06 * f.h), "root"),
    "spine": (lambda f: (0, 0, f.hip_z + .03 * f.h), lambda f: (0, 0, f.neck_z), "hips"),
    "head": (lambda f: (0, 0, f.neck_z), lambda f: (0, 0, f.h), "spine"),
}
for _s, _t in ((-1, "L"), (1, "R")):
    BONES[f"thigh.{_t}"] = (lambda f, s=_s: (s * f.hip_x, 0, f.hip_z), lambda f, s=_s: (s * f.hip_x, 0, f.knee_z), "hips")
    BONES[f"shin.{_t}"] = (lambda f, s=_s: (s * f.hip_x, 0, f.knee_z), lambda f, s=_s: (s * f.hip_x, 0, f.ankle_z), f"thigh.{_t}")
    BONES[f"upper_arm.{_t}"] = (lambda f, s=_s: (s * f.shoulder_x, 0, f.shoulder_z),
                                lambda f, s=_s: (s * (f.shoulder_x + .01 * f.h), 0, f.elbow_z), "spine")
    BONES[f"forearm.{_t}"] = (lambda f, s=_s: (s * (f.shoulder_x + .01 * f.h), 0, f.elbow_z),
                              lambda f, s=_s: (s * (f.shoulder_x + .015 * f.h), 0, f.wrist_z), f"upper_arm.{_t}")
KNEE, ARM, TWIST, ELBOW = math.radians(55), math.radians(20), math.radians(4), math.radians(14)


def walk_pose(t, theta):
    """Joint angles at cycle phase t (radians; pitch about +X, + swings forward) and the twist (about +Z). The left leg strikes at 0."""
    pose = {}
    for tag, phase in (("L", 0), ("R", .5)):
        u = (t + phase) % 1
        pose[f"thigh.{tag}"] = theta * math.cos(2 * math.pi * u)
        pose[f"shin.{tag}"] = -(KNEE * max(0, math.sin(2 * math.pi * (u - .5))) + math.radians(6) * max(0, math.sin(2 * math.pi * u)))
        pose[f"upper_arm.{tag}"] = -ARM * math.cos(2 * math.pi * u) * theta / math.radians(24)
        pose[f"forearm.{tag}"] = ELBOW + .4 * max(0, pose[f"upper_arm.{tag}"])   # the elbow folds more as the arm swings forward
    return pose, TWIST * math.cos(2 * math.pi * t)


def reach(fig, hip, knee):
    """Height of the sole under the hip joint and how far forward of it (y), for a hip and a knee angle."""
    kz, ky = fig.thigh * math.cos(hip), fig.thigh * math.sin(hip)
    return kz + fig.shin * math.cos(hip + knee) + fig.ankle_z, ky + fig.shin * math.sin(hip + knee)


def hips_drop(fig, pose):
    """How far the hips sit below standing so the lower foot is on the ground (<= 0)."""
    return max(reach(fig, pose[f"thigh.{t}"], pose[f"shin.{t}"])[0] for t in "LR") - fig.hip_z


def slide(fig, theta, frames):
    """Metres the planted (lower) foot moves back under the hips over one cycle."""
    total, prev = 0.0, None
    for k in range(frames * 8 + 1):
        pose, _ = walk_pose(k / (frames * 8), theta)
        z, y = min((reach(fig, pose[f"thigh.{t}"], pose[f"shin.{t}"]) for t in "LR"), key=lambda r: -r[0])
        if prev is not None:
            total += max(0, prev - y)
        prev = y
    return total


def calibrate(fig):
    """(frames, theta): a cycle of whole frames near a natural cadence, theta solved so the walk moves WALK_MPS at speed 1."""
    frames = round((1.0 if not fig.child else .70) * FPS * (fig.h / 1.75) ** .5)
    lo, hi = math.radians(8), math.radians(40)
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if slide(fig, mid, frames) / (frames / FPS) < WALK_MPS else (lo, mid)
    return frames, (lo + hi) / 2


def rig(fig):
    data = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (head, tail, parent) in BONES.items():
        b = data.edit_bones.new(name)
        b.head, b.tail = head(fig), tail(fig)
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def key(arm, frame, pitch, twist=0.0, drop=0.0, extra=None):
    """Pose and key every bone: pitch about the armature's X (per bone), twist about Z on the spine (the hips the other way), drop on the
    hips' height. Rotations are turned into each bone's rest frame."""
    extra = extra or {}
    for pb in arm.pose.bones:
        rest = pb.bone.matrix_local.to_quaternion()
        world = Quaternion((1, 0, 0), pitch.get(pb.name, 0.0))
        if pb.name == "spine":
            world = Quaternion((0, 0, 1), twist) @ world
        elif pb.name == "hips":
            world = Quaternion((0, 0, 1), -twist * .6) @ Quaternion((0, 1, 0), extra.get("roll", 0.0)) @ world
        pb.rotation_quaternion = rest.inverted() @ world @ rest
        pb.location = rest.inverted() @ Vector((0, 0, drop)) if pb.name == "hips" else Vector()
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)


def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"


def clips(fig, arm):
    frames, theta = calibrate(fig)
    ad = arm.animation_data_create()
    for f in range(frames + 1):
        pose, twist = walk_pose((f % frames) / frames, theta)
        key(arm, f, pose, twist, hips_drop(fig, pose))
    walk = ad.action
    walk.name = "walk"
    ad.action = None
    idle_frames = 3 * FPS
    for f in range(0, idle_frames + 1, 5):
        u = math.sin(2 * math.pi * f / idle_frames)
        b = math.sin(4 * math.pi * f / idle_frames)
        pose = {"spine": math.radians(1.2) * b, "head": -math.radians(1.2) * b,
                "upper_arm.L": math.radians(3) - math.radians(1.5) * b, "upper_arm.R": math.radians(3) - math.radians(1.5) * b,
                "forearm.L": math.radians(10), "forearm.R": math.radians(10), "shin.L": -math.radians(3) * max(0, u),
                "shin.R": -math.radians(3) * max(0, -u)}
        key(arm, f, pose, 0.0, -.004 * fig.h * abs(u), {"roll": math.radians(2) * u})
    idle = ad.action
    idle.name = "idle"
    ad.action = None
    for act in (walk, idle):
        linear(act)
        act.use_fake_user = True
        track = ad.nla_tracks.new()
        track.name = act.name
        track.strips.new(act.name, 0, act)
    return frames, theta, slide(fig, theta, frames) / (frames / FPS)


# ---------------------------------------------------------------- one outfit
def body(fig, outfit, arm):
    m, ranges = parts(fig, outfit)
    mesh = bpy.data.meshes.new(f"pedestrian-{outfit[0]}")
    mesh.from_pydata(m.verts, [], m.faces)
    assert not mesh.validate(), (outfit[0], "invalid mesh")
    mesh.update()
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    assert all(t.area > 1e-10 for t in mesh.loop_triangles), (outfit[0], "degenerate triangle")
    assert tris <= BUDGET, (outfit[0], tris)
    assert abs(min(v[2] for v in m.verts)) < 1e-6, (outfit[0], "the soles are on the ground")
    mesh.materials.append(urban.MATERIALS[False])
    colors = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    for face, (color, _) in zip(mesh.polygons, m.finishes):
        # Soften the rounded limbs, head and torso while retaining hard edges on shoes, seams and caps.
        if len(face.vertices) == 4 and abs(face.normal.z) < .96 and color not in ("hair-black", "shoe-white", "shoe-dark", "shoe-brown"):
            face.use_smooth = True
        for li in face.loop_indices:
            z = mesh.vertices[mesh.loops[li].vertex_index].co.z
            colors.data[li].color = (*(c * (.82 + .18 * min(1, z / .45)) for c in urban.COLORS[color]), 1)
    ob = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    groups = {name: ob.vertex_groups.new(name=name) for name in BONES}
    for bone, start, end in ranges:
        groups[bone].add(list(range(start, end)), 1.0, "REPLACE")
    assert sum(end - start for _, start, end in ranges) == len(m.verts), "every vertex on one bone"
    ob.parent = arm
    ob.modifiers.new("rig", "ARMATURE").object = arm
    return ob, tris


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    OUT.mkdir(parents=True, exist_ok=True)
    for outfit in OUTFITS:
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
        for block in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions):
            for item in list(block):
                block.remove(item)
        fig = Figure(outfit[1], outfit[2], outfit[0].startswith("child"))
        arm = rig(fig)
        ob, tris = body(fig, outfit, arm)
        frames, theta, speed = clips(fig, arm)
        assert abs(speed - WALK_MPS) < .01, (outfit[0], speed)
        scene.frame_start, scene.frame_end = 0, frames
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(OUT / f"{ob.name}.glb"), use_selection=True, export_yup=True, export_skins=True,
                                  export_animations=True, export_animation_mode="ACTIONS", export_vertex_color="NAME",
                                  export_vertex_color_name="Finish", export_materials="EXPORT")
        print(f"[pedestrians] {ob.name}: {tris} triangles, {outfit[1]:.2f} m, walk {frames} frames ({frames / FPS:.2f} s) "
              f"at {math.degrees(theta):.1f} deg, {speed:.3f} m/s")


if __name__ == "__main__":
    main()
