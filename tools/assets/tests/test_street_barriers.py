"""WP-B barriers and edges (tools/assets/street_barriers.py) and the urban mask retrofit, checked on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_barriers.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
STREET = ROOT / "game/assets/models/street"
BUDGET = {"flush": (300, None), "small": (400, 150), "medium": (2500, 800), "section": (900, 250)}


def assets(script):
    """(id, budget class, LOD1?) rows of a script's ASSETS table, read from its source (it imports bpy)."""
    src = (ROOT / "tools/assets" / script).read_text(encoding="utf-8")
    return [(n, c, lod == "True") for n, c, lod in re.findall(r'^    \("([a-z0-9-]+)", .*"(\w+)", (True|False)\),$', src, re.M)]


BARRIERS = assets("street_barriers.py")
# paint slot -> state codes each GLB carries (0: always shown); 3 = slot 0 shown in state 1, 2 = slot 0 in state 0, 10 = slot 1 in state 0
STATES = {
    "guard-rail": {0: [3], 1: [0]}, "guard-rail-visibility": {0: [3], 1: [0]}, "guard-rail-westminster": {0: [3], 1: [0]},
    "heras-panel": {1: [0], 3: [3]}, "jersey-barrier": {0: [0, 3]}, "planter-block": {0: [0, 2, 3]},
    "rising-bollard": {0: [0, 2]}, "lift-gate-3": {0: [0, 2, 3]}, "lift-gate-5": {0: [0, 2, 3]},
    "hvm-bollard-black": {1: [0], 2: [0]}, "hvm-bollard-city": {1: [0], 2: [0]},
}
RETROFIT = {"keep-left-bollard": {0}, "stone-bollard": {0}, "black-bollard": {1}, "banded-bollard": {0, 1}, "iron-rail": {1, 2},
            "rail-end": {1}, "rail-corner": {1, 2}, "iron-gate": {1, 2}, "hoop-fence": {1, 2}, "finial-fence": {1, 2}}


def glb(path):
    """The GLB's corners concatenated: positions (glTF: y up, z = -Blender y), normals, rgba, uv2, and triangles."""
    gltf, binary = raw.read(path)
    out, base = {k: [] for k in ("p", "n", "rgba", "uv2", "t")}, 0
    for prim in gltf["meshes"][0]["primitives"]:
        a = prim["attributes"]
        assert "TEXCOORD_1" in a, f"{path.name}: no Mask UV map"
        for k, key in (("p", "POSITION"), ("n", "NORMAL"), ("rgba", "COLOR_0"), ("uv2", "TEXCOORD_1")):
            out[k].append(raw.accessor(gltf, binary, a[key]))
        out["t"].append(raw.accessor(gltf, binary, prim["indices"]).reshape(-1, 3) + base)
        base += len(out["p"][-1])
    return {k: np.concatenate(v) for k, v in out.items()}


def slots(g):
    """paint slot -> sorted state codes, decoded as _variation.decode does."""
    out = {}
    for x, y in g["uv2"]:
        out.setdefault(round(x * 4), set()).add(round(y * 256) if y < .25 else 0)
    return {k: sorted(v) for k, v in sorted(out.items())}


def check_rules(path, budget):
    """The art bible's rules every WP-B GLB keeps."""
    g = glb(path)
    p, t, n = g["p"], g["t"], g["n"]
    assert len(t) <= budget, (path.name, len(t), budget)
    assert abs(p[:, 1].min()) < 1e-5, "the lowest vertex is on the ground"
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    for k in range(3):   # a quad's corners carry its polygon normal: a slightly non-planar quad's halves differ by < 0.02
        assert (np.einsum("ij,ij->i", n[t[:, k]], f) > .98).all(), "flat shaded: every corner carries its face's normal"
    assert g["rgba"].shape[1] == 3 or np.allclose(g["rgba"][:, 3], 1)
    painted = g["uv2"][:, 0] > .1
    rgb = g["rgba"][painted, :3]
    assert np.allclose(rgb, rgb[:, :1], atol=1e-3) and (rgb > .7).all() and (rgb < 1.001).all(), \
        "painted faces are white x occlusion (x cavity), the palette tints them"
    return g


def sections_tile(g):
    """A 2 m section spans x -1..1 (Blender x = glTF x) and its two ends show the same (y, z) outline, so runs butt seamlessly."""
    p = g["p"]
    assert np.isclose(p[:, 0].min(), -1, atol=1e-4) and np.isclose(p[:, 0].max(), 1, atol=1e-4)
    ends = [{tuple(v) for v in p[np.isclose(p[:, 0], x, atol=1e-4)][:, 1:].round(4)} for x in (-1, 1)]
    assert ends[0] == ends[1], sorted(ends[0] ^ ends[1])[:6]


def names(rows):
    return [(n + s, c, s == "-lod1") for n, c, lod in rows for s in ([""] + (["-lod1"] if lod else []))]


@pytest.mark.parametrize("name,cls,far", names(BARRIERS))
def test_barrier_rules(name, cls, far):
    g = check_rules(STREET / f"{name}.glb", BUDGET[cls][far])
    p = g["p"]
    if not name.startswith("lift-gate"):   # a lift gate's pivot is its housing, the arm runs along +x
        assert np.allclose((p.min(0) + p.max(0))[[0, 2]] / 2, 0, atol=.02), "the pivot is the footprint centre"


def test_lods_are_lighter():
    for name, _, lod in BARRIERS:
        if lod:
            assert len(glb(STREET / f"{name}-lod1.glb")["t"]) < len(glb(STREET / f"{name}.glb")["t"]), name


@pytest.mark.parametrize("name", sorted(STATES))
def test_paint_and_state_slots(name):
    assert slots(glb(STREET / f"{name}.glb")) == STATES[name]


@pytest.mark.parametrize("name", ["guard-rail", "guard-rail-visibility", "guard-rail-westminster"])
def test_guard_rail_tiles(name):
    sections_tile(glb(STREET / f"{name}.glb"))


@pytest.mark.parametrize("name", sorted(RETROFIT))
def test_urban_retrofit_masks(name):
    """The bollard and ironwork retrofit: painted faces carry the family's slots; the fixed ones (keep-left, stone) a blank mask."""
    g = check_rules(ROOT / f"game/assets/models/urban/{name}.glb", 10 ** 6)
    assert set(slots(g)) == RETROFIT[name]


def test_manifest():
    doc = json.loads((ROOT / "game/assets/manifest/street-barriers.json").read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/street/"
    rows = {"guard": 27, "heras": 27, "jersey": 27, "orca": 30, "wand": 30}
    want = {n: (lod, rows.get(n.split("-")[0], 28)) for n, _, lod in BARRIERS}
    assert {a["name"]: (a.get("lod1", False), a["kit_row"]) for a in doc["assets"]} == want
