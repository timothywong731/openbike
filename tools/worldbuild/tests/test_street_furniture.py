import math

from worldbuild import street_furniture as sf
from worldbuild.geo import bng_to_wgs84

E0, N0 = 529000.0, 180000.0


def _node(i, e, n, tags):
    lat, lon = bng_to_wgs84(e, n)
    return {"type": "node", "id": i, "lat": lat, "lon": lon, "tags": tags}


def _way(i, tags, pts, nodes):
    geom = [dict(zip(("lat", "lon"), bng_to_wgs84(e, n))) for e, n in pts]
    return {"type": "way", "id": i, "tags": tags, "geometry": geom, "nodes": nodes}


def _items(street=(), roads=(), extent=None):
    return sf.build({"elements": list(street)}, {"elements": list(roads)}, extent)


def _near(a, b, tol=0.05):
    return abs(a - b) < tol


def test_osm_points_become_items_with_their_capacity_and_shelter():
    d = _items([_node(1, E0, N0, {"amenity": "post_box", "royal_cypher": "EIIR", "brand": "x"}),
                _node(2, E0 + 10, N0, {"highway": "bus_stop", "shelter": "yes", "network": "x"}),
                _node(3, E0 + 20, N0, {"highway": "bus_stop"}),
                _node(4, E0 + 30, N0, {"amenity": "bicycle_parking", "capacity": "14"}),
                _node(5, E0 + 40, N0, {"amenity": "bicycle_rental", "bicycle_rental": "docking_station", "capacity": "24"}),
                _node(6, E0 + 50, N0, {"amenity": "bicycle_rental", "bicycle_rental": "shop"}),
                _node(7, E0 + 60, N0, {"amenity": "bicycle_parking", "bicycle_parking": "building"})])
    items = d["items"]
    assert [i["k"] for i in items] == ["post_box", "bus_stop", "bus_stop", "bicycle_parking", "bicycle_rental"]
    assert items[1]["shelter"] == 1 and "shelter" not in items[2]
    assert items[3]["cap"] == 14 and items[4]["cap"] == 24
    assert _near(items[0]["e"], E0) and _near(items[0]["n"], N0)
    assert all(set(i) <= {"k", "e", "n", "cap", "shelter", "sign", "face"} for i in items), "no brand, network or cypher carried over"
    assert "OpenStreetMap" in d["attribution"][0] and "Open Government Licence v3.0" in d["attribution"][1]


def test_traffic_sign_codes_map_to_the_kit_and_others_are_left_out():
    assert sf.sign_code({"traffic_sign": "GB:670[20]"}) == "20"
    assert sf.sign_code({"traffic_sign": "maxspeed", "maxspeed": "30 mph"}) == "30"
    assert sf.sign_code({"traffic_sign": "GB:670[40]"}) is None
    assert sf.sign_code({"traffic_sign": "GB:616"}) == "no_entry"
    assert sf.sign_code({"traffic_sign": "GB:652"}) == "one_way"
    assert sf.sign_code({"traffic_sign": "GB:955"}) == "cycle_route"
    assert sf.sign_code({"traffic_sign": "GB:801"}) == "parking"
    assert sf.sign_code({"traffic_sign": "GB:601.1"}) is None   # a stop sign: not in the kit
    d = _items([_node(1, E0, N0, {"traffic_sign": "GB:616", "direction": "90"})])
    sign, = d["items"]
    assert sign["sign"] == "no_entry" and _near(sign["face"], 3 * math.pi / 2, .01), "faces back at the eastbound traffic it is for"


