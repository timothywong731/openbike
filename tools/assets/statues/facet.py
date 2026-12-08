"""Turn TRELLIS.2 shapes into one faceted, flat-shaded, vertex-coloured low-poly statue (LOD0 and LOD1 GLBs).

    blender -b --factory-startup --python-exit-code 1 --python tools/assets/statues/facet.py -- <statue>/recipe.json [--review]
    blender -b --factory-startup --python-exit-code 1 --python tools/assets/statues/facet.py -- --shrink <raw.glb> <statue>/sources/<element>.glb

The recipe (paths relative to it) lists the parts: each is a shape GLB from comfy/image_to_3d_trellis2.json (or its
--shrink copy in sources/), turned upright (rotate_deg, XYZ Euler, applied first), scaled to height_m, optionally mirrored
and turned (yaw_deg), and set down with its base centre at `at` (metres, Blender axes: -Y is the statue's front, Z up);
cut_below_m trims a plinth the image model added. cut_boxes ([[x0, y0, z0], [x1, y1, z1]] each, in those placed axes)
boolean out whatever lies inside them (extra wheels, stray plinths). A part with "procedural": true is a GLB a
per-statue Blender helper built in place, in metres: it skips the placing and keeps all its islands. Each other part is
stripped of crumbs; all are collapse-decimated to `share` of the LOD0 budget and `share_lod1` (default `share`) of the
LOD1 budget; voxel_m > 0 voxel-remeshes it first (chunky shapes only). An optional base slab ties the parts together.
Every cut is closed over, so each island stays a closed solid and the material can cull back faces. Each face gets one
colour (bronze: dark green-brown patina, lighter on worn ridges, verdigris on rain-washed tops; dark-bronze: the same,
near-black, barely warm, grey-green ridges; gilt: warm gold; marble:
warm off-white, pale grey creases; sandstone: pale weathered buff-grey), so the facets read under any light with no
textures.

Output: <recipe dir>/<name>.glb (LOD0) and <name>-lod1.glb (LOD1), like the trees' -lod1 files, glTF +Y up, pivot at the
base centre, front +Z. --review also renders <name>-review.jpg (at most 800 KB): front, right side, rear; three-quarter,
top, three-quarter LOD1; two road-level views (eye 1.5 m, 30 m and 60 m out, on a stand-in plinth `plinth_m` high) and
the concept images, under a low warm sun with a 1.8 m figure for scale.
--shrink collapse-decimates a raw TRELLIS GLB to at most SOURCE_TRIS triangles for git, so facet.py rebuilds without a GPU.
"""
import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent

SOURCE_TRIS = 25000
# sRGB: (cavity, body, worn ridge), plus material roughness/metallic like the repo's landmark Iron/Dome gold. The bodies are
# the art bible albedos (docs/art/art-bible.md section 2): bronze (statuary), gilt (checked) and, for marble, which it does
# not list, Portland stone, its measured warm off-white. Sandstone has no entry: a weathered, greyer take on frontages.py's.
FINISH = {
    "bronze": dict(cols=("1e2019", "59504e", "8a7654"), green="4e5a47", rough=.53, metal=.25),
    # the Landseer lions' near-black patina (as Napier's and George IV's read): golden-hour sun on their broad flanks read gold, and
    # (0.17 review) the warm-brown body (red 1.36x blue, linear) read orange-brown in it, flank saturation 0.53 against the concept's
    # 0.10-0.14. Since wave G the body is a barely warm black (red 1.13x blue) and the worn ridges a grey-green, not brown: a neutral
    # or greenish body read blue-steel under the overcast sky (saturation 0.26). Specular 0.2-1.0, roughness 0.4-0.5, metallic 0.5-0.8
    # and a halved albedo were measured too (game/assets/SOURCES.md): the ones that took the golden-hour flank under 0.4 turned the
    # lions pale tan, glinting or blue-black at midday, so the material stays as below
    "dark-bronze": dict(cols=("121311", "2c2b29", "44453f"), green="36402f", rough=.7, metal=.1),
    "gilt": dict(cols=("8a5a1a", "d9a52a", "f3cf6a"), green=None, rough=.34, metal=.5),
    "marble": dict(cols=("aaa59d", "ebddc4", "f7f0e3"), green=None, rough=.45, metal=0),
    "sandstone": dict(cols=("857c6c", "c2b49a", "dcd0b8"), green=None, rough=.85, metal=0),
}


