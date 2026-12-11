import math

import numpy as np
import pytest
from shapely.geometry import box

from worldbuild import life
from worldbuild.geo import bng_to_wgs84

BBOX = (0.0, 0.0, 500.0, 500.0)


@pytest.fixture(autouse=True)
def flat_dtm(monkeypatch):
    monkeypatch.setattr(life.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0))


def way(i, pts, **tags):
    e = np.array([p[0] for p in pts]) + 528000.0
    n = np.array([p[1] for p in pts]) + 183000.0
    lat, lon = bng_to_wgs84(e, n)
    return {"type": "way", "id": i, "tags": tags, "geometry": [{"lat": float(a), "lon": float(b)} for a, b in zip(lat, lon)]}


# frame for the tests: local metres, shifted into BNG by way(); the bbox and route are shifted the same
SHIFT = (528000.0, 183000.0)
BB = (SHIFT[0], SHIFT[1], SHIFT[0] + 500, SHIFT[1] + 500)


def north_route(length=400, step=2.0):
    """Straight route heading north (increasing n), points e,n,z."""
    return [(SHIFT[0] + 100, SHIFT[1] + 50 + i * step, 10.0) for i in range(int(length / step) + 1)]


def build(osm_elements, route=None, closed=False, **kw):
    return life.build({"elements": osm_elements}, route or north_route(), closed, 0.0, {"Outer Circle"}, [], [], "dtm", BB, **kw)


def test_footpaths_densified_inside_bbox_and_short_dropped():
    long_fp = way(1, [(10, 10), (300, 10)], highway="footway")                 # 290 m
    short_fp = way(2, [(10, 100), (25, 100)], highway="path")                  # 15 m: dropped
    crossing = way(3, [(400, 300), (700, 300)], highway="pedestrian")          # clipped at the bbox edge
    road = way(4, [(10, 200), (300, 200)], highway="residential")              # not a footpath
    subway = way(5, [(10, 250), (300, 250)], highway="footway", tunnel="yes")  # underground: no walker on the ground over it
    fp, _, _ = build([long_fp, short_fp, crossing, road, subway])
    osm_paths = [p for p in fp["paths"] if p["kind"] == "osm"]
    assert len(osm_paths) == 2
    for p in osm_paths:
        a = np.array(p["points"])
        assert np.hypot(*np.diff(a[:, :2], axis=0).T).max() <= 2.05
        assert (a[:, 0] >= BB[0]).all() and (a[:, 0] <= BB[2]).all() and (a[:, 1] >= BB[1]).all() and (a[:, 1] <= BB[3]).all()
        assert (a[:, 2] == 10.0).all()


def test_pavements_both_sides_5_5m():
    fp, _, _ = build([])
    pav = [p for p in fp["paths"] if p["kind"] == "pavement"]
    assert len(pav) == 2
    es = sorted(np.mean([q[0] for q in p["points"]]) - (SHIFT[0] + 100) for p in pav)
    assert es == pytest.approx([-5.5, 5.5], abs=0.01)


def test_oncoming_lane_is_on_the_right_of_travel_and_runs_against_it():
    _, lanes, _ = build([])
    a = np.array(lanes["oncoming"]["points"])
    assert np.allclose(a[:, 0] - (SHIFT[0] + 100), 2.5, atol=0.01)        # route heads north: right = east
    assert a[0, 1] > a[-1, 1]                                              # cars travel south
    assert lanes["oncoming"]["offset_m"] == -2.5


def test_poi_start_heading_matches_route_direction():
    east = [(SHIFT[0] + 50 + i * 2.0, SHIFT[1] + 100, 10.0) for i in range(100)]
    _, _, poi = build([], route=east)
    assert poi["start"]["heading_rad"] == pytest.approx(math.pi / 2, abs=1e-6)
    assert poi["start"]["e"] == pytest.approx(SHIFT[0] + 50) and poi["start"]["z"] == 10.0
    _, _, poi = build([])
    assert poi["start"]["heading_rad"] == pytest.approx(0.0, abs=1e-6)


def test_tagged_parking_side_follows_route_not_way_direction():
    # way digitised southwards; parking:right is the way's right = west = the route's left (route heads north)
    w = way(1, [(100, 400), (100, 100)], highway="residential", name="Outer Circle", **{"parking:left": "no", "parking:right": "lane"})
    _, lanes, _ = build([w])
    bays = [b for b in lanes["bays"] if b["source"] == "osm"]
    assert bays and all(b["side"] == "left" for b in bays)
    assert all(np.allclose(np.array(b["points"])[:, 0] - (SHIFT[0] + 100), -2.6, atol=0.01) for b in bays)  # west side


