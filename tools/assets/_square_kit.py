"""Shared geometry for the Trafalgar Square landmarks (trafalgar.py, trafalgar_buildings.py), in Blender 5.3.

Each asset is one Batch of closed solids, finished as one mesh per material (Portland Stone, London Finish, London Glazing and, for the
fountains, water: one draw each), every face carrying its art-bible tone in the `Finish` vertex colour (linear), as admiralty.py does.
Geometry is authored in a Frame (metres along a local x axis and y axis, metres OD up) and stored as metres east and north of the
asset's HeritageDressing site, so the GLB keeps the terrain datum. Ground heights come from the game's own chunk terrain, so every
footing reaches the ground the game draws.
"""
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector, geometry

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "game/world_data/london_p1"
OUT = ROOT / "game/assets/models/landmarks"
SOURCE = ROOT / "content/landmarks"

STONE, FINISH, GLAZING, WATER = "Portland Stone", "London Finish", "London Glazing", "water"
MATERIALS = {STONE: (.87, 0), FINISH: (.81, .06), GLAZING: (.33, .08), WATER: (.1, 0)}   # roughness, metallic (art bible section 3)
# Art bible section 2: Portland #ebddc4 and its shades at 0.78 in linear light (as Admiralty Arch), the granite of the column's steps
# a cooler grey of the same value, Bath stone (Canada House) warmer; slate, lead, cast iron, bronze, gilt, the frontage kit's glass
# and sashes, the lamps' lantern glass, red brick.
TONES = {
    "Limestone": (STONE, "d3c6af"), "Limestone Warm": (STONE, "cdbea5"), "Limestone Pale": (STONE, "d6cbb7"),
    "Limestone Trim": (STONE, "d9d0be"), "Limestone Shade": (STONE, "bdaf97"), "Soffit": (STONE, "ab9e86"),
    "Recess": (STONE, "897f6e"), "Granite": (STONE, "c2bbb0"), "Granite Shade": (STONE, "a59e94"), "Bath Stone": (STONE, "d4c19c"),
    "Bath Shade": (STONE, "b9a582"), "Paving": (STONE, "e7c9ae"),
    "Window Sash": (FINISH, "eee5d3"), "Lead": (FINISH, "b0aeb7"), "Slate": (FINISH, "897f80"), "Roof Slate": (FINISH, "5c6370"), "Iron": (FINISH, "1c1b20"),
    "Bronze": (FINISH, "59504e"), "Bronze Light": (FINISH, "6b605c"), "Brick": (FINISH, "cd673d"), "Door": (FINISH, "3a302c"),
    "Glass Dark": (FINISH, "4a5f70"),   # glass in a two-material building (no London Glazing draw)
    "Window Glass": (GLAZING, "526b7e"), "Gilt": (GLAZING, "d9a52a"), "Lantern Glass": (GLAZING, "d6c9a2"),
    "Spray": (GLAZING, "e6eef0"), "Water": (WATER, "4e9eaf"),
}


def linear(x):
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4


class Frame:
    """A local frame: origin at BNG (e, n), its +x axis turned angle degrees anticlockwise from east (+y is +x turned a further 90)."""
    def __init__(self, e, n, angle):
        self.e, self.n, self.a = e, n, math.radians(angle)
        self.c, self.s = math.cos(self.a), math.sin(self.a)

    def bng(self, x, y):
        return self.e + x * self.c - y * self.s, self.n + x * self.s + y * self.c

    def local(self, e, n):
        de, dn = e - self.e, n - self.n
        return de * self.c + dn * self.s, -de * self.s + dn * self.c


class Terrain:
    """The game's chunk terrain (bilinear on terrain.r32, as the game samples it)."""
    def __init__(self):
        self.chunks = {}

    def __call__(self, e, n):
        key = math.floor(e / 500), math.floor(n / 500)
        if key not in self.chunks:
            folder = DATA / f"chunks/{key[0]}_{key[1]}"
            info = json.loads((folder / "world.json").read_text(encoding="utf-8"))["terrain"]
            raw = (folder / info["file"]).read_bytes()
            self.chunks[key] = info, struct.unpack(f"<{len(raw) // 4}f", raw)
        info, values = self.chunks[key]
        x = min(info["cols"] - 1.00001, max(0, (e - info["e0"]) / info["cell_m"]))
        y = min(info["rows"] - 1.00001, max(0, (n - info["n0"]) / info["cell_m"]))
        ix, iy, fx, fy, cols = int(x), int(y), x - int(x), y - int(y), info["cols"]
        a = values[iy * cols + ix] * (1 - fx) + values[iy * cols + ix + 1] * fx
        b = values[(iy + 1) * cols + ix] * (1 - fx) + values[(iy + 1) * cols + ix + 1] * fx
        return a * (1 - fy) + b * fy


