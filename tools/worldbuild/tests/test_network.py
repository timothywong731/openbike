import math

import numpy as np
import pytest

from worldbuild import network

X0, Y0 = 528000.0, 183000.0   # local test metres shifted into BNG, so lat/lon are real London values


def way(i, name, pts, hw="residential", **tags):
    return ({"highway": hw, "name": name, **tags}, [(X0 + x, Y0 + y) for x, y in pts], i)


def road(rid, name, a=None, b=None, **kw):
    r = {"id": rid, "name": name, "osm_names": [name], "width_m": 7.0, **kw}
    if a is not None:
        r["from"], r["to"] = [X0 + a[0], Y0 + a[1]], [X0 + b[0], Y0 + b[1]]
    return r


def flat(pts, closed, fill_m=0.0):
    return np.full(len(pts), 10.0)


def build(lines, roads, heights=flat):
    return network.graph(network.centrelines(lines, roads), heights)


def ends(nodes, edges):
    c = {n["id"]: 0 for n in nodes}
    for e in edges:
        c[e["from"]] += 1
        c[e["to"]] += 1
    return c


def at(nodes, x, y, tol=1.0):
    return next(n for n in nodes if math.dist((n["e"], n["n"]), (X0 + x, Y0 + y)) <= tol)


def assert_contract(nodes, edges):
    """What Core's RoadGraph loader insists on: known nodes, >= 2 points, endpoints on their nodes, <= 4 road ends a node."""
    by = {n["id"]: n for n in nodes}
    for e in edges:
        p = e["points"]
        assert len(p) >= 2 and e["lengthM"] > 0, e["id"]
        for q, nid in ((p[0], e["from"]), (p[-1], e["to"])):
            assert math.hypot(q["e"] - by[nid]["e"], q["n"] - by[nid]["n"]) <= 0.5, e["id"]
            assert q["h"] == pytest.approx(by[nid]["h"], abs=1e-3), e["id"]
        steps = [math.hypot(b["e"] - a["e"], b["n"] - a["n"]) for a, b in zip(p, p[1:])]
        assert max(steps) <= 2.05 and e["lengthM"] == pytest.approx(sum(steps), abs=0.05)
        assert all(51.4 < q["lat"] < 51.6 and -0.3 < q["lon"] < 0.0 for q in p)
    assert max(ends(nodes, edges).values()) <= 4


def test_t_junction_splits_the_through_road_only_there():
    lines = [way(1, "Alpha Road", [(0, 0), (150, 0)]), way(2, "Alpha Road", [(400, 0), (150, 0)]),   # two ways, one reversed
             way(3, "Beta Street", [(200, 300), (200, 0)]),
             way(4, "Gamma Mews", [(100, 0), (100, -80)])]                                              # side street: no split
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0)), road("beta", "Beta Street", (200, 300), (200, 0))])
    assert sorted(e["id"] for e in edges) == ["alpha-1", "alpha-2", "beta"]
    t = at(nodes, 200, 0)
    assert ends(nodes, edges)[t["id"]] == 3 and len(nodes) == 4
    lengths = {e["id"]: e["lengthM"] for e in edges}
    assert lengths == pytest.approx({"alpha-1": 200, "alpha-2": 200, "beta": 300}, abs=0.1)
    a1 = next(e for e in edges if e["id"] == "alpha-1")
    assert a1["from"] == at(nodes, 0, 0)["id"] and a1["to"] == t["id"] and a1["roadName"] == "Alpha Road" and a1["widthM"] == 7.0
    assert_contract(nodes, edges)


def test_crossroads_splits_both_roads():
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Beta Street", [(200, -200), (200, 200)])]
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0)), road("beta", "Beta Street", (200, -200), (200, 200))])
    assert len(edges) == 4 and len(nodes) == 5
    c = ends(nodes, edges)
    assert c[at(nodes, 200, 0)["id"]] == 4 and sorted(c.values()) == [1, 1, 1, 1, 4]
    assert_contract(nodes, edges)


