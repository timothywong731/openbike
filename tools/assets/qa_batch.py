"""Run the vendored qa_check on many GLBs in one headless Blender 5.3 (build_assets.py calls it).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/qa_batch.py -- <list.json> <out.json>

list.json is a JSON list of GLB paths. Each GLB is loaded welded (the glTF importer splits every corner by normal, so each face would
be its own island and floating parts would pass unseen: qa_import.py's reason) and checked as one asset with the game profile and no
UV checks (the London kit is shaded by vertex colour). out.json maps each path to
{"pass", "tris", "floating" (parts), "inside_out" (parts), "zfighting" (triangle pairs), "errors": [first five], "error_count",
"warnings": count} or {"pass": false, "error"}.
"""
import json
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa_check  # noqa: E402


def load(path):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.images, bpy.data.actions):
        for block in list(collection):
            collection.remove(block)
    bpy.ops.import_scene.gltf(filepath=path, disable_bone_shape=True)   # a skinned GLB: no display icosphere for its bones
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(ob.data)
        bm.free()
    return obs


def check(path):
    obs = load(path)
    r = qa_check.run(objects=[o.name for o in obs], profile="game", uv=False)
    per = r["objects"].values()
    return {"pass": r["pass"], "tris": sum(m.get("tris", 0) for m in per), "floating": len(r["floating"]),
            "inside_out": sum(m.get("inside_out_islands", 0) for m in per), "zfighting": sum(z["tri_pairs"] for z in r["zfighting"]),
            "errors": r["errors"][:5], "error_count": len(r["errors"]), "warnings": len(r["warnings"])}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    with open(args[0], encoding="utf-8") as f:
        paths = json.load(f)
    out = {}
    for i, path in enumerate(paths):
        try:
            out[path] = check(path)
        except Exception as e:  # one broken GLB must not hide the others' results
            out[path] = {"pass": False, "error": f"{type(e).__name__}: {e}"}
        r = out[path]
        print(f"[qa] {i + 1}/{len(paths)} {path}: floating {r.get('floating')} inside-out {r.get('inside_out')} "
              f"z-fighting {r.get('zfighting')} tris {r.get('tris')}", flush=True)
    with open(args[1], "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
