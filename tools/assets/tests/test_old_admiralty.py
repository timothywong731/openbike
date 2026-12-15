"""The Old Admiralty Building (tools/assets/whitehall_old_admiralty.py): on its OSM footprint, its towers at their LiDAR heights, its
windows recessed behind the wall face.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_old_admiralty.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
GLB = ROOT / "game/assets/models/landmarks/old-admiralty.glb"
WORLD = ROOT / "game/world_data/london_p1/chunks/1059_360/world.json"
SITE = (529981.0, 180210.0)


@pytest.fixture(scope="module")
def parts():
    gltf, binary = raw.read(GLB)
    out = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            v = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            out[gltf["materials"][p["material"]]["name"]] = dict(
                world=np.column_stack([SITE[0] + v[:, 0], SITE[1] - v[:, 2], v[:, 1]]),
                triangles=len(raw.accessor(gltf, binary, p["indices"])) // 3)
    return out


@pytest.fixture(scope="module")
def footprint():
    if not WORLD.exists():
        pytest.skip("game/world_data is not built")
    from shapely.geometry import Polygon
    return Polygon(next(b for b in json.loads(WORLD.read_bytes())["buildings"] if b["id"] == "osm-20350084")["footprint"])


def test_materials_and_budget(parts):
    assert set(parts) == {"Stone", "Brick", "Slate", "Lead", "Lantern glass"}
    assert 8000 <= sum(p["triangles"] for p in parts.values()) <= 50000


def test_towers_reach_their_lidar_tops(parts):
    every = np.concatenate([p["world"] for p in parts.values()])
    for (e, n), top in (((529990, 180229), 40.6), ((529972, 180160.6), 37.1), ((529937.6, 180239.6), 37.9), ((530019.8, 180260.1), 36.8)):
        near = every[np.hypot(every[:, 0] - e, every[:, 1] - n) < 3]
        assert abs(near[:, 2].max() - top) < .15, (e, n)


def test_it_keeps_to_its_osm_footprint(parts, footprint):
    from shapely.geometry import Point
    every = np.concatenate([p["world"] for p in parts.values()])
    out = [footprint.exterior.distance(Point(x, y)) for x, y, _ in every[::7] if not footprint.contains(Point(x, y))]
    assert max(out, default=0) < 1.2   # dressings at most 0.45 m proud of the walls, the walls within 0.6 m of the OSM ring


def test_windows_are_recessed(parts, footprint):
    """The glass stands 0.3 m behind the wall face: inside the wall ring the script builds on, pulled in by a quarter metre."""
    from shapely.geometry import Point, Polygon
    import whitehall_old_admiralty as script
    a = np.radians(script.AZIMUTH)
    walls = Polygon([(script.ORIGIN[0] + x * np.cos(a) - y * np.sin(a), script.ORIGIN[1] + x * np.sin(a) + y * np.cos(a))
                     for x, y in script.simplify(script.footprint(), .6)]).buffer(-.25)
    glass = parts["Lantern glass"]["world"]
    low = glass[glass[:, 2] < 22]   # the ranges' windows, not the towers'
    assert len(low) > 1000
    assert all(walls.contains(Point(x, y)) for x, y, _ in low[::5])
