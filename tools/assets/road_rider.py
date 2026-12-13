"""OpenBike road rider. Blender 5.3, metres, X right, Y forward, Z up.
Each moving part has its own pivot. RiderAvatar supplies the live two-link leg pose.
The export is assembled at crank angle zero for inspection outside the game.
"""

from math import sin, cos, tau, pi, sqrt
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Quaternion

OUT = Path(__file__).resolve().parents[2] / "game/assets/models/rider/road-rider.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
COLOURS = dict(
    Kit="ff7a1a",
    Shell="ffffff",
    night="182139",
    seam="303c53",
    rubber="151820",
    rim="333d4a",
    ink="0b1423",
    graphite="485669",
    chrome="c7d5df",
    silver="93a8bc",
    accent="f9442d",
    amber="ffb32a",
    white="f6efe2",
    teal="18b7bd",
    lens="339acc",
    flesh="d4946d",
    skin="e4a67d",
    shade="9c553b",
    hair="392931",
    light="ff3021",
)


def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    vc = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Finish"
    mat.node_tree.links.new(vc.outputs["Color"], shader.inputs["Base Color"])
    return mat


MATS = {key: material(key) for key in ("Bike", "Clothing", "Kit", "Shell")}


def rgb(key):
    def linear(x):
        return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(linear(int(COLOURS[key][i : i + 2], 16) / 255) for i in (0, 2, 4)) + (
        1,
    )


class Part:
    def __init__(self, name, bike=False):
        self.name = name
        self.finish = "Bike" if bike else "Clothing"
        self.points, self.faces, self.colors = [], [], []

    def profile(self, rings, color, wrap=False):
        n = len(rings[0])
        start = len(self.points)
        self.points.extend(p for ring in rings for p in ring)
        for j in range(len(rings) if wrap else len(rings) - 1):
            a, b = start + n * j, start + n * ((j + 1) % len(rings))
            for i in range(n):
                k = (i + 1) % n
                self.faces.append((a + i, a + k, b + k, b + i))
                self.colors.append(color if isinstance(color, str) else color[j])
        if not wrap:
            self.faces.extend(
                [
                    tuple(reversed(range(start, start + n))),
                    tuple(range(len(self.points) - n, len(self.points))),
                ]
            )
            self.colors.extend(
                [color, color] if isinstance(color, str) else [color[0], color[-1]]
            )

    def oval(self, sections, color, n=12):
        # A ring's centre and lateral and fore-aft radii.
        self.profile(
            [
                [
                    (x + rx * cos(a * tau / n), y + ry * sin(a * tau / n), z)
                    for a in range(n)
                ]
                for x, y, z, rx, ry in sections
            ],
            color,
        )

    def egg(self, x, y, z, w, d, h, color, n=10):
        self.oval(
            [
                (x, y, z + h * dz, w * r, d * r)
                for dz, r in [
                    (-0.96, 0.28),
                    (-0.58, 0.81),
                    (0, 1),
                    (0.61, 0.79),
                    (0.96, 0.27),
                ]
            ],
            color,
            n,
        )

    def tube(self, a, b, r, color, tip=None, n=8, width=1):
        axis = (Vector(b) - Vector(a)).normalized()
        u = Vector((1, 0, 0)) if abs(axis.x) < 0.95 else Vector((0, 1, 0))
        u = (u - axis * u.dot(axis)).normalized()
        v = axis.cross(u)
        self.profile(
            [
                [
                    Vector(p)
                    + size * (u * width * cos(i * tau / n) + v * sin(i * tau / n))
                    for i in range(n)
                ]
                for p, size in ((a, r), (b, tip or r))
            ],
            color,
        )

    def box(self, x, y, z, w, d, h, color):
        self.profile(
            [
                [
                    (x + u * w / 2, y + v * d / 2, z + q * h / 2)
                    for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                ]
                for q in (-1, 1)
            ],
            color,
        )

    def ring(self, x, y, z, r, section, color, n=40):
        self.profile(
            [
                [
                    (
                        x + dx,
                        y + (r + dr) * sin(i * tau / n),
                        z + (r + dr) * cos(i * tau / n),
                    )
                    for dx, dr in section
                ]
                for i in range(n)
            ],
            color,
            True,
        )

    def rim(self, x, y, z, r, w, h, color, n=36):
        self.ring(x, y, z, r, [(-w, -h), (-w, h), (w, h), (w, -h)], color, n)

    def build(self, pos=(0, 0, 0), rotation=None):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points, [], self.faces)
        mesh.update()
        assert not mesh.validate(), self.name
        attr = mesh.color_attributes.new(
            name="Finish", type="FLOAT_COLOR", domain="CORNER"
        )
        for poly, key in zip(mesh.polygons, self.colors, strict=True):
            mat = MATS.get(key, MATS[self.finish])
            if mat.name not in mesh.materials:
                mesh.materials.append(mat)
            poly.material_index = mesh.materials.find(mat.name)
            for i in poly.loop_indices:
                attr.data[i].color = rgb(key)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert all(e.is_manifold for e in bm.edges)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = pos
        if rotation is not None:
            obj.rotation_mode = "QUATERNION"
            obj.rotation_quaternion = rotation
        return obj


