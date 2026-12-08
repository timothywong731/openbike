import math

import pytest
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


def test_osm_trees_step_off_drawn_roads_and_walls(monkeypatch):
    """An OSM tree on a drawn side street's edge or by a wall steps straight out to 0.3 m past it; one deep in the road or in a
    building is dropped; one in a footway pit beside the road stays put; the park scatter never stands on either."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0))
    E0, N0 = 528000.0, 183000.0
    ribbon = LineString([(E0 - 50, N0), (E0 + 150, N0)]).buffer(3.0)                  # a 6 m side street along n = N0
    house = Polygon([(E0 + 100, N0 + 20), (E0 + 120, N0 + 20), (E0 + 120, N0 + 40), (E0 + 100, N0 + 40)])
    avoid = ribbon.union(house.buffer(0.6))
    at = {"edge": (10, 2.4), "deep": (20, 0.5), "pit": (30, 4.0), "wall": (110, 19.6), "inside": (110, 30)}
    lat, lon = bng_to_wgs84(np.array([E0 + x for x, _ in at.values()]), np.array([N0 + y for _, y in at.values()]))
    osm = {"elements": [{"type": "node", "lat": float(a), "lon": float(o), "tags": {"natural": "tree"}} for a, o in zip(lat, lon)]}
    park = Polygon([(E0 - 50, N0 - 60), (E0 + 150, N0 - 60), (E0 + 150, N0 + 60), (E0 - 50, N0 + 60)])
    net = [(E0 - 50, N0 - 55), (E0 + 150, N0 - 55)]                                    # the network, its scatter band reaching the street
    got = scatter.trees(osm, net, [park], "dtm", "dsm", bbox=None, avoid=avoid)
    real = {k: next((t for t in got if abs(t[0] - E0 - x) < 1.5 and abs(t[1] - N0 - y) < 1.5), None) for k, (x, y) in at.items()}
    assert real["deep"] is None and real["inside"] is None
    assert real["edge"][1] - N0 == pytest.approx(3.3, abs=0.02) and real["edge"][0] - E0 == pytest.approx(10, abs=0.02)
    assert real["wall"][1] - N0 == pytest.approx(20 - 0.9, abs=0.02)
    assert real["pit"][:2] == [E0 + 30, N0 + 4.0] or math.dist(real["pit"][:2], (E0 + 30, N0 + 4)) < 0.01
    assert len(got) > 50 and not any(avoid.contains(Point(t[0], t[1])) for t in got)


def test_park_scatter_stays_off_paved_highway_areas(monkeypatch):
    """landcover paints an area=yes paved footway as asphalt or paving: the park's grid scatter plants nothing in it, while an OSM
    tree mapped there (Canada Gate's apron) stays where it is."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0))
    E0, N0 = 528000.0, 183000.0
    ring = [(E0 + 20, N0 + 20), (E0 + 80, N0 + 20), (E0 + 80, N0 + 80), (E0 + 20, N0 + 80), (E0 + 20, N0 + 20)]
    lat, lon = bng_to_wgs84(np.array([e for e, _ in ring] + [E0 + 50]), np.array([n for _, n in ring] + [N0 + 50]))
    geom = [{"lat": float(a), "lon": float(o)} for a, o in zip(lat[:-1], lon[:-1])]
    osm = {"elements": [{"type": "way", "id": 1, "geometry": geom,
                         "tags": {"highway": "footway", "area": "yes", "surface": "asphalt"}},
                        {"type": "node", "lat": float(lat[-1]), "lon": float(lon[-1]), "tags": {"natural": "tree"}}]}
    park = Polygon([(E0 - 50, N0 - 50), (E0 + 150, N0 - 50), (E0 + 150, N0 + 150), (E0 - 50, N0 + 150)])
    net = [(E0 - 50, N0 + 10), (E0 + 150, N0 + 10)]                                    # its scatter band covers the apron
    got = scatter.trees(osm, net, [park], "dtm", "dsm", bbox=None, avoid=Point(E0 - 40, N0 + 140).buffer(1))
    apron = Polygon(ring).buffer(-0.5)
    inside = [t for t in got if apron.contains(Point(t[0], t[1]))]
    assert len(got) > 50 and len(inside) == 1 and math.dist(inside[0][:2], (E0 + 50, N0 + 50)) < 0.01
