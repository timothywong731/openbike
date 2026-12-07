"""The understorey (tools/assets/understorey.py): clipped hedge sections that butt together when stretched along a line, 2 m flower
bed tiles, grass tufts; real size, on the ground, within budget, sway and leaf mask as the trees'.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_understorey.py
"""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import _glb_helpers as raw

URBAN = Path(__file__).resolve().parents[3] / "game/assets/models/urban"
HEDGES = ["hedge-0", "hedge-1"]
BEDS = [f"flowerbed-{c}" for c in ("red", "pink", "yellow", "purple")]
TUFTS = [f"grass-tuft-{i}" for i in range(3)]
BUDGET = {"hedge": 200, "flowerbed": 400, "grass-tuft": 64}


def asset(name):
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    primitive, = gltf["meshes"][0]["primitives"]
    a = primitive["attributes"]
    return SimpleNamespace(positions=raw.accessor(gltf, binary, a["POSITION"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                           uv=raw.accessor(gltf, binary, a["TEXCOORD_0"]),
                           triangles=raw.accessor(gltf, binary, primitive["indices"]).reshape(-1, 3))


@pytest.mark.parametrize("name", HEDGES + BEDS + TUFTS)
def test_on_the_ground_within_budget(name):
    t = asset(name)
    assert len(t.triangles) <= BUDGET[name.rsplit("-", 1)[0]]
    assert -.1 <= t.positions[:, 1].min() <= 0, "the base sits on the ground, sunk a little at most"
    assert np.all(t.rgba[t.positions[:, 1] <= 0, 3] < 1e-3), "nothing on the ground sways"


@pytest.mark.parametrize("name", HEDGES)
def test_hedge_sections_butt_together(name):
    """2 m long (x -1..1), every vertex at either end exactly on the end plane, and the two end rings alike: stretched sections along a
    line meet with no gap and no overlap. A clipped hedge is static."""
    t = asset(name)
    x = t.positions[:, 0]
    assert abs(x.min() + 1) < 1e-5 and abs(x.max() - 1) < 1e-5
    ends = [np.unique(t.positions[np.abs(x - s) < 1e-5][:, 1:].round(4), axis=0) for s in (-1, 1)]
    assert len(ends[0]) >= 8 and np.array_equal(ends[0], ends[1])
    assert .8 <= np.ptp(t.positions[:, 2]) <= 1.0 and 1.0 <= t.positions[:, 1].max() <= 1.25
    assert np.all(t.rgba[:, 3] == 0)


@pytest.mark.parametrize("name", BEDS)
def test_bed_tile_two_metres_square(name):
    t = asset(name)
    assert np.allclose([t.positions[:, 0].min(), t.positions[:, 0].max(), t.positions[:, 2].min(), t.positions[:, 2].max()],
                       [-1, 1, -1, 1], atol=1e-4), "a 2 x 2 m tile with nothing over its edge, so beds fill on a 2 m grid"
    assert t.positions[:, 1].max() < .6 and t.rgba[:, 3].max() <= .31, "low planting that only stirs"


@pytest.mark.parametrize("name", HEDGES + BEDS + TUFTS)
def test_leaf_mask(name):
    t = asset(name)
    u = t.uv[t.triangles[:, 0], 0]
    assert set(np.unique(u)) <= {0.0, 1.0} and u.mean() > .9, "planting is leaves (the bed's soil is not)"
