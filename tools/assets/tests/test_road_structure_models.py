"""Road structures (tools/assets/road_structures.py, street furniture 1.4): W-beams, step barriers and bridge parapets, checked on the
exported GLBs in the frame the game places them by (glTF: +Y up, a run along +X from x 0, the traffic face at z 0).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_road_structures.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import _variation as var
import glb_inspect as gi

ROOT = Path(__file__).resolve().parents[3]
STREET = ROOT / "game/assets/models/street"
MANIFEST = json.loads((ROOT / "game/assets/manifest/road-structures.json").read_text(encoding="utf-8"))
# id -> (length, height, z back or None for the two-sided pieces centred on z 0, half-width)
BOUNDS = {
    "rs-wbeam-2m": (2, .765, .35), "rs-wbeam-2m-dent": (2, .765, .35), "rs-wbeam-end": (4, .765, .585),
    "rs-step-barrier-2m": (2, .9, None), "rs-step-barrier-end": (2, .9, None),
    "rs-parapet-concrete-2m": (2, 1.25, .40), "rs-parapet-concrete-2m-old": (2, 1.25, .40),
    "rs-parapet-brick-2m": (2, 1.3, .50), "rs-parapet-brick-pier": (.6, 1.5, .6), "rs-parapet-steel-2m": (2, 1.15, .35),
}
ENDS = {"rs-wbeam-end": "rs-wbeam-2m", "rs-step-barrier-end": "rs-step-barrier-2m"}   # the end's x L meets its unit's x 0
LOD1 = {a["name"] for a in MANIFEST["assets"] if a["lod1"]}
GLBS = [n for n in BOUNDS] + [n + "-lod1" for n in BOUNDS if n in LOD1]


def verts(name):
    mesh = gi.combine(gi.load(STREET / f"{name}.glb"))
    return mesh.vertices, len(mesh.faces)


def mask(name):
    gltf, binary = raw.read(STREET / f"{name}.glb")
    attrs = [p["attributes"] for p in gltf["meshes"][0]["primitives"]]
    assert all("TEXCOORD_1" in a for a in attrs), (name, attrs)
    return {var.decode(tuple(uv)) for a in attrs for uv in raw.accessor(gltf, binary, a["TEXCOORD_1"])}


def test_manifest_lists_every_model_on_row_35():
    assert MANIFEST["dir"] == "res://assets/models/street/"
    assert [a["name"] for a in MANIFEST["assets"]] == list(BOUNDS)
    assert all(a["kit_row"] == 35 for a in MANIFEST["assets"])
    assert LOD1 == set(BOUNDS) - set(ENDS)


@pytest.mark.parametrize("name", GLBS)
def test_frame_and_bounds(name):
    pos = verts(name)[0]
    lo, hi = pos.min(0), pos.max(0)
    length, height, back = BOUNDS[name.removesuffix("-lod1")]
    assert lo[0] == pytest.approx(0, abs=1e-3) and hi[0] == pytest.approx(length, abs=1e-3), (name, lo, hi)
    assert lo[1] == pytest.approx(0, abs=1e-4), (name, "feet on y 0", lo)
    assert hi[1] == pytest.approx(height, abs=.03), (name, hi)
    if back is None:   # two-sided, centred
        assert lo[2] == pytest.approx(-.3, abs=.01) and hi[2] == pytest.approx(.3, abs=.01), (name, lo, hi)
    else:              # one-sided: the traffic face on z 0, nothing in front of it but 1.5-3 mm decals
        assert -.01 <= lo[2] <= 0, (name, lo)
        assert hi[2] == pytest.approx(back, abs=.03), (name, hi)
        front = pos[np.abs(pos[:, 2]) < 1e-4]
        assert front[:, 0].max() == pytest.approx(length, abs=1e-3), (name, "the traffic face reaches the far end")
        start = 2.8 if name == "rs-wbeam-end" else 0   # the terminal flares back from x 2.8 to 0.25 m at x 0
        assert front[:, 0].min() == pytest.approx(start, abs=1e-3), (name, "the traffic face runs the unit's length")


@pytest.mark.parametrize("name", GLBS)
def test_mask_uv_slots(name):
    codes = mask(name)
    slots = {(code - 1) // 8 for _, code in codes if code}
    assert slots <= {0, 1}, (name, codes)
    if not name.endswith("-lod1"):
        assert slots == {0, 1}, (name, "both weathering slots", codes)
    paints = {p for p, _ in codes}
    assert paints == ({0, 1} if name.startswith("rs-parapet-steel") else {0}), (name, paints)


@pytest.mark.parametrize("name", GLBS)
def test_size(name):
    assert (STREET / f"{name}.glb").stat().st_size < 400_000, name


@pytest.mark.parametrize("name", sorted(LOD1))
def test_lod1_is_cheaper_with_the_same_bounds(name):
    (near, n0), (far, n1) = verts(name), verts(name + "-lod1")
    assert n1 < n0 <= 400 and n1 <= 120, (name, n0, n1)
    assert np.allclose(near.min(0), far.min(0), atol=.03) and np.allclose(near.max(0), far.max(0), atol=.03), name


def section(pos, x):
    return {(round(y, 3), round(z, 3)) for _, y, z in pos[np.abs(pos[:, 0] - x) < 1e-4]}


@pytest.mark.parametrize("name", [n for n in GLBS if n.removesuffix("-lod1") not in ENDS])
def test_units_tile_end_to_end(name):
    """Every vertex on the unit's far end is on its near end: the next unit carries each member on."""
    pos = verts(name)[0]
    far, near = section(pos, BOUNDS[name.removesuffix("-lod1")][0]), section(pos, 0)
    assert far and far <= near, (name, sorted(far - near)[:8])


@pytest.mark.parametrize("end", ENDS)
def test_ends_meet_their_unit(end):
    pos, unit = verts(end)[0], verts(ENDS[end])[0]
    joint = section(pos, BOUNDS[end][0])
    assert joint and joint <= section(unit, 0), (end, sorted(joint - section(unit, 0))[:8])
    assert pos[pos[:, 0] < .02][:, 1].max() < .35, (end, "ramped down at x 0")