def test_right_hand_parking_never_emitted():
    # parking:left on a southward way = east = the route's right: no bay, the fallback straights are used instead
    w = way(1, [(100, 400), (100, 100)], highway="residential", name="Outer Circle", **{"parking:left": "lane", "parking:right": "no"})
    _, lanes, _ = build([w])
    assert lanes["bays"] and all(b["source"] == "fallback" and b["side"] == "left" for b in lanes["bays"])
    for b in lanes["bays"]:
        assert (np.array(b["points"])[:, 0] - (SHIFT[0] + 100) < 0).all()   # never a negative (right-hand) offset


def test_non_finite_points_are_dropped_and_json_refuses_nan():
    import json
    pts = life._pts([(1.0, 2.0), (float("nan"), 3.0), (4.0, 5.0)], [1.0, 1.0, float("nan")])
    assert pts == [[1.0, 2.0, 1.0]]
    with pytest.raises(ValueError):
        json.dumps({"p": [[float("nan")]]}, allow_nan=False)


def test_no_parking_tags_falls_back_to_straights():
    _, lanes, _ = build([])
    bays = lanes["bays"]
    assert bays and all(b["source"] == "fallback" and b["side"] == "left" for b in bays)
    for b in bays:
        a = np.array(b["points"])
        assert np.allclose(a[:, 0] - (SHIFT[0] + 100), -2.6, atol=0.01)       # left of a north-heading route = west
        assert np.hypot(*(a[-1, :2] - a[0, :2])) >= 40


def test_ambient_road_empty_when_absent_and_present_when_in_bbox():
    _, lanes, _ = build([])
    assert lanes["ambient_roads"] == []
    m = way(9, [(0, 450), (600, 450)], highway="primary", name="Marylebone Road")
    _, lanes, _ = build([m])
    assert len(lanes["ambient_roads"]) == 1 and lanes["ambient_roads"][0]["name"] == "Marylebone Road"
    assert max(p[0] for p in lanes["ambient_roads"][0]["points"]) <= BB[2]


def test_lakes_and_tree_clusters():
    water = [{"polygon": [[SHIFT[0] + 10, SHIFT[1] + 10], [SHIFT[0] + 110, SHIFT[1] + 10], [SHIFT[0] + 110, SHIFT[1] + 60], [SHIFT[0] + 10, SHIFT[1] + 60]], "h": 9.5},
             {"polygon": [[0, 0], [5, 0], [5, 5], [0, 5]], "h": 9.5}]  # 25 m2 pond: ignored
    trees = [[SHIFT[0] + 200 + i, SHIFT[1] + 200 + j, 10.0, 12.0] for i in range(4) for j in range(4)] + [[SHIFT[0] + 400, SHIFT[1] + 400, 10.0, 9.0]]
    _, _, poi = life.build({"elements": []}, north_route(), False, 0.0, set(), water, trees, "dtm", BB)
    assert len(poi["lakes"]) == 1 and poi["lakes"][0]["e"] == pytest.approx(SHIFT[0] + 60) and poi["lakes"][0]["z"] == 9.5
    assert len(poi["tree_clusters"]) == 1 and poi["tree_clusters"][0]["count"] == 16


def test_closed_loop_offsets_keep_ride_direction_and_one_ring():
    """Clockwise 400 m square (e right, n up): left of travel is outside, the oncoming lane inside, order preserved."""
    s, o = SHIFT, 100.0
    pts = [(s[0] + o + i * 2.0, s[1] + 300 + o, 10.0) for i in range(100)] + [(s[0] + o + 200, s[1] + 400 - i * 2.0, 10.0) for i in range(100)] \
        + [(s[0] + o + 200 - i * 2.0, s[1] + 200, 10.0) for i in range(100)] + [(s[0] + o, s[1] + 200 + i * 2.0, 10.0) for i in range(100)]
    fp, lanes, _ = build([], route=pts, closed=True)
    pav = {p["id"]: p for p in fp["paths"] if p["kind"] == "pavement"}
    assert set(pav) == {"pavement-left", "pavement-right"} and all(p["closed"] for p in pav.values())
    assert all(math.dist(p["points"][0][:2], p["points"][-1][:2]) > 0.5 for p in pav.values())   # last point is not a repeat of the first
    cx, cy = s[0] + o + 100, s[1] + 300
    d = lambda q: max(abs(q[0] - cx), abs(q[1] - cy))  # square-extent distance from the centre
    assert min(map(d, pav["pavement-left"]["points"])) > max(map(d, pav["pavement-right"]["points"]))  # left = outside
    inner = np.array(lanes["oncoming"]["points"])
    assert max(abs(inner[:, 0] - cx).max(), abs(inner[:, 1] - cy).max()) == pytest.approx(100 - 2.5, abs=0.1)
    assert life.signed_area(inner[:, :2]) > 0   # cars circulate anticlockwise, against the clockwise ride
