"""Street clutter, furniture 1.4 WP-C (plan §3.7; ids and kit rows 31-33 in docs/art/street-furniture-names.md): litter bins, wheelie
bins and eurobins, recycling banks, grit bin, telecom cabinets, utility and CCTV poles, the wall hydrant plate, EV chargers, parcel
lockers, the phone hub and glass kiosk, the cycle hangar, solar pay-and-display, planter trough, telecom mast, lamp-box, the
advertising panels and billboards, and three bus-shelter variants.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_clutter.py
(or: python tools/assets/build_assets.py street_clutter, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<id>.glb (and <id>-lod1.glb where the names doc says LOD1). Original geometry to the art bible:
metres, Blender +Z up, pivot at the footprint's centre on the ground, the front (+Y, glTF -Z) toward the road; flat shaded; vertex
colour `Finish` = swatch x contact occlusion (cavity .88 under overhangs), alpha 1. Variation (art bible §3 "Paint and state slots"):
every mesh carries the `Mask` UV map; a colour "@1".."@3" is paint slot 1-3, authored white x occlusion for the palette's tint; faces
built inside `VarMesh.shown(slot, mask)` sit on a state slot (the per-family meanings are in the names doc).

Materials: London Finish; London Glazing for glass and dark screens; Street Poster (poster faces, the atlas
game/assets/textures/street/poster-atlas.png from poster_atlas.py, referenced by URI, not embedded); Street Screen (the same atlas,
emissive: digital panels and the hub's screens). Poster faces map to cell 0 of their band; the manifest's "poster" entry gives the
grid placement uses to pick another cell. No brand, operator or lettering anywhere: posters are abstract, screens blank, lockers,
chargers and kiosks plain. The one symbol is the hydrant plate's "H" (BS 3251's hydrant indicator, as the existing hydrant-marker).

Wall- or column-mounted props (litter-bin-lamp, hydrant-plate-wall, post-box-lamp, billboard-48sheet-wall) are built with their lowest
vertex on the ground like every kit piece; the manifest's "mount_z" is the height placement lifts them to.
"""
import json
import math
import random
import struct
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402
import poster_atlas  # noqa: E402  (the atlas layout only; Pillow is not needed here)
import street_kit as sk  # noqa: E402  (turned, face, strip, quad; it registers its swatches in urban.COLORS)
import urban  # noqa: E402

OUT = urban.ROOT / "game/assets/models/street"
ATLAS_URI = "../../textures/street/poster-atlas.png"   # from game/assets/models/street/
SMALL, MEDIUM = {0: 400, 1: 150}, {0: 2500, 1: 800}
LAYER = sk.LAYER
SWATCHES = {   # art bible section 2 where it has the material; the others warm-leaning (greys lean mauve)
    "paint": "ffffff",                       # painted faces: white x occlusion, the palette tints them (art bible §3)
    "poster": "ffffff",                      # poster and screen faces: the atlas shows through unchanged
    "iron": "1c1b20", "liner": "1b1a1e",      # cast iron; the dark inside of an aperture
    "bag": "26252a", "bag-grey": "6f6b6e", "bag-white": "e3ded4", "bag-green": "5f7a4a",
    "steel": "9b979a", "frame-dark": "45444b", "tyre": "232226", "concrete": "a8a197",
    "glass": "a8c0c6", "screen": "26343c", "solar": "1f2a3d",
    "seam": "2a292e", "grit": "b9a27c", "soil": "4a3a2c",
    "timber-dark": "5a4632", "insulator": "d9d5cc", "camera": "e6e3dc", "hydrant-yellow": "eac536",
    "sticker-white": "f2efe6", "sticker-yellow": "e0b23a", "sticker-red": "d2553f", "sticker-blue": "3f86b8",
    "tag-magenta": "c43d7a", "tag-silver": "d8d4cc", "tag-black": "222126", "tag-teal": "3c9a8f",
    "pillar-red": "b5231f",
}
CAVITY = .88


def register(swatches):
    """Add swatches (name: sRGB hex) to the kit's linear colours, each with its "-cavity" shade."""
    urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in swatches.items()})
    urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in swatches})


register(SWATCHES)
KINDS = (False, True, "poster", "screen")   # material order: Finish, Glazing, Street Poster, Street Screen (those a mesh uses)
MATERIALS = {}
TAGS = ("tag-magenta", "tag-silver", "tag-black", "tag-teal")
STICKERS = ("sticker-white", "sticker-yellow", "sticker-red", "sticker-blue")


