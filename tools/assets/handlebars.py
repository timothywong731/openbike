"""Build the first-person handlebars: a faceted drop bar in black ridged bar tape, stem and cap, brake hoods and levers, the rider's
black fingerless gloves on the hoods, skin wrists and forearms in long jersey sleeves with a white band.

Run headless with Blender 5.3 from the repo root:
  blender -b --factory-startup --python tools/assets/handlebars.py [-- <pov render .png>]

Writes game/assets/models/rider/handlebars.glb (the game's first-person view model, ChaseCamera) and the editable
content/rider/handlebars.blend. Original OpenBike geometry, every part a swept low-poly tube, flat shaded (the concept art's facets).
Blender axes: X right, Y forward, Z up (glTF/Godot: -Z forward); metres; the origin is the middle of the bar's centre clamp. Materials
are named for the game: "Jersey" is recoloured to the rider's jersey at run time. One mesh, one material per surface (8 draw calls).
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / "game/assets/models/rider/handlebars.glb"
BLEND = ROOT / "content/rider/handlebars.blend"
POV = (sys.argv[sys.argv.index("--") + 1:] + [None])[0] if "--" in sys.argv else None

# name: (sRGB colour, roughness, metallic). Skin and Jersey match RiderAvatar's.
MATERIALS = {
    "Tape": ((0.035, 0.035, 0.040), 0.85, 0.0),
    "Bar": ((0.060, 0.063, 0.070), 0.45, 0.2),
    "Hood": ((0.055, 0.055, 0.060), 0.75, 0.0),
    "Lever": ((0.300, 0.310, 0.330), 0.40, 0.6),
    "Glove": ((0.085, 0.085, 0.090), 0.90, 0.0),
    "Skin": ((0.878, 0.675, 0.541), 0.70, 0.0),
    "Jersey": ((1.000, 0.478, 0.102), 0.75, 0.0),
    "Trim": ((0.950, 0.950, 0.950), 0.75, 0.0),
}


class Parts:
    """Vertices and faces per material."""

    def __init__(self):
        self.parts = {m: ([], []) for m in MATERIALS}

    def sweep(self, mat, path, radius, sides=8, up=(0, 0, 1), samples=4, twist=0.0):
        """A closed tube along the Catmull-Rom curve through `path`, capped at both ends. radius(t) -> (rN, rB) at t in 0..1, rN along
        `up` (made square to the curve), rB across it."""
        pts = catmull([Vector(p) for p in path], samples)
        verts, faces = self.parts[mat]
        base, n = len(verts), len(pts)
        up = Vector(up)
        length = [0.0]
        for a, b in zip(pts, pts[1:]):
            length.append(length[-1] + (b - a).length)
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            nrm = (up - t * up.dot(t))
            nrm = nrm.normalized() if nrm.length > 1e-6 else t.orthogonal().normalized()
            bi = t.cross(nrm)
            rn, rb = radius(length[i] / length[-1], length[i])
            for k in range(sides):
                a = 2 * math.pi * (k + 0.5) / sides + twist
                verts.append(p + nrm * rn * math.cos(a) + bi * rb * math.sin(a))
        for i in range(n - 1):
            for k in range(sides):
                a, b = base + i * sides + k, base + i * sides + (k + 1) % sides
                faces.append((a, b, b + sides, a + sides))
        for end, ring in ((pts[0], 0), (pts[-1], n - 1)):  # caps: a fan round the end's centre
            c = len(verts)
            verts.append(end)
            for k in range(sides):
                a, b = base + ring * sides + k, base + ring * sides + (k + 1) % sides
                faces.append((c, b, a) if ring == 0 else (c, a, b))


def catmull(p, n):
    out = []
    for i in range(len(p) - 1):
        p0, p1, p2, p3 = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(p[-1])
    return out


def const(rn, rb=None):
    return lambda t, s: (rn, rb if rb is not None else rn)


def taper(r0, r1, flat=1.0):
    return lambda t, s: (r0 + (r1 - r0) * t, (r0 + (r1 - r0) * t) * flat)


def taped(r):
    """Bar tape: ridges every 11 mm along the bar, alternately 0.6 mm proud, so the facets catch the light like a wrap."""
    return lambda t, s: ((r + 0.0006, r + 0.0006) if int(s / 0.011) % 2 else (r, r))


def side(parts, sx):
    """One side of the bar, its hood and lever, and that hand and forearm (sx = +1 right, -1 left)."""
    def X(path):
        return [(sx * x, y, z) for x, y, z in path]

    # Bar: the taped top from the clamp, the ramp forward to the hood, then the drop forward, down and back to the bar end.
    parts.sweep("Tape", X([(0.05, 0, 0), (0.12, 0, 0), (0.165, 0.004, 0), (0.195, 0.028, 0.0), (0.210, 0.068, 0.004),
                           (0.215, 0.105, 0.0), (0.220, 0.132, -0.026), (0.222, 0.138, -0.066), (0.222, 0.116, -0.106),
                           (0.222, 0.076, -0.126), (0.222, 0.020, -0.132), (0.222, -0.035, -0.132)]), taped(0.0125), samples=5)
    # Hood: the rubber over the lever body, rising to a horn at the front.
    parts.sweep("Hood", X([(0.214, 0.066, 0.010), (0.215, 0.100, 0.021), (0.216, 0.135, 0.026), (0.216, 0.158, 0.040),
                           (0.216, 0.166, 0.058)]), lambda t, s: (0.016 + 0.008 * math.sin(math.pi * min(t * 1.4, 1)) - 0.01 * t * t,
                                                                   0.017 - 0.006 * t * t), samples=3)
    # Lever blade, down from under the horn and curving back along the drop.
    parts.sweep("Lever", X([(0.217, 0.160, 0.010), (0.219, 0.166, -0.030), (0.221, 0.160, -0.072), (0.222, 0.146, -0.108),
                            (0.222, 0.132, -0.124)]), const(0.011, 0.0055), up=(0, 1, 0), samples=3)
    # Hand on the hood, its back turned out a little: the glove from the wrist to the knuckles.
    tilt = (0.6 * sx, 0, 0.8)
    parts.sweep("Glove", X([(0.214, -0.012, 0.048), (0.216, 0.040, 0.058), (0.220, 0.090, 0.064), (0.222, 0.112, 0.062)]),
                lambda t, s: (0.019 + 0.006 * math.sin(math.pi * t), 0.024 + 0.015 * min(t * 2.2, 1)), up=tilt, samples=3)
    # Fingers (index inside to little outside): a short glove sleeve past the knuckle (fingerless gloves), then bare over the top of the
    # hood and down its outer side; the index finger reaches over the front to the lever. Each bare finger starts inside its glove
    # sleeve, thinner, so no caps sit coplanar.
    for i in range(4):
        x0 = 0.197 + 0.0165 * i
        r, twist = 0.0082 - 0.0005 * i, math.pi / 6 * (i % 2)  # neighbours turned apart: no coplanar sides where they touch
        start, knuckle = (x0, 0.098, 0.063), (x0 + 0.002, 0.118, 0.071)
        top = (x0 + 0.006, 0.138 - 0.002 * i, 0.067)
        tip = [(max(x0 + 0.008, 0.238), 0.148 - 0.004 * i, 0.042), (max(x0 + 0.010, 0.241), 0.144 - 0.005 * i, 0.014)]
        if i == 0:
            top, tip = (0.205, 0.150, 0.066), [(0.212, 0.172, 0.040), (0.216, 0.177, 0.008)]
        cuff = tuple(k + (t - k) * 0.35 for k, t in zip(knuckle, top))
        inside = tuple(k + (c - k) * 0.4 for k, c in zip(knuckle, cuff))
        parts.sweep("Glove", X([start, knuckle, cuff]), const(r), sides=6, samples=3, twist=twist)
        parts.sweep("Skin", X([inside, cuff, top, *tip]), lambda t, s, r=r: (r * (0.7 if s < 0.004 else 0.94 - 0.16 * t),) * 2,
                    sides=6, samples=3, twist=twist)
    # Thumb, along the inside of the hood.
    parts.sweep("Glove", X([(0.198, 0.010, 0.046), (0.192, 0.050, 0.044), (0.190, 0.082, 0.040)]), const(0.0105), sides=6, samples=3)
    parts.sweep("Skin", X([(0.191, 0.070, 0.042), (0.190, 0.084, 0.040), (0.191, 0.104, 0.034), (0.195, 0.118, 0.028)]),
                lambda t, s: ((0.0075 if s < 0.011 else 0.0098 - 0.0013 * t),) * 2, sides=6, samples=3)
    # Wrist (skin) and the long sleeve back to the elbow, with a white band near the cuff.
    # (The forearms run back nearly level, out toward the elbows: the concept art's framing, where they leave the frame at its bottom
    # corners.)
    parts.sweep("Skin", X([(0.214, 0.002, 0.047), (0.217, -0.035, 0.043), (0.220, -0.062, 0.041)]), const(0.021, 0.026), samples=2)
    arm = [(0.219, -0.056, 0.040), (0.240, -0.150, 0.048), (0.268, -0.245, 0.052), (0.300, -0.340, 0.052)]
    parts.sweep("Jersey", X(arm), lambda t, s: (0.026 + 0.016 * t, 0.031 + 0.016 * t), samples=3)
    parts.sweep("Trim", X([(0.224, -0.080, 0.042), (0.228, -0.098, 0.044)]), const(0.0298, 0.0348), samples=1)


def build():
    parts = Parts()
    # The bar's centre clamp (bare), the stem's clamp round it, the stem back to the steerer, the steerer clamp, spacers and top cap.
    parts.sweep("Bar", [(-0.055, 0, 0), (0.055, 0, 0)], const(0.0159), samples=1)
    parts.sweep("Bar", [(-0.022, 0, 0), (0.022, 0, 0)], const(0.0205), samples=1)
    parts.sweep("Bar", [(0, -0.006, -0.004), (0, -0.060, -0.012), (0, -0.112, -0.020)], const(0.019, 0.017), samples=2)
    parts.sweep("Bar", [(0, -0.112, -0.062), (0, -0.112, 0.004)], const(0.0215), up=(0, 1, 0), samples=1)
    parts.sweep("Hood", [(0, -0.112, -0.095), (0, -0.112, -0.060)], const(0.0195), up=(0, 1, 0), samples=1)
    parts.sweep("Lever", [(0, -0.112, -0.002), (0, -0.112, 0.010)], const(0.0185), up=(0, 1, 0), sides=12, samples=1)
    for sx in (1, -1):
        side(parts, sx)
    return parts


def write(parts):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["authorship"] = "OpenBike original geometry (tools/assets/handlebars.py)."
    mesh = bpy.data.meshes.new("Handlebars")
    verts, faces, mats = [], [], []
    for i, (name, (v, f)) in enumerate(parts.parts.items()):
        base = len(verts)
        verts += [tuple(p) for p in v]
        faces += [tuple(base + k for k in face) for face in f]
        mats += [i] * len(f)
        m = bpy.data.materials.new(name)
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        (r, g, b), rough, metal = MATERIALS[name]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
        bsdf.inputs["Base Color"].default_value = (*lin, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*lin, 1)
        mesh.materials.append(m)
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("material_index", mats)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # outward, per closed tube
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new("Handlebars", mesh)
    scene.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", use_selection=True, export_animations=False,
                              export_cameras=False, export_lights=False, export_yup=True)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    dims = obj.dimensions
    print(f"[handlebars] {GLB.relative_to(ROOT)}: {tris} triangles, {len(mesh.materials)} materials, "
          f"{dims.x:.3f} x {dims.y:.3f} x {dims.z:.3f} m, {GLB.stat().st_size} bytes")
    return obj


def pov(obj, png):
    """A render from about where the game's first-person eye sits, for the review sheet."""
    scene = bpy.context.scene
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    scene.collection.objects.link(cam)
    cam.location = (0, -0.55, 0.40)
    cam.rotation_euler = (math.radians(90 - 33), 0, 0)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(68)
    scene.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("Sky")
    world.color = (0.45, 0.6, 0.85)
    scene.world = world
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.45, 0.6, 0.85)
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.filepath = png
    bpy.ops.render.render(write_still=True)
    print(f"[handlebars] POV render {png}")


if __name__ == "__main__":
    o = write(build())
    if POV:
        pov(o, POV)