def wheel(rear):
    m = Part("RearWheel" if rear else "FrontWheel", True)
    m.ring(
        0,
        0,
        0,
        0.321,
        [(0.014 * cos(i * tau / 8), 0.014 * sin(i * tau / 8)) for i in range(8)],
        "rubber",
        56,
    )
    m.ring(
        0,
        0,
        0,
        0.293,
        [
            (-0.011, 0.019),
            (0.011, 0.019),
            (0.014, 0.01),
            (0.008, -0.019),
            (-0.008, -0.019),
            (-0.014, 0.01),
        ],
        "rim",
        56,
    )
    m.rim(0, 0, 0, 0.308, 0.0128, 0.0024, "silver", 56)
    m.tube((-0.052, 0, 0), (0.060, 0, 0), 0.018, "graphite", n=12)
    for s in (-1, 1):
        m.tube((s * 0.025, 0, 0), (s * 0.030, 0, 0), 0.029, "chrome", n=12)
    for j in range(20):
        a = tau * j / 20
        b = a + (-1 if j % 4 < 2 else 1) * 0.39
        m.tube(
            (0.029 * (-1) ** j, 0.022 * sin(b), 0.022 * cos(b)),
            (0, 0.283 * sin(a), 0.283 * cos(a)),
            0.00165,
            "silver",
            n=4,
        )
        if j % 5 == 0:
            m.tube(
                (-0.005, 0.285 * sin(a), 0.285 * cos(a)),
                (0.005, 0.299 * sin(a + 0.04), 0.299 * cos(a + 0.04)),
                0.0045,
                "white",
                n=5,
            )
    # Disc rotor and six swept webs.
    m.rim(-0.038, 0, 0, 0.071, 0.002, 0.007, "silver", 28)
    for j in range(6):
        a = j * tau / 6
        m.tube(
            (-0.038, 0.011 * sin(a), 0.011 * cos(a)),
            (-0.038, 0.071 * sin(a + 0.34), 0.071 * cos(a + 0.34)),
            0.005,
            "silver",
            n=5,
        )
    if rear:
        for j in range(5):
            x = 0.032 + j * 0.005
            m.tube(
                (x, 0, 0),
                (x + 0.0025, 0, 0),
                0.055 - 0.006 * j,
                "silver" if j % 2 else "graphite",
                n=18,
            )
    m.build((0, -0.42 if rear else 0.60, 0.335))