class VarMesh(urban.KitMesh):
    """KitMesh with the art bible's variation masks: colour "@1".."@3" (optionally "-cavity") paints a face with slot 1-3; faces
    added inside shown(slot, mask) carry that state code; poster() adds a textured face with its own UVs."""

    def __init__(self):
        super().__init__()
        self.masks, self.uvs, self._code = [], {}, None

    def add(self, verts, faces, color, sheen=False):
        colors = [color] * len(faces) if isinstance(color, str) else list(color)
        slots = [int(c[1]) if c.startswith("@") else 0 for c in colors]
        colors = [("paint-cavity" if c.endswith("-cavity") else "paint") if c.startswith("@") else c for c in colors]
        super().add(verts, faces, colors, sheen)
        self.masks.extend((s, self._code) for s in slots)

    @contextmanager
    def shown(self, slot, mask):
        old, self._code = self._code, (slot, mask)
        try:
            yield
        finally:
            self._code = old

    @contextmanager
    def frame(self, origin, normal=(0, 1, 0), up=(0, 0, 1)):
        """Build in a canonical frame (x across, y out of the face, z up the face) and map it onto the plane through origin with this
        outward normal and up direction: a decal there is face(m, LAYER, ...). A rotation, so windings and normals stay right."""
        start = len(self.verts)
        yield
        n, v = Vector(normal).normalized(), Vector(up).normalized()
        u = n.cross(v)
        o = Vector(origin)
        self.verts[start:] = [tuple(o + u * p[0] + n * p[1] + v * p[2]) for p in self.verts[start:]]

    @contextmanager
    def moved(self, fn):
        """Apply fn((x, y, z)) -> (x, y, z) to every vertex added in the block (rotations about a hinge, offsets)."""
        start = len(self.verts)
        yield
        self.verts[start:] = [tuple(fn(Vector(p))) for p in self.verts[start:]]

    def poster(self, x0, x1, z0, z1, band, y=LAYER, screen=False, uv=None):
        """A poster quad in the canonical plane y, facing +Y (use inside frame()), showing band's cell 0 the right way round."""
        u0, v0, u1, v1 = uv or poster_atlas.cell_uv(band)
        verts = [(x1, y, z1), (x1, y, z0), (x0, y, z0), (x0, y, z1)]   # read from +Y the reader's left is +X
        uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
        a, b, c = (Vector(p) for p in verts[:3])
        if (b - a).cross(c - a).y < 0:
            verts, uvs = verts[::-1], uvs[::-1]
        self.uvs[len(self.faces)] = uvs
        self.add(verts, [(0, 1, 2, 3)], "poster", "screen" if screen else "poster")

    def split_warped(self):
        """Fan a face whose corners left its plane (a dent moved them) into triangles, so every corner keeps its face's normal."""
        faces, finishes, masks, uvs = [], [], [], {}
        for fi, (f, fin, mask) in enumerate(zip(self.faces, self.finishes, self.masks)):
            v = [Vector(self.verts[i]) for i in f]
            n = (v[1] - v[0]).cross(v[2] - v[0]).normalized()
            warped = len(f) > 3 and any(abs((w - v[0]).dot(n)) > 1e-5 for w in v[3:])
            assert not (warped and fi in self.uvs), "a poster face stays flat"
            parts = [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)] if warped else [f]
            if fi in self.uvs:
                uvs[len(faces)] = self.uvs[fi]
            faces += parts
            finishes += [fin] * len(parts)
            masks += [mask] * len(parts)
        self.faces, self.finishes, self.masks, self.uvs = faces, finishes, masks, uvs

    def finish(self, name, budget):
        assert self.verts and all(math.isfinite(x) for v in self.verts for x in v), name
        assert len(self.faces) == len(self.finishes) == len(self.masks), name
        assert abs(min(v[2] for v in self.verts)) < 1e-6, (name, "base is above ground", min(v[2] for v in self.verts))
        for axis in (0, 1):
            assert min(v[axis] for v in self.verts) <= 1e-9 and max(v[axis] for v in self.verts) >= -1e-9, (name, "pivot outside")
        self.split_warped()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        assert not mesh.validate(), (name, "invalid mesh")
        mesh.update()
        mesh.calc_loop_triangles()
        assert all(t.area > 1e-10 for t in mesh.loop_triangles), (name, "degenerate triangle")
        assert 4 <= len(mesh.loop_triangles) <= budget, (name, len(mesh.loop_triangles), budget)
        kinds = [k for k in KINDS if k is False or any(s == k and type(s) is type(k) for _, s in self.finishes)]
        for k in kinds:
            mesh.materials.append(MATERIALS[k])
        colors = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
        for face, (color, sheen) in zip(mesh.polygons, self.finishes):
            face.material_index = next(i for i, k in enumerate(kinds) if k == sheen and type(k) is type(sheen))
            for li in face.loop_indices:
                z = mesh.vertices[mesh.loops[li].vertex_index].co.z
                contact = .82 + .18 * min(1, z / .45)
                colors.data[li].color = (*(c * contact for c in urban.COLORS[color]), 1)
        uv = mesh.uv_layers.new(name="UVMap")   # TEXCOORD_0: the poster faces' atlas cell, (0, 0) elsewhere
        for loop in uv.data:
            loop.uv = (0, 0)
        for fi, uvs in self.uvs.items():
            for li, (u, v) in zip(mesh.polygons[fi].loop_indices, uvs):
                uv.data[li].uv = (u, 1 - v)   # glTF flips v
        var.paint(mesh, 0)   # the Mask layer on every face: fixed, always shown
        groups = {}
        for fi, (slot, code) in enumerate(self.masks):
            groups.setdefault(("paint", slot), []).append(fi)
            if code:
                groups.setdefault(("state", code), []).append(fi)
        for (kind, key), faces in groups.items():
            if kind == "paint" and key:
                var.paint(mesh, key, faces=faces)
            elif kind == "state":
                var.state(mesh, *key, faces=faces)
        return bpy.data.objects.new(name, mesh)


# ---------------------------------------------------------------- shared shapes -------------------------------------------------------

def bands(colours, count):
    """A profile's colour list: the bottom cap, count faces per band, the top cap (one colour per band, the caps their end band's)."""
    return [colours[0]] + [c for c in colours for _ in range(count)] + [colours[-1]]


def rect(m, x, y, levels, colours, bevel=0, sheen=False):
    """urban's rectangular profile [(z, w, d)] with one colour per band."""
    if isinstance(colours, str):
        colours = [colours] * (len(levels) - 1)
    m.rectangular(x, y, levels, bands(colours, 8 if bevel else 4), bevel, sheen)


