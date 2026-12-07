"""Ring-fenced statue pilot (tools/assets/statues): every statue's <name>.glb (LOD0) and <name>-lod1.glb keep to the recipe's
budgets, carry vertex colour and no textures, cull back faces over closed islands and stand on their base centre (glTF +Y up);
the committed files (all but raw/) stay within the repo-weight ring-fence."""
import json
from pathlib import Path

import numpy as np
import pytest

from _glb_helpers import accessor, read

STATUES = sorted((Path(__file__).resolve().parents[1] / "statues").glob("*/recipe.json"))


def lod(glb):
    """(gltf, positions, triangles) over every primitive of a GLB, indices offset into one position array."""
    gltf, binary = read(glb)
    pos, tris = [], []
    for p in (p for m in gltf["meshes"] for p in m["primitives"]):
        tris.append(accessor(gltf, binary, p["indices"]).reshape(-1, 3) + sum(map(len, pos)))
        pos.append(accessor(gltf, binary, p["attributes"]["POSITION"]))
    return gltf, np.vstack(pos), np.vstack(tris)


def closed(pos, tris):
    """Welded by position, every directed edge is matched by its reverse: no holes and a consistent winding."""
    _, weld = np.unique(pos.round(5), axis=0, return_inverse=True)
    t = weld.ravel()[tris]
    a, b = t.ravel(), np.roll(t, -1, 1).ravel()
    n = weld.max() + 1
    fwd, back = np.unique(a * n + b, return_counts=True), np.unique(b * n + a, return_counts=True)
    return np.array_equal(fwd[0], back[0]) and np.array_equal(fwd[1], back[1])


@pytest.mark.parametrize("recipe", STATUES, ids=lambda p: p.parent.name)
def test_statue_budget_colour_culling_and_pivot(recipe):
    r = json.loads(recipe.read_text(encoding="utf-8"))
    count = {}
    for key, glb in (("lod0", f"{r['name']}.glb"), ("lod1", f"{r['name']}-lod1.glb")):
        gltf, pos, tris = lod(recipe.parent / glb)
        assert not gltf.get("images") and not gltf.get("textures"), glb
        assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"]), glb
        assert not any(m.get("doubleSided") for m in gltf["materials"]), (glb, "back faces must cull")
        assert closed(pos, tris), (glb, "every island must be closed")
        count[key] = len(tris)
        assert len(tris) <= r[key], (glb, len(tris))
        lo, hi = pos.min(0), pos.max(0)
        assert abs(lo[1]) < 1e-3 and np.allclose((lo + hi)[[0, 2]] / 2, 0, atol=.05), (glb, lo, hi)
    assert count["lod1"] < count["lod0"] / 2


@pytest.mark.parametrize("recipe", STATUES, ids=lambda p: p.parent.name)
def test_statue_repo_weight(recipe):
    """Committed files at most 4 MB per statue; sources/ GLBs at most 25k triangles (raw/ is git-ignored and archived)."""
    files = [p for p in recipe.parent.rglob("*") if p.is_file() and "raw" not in p.relative_to(recipe.parent).parts]
    assert sum(p.stat().st_size for p in files) <= 4 << 20
    for src in recipe.parent.glob("sources/*.glb"):
        assert len(lod(src)[2]) <= 25000, src.name