def lin(hexstr):
    c = np.array([int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def arrays(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    loops = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", loops)
    start = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_start", start)
    total = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_total", total)
    return co.reshape(-1, 3), loops, start, total


def new_mesh(name, co, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in co], [], faces)
    me.update()
    return me


def import_shape(path):
    """All meshes in one GLB, world transforms applied, as one mesh (Blender axes)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    co_all, faces = [], []
    for o in new:
        if o.type != "MESH":
            continue
        co, loops, start, total = arrays(o.data)
        co = np.c_[co, np.ones(len(co))] @ np.array(o.matrix_world).T
        base = sum(len(c) for c in co_all)
        faces += [tuple(loops[s:s + t] + base) for s, t in zip(start, total)]
        co_all.append(co[:, :3])
    for o in new:
        bpy.data.objects.remove(o)
    return new_mesh(path.stem, np.vstack(co_all), faces)


def evaluate(me, modifier, **props):
    """Apply one modifier through the depsgraph (no operators, no context) and return the new mesh."""
    ob = bpy.data.objects.new("work", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("m", modifier)
    for k, v in props.items():
        setattr(mod, k, v)
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    return out


def drop_crumbs(me, keep=0.02):
    """Delete islands smaller than `keep` of the largest one (TRELLIS floaters, remesh specks)."""
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, islands = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, island = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            island.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        islands.append(island)
    big = max(len(i) for i in islands)
    doomed = [f for i in islands if len(i) < keep * big for f in i]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bm.to_mesh(me)
    bm.free()
    return len(islands), len(islands) - sum(len(i) < keep * big for i in islands)


def decimate_to(me, target):
    """Collapse-decimate to at most `target` triangles (the modifier's ratio is approximate, so tighten until it fits)."""
    ratio, src = target / max(tris_of(me), 1), me
    for _ in range(8):
        out = evaluate(src, "DECIMATE", decimate_type="COLLAPSE", ratio=min(ratio, 1.0), use_collapse_triangulate=True)
        if tris_of(out) <= target:
            return out
        if ratio * tris_of(src) < .5 * tris_of(out):  # stalled: each hole (a spoke gap) is a handle collapse keeps
            print(f"WARNING decimation floor {tris_of(out)} > target {target}: give this part more share")
            return out
        ratio *= .97 * target / tris_of(out)
        bpy.data.meshes.remove(out)
    raise RuntimeError(f"could not decimate to {target}")


def place(me, part):
    """Stand the part up, scale it to height_m, mirror/turn it, and set its base centre on `at`."""
    me.transform(Euler([math.radians(a) for a in part.get("rotate_deg", (0, 0, 0))]).to_matrix().to_4x4())
    co = arrays(me)[0]
    lo, hi = co.min(0), co.max(0)
    s = part["height_m"] / (hi[2] - lo[2])
    m = Matrix.Diagonal((-s if part.get("mirror") else s, s, s, 1))
    m = Matrix.Rotation(math.radians(part.get("yaw_deg", 0)), 4, "Z") @ m
    m = Matrix.Translation(Vector(part.get("at", (0, 0, 0)))) @ m @ Matrix.Translation(-Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])))
    me.transform(m)
    if part.get("mirror"):
        me.flip_normals()


def slab(w, d, h):
    x, y = w / 2, d / 2
    co = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return new_mesh("base", np.array(co), faces)


def cut_below(me, z):
    """Drop everything under z (a concept plinth) and cap the cut, so the part stays closed."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1),
                           clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(me)
    bm.free()


def cut_box(me, lo, hi):
    """Boolean the axis-aligned box lo..hi out of the mesh; the exact solver closes the cut with the box's faces."""
    lo, hi = Vector(lo), Vector(hi)
    box = bpy.data.objects.new("cut", slab(*(hi - lo)))
    box.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    bpy.context.scene.collection.objects.link(box)
    out = evaluate(me, "BOOLEAN", operation="DIFFERENCE", solver="EXACT", object=box)
    bpy.data.objects.remove(box)
    return out


def open_edges(me):
    """Edges with one face: 0 when every island is closed."""
    ei = np.empty(len(me.loops), int)
    me.loops.foreach_get("edge_index", ei)
    return int((np.bincount(ei, minlength=len(me.edges)) == 1).sum())


