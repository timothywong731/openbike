"""Railway kit (tools/assets/rail.py, release 1.4), checked on the exported GLBs. Positions are converted back to the script's Blender
frame (x across the track, y along it, z up) so the numbers read as rail.py writes them.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_rail_kit.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import _variation as var
import glb_inspect as gi

ROOT = Path(__file__).resolve().parents[3]
RAIL = ROOT / "game/assets/models/rail"
MANIFEST = json.loads((ROOT / "game/assets/manifest/rail-kit.json").read_text(encoding="utf-8"))
FROZEN = [   # the ids the world-data and placement work builds against: never rename
    "rail-sleeper-concrete", "rail-sleeper-timber", "rail-conductor-rail-insulator", "rail-buffer-stop", "rail-cable-trough-2m",
    "rail-location-case", "rail-reb", "rail-signal-led-3", "rail-signal-ground", "rail-signal-gantry-2track", "rail-mileage-post",
    "rail-ole-mast", "rail-ole-portal-2", "rail-ole-portal-4", "rail-ole-headspan",
    "rail-fence-palisade-3m", "rail-fence-mesh-3m", "rail-fence-post-concrete",
    "rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill", "rail-viaduct-pier-concrete", "rail-girder-span-15m",
    "rail-cutting-wall-10m", "rail-footbridge-span", "rail-footbridge-stair",
    "rail-platform-edge-10m", "rail-platform-canopy-bay", "rail-platform-canopy-modern", "rail-platform-shelter", "rail-platform-lamp",
    "rail-platform-bench", "rail-platform-sign-blank", "rail-help-point", "rail-ticket-gate-line",
]
LOD1 = {a["name"] for a in MANIFEST["assets"] if a["lod1"]}
GLBS = FROZEN + [n + "-lod1" for n in FROZEN if n in LOD1]
# id -> {axis: (min, max)} in the Blender frame, the dimensions the placement code relies on (+-3 cm)
EXTENT = {
    "rail-sleeper-concrete": {0: (-1.25, 1.25), 1: (-.14, .14)},
    "rail-sleeper-timber": {0: (-1.3, 1.3), 1: (-.125, .125)},
    "rail-cable-trough-2m": {1: (-1, 1)},
    "rail-fence-palisade-3m": {1: (-1.5, 1.5), 2: (0, 2.4)},
    "rail-fence-mesh-3m": {1: (-1.5, 1.5), 2: (0, 2.4)},
    "rail-viaduct-bay-brick": {0: (-4.75, 4.75), 1: (-5, 5), 2: (0, 8.1)},
    "rail-viaduct-bay-brick-infill": {0: (-4.75, 4.75), 1: (-5, 5), 2: (0, 8.1)},
    "rail-viaduct-pier-concrete": {0: (-4.2, 4.2), 1: (-12.5, 12.5), 2: (0, 8.6)},
    "rail-girder-span-15m": {1: (-7.5, 7.5)},
    "rail-cutting-wall-10m": {1: (-5, 5), 2: (0, 4.0)},
    "rail-footbridge-span": {0: (-6, 6)},
    "rail-footbridge-stair": {2: (0, 7.1)},
    "rail-platform-edge-10m": {0: (-.75, .75), 1: (-5, 5), 2: (0, .125)},
    "rail-platform-canopy-bay": {1: (-3, 3)},
    "rail-platform-canopy-modern": {1: (-3, 3)},
    "rail-ole-portal-2": {0: (-4.8, 4.8)},
}
TILES = ["rail-cable-trough-2m", "rail-fence-palisade-3m", "rail-fence-mesh-3m", "rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill",
         "rail-viaduct-pier-concrete", "rail-cutting-wall-10m", "rail-platform-edge-10m", "rail-platform-canopy-bay",
         "rail-platform-canopy-modern"]
PAINTED = {n for n in FROZEN if n in {a["name"] for a in MANIFEST["assets"] if "paint_hint" in a}}
SIGNALS = ["rail-signal-led-3", "rail-signal-gantry-2track", "rail-signal-ground"]
BUDGET = {"ground": 300, "small": 400, "medium": 2500, "fence": 1350, "structure": 4500}
CLASS = {n: "ground" for n in ("rail-sleeper-concrete", "rail-sleeper-timber", "rail-conductor-rail-insulator", "rail-cable-trough-2m",
                               "rail-platform-edge-10m")}
CLASS |= {n: "small" for n in ("rail-location-case", "rail-signal-ground", "rail-mileage-post", "rail-fence-post-concrete",
                               "rail-platform-sign-blank", "rail-help-point")}
CLASS |= {n: "fence" for n in ("rail-fence-palisade-3m", "rail-fence-mesh-3m")}
CLASS |= {n: "structure" for n in ("rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill", "rail-viaduct-pier-concrete",
                                   "rail-girder-span-15m", "rail-cutting-wall-10m")}


def blender(name):
    """(vertices in the Blender frame, triangle count)."""
    mesh = gi.combine(gi.load(RAIL / f"{name}.glb"))
    v = mesh.vertices
    return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), len(mesh.faces)


def mask(name):
    gltf, binary = raw.read(RAIL / f"{name}.glb")
    attrs = [p["attributes"] for p in gltf["meshes"][0]["primitives"]]
    assert all("TEXCOORD_1" in a for a in attrs), (name, attrs)
    return {var.decode(tuple(uv)) for a in attrs for uv in raw.accessor(gltf, binary, a["TEXCOORD_1"])}


def test_manifest_lists_the_frozen_ids():
    assert MANIFEST["dir"] == "res://assets/models/rail/"
    assert [a["name"] for a in MANIFEST["assets"]] == FROZEN
    assert all(a["kit_row"] in range(36, 41) for a in MANIFEST["assets"])
    for a in MANIFEST["assets"]:
        for slot, tints in a.get("paint_hint", {}).items():
            assert slot in ("1", "2", "3") and tints and all(len(t) == 7 and t[0] == "#" for t in tints), a


def test_no_other_glbs():
    assert {p.stem for p in RAIL.glob("*.glb")} == set(GLBS)


@pytest.mark.parametrize("name", GLBS)
def test_pivot_and_extent(name):
    pos = blender(name)[0]
    lo, hi = pos.min(0), pos.max(0)
    assert lo[2] == pytest.approx(0, abs=1e-4), (name, "base on z 0")
    assert lo[0] <= 0 <= hi[0] and lo[1] <= 0 <= hi[1], (name, lo, hi)
    for axis, (a, b) in EXTENT.get(name.removesuffix("-lod1"), {}).items():
        assert lo[axis] == pytest.approx(a, abs=.03) and hi[axis] == pytest.approx(b, abs=.03), (name, axis, lo, hi)


@pytest.mark.parametrize("name", GLBS)
def test_budget_size_and_materials(name):
    base = name.removesuffix("-lod1")
    tris = blender(name)[1]
    budget = BUDGET[CLASS.get(base, "medium")]
    assert tris <= (budget if name == base else min(budget * .4, 1500)), (name, tris)
    assert (RAIL / f"{name}.glb").stat().st_size < 400_000, name
    gltf, _ = raw.read(RAIL / f"{name}.glb")
    assert "images" not in gltf and len(gltf["materials"]) <= 2, name
    assert {m["name"] for m in gltf["materials"]} <= {"London Finish", "London Glazing"}, name


def test_kit_is_small():
    assert sum(p.stat().st_size for p in RAIL.glob("*.glb")) < 15_000_000


@pytest.mark.parametrize("name", sorted(LOD1))
def test_lod1_is_cheaper_with_the_same_bounds(name):
    (near, n0), (far, n1) = blender(name), blender(name + "-lod1")
    assert n1 < n0, (name, n0, n1)
    assert np.allclose(near.min(0), far.min(0), atol=.05) and np.allclose(near.max(0), far.max(0), atol=.05), \
        (name, near.min(0), far.min(0), near.max(0), far.max(0))


def section(pos, y):
    return {(round(x, 3), round(z, 3)) for x, _, z in pos[np.abs(pos[:, 1] - y) < 1e-4]}


@pytest.mark.parametrize("name", TILES + [n + "-lod1" for n in TILES if n in LOD1])
def test_units_tile_end_to_end(name):
    """Every vertex on a unit's +Y end is on its -Y end: the next unit carries each member on."""
    pos = blender(name)[0]
    lo, hi = pos[:, 1].min(), pos[:, 1].max()
    assert lo == pytest.approx(-hi, abs=1e-3), (name, "centred along the track", lo, hi)
    far, near = section(pos, hi), section(pos, lo)
    assert far and far <= near, (name, sorted(far - near)[:8])