def test_a_point_on_a_carriageway_moves_to_the_nearside_of_its_traffic_or_is_left_out():
    road = _way(10, {"highway": "residential"}, [(E0, N0), (E0, N0 + 100)], [100, 101, 102])
    road["geometry"].insert(1, dict(zip(("lat", "lon"), bng_to_wgs84(E0, N0 + 50))))
    stop = _node(101, E0, N0 + 50, {"highway": "bus_stop", "direction": "forward"})
    unknown = _node(101, E0, N0 + 50, {"highway": "bus_stop"})
    d = _items([stop], [road])
    item, = d["items"]
    assert _near(item["e"], E0 - 4.0) and _near(item["n"], N0 + 50), "northbound traffic: the west (left) side, half 3 m + 1 m out"
    assert _items([unknown], [road])["items"] == [] and _items([unknown], [road])["dropped_on_centreline"] == {"bus_stop": 1}


def _cross(i, n, node):
    """A two-way road crossing x = E0 at northing n through node `node`: traffic can come into the one-way there."""
    return _way(i, {"highway": "residential", "name": f"Cross {i}"}, [(E0 - 50, n), (E0, n), (E0 + 50, n)], [100 + i, node, 200 + i])


def _signs(*ways):
    return [i for i in _items(roads=ways)["items"] if i["k"] == "sign"]