def prism_x(m, pts, xs, colours, sheen=False):
    """The polygon pts (y, z) extruded through the x stations xs: one colour per segment (or one for all), caps their end segment's."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:   # the profile wants rings anticlockwise seen from +X
        pts = pts[::-1]
    if isinstance(colours, str):
        colours = [colours] * (len(xs) - 1)
    m.profile([[(x, y, z) for y, z in pts] for x in xs], bands(colours, len(pts)), sheen)


def tube(m, pts, r, colour, sides=4):
    """A bent tube through pts: each straight overlaps the next by its radius, so no two end caps meet in one plane."""
    last = len(pts) - 2
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized() * r
        m.beam(tuple(a - d * (i > 0)), tuple(b + d * (i < last)), r, colour, sides)


def lump(m, x, y, z, sx, sy, sz, colour, seed=0):
    """A bag or a bunch: a jittered icosahedron."""
    rng = random.Random(seed)
    verts, faces = urban.ico(1)
    m.add([(x + v.x * sx * rng.uniform(.85, 1.1), y + v.y * sy * rng.uniform(.85, 1.1), z + v.z * sz) for v in verts], faces, colour)


def rect_decal(m, x0, x1, z0, z1, colour, layer=1):
    sk.face(m, LAYER * layer, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], colour)


def stickers(m, x0, x1, z0, z1, seed, count=3):
    """Abstract stickers: small coloured rectangles in a row inside the box, never overlapping (no text or logos)."""
    rng = random.Random(seed)
    w = (x1 - x0) / count
    for k in range(count):
        sw, sh = w * rng.uniform(.45, .8), (z1 - z0) * rng.uniform(.35, .9)
        cx, cz = x0 + w * (k + .5), rng.uniform(z0 + sh / 2, z1 - sh / 2)
        rect_decal(m, cx - sw / 2, cx + sw / 2, cz - sh / 2, cz + sh / 2, STICKERS[(seed + k) % 4])


def tag(m, cx, cz, size, seed):
    """An abstract graffiti tag: two wavy strokes that never cross (no letters), one colour."""
    rng = random.Random(seed)
    colour = TAGS[seed % 4]
    for row in (.18, -.18):
        k, amp, ph = rng.uniform(1.6, 2.6), size * rng.uniform(.07, .1), rng.uniform(0, math.tau)
        pts = [(cx + size * (t / 8 - .5), cz + row * size + amp * math.sin(k * math.tau * t / 8 + ph)) for t in range(9)]
        sk.strip(m, LAYER, pts, size * .035, colour)


def on_facet(a, apothem):
    """frame() arguments for the vertical facet of a turned body whose outward normal is at angle a (radians from +X)."""
    return (apothem * math.cos(a), apothem * math.sin(a), 0), (math.cos(a), math.sin(a), 0)


def hinge(axis_y, axis_z, angle):
    """moved() function: turn about the X-parallel line through (y, z) by angle (radians; positive tips the top toward -Y)."""
    rot = Matrix.Rotation(angle, 3, "X")
    pivot = Vector((0, axis_y, axis_z))
    return lambda p: pivot + rot @ (p - pivot)


# ---------------------------------------------------------------- litter bins (row 31) -----------------------------------------------
# palette family bin: slot 1 body, slot 2 band; state slot 0 bag peeking out (1), slot 1 stickers (1)

def bin_westminster(m, lod, dent=False):
    """(a) Westminster type: a black cylinder with a gold band, 1.0 x 0.5 m, a domed top, apertures front and back."""
    s, r = (12, .235) if not lod else (6, .245)
    levels = [(0, .25), (.05, .25), (.07, r), (.30, r), (.45, r), (.62, r), (.78, r), (.79, .248), (.86, .248), (.87, r), (.93, r),
              (.96, .20), (1.0, .08)]
    colours = ["@1"] * 6 + ["@2"] * 3 + ["@1"] * 3
    if lod:
        levels, colours = [(0, .25), (.07, r), (.79, .25), (.86, .25), (.93, r), (1.0, .08)], ["@1", "@1", "@2", "@1", "@1"]
    start = len(m.verts)
    sk.turned(m, levels, colours, s)
    if dent:   # a kick dent toward the front left: the mid ring's three vertices there pushed in
        for i in range(start, len(m.verts)):
            x, y, z = m.verts[i]
            a = math.atan2(y, x)
            if abs(z - .45) < 1e-6 and abs(math.remainder(a - math.radians(60), math.tau)) < math.radians(40):
                m.verts[i] = (x * .88, y * .88, z)
    if lod:
        return
    ap = r * math.cos(math.pi / s)
    for a in (90, 270):
        with m.frame(*on_facet(math.radians(a), ap)):
            rect_decal(m, -.055, .055, .64, .76, "liner")
            # A proud folded lip above the opening and a contrasting collection plate below.
            m.box(0, .006, .764, .12, .024, .019, "@2")
            if not dent or a == 270:
                rect_decal(m, -.045, .045, .45, .54, "@2")
                for j in range(3):
                    rect_decal(m, -.031, .03-j*.006, .466+.022*j, .477+.022*j, "liner", 2)
    with m.shown(0, 0b010):
        lump(m, 0, ap - .01, .69, .07, .07, .05, "bag", 1)
    with m.shown(1, 0b010):
        for a, z in ((0, .36), (180, .50)):
            with m.frame(*on_facet(math.radians(a), ap)):
                stickers(m, -.05, .05, z, z + .12, int(a) + 3, 2)


def bin_dual(m, lod):
    """(b) Dual-stream litter and recycling, steel, 1.1 x 0.9 x 0.45 m: one housing, two apertures, the recycling half in slot 2."""
    w, d, b = .9, .45, (.04 if not lod else 0)
    rect(m, 0, 0, [(0, .84, .40), (.06, .84, .40), (.06, w, d), (1.0, w, d), (1.1, .82, .34)], ["liner", "@1", "@1", "@1"], b)
    if lod:
        for x in (-.22, .22):
            with m.frame((0, d / 2, 0)):
                rect_decal(m, x - .15, x + .15, .78, .92, "liner")
        return
    with m.frame((0, d / 2, 0)):
        for x in (-.22, .22):
            rect_decal(m, x - .15, x + .15, .78, .92, "liner")
        rect_decal(m, .05, .39, .25, .68, "@2")   # the recycling half's panel (front-right as read)
    with m.shown(0, 0b010):
        lump(m, -.22, d / 2 - .01, .84, .1, .07, .05, "bag", 2)
    with m.shown(1, 0b010):
        for side in (-1, 1):
            with m.frame((side * w / 2, 0, 0), (side, 0, 0)):
                stickers(m, -.15, .15, .45, .6, 7 + side, 2)


def bin_square(m, lod, dent=False):
    """(c) Square steel bin (green or black), 1.0 x 0.55 m: a hooded top over apertures front and back."""
    b = .03 if not lod else 0
    levels = [(0, .50, .50), (.05, .50, .50), (.06, .53, .53), (.40, .53, .53), (.80, .53, .53), (.80, .58, .58), (.86, .58, .58),
              (.96, .30, .30), (1.0, .16, .16)]
    if lod:
        levels = [(0, .50, .50), (.06, .53, .53), (.80, .53, .53), (.80, .58, .58), (.86, .58, .58), (1.0, .16, .16)]
    start = len(m.verts)
    rect(m, 0, 0, levels, ["liner"] + ["@1"] * (len(levels) - 2), b)
    if dent:   # the front-right corner crushed in at mid height
        for i in range(start, len(m.verts)):
            x, y, z = m.verts[i]
            if abs(z - .40) < 1e-6 and x > .2 and y > .2:
                m.verts[i] = (x - .045, y - .045, z)
    if lod:
        return
    for side in (1, -1):
        with m.frame((0, side * .265, 0), (0, side, 0)):
            rect_decal(m, -.15, .15, .62, .76, "liner")
    with m.shown(0, 0b010):
        lump(m, .02, .255, .68, .09, .06, .05, "bag", 3)
    with m.shown(1, 0b010):
        with m.frame((-.265, 0, 0), (-1, 0, 0)):
            stickers(m, -.18, .18, .2, .5, 11, 3)


def bin_city(m, lod):
    """(d) Round steel open-top bin, City style: 0.95 x 0.5 m, a rolled rim and the liner bag showing inside."""
    s = 12 if not lod else 6
    sk.turned(m, [(0, .23), (.04, .25), (.92, .25), (.95, .255), (.95, .215), (.80, .215)],
              ["@1", "@1", "@1", "@1", "liner-cavity"], s)
    m.finishes[-1] = ("bag", False)   # the last cap, at .80 inside the rim, faces up: the bag's top
    if lod:
        return
    for z in (.087, .712):
        sk.turned(m, [(z,.238),(z+.012,.26),(z+.042,.26),(z+.053,.238)], ["liner","steel","liner"], 10)
    for side in (-1, 1):
        with m.frame(*on_facet(side*math.pi/2, .25*math.cos(math.pi/12))):
            m.box(0, .0037, .49, .115, .017, .175, "steel")
            for j in range(2):
                m.box(0,.013,.53+j*.062,.075-j*.018,.008,.017,"liner")
    with m.shown(0, 0b010):
        lump(m, .06, .04, .86, .12, .1, .1, "bag", 4)
    with m.shown(1, 0b010):
        ap = .25 * math.cos(math.pi / s)
        with m.frame(*on_facet(0, ap)):
            stickers(m, -.05, .05, .35, .6, 5, 2)


def bin_lamp(m, lod):
    """(e) Half bin strapped to a lamp column: the pivot is the column's axis (r 0.07), the bin on its footway side (-Y). Mount 0.85."""
    rect(m, 0, -.205, [(0, .34, .17), (.04, .40, .24), (.50, .40, .24), (.56, .32, .16)], "@1", .07)
    m.box(0, -.045, .06, .12, .10, .42, "frame-dark")   # the clamp plate, into the column
    with m.frame((0, -.325, 0), (0, -1, 0)):
        rect_decal(m, -.1, .1, .38, .47, "liner")
    with m.shown(0, 0b010):
        lump(m, 0, -.32, .43, .06, .05, .04, "bag", 6)
    with m.shown(1, 0b010):
        with m.frame((0, -.325, 0), (0, -1, 0)):
            stickers(m, -.12, .12, .12, .28, 9, 2)


