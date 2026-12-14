"""_variation: the UV2 paint and state encoding of furniture plan §4.3, and that it reaches the GLB as TEXCOORD_1."""
import json

import pytest

import _variation as var


def test_encoding_round_trips():
    assert var.godot_uv2() == (0.0, 1.0)                         # untouched: fixed paint, always shown
    for paint in range(4):
        for slot in range(7):
            for mask in range(1, 8):
                code = var.state_code(slot, mask)
                x, y = var.godot_uv2(paint, code)
                assert y < 0.25 and var.decode((x, y)) == (paint, code)
    assert var.state_code(0, 0b010) == 3                          # frontages Bay.shown: 1 + 8*slot + mask
    with pytest.raises(AssertionError):
        var.state_code(7, 1)                                      # slot 7 would read as always shown


def test_mask_exports_as_texcoord_1(blender_run, tmp_path):
    glb = tmp_path / "furn-variation.glb"
    out = blender_run(f'''
import bpy, bmesh
import _variation as var
bpy.ops.wm.read_factory_settings(use_empty=True)   # no default cube in the selection
mesh = bpy.data.meshes.new("cube")
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(mesh); bm.free()
mesh.materials.append(bpy.data.materials.new("London Finish"))
var.paint(mesh, 1)                       # the body: primary paint
var.paint(mesh, 2, faces=[0])            # a band
var.state(mesh, 3, 0b010, faces=[1])     # a sticker on state slot 3, shown in state 1
ob = bpy.data.objects.new("cube", mesh); bpy.context.collection.objects.link(ob)
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath={str(glb)!r}, use_selection=True, export_yup=True, export_animations=False)
print("@@ok")
''')
    assert "@@ok" in out
    import _glb_helpers
    gltf, binary = _glb_helpers.read(glb)
    attrs = gltf["meshes"][0]["primitives"][0]["attributes"]
    assert "TEXCOORD_1" in attrs, json.dumps(attrs)
    codes = {var.decode(tuple(uv)) for uv in _glb_helpers.accessor(gltf, binary, attrs["TEXCOORD_1"])}
    assert codes == {(1, 0), (2, 0), (1, var.state_code(3, 0b010))}, codes