def test_path_takes_one_carriageway_any_direction_and_bridges_small_gaps():
    lines = [way(1, "Alpha Road", [(0, 0), (200, 0)], oneway="yes"),
             way(2, "Alpha Road", [(400, 0), (203, 0)], oneway="yes"),        # digitised backwards, starts 3 m short
             way(3, "Alpha Road", [(400, 12), (0, 12)], oneway="yes"),        # the other carriageway
             way(4, "Alpha Road", [(0, 0), (0, 12)]), way(5, "Alpha Road", [(400, 0), (400, 12)])]
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0))])
    assert len(edges) == 1 and edges[0]["lengthM"] == pytest.approx(400, abs=0.5)
    assert all(abs(p["n"] - Y0) < 0.01 for p in edges[0]["points"])


def test_highway_filter_limits_the_path_to_those_way_types():
    lines = [way(1, "Alpha Road", [(0, 0), (200, 0), (400, 0)]),
             way(2, "Alpha Road", [(0, 0), (200, -30), (400, 0)], hw="cycleway")]   # a detour in the cycle track
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0), highways=["cycleway"])])
    assert min(p["n"] for p in edges[0]["points"]) < Y0 - 20   # rode the cycle track's detour (apex eased from 30 m)


def test_closed_road_is_a_clockwise_self_loop_at_its_one_junction():
    sq = [(0, 0), (0, 400), (400, 400), (400, 0), (0, 0)]
    lines = [way(1, "Ring Road", sq[:3]), way(2, "Ring Road", sq[2:]), way(3, "Beta Street", [(200, -150), (200, 0)])]
    nodes, edges = build(lines, [road("ring", "Ring Road", closed=True), road("beta", "Beta Street", (200, -150), (200, 0))])
    ring = next(e for e in edges if e["id"] == "ring")
    j = at(nodes, 200, 0)
    assert ring["from"] == ring["to"] == j["id"] and ends(nodes, edges)[j["id"]] == 3
    assert 1550 < ring["lengthM"] < 1600   # corners rounded by the loop smoothing
    xy = np.array([(p["e"], p["n"]) for p in ring["points"]])
    assert network.signed_area(xy) < 0     # clockwise, as M1's loop
    assert_contract(nodes, edges)


def test_heights_are_continuous_at_junctions():
    sq = [(0, 0), (0, 400), (400, 400), (400, 0), (0, 0)]
    lines = [way(1, "Ring Road", sq), way(3, "Beta Street", [(200, -150), (200, 0)])]
    steep = lambda pts, closed, fill_m: np.array([0.01 * (x - X0) + (5.0 if closed else 0.0) for x, y in pts])   # 5 m step between the roads
    nodes, edges = build(lines, [road("ring", "Ring Road", closed=True), road("beta", "Beta Street", (200, -150), (200, 0))], steep)
    assert_contract(nodes, edges)
    for e in edges:
        h = np.array([p["h"] for p in e["points"]])
        assert np.abs(np.diff(h)).max() < 0.5, e["id"]   # the step is ramped in, never a cliff


def test_more_than_four_road_ends_is_rejected():
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Beta Street", [(200, -200), (200, 200)]),
             way(3, "Gamma Way", [(50, -150), (350, 150)])]
    with pytest.raises(ValueError, match="at most 4"):
        build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0)), road("beta", "Beta Street", (200, -200), (200, 200)),
                      road("gamma", "Gamma Way", (50, -150), (350, 150))])


def lollipop():
    sq = [(0, 0), (0, 400), (400, 400), (400, 0), (0, 0)]
    lines = [way(1, "Ring Road", sq), way(3, "Beta Street", [(200, -150), (200, 0)])]
    return build(lines, [road("ring", "Ring Road", closed=True), road("beta", "Beta Street", (200, -150), (200, 0))])


def test_routes_reference_edges_and_close_as_loops_of_legal_turns():
    nodes, edges = lollipop()
    cfg = [{"id": "ring-lap", "name": "Ring", "start": [X0 + 200, Y0], "segments": [{"road": "ring", "dir": 1}]},
           {"id": "out-and-round", "name": "Out and round", "start": [X0 + 200, Y0 - 150],
            "segments": [{"road": "beta", "dir": 1}, {"road": "ring", "dir": -1}, {"road": "beta", "dir": -1}]}]
    routes = network.routes(cfg, nodes, edges)
    by = {e["id"]: e for e in edges}
    assert [r["id"] for r in routes] == ["ring-lap", "out-and-round"]
    assert routes[0]["segments"] == [{"edge": "ring", "dir": 1}]
    assert routes[1]["segments"] == [{"edge": "beta", "dir": 1}, {"edge": "ring", "dir": -1}, {"edge": "beta", "dir": -1}]
    for r in routes:
        assert r["loop"] is True and all(s["edge"] in by for s in r["segments"])
        assert r["lengthM"] == pytest.approx(sum(by[s["edge"]]["lengthM"] for s in r["segments"]), abs=0.05)
        network.check_route(r, nodes, edges)   # raises on a broken loop


