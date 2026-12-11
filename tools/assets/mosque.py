"""London Central Mosque (Frederick Gibberd, 1970-77; Historic England list entry 1452906), rebuilt from open data only (E8).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/mosque.py

Footprint: OSM way 5983916 (ODbL), the courtyard ranges' outline. Heights: the EA LiDAR 1 m DSM/DTM (OGL v3) as
tools/assets/_regents_survey.py measured them into regents_survey.json: the ground 33.49 m OD, the ranges' and the prayer hall's roof
43.9 m OD (10.4 m), the dome centred at 527408.5, 182699.3 with a 10.45 m radius, its crown 59.59 m OD (26.1 m), the minaret at
527394.6, 182714.8, its cap 73.11 m OD (39.6 m; the list entry's 44 m with the finial above, too thin for the DSM). The composition
follows the list entry: flat-roofed ranges round a courtyard, the prayer hall projecting east under the gold copper-alloy dome rising
through a circular roof opening, the white minaret with its roofed balcony of arched openings and a crescent finial, narrow full-height
four-centred arches with bronzed glazing. Commons photographs were looked at only.

Writes game/assets/models/landmarks/london-central-mosque.glb (and content/landmarks/london-central-mosque.blend) about HeritageDressing's
site (527382, 182715.23): x east, y north, z metres OD. Two materials: "Stone" (HeritageDressing's stone shader) and "Dome gold".
"""
import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regents import FINISH, Mesh, ccw, frame_of, inset, linear  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SITE = (527382.0, 182715.23)
S = json.loads((Path(__file__).resolve().parent / "regents_survey.json").read_text(encoding="utf-8"))["mosque"]
TONES = {"stone": linear("e9e5dc"), "glass": linear("3d3328"), "mosaic": linear("f4f2ec"), "gold": linear("d9a52a"),
         "gold dark": linear("b8861f")}


def build():
    stone, gold = Mesh(), Mesh()
    g = S["ground"]
    roof = S["ranges"]
    ring = ccw([(x - SITE[0], y - SITE[1]) for x, y in S["footprint"]])
    stone.prism(ring, g - .8, roof, "stone")
    out, inn = inset(ring, -.3), inset(ring, .05)
    stone.band(out, inn, roof - .55, roof + .35, "stone")
    # narrow full-height four-centred arches, bronzed glazing in a white mosaic surround, every 4 m
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        frame, length = frame_of(a, b)
        n = int(length / 4.0)
        for k in range(n):
            x = (k + .5) * length / n
            stone.box(frame, x - 1.0, x + 1.0, -.06, .04, g + .6, roof - 1.0, "mosaic")
            stone.box(frame, x - .62, x + .62, -.06, .08, g + .9, roof - 2.6, "glass")
            v = [frame(x - .62, .08, roof - 2.62), frame(x + .62, .08, roof - 2.62), frame(x, .08, roof - 1.5),
                 frame(x - .62, -.06, roof - 2.62), frame(x + .62, -.06, roof - 2.62), frame(x, -.06, roof - 1.5)]
            stone.add(v, [(0, 1, 2), (3, 0, 2, 5), (1, 4, 5, 2)], "glass")
    # the dome: a white drum through the roof opening, then the gold dome, ribbed, with its finial and crescent
    cx, cy = S["dome"][0] - SITE[0], S["dome"][1] - SITE[1]
    r, crown = S["dome_radius"], S["dome"][2]
    spring = crown - r                        # a hemisphere to the measured crown
    stone.ring(cx, cy, [(roof - .4, r + .3), (spring - .6, r + .3), (spring - .6, r + .55), (spring + .02, r + .55)], 32, "stone")
    rings = [(spring + .0, r)] + [(spring + r * math.sin(math.pi / 2 * j / 10), r * math.cos(math.pi / 2 * j / 10)) for j in range(1, 10)]
    gold.ring(cx, cy, [(spring - .1, r - .05)] + rings + [(crown, .35)], 32, "gold")
    for j in range(16):   # the ribs: warm highlights at a distance
        ang = math.tau * j / 16
        pts = [(cx + rr * math.cos(ang), cy + rr * math.sin(ang), z) for z, rr in rings[:-2]]
        for p, q in zip(pts, pts[1:]):
            gold.add(_beam(p, q, .12), _BEAM_FACES, "gold dark")
    finial(gold, cx, cy, crown - .05, 2.4)
    # the minaret: a white shaft from the ranges, the roofed balcony of arched openings, the upper shaft, a gold cap to the measured top
    mx, my = S["minaret"][0] - SITE[0], S["minaret"][1] - SITE[1]
    top = S["minaret"][2]
    gallery = top - 9.6
    stone.ring(mx, my, [(g - .5, 2.3), (roof + 1.0, 2.3), (roof + 1.0, 1.75), (gallery, 1.6)], 16, "stone")
    stone.ring(mx, my, [(gallery - .1, 1.5), (gallery, 2.9), (gallery + .45, 2.9), (gallery + .45, 1.5)], 16, "stone")
    for j in range(8):
        ang = math.tau * (j + .5) / 8
        stone.ring(mx + 2.35 * math.cos(ang), my + 2.35 * math.sin(ang), [(gallery + .4, .2), (gallery + 2.9, .2)], 6, "stone", cap=False)
    stone.ring(mx, my, [(gallery + 2.85, 1.2), (gallery + 2.85, 2.75), (gallery + 3.4, 2.75), (gallery + 3.4, 1.4)], 16, "stone")
    stone.ring(mx, my, [(gallery + 3.35, 1.4), (top - 3.4, 1.35)], 16, "stone")
    gold.ring(mx, my, [(top - 3.45, 1.3), (top - 3.0, 1.55), (top - 1.6, 1.25), (top - .5, .5), (top, .1)], 16, "gold")
    finial(gold, mx, my, top - .05, 4.5)
    return stone, gold


