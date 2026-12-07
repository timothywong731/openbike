"""The Mall's crowned lamp standard (tools/assets/mall_lamp.py), the art bible's reference asset: each rule of the bible it follows,
checked on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_mall_lamp.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
URBAN = ROOT / "game/assets/models/urban"
LODS = ["mall-crown-lamp", "mall-crown-lamp-lod1"]
SWATCHES = {"iron": "1c1b20", "gilt": "d9a52a", "glass": "d6c9a2"}   # mall_lamp.SWATCHES


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def lamp(name):
    """Per primitive (material): positions (glTF axes, y up), normals, RGBA, triangles; and the glTF document."""
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    mesh, = gltf["meshes"]
    parts = []
    for p in mesh["primitives"]:
        a = p["attributes"]
        parts.append(dict(material=gltf["materials"][p["material"]], positions=raw.accessor(gltf, binary, a["POSITION"]),
                          normals=raw.accessor(gltf, binary, a["NORMAL"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                          triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)))
    return parts, gltf


def swatch_of(rgb):
    """The swatch a linear vertex colour is (albedo x occlusion 0.72-1.0, art bible section 3), or None."""
    for name, hexcode in SWATCHES.items():
        s = linear(hexcode)
        r = rgb / s
        if .70 <= r.mean() <= 1.01 and np.abs(rgb - s * r.mean()).max() < .006:
            return name
    return None


@pytest.mark.parametrize("name", LODS)
def test_size_pivot_and_ground(name):
    p = np.concatenate([part["positions"] for part in lamp(name)[0]])
    lo, hi = p.min(0), p.max(0)
    assert abs(lo[1]) < 1e-6 and abs(hi[1] - 6.80) < .01, "stands on y = 0, 6.8 m to the cross"
    assert hi[0] - lo[0] < .8 and hi[2] - lo[2] < 1.5, "footprint: the lanterns across the kerb (z), the pedestal along it"
    foot = p[p[:, 1] < .01]
    assert np.abs(foot[:, [0, 2]].mean(0)).max() < .01, "the pivot is the pedestal's centre"


def test_triangle_budgets():
    tris = {name: sum(len(part["triangles"]) for part in lamp(name)[0]) for name in LODS}
    assert tris["mall-crown-lamp"] <= 2500, tris
    assert tris["mall-crown-lamp-lod1"] <= min(800, .4 * tris["mall-crown-lamp"]), tris


@pytest.mark.parametrize("name", LODS)
def test_flat_shaded(name):
    for part in lamp(name)[0]:
        t, p, n = part["triangles"], part["positions"], part["normals"]
        face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        face /= np.linalg.norm(face, axis=1, keepdims=True)
        for k in range(3):
            assert (np.einsum("ij,ij->i", n[t[:, k]], face) > .999).all(), "every corner carries its face's normal"


@pytest.mark.parametrize("name", LODS)
def test_vertex_colour_is_bible_swatches_with_occlusion_and_rigid_alpha(name):
    parts, _ = lamp(name)
    for part in parts:
        assert np.allclose(part["rgba"][:, 3], 1), "rigid: alpha 1"
        kinds = {swatch_of(c) for c in np.unique(part["rgba"][:, :3].round(5), axis=0)}
        assert None not in kinds, f"{part['material']['name']}: a colour that is no swatch"


@pytest.mark.parametrize("name", LODS)
def test_gilt_is_the_crown_and_only_the_glass_glows(name):
    parts, _ = lamp(name)
    for part in parts:
        kinds = np.array([swatch_of(c) for c in part["rgba"][:, :3]])
        assert (part["positions"][kinds == "gilt"][:, 1] >= 6.40).all(), "gilt only on the crown"
        glows = any(part["material"].get("emissiveFactor", [0, 0, 0]))
        assert glows == (set(kinds) == {"glass"}), f"{part['material']['name']}: the glass alone is emissive"


def test_manifest_lists_it_with_its_far_lod():
    doc = json.loads((ROOT / "game/assets/manifest/mall-lamps.json").read_text(encoding="utf-8"))
    entry, = [a for a in doc["assets"] if a["name"] == "mall-crown-lamp"]
    assert entry.get("lod1") is True and doc["dir"] == "res://assets/models/urban/"
