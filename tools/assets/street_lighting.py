"""Street lighting for the 1.4 furniture expansion (furniture plan section 3.1, WP-A): galvanised columns at 5, 8, 10 and 12 m with
their variants, heritage bishop's crook and Windsor columns, the Victoria Embankment dolphin standard and wall lanterns.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_lighting.py
(or: python tools/assets/build_assets.py street_lighting, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<name>.glb and <name>-lod1.glb. Original geometry to the art bible: metres, Blender +Z up, the pivot
at the footprint's centre on the ground (a wall item's at the foot of the wall face, the wall the plane y = 0), the front (+Y, glTF
-Z) toward the road, so an outreach, a crook or a wall bracket reaches over the road side. Flat shaded; vertex colour `Finish`, alpha 1;
London Finish and Lamp Glass (faintly emissive, as the Mall lamp's). Paint and state slots (art bible section 3,
docs/art/street-furniture-names.md, family `lamp`): every painted face is authored white x occlusion on paint slot 1, a heritage
band on slot 2; state slot 0 the EV socket box, slot 1 the sticker band, slot 2 the banner (each shown in state 1). Galvanised
columns are painted faces too: bare galvanised is a palette colour.

Dimensions: BS 5489-1 / BS EN 40 column heights and outreaches as the plan lists them (5 m with 0.5 m, 8 m with 1.0 m, 10 and 12 m
with 1.5 and 1.8 m); heritage forms after the Historic England list entries for London's cast-iron lamp standards; the Embankment
standards after Historic England's list entry for the dolphin lamp standards on Victoria Embankment (1870, G. Vulliamy). Every part
that reaches beyond the column's footprint (outreach, crook, banner arms, wall brackets) starts at 2.4 m or higher (plan section 4.4,
asserted in tests/test_street_lighting.py).

The helpers here (finish, export, build_all, tube, pod) are shared by street_signals.py and street_signs.py.
"""
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402
import urban  # noqa: E402  (KitMesh, the kit's materials)
from street_kit import disc, face, quad, turned  # noqa: E402  (also used by the other street_* scripts)

OUT = urban.ROOT / "game/assets/models/street"
SWATCHES = {   # art bible section 2; painted faces are white (x occlusion), tinted by street-palettes.json in game
    "paint": "ffffff", "paint2": "ffffff", "paint3": "ffffff",
    "galv": "a3a7a8",          # bare galvanised fittings never tinted (palette `galvanised`)
    "lamp-glass": "d6c9a2",    # lit lantern glass (bible), with the faint emission
    "seal": "2a292e",          # rubber gaskets and the LED lantern's dark trim
    "sticker-a": "e4e0d4", "sticker-b": "d9b43c", "sticker-c": "3f73a8", "sticker-d": "b9473c",   # abstract stickers, no text
    "socket": "5f6468", "socket-face": "34485a", "socket-led": "4fae6e",   # EV socket box, grey body, dark face, green ring
    "banner": "2f6a70", "banner-2": "d9cfb8",                              # an abstract banner: no text, no logo
    "dolphin": "26302a",       # the Embankment standards' dark bronze-green paint (untinted landmark)
    "dolphin-gilt": "b08a3a",  # their picked-out highlights, a dulled gilt
}
CAVITY = .88
LIT = True          # KitMesh's sheen flag: the Lamp Glass material
GLOW = ("ffd9a0", .45)
LAYER = .0015       # a decal's step off the face below: over qa_check's 1 mm z-fight distance, inside its 2 mm contact tolerance
OVERHANG_Z = 2.4    # plan 4.4: anything beyond the column's footprint starts this high

urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})

STICKERS = ("sticker-a", "sticker-b", "sticker-c", "sticker-d")
# swatch name -> (paint slot, (state slot, mask) or None): the lamp family's slots (street-furniture-names.md)
MASKS = var.NAMED | {s: (0, (1, 0b010)) for s in STICKERS} | {
    "socket": (0, (0, 0b010)), "socket-face": (0, (0, 0b010)), "socket-led": (0, (0, 0b010)),
    "banner": (0, (2, 0b010)), "banner-2": (0, (2, 0b010)),
}


# ---------------------------------------------------------------- shared build helpers --------------------------------------------