def test_a_one_way_street_gets_one_way_at_its_entry_and_a_no_entry_pair_at_its_exit():
    one = _way(1, {"highway": "residential", "oneway": "yes", "name": "A Street"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    ends = [_cross(8, N0, 1), _cross(9, N0 + 100, 2)]
    signs = [s for s in _signs(one, *ends) if s["sign"] in ("one_way", "no_entry")]
    entry = [s for s in signs if s["sign"] == "one_way"]
    exits = [s for s in signs if s["sign"] == "no_entry"]
    assert len(entry) == 1 and len(exits) == 2
    assert _near(entry[0]["n"], N0 + sf.INSET_M) and entry[0]["e"] < E0, "on the left of the northbound traffic entering"
    assert _near(entry[0]["face"], math.pi, .01), "faces the traffic coming in (south)"
    assert all(_near(s["n"], N0 + 100 - sf.INSET_M) and _near(s["face"], 0, .01) for s in exits), "face north, at wrong-way traffic"
    assert {s["e"] < E0 for s in exits} == {True, False}, "a pair, one each side"
    # the same street continuing in a second way: no signs at the join
    two = _way(2, {"highway": "residential", "oneway": "yes", "name": "A Street"}, [(E0, N0 + 100), (E0, N0 + 200)], [2, 3])
    signs = _signs(one, two, _cross(8, N0, 1), _cross(9, N0 + 200, 3))
    assert sum(s["sign"] == "one_way" for s in signs) == 1 and sum(s["sign"] == "no_entry" for s in signs) == 2
    # a oneway=-1 runs against its nodes
    rev = _way(3, {"highway": "residential", "oneway": "-1"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    entry, = [i for i in _signs(rev, *ends) if i.get("sign") == "one_way"]
    assert _near(entry["n"], N0 + 100 - sf.INSET_M)


def test_no_entry_and_one_way_signs_only_where_traffic_can_come_in():
    one = _way(1, {"highway": "residential", "oneway": "yes", "name": "A Street"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    # alone, nothing can drive in at either end: no sign faces traffic that cannot exist
    assert not [s for s in _signs(one) if s["sign"] in ("one_way", "no_entry")]
    # a one-way ending at the exit brings traffic in; one starting there takes it away
    into = _way(5, {"highway": "residential", "oneway": "yes", "name": "B Street"}, [(E0 + 60, N0 + 100), (E0, N0 + 100)], [7, 2])
    out = _way(6, {"highway": "residential", "oneway": "yes", "name": "C Street"}, [(E0, N0 + 100), (E0 - 60, N0 + 100)], [2, 8])
    assert sum(s["sign"] == "no_entry" and _near(s["n"], N0 + 100 - sf.INSET_M) for s in _signs(one, into)) == 2
    assert not [s for s in _signs(one, out) if s["sign"] == "no_entry" and _near(s["n"], N0 + 100 - sf.INSET_M)]


def test_a_short_same_name_continuation_carries_the_exit_pair_to_the_streets_real_end():
    # Portland Place / Regent Street: the one-way's last 12 m are their own way (shorter than MIN_WAY_M); the pair stands INSET_M
    # back from where the street really ends, and none mid-street at the join
    one = _way(1, {"highway": "primary", "oneway": "yes", "name": "A Street"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    stub = _way(2, {"highway": "primary", "oneway": "yes", "name": "A Street"}, [(E0, N0 + 100), (E0, N0 + 112)], [2, 3])
    exits = [s for s in _signs(one, stub, _cross(8, N0, 1), _cross(9, N0 + 112, 3)) if s["sign"] == "no_entry"]
    assert len(exits) == 2 and all(_near(s["n"], N0 + 112 - sf.INSET_M) for s in exits)
    # a short first piece the same: one entry sign, INSET_M into the street from its real start
    head = _way(3, {"highway": "primary", "oneway": "yes", "name": "A Street"}, [(E0, N0 - 8), (E0, N0)], [4, 1])
    entry = [s for s in _signs(head, one, _cross(8, N0 - 8, 4), _cross(9, N0 + 100, 2)) if s["sign"] == "one_way"]
    assert len(entry) == 1 and _near(entry[0]["n"], N0 - 8 + sf.INSET_M)


def test_a_one_way_flowing_into_a_differently_named_one_way_gets_no_dead_pair_at_the_join():
    one = _way(1, {"highway": "primary", "oneway": "yes", "name": "A Street"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    two = _way(2, {"highway": "primary", "oneway": "yes", "name": "B Street"}, [(E0, N0 + 100), (E0, N0 + 200)], [2, 3])
    exits = [s for s in _signs(one, two, _cross(8, N0, 1), _cross(9, N0 + 200, 3)) if s["sign"] == "no_entry"]
    assert len(exits) == 2 and all(_near(s["n"], N0 + 200 - sf.INSET_M) for s in exits)


def test_a_maxspeed_change_gets_the_new_limit_for_traffic_entering_each_way():
    a = _way(1, {"highway": "primary", "maxspeed": "30 mph"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    b = _way(2, {"highway": "primary", "maxspeed": "20 mph"}, [(E0, N0 + 100), (E0, N0 + 200)], [2, 3])
    signs = [i for i in _items(roads=[a, b])["items"] if i["k"] == "sign"]
    assert sorted(s["sign"] for s in signs) == ["20", "30"]
    twenty, = [s for s in signs if s["sign"] == "20"]
    assert _near(twenty["n"], N0 + 100 + sf.INSET_M) and twenty["e"] < E0 and _near(twenty["face"], math.pi, .01)
    same = _way(2, {"highway": "primary", "maxspeed": "30 mph"}, [(E0, N0 + 100), (E0, N0 + 200)], [2, 3])
    assert not [i for i in _items(roads=[a, same])["items"] if i["k"] == "sign"]


def test_a_cycle_track_meeting_a_road_and_a_parking_lane_get_their_signs():
    road = _way(1, {"highway": "secondary", "parking:left": "lane"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    track = _way(2, {"highway": "cycleway"}, [(E0, N0 + 100), (E0 + 60, N0 + 100)], [2, 9])
    signs = [i for i in _items(roads=[road, track])["items"] if i["k"] == "sign"]
    assert sorted(s["sign"] for s in signs) == ["cycle_route", "parking"]
    cyc, = [s for s in signs if s["sign"] == "cycle_route"]
    assert _near(cyc["e"], E0 + 3) and _near(cyc["face"], 3 * math.pi / 2, .01), "faces west, at cyclists entering from the road"


def test_items_outside_the_extent_and_duplicates_are_left_out():
    d = _items([_node(1, E0, N0, {"amenity": "post_box"}), _node(2, E0 + .2, N0 + .2, {"amenity": "post_box"}),
                _node(3, E0 + 5000, N0, {"amenity": "post_box"})], extent=(E0 - 100, N0 - 100, E0 + 100, N0 + 100))
    assert len(d["items"]) == 1 and d["counts"] == {"post_box": 1}
