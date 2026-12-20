import numpy as np
import pytest

from worldbuild import network, rides
from worldbuild.geo import bng_to_wgs84

X0, Y0 = 528000.0, 183000.0   # local metres shifted into BNG, so the pins are real London lat/lon


def way(i, name, pts, hw="residential", **tags):
    return ({"highway": hw, "name": name, **tags}, [(X0 + x, Y0 + y) for x, y in pts], i)


def pin(x, y, *street):
    lat, lon = bng_to_wgs84(X0 + x, Y0 + y)
    return [float(lat), float(lon), *street]


def flat(pts, closed, fill_m=0.0):
    return np.full(len(pts), 10.0)


def test_cost_keeps_cycles_off_closed_and_shared_ways_unless_let_in():
    assert rides.cost({"highway": "residential"}) == pytest.approx(1.3)
    assert rides.cost({"highway": "residential", "surface": "gravel"}) == pytest.approx(2.6)
    assert rides.cost({"highway": "primary", "bicycle": "no"}) is None
    assert rides.cost({"highway": "footway"}) is None
    assert rides.cost({"highway": "footway", "bicycle": "designated"}) == pytest.approx(1.6)
    assert rides.cost({"highway": "primary", "access": "no"}) is None
    assert rides.cost({"highway": "primary", "access": "no", "bicycle": "yes"}) == pytest.approx(1.0)
    assert rides.cost({"highway": "primary", "tunnel": "yes"}) is None
    tunnel = {"highway": "unclassified", "tunnel": "yes", "name": "Castle Baynard Street"}
    assert rides.cost(tunnel) is None
    assert rides.cost(dict(tunnel, bicycle="designated")) == pytest.approx(1.2)
    assert rides.cost({"highway": "primary", "access": "no", "name": "Albert Bridge"}, allow={"Albert Bridge"}) == pytest.approx(1.0)


def test_directions_read_oneway_and_cycle_contraflow():
    assert rides.directions({"oneway": "yes"}) == (True, False)
    assert rides.directions({"oneway": "-1"}) == (False, True)
    assert rides.directions({"junction": "roundabout"}) == (True, False)
    assert rides.directions({"oneway": "yes", "oneway:bicycle": "no"}) == (True, True)
    assert rides.directions({"oneway": "yes", "cycleway:right": "opposite_lane"}) == (True, True)
    assert rides.directions({"oneway": "yes", "cycleway:left:oneway": "-1"}) == (True, True)


def test_by_street_cuts_a_chain_where_its_name_changes_and_keeps_a_short_stretch_with_the_one_before():
    lines = [way(1, "High Street", [(0, 0), (100, 0)]), way(2, "", [(100, 0), (110, 0)]),
             way(3, "Mill Lane", [(110, 0), (120, 0)]), way(4, "Church Road", [(120, 0), (300, 0)])]
    router = rides.Router(lines, [])
    k = [network._key((X0 + x, Y0)) for x in (0, 100, 110, 120, 300)]
    parts = rides.by_street(router, k)
    assert parts == [k[:4], k[3:]]   # the unnamed 10 m and Mill Lane's 10 m ride with High Street


@pytest.mark.parametrize("distances, expected", [
    ([10, 30, 40], [10, 30]),     # the second candidate must not extend the first one's 25 m window
    ([140, 155], [140]),          # even an alternative must stay within the 150 m snap radius
])
def test_snap_limits_alternatives_to_the_first_match_and_the_search_radius(distances, expected):
    lines = [way(i, f"Street {i}", [(x, 0), (0, 500)]) for i, x in enumerate(distances)]
    router = rides.Router(lines, [])
    assert [router.xy[u][0] - X0 for u in router.snap(*pin(0, 0))] == expected


def grid():
    """A configured road (Main Road, y = 0) and a side street north of it."""
    return [way(1, "Main Road", [(0, 0), (200, 0), (210, 0), (400, 0)], "primary"),
            way(2, "West Street", [(200, 0), (200, 200)])]


def main_road():
    return [{"id": "main-road", "name": "Main Road", "osm_names": ["Main Road"], "width_m": 8.0,
             "line": [(X0, Y0), (X0 + 200, Y0), (X0 + 210, Y0), (X0 + 400, Y0)], "ways": {1}}]


