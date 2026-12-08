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


LIONS = Path(__file__).resolve().parents[3] / "game/assets/models/statues"


@pytest.mark.parametrize("glb", ["landseer-lion.glb", "landseer-lion-lod1.glb"])
def test_landseer_lion_patina_is_a_near_neutral_dark_bronze(glb):
    """Wave G re-finish (0.17 review: the flank read orange-brown, saturation 0.36-0.49 in the golden-hour sun against the concept's
    0.14): the dark-bronze body is a barely warm black, not 0.17's warm brown (median red 1.36x blue, linear), and not a neutral or
    greenish black either, which read blue-steel under the overcast sky. The faces' median linear colour has red 1.0-1.2x blue and
    stays dark (under 0.035), and the game's copy is the ring-fenced build."""
    gltf, binary = read(LIONS / glb)
    rgb = np.vstack([accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3] for m in gltf["meshes"] for p in m["primitives"]])
    r, g, b = np.median(rgb, 0)
    assert 1.0 <= r / b <= 1.2 and max(r, g, b) < .035, (r, g, b)
    assert (LIONS / glb).read_bytes() == (Path(__file__).resolve().parents[1] / "statues/landseer-lion" / glb).read_bytes()


@pytest.mark.parametrize("glb", ["landseer-lion.glb", "landseer-lion-lod1.glb"])
def test_landseer_lion_refinish_keeps_its_geometry(glb):
    """A re-finish only (no regeneration): positions and triangles as at 0.17.0 (e09ebd2)."""
    import subprocess
    import tempfile
    root = Path(__file__).resolve().parents[3]
    old = subprocess.run(["git", "show", f"e09ebd2:game/assets/models/statues/{glb}"], cwd=root, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / glb).write_bytes(old)
        _, p0, t0 = lod(Path(tmp) / glb)
    _, p1, t1 = lod(LIONS / glb)
    assert np.array_equal(t0, t1) and np.allclose(p0, p1, atol=1e-6)
