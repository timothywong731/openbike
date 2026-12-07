"""Ring-fenced statue pilot (tools/assets/statues): every statue GLB keeps to its recipe's LOD budgets, carries vertex colour and
no textures, and stands on its base centre (glTF +Y up)."""
import json
from pathlib import Path

import numpy as np
import pytest

import glb_inspect as gi
from _glb_helpers import read

STATUES = sorted((Path(__file__).resolve().parents[1] / "statues").glob("*/recipe.json"))


@pytest.mark.parametrize("recipe", STATUES, ids=lambda p: p.parent.name)
def test_statue_budget_colour_and_pivot(recipe):
    r = json.loads(recipe.read_text(encoding="utf-8"))
    glb = recipe.parent / f"{r['name']}.glb"
    gltf, _ = read(glb)
    assert not gltf.get("images") and not gltf.get("textures")
    assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"])
    meshes = {m.name: m for m in gi.load(glb)}
    assert set(meshes) == {f"{r['name']}_LOD0", f"{r['name']}_LOD1"}
    for lod in ("LOD0", "LOD1"):
        m = meshes[f"{r['name']}_{lod}"]
        assert len(m.faces) <= r[lod.lower()], (lod, len(m.faces))
        lo, hi = m.vertices.min(0), m.vertices.max(0)
        assert abs(lo[1]) < 1e-3 and np.allclose((lo + hi)[[0, 2]] / 2, 0, atol=.05), (lod, lo, hi)
    assert len(meshes[f"{r['name']}_LOD1"].faces) < len(meshes[f"{r['name']}_LOD0"].faces) / 2
