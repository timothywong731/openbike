"""The Mall's garden wall module (tools/assets/mall_walls.py): its size, finish and budget, checked on the GLB.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_mall_walls.py
"""
from pathlib import Path

import numpy as np

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
GLB = ROOT / "game/assets/models/urban/mall-garden-wall.glb"
SWATCHES = ("eabe5e", "e0b55d", "edc46c", "b98f4d", "ebddc4")   # mall_walls.SWATCHES: stock brick shades, Portland coping


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def wall():
    gltf, binary = raw.read(GLB)
    mesh, = gltf["meshes"]
    p, = mesh["primitives"]
    a = p["attributes"]
    return (gltf["materials"][p["material"]]["name"], raw.accessor(gltf, binary, a["POSITION"]),
            raw.accessor(gltf, binary, a["COLOR_0"])[:, :3], len(raw.accessor(gltf, binary, p["indices"])) // 3)


def test_module_size_and_budget():
    material, positions, _, tris = wall()
    lo, hi = positions.min(0), positions.max(0)
    assert np.allclose([lo[0], hi[0]], [-2, 2], atol=1e-4), "4 m along x: UrbanDressing scales it to each section"
    assert abs(lo[1]) < 1e-6 and abs(hi[1] - 2.5) < 1e-4, "2.5 m: OSM way 868706040's height (868706035's 2.12 scaled)"
    assert hi[2] - lo[2] < .6
    assert material == "London Brick" and tris <= 400


def test_stock_brick_with_portland_coping():
    _, positions, rgb, _ = wall()
    fits = np.zeros(len(rgb), bool)
    for hexcode in SWATCHES:
        r = rgb / linear(hexcode)
        fits |= (np.ptp(r, axis=1) < .01) & (r.mean(1) > .81) & (r.mean(1) < 1.005)   # urban.KitMesh's contact shade .82-1
    assert fits.all(), np.unique(rgb[~fits].round(3), axis=0)[:5]
    top = rgb[positions[:, 1] > 2.37]
    assert np.allclose(top / linear("ebddc4"), 1, atol=.01), "the coping is Portland stone"