def chassis():
    m = Part("Chassis", True)
    bb = (0, 0, 0.28)
    m.tube((-0.066, 0, 0.28), (0.066, 0, 0.28), 0.031, "rim", n=12)
    m.tube(bb, (0, -0.116, 0.794), 0.034, "accent", 0.027, width=0.63)
    m.tube((0, -0.115, 0.784), (0, 0.438, 0.849), 0.021, "night", 0.032, width=0.78)
    m.tube((0, -0.109, 0.801), (0, 0.407, 0.859), 0.009, "accent", 0.013)
    m.tube(bb, (0, 0.465, 0.709), 0.044, "accent", 0.032, width=0.68)
    m.tube((0, 0.431, 0.871), (0, 0.478, 0.66), 0.034, "night", 0.029, width=0.74)
    for s in (-1, 1):
        x = s * 0.045
        m.tube(
            (s * 0.014, -0.096, 0.71),
            (s * 0.04825, -0.42, 0.335),
            0.014,
            "night",
            0.011,
            width=0.61,
        )
        m.tube(
            (s * 0.018, 0, 0.278),
            (s * 0.053, -0.42, 0.335),
            0.018,
            "accent",
            0.009,
            width=0.72,
        )
        m.tube(
            (s * 0.015, 0.467, 0.667),
            (x, 0.548, 0.438),
            0.022,
            "accent",
            0.017,
            width=0.65,
        )
        m.tube(
            (x, 0.542, 0.45), (s * 0.05, 0.60, 0.335), 0.017, "night", 0.012, width=0.73
        )
        for j in range(3):
            t = 0.26 + 0.052 * j
            m.tube(
                (s * 0.023, t, t + 0.276),
                (s * 0.024, t + 0.016, t + 0.292),
                0.008,
                "white",
                n=4,
            )
    # Seatpost, saddle rails, shaped saddle and tail light.
    m.tube((0, -0.11, 0.773), (0, -0.146, 0.893), 0.019, "rim")
    for s in (-1, 1):
        m.tube((0, -0.146, 0.864), (s * 0.041, -0.207, 0.921), 0.006, "silver", n=5)
    m.egg(0, -0.17, 0.915, 0.084, 0.099, 0.029, "rubber")
    m.egg(0, -0.075, 0.91, 0.032, 0.089, 0.021, "night")
    m.box(0, -0.175, 0.839, 0.048, 0.043, 0.048, "ink")
    m.box(0, -0.198, 0.84, 0.037, 0.012, 0.028, "light")
    m.tube((0, 0.432, 0.836), (0, 0.41, 0.94), 0.018, "rubber")
    m.tube((0, 0.414, 0.922), (0, 0.51, 0.93), 0.016, "graphite")
    m.tube((-0.19, 0.51, 0.93), (0.19, 0.51, 0.93), 0.014, "ink")
    m.box(0, 0.545, 0.955, 0.066, 0.089, 0.023, "rim")
    m.box(0, 0.546, 0.968, 0.051, 0.071, 0.007, "lens")
    for s in (-1, 1):
        x = s * 0.2
        pts = [
            (s * 0.17, 0.51, 0.93),
            (x, 0.536, 0.924),
            (x, 0.594, 0.904),
            (x, 0.616, 0.861),
            (x, 0.604, 0.823),
            (x, 0.552, 0.794),
            (x, 0.464, 0.788),
        ]
        for a, b in zip(pts, pts[1:]):
            m.tube(a, b, 0.016, "rubber")
        m.tube((x, 0.582, 0.886), (x, 0.621, 0.987), 0.024, "ink", 0.017)
        m.tube((x, 0.616, 0.947), (x, 0.644, 0.852), 0.008, "silver", 0.006)
        for j in range(4):
            m.tube(
                (x, 0.471 + j * 0.016, 0.79),
                (x, 0.476 + j * 0.016, 0.79),
                0.0195,
                "graphite",
                n=11,
            )
    # Chain, jockey wheels and derailleur cage on the drive side.
    path = [
        (0.048, 0.002, 0.383),
        (0.04825, -0.422, 0.368),
        (0.04825, -0.45, 0.328),
        (0.04825, -0.401, 0.279),
        (0.048, -0.366, 0.199),
        (0.048, 0, 0.181),
    ]
    for a, b in zip(path, path[1:]):
        m.tube(a, b, 0.0031, "chrome", n=7)
    for y, z in ((-0.408, 0.28), (-0.366, 0.21)):
        m.tube((0.028, y, z), (0.064, y, z), 0.019, "rubber")
    m.tube((0.066, -0.42, 0.335), (0.065, -0.359, 0.203), 0.007, "rim")
    # Bottle and two cage bands.
    m.oval(
        [
            (0, 0.126, z, r, r)
            for z, r in (
                (0.461, 0.032),
                (0.476, 0.038),
                (0.597, 0.038),
                (0.62, 0.029),
                (0.64, 0.034),
                (0.651, 0.029),
                (0.658, 0.016),
                (0.675, 0.012),
            )
        ],
        ["ink", "white", "accent", "white", "ink", "rubber", "rubber"],
    )
    for z in (0.49, 0.553):
        m.tube((0, 0.126, z), (0, 0.126, z + 0.012), 0.04, "night", n=12)
        m.tube((0, 0.154, z), (0, z - 0.274, z), 0.008, "night")
    m.build()