def face_colours(me, finish, seed):
    """One colour per face from convexity (worn ridges lighter, hollows darker) and facing (verdigris on tops)."""
    f = FINISH[finish]
    co, loops, start, total = arrays(me)
    ed = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    vn = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", vn)
    vn = vn.reshape(-1, 3)
    nsum, cnt = np.zeros_like(co), np.zeros(len(co))
    for a, b in ((0, 1), (1, 0)):
        np.add.at(nsum, ed[:, a], co[ed[:, b]])
        np.add.at(cnt, ed[:, a], 1)
    lap = nsum / np.maximum(cnt, 1)[:, None] - co
    elen = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1).mean()
    convex = -(lap * vn).sum(1) / elen                       # > 0 on ridges, < 0 in hollows
    face_of_loop = np.repeat(np.arange(len(start)), total)
    fconv = np.bincount(face_of_loop, convex[loops]) / total
    fn = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", fn)
    up = fn.reshape(-1, 3)[:, 2]
    cav, body, worn = (lin(c) for c in f["cols"])
    t = np.clip(fconv * 2.2, -1, 1)[:, None]
    col = np.where(t > 0, body + (worn - body) * np.abs(t) ** 1.5, body + (cav - body) * (-t))
    if f["green"]:
        g = (np.clip((up - .45) / .4, 0, 1) * (t[:, 0] < .35) * .45)[:, None]
        col = col * (1 - g) + lin(f["green"]) * g
    rng = np.random.default_rng(seed)
    col *= rng.uniform(.9, 1.1, (len(col), 1))              # facet-to-facet flicker, fixed by the seed
    rgba = np.c_[np.repeat(np.clip(col, 0, 1), total, 0), np.ones(len(loops))]
    attr = me.color_attributes.new("Finish", "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", rgba.ravel())


def material(finish):
    name = finish.capitalize()
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    vc = nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Finish"
    mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = FINISH[finish]["rough"]
    bsdf.inputs["Metallic"].default_value = FINISH[finish]["metal"]
    mat.use_backface_culling = True  # exported as doubleSided false: every island is closed
    return mat


def join(name, pieces):
    """pieces: [(mesh, finish)] -> one flat-shaded object, one material slot per finish."""
    finishes = sorted({f for _, f in pieces})
    co_all, faces, mats, cols = [], [], [], []
    for me, fin in pieces:
        co, loops, start, total = arrays(me)
        base = sum(len(c) for c in co_all)
        faces += [tuple(loops[s:s + t] + base) for s, t in zip(start, total)]
        mats += [finishes.index(fin)] * len(start)
        rgba = np.empty(len(loops) * 4)
        me.color_attributes["Finish"].data.foreach_get("color", rgba)
        cols.append(rgba)
        co_all.append(co)
    me = new_mesh(name, np.vstack(co_all), faces)
    me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", [False] * len(faces))
    attr = me.color_attributes.new("Finish", "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", np.concatenate(cols))
    for fin in finishes:
        me.materials.append(material(fin))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build(recipe, root):
    lods = {"LOD0": recipe["lod0"], "LOD1": recipe["lod1"]}
    pieces = {k: [] for k in lods}
    base = recipe.get("base")
    for i, part in enumerate(recipe["parts"]):
        solid = import_shape(root / part["glb"])
        if not part.get("procedural"):  # a helper's GLB is already in place, in metres
            place(solid, {**part, "at": (0, 0, 0), "yaw_deg": 0, "mirror": False})
            cut = part.get("cut_below_m", 0)  # drops a concept plinth; the capped cut sinks into the base slab
            if cut:
                cut_below(solid, cut)
            place(solid, {"height_m": part["height_m"] - cut, "at": part.get("at", (0, 0, 0)),
                          "yaw_deg": part.get("yaw_deg", 0), "mirror": part.get("mirror", False)})
        for lo, hi in part.get("cut_boxes", []):
            solid = cut_box(solid, lo, hi)
        # The ComfyUI graph already makes a watertight solid, so voxel_m defaults to 0 (keep it); a Blender voxel
        # remesh only suits chunky shapes: anything thinner than voxel_m (wings, reins) falls apart.
        vox = part.get("voxel_m", recipe.get("voxel_m", 0))
        if vox:
            solid = evaluate(solid, "REMESH", mode="VOXEL", voxel_size=vox, adaptivity=0)
        islands = "all islands kept" if part.get("procedural") else "islands {} -> {}".format(*drop_crumbs(solid))
        print(f"part {i} {part['glb']}: {tris_of(solid)} tris, {islands}")
        for lod, budget in lods.items():
            me = decimate_to(solid, int(budget * part.get("share_" + lod.lower(), part["share"])))
            face_colours(me, part["finish"], i)
            pieces[lod].append((me, part["finish"]))
    if base:
        for lod in lods:
            me = slab(*base["size"])
            me.transform(Matrix.Translation(Vector(base.get("at", (0, 0, 0)))))
            face_colours(me, base["finish"], 99)
            pieces[lod].append((me, base["finish"]))
    obs = {lod: join(recipe["name"] + ("-lod1" if lod == "LOD1" else ""), pieces[lod]) for lod in lods}
    co = arrays(obs["LOD0"].data)[0]
    lo, hi = co.min(0), co.max(0)
    shift = Matrix.Translation(-Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])))
    for lod, ob in obs.items():
        ob.data.transform(shift)
        assert tris_of(ob.data) <= lods[lod], (ob.name, tris_of(ob.data))
    return obs


