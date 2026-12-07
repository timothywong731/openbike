"""London's bus and cab (tools/assets/vehicles.py): the art bible's rules for a vehicle, and what Traffic.cs relies on, checked on the
exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_vehicles.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import glb_inspect as gi

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "game/assets/models/vehicles"
SIZE = {"bus": (2.55, 4.40, 11.20, .50), "cab": (1.80, 1.94, 4.60, .34)}   # width, height (the cab's to its sign), length, tyre radius
NAMES = [f"{v}{lod}" for v in SIZE for lod in ("", "-lod1")]


def points(name):
    return np.concatenate([m.vertices for m in gi.load(DIR / f"{name}.glb")])


@pytest.mark.parametrize("name", NAMES)
def test_size_pivot_and_ground(name):
    w, h, length, _ = SIZE[name.split("-")[0]]
    p = points(name)
    lo, hi = p.min(0), p.max(0)
    assert abs(lo[1]) < 1e-5, "the tyres touch y = 0"
    # the body's width, plus the bus's glass and pillars standing proud of its sides
    assert -.01 < hi[0] - lo[0] - w < .08 and abs(hi[1] - h) < .03 and abs(hi[2] - lo[2] - length) < .2, (lo, hi)
    assert abs(lo[0] + hi[0]) < .01 and abs(lo[2] + hi[2]) < .05, "the pivot is the footprint's centre"


@pytest.mark.parametrize("name", NAMES)
def test_budget_materials_and_finish(name):
    gltf, binary = raw.read(DIR / f"{name}.glb")
    prims = [p for m in gltf["meshes"] for p in m["primitives"]]
    tris = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in prims)
    assert tris <= (800 if name.endswith("lod1") else 2500), tris
    assert {m["name"] for m in gltf["materials"]} == {"London Finish", "London Glazing"}
    for p in prims:
        rgba = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])
        assert np.allclose(rgba[:, 3], 1), "rigid: alpha 1"


@pytest.mark.parametrize("vehicle", SIZE)
def test_wheels_turn_about_their_axles(vehicle):
    """LOD0: four wheel nodes under the body, named as Traffic.cs finds them, on their axle (y = the tyre radius), unrotated, left on
    -x, front on -z (glTF/Godot: the vehicle faces -z); LOD1 is a single mesh."""
    radius = SIZE[vehicle][3]
    gltf, _ = raw.read(DIR / f"{vehicle}.glb")
    nodes = gltf["nodes"]
    root, = [n for n in nodes if n["name"] == vehicle]
    wheels = {nodes[i]["name"]: nodes[i] for i in root.get("children", [])}
    assert sorted(wheels) == sorted(f"wheel-{e}-{s}" for e in ("front", "rear") for s in ("left", "right"))
    for name, n in wheels.items():
        x, y, z = n["translation"]
        assert abs(y - radius) < 1e-5 and "rotation" not in n and "scale" not in n, name
        assert (x < 0) == name.endswith("left") and (z < 0) == ("front" in name), name
    lod1, _ = raw.read(DIR / f"{vehicle}-lod1.glb")
    assert len(lod1["nodes"]) == 1 and len(lod1["meshes"]) == 1


@pytest.mark.parametrize("name", NAMES)
def test_head_lamps_face_forward(name):
    """The lamp swatch (warm white, glazing) sits at the front: glTF -z."""
    gltf, binary = raw.read(DIR / f"{name}.glb")
    lamp = np.array([.879, .791, .552])   # f1e6c4, linear
    found = []
    for m, node in ((gltf["meshes"][n["mesh"]], n) for n in gltf["nodes"] if "mesh" in n and "wheel" not in n["name"]):
        for p in m["primitives"]:
            rgb, pos = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3], raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            ratio = rgb / lamp
            found.append(pos[(np.ptp(ratio, axis=1) < .01) & (ratio.mean(1) > .7)])
    z = np.concatenate(found)[:, 2]
    assert len(z) and (z < 0).all(), "head lamps at the front"


def test_manifest_lists_both_with_far_lods():
    doc = json.loads((ROOT / "game/assets/manifest/vehicles.json").read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/vehicles/"
    assert {a["name"]: (a.get("lod1"), a.get("kit_only")) for a in doc["assets"]} == {"bus": (True, True), "cab": (True, True)}
