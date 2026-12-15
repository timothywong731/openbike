"""The levels kit (tools/assets/levels_kit.py, W4 Task 6): the parapets, pier, stair flight and coping LevelsDressing tiles along
raised walkways, stairs and sunken-square rims, checked on the exported GLBs (glTF frame: +Y up, the run along +X).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_levels_kit.py
"""
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
URBAN = ROOT / "game/assets/models/urban"
BUDGET = {"parapet-glass": 400, "parapet-steel": 400, "balustrade-stone": 400, "wall-coping": 400, "deck-pier": 300, "stair-flight": 900}
RUNS = [n for n in BUDGET if n != "deck-pier"]   # tiled end to end along +X from the origin, x 0..1
RISE = {"stair-flight": .6}                      # what one unit climbs along its run
SOFFIT = .2                                      # the stair waist's soffit under its first riser's foot (levels_kit.SOFFIT)
GLBS = [n + s for n in BUDGET for s in ("", "-lod1")]


def read(name):
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    mesh, = gltf["meshes"]
    prims = mesh["primitives"]
    pos = np.vstack([raw.accessor(gltf, binary, p["attributes"]["POSITION"]) for p in prims])
    rgba = np.vstack([raw.accessor(gltf, binary, p["attributes"]["COLOR_0"]) for p in prims])
    tris = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in prims)
    return pos, rgba, tris, [gltf["materials"][p["material"]]["name"] for p in prims]


@pytest.mark.parametrize("name", GLBS)
def test_every_part_has_its_lod1(name):
    assert (URBAN / f"{name}.glb").exists(), name


@pytest.mark.parametrize("name", BUDGET)
def test_budgets_and_a_markedly_cheaper_lod1(name):
    near, far = read(name)[2], read(name + "-lod1")[2]
    assert near <= BUDGET[name], (name, near)
    assert far <= .6 * near, (name, near, far)


@pytest.mark.parametrize("name", GLBS)
def test_frame_length_and_heights(name):
    pos = read(name)[0]
    lo, hi = pos.min(0), pos.max(0)
    part = name.removesuffix("-lod1")
    assert hi[0] - lo[0] == pytest.approx(1.0, abs=.02), (name, lo, hi)
    if part == "deck-pier":   # centred on its point, standing on y 0, 1 m up to the soffit (R24)
        assert np.abs(lo[[0, 2]] + hi[[0, 2]]).max() < 1e-3, (name, lo, hi)
        assert (lo[1], hi[1]) == (pytest.approx(0, abs=1e-3), pytest.approx(1, abs=1e-3)), (name, lo, hi)
        return
    floor = -SOFFIT if part == "stair-flight" else 0   # the stair's waist hangs under its origin (R23)
    assert lo[0] == pytest.approx(0, abs=1e-3) and lo[1] == pytest.approx(floor, abs=1e-3), (name, lo)
    assert abs(lo[2] + hi[2]) < 1e-3, (name, "centred across the run", lo, hi)
    if part == "stair-flight":
        assert hi[2] - lo[2] == pytest.approx(3.0, abs=.02), (name, lo, hi)
        treads = pos[(pos[:, 0] > .01) & (pos[:, 0] < .99)]   # the steps: the strings and the waist end square at x 0 and 1
        assert treads[:, 1].max() == pytest.approx(.6, abs=.02), name   # the top tread: no handrail or post stands over them (R23)
    elif part == "wall-coping":
        assert hi[1] == pytest.approx(.35, abs=.02), (name, hi)
    else:
        assert hi[1] == pytest.approx(1.1, abs=.05), (name, hi)


@pytest.mark.parametrize("name", [n + s for n in RUNS for s in ("", "-lod1")])
def test_units_tile_end_to_end(name):
    """The far end's section, lowered by the unit's rise, is part of the near end's: the next unit carries every member on (the stair's
    strings and sloping soffit too)."""
    pos = read(name)[0]
    rise = RISE.get(name.removesuffix("-lod1"), 0)
    def section(x, dy=0.0):
        at = pos[np.abs(pos[:, 0] - x) < 1e-3]
        return {(round(y - dy, 3), round(z, 3)) for _, y, z in at}
    far, near = section(pos[:, 0].max(), rise), section(0.0)
    assert far and far <= near, (name, sorted(far - near)[:8])


@pytest.mark.parametrize("name", GLBS)
def test_vertex_colour_and_materials(name):
    _, rgba, _, materials = read(name)
    assert np.allclose(rgba[:, 3], 1), name                       # rigid: no sway
    assert rgba[:, :3].max() <= 1 and rgba[:, :3].min() > 0, name
    glazed = name.startswith("parapet-glass")
    assert materials == (["London Finish", "London Glazing"] if glazed else ["London Finish"]), (name, materials)