_BEAM_FACES = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def _beam(a, b, w):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    ux, uy, uz = dx / length, dy / length, dz / length
    sx, sy, sz = -uy, ux, 0.0
    sl = math.hypot(sx, sy) or 1
    sx, sy = sx / sl * w / 2, sy / sl * w / 2
    tx, ty, tz = uy * sz - uz * sy, uz * sx - ux * sz, ux * sy - uy * sx
    tl = math.sqrt(tx * tx + ty * ty + tz * tz) or 1
    tx, ty, tz = tx / tl * w / 2, ty / tl * w / 2, tz / tl * w / 2
    return [(p[0] + i * sx + j * tx, p[1] + i * sy + j * ty, p[2] + j * tz) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def finial(m, x, y, z, h):
    """A gold finial: a rod with two orbs, a crescent opening upward at the top."""
    m.ring(x, y, [(z, .09), (z + h * .72, .07)], 6, "gold")
    m.ring(x, y, [(z + h * .2, .02), (z + h * .24, .25), (z + h * .3, .02)], 8, "gold", cap=False)
    m.ring(x, y, [(z + h * .5, .02), (z + h * .53, .18), (z + h * .58, .02)], 8, "gold", cap=False)
    c, rad = z + h * .82, h * .17
    pts = [(x + rad * math.cos(a), y, c + rad * math.sin(a)) for a in [math.pi * (1.15 + .7 * k / 8) for k in range(9)]]
    for p, q in zip(pts, pts[1:]):
        m.add(_beam(p, q, .07), _BEAM_FACES, "gold")


def write(meshes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["bng_origin"] = list(SITE)
    scene["authorship"] = "OpenBike original geometry (tools/assets/mosque.py). See content/landmarks/SOURCES.md."
    for name, m, rough, metal in meshes:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(m.verts, [], m.faces)
        mesh.update()
        tint = mesh.color_attributes.new(name="Stone and finish", type="FLOAT_COLOR", domain="CORNER")
        for poly, key in zip(mesh.polygons, m.finish):
            rgb = TONES[key]
            for li in poly.loop_indices:
                tint.data[li].color = (*rgb, 1.0)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        uv = mesh.uv_layers.new(name="Stone coordinates")
        for p in mesh.polygons:
            axis = max(range(3), key=lambda i: abs(p.normal[i]))
            for li in p.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = ((v.y, v.z), (v.x, v.z), (v.x, v.y))[axis]
        material = bpy.data.materials.new(name)
        nodes = material.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        color = nodes.new("ShaderNodeVertexColor")
        color.layer_name = tint.name
        material.node_tree.links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        mesh.materials.append(material)
        ob = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(ob)
        ob.select_set(True)
        print(f"[mosque] {name}: {m.tris()} tris")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "content/landmarks/london-central-mosque.blend"), compress=True)
    path = ROOT / "game/assets/models/landmarks/london-central-mosque.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_animations=False,
                              export_cameras=False, export_lights=False, export_yup=True)
    raw = path.read_bytes()
    magic, version, length, json_size = struct.unpack_from("<4sIII", raw)
    assert magic == b"glTF" and version == 2 and length == len(raw)
    gltf = json.loads(raw[20:20 + json_size])
    assert len(gltf["meshes"]) == 2 and all("COLOR_0" in p["attributes"] for mesh in gltf["meshes"] for p in mesh["primitives"])


if __name__ == "__main__":
    stone, gold = build()
    assert stone.tris() + gold.tris() <= 50000
    write([("Stone", stone, .86, 0.0), ("Dome gold", gold, .34, .18)])