def test_a_ride_takes_the_carriageway_signed_its_way():
    lines = grid()[:1] + [way(2, "Up Street", [(200, 0), (200, 100), (205, 200)], oneway="yes"),
                          way(3, "Up Street", [(205, 200), (210, 100), (210, 0)], oneway="yes")]
    ride = {"id": "up", "name": "Up", "pins": [pin(20, 0), pin(205, 200)]}
    plan = rides.plan([ride], lines, main_road())
    (road,) = plan.roads
    assert [(round(x - X0), round(y - Y0)) for x, y in road["line"]] == [(200, 0), (200, 100), (205, 200)]
    rc, pieces = plan.laps[0]
    assert [(p[0], p[1]) for p in pieces] == [("main-road", 1), (road["id"], 1), (road["id"], -1), ("main-road", -1)]


def test_an_out_and_back_ride_turns_at_its_far_end():
    ride = {"id": "spur", "name": "Spur", "pins": [pin(200, 0), pin(200, 200)]}
    plan = rides.plan([ride], grid()[:2], main_road())
    assert [r["name"] for r in plan.roads] == ["West Street"]
    assert [(round(e - X0), round(n - Y0)) for e, n in plan.uturns] == [(200, 0), (200, 200)]


def test_routed_roads_join_a_configured_road_without_moving_it():
    lines = [way(1, "Main Road", [(0, 0), (400, 0)], "primary"), way(2, "Side Street", [(200, 0), (200, 150)])]
    configured = network.centrelines(lines, [{"id": "main-road", "name": "Main Road", "osm_names": ["Main Road"], "width_m": 8.0,
                                              "from": [X0, Y0], "to": [X0 + 400, Y0]}])
    alone = network.graph(configured, flat)
    side = {"id": "side-street", "name": "Side Street", "osm_names": ["Side Street"], "width_m": 6.0, "routed": True,
            "line": [(X0 + 200, Y0), (X0 + 200, Y0 + 150)], "heights": lambda pts: np.full(len(pts), 12.0)}
    nodes, edges = network.graph(configured + [side], flat, stops=[(X0 + 200, Y0 + 150)])
    by = {e["id"]: e for e in edges}
    assert set(by) == {"main-road", "main-road~2", "side-street"}
    whole = alone[1][0]["points"]
    assert by["main-road"]["points"] + by["main-road~2"]["points"][1:] == whole   # its points and heights as before
    assert round(by["main-road"]["lengthM"] + by["main-road~2"]["lengthM"], 1) == round(alone[1][0]["lengthM"], 1)
    junction = next(n for n in nodes if n["id"] == by["side-street"]["from"])
    assert junction["h"] == by["main-road"]["points"][-1]["h"]   # the configured road's height, the side street ramps to it
    assert [n["id"] for n in nodes[:2]] == [n["id"] for n in alone[0]]   # the configured roads' nodes keep their ids


def test_profile_runs_a_bridge_straight_between_its_abutments_and_over_a_low_approach():
    track = [(X0 + x, Y0) for x in (0, 100, 300, 360, 500)]
    legs = [False, True, False, False]   # the bridge is 100-300; 300-360 an approach viaduct the DTM drops too
    ground = lambda pts: np.where(np.asarray(pts)[:, 0] - X0 < 100, 8.0,
                                  np.where(np.asarray(pts)[:, 0] - X0 < 360, 2.0, 10.0))
    cum, s, h = rides.profile(track, legs, ground)
    mid = np.interp([200, 330], s, h)
    assert 8.5 < mid[0] < 9.5 and 9.2 < mid[1] < 10.0   # from 8 at the near abutment to 10 where the far ground rises
    assert h.min() > 7.9


def test_limit_spreads_a_step_and_keeps_a_climb():
    step = np.r_[np.zeros(50), np.full(50, 6.0)]
    out = rides.limit(step, 2.0)
    assert np.abs(np.diff(out)).max() <= .12 * 2 + 1e-9
    assert out[0] == 0 and out[-1] == 6 and out[49] < 6 and out[50] > 0
    climb = np.arange(100) * 2 * .08
    assert np.allclose(rides.limit(climb, 2.0), climb)


def test_a_crossing_uses_the_crown_in_both_directions_but_a_path_underneath_does_not():
    pts = np.array([(530465 + x, 179663) for x in range(-200, 201, 2)])
    for track in [pts, pts[::-1]]:
        _, _, h = rides.profile(track, [False] * 20 + [True] * 160 + [False] * 20, lambda p: np.full(len(p), 8.0))
        assert h[100] == pytest.approx(10.57, abs=.05)
        assert max(abs(np.diff(h))) <= 2 * rides.MAX_GRADE + 1e-6
    _, _, h = rides.profile(pts, [False] * 200, lambda p: np.full(len(p), 2.0))
    np.testing.assert_allclose(h, 2.0)