def finish(m, name, budget, masks=None, mount="ground"):
    """The KitMesh as a Blender object, as urban.KitMesh.finish but: a wall item's pivot is the wall face's foot (y >= 0, nothing on the
    ground); a column item (a clamp, a plate for a post) is authored at its height about a column's axis through the pivot; Lamp Glass
    is the sheen material; and every face carries the Mask UV map (masks: swatch name -> slots, default MASKS)."""
    assert m.verts and all(math.isfinite(c) for v in m.verts for c in v), name
    assert len(m.faces) == len(m.finishes), name
    xs, ys, zs = zip(*m.verts)
    assert min(xs) <= 0 <= max(xs), (name, "pivot outside the footprint in x")
    if mount == "wall":
        assert min(ys) > -1e-6 and min(zs) > .5, (name, "a wall item stands in front of the wall (y >= 0), off the ground")
    else:
        assert abs(min(zs)) < 1e-6 if mount == "ground" else min(zs) > .5, (name, mount, "base height", min(zs))
        assert min(ys) <= 0 <= max(ys), (name, "pivot outside the footprint in y")
    m.faces, m.finishes = planar(m.verts, m.faces, m.finishes)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(m.verts, [], m.faces)
    assert not mesh.validate(), (name, "invalid mesh")
    mesh.update()
    mesh.calc_loop_triangles()
    assert all(t.area > 1e-10 for t in mesh.loop_triangles), (name, "degenerate triangle")
    assert 4 <= len(mesh.loop_triangles) <= budget, (name, len(mesh.loop_triangles), budget)
    mesh.materials.append(urban.MATERIALS[False])
    lit = any(s for _, s in m.finishes)
    if lit:
        mesh.materials.append(urban.MATERIALS[True])
    colours = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    for poly, (colour, sheen) in zip(mesh.polygons, m.finishes):
        poly.material_index = int(bool(sheen))
        for li in poly.loop_indices:
            z = mesh.vertices[mesh.loops[li].vertex_index].co.z
            contact = .82 + .18 * min(1, z / .45)   # the kit's contact occlusion (1 from 0.45 m up, so none on a wall item)
            colours.data[li].color = (*(c * contact for c in urban.COLORS[colour]), 1)
    var.paint(mesh, 0)   # every street mesh exports Mask (TEXCOORD_1); fixed and always shown unless named below
    var.by_name(mesh, [c for c, _ in m.finishes], MASKS if masks is None else masks)
    return bpy.data.objects.new(name, mesh)


def planar(verts, faces, finishes, tol=1e-4):
    """Faces with every corner on one plane: a twisted quad (a tube's bend, a lofted lantern) becomes a fan of triangles, so its
    flat-shaded normals are true (the triangle count is the same)."""
    out_f, out_c = [], []
    for f, c in zip(faces, finishes):
        if len(f) > 3:
            p = [Vector(verts[i]) for i in f]
            n = sum(((a - p[0]).cross(b - p[0]) for a, b in zip(p[1:], p[2:])), Vector())
            size = max((a - b).length for a in p for b in p)
            if n.length > 0 and max(abs((q - p[0]).dot(n.normalized())) for q in p) > tol * size:   # relative: a 0.1 degree twist
                for k in range(1, len(f) - 1):
                    out_f.append((f[0], f[k], f[k + 1]))
                    out_c.append(c)
                continue
        out_f.append(f)
        out_c.append(c)
    return out_f, out_c


def check_glb(path, ob):
    """The exported GLB: one node, one mesh, Finish as COLOR_0 and Mask as TEXCOORD_1 on every primitive, the triangle count kept."""
    data = path.read_bytes()
    magic, version, length, json_length, chunk = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, length, chunk) == (b"glTF", 2, len(data), b"JSON"), path.name
    gltf = json.loads(data[20:20 + json_length])
    mesh, = gltf["meshes"]
    node, = gltf["nodes"]
    assert set(node) == {"name", "mesh"} and "images" not in gltf, (path.name, node)
    assert all({"COLOR_0", "TEXCOORD_1"} <= set(p["attributes"]) for p in mesh["primitives"]), path.name
    tris = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in mesh["primitives"])
    assert tris == len(ob.data.loop_triangles), (path.name, tris)
    print(f"{path.stem:34} {tris:5} triangles")
    return tris


def lamp_glass():
    material = urban.make_material("Lamp Glass", .33, 0)
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*(urban.linear(int(GLOW[0][i:i + 2], 16) / 255) for i in (0, 2, 4)), 1)
    bsdf.inputs["Emission Strength"].default_value = GLOW[1]
    return material


