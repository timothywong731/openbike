"""The people on the pavements (tools/assets/pedestrians.py): what Walkers.cs relies on and the art bible's rules for a person, checked
on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_pedestrians.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "game/assets/models/pedestrians"
MANIFEST = json.loads((ROOT / "game/assets/manifest/pedestrians.json").read_text(encoding="utf-8"))
NAMES = [a["name"] for a in MANIFEST["assets"]]
BONES = {"root", "hips", "spine", "head"} | {f"{b}.{s}" for b in ("thigh", "shin", "upper_arm", "forearm") for s in "LR"}


def glb(name):
    gltf, binary = raw.read(DIR / f"{name}.glb")
    prim, = gltf["meshes"][0]["primitives"]
    get = lambda key: raw.accessor(gltf, binary, prim["attributes"][key])   # noqa: E731
    return gltf, binary, prim, get


def test_manifest_twelve_outfits_two_children():
    assert MANIFEST["dir"] == "res://assets/models/pedestrians/" and len(NAMES) == 12 == len(set(NAMES))
    assert sorted(a["group"] for a in MANIFEST["assets"]).count("pedestrian-child") == 2
    assert all(a["kit_only"] and a["kit_row"] == 21 for a in MANIFEST["assets"]), "the kit loads them for its view only"


@pytest.mark.parametrize("name", NAMES)
def test_size_ground_budget_and_finish(name):
    gltf, binary, prim, get = glb(name)
    p = get("POSITION")
    height = p[:, 1].max()
    assert abs(p[:, 1].min()) < 1e-5, "the soles on y = 0"
    assert (1.1 < height < 1.4) if "child" in name else (1.6 < height < 1.9), height
    assert abs(p[:, 0].min() + p[:, 0].max()) < .08, "centred between the feet"
    assert gltf["accessors"][prim["indices"]]["count"] // 3 <= 800
    assert [m["name"] for m in gltf["materials"]] == ["London Finish"]
    assert np.allclose(get("COLOR_0")[:, 3], 1)


@pytest.mark.parametrize("name", NAMES)
def test_faces_minus_z(name):
    """The shoes (the lowest 3 cm) reach further toward -z (forward, Godot) than +z."""
    p = glb(name)[3]("POSITION")
    feet = p[p[:, 1] < .03]
    assert -feet[:, 2].min() > feet[:, 2].max() + .05


@pytest.mark.parametrize("name", NAMES)
def test_rigid_parts_on_a_twelve_bone_rig(name):
    gltf, _, _, get = glb(name)
    skin, = gltf["skins"]
    assert {gltf["nodes"][j]["name"] for j in skin["joints"]} == BONES
    w = get("WEIGHTS_0")
    assert np.allclose(w.max(1), 1) and np.allclose(w.sum(1), 1), "each vertex wholly on one bone: the walk bends only the joints"


@pytest.mark.parametrize("name", NAMES)
def test_walk_and_idle_loop(name):
    gltf, binary, _, _ = glb(name)
    clips = {a["name"]: a for a in gltf["animations"]}
    assert set(clips) == {"walk", "idle"}
    for clip in clips.values():
        for ch in clip["channels"]:
            s = clip["samplers"][ch["sampler"]]
            v = raw.accessor(gltf, binary, s["output"])
            assert np.allclose(v[0], v[-1], atol=1e-4), f"{clip['name']}: the last frame is the first"
    times = raw.accessor(gltf, binary, clips["walk"]["samplers"][0]["input"])
    assert (.5 < times[-1] < .65) if "child" in name else (.9 < times[-1] < 1.1), "a natural cadence (the child steps quicker)"
