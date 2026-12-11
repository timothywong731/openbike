"""The Mall's lamp standard (tools/assets/mall_lamp.py), the art bible's reference asset: each rule of the bible it follows, checked
on the exported GLBs. It carries the real 1911 finial since M12 (a nef over a blank medallion), not the concept's gilded crown.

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
SWATCHES = {"iron": "1c1b20", "glass": "d6c9a2"}   # mall_lamp.SWATCHES
HEIGHT = 7.10   # to the ship's spire
MEDALLION = 6.42   # the medallion's top: above it, the knop and the ship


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
    assert abs(lo[1]) < 1e-6 and abs(hi[1] - HEIGHT) < .01, "stands on y = 0, 7.1 m to the ship's spire"
    assert hi[0] - lo[0] < 1.5 and hi[2] - lo[2] < .8, "footprint: the lanterns along the kerb (x), the pedestal across it"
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
def test_two_materials_and_only_the_glass_glows(name):
    """Iron and the lantern glass: the ship is painted black like the standard (the 1911 finials are), so no gilt surface (one draw
    fewer than the crowned lamp's three)."""
    parts, _ = lamp(name)
    assert [p["material"]["name"] for p in parts] == ["London Iron", "Lamp Glass"]
    for part in parts:
        kinds = {swatch_of(c) for c in part["rgba"][:, :3]}
        glows = any(part["material"].get("emissiveFactor", [0, 0, 0]))
        assert glows == (kinds == {"glass"}), f"{part['material']['name']}: the glass alone is emissive"


@pytest.mark.parametrize("name", LODS)
def test_a_ship_crowns_it_broadside_to_the_carriageway(name):
    """Above the knop, a nef: long along the lanterns' axis (glTF x, along the kerb, as on the real standards: Historic England
    1239084, Geograph 2823544; its broadside to the carriageway and the pavement, bow-on to a rider riding along the road), thin
    across the kerb (z), its masts taller than its hull is long, as the Commons photographs show it."""
    p = np.concatenate([part["positions"] for part in lamp(name)[0]])
    ship = p[p[:, 1] > MEDALLION + .03]
    lo, hi = ship.min(0), ship.max(0)
    size = hi - lo
    assert .44 <= size[0] <= .60, f"hull {size[0]:.2f} m long"
    assert size[2] <= .6 * size[0], f"{size[2]:.2f} m across the kerb"
    assert size[1] >= 1.05 * size[0], f"{size[1]:.2f} m from keel to spire"
    assert abs((lo + hi)[[0, 2]] / 2).max() < .06, "over the stem"


def test_manifest_lists_it_with_its_far_lod():
    doc = json.loads((ROOT / "game/assets/manifest/mall-lamps.json").read_text(encoding="utf-8"))
    entry, = [a for a in doc["assets"] if a["name"] == "mall-crown-lamp"]
    assert entry.get("lod1") is True and doc["dir"] == "res://assets/models/urban/"
