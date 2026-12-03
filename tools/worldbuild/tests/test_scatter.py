import numpy as np
from shapely.geometry import LineString, Point, Polygon

from worldbuild import scatter
from worldbuild.geo import bng_to_wgs84


def test_trees_stay_off_road_and_inside_parks(monkeypatch):
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 100.0 if paths == "dtm" else 115.0))
    road = [(0.0, float(y)) for y in range(0, 401, 2)]
    park = Polygon([(-100, 0), (100, 0), (100, 400), (-100, 400)])
    lat, lon = bng_to_wgs84(np.array([528000.0]), np.array([183000.0]))  # far from the park: dropped by nothing, kept only if inside bbox=None
    osm = {"elements": [{"type": "node", "lat": float(lat[0]), "lon": float(lon[0]), "tags": {"natural": "tree"}}]}
    t = scatter.trees(osm, road, [park], "dtm", "dsm", spacing_m=12, setback_m=8, jitter_m=3, bbox=(-1e6, -1e6, 1e6, 1e6))
    line = LineString(road)
    scattered = [p for p in t if abs(p[0]) < 1000]
    assert len(scattered) > 50
    for e, n, h, ht in scattered:
        assert line.distance(Point(e, n)) >= 5 and park.contains(Point(e, n))
        assert h == 100.0 and ht == 15.0


def test_railings_near_road_only(monkeypatch):
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 7.0))
    lat, lon = bng_to_wgs84(np.array([528000.0, 528000.0, 528000.0, 528000.0]), np.array([183000.0, 183100.0, 183500.0, 183600.0]))
    way = lambda i, a, b: {"type": "way", "id": i, "tags": {"barrier": "fence"}, "geometry": [{"lat": float(lat[a]), "lon": float(lon[a])}, {"lat": float(lat[b]), "lon": float(lon[b])}]}
    osm = {"elements": [way(1, 0, 1), way(2, 2, 3)]}
    road = [(527990.0, 183000.0 + y) for y in range(0, 101, 2)]
    r = scatter.railings(osm, road, max_dist_m=30, dtm="dtm")
    assert len(r) == 1 and all(p[2] == 7.0 for p in r[0])


def test_default_tree_height_deterministic_and_varied():
    e = np.linspace(528000, 528500, 200)
    h = scatter.default_height(e, e * 0.5)
    assert (h >= 8).all() and (h <= 14).all() and h.std() > 1.0
    assert (h == scatter.default_height(e, e * 0.5)).all()