def build_all(assets, out=OUT, masks=None, sheen="Lamp Glass"):
    """Build and export assets [(name, builder(m, lod), (LOD0 budget, LOD1 budget or None), mount "ground" | "wall" | "column")]: LOD1
    when it has a budget, at most 40 % of LOD0's triangles. sheen: the second material, "Lamp Glass" (emissive) or "London Glazing"."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = lamp_glass() if sheen == "Lamp Glass" else urban.make_material("London Glazing", .33, .08)
    out.mkdir(parents=True, exist_ok=True)
    for i, (name, builder, budgets, mount) in enumerate(assets):
        tris = {}
        for lod, budget in enumerate(budgets):
            if budget is None:
                continue
            m = urban.KitMesh()
            builder(m, lod)
            ob = finish(m, name + ("-lod1" if lod else ""), budget, masks, mount)
            bpy.context.scene.collection.objects.link(ob)
            for other in bpy.context.scene.objects:
                other.select_set(other == ob)
            path = out / f"{ob.name}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                      export_vertex_color="NAME", export_vertex_color_name="Finish")
            tris[lod] = check_glb(path, ob)
            ob.location = (i * 3.0, lod * 4.0, 0)
        assert len(tris) == 1 or tris[1] <= .4 * tris[0], (name, tris)


def frame(d):
    """(u, v) with u x v = d, both unit: the ring axes of a tube along d (as urban.KitMesh.beam)."""
    d = Vector(d).normalized()
    u = d.cross(Vector((0, 1, 0)))
    if u.length_squared < 1e-6:
        u = d.cross(Vector((1, 0, 0)))
    u.normalize()
    return u, d.cross(u)


def tube(m, points, r, colour, sides=8, tip=None):
    """A closed tube through points (a bent arm, a crook), its rings square to the bisector at each bend, parallel-transported so it
    never twists; radius r tapering to tip at the end."""
    p = [Vector(q) for q in points]
    tangents = [(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized() for i in range(len(p))]
    u, _ = frame(tangents[0])
    rings = []
    for i, (q, t) in enumerate(zip(p, tangents)):
        u = (u - t * u.dot(t)).normalized()   # parallel transport
        v = t.cross(u)
        rr = r if tip is None else r + (tip - r) * i / (len(p) - 1)
        rings.append([tuple(q + (u * math.cos(a * math.tau / sides) + v * math.sin(a * math.tau / sides)) * rr) for a in range(sides)])
    m.profile(rings, colour)


def arc(centre, radius, a0, a1, steps, axis="x"):
    """Points on a circle in the YZ plane (axis x) or XZ plane (axis y) about centre, from angle a0 to a1 (radians, 0 = +Y or +X)."""
    cx, cy, cz = centre
    out = []
    for k in range(steps + 1):
        a = a0 + (a1 - a0) * k / steps
        out.append((cx, cy + radius * math.cos(a), cz + radius * math.sin(a)) if axis == "x"
                   else (cx + radius * math.cos(a), cy, cz + radius * math.sin(a)))
    return out


def pod(m, y0, y1, z, stations, colour, x=0., sides=10, sheen=False):
    """A body along +Y from y0 to y1 at height z: stations [(t 0..1, half width, half height above, half height below)], rings in the XZ
    plane (an LED lantern, a cobra head, a signal hood)."""
    rings = []
    for t, rx, up, down in stations:
        y = y0 + (y1 - y0) * t
        ring = []
        for a in range(sides):
            c, s = math.cos(a * math.tau / sides), math.sin(a * math.tau / sides)
            ring.append((x + rx * s, y, z + c * (up if c > 0 else down)))
        rings.append(ring)
    m.profile(rings, colour, sheen)


def flats(r, sides):
    """The apothem and half width of a turned ring's flat (phase .5: a flat faces +-X and +-Y when sides % 4 == 0)."""
    return r * math.cos(math.pi / sides), r * math.sin(math.pi / sides)


def on_flat(m, r, sides, k, z0, z1, u0, u1, colour, out=LAYER):
    """A decal on flat k (toward angle k*tau/sides) of a straight turned section of radius r: from z0 to z1, u0..u1 across the flat."""
    a, _ = flats(r, sides)
    th = k * math.tau / sides
    d, t = Vector((math.cos(th), math.sin(th), 0)), Vector((-math.sin(th), math.cos(th), 0))
    c = d * (a + out)
    quad(m, [tuple(c + t * u0 + Vector((0, 0, z0))), tuple(c + t * u1 + Vector((0, 0, z0))),
             tuple(c + t * u1 + Vector((0, 0, z1))), tuple(c + t * u0 + Vector((0, 0, z1)))], tuple(d), colour)