# ---------------------------------------------------------------- wheelie bin, eurobins ------------------------------------------------
# wheelie: slot 1 body, slot 2 lid; state 0 lid closed (0) / open (1). eurobin: the same and state 1 overflow bags (1)

def wheelie_bin(m, lod):
    """A 240 l wheelie bin, 1.07 x 0.58 x 0.74 m: tapered body, lid hinged at the back over the handle, two wheels at the back."""
    rect(m, 0, .01, [(.05, .48, .58), (.99, .58, .70)], "@1", .03)
    m.box(0, .29, 0, .30, .06, .07, "@1")                                     # the front foot
    m.beam((-.28, -.28, .10), (.28, -.28, .10), .016, "steel", 4)           # the axle, its ends inside the wheels
    for x in (-.27, .27):
        m.beam((x - .03, -.28, .10), (x + .03, -.28, .10), .10, "tyre", 8)
    m.beam((-.22, -.37, .95), (.22, -.37, .95), .02, "@1", 4)               # the handle, moulded in
    for x in (-.24, .24):
        m.box(x, -.355, .88, .04, .04, .10, "@1")
    lid = lambda: rect(m, 0, .01, [(.98, .60, .74), (1.03, .60, .74), (1.05, .56, .70)], "@2")   # noqa: E731
    with m.shown(0, 0b001):
        lid()
    with m.shown(0, 0b010), m.moved(hinge(-.36, 1.0, math.radians(105))):
        lid()


def eurobin(m, lod, dome=False):
    """An 1100 l eurobin, 1.37 x 1.26 x 1.07 m: tapered body on four castors, trunnions at the sides, flat or domed lid hinged at
    the back."""
    b = .04 if not lod else 0
    rect(m, 0, 0, [(.17, 1.10, .88), (1.20, 1.20, .98), (1.20, 1.24, 1.02), (1.25, 1.24, 1.02)], "@1", b)
    for x in (-.5, .5):
        for y in (-.38, .38):
            if lod:
                m.box(x, y, 0, .06, .09, .18, "tyre")
                continue
            m.box(x, y, .07, .08, .08, .11, "steel")                       # the castor fork, into the base
            m.beam((x - .025, y, .045), (x + .025, y, .045), .045, "tyre", 6)
    if not lod:
        for side in (-1, 1):
            m.box(side * .61, 0, .95, .06, .16, .14, "steel")              # the lifting trunnions
        m.beam((-.45, .53, 1.0), (.45, .53, 1.0), .02, "steel", 4)        # the front push bar
        for x in (-.45, .45):
            m.box(x, .505, .97, .04, .06, .06, "steel")

    def lid():
        if dome:
            arc = [(.52 * math.cos(t), 1.24 + .16 * math.sin(t)) for t in (math.pi * k / (6 if not lod else 3) for k in range(7 if not lod else 4))]
            prism_x(m, arc, (-.63, .63), "@2")
        else:
            rect(m, 0, 0, [(1.24, 1.27, 1.06), (1.30, 1.27, 1.06), (1.32, 1.22, 1.0)], "@2")
    with m.shown(0, 0b001):
        lid()
    m.beam((-.6, -.52, 1.25), (.6, -.52, 1.25), .03, "steel", 6 if not lod else 4)   # the hinge bar both lids turn about
    with m.shown(0, 0b010), m.moved(hinge(-.52, 1.25, math.radians(115))):
        lid()
    if lod:
        return
    with m.shown(1, 0b010):
        for k, (x, y, s_) in enumerate(((.62, .2, .22), (.66, -.22, .2), (.80, 0, .17))):
            lump(m, x, y, s_ * .8, s_, s_ * .9, s_ * .8, "bag" if k != 1 else "bag-grey", 10 + k)


# ---------------------------------------------------------------- recycling banks, grit bin -------------------------------------------
# recycling: slot 1 body; state 0 graffiti (1). grit: slot 1 body; state 0 lid closed (0) / open (1)

def bank_glass(m, lod):
    """A glass bank ("igloo"), 1.6 x 1.5 m: a bell on a vertical skirt, three apertures, the lifting knob on top."""
    s = 12 if not lod else 6
    levels = [(0, .73), (.80, .73), (1.05, .68), (1.30, .52), (1.45, .30), (1.50, .14)] if not lod else \
        [(0, .73), (.80, .73), (1.30, .52), (1.50, .14)]
    sk.turned(m, levels, "@1", s)
    sk.turned(m, [(1.48, .05), (1.56, .05), (1.56, .08), (1.60, .08)], "steel", 6 if not lod else 4)
    if lod:
        return
    ap = .73 * math.cos(math.pi / s)
    for a in (60, 90, 120):
        with m.frame(*on_facet(math.radians(a), ap)):
            sk.disc(m, LAYER, 0, .70, .075, 8, "liner")
    with m.shown(0, 0b010):
        for a, seed in ((30, 1), (210, 2)):
            with m.frame(*on_facet(math.radians(a), ap)):
                tag(m, 0, .40, .30, seed)


def bank_paper(m, lod):
    """A rectangular paper bank, 1.8 x 1.3 x 1.5 m (1.65 over its hooks): a sloped roof, two letterbox slots, lifting hooks."""
    b = .06 if not lod else 0
    rect(m, 0, 0, [(0, 1.8, 1.3), (1.30, 1.8, 1.3), (1.50, 1.6, 1.0)], "@1", b)
    for x in (-.5, .5):
        m.beam((x, -.15, 1.45), (x, -.05, 1.62), .025, "steel", 4)
        m.beam((x, -.05, 1.62), (x, .1, 1.45), .025, "steel", 4)
    with m.frame((0, .65, 0)):
        for x in (-.4, .4):
            rect_decal(m, x - .25, x + .25, .95, 1.05, "liner")
    if lod:
        return
    for side in (-1, 1):
        for y in (-.3, .3):
            m.box(side * .9, y, .1, .04, .08, 1.15, "@1")                  # side ribs, half into the wall
    with m.shown(0, 0b010), m.frame((0, .65, 0)):
        tag(m, -.35, .45, .55, 3)
        tag(m, .45, .35, .4, 6)