def test_check_route_rejects_gaps_and_u_turns():
    nodes, edges = lollipop()
    with pytest.raises(ValueError):
        network.check_route({"id": "x", "segments": [{"edge": "beta", "dir": 1}, {"edge": "beta", "dir": -1}]}, nodes, edges)  # U-turn at a junction
    with pytest.raises(ValueError):
        network.check_route({"id": "y", "segments": [{"edge": "beta", "dir": 1}]}, nodes, edges)                              # does not close


def test_route_walker_reports_a_road_that_does_not_continue():
    nodes, edges = lollipop()
    with pytest.raises(ValueError, match="beta"):
        network.routes([{"id": "z", "name": "z", "start": [X0 + 200, Y0], "segments": [{"road": "beta", "dir": 1}]}], nodes, edges)


def turn_per_m(pts):
    a = np.array([(p["e"], p["n"]) for p in pts])
    d = np.diff(a, axis=0)
    hd = np.arctan2(d[:, 0], d[:, 1])
    turn = np.abs(np.angle(np.exp(1j * np.diff(hd))))
    return np.degrees(turn / ((np.hypot(*d[:-1].T) + np.hypot(*d[1:].T)) / 2)).max()


def test_closed_road_gets_a_pass_through_node_at_its_m1_start():
    """M1 starts the loop at the loop point nearest the start_near_osm_name road; the network puts a node there so the
    route can start at the same place (a two-ended node: no junction prompt)."""
    from worldbuild.roads import chain_loop, orient_clockwise, resample, smooth_loop, start_near
    sq = [(0, 0), (0, 400), (400, 400), (400, 0), (0, 0)]
    lines = [way(1, "Ring Road", sq), way(2, "Beta Street", [(200, -150), (200, 0)]), way(3, "Gate Way", [(460, 300), (406, 300)])]
    nodes, edges = build(lines, [road("ring", "Ring Road", closed=True, start_near_osm_name="Gate Way"),
                                 road("beta", "Beta Street", (200, -150), (200, 0))])
    loop = orient_clockwise(smooth_loop(chain_loop([lines[0][1]])))
    m1 = start_near(resample(loop, 2.0, closed=True), lines[2][1])[0]
    s = min(nodes, key=lambda n: math.dist((n["e"], n["n"]), m1))
    assert math.dist((s["e"], s["n"]), m1) < 0.01 and ends(nodes, edges)[s["id"]] == 2
    assert sorted(e["id"] for e in edges) == ["beta", "ring-1", "ring-2"]
    assert next(e for e in edges if e["id"] == "ring-1")["from"] == s["id"]   # the ring's edges start from its M1 start
    r = network.routes([{"id": "lap", "name": "Lap", "start": list(m1), "segments": [{"road": "ring", "dir": 1}]}], nodes, edges)[0]
    assert r["segments"] == [{"edge": "ring-1", "dir": 1}, {"edge": "ring-2", "dir": 1}]
    assert_contract(nodes, edges)


def test_open_edges_are_smoothed_without_moving_their_ends():
    lines = [way(1, "Alpha Road", [(0, 0), (100, 0)]), way(2, "Alpha Road", [(100, 6), (300, 6)])]   # a 6 m jog over the gap
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (300, 6))])
    p = edges[0]["points"]
    assert (p[0]["e"], p[0]["n"]) == (X0, Y0) and (p[-1]["e"], p[-1]["n"]) == (X0 + 300, Y0 + 6)
    assert turn_per_m(p) < 5.0   # degrees per metre: the jog is eased, not a 60 degree step
    assert_contract(nodes, edges)


def test_cars_flag_is_off_for_cycle_tracks_or_when_set():
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Track", [(0, 100), (400, 100)], hw="cycleway"),
             way(3, "Lane", [(0, 200), (400, 200)])]
    nodes, edges = build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0)), road("track", "Track", (0, 100), (400, 100), highways=["cycleway"]),
                                 road("lane", "Lane", (0, 200), (400, 200), cars=False)])
    assert {e["id"]: e["cars"] for e in edges} == {"alpha": True, "track": False, "lane": False}