TERRAIN = Terrain()


def offset(poly, d):
    """A closed anticlockwise polygon grown outward by d (mitred corners); d a number, or a list with one per edge (edge i from point i to
    point i + 1), each corner where its two edges' offset lines meet (the mean of the two where they run nearly straight on)."""
    ds = list(d) if isinstance(d, (list, tuple)) else [d] * len(poly)
    out = []
    for i, p in enumerate(poly):
        a, b = Vector(poly[i - 1]), Vector(poly[(i + 1) % len(poly)])
        p = Vector(p)
        e1, e2 = (p - a).normalized(), (b - p).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        d1, d2 = ds[i - 1], ds[i]
        det = n1.x * n2.y - n1.y * n2.x
        if d1 == d2 or abs(det) < .2:
            out.append(tuple(p + (n1 + n2) * ((d1 + d2) / 2 / (1 + n1.dot(n2)))))
        else:
            out.append(tuple(p + Vector(((d1 * n2.y - n1.y * d2) / det, (n1.x * d2 - n2.x * d1) / det))))
    return out


def ring(cx, cy, r, sides, phase=0.0):
    return [(cx + r * math.cos(phase + i * math.tau / sides), cy + r * math.sin(phase + i * math.tau / sides)) for i in range(sides)]


class Batch:
    def __init__(self, name, site, frame):
        self.name, self.site, self.frame = name, site, frame
        self.parts = defaultdict(lambda: ([], []))
        self.objects = []

    # ---- low level -------------------------------------------------------------------------------------------------------------
    def mesh(self, vertices, faces, tone):
        """Vertices in frame coordinates (x, y, metres OD); faces anticlockwise seen from outside."""
        verts, polys = self.parts[tone]
        start = len(verts)
        for x, y, z in vertices:
            e, n = self.frame.bng(x, y)
            verts.append((e - self.site[0], n - self.site[1], z))
        polys.extend(tuple(start + i for i in f) for f in faces)

    def ground(self, x, y):
        return TERRAIN(*self.frame.bng(x, y))

    def lowest(self, poly, step=1.5):
        """The lowest game terrain under a frame polygon (its corners, edges and a grid inside)."""
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        pts = list(poly)
        for i, a in enumerate(poly):
            b = poly[(i + 1) % len(poly)]
            k = max(1, int(math.dist(a, b) / step))
            pts += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
        x = min(xs)
        while x < max(xs):
            y = min(ys)
            while y < max(ys):
                pts.append((x, y))
                y += step
            x += step
        return min(self.ground(*p) for p in pts)

    # ---- solids ------------------------------------------------------------------------------------------------------------------
    def prism(self, poly, z0, z1, tone, top=None):
        """A vertical prism on an anticlockwise polygon, from z0 to z1 (top: per-vertex top heights instead)."""
        n = len(poly)
        tops = top or [z1] * n
        verts = [(x, y, z0) for x, y in poly] + [(x, y, t) for (x, y), t in zip(poly, tops)]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        tris = geometry.tessellate_polygon([[Vector((x, y, 0)) for x, y in poly]])
        for a, b, c in tris:
            # tessellate_polygon's winding follows the input; force anticlockwise for the top
            pa, pb, pc = poly[a], poly[b], poly[c]
            if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) < 0:
                b, c = c, b
            faces.append((n + a, n + b, n + c))
            faces.append((c, b, a))
        self.mesh(verts, faces, tone)

    def box(self, x0, x1, y0, y1, z0, z1, tone):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, tone)

    def obox(self, cx, cy, z0, z1, hx, hy, yaw, tone):
        """A box centred on (cx, cy), half sizes hx, hy, turned yaw radians anticlockwise."""
        c, s = math.cos(yaw), math.sin(yaw)
        self.prism([(cx + a * c - b * s, cy + a * s + b * c) for a, b in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))], z0, z1, tone)

    def lathe(self, cx, cy, profile, tone, sides=16, phase=0.0, flutes=0, depth=0.0):
        """A solid of revolution about the vertical through (cx, cy): profile [(r, z)] from bottom to top; r = 0 at an end closes it
        with a pole, else a flat cap. flutes: so many flutes cut depth (a fraction of r) into every ring (a fluted shaft)."""
        count = flutes * 2 if flutes else sides
        verts, faces, rings = [], [], []
        for r, z in profile:
            if r <= 1e-6:
                rings.append(len(verts))
                verts.append((cx, cy, z))
                continue
            rings.append(len(verts))
            for i in range(count):
                rr = r * (1 - depth) if flutes and i % 2 else r
                a = phase + i * math.tau / count
                verts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
        for k in range(len(profile) - 1):
            a0, a1 = rings[k], rings[k + 1]
            pole0, pole1 = profile[k][0] <= 1e-6, profile[k + 1][0] <= 1e-6
            for i in range(count):
                j = (i + 1) % count
                if pole0 and not pole1:
                    faces.append((a0, a1 + j, a1 + i))
                elif pole1 and not pole0:
                    faces.append((a0 + i, a0 + j, a1))
                elif not pole0 and not pole1:
                    faces.append((a0 + i, a0 + j, a1 + j, a1 + i))
        if profile[0][0] > 1e-6:
            faces.append(tuple(rings[0] + i for i in reversed(range(count))))
        if profile[-1][0] > 1e-6:
            faces.append(tuple(rings[-1] + i for i in range(count)))
        self.mesh(verts, faces, tone)

    def ellipsoid(self, cx, cy, cz, rx, ry, rz, tone, yaw=0.0, segments=8, rings_=5):
        c, s = math.cos(yaw), math.sin(yaw)
        verts = [(cx, cy, cz - rz)]
        for k in range(1, rings_):
            phi = -math.pi / 2 + k * math.pi / rings_
            for i in range(segments):
                t = i * math.tau / segments
                x, y = rx * math.cos(phi) * math.cos(t), ry * math.cos(phi) * math.sin(t)
                verts.append((cx + x * c - y * s, cy + x * s + y * c, cz + rz * math.sin(phi)))
        verts.append((cx, cy, cz + rz))
        top = len(verts) - 1
        faces = [(0, 1 + (i + 1) % segments, 1 + i) for i in range(segments)]
        for k in range(rings_ - 2):
            a, b = 1 + k * segments, 1 + (k + 1) * segments
            faces += [(a + i, a + (i + 1) % segments, b + (i + 1) % segments, b + i) for i in range(segments)]
        a = 1 + (rings_ - 2) * segments
        faces += [(a + i, a + (i + 1) % segments, top) for i in range(segments)]
        self.mesh(verts, faces, tone)

    def beam(self, a, b, w, d, tone):
        """A square-section bar from point a to point b (frame coordinates), w wide and d deep."""
        a, b = Vector(a), Vector(b)
        axis = b - a
        side = axis.cross(Vector((0, 0, 1)))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(axis.normalized())
        verts = [tuple(p + side * s * w / 2 + up * t * d / 2) for p in (a, b) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        # (side, up, axis) is a left-handed frame, so the box's faces are listed reversed
        self.mesh(verts, [f[::-1] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))], tone)

    def ribbon(self, points, half, bottoms, tops, tone):
        """A wall along a polyline of frame points, half wide each side, with a bottom and top height at every point."""
        n = len(points)
        left, right = [], []
        for i, p in enumerate(points):
            p = Vector(p)
            d0 = (p - Vector(points[i - 1])).normalized() if i else None
            d1 = (Vector(points[i + 1]) - p).normalized() if i + 1 < n else None
            d = (d0 + d1).normalized() if d0 and d1 else (d0 or d1)
            normal = Vector((-d.y, d.x))
            scale = 1 / max(.3, normal.dot(Vector((-(d1 or d0).y, (d1 or d0).x))))
            left.append(tuple(p + normal * half * scale))
            right.append(tuple(p - normal * half * scale))
        verts = ([(x, y, z) for (x, y), z in zip(left, bottoms)] + [(x, y, z) for (x, y), z in zip(right, bottoms)]
                 + [(x, y, z) for (x, y), z in zip(left, tops)] + [(x, y, z) for (x, y), z in zip(right, tops)])
        L0, R0, L1, R1 = 0, n, 2 * n, 3 * n
        faces = []
        for i in range(n - 1):
            j = i + 1
            faces += [(L0 + i, L1 + i, L1 + j, L0 + j),    # left side
                      (R0 + i, R0 + j, R1 + j, R1 + i),    # right side
                      (L1 + i, R1 + i, R1 + j, L1 + j),    # top
                      (L0 + i, L0 + j, R0 + j, R0 + i)]    # bottom
        faces += [(L0, R0, R1, L1), (L0 + n - 1, L1 + n - 1, R1 + n - 1, R0 + n - 1)]
        self.mesh(verts, faces, tone)

    def annulus(self, poly, inner, outer, z0, z1, tone):
        """A closed wall round an anticlockwise loop: from the loop grown by inner (negative: inside) to the loop grown by outer (each a
        number or one per edge, as offset)."""
        a, b = offset(poly, outer), offset(poly, inner)
        n = len(poly)
        verts = [(x, y, z0) for x, y in a] + [(x, y, z0) for x, y in b] + [(x, y, z1) for x, y in a] + [(x, y, z1) for x, y in b]
        O0, I0, O1, I1 = 0, n, 2 * n, 3 * n
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces += [(O0 + i, O0 + j, O1 + j, O1 + i), (I0 + j, I0 + i, I1 + i, I1 + j),
                      (O1 + i, O1 + j, I1 + j, I1 + i), (O0 + j, O0 + i, I0 + i, I0 + j)]
        self.mesh(verts, faces, tone)

    def sheet(self, poly, z, tone):
        """An open horizontal surface (water) on an anticlockwise polygon."""
        verts = [(x, y, z) for x, y in poly]
        faces = []
        for a, b, c in geometry.tessellate_polygon([[Vector((x, y, 0)) for x, y in poly]]):
            pa, pb, pc = poly[a], poly[b], poly[c]
            faces.append((a, b, c) if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) > 0 else (a, c, b))
        self.mesh(verts, faces, tone)

    def relief(self, cx, cy, normal, width, z0, z1, depth_at, tone, res=(30, 30), base=.05, sunk=.04):
        """A low relief: a heightfield standing out from a wall face whose plane passes through (cx, cy) facing `normal` (frame xy),
        width wide from z0 to z1; depth_at(s, t) in metres, s across from the viewer's left (-1) to right (1), t from bottom (0) to
        top (1). Its rim dips sunk into the wall, so the open surface meets the wall all round."""
        nx, ny = normal
        sx, sy = -ny, nx
        cols, rows = res
        verts = []
        for j in range(rows + 1):
            t = j / rows
            for i in range(cols + 1):
                s = i / cols * 2 - 1
                rim = i in (0, cols) or j in (0, rows)
                d = -sunk if rim else base + depth_at(s, t)
                verts.append((cx + sx * s * width / 2 + nx * d, cy + sy * s * width / 2 + ny * d, z0 + (z1 - z0) * t))
        faces = []
        for j in range(rows):
            for i in range(cols):
                a = j * (cols + 1) + i
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        self.mesh(verts, faces, tone)

    # ---- output ------------------------------------------------------------------------------------------------------------------
    def finish(self):
        """One mesh per material, each face's tone in the `Finish` attribute (linear)."""
        groups = defaultdict(lambda: ([], [], []))
        for tone, (vertices, faces) in self.parts.items():
            material, hexcode = TONES[tone]
            verts, polys, colours = groups[material]
            start = len(verts)
            verts.extend(vertices)
            polys.extend(tuple(start + i for i in f) for f in faces)
            colours.extend([tuple(linear(int(hexcode[i:i + 2], 16) / 255) for i in (0, 2, 4))] * len(faces))
        collection = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(collection)
        for material, (verts, polys, colours) in sorted(groups.items()):
            assert all(math.isfinite(x) for v in verts for x in v), material
            mesh = bpy.data.meshes.new(f"{self.name}_{material}")
            mesh.from_pydata(verts, [], polys)
            mesh.materials.append(MATERIAL_BLOCKS[material])
            finish = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
            for polygon, colour in zip(mesh.polygons, colours):
                for li in polygon.loop_indices:
                    finish.data[li].color = (*colour, 1)
            if material == WATER:   # the water shader's ripples are laid out in metres
                uv = mesh.uv_layers.new(name="Metres")
                for loop in mesh.loops:
                    p = mesh.vertices[loop.vertex_index].co
                    uv.data[loop.index].uv = p.x, p.y
            mesh.validate()
            mesh.update()
            obj = bpy.data.objects.new(mesh.name, mesh)
            collection.objects.link(obj)
            self.objects.append(obj)

    def triangles(self):
        return sum(len(p.vertices) - 2 for o in self.objects for p in o.data.polygons)


MATERIAL_BLOCKS = {}


def reset(source):
    """An empty scene with the four materials (Principled, base colour from the `Finish` attribute)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIAL_BLOCKS.clear()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["source"] = source
    for name, (roughness, metallic) in MATERIALS.items():
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        nodes = material.node_tree.nodes
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Finish"
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic
        material.node_tree.links.new(colour.outputs["Color"], shader.inputs["Base Color"])
        MATERIAL_BLOCKS[name] = material


def export(batch, sources):
    """Save the .blend source and the GLB (content/landmarks/<name>.blend, game/assets/models/landmarks/<name>.glb)."""
    bpy.context.preferences.filepaths.save_version = 0
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in batch.objects)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / f"{batch.name}.blend"), compress=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{batch.name}.glb"), export_format="GLB",
        use_selection=True, export_animations=False, export_yup=True, export_apply=True,
        export_vertex_color="NAME", export_vertex_color_name="Finish",
        export_copyright=f"OpenBike original geometry, MIT; {sources} attribution in SOURCES.md",
    )
    print(f"{batch.name}: {batch.triangles():,} triangles in {len(batch.objects)} material meshes", flush=True)