def grit_bin(m, lod):
    """A grit bin, 0.7 x 0.9 x 0.6 m: a tapered body full of grit, its lid hinged at the back."""
    levels = [(0, .80, .50), (.58, .90, .60)]
    m.rectangular(0, 0, levels, ["@1"] + ["@1"] * 4 + ["grit"])
    lid = lambda: prism_x(m, [(-.32, .56), (.32, .56), (.32, .63), (-.32, .72)], (-.47, .47), "@1")   # noqa: E731
    with m.shown(0, 0b001):
        lid()
    with m.shown(0, 0b010), m.moved(hinge(-.32, .70, math.radians(100))):
        lid()


# ---------------------------------------------------------------- telecom cabinets (row 32) -------------------------------------------
# cabinet: slot 1 body; state 0 graffiti tag (1), slot 1 stickers (1)

def cabinet(m, lod, w, h, d, doors, louvres=False):
    """A street cabinet on a concrete plinth: body, a lipped roof, door seams and handles toward the footway (+Y)."""
    m.box(0, 0, 0, w + .04, d + .04, .10, "concrete")
    rect(m, 0, 0, [(.09, w, d), (h - .08, w, d)], "@1", .02)
    rect(m, 0, 0, [(h - .09, w + .06, d + .06), (h - .04, w + .06, d + .06), (h, w, d)], ["@1-cavity", "@1"])
    edges = [-w / 2 + .03 + (w - .06) * k / doors for k in range(doors + 1)]
    with m.frame((0, d / 2, 0)):
        for x in edges[1:-1]:
            rect_decal(m, x - .006, x + .006, .16, h - .14, "seam")
    for a, b in zip(edges, edges[1:]):
        m.box(b - .06 if b < w / 2 - .04 else a + .06, d / 2 + .01, h * .55, .025, .03, .10, "steel")
    if louvres:
        with m.frame((0, d / 2, 0)):
            for k in range(3):
                rect_decal(m, edges[0] + .05, edges[1] - .05, h - .40 + k * .07, h - .36 + k * .07, "seam")
    with m.shown(0, 0b010), m.frame((0, d / 2, 0)):
        tag(m, (edges[-2] + edges[-1]) / 2, .45, min(.4, (edges[-1] - edges[-2]) * .8), int(w * 10))
    with m.shown(1, 0b010), m.frame((-w / 2, 0, 0), (-1, 0, 0)):
        stickers(m, -d / 2 + .05, d / 2 - .05, .55, .85, int(h * 10), 2)


# ---------------------------------------------------------------- poles: utility, CCTV, telecom mast --------------------------------

def utility_pole(m, lod, crossarm=False):
    """A timber utility pole, 9 m, 0.25 m at the foot, steps from 2.6 m, and its top: a distribution box with drop-wire stubs, or a
    crossarm (along Y, across the line) with insulators and the line's stubs along X. Everything off the post is above 2.4 m."""
    s = 8 if not lod else 6
    sk.turned(m, [(0, .125), (8.9, .09), (9.0, .085)], "@1", s)
    sk.turned(m, [(8.99, .07), (9.06, .07), (9.08, .03)], "steel", 4)        # the cap, into the top
    if not lod:
        for k in range(6):
            z, a = 2.6 + k * .45, (k % 2) * math.pi
            r = .125 - .035 * z / 8.9
            m.beam((r * .5 * math.cos(a), r * .5 * math.sin(a), z), ((r + .16) * math.cos(a), (r + .16) * math.sin(a), z), .012, "steel", 4)
    wire = 3 if lod else 4
    if crossarm:
        m.box(0, 0, 8.55, .1, 1.7, .1, "timber-dark")                        # through the pole
        for y in (-.75, -.25, .25, .75):
            if not lod:
                sk.turned(m, [(8.64, .03), (8.72, .045), (8.77, .02)], "insulator", 6, y=y)
            for side in (-1, 1):
                m.beam((side * .01, y, 8.74 if not lod else 8.62), (side * 1.5, y, 8.6), .008, "seam", wire)
    else:
        m.box(0, -.12, 8.3, .2, .12, .28, "frame-dark")                      # the distribution box on the back face
        for k in range(6):
            a = math.radians(150 + k * 48)
            m.beam((0, -.12, 8.45), (1.6 * math.cos(a), -.12 + 1.6 * math.sin(a), 8.0), .008, "seam", wire)


def cctv_pole(m, lod, ptz=False):
    """A CCTV pole, 6.5 m, grey: a base flange, the equipment box at 2 m on the footway side, and a dome camera hanging from an
    arm over the kerb side (or a pan-tilt housing on a top bracket)."""
    s = 8 if not lod else 6
    m.box(0, 0, 0, .32, .32, .03, "@1")
    sk.turned(m, [(.02, .085), (6.3, .06), (6.36, .05)], "@1", s)
    m.box(0, -.13, 2.0, .28, .16, .55, "@1", .015 if not lod else 0)       # 2 cm into the pole
    if ptz:
        m.box(0, 0, 6.34, .12, .12, .08, "@1")
        m.box(0, .06, 6.41, .18, .40, .18, "camera", .02 if not lod else 0)
        m.box(0, .10, 6.58, .22, .44, .02, "camera")                        # the sun hood, on the housing
        with m.frame((0, .26, 0)):
            rect_decal(m, -.05, .05, 6.46, 6.56, "screen")
        return
    m.beam((0, -.02, 6.25), (0, .8, 6.25), .03, "@1", 4 if lod else 6)
    sk.turned(m, [(6.08, .02), (6.10, .10), (6.24, .10)], "camera", 8 if not lod else 6, y=.78)
    sk.turned(m, [(5.98, .05), (6.04, .085), (6.09, .09)], "screen", 8 if not lod else 6, y=.78, sheen=True)


def telecom_mast(m, lod):
    """P3: a slim street telecom mast, 12 m: a tapered monopole, an antenna shroud at the top and a base flange."""
    m.box(0, 0, 0, .5, .5, .04, "steel")
    sk.turned(m, [(.03, .2), (10.0, .15)], "steel", 8)
    sk.turned(m, [(9.95, .26), (11.9, .26), (12.0, .12)], "steel", 8)


# ---------------------------------------------------------------- small street things ----------------------------------------------

def hydrant_plate(m, lod):
    """The yellow hydrant indicator plate for a wall (BS 3251), 0.16 x 0.20 m: the standard "H" symbol, no figures. Mount 0.9."""
    m.box(0, 0, 0, .16, .012, .20, "hydrant-yellow")
    with m.frame((0, .006, 0)):
        for x in (-.04, .04):
            rect_decal(m, x - .011, x + .011, .05, .15, "iron")
        rect_decal(m, -.029, .029, .09, .11, "iron")