def test_fill_is_asked_for_per_road():
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Beta Street", [(200, 300), (200, 0)])]
    asked = []
    h = lambda pts, closed, fill_m: asked.append(fill_m) or np.full(len(pts), 10.0)
    build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0), fill_m=120), road("beta", "Beta Street", (200, 300), (200, 0))], h)
    assert asked == [120, 0.0]


def test_ways_closed_to_all_traffic_are_not_ridden():
    """A way tagged access=no (Admiralty Arch's ceremonial centre and closed south arch) is never part of a road, even when
    it is the shortest; one that lets bicycles in still is."""
    def lines(**closed):
        return [way(1, "Alpha Road", [(0, 0), (100, 0)]), way(2, "Alpha Road", [(100, 0), (200, 0)], **closed),
                way(3, "Alpha Road", [(100, 0), (150, 30), (200, 0)]), way(4, "Alpha Road", [(200, 0), (300, 0)])]
    alpha = [road("alpha", "Alpha Road", (0, 0), (300, 0))]
    _, edges = build(lines(access="no"), alpha)
    assert max(p["n"] for p in edges[0]["points"]) > Y0 + 20   # went round
    _, edges = build(lines(access="no", bicycle="yes"), alpha)
    assert max(p["n"] for p in edges[0]["points"]) < Y0 + 1    # straight through


def tee():
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Beta Street", [(200, 0), (200, 300)])]
    return build(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0)), road("beta", "Beta Street", (200, 0), (200, 300))])


def test_out_and_back_route_closes_through_u_turn_nodes():
    """Out along a spur and back closes the lap with a U-turn where it started: legal only at a node marked uTurn."""
    nodes, edges = tee()
    cfg = [{"id": "spur", "name": "Spur", "start": [X0 + 200, Y0], "segments": [{"road": "beta", "dir": 1}, {"road": "beta", "dir": -1}]}]
    with pytest.raises(ValueError, match="U-turn"):
        network.routes(cfg, nodes, edges)
    network.mark_uturns(nodes, [[X0 + 203, Y0 + 1], [X0 + 200, Y0 + 296]])   # the junction and the spur's far end
    assert {n["id"] for n in nodes if n.get("uTurn")} == {at(nodes, 200, 0)["id"], at(nodes, 200, 300)["id"]}
    r = network.routes(cfg, nodes, edges)[0]
    assert r["segments"] == [{"edge": "beta", "dir": 1}, {"edge": "beta", "dir": -1}]
    network.check_route(r, nodes, edges)
    with pytest.raises(ValueError, match="no node"):
        network.mark_uturns(nodes, [[X0 + 600, Y0]])   # a misplaced turn-around point is an error, not the nearest node


def test_side_streets_drop_a_roads_own_other_carriageway():
    """A way named like a road and lying alongside it is that road's other carriageway, not a side street; a way of another
    name, or of the same name but away from the road, is a side street."""
    lines = [way(1, "Alpha Road", [(0, 0), (400, 0)]), way(2, "Alpha Road", [(0, 12), (400, 12)]),
             way(3, "Alpha Road", [(0, 200), (400, 200)]), way(4, "Beta Street", [(0, 10), (400, 10)])]
    roads = network.centrelines(lines, [road("alpha", "Alpha Road", (0, 0), (400, 0))])
    assert [i for _, _, i in network.side_streets(lines, roads, 25.0)] == [3, 4]


def test_cycleway_keeps_its_adjacent_motor_road_with_space_for_a_kerb():
    lines = [way(1, "Procter Street", [(0, 0), (80, 0)], hw="cycleway")]
    roads = network.centrelines(lines, [road("track", "Procter Street", (0, 0), (80, 0))])
    lines.append(way(2, "Procter Street", [(0, 7), (80, 7)], hw="primary", lanes="2"))
    along = set()
    (tags, _, i), = network.side_streets(lines, roads, 25, along)
    assert along == {i} == {2}
    assert network.highway_width(tags) == 6 and tags["lanes"] == "2"