def export(ob, path, **opts):
    """Write one object as a GLB and check it carries no textures; returns its node's triangles and bounds."""
    for o in bpy.data.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False, export_cameras=False, export_lights=False, **opts)
    raw = path.read_bytes()
    _, _, length, jlen = struct.unpack_from("<4sIII", raw)
    gltf = json.loads(raw[20:20 + jlen])
    assert length == len(raw) and not gltf.get("images"), "GLB must carry no textures"
    assert not any(m.get("doubleSided") for m in gltf.get("materials", [])), "materials must cull back faces"
    node, = gltf["nodes"]
    prims = gltf["meshes"][node["mesh"]]["primitives"]
    pos = [gltf["accessors"][p["attributes"]["POSITION"]] for p in prims]
    return {node["name"]: dict(
        tris=sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in prims), open_edges=open_edges(ob.data),
        colour=all("COLOR_0" in p["attributes"] for p in prims), kib=len(raw) >> 10,
        min=[round(min(a["min"][k] for a in pos), 3) for k in range(3)],
        max=[round(max(a["max"][k] for a in pos), 3) for k in range(3)])}


def shrink(src, dst, target=SOURCE_TRIS):
    """A raw TRELLIS GLB as a git-sized source: collapse-decimated to `target` triangles, positions and indices only."""
    ob = bpy.data.objects.new(dst.stem, decimate_to(import_shape(src), target))
    bpy.context.scene.collection.objects.link(ob)
    dst.parent.mkdir(parents=True, exist_ok=True)
    return export(ob, dst, export_normals=False, export_texcoords=False, export_materials="NONE")