def sticker_band(m, r, sides, z, seed):
    """The sticker band (state slot 1): four abstract quads on a straight section of radius r about height z, never on flat 0 (+X)."""
    _, half = flats(r, sides)
    free = [k for k in range(sides) if k not in (sides // 4, 3 * sides // 4)]   # not the socket's (+Y) or the door's (-Y) flat
    for j in range(4):
        k = free[(seed * 5 + 3 * j) % len(free)]   # four different flats: two stickers never share a plane
        w = half * (.55 + .1 * ((seed + j) % 4))
        zz = z + .11 * ((j * 7 + seed) % 5 - 2)
        on_flat(m, r, sides, k, zz, zz + .06 + .03 * (j % 3), -w, w * .8, STICKERS[(seed + j) % 4])


def socket_box(m, r, sides, z=.85):
    """The EV charging socket on the column's road side (+Y, state slot 0): a grey box, its dark face and a green ring."""
    a, _ = flats(r, sides)
    m.box(0, a + .05, z, .16, .11, .42, "socket", .012)                 # 5 mm into the column
    y = a + .105 + LAYER
    face(m, y, [(-.055, z + .2), (.055, z + .2), (.055, z + .36), (-.055, z + .36)], "socket-face")
    disc(m, y, 0, z + .12, .03, 8, "socket-led")


# ---------------------------------------------------------------- galvanised columns -----------------------------------------------

def column(m, h, r0, r1, lod, sockets=True, stickers=True, seed=0, door=True, z0=0.):
    """A painted steel column h high: a root flange, the shaft r0 straight to 2.2 m (the door, the sticker band and the socket box sit
    on it) then tapering to r1; its door on the footway side (-Y)."""
    if lod:   # LOD1: the flange and the shaft, six sides
        turned(m, [(z0, r0 + .028), (z0 + .035, r0 + .01), (h, r1 + .005)], ["paint-cavity", "paint"], 6, phase=0)
        return
    sides = 12
    turned(m, [(z0, r0 + .028), (z0 + .025, r0 + .028), (z0 + .035, r0), (2.2, r0), (h, r1), (h + .012, r1 * .7)],
           ["paint-cavity", "paint-cavity", "paint", "paint", "paint"], sides)
    a, _ = flats(r0, sides)
    if door and h > 6:
        # Cast foot with four tapered gussets, twin clamp rings and a striped service plate.
        turned(m, [(.026,r0+.019),(.09,r0+.014),(.13,r0-.006)], ["galv","paint"], 10)
        for angle in range(4):
            u, v = math.cos(angle*math.pi/2), math.sin(angle*math.pi/2)
            m.beam((u*(r0+.017),v*(r0+.017),.038), (u*(r0-.002),v*(r0-.002),.25), .012, "paint", 4)
        for z in (.364, 1.172):
            turned(m, [(z,r0-.004),(z+.012,r0+.007),(z+.041,r0+.007),(z+.046,r0-.004)],
                   ["paint-cavity","paint2","galv"], 8)
        on_flat(m,r0,sides,9,1.86,1.98,-.017,.017,"galv")
        for k in range(3):
            on_flat(m,r0,sides,9,1.88+k*.03,1.892+k*.03,-.011,.01,"paint-cavity",out=.003)
    if door:
        m.box(0, -a + .004, .62, .07, .016, .46, "paint-cavity", .004)      # the door, 4 mm proud
        m.box(0, -a - .008, .78, .018, .012, .03, "galv")               # its lock
    if stickers:
        sticker_band(m, r0, sides, 1.55, seed)
    if sockets:
        socket_box(m, r0, sides)


def led_lantern(m, y0, z, length, width, lod, tilt=.05):
    """A flat LED lantern from y0 along +Y, its top at z: a bevelled housing over a glass panel, the rear spigot cap."""
    bevel = 0 if lod else .02
    stations = [(z - .1, length, width), (z - .035, length, width), (z, length - .04, width - .04)]
    rings = []
    for zz, ln, w in stations:
        c = [(-w / 2, 0), (w / 2, 0), (w / 2, ln), (-w / 2, ln)] if not bevel else \
            [(-w / 2 + bevel, 0), (w / 2 - bevel, 0), (w / 2, bevel), (w / 2, ln - bevel), (w / 2 - bevel, ln), (-w / 2 + bevel, ln),
             (-w / 2, ln - bevel), (-w / 2, bevel)]
        off = (length - ln) / 2
        rings.append([(x, y0 + off + y, zz + tilt * (y + off) / length) for x, y in c])
    n = len(rings[0])
    m.profile(rings, ["paint-cavity"] + ["paint"] * n * 2 + ["paint"])
    # the glass: a shallow box under the housing, its top 4 mm inside it
    g = [(x, y0 + length * .12 + y) for x, y in [(-width * .38, 0), (width * .38, 0), (width * .38, length * .76), (-width * .38, length * .76)]]
    lo = z - .1 - .012
    ring = lambda zz: [(x, y, zz + tilt * (y - y0) / length) for x, y in g]   # noqa: E731
    m.profile([ring(lo), ring(z - .1 + .004)], "lamp-glass", LIT)


def outreach(m, h, reach, r, lod, side=1, rise=.06):
    """The column's bracket: up out of the column top, a quarter bend of radius .3 toward +Y (side -1: -Y), then straight out to reach
    with a slight rise; returns the arm's end (y, z)."""
    rad = min(.3, reach * .6)
    steps = 1 if lod else 4
    # a twin's two arms never start on one ring
    pts = [(0, 0, h - rad - (.25 if side > 0 else .32))] + [(0, side * (rad - rad * math.cos(a)), h - rad + rad * math.sin(a))
                                                           for a in [k * math.pi / 2 / steps for k in range(steps + 1)]]
    end = (0, side * reach, h + rise)
    if reach - rad > .05:
        pts.append(end)
    tube(m, pts, r if side > 0 else r * .92, "paint", 4 if lod else 8)   # a twin's second arm a touch thinner: never coplanar
    return pts[-1][1], pts[-1][2]


def lamp_column(m, lod, h, r0, r1, reach, lantern, twin=False, seed=0):
    """A galvanised column with an outreach (one, or two back to back for a central reserve) and its lantern(s)."""
    top = h - .3   # the shaft stops under the bend
    column(m, top, r0, r1, lod, sockets=not twin, seed=seed)
    for side in ((1, -1) if twin else (1,)):
        y, z = outreach(m, h, reach, r1 * .85, lod, side)
        length, width = lantern
        if side > 0:
            led_lantern(m, y - .06, z + .055, length, width, lod)
        else:
            start = len(m.verts)
            led_lantern(m, -y - .06, z + .055, length, width, lod)
            m.verts[start:] = [(-x, -yy, zz) for x, yy, zz in m.verts[start:]]   # half a turn about z: toward -Y


def posttop_lantern(m, h, lod):
    """A modern post-top lantern: a spigot, a dark gasket, a cylindrical glass band under a shallow conical canopy."""
    sides = 8 if lod else 16
    turned(m, [(h + .005, .036), (h + .08, .05), (h + .1, .11)], "paint", sides)   # from inside the column's top cap
    turned(m, [(h + .09, .2), (h + .11, .2)], "seal", sides)
    turned(m, [(h + .105, .185), (h + .33, .185)], "lamp-glass", sides, sheen=LIT)
    turned(m, [(h + .32, .21), (h + .35, .23), (h + .44, .12), (h + .47, .04)], ["paint-cavity", "paint", "paint"], sides)


def sleeve(m, lod):
    """The cast-iron-look sleeve over a 5 m column's foot: a moulded base, a fluted drum and a collar; band rings on paint slot 2."""
    sides = 8 if lod else 12
    turned(m, [(0, .16), (.06, .16), (.09, .13), (.5, .11), (.56, .125), (.62, .1), (1.35, .085), (1.4, .1), (1.46, .07)],
           ["paint-cavity", "paint", "paint", "paint2", "paint", "paint", "paint2", "paint"], sides)
    if not lod:
        for k in range(6):
            a = (k + .5) * math.tau / 6
            m.beam((.1 * math.cos(a), .1 * math.sin(a), .66), (.083 * math.cos(a), .083 * math.sin(a), 1.32), .014, "paint", 4)


def lamp_5(m, lod, kind):
    if kind == "posttop":
        column(m, 4.6, .057, .045, lod, seed=1)
        posttop_lantern(m, 4.6, lod)
    elif kind == "sleeve":
        column(m, 4.7, .057, .045, lod, sockets=False, stickers=False, door=False, z0=.02)   # the sleeve covers the door and the flange
        sleeve(m, lod)
        if not lod:
            sticker_band(m, .057, 12, 1.85, 2)
        y, z = outreach(m, 5.0, .5, .04, lod)
        led_lantern(m, y - .06, z + .055, .42, .22, lod)
    else:
        lamp_column(m, lod, 5.0, .057, .045, .5, (.42, .22), seed=0)


def cobra_lantern(m, y0, z, lod):
    """The legacy cobra head (the 1960s-90s sodium lantern): a long rounded housing, its bowl of glass bulging underneath."""
    sides = 6 if lod else 10
    pod(m, y0, y0 + .78, z, [(0, .055, .05, .05), (.12, .13, .08, .045), (.45, .19, .1, .055), (.8, .16, .085, .05), (1, .06, .04, .03)],
        ["paint-cavity"] + ["paint"] * sides * 4 + ["paint"], sides=sides)
    pod(m, y0 + .12, y0 + .7, z - .01, [(0, .08, .02, .03), (.3, .15, .03, .1), (.7, .13, .03, .09), (1, .06, .02, .03)],
        "lamp-glass", sides=sides, sheen=LIT)


def banner_arms(m, lod, z0=3.2, z1=4.7, reach=.75):
    """Two banner arms toward the footway (-Y) with ball ends, and the banner between them (state slot 2: shown in state 1)."""
    for z in (z0, z1):
        tube(m, [(0, 0, z), (0, -reach, z)], .02, "paint", 4 if lod else 6)
        if not lod:
            turned(m, [(z - .035, .01), (z - .02, .034), (z + .02, .034), (z + .035, .01)], "paint", 6, y=-reach - .015)
    m.box(0, -(reach + .1) / 2, z0 + .005, .01, reach - .16, z1 - z0 - .01, "banner")   # clear of the arms' end caps
    if not lod:   # an abstract band across it, 2 mm proud each side
        m.box(0, -(reach + .1) / 2, z0 + .2, .014, reach - .18, .22, "banner-2")


def windsor_lantern(m, x, y, z, s, lod):
    """A Windsor lantern standing on z: a spigot, a hexagonal tray, glass widening upward under six corner bars, a flared canopy with a
    ring of crown points and a finial."""
    k = 6
    if lod:   # LOD1: the outline in three solids
        turned(m, [(z, .05 * s), (z + .12 * s, .13 * s), (z + .21 * s, .2 * s)], "paint", k, x, y)
        turned(m, [(z + .2 * s, .16 * s), (z + .68 * s, .25 * s)], "lamp-glass", k, x, y, sheen=LIT)
        turned(m, [(z + .67 * s, .26 * s), (z + .72 * s, .32 * s), (z + .9 * s, .1 * s), (z + 1.14 * s, .006 * s)], "paint", k, x, y)
        return
    turned(m, [(z, .05 * s), (z + .08 * s, .07 * s), (z + .12 * s, .13 * s), (z + .15 * s, .13 * s)], "paint", k, x, y)
    turned(m, [(z + .14 * s, .15 * s), (z + .19 * s, .2 * s), (z + .21 * s, .2 * s)], ["paint-cavity", "paint"], k, x, y)
    turned(m, [(z + .2 * s, .16 * s), (z + .68 * s, .25 * s)], "lamp-glass", k, x, y, sheen=LIT)
    turned(m, [(z + .67 * s, .26 * s), (z + .7 * s, .32 * s), (z + .73 * s, .32 * s), (z + .84 * s, .19 * s), (z + .9 * s, .1 * s)],
           ["paint-cavity", "paint", "paint", "paint"], k, x, y)
    turned(m, [(z + .88 * s, .07 * s), (z + .96 * s, .09 * s), (z + 1.02 * s, .05 * s), (z + 1.14 * s, .006 * s)],
           ["paint2", "paint", "paint"], k, x, y)
    for j in range(k):
        a = (j + .5) * math.tau / k
        m.beam((x + .16 * s * math.cos(a), y + .16 * s * math.sin(a), z + .2 * s),
               (x + .25 * s * math.cos(a), y + .25 * s * math.sin(a), z + .68 * s), .012 * s, "paint", 4)
        m.beam((x + .2 * s * math.cos(a), y + .2 * s * math.sin(a), z + .8 * s),
               (x + .21 * s * math.cos(a), y + .21 * s * math.sin(a), z + .92 * s), .014 * s, "paint2", 4, .004 * s)


def hanging_lantern(m, x, y, top, s, lod):
    """A square Victorian lantern hanging from top: a hook ring, a stepped pyramid roof, glass widening upward under corner bars, a
    tray and a pendant drop."""
    if lod:   # LOD1: tray, glass and roof as three solids
        turned(m, [(top - .75 * s, .015 * s), (top - .6 * s, .14 * s)], "paint", 4, x, y)
        turned(m, [(top - .62 * s, .12 * s), (top - .2 * s, .19 * s)], "lamp-glass", 4, x, y, sheen=LIT)
        turned(m, [(top - .22 * s, .2 * s), (top - .19 * s, .23 * s), (top, .03 * s)], "paint", 4, x, y)
        return
    turned(m, [(top - .75 * s, .015 * s), (top - .68 * s, .07 * s), (top - .63 * s, .14 * s), (top - .6 * s, .14 * s)],
           ["paint", "paint", "paint"], 4, x, y)
    turned(m, [(top - .62 * s, .12 * s), (top - .2 * s, .19 * s)], "lamp-glass", 4, x, y, sheen=LIT)
    turned(m, [(top - .22 * s, .2 * s), (top - .19 * s, .23 * s), (top - .16 * s, .23 * s), (top - .06 * s, .08 * s), (top, .03 * s)],
           ["paint-cavity", "paint", "paint", "paint"], 4, x, y)
    for j in range(4):
        a = (j + .5) * math.tau / 4
        m.beam((x + .12 * s * math.cos(a), y + .12 * s * math.sin(a), top - .62 * s),
               (x + .19 * s * math.cos(a), y + .19 * s * math.sin(a), top - .2 * s), .012 * s, "paint", 4)


def heritage_base(m, lod, h, band=True):
    """A cast-iron-look column: a moulded, fluted base, a slim tapering shaft to h with a collar under the top; gold-band rings on
    paint slot 2."""
    b = "paint2" if band else "paint"
    if lod:   # LOD1: the base's outline and the shaft, six sides
        turned(m, [(0, .19), (.11, .165), (.24, .13), (.88, .085)], ["paint-cavity", "paint", "paint"], 6, phase=0)
        turned(m, [(.86, .075), (h, .05)], "paint", 6, phase=0)
        return
    sides = 12
    turned(m, [(0, .19), (.08, .19), (.11, .165), (.2, .165), (.24, .13), (.72, .11), (.76, .13), (.82, .13), (.88, .085)],
           ["paint-cavity", "paint", "paint", "paint", "paint", b, "paint", "paint"], sides)
    turned(m, [(.86, .075), (1.9, .075), (h - .5, .055), (h - .46, .075), (h - .4, .075), (h - .36, .05), (h, .045)],
           ["paint", "paint", "paint", b, "paint", "paint"], sides)   # straight to 1.9 m: the sticker band sits on it
    for k in range(8):
        a = (k + .5) * math.tau / 8
        m.beam((.125 * math.cos(a), .125 * math.sin(a), .3), (.105 * math.cos(a), .105 * math.sin(a), .68), .016, "paint", 4)
    sticker_band(m, .075, 12, 1.35, 3)   # on the shaft's foot: its taper is under 1 mm across a sticker


def crook(m, lod, side=1, z=4.55, r=.3):
    """A bishop's crook toward +Y (side -1: -Y): up out of the column, over in a half circle, down to the lantern's hook; a scroll
    inside the crook. Returns the hook point (y, z)."""
    steps = 3 if lod else 8
    pts = [(0, 0, z - (.35 if side > 0 else .42))] + [(0, side * (r + r * math.cos(a)), z + r * math.sin(a))
                               for a in [math.pi - k * math.pi / steps for k in range(steps + 1)]]
    pts.append((0, side * 2 * r, z - .12))
    tube(m, pts, .032 if side > 0 else .029, "paint", 4 if lod else 8)   # the second crook thinner: never coplanar with the first
    if not lod:   # the scroll: a shrinking spiral from the column into the crook
        c = (0, side * r * .75, z - .02)
        spiral = [(0, c[1] + side * (r * .72 - .028 * t) * math.cos(math.pi + t * .7), c[2] + (r * .72 - .028 * t) * math.sin(math.pi + t * .7))
                  for t in range(10)]
        tube(m, [(0, -side * .02, spiral[0][2])] + spiral, .014, "paint", 5, tip=.008)   # from inside the column
    return side * 2 * r, z - .12


def bishops_crook(m, lod, double=False):
    h = 4.6 if double else 4.35
    heritage_base(m, lod, h)
    for side in ((1, -1) if double else (1,)):
        y, z = crook(m, lod, side)
        tube(m, [(0, y, z + .01), (0, y, z - .1)], .012, "paint", 4)
        hanging_lantern(m, 0, y, z - .09, .95, lod)
    if double:   # the column runs on to a finial between the crooks
        turned(m, [(h - .01, .045), (h + .08, .065), (h + .16, .035), (h + .32, .006)], "paint", 6 if lod else 8)


def windsor(m, lod):
    heritage_base(m, lod, 4.2)
    windsor_lantern(m, 0, 0, 4.18, 1, lod)


def wall_plate(m, z0, z1, w=.16, lod=0):
    m.box(0, .015, z0, w, .03, z1 - z0, "paint", 0 if lod else .01)


def windsor_wall(m, lod):
    """A Windsor lantern on a scrolled wall bracket at 4.2 m."""
    wall_plate(m, 3.75, 4.35, lod=lod)
    tube(m, [(0, .01, 4.25), (0, .6, 4.25)], .025, "paint", 4 if lod else 8)
    tube(m, [(0, .01, 3.85), (0, .2, 3.95), (0, .4, 4.12), (0, .52, 4.24)], .016, "paint", 4 if lod else 6)
    if not lod:
        tube(m, [(0, .18 + (.147 - .011 * t) * math.cos(-.616 + .45 * t), 4.12 + (.147 - .011 * t) * math.sin(-.616 + .45 * t))
                 for t in range(10)], .01, "paint", 5, tip=.006)   # a scroll curling from the brace into the corner
    windsor_lantern(m, 0, .6, 4.26, .85, lod)


def wall_lantern(m, lod):
    """A lantern on a swan-neck wall bracket at about 5 m (City lanes, narrow terraced streets)."""
    wall_plate(m, 4.95, 5.4, lod=lod)
    pts = [(0, .025, 5.15), (0, .2, 5.22), (0, .4, 5.36), (0, .56, 5.4), (0, .68, 5.32), (0, .72, 5.2)]
    tube(m, pts if not lod else pts[::2] + pts[-1:], .022, "paint", 4 if lod else 8)
    hanging_lantern(m, 0, .72, 5.21, .75, lod)


def wall_bracket_led(m, lod):
    """A modern LED bracket: a plate, a straight rising arm and a flat LED lantern at 5.5 m."""
    wall_plate(m, 5.3, 5.62, .12, lod)
    tube(m, [(0, .01, 5.45), (0, .55, 5.5)], .028, "paint", 4 if lod else 8)
    led_lantern(m, .5, 5.56, .4, .2, lod)
    if not lod:   # a fixing collar on the arm and the photocell on the lantern
        tube(m, [(0, .06, 5.455), (0, .11, 5.46)], .036, "paint", 8)
        turned(m, [(5.54, .03), (5.6, .03), (5.62, .018)], ["seal", "seal"], 8, 0, .62)


def dolphin_lamp(m, lod):
    """The Victoria Embankment standard (1870, Timothy Butler, Historic England 1237712): a plinth, two dolphins writhing round the
    foot, a fluted column, a capital, the white globe under a metal crown. Fixed paint (no palette): dark bronze-green, gilt picked
    out."""
    sides = 8 if lod else 16
    m.rectangular(0, 0, [(0, .56, .56), (.08, .56, .56), (.12, .5, .5), (.52, .46, .46), (.57, .52, .52), (.63, .52, .52)],
                  ["dolphin-cavity"] + ["dolphin"] * (4 if lod else 8) * 5 + ["dolphin"], .0 if lod else .02)
    turned(m, [(.62, .17), (1.55, .14), (1.6, .13)], "dolphin", sides)
    for phase in (0, math.pi):   # the two dolphins: a tapering body spiralling up, the head at the plinth, the tail fin on top
        n = 5 if lod else 12
        body = [(.2 * math.cos(phase + 1.6 * t / n), .2 * math.sin(phase + 1.6 * t / n), .74 + .78 * t / n) for t in range(n + 1)]
        tube(m, body, .085, "dolphin", 5 if lod else 8, tip=.03)
        hx, hy, hz = body[0]
        from urban import ico
        verts, faces = ico(1)
        m.add([(hx + v.x * .11, hy + v.y * .11, hz - .02 + v.z * .1) for v in verts], faces, "dolphin")
        d = Vector((hx, hy, 0)).normalized()
        m.beam((hx, hy, hz - .02), (hx + d.x * .2, hy + d.y * .2, .64), .05, "dolphin", 5 if lod else 6, .025)   # the snout on the plinth
        tx, ty, tz = body[-1]
        if not lod:
            for spread in (-1, 1):
                tt = Vector((-math.sin(phase + 1.6), math.cos(phase + 1.6), 0)) * spread * .1
                m.beam((tx, ty, tz), (tx + tt.x, ty + tt.y, tz + .12), .02, "dolphin-gilt", 4, .004)
    turned(m, [(1.58, .12), (1.65, .135), (1.72, .1), (3.55, .08), (3.6, .1), (3.68, .1)],
           ["dolphin", "dolphin", "dolphin", "dolphin-gilt", "dolphin"], sides)
    if not lod:
        for k in range(8):
            a = (k + .5) * math.tau / 8
            m.beam((.095 * math.cos(a), .095 * math.sin(a), 1.76), (.078 * math.cos(a), .078 * math.sin(a), 3.5), .012, "dolphin", 4)
    turned(m, [(3.66, .09), (3.8, .17), (3.86, .19), (3.92, .13), (3.98, .1)],
           ["dolphin", "dolphin-gilt", "dolphin", "dolphin"], sides)
    verts, faces = urban.ico(1 if lod else 2)
    m.add([(v.x * .26, v.y * .26, 4.2 + v.z * .26) for v in verts], faces, "lamp-glass", LIT)   # the globe: 2 cm into the cup
    turned(m, [(4.38, .14), (4.42, .17), (4.47, .15), (4.55, .07), (4.6, .03), (4.7, .004)],
           ["dolphin-gilt", "dolphin", "dolphin", "dolphin", "dolphin"], sides)
    if not lod:   # the crown's points round its rim
        for k in range(8):
            a = k * math.tau / 8
            m.beam((.15 * math.cos(a), .15 * math.sin(a), 4.44), (.15 * math.cos(a), .15 * math.sin(a), 4.53), .018, "dolphin-gilt", 4, .003)


def lamp_8_cobra(m, lod):
    column(m, 7.7, .07, .045, lod, seed=7)
    y, z = outreach(m, 8.0, 1.0, .038, lod)
    cobra_lantern(m, y - .06, z, lod)


def lamp_8_banner(m, lod):
    lamp_column(m, lod, 8.0, .07, .045, 1.0, (.6, .3), seed=8)
    banner_arms(m, lod)


# ---------------------------------------------------------------- build -------------------------------------------------------------

SMALL, MEDIUM = 400, 2500
ASSETS = [   # name, builder(m, lod), (LOD0, LOD1 budget), mount
    ("lamp-column-5", lambda m, lod: lamp_5(m, lod, "outreach"), (600, 250), "ground"),
    ("lamp-column-5-posttop", lambda m, lod: lamp_5(m, lod, "posttop"), (600, 250), "ground"),
    ("lamp-column-5-sleeve", lambda m, lod: lamp_5(m, lod, "sleeve"), (600, 250), "ground"),
    ("lamp-column-8", lambda m, lod: lamp_column(m, lod, 8.0, .07, .045, 1.0, (.6, .3), seed=3), (900, 350), "ground"),
    ("lamp-column-8-cobra", lambda m, lod: lamp_8_cobra(m, lod), (900, 350), "ground"),
    ("lamp-column-8-banner", lambda m, lod: lamp_8_banner(m, lod), (900, 350), "ground"),
    ("lamp-column-10", lambda m, lod: lamp_column(m, lod, 10.0, .085, .05, 1.5, (.7, .34), seed=4), (900, 350), "ground"),
    ("lamp-column-10-twin", lambda m, lod: lamp_column(m, lod, 10.0, .085, .05, 1.5, (.7, .34), twin=True, seed=5), (900, 350), "ground"),
    ("lamp-column-12", lambda m, lod: lamp_column(m, lod, 12.0, .1, .055, 1.8, (.8, .38), seed=6), (900, 350), "ground"),
    ("heritage-bishops-crook", lambda m, lod: bishops_crook(m, lod), (1500, 600), "ground"),
    ("heritage-bishops-crook-double", lambda m, lod: bishops_crook(m, lod, double=True), (1500, 600), "ground"),
    ("heritage-windsor", windsor, (1400, 550), "ground"),
    ("heritage-windsor-wall", windsor_wall, (1400, 550), "wall"),
    ("embankment-dolphin-lamp", dolphin_lamp, (2500, 800), "ground"),
    ("wall-lantern", wall_lantern, (400, 150), "wall"),
    ("wall-bracket-led", wall_bracket_led, (400, 150), "wall"),
]


def main():
    build_all(ASSETS)


if __name__ == "__main__":
    main()