def ev_charger(m, lod, twin=False):
    """An EV charging bollard, 1.4 x 0.3 x 0.25 m: a dark screen and a socket facing the kerb (and the back too on the twin), a
    cable hanging from the socket into its holster (state 0)."""
    w = .30 if not twin else .40
    rect(m, 0, 0, [(0, w - .02, .23), (.05, w - .02, .23), (.05, w, .25), (1.32, w, .25), (1.36, w + .02, .27), (1.40, w - .02, .23)],
         ["liner", "liner", "@1", "@1", "@1"], .05)
    for side in ((1, -1) if twin else (1,)):
        with m.frame((0, side * .125, 0), (0, side, 0)):
            rect_decal(m, -.08, .08, 1.05, 1.20, "screen")
            sk.disc(m, LAYER, 0, .85, .035, 8, "liner")
        with m.shown(0, 0b010):
            tube(m, [(0, side * .10, .85), (.03, side * .16, .70), (.05, side * .19, .40), (.03, side * .18, .17), (-.03, side * .16, .14),
                     (-.06, side * .15, .32), (-.07, side * .11, .58)], .012, "tyre")


def parcel_locker(m, lod, wide=False):
    """A generic parcel locker, 2.0 x 1.8 (or 4.0) x 0.6 m: a bank of doors, a screen module, a roof lip. Neutral, no operator."""
    w, cols = (1.8, 4) if not wide else (4.0, 8)
    m.box(0, 0, 0, w, .6, 1.93, "@1")
    rect(m, 0, 0, [(1.92, w + .08, .72), (2.0, w + .08, .72)], "@1-cavity")
    xs = [-w / 2 + w * k / cols for k in range(cols + 1)]
    rows = [.10 + 1.75 * k / 5 for k in range(6)]
    with m.frame((0, .3, 0)):
        for x in xs[1:-1]:
            rect_decal(m, x - .005, x + .005, .06, 1.88, "seam")
        for a, b in zip(xs, xs[1:]):
            for z in rows[1:-1]:
                rect_decal(m, a + .005 + .01 * (a == xs[0]), b - .005 - .01 * (b == xs[-1]), z - .005, z + .005, "seam")
    cx = (xs[1] + xs[2]) / 2
    m.box(cx, .31, .85, w / cols - .06, .05, .65, "frame-dark")
    with m.frame((cx, .335, 0)):
        rect_decal(m, -.14, .14, 1.15, 1.40, "screen")
        rect_decal(m, -.08, .08, .95, 1.05, "steel")


def phone_hub(m, lod):
    """A generic slim street hub, 2.9 x 1.2 x 0.3 m: screens both sides (Street Screen, poster cells), a small panel below."""
    m.box(0, 0, 0, 1.0, .24, .1, "liner")
    rect(m, 0, 0, [(.08, 1.2, .3), (2.9, 1.2, .3)], "frame-dark", .04 if not lod else 0)
    for side in (1, -1):
        with m.frame((0, side * .15, 0), (0, side, 0)):
            m.poster(-.5, .5, 1.25, 2.75, poster_atlas.PORTRAIT, screen=True)
            if not lod:
                rect_decal(m, -.2, .2, .85, 1.1, "screen")


def phone_kiosk(m, lod):
    """A glazed payphone kiosk, 2.4 x 1.0 x 1.0 m, open toward the footway (+Y here: placement turns it), no operator: four posts,
    glass on three sides, a roof, the phone on the back pane."""
    b = .01 if not lod else 0
    for x in (-.46, .46):
        for y in (-.46, .46):
            m.box(x, y, 0, .07, .07, 2.31, "frame-dark", b)
    rect(m, 0, 0, [(2.3, 1.06, 1.06), (2.38, 1.06, 1.06), (2.40, 1.0, 1.0)], ["frame-dark-cavity", "frame-dark"])
    m.box(0, -.46, .15, .86, .02, 2.1, "glass", sheen=True)
    for x in (-.46, .46):
        m.box(x, 0, .15, .02, .86, 2.1, "glass", sheen=True)
    m.box(0, -.43, 1.0, .30, .06, .45, "steel")                             # the phone unit, through the back pane
    if not lod:
        m.box(0, -.40, .95, .36, .12, .03, "frame-dark")