def torso():
    m = Part("Torso")

    # Section normal follows the hips-to-shoulder line. Positive depth is toward the spine.
    def back(x, t, d):
        return (x, -0.12 + 0.8 * t - 0.6 * d, 1.025 + 0.6 * t + 0.8 * d)

    rings = [
        (-0.092, 0.105, 0.082),
        (-0.04, 0.15, 0.116),
        (0.042, 0.157, 0.129),
        (0.096, 0.153, 0.122),
        (0.127, 0.147, 0.119),
        (0.144, 0.147, 0.119),
        (0.163, 0.149, 0.12),
        (0.29, 0.16, 0.13),
        (0.351, 0.182, 0.143),
        (0.365, 0.185, 0.144),
        (0.396, 0.193, 0.14),
        (0.467, 0.206, 0.122),
        (0.502, 0.197, 0.11),
        (0.531, 0.14, 0.095),
        (0.547, 0.08, 0.073),
        (0.561, 0.078, 0.073),
    ]
    m.profile(
        [
            [back(w * cos(tau * k / 20), t, -d * sin(tau * k / 20)) for k in range(20)]
            for t, w, d in rings
        ],
        [
            "night",
            "night",
            "night",
            "seam",
            "night",
            "white",
            "Kit",
            "Kit",
            "white",
            "night",
            "Kit",
            "Kit",
            "Kit",
            "Kit",
            "night",
        ],
    )
    # Raised three-pocket panel, contrast piping and a double chevron across the shoulders.
    for i in (-1, 0, 1):
        x = i * 0.082
        d = 0.123 - abs(i) * 0.02
        m.profile(
            [
                [
                    back(x + u * 0.039, t, depth + v * 0.014)
                    for u, v in ((1, -1), (-1, -1), (-1, 1), (1, 1))
                ]
                for t, depth in (
                    (0.132, d - 0.016),
                    (0.169, d),
                    (0.266, d + 0.005),
                    (0.278, d + 0.004),
                )
            ],
            ["night", "seam", "white"],
        )
        m.tube(
            back(x - 0.024, 0.231, d + 0.019),
            back(x + 0.024, 0.231, d + 0.019),
            0.003,
            "silver",
            n=4,
        )
    for s in (-1, 1):
        for t, c in ((0.427, "white"), (0.459, "night")):
            m.tube(back(0, t, 0.132), back(s * 0.119, t + 0.024, 0.093), 0.012, c, n=5)
        m.tube(
            back(s * 0.135, 0.148, 0.046), back(s * 0.172, 0.375, 0.055), 0.012, "night"
        )
    # Neck and face facing along the road.
    m.tube((0, 0.258, 1.326), (0, 0.384, 1.443), 0.079, "flesh", 0.063, n=12)
    m.oval(
        [
            (0, 0.435, 1.345, 0.04, 0.044),
            (0, 0.42, 1.369, 0.069, 0.071),
            (0, 0.401, 1.409, 0.087, 0.092),
            (0, 0.399, 1.464, 0.091, 0.107),
            (0, 0.395, 1.525, 0.086, 0.086),
            (0, 0.392, 1.565, 0.054, 0.063),
        ],
        "skin",
        16,
    )
    m.egg(0, 0.496, 1.42, 0.019, 0.023, 0.025, "flesh")
    m.tube((-0.022, 0.494, 1.389), (0.022, 0.494, 1.389), 0.003, "shade")
    m.egg(0, 0.346, 1.477, 0.091, 0.075, 0.089, "hair", 14)
    m.egg(0, 0.474, 1.456, 0.104, 0.044, 0.037, "ink", 16)
    for s in (-1, 1):
        m.egg(s * 0.048, 0.492, 1.455, 0.052, 0.029, 0.032, "lens")
        m.tube(
            (s * 0.025, 0.518, 1.463), (s * 0.068, 0.515, 1.47), 0.003, "chrome", n=5
        )
        m.tube((s * 0.085, 0.478, 1.464), (s * 0.093, 0.36, 1.455), 0.007, "night")
        m.egg(s * 0.088, 0.379, 1.427, 0.015, 0.019, 0.027, "flesh", 8)
        m.tube(
            (s * 0.093, 0.428, 1.501), (s * 0.052, 0.43, 1.352), 0.006, "rubber", n=6
        )
        m.tube((s * 0.091, 0.32, 1.493), (s * 0.06, 0.428, 1.361), 0.006, "rubber", n=6)
    # Vented road helmet, swept ribs over a dark cradle.
    m.oval(
        [
            (0, 0.343, 1.455, 0.076, 0.081),
            (0, 0.377, 1.498, 0.111, 0.149),
            (0, 0.382, 1.524, 0.116, 0.151),
            (0, 0.38, 1.572, 0.101, 0.129),
            (0, 0.38, 1.596, 0.078, 0.094),
            (0, 0.378, 1.608, 0.034, 0.057),
        ],
        ["rubber", "Shell", "Shell", "Shell", "Shell"],
        18,
    )
    # The slots follow the changing curvature of each shell ring all the way
    # from the back of the head to the brow. Small lips define the air channels.
    for j in (-2, -1, 0, 1, 2):
        for side in (-1, 1):
            slots = []
            for z, y, w, d, r in [
                (1.502, 0.377, 0.111, 0.149, 0.005),
                (1.525, 0.382, 0.116, 0.151, 0.011),
                (1.57, 0.38, 0.102, 0.13, 0.009),
                (1.596, 0.38, 0.078, 0.094, 0.007),
                (1.604, 0.378, 0.056, 0.069, 0.004),
            ]:
                x = j * w * 0.351
                slots.append(
                    [
                        (
                            x + u * r,
                            y + side * ((d + depth) * sqrt(1 - ((x + u * r) / w) ** 2)),
                            z,
                        )
                        for u, depth in [
                            (-1, -0.011),
                            (-1, 0.007),
                            (1, 0.007),
                            (1, -0.011),
                        ]
                    ]
                )
            m.profile(slots, "ink")
    for s in (-1, 1):
        m.egg(s * 0.11, 0.383, 1.531, 0.009, 0.061, 0.016, "night")
        m.egg(s * 0.103, 0.374, 1.554, 0.009, 0.052, 0.008, "night")
        m.tube(
            (s * 0.111, 0.363, 1.506), (s * 0.107, 0.423, 1.507), 0.005, "accent", n=6
        )
    m.box(0, 0.252, 1.489, 0.066, 0.021, 0.019, "ink")
    m.box(0, 0.241, 1.488, 0.035, 0.008, 0.011, "accent")
    for s in (-1, 1):
        # Arms bend out around the knees and terminate at the brake hoods.
        sh = (s * 0.168, 0.26, 1.305)
        elbow = (s * 0.232, 0.365, 1.05)
        hand = (s * 0.20, 0.591, 0.961)
        m.egg(*sh, 0.077, 0.09, 0.083, "Kit", 12)

        def blend(a, b, t):
            return Vector(a).lerp(Vector(b), t)

        for a, b, r, t, c in [
            (0, 0.43, 0.073, 0.066, "Kit"),
            (0.425, 0.529, 0.0665, 0.064, "night"),
            (0.526, 0.583, 0.065, 0.062, "white"),
            (0.58, 1, 0.062, 0.041, "skin"),
        ]:
            m.tube(blend(sh, elbow, a), blend(sh, elbow, b), r, c, t, n=12)
        m.egg(*elbow, 0.044, 0.047, 0.045, "flesh")
        m.tube(elbow, blend(elbow, hand, 0.28), 0.042, "skin", 0.05, n=10)
        m.tube(blend(elbow, hand, 0.269), hand, 0.05, "skin", 0.029, n=10)
        m.tube(
            blend(elbow, hand, 0.773), blend(elbow, hand, 0.882), 0.037, "night", 0.035
        )
        if s < 0:
            m.box(-0.222, 0.552, 1.004, 0.037, 0.045, 0.021, "graphite")
            m.box(-0.222, 0.553, 1.017, 0.03, 0.034, 0.009, "teal")
        m.egg(*hand, 0.039, 0.055, 0.042, "night")
        m.tube((s * 0.218, 0.569, 0.993), (s * 0.218, 0.61, 0.987), 0.007, "white")
        for i in range(4):
            m.egg(
                s * 0.215,
                0.607 + i * 0.008,
                0.965 - i * 0.012,
                0.024,
                0.025,
                0.011,
                "flesh",
                7,
            )
    m.build()