# ---------------------------------------------------------------- review sheet
def human(x, y):
    """A plain 1.8 m figure: legs, torso, arms and head as boxes and a sphere."""
    bm = bmesh.new()
    for (cx, cz, sx, sy, sz) in ((-.1, .43, .14, .16, .86), (.1, .43, .14, .16, .86), (0, 1.17, .42, .24, .62),
                                 (-.27, 1.1, .1, .12, .66), (.27, 1.1, .1, .12, .66)):
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((cx, 0, cz)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=.12, matrix=Matrix.Translation((0, 0, 1.68)))
    me = bpy.data.meshes.new("human")
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.new("human")
    next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.5, .5, .55, 1)
    me.materials.append(mat)
    ob = bpy.data.objects.new("human 1.8 m", me)
    ob.location = (x, y, 0)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def review(obs, recipe, root, path):
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("sky")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.42, .55, .78, 1)
    bg.inputs["Strength"].default_value = .7
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 4.5, (1, .76, .52), math.radians(2)
    sun.rotation_euler = Euler((math.radians(65), 0, math.radians(-40)))  # 25 deg up, from the front left
    scene.collection.objects.link(sun)
    lo = Vector(np.min(np.array(obs["LOD0"].bound_box), 0))
    hi = Vector(np.max(np.array(obs["LOD0"].bound_box), 0))
    top, foot = hi.z, hi - lo
    fig = human(hi.x + .8, hi.y + .8)  # rear right: beside the statue in the front, side and top views
    hi = Vector((hi.x + 1.2, hi.y + 1.0, max(hi.z, 1.8)))
    size, centre = hi - lo, (hi + lo) / 2
    ground = new_mesh("ground", np.array([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)]), [(0, 1, 2, 3)])
    gm = bpy.data.materials.new("ground")
    next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.36, .33, .28, 1)
    ground.materials.append(gm)
    scene.collection.objects.link(bpy.data.objects.new("ground", ground))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_end = 1000
    radius = size.length / 2
    views = [("front", (0, -1, 0), max(size.x, size.z)), ("right", (1, 0, 0), max(size.y, size.z)),
             ("rear", (0, 1, 0), max(size.x, size.z)), ("three-quarter", (.75, -1, .45), 0),
             ("top", (0, -.001, 1), max(size.x, size.y)), ("LOD1 three-quarter", (.75, -1, .45), 0)]
    tiles = []
    tmp = Path(bpy.app.tempdir)

    def shot():
        scene.render.filepath = str(tmp / f"view{len(tiles)}.png")
        bpy.ops.render.render(write_still=True)
        tiles.append(load_px(scene.render.filepath, 720))

    for label, d, extent in views:
        lod1 = label.startswith("LOD1")
        obs["LOD0"].hide_render, obs["LOD1"].hide_render = lod1, not lod1
        d = Vector(d).normalized()
        cam.data.type = "ORTHO" if extent else "PERSP"
        cam.data.ortho_scale = extent * 1.08
        cam.data.lens = 50
        cam.location = centre + d * radius * (3 if extent else 2.6)
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        shot()
    # Road level: a rider's eye (1.5 m) 30 m and 60 m out in front, the statue on a stand-in plinth at its real mounting
    # height; each tile is a 720 px crop of the game's 70 degree, 1080 px tall view, so the statue shows at its true size.
    plinth = recipe.get("plinth_m", 0)
    obs["LOD0"].hide_render, obs["LOD1"].hide_render = False, True
    obs["LOD0"].location.z = plinth
    if plinth:
        pm = bpy.data.materials.new("plinth")
        next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*lin("ebddc4"), 1)
        stand = slab(foot.x + .4, foot.y + .4, plinth)  # the statue's footprint is centred on the origin
        stand.materials.append(pm)
        stand = bpy.data.objects.new("plinth", stand)
        scene.collection.objects.link(stand)
    cam.data.type = "PERSP"
    cam.data.angle = 2 * math.atan(math.tan(math.radians(35)) * 720 / 1080)
    aim = Vector((0, 0, plinth + top / 2))
    for dist in (30, 60):
        cam.location = (0, -dist, 1.5)
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        shot()
    obs["LOD0"].location.z = 0
    concepts = [root / c for c in recipe.get("concepts", []) if (root / c).exists()]  # raw/ may be archived away
    panel = np.ones((720, 720, 4), np.float32)
    x = 0
    for c in concepts:
        c = load_px(str(c), 720 // len(concepts))
        panel[:c.shape[0], x:x + c.shape[1]] = c
        x += c.shape[1]
    tiles.append(panel)
    rows = [np.concatenate(tiles[r * 3:r * 3 + 3], axis=1) for r in range(3)]
    sheet = np.concatenate(rows[::-1], axis=0)  # Blender images are bottom-up: first row on top
    img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    img.pixels.foreach_set(sheet.ravel())
    img.file_format = "JPEG"
    for quality in (90, 80, 70, 60, 50):
        img.save(filepath=str(path), quality=quality)
        if path.stat().st_size <= 800 << 10:
            break
    assert path.stat().st_size <= 800 << 10, path
    bpy.data.objects.remove(fig)


def load_px(file, width):
    """Load a PNG as a (h, w, 4) float array scaled (nearest) to `width` wide."""
    img = bpy.data.images.load(file)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    nh = int(h * width / w)
    px = px[(np.arange(nh) * h / nh).astype(int)][:, (np.arange(width) * w / width).astype(int)]
    bpy.data.images.remove(img)
    return px


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args[0] == "--shrink":
        print("@@JSON@@" + json.dumps(shrink(Path(args[1]), Path(args[2]))))
        return
    recipe_path = Path(args[0]).resolve()
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    root = recipe_path.parent
    obs = build(recipe, root)
    report = {}
    for ob in obs.values():
        report.update(export(ob, root / f"{ob.name}.glb", export_vertex_color="NAME", export_vertex_color_name="Finish"))
    print("@@JSON@@" + json.dumps(report))
    assert all(r["colour"] for r in report.values()), "every primitive needs COLOR_0"
    if "--review" in args:
        review(obs, recipe, root, root / f"{recipe['name']}-review.jpg")
        print("review", root / f"{recipe['name']}-review.jpg")


if __name__ == "__main__":
    main()