def cycle_hangar(m, lod):
    """A cycle hangar, 2.6 x 2.0 x 1.3 m: a clamshell hood over a low base frame, the door lock at the front. Hangar slot 1;
    state 0 stickers (1)."""
    n = 10 if not lod else 5
    hood = [(1.0 * math.cos(math.pi * k / n), .04 + 1.26 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    prism_x(m, hood, (-1.3, 1.3), "@1")
    m.box(0, 0, 0, 2.64, 2.04, .06, "frame-dark")
    m.box(0, .93, .32, .14, .16, .10, "steel")                              # the lock, through the hood's front
    if lod:
        return
    t0, t1 = math.pi * 2 / n, math.pi * 3 / n                               # the third facet from the front
    p0, p1 = Vector((0, math.cos(t0), .04 + 1.26 * math.sin(t0))), Vector((0, math.cos(t1), .04 + 1.26 * math.sin(t1)))
    up = (p1 - p0).normalized()
    normal = up.cross(Vector((1, 0, 0)))   # outward: toward the front and up
    with m.shown(0, 0b010), m.frame(p0, normal, up):
        stickers(m, -.9, .3, .05, (p1 - p0).length - .05, 13, 3)


def pay_display_solar(m, lod):
    """A modern pay-and-display machine, 1.74 m: plinth, body with screen and keypad toward the footway, a solar panel on top."""
    m.box(0, 0, 0, .42, .32, .08, "concrete")
    rect(m, 0, 0, [(.07, .34, .26), (1.36, .34, .26)], "frame-dark", .03)
    with m.frame((0, .13, 0)):
        rect_decal(m, -.1, .1, 1.05, 1.22, "screen")
        rect_decal(m, -.08, .08, .82, .98, "steel")
        rect_decal(m, .02, .12, .70, .74, "liner")
    m.beam((0, 0, 1.30), (0, 0, 1.64), .03, "frame-dark", 6)
    prism_x(m, [(-.26, 1.50), (.26, 1.72), (.26, 1.75), (-.26, 1.53)], (-.24, .24), "solar", sheen=True)


def planter_trough(m, lod):
    """P3: a planter trough, 1.6 x 0.5 x 0.45 m, two plant fills (state 0: A low shrubs, B shrubs with flowers)."""
    rect(m, 0, 0, [(0, 1.6, .5), (.45, 1.6, .5)], "@1", .03)
    m.box(0, 0, .40, 1.5, .4, .06, "soil")
    with m.shown(0, 0b001):
        for k, x in enumerate((-.55, -.18, .2, .56)):
            lump(m, x, 0, .5, .2, .17, .14, ("leaf-green", "leaf-core")[k % 2], 20 + k)
    with m.shown(0, 0b010):
        for k, x in enumerate((-.5, 0, .5)):
            lump(m, x, 0, .52, .24, .18, .17, "leaf-core", 30 + k)
            lump(m, x + .08, .05, .66, .07, .07, .06, STICKERS[(k + 1) % 4], 40 + k)


def post_box_lamp(m, lod):
    """P3: a lamp-box (small post box strapped to a lamp column), red, no cypher: the pivot is the column's axis, the box on the
    footway side (-Y), its slot and blank plate on its face. Mount 1.0."""
    rect(m, 0, -.20, [(0, .36, .20), (.42, .36, .20), (.46, .40, .24), (.52, .30, .14)], ["pillar-red"] * 3, .02)
    m.box(0, -.05, .08, .12, .11, .30, "frame-dark")
    with m.frame((0, -.30, 0), (0, -1, 0)):
        rect_decal(m, -.08, .08, .33, .36, "liner")
        rect_decal(m, -.05, .05, .18, .26, "sticker-white")


# ---------------------------------------------------------------- advertising (row 33) ---------------------------------------------
# advert: slot 1 the frame. Posters on cell 0 of the atlas band (manifest "poster")

def ad_panel(m, lod, digital=False):
    """A free-standing 6-sheet panel, 2.7 x 1.3 x 0.3 m, two-sided: two legs, the case, a 1.16 x 1.74 poster each side (backlit
    paper in Street Poster, or a digital screen in Street Screen)."""
    d = .2 if not digital else .14
    for x in (-.5, .5):
        m.box(x, 0, 0, .3, .3, .02, "@1")
        m.box(x, 0, .01, .1, .12, .86, "@1")
    rect(m, 0, 0, [(.85, 1.3, d), (2.62, 1.3, d), (2.7, 1.24, d - .04)], "@1", .02 if not lod else 0)
    for side in (1, -1):
        with m.frame((0, side * d / 2, 0), (0, side, 0)):
            m.poster(-.58, .58, .87, 2.61 - .0, poster_atlas.PORTRAIT, screen=digital)


def billboard(m, lod, wall=False):
    """A 48-sheet billboard, a 6.1 x 3.05 m poster in a 0.1 m frame: on two legs with back braces (bottom 2.5 m), or flat for a
    wall (Mount 3.0)."""
    z0 = 2.5 if not wall else 0
    d = .2 if not wall else .15
    rect(m, 0, 0, [(z0, 6.3, d), (z0 + 3.25, 6.3, d)], "@1")
    with m.frame((0, d / 2, 0)):
        m.poster(-3.05, 3.05, z0 + .1, z0 + 3.15, poster_atlas.LANDSCAPE)
    if wall:
        return
    for x in (-1.8, 1.8):
        m.box(x, -.2, 0, .22, .22, z0 + .5, "@1")                           # into the frame's back
        if not lod:
            m.beam((x, -1.2, .08), (x, -.25, 2.0), .05, "@1", 4)
            m.box(x, -1.2, 0, .3, .3, .05, "concrete")
    if not lod:
        m.box(0, -.15, z0 - .05, 6.2, .12, .1, "steel")                     # the service walkway's edge, into the frame


# ---------------------------------------------------------------- bus shelters (row 33) ---------------------------------------------
# shelter: slot 1 the frame and roof; state 0 graffiti on the end panel (1)

def shelter(m, lod, length, depth, cantilever=False, countdown=False):
    """A bus shelter open to the road (+Y): posts, a roof whose soffit is at 2.45 m (the overhang rule's 2.4), back glass by bay,
    a glass end at +X and an advertising end panel at -X (a poster each face, graffiti below the outer one), a perch seat."""
    b = .01 if not lod else 0
    by, fy = -depth / 2 + .05, depth / 2 - .05
    bays = 2 if length > 3 else 1
    xs = [-length / 2 + .05 + (length - .1) * k / bays for k in range(bays + 1)]
    for x in xs:
        m.box(x, by, 0, .08, .08, 2.46, "@1", b)
        if not cantilever:
            m.box(x, fy, 0, .08, .08, 2.46, "@1", b)
    if cantilever:   # the roof hangs from the back posts on brackets
        for x in xs:
            m.beam((x, by, 2.43), (x, fy, 2.47), .03, "@1", 4)
    if lod:
        rect(m, 0, 0, [(2.45, length + .2, depth + .3), (2.6, length + .2, depth + .3)], "@1")
        m.box(0, by, .12, xs[-1] - xs[0], .02, 2.2, "glass", sheen=True)
    else:
        rect(m, 0, 0, [(2.45, length + .2, depth + .3), (2.52, length + .2, depth + .3), (2.6, length + .1, depth + .2)],
             ["@1-cavity", "@1"])
        for a, b_ in zip(xs, xs[1:]):
            m.box((a + b_) / 2, by, .12, b_ - a - .04, .02, 2.2, "glass", sheen=True)   # pane ends inside the posts
    if not cantilever:
        m.box(xs[-1], 0, .12, .02, fy - by, 2.2, "glass", sheen=True)
    ey = (by + fy) / 2 if not cantilever else by + .45
    ew = fy - by if not cantilever else .9
    m.box(xs[0], ey, .1, .14, ew, 2.2, "@1")
    pw = min(.96, ew - .2)   # the poster from .7 m up, clear of the graffiti under it
    ph = pw * 1.5
    for side in (-1, 1):
        with m.frame((xs[0] + side * .07, ey, 0), (side, 0, 0)):
            m.poster(-pw / 2, pw / 2, 2.15 - ph, 2.15, poster_atlas.PORTRAIT)
    if countdown:
        m.box(0, fy - .25, 2.15, .9, .12, .31, "frame-dark")                # into the soffit
    if lod:
        return
    with m.shown(0, 0b010), m.frame((xs[0] - .07, ey, 0), (-1, 0, 0)):
        tag(m, 0, min(.42, 2.05 - ph), min(.6, ew * .6), int(length * 10))
    m.box(0, by + .13, .5, length * .6, .26, .05, "@1", b)   # its back inside the glass
    for x in (-length * .25, length * .25):
        m.box(x, by + .1, 0, .05, .05, .5, "@1")
    if countdown:
        for side in (1, -1):
            with m.frame((0, fy - .25 + side * .06, 0), (0, side, 0)):
                rect_decal(m, -.4, .4, 2.19, 2.38, "screen")


# ---------------------------------------------------------------- build ---------------------------------------------------------------

def lods(fn, **kw):
    return lambda m: fn(m, 0, **kw), lambda m: fn(m, 1, **kw)


def one(fn, **kw):
    return lambda m: fn(m, 0, **kw), None


ASSETS = [   # name, (LOD0 builder, LOD1 builder or None), budget {0, 1}
    ("litter-bin-westminster", lods(bin_westminster), SMALL),
    ("litter-bin-westminster-dent", lods(bin_westminster, dent=True), SMALL),
    ("litter-bin-dual", lods(bin_dual), SMALL),
    ("litter-bin-square", lods(bin_square), SMALL),
    ("litter-bin-square-dent", lods(bin_square, dent=True), SMALL),
    ("litter-bin-city", lods(bin_city), SMALL),
    ("litter-bin-lamp", one(bin_lamp), SMALL),
    ("wheelie-bin-240", one(wheelie_bin), {0: 250}),
    ("eurobin-1100", lods(eurobin), SMALL),
    ("eurobin-1100-dome", lods(eurobin, dome=True), SMALL),
    ("recycling-bank-glass", lods(bank_glass), SMALL),
    ("recycling-bank-paper", lods(bank_paper), SMALL),
    ("grit-bin", one(grit_bin), {0: 150}),
    ("telecom-cabinet-pcp", one(cabinet, w=1.1, h=1.2, d=.45, doors=2), {0: 250}),
    ("telecom-cabinet-fibre", one(cabinet, w=1.4, h=1.6, d=.45, doors=3, louvres=True), {0: 250}),
    ("telecom-cabinet-tv", one(cabinet, w=.7, h=1.0, d=.35, doors=1), {0: 250}),
    ("utility-pole", lods(utility_pole), SMALL),
    ("utility-pole-crossarm", lods(utility_pole, crossarm=True), SMALL),
    ("cctv-pole", lods(cctv_pole), SMALL),
    ("cctv-pole-ptz", lods(cctv_pole, ptz=True), SMALL),
    ("hydrant-plate-wall", one(hydrant_plate), {0: 60}),
    ("ev-charger-bollard", one(ev_charger), {0: 200}),
    ("ev-charger-bollard-twin", one(ev_charger, twin=True), {0: 300}),
    ("parcel-locker", one(parcel_locker), {0: 200}),
    ("parcel-locker-wide", one(parcel_locker, wide=True), {0: 200}),
    ("phone-hub", lods(phone_hub), {0: 300, 1: 120}),
    ("phone-kiosk-glass", lods(phone_kiosk), {0: 300, 1: 120}),
    ("cycle-hangar", lods(cycle_hangar), {0: 300, 1: 120}),
    ("pay-and-display-solar", one(pay_display_solar), {0: 200}),
    ("planter-trough", one(planter_trough), SMALL),
    ("telecom-mast", one(telecom_mast), {0: 200}),
    ("post-box-lamp", one(post_box_lamp), {0: 200}),
    ("ad-panel-6sheet", lods(ad_panel), {0: 300, 1: 120}),
    ("ad-panel-6sheet-digital", lods(ad_panel, digital=True), {0: 300, 1: 120}),
    ("billboard-48sheet", lods(billboard), SMALL),
    ("billboard-48sheet-wall", lods(billboard, wall=True), SMALL),
    ("bus-shelter-2bay", lods(shelter, length=5.4, depth=1.4), {0: 1500, 1: 500}),
    ("bus-shelter-cantilever", lods(shelter, length=3.6, depth=1.0, cantilever=True), {0: 1500, 1: 500}),
    ("bus-shelter-countdown", lods(shelter, length=5.4, depth=1.4, countdown=True), {0: 1500, 1: 500}),
]


def make_materials():
    MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    MATERIALS["poster"] = urban.make_material("Street Poster", .45, 0)
    screen = urban.make_material("Street Screen", .33, 0)
    bsdf = next(n for n in screen.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (.55, .55, .55, 1)
    bsdf.inputs["Emission Strength"].default_value = 1
    MATERIALS["screen"] = screen


def read_glb(path):
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + size]), data[20 + size:]


def attach_atlas(path):
    """Point the poster materials at the atlas by URI (no embedded copy): baseColorTexture, and emissiveTexture on a screen."""
    gltf, rest = read_glb(path)
    names = [m["name"] for m in gltf["materials"]]
    if "Street Poster" not in names and "Street Screen" not in names:
        return
    gltf["images"] = [{"uri": ATLAS_URI, "name": "poster-atlas"}]
    gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    gltf["textures"] = [{"sampler": 0, "source": 0}]
    for mat in gltf["materials"]:
        if mat["name"] in ("Street Poster", "Street Screen"):
            mat.setdefault("pbrMetallicRoughness", {})["baseColorTexture"] = {"index": 0}
        if mat["name"] == "Street Screen":
            mat["emissiveTexture"] = {"index": 0}
    doc = json.dumps(gltf, separators=(",", ":")).encode()
    doc += b" " * (-len(doc) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(doc) + len(rest)) + struct.pack("<I4s", len(doc), b"JSON") + doc + rest)


