import json
import math
from pathlib import Path

import numpy as np
import pytest

OUT = Path(__file__).resolve().parents[3] / "game" / "world_data" / "regents_park"
pytestmark = pytest.mark.skipif(not (OUT / "world.json").exists(), reason="world data not built")


@pytest.fixture(scope="module")
def world():
    return json.loads((OUT / "world.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def loop(world):
    return np.array(next(r for r in world["roads"] if r["id"] == "outer-circle")["points"])


def test_loop_length(loop):
    closed = np.vstack([loop, loop[:1]])
    assert 4400 - 300 <= np.hypot(*np.diff(closed[:, :2], axis=0).T).sum() <= 4400 + 300


def test_max_10m_grade(loop):
    k = 5  # 5 points x 2 m = 10 m
    dh = np.roll(loop[:, 2], -k) - loop[:, 2]
    assert np.abs(dh / 10 * 100).max() <= 6.0


def test_loop_clockwise_open_and_2m(loop):
    x, y = loop[:, 0], loop[:, 1]
    assert 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0
    assert math.dist(loop[0, :2], loop[-1, :2]) > 0.5
    d = np.hypot(np.diff(x), np.diff(y))  # chords shorten slightly at sharp corners
    assert d.max() <= 2.05 and d.min() > 1.0


def test_inside_bbox_with_margin(world, loop):
    t = world["terrain"]
    e1, n1 = t["e0"] + (t["cols"] - 1) * t["cell_m"], t["n0"] + (t["rows"] - 1) * t["cell_m"]
    assert loop[:, 0].min() - t["e0"] >= 200 and e1 - loop[:, 0].max() >= 200
    assert loop[:, 1].min() - t["n0"] >= 200 and n1 - loop[:, 1].max() >= 200


def test_terrain_matches_road_height(world, loop):
    t = world["terrain"]
    g = np.fromfile(OUT / t["file"], dtype="<f4").reshape(t["rows"], t["cols"])
    c = (loop[:, 0] - t["e0"]) / t["cell_m"]
    r = (loop[:, 1] - t["n0"]) / t["cell_m"]
    c0, r0 = c.astype(int), r.astype(int)
    fc, fr = c - c0, r - r0
    h = (g[r0, c0] * (1 - fr) * (1 - fc) + g[r0, c0 + 1] * (1 - fr) * fc
         + g[r0 + 1, c0] * fr * (1 - fc) + g[r0 + 1, c0 + 1] * fr * fc)
    assert np.abs(h - loop[:, 2]).max() <= 0.05


def test_latlon_range(world):
    for road in world["roads"]:
        if road["rideable"]:
            p = np.array(road["points"])
            assert (p[:, 3] > 51.52).all() and (p[:, 3] < 51.54).all()
            assert (p[:, 4] > -0.17).all() and (p[:, 4] < -0.14).all()


def test_landcover_and_route(world):
    t = world["terrain"]
    lc = np.fromfile(OUT / "landcover.u8", dtype=np.uint8)
    assert lc.size == t["cols"] * t["rows"] and lc.max() <= 4
    assert world["routes"][0]["segments"] == [{"road": "outer-circle", "dir": 1}]
    assert any(not r["rideable"] for r in world["roads"]) and world["water"]


def test_no_kinks_over_6m(loop):
    d = np.roll(loop[:, :2], -1, axis=0) - loop[:, :2]
    a = np.arctan2(d[:, 1], d[:, 0])
    turn = np.degrees(np.abs(np.angle(np.exp(1j * (np.roll(a, -3) - a)))))  # 3 points = 6 m
    assert turn.max() <= 45


def test_loop_is_the_carriageway(loop):
    from shapely.geometry import Point, Polygon

    from worldbuild import osm
    cache = Path(__file__).resolve().parents[1] / "data" / "raw" / "osm_regents_park.json"
    if not cache.exists():
        pytest.skip("OSM cache missing")
    o = json.loads(cache.read_text(encoding="utf-8"))
    inner = np.array([q for t, p, _ in osm.lines(o) if t.get("name") == "Inner Circle" for q in p])
    assert len(inner) and Polygon(loop[:, :2]).contains(Point(inner.mean(axis=0)))
    closed = np.vstack([loop, loop[:1]])
    assert 4300 <= np.hypot(*np.diff(closed[:, :2], axis=0).T).sum() <= 4600


def test_all_road_points_inside_terrain(world):
    t = world["terrain"]
    e1, n1 = t["e0"] + (t["cols"] - 1) * t["cell_m"], t["n0"] + (t["rows"] - 1) * t["cell_m"]
    for r in world["roads"]:
        p = np.array(r["points"])
        assert (p[:, 0] >= t["e0"] - 0.01).all() and (p[:, 0] <= e1 + 0.01).all(), r["id"]
        assert (p[:, 1] >= t["n0"] - 0.01).all() and (p[:, 1] <= n1 + 0.01).all(), r["id"]


def test_features_counts_and_inside_terrain(world):
    t = world["terrain"]
    e1, n1 = t["e0"] + (t["cols"] - 1) * t["cell_m"], t["n0"] + (t["rows"] - 1) * t["cell_m"]
    inside = lambda a: (a[:, 0] >= t["e0"]).all() and (a[:, 0] <= e1).all() and (a[:, 1] >= t["n0"]).all() and (a[:, 1] <= n1).all()
    assert len(world["buildings"]) >= 50 and len(world["trees"]) >= 300 and len(world["railings"]) >= 1
    assert all(inside(np.array(b["footprint"])) for b in world["buildings"])
    assert {b["style"] for b in world["buildings"]} <= {"nash_stucco", "brick", "modern", "civic"}
    assert inside(np.array(world["trees"])[:, :2])
    assert all(inside(np.array(r)[:, :2]) for r in world["railings"])


def test_no_building_on_outer_circle(world, loop):
    from shapely.geometry import LineString, Polygon
    buf = LineString(loop[:, :2]).buffer(3.5)
    assert not any(Polygon(b["footprint"]).intersects(buf) for b in world["buildings"])


def test_nash_distribution_and_winding(world, loop):
    b = world["buildings"]
    nash = [x for x in b if x["style"] == "nash_stucco"]
    assert len(nash) >= 40
    c0 = loop[:, :2].mean(axis=0)
    cen = np.array([np.array(x["footprint"]).mean(axis=0) - c0 for x in nash])
    assert (cen[:, 0] > 0).sum() >= 5 and (cen[:, 1] < 0).sum() >= 5 and (cen[:, 0] < 0).sum() >= 5
    for x in b:
        f = np.array(x["footprint"])
        assert not (f[0] == f[-1]).all()
        assert 0.5 * np.sum(f[:, 0] * np.roll(f[:, 1], -1) - np.roll(f[:, 0], -1) * f[:, 1]) > 0, x["id"]  # CCW


def test_buildings_near_loop_or_tall(world, loop):
    from shapely.geometry import LineString, Polygon
    line = LineString(loop[:, :2])
    for x in world["buildings"]:
        assert x["height_m"] >= 50 or line.distance(Polygon(x["footprint"])) <= 300, x["id"]


def test_park_crescent_is_stucco(world):
    from worldbuild import osm
    cache = Path(__file__).resolve().parents[1] / "data" / "raw" / "osm_regents_park.json"
    if not cache.exists():
        pytest.skip("OSM cache missing")
    o = json.loads(cache.read_text(encoding="utf-8"))
    c = np.mean([q for t, p, _ in osm.lines(o) if t.get("name") == "Park Crescent" for q in p], axis=0)
    n = sum(1 for b in world["buildings"] if b["style"] == "nash_stucco"
            and np.hypot(*(np.array(b["footprint"]).mean(axis=0) - c)) <= 120)
    assert n >= 3, n  # OSM tags only 3 buildings for the crescent
