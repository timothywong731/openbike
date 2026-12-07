"""Horse Guards (tools/assets/horse_guards.py), rebuilt from open references: where it stands and how high, checked on the GLB
against the cached OSM footprint and the EA LiDAR heights its script records.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_horse_guards.py
"""
import math
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
GLB = ROOT / "game/assets/models/landmarks/horse-guards.glb"
AZIMUTH = math.radians(-77.3)   # horse_guards.AZIMUTH: x along the Parade front, y across it (negative toward the Parade)
SLATE = "897f80"


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


@pytest.fixture(scope="module")
def parts():
    gltf, binary = raw.read(GLB)
    out = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            a = p["attributes"]
            g = raw.accessor(gltf, binary, a["POSITION"])
            e, n = g[:, 0], -g[:, 2]
            c, s = math.cos(AZIMUTH), math.sin(AZIMUTH)
            local = np.column_stack([e * c + n * s, -e * s + n * c, g[:, 1]])
            out[gltf["materials"][p["material"]]["name"]] = dict(local=local, rgb=raw.accessor(gltf, binary, a["COLOR_0"])[:, :3],
                                                                 triangles=len(raw.accessor(gltf, binary, p["indices"])) // 3)
    return out


def near(part, x0, x1, y0, y1):
    p = part["local"]
    return p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)]


def test_materials_and_budget(parts):
    assert set(parts) == {"Stone", "Slate", "Iron", "Lantern glass"}
    assert 8000 <= sum(p["triangles"] for p in parts.values()) <= 50000


def test_it_stands_on_its_osm_footprint(parts):
    every = np.concatenate([p["local"] for p in parts.values()])
    # OSM way 133153176 in this frame: x -49.3..44.3, y -25.5..25.5 (the LiDAR's Parade front is at y -26.5..-27)
    assert -50.2 < every[:, 0].min() < -49 and 44.8 < every[:, 0].max() < 45.8
    assert -28.2 < every[:, 1].min() < -27 and 25 < every[:, 1].max() < 26.2
    stone = parts["Stone"]["local"]
    front = stone[(stone[:, 2] > 8) & (np.abs(stone[:, 0] + 1.5) < 6)]
    assert -28 < front[:, 1].min() < -26.9, "the centre block's Parade front"


def test_lidar_heights(parts):
    every = np.concatenate([p["local"] for p in parts.values()])
    turret = near(parts["Slate"], -6, 3, -20, -11)[:, 2].max()
    assert 32 < turret < 33, "the cupola's lead dome under its lantern"
    lantern = near(parts["Stone"], -3, 0, -17, -14)[:, 2].max()
    assert abs(lantern - 35.3) < .2, "LiDAR 35.4 m OD at the turret"
    for x0, x1 in ((-18.5, -11.5), (8.5, 15.5)):
        assert abs(near(parts["Slate"], x0, x1, -28, -19)[:, 2].max() - 23.8) < .15, "the corner towers' pyramids: LiDAR 23.9"
    for x0, x1 in ((-49.5, -35), (31, 45.5)):
        assert abs(near(parts["Slate"], x0, x1, -27, -9)[:, 2].max() - 20.2) < .25, "the pavilion ridges: LiDAR 20.3"
    assert every[:, 2].max() < 36.6, "only the thin vane rises above the lantern"


def test_finishes_are_bible_swatches(parts):
    slate = parts["Slate"]["rgb"]
    assert (np.abs(slate - linear(SLATE)).max(1) < .004).mean() > .95
    # Stone: horse_guards.PALETTE's four Portland tones, each face varied by park_landmarks.Landmark's 0.945-1.035
    rgb = parts["Stone"]["rgb"]
    fits = np.zeros(len(rgb), bool)
    for hexcode in ("c9bda7", "cfc6b5", "b4a790", "c3b59d"):
        r = rgb / linear(hexcode)
        fits |= (np.ptp(r, axis=1) < .002) & (r.mean(1) > .94) & (r.mean(1) < 1.04)
    assert fits.all(), np.unique(rgb[~fits].round(3), axis=0)[:5]