def leg(s):
    suffix = "R" if s > 0 else "L"
    angle = 0 if s > 0 else pi
    pedal = Vector((s * 0.104, 0.17 * sin(angle), 0.28 + 0.17 * cos(angle)))
    hip = Vector((s * 0.104, -0.12, 1.02))
    ankle = pedal + Vector((0, -0.076, 0.095))
    d = ankle - hip
    h = sqrt(0.44**2 - d.length_squared / 4)
    knee = hip + 0.5 * d + Vector((0, -d.z, d.y)).normalized() * h

    def segment(name, a, b, sections, colors):
        m = Part(name + suffix)
        m.oval([(0, offset, z, rx, ry) for z, rx, ry, offset in sections], colors, 14)
        if name == "Quad":
            m.tube(
                (s * 0.077, 0.024, 0.071),
                (s * 0.065, 0.02, 0.252),
                0.009,
                "seam",
                0.007,
            )
            for j in range(3):
                m.tube(
                    (s * 0.065, 0.009, 0.203 + 0.019 * j),
                    (s * 0.057, 0.036, 0.19 + 0.019 * j),
                    0.005,
                    "white" if j == 0 else "Kit",
                    n=5,
                )
        if name == "Calf":
            m.tube(
                (s * 0.041, 0.006, 0.318),
                (s * 0.035, 0.002, 0.391),
                0.006,
                "night",
                n=6,
            )
        m.build(a, Vector((0, 0, 1)).rotation_difference(b - a))

    segment(
        "Quad",
        hip,
        knee,
        [
            (-0.062, 0.041, 0.055, 0),
            (-0.029, 0.069, 0.089, 0),
            (0.059, 0.083, 0.104, 0.004),
            (0.151, 0.082, 0.09, 0.001),
            (0.253, 0.068, 0.082, -0.002),
            (0.268, 0.067, 0.08, -0.002),
            (0.286, 0.064, 0.076, -0.003),
            (0.299, 0.063, 0.074, -0.003),
            (0.359, 0.055, 0.065, -0.007),
            (0.416, 0.052, 0.055, -0.004),
            (0.45, 0.047, 0.054, -0.004),
            (0.481, 0.031, 0.036, 0),
        ],
        [
            "night",
            "night",
            "night",
            "night",
            "Kit",
            "night",
            "white",
            "skin",
            "skin",
            "skin",
            "flesh",
        ],
    )
    segment(
        "Calf",
        knee,
        ankle,
        [
            (-0.039, 0.034, 0.037, 0),
            (0, 0.049, 0.052, 0),
            (0.063, 0.05, 0.051, 0.003),
            (0.13, 0.056, 0.064, 0.014),
            (0.196, 0.051, 0.059, 0.013),
            (0.26, 0.041, 0.045, 0.009),
            (0.279, 0.043, 0.044, 0.008),
            (0.292, 0.042, 0.043, 0.007),
            (0.381, 0.035, 0.037, 0),
            (0.441, 0.033, 0.042, 0),
            (0.482, 0.024, 0.029, 0),
        ],
        [
            "flesh",
            "skin",
            "skin",
            "skin",
            "skin",
            "night",
            "Kit",
            "white",
            "white",
            "white",
        ],
    )
    m = Part("Shoe" + suffix)
    m.oval(
        [
            (0, -0.044, z, w, d)
            for z, w, d in (
                (0.009, 0.041, 0.118),
                (0.024, 0.05, 0.134),
                (0.041, 0.052, 0.135),
                (0.066, 0.047, 0.121),
                (0.089, 0.041, 0.065),
            )
        ],
        ["rubber", "night", "white", "white"],
        14,
    )
    m.box(0, -0.006, 0.007, 0.071, 0.074, 0.022, "graphite")
    m.egg(0, -0.148, 0.058, 0.036, 0.033, 0.033, "night")
    m.box(0, -0.172, 0.057, 0.047, 0.012, 0.022, "accent")
    for j in range(2):
        m.tube(
            (-0.033, 0.017 - j * 0.037, 0.075 + j * 0.011),
            (0.034, 0.017 - j * 0.037, 0.075 + j * 0.011),
            0.009,
            "night",
            n=6,
        )
        m.egg(
            s * 0.033,
            0.017 - j * 0.037,
            0.078 + j * 0.012,
            0.014,
            0.014,
            0.01,
            "chrome",
            8,
        )
    m.build(pedal)
    m = Part("Crank" + suffix, True)
    m.tube((s * 0.065, 0, 0), (s * 0.07, 0, 0.17), 0.019, "graphite", 0.012, width=0.63)
    m.tube((s * 0.062, 0, 0.17), (s * 0.124, 0, 0.17), 0.009, "silver")
    if s > 0:
        m.rim(0.048, 0, 0, 0.095, 0.005, 0.008, "rubber", 40)
        m.rim(0.046, 0, 0, 0.075, 0.004, 0.004, "graphite", 32)
        for j in range(5):
            a = tau * j / 5
            m.tube(
                (0.051, 0, 0),
                (0.049, 0.095 * sin(a), 0.095 * cos(a)),
                0.011,
                "rim",
                0.007,
                n=6,
            )
    m.build((0, 0, 0.28), Quaternion((1, 0, 0), -angle))


chassis()
wheel(False)
wheel(True)
torso()
leg(1)
leg(-1)
tris = sum(len(obj.data.loop_triangles) for obj in bpy.context.scene.objects)
print(f"Road rider: {tris} triangles")
assert tris <= 30000
bpy.ops.export_scene.gltf(
    filepath=str(OUT),
    export_yup=True,
    export_animations=False,
    export_vertex_color="ACTIVE",
)