def test_separated_parallel_carriageway_stays_visible_without_a_barrier():
    lines = [way(1, "Whitehall", [(0, 0), (400, 0)])]
    roads = network.centrelines(lines, [road("hall", "Whitehall", (0, 0), (400, 0))])
    lines.extend(way(i, "Whitehall", [(0, y), (400, y)], hw="primary", oneway="yes", **tags)
                 for i, y, tags in [(2, 12, {}), (3, 4, {}), (4, 16, {"bridge": "yes"}), (5, -15, {"tunnel": "yes"})])
    along = set()
    assert [i for _, _, i in network.side_streets(lines, roads, 25, along)] == [2]
    assert along == {2}


def test_side_carriageways_keep_the_car_road_beside_a_ridden_cycle_track():
    """Constitution Hill: the network rides the cycle track; with side_carriageways the same-name car carriageway beside
    it stays a side street (drawn, never barriered: network.alongside), while a same-name cycle track piece alongside is still the road's own."""
    lines = [way(1, "Hill", [(0, 0), (400, 0)], hw="cycleway"), way(2, "Hill", [(0, 10), (400, 10)]),
             way(3, "Hill", [(0, -6), (400, -6)], hw="cycleway")]
    def side(**kw):
        roads = network.centrelines(lines, [road("hill", "Hill", (0, 0), (400, 0), highways=["cycleway"], **kw)])
        return [i for _, _, i in network.side_streets(lines, roads, 25.0)]
    assert side() == [2]  # also recognised automatically beside a mapped cycle track
    assert side(side_carriageways=True) == [2]


def test_side_carriageways_run_alongside_so_no_barrier_closes_them():
    """The car road beside the ridden Constitution Hill track, split into several ways near it, is never a junction: only a
    real side street meeting the track is closed (one barrier), not each way end of the car road alongside, nor where it
    carries on round, away from the track (Queen's Gardens round the Victoria Memorial, an open road)."""
    from shapely.geometry import MultiLineString
    from worldbuild import chunks
    lines = [way(1, "Hill", [(0, 0), (400, 0)], hw="cycleway"), way(2, "Hill", [(0, 8), (200, 8)]), way(3, "Hill", [(200, 8), (218, 8)]),
             way(4, "Hill", [(218, 8), (400, 8)]), way(5, "Beta Street", [(300, -6), (300, -200)]),
             way(6, "Hill", [(400, 8), (430, 60)], hw="tertiary")]
    roads = network.centrelines(lines, [road("hill", "Hill", (0, 0), (400, 0), highways=["cycleway"], side_carriageways=True)])
    side = network.side_streets(lines, roads, 25.0)
    assert network.alongside(lines, roads) == {2, 3, 4, 6}
    net = MultiLineString([[(X0 + x, Y0) for x in (0, 400)]])
    bs = chunks.barriers([s for s in side if s[2] not in network.alongside(lines, roads)], net, net.buffer(2 + chunks.CLEAR_M),
                         lambda xy: np.zeros(len(xy)))
    assert [b["road"] for b in bs] == ["Beta Street"]


def test_smooth_through_keeps_the_existing_lap_when_a_path_joins():
    drive = way(1, "Drive", [(0, 0), (191, 0), (222, 10), (401, 25)])
    path = way(2, "Path", [(191, -180), (191, 0)], "cycleway")
    main = road("drive", "Drive", (0, 0), (401, 25))
    branch = road("path", "Path", (191, -180), (191, 0), highways=["cycleway"])

    def heights(pts, closed, fill_m):
        return np.array([10 + .02 * (x - X0) for x, y in pts]) + (1 if pts[0][1] < Y0 else 0)

    _, (before,) = build([drive], [main], heights)
    nodes, edges = build([drive, path], [branch, dict(main, smooth_through=True)], heights)
    assert_contract(nodes, edges)
    spur, first, last = edges
    assert first["to"] == last["from"] == spur["to"]
    assert first["points"][:-1] + last["points"] == before["points"]


def test_short_hill_holds_both_endpoints_without_a_steep_middle():
    s = np.arange(0, 46, 2)
    h = np.clip((s - 10) * .2, 0, 4.6)
    for profile in (h, h[::-1]):
        result = network._limit_ramp(s, profile)
        np.testing.assert_allclose(result[[0, -1]], profile[[0, -1]], atol=1e-9)
        assert np.max(np.abs(np.diff(result))) <= 2 * network.MAX_GRADE + 1e-9