def check_glb(path, ob):
    gltf, _ = read_glb(path)
    mesh, = gltf["meshes"]
    node, = gltf["nodes"]
    assert set(node) == {"name", "mesh"}, (path.name, node)
    assert all({"COLOR_0", "TEXCOORD_0", "TEXCOORD_1"} <= set(p["attributes"]) for p in mesh["primitives"]), path.name
    positions = [gltf["accessors"][p["attributes"]["POSITION"]] for p in mesh["primitives"]]
    lo = [round(min(p["min"][a] for p in positions), 4) for a in range(3)]
    hi = [round(max(p["max"][a] for p in positions), 4) for a in range(3)]
    assert lo[1] == 0, (path.name, lo)
    tris = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in mesh["primitives"])
    assert tris == len(ob.data.loop_triangles), (path.name, tris)
    print(f"{path.stem:32} {tris:5} triangles  {lo} {hi}")


def export(ob, path):
    bpy.context.scene.collection.objects.link(ob)
    for other in bpy.context.scene.objects:
        other.select_set(other == ob)
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                              export_vertex_color="NAME", export_vertex_color_name="Finish")
    attach_atlas(path)
    check_glb(path, ob)


def run(assets):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_materials()
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, builders, budget) in enumerate(assets):
        tris = {}
        for lod, builder in enumerate(b for b in builders if b):
            m = VarMesh()
            builder(m)
            ob = m.finish(name + ("-lod1" if lod else ""), budget[lod] if lod in budget else budget[0])
            export(ob, OUT / f"{ob.name}.glb")
            tris[lod] = len(ob.data.loop_triangles)
            ob.location = (i * 3.0, lod * 3.0, 0)
        if len(tris) == 2:
            assert tris[1] <= budget.get(1, 150) and (tris[1] <= .4 * tris[0] or tris[1] <= 150), (name, tris)


if __name__ == "__main__":
    run(ASSETS)