def test_viaduct_bays_alternate():
    """The plain and the infilled bay share their end section, so they mix in one run."""
    a, b = blender("rail-viaduct-bay-brick")[0], blender("rail-viaduct-bay-brick-infill")[0]
    assert section(a, 5) == section(b, 5) and section(a, -5) == section(b, -5)


@pytest.mark.parametrize("name", GLBS)
def test_mask_uv(name):
    codes = mask(name)
    base = name.removesuffix("-lod1")
    paints = {p for p, _ in codes}
    if base in PAINTED:
        assert paints - {0}, (name, "painted faces on a paint slot", paints)
        hint = {int(s) for s in next(a for a in MANIFEST["assets"] if a["name"] == base)["paint_hint"]}
        assert paints - {0} <= hint, (name, paints, hint)
    else:
        assert paints == {0}, (name, paints)
    slots = {(code - 1) // 8 for _, code in codes if code}
    assert slots <= {0, 1, 2}, (name, slots)
    if base in SIGNALS:
        aspects = {code for _, code in codes if code and (code - 1) // 8 == 0}
        assert len(aspects) >= 2, (name, "lit aspects by state", aspects)


def test_ole_wires_at_the_contract_heights():
    for name in ("rail-ole-mast", "rail-ole-portal-2", "rail-ole-portal-4", "rail-ole-headspan"):
        pos = blender(name)[0]
        stub = pos[np.abs(pos[:, 1]) > .59]   # the wire stubs' ends
        heights = sorted({round(z, 1) for z in stub[:, 2]})
        assert any(abs(z - 4.7) < .05 for z in heights) and any(abs(z - 6.1) < .05 for z in heights), (name, heights)
