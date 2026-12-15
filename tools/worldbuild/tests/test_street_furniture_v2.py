"""street_furniture.json v2 (furniture 1.4): each new kind, the lane rule, boroughs and the street context."""
import json
import math

from shapely.geometry import Polygon, box, mapping

from worldbuild import boroughs as bormod
from worldbuild import street_context as sc
from worldbuild import street_furniture as sf
from worldbuild.geo import bng_to_wgs84

E0, N0 = 529000.0, 180000.0


def _ll(e, n):
    return dict(zip(("lat", "lon"), bng_to_wgs84(e, n)))


def _node(i, e, n, tags):
    return {"type": "node", "id": i, **_ll(e, n), "tags": tags}


def _way(i, tags, pts, nodes=()):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts], "nodes": list(nodes)}


def _road(i, tags, pts, nodes):
    """A way whose nodes are its points (as Overpass and pbf.py give them)."""
    assert len(pts) == len(nodes)
    return _way(i, tags, pts, nodes)


def _graph(*lines, width=7.0):
    return {"edges": [{"id": f"e{k}", "roadName": "Ridden", "widthM": width, "points": [{"e": e, "n": n} for e, n in pts]}
                      for k, pts in enumerate(lines)]}


FAR = [(E0 + 15, N0 - 100), (E0 + 15, N0 + 300)]   # a ridden edge beside the test streets: in sight, clear of the lane rule


def _build(furniture=(), roads=(), graph=None, **kw):
    return sf.build({"elements": []}, {"elements": list(roads)}, None, {"elements": list(furniture)}, graph or _graph(FAR), **kw)


def _kind(d, k):
    return [i for i in d["items"] if i["k"] == k]


def _near(a, b, tol=0.05):
    return abs(a - b) < tol


def _ns_road(name="North Road", tags=None, n1=200.0):
    """A two-way road along e = E0 from N0 to N0 + n1, nodes every 10 m (ids 1000 + metres / 10)."""
    pts = [(E0, N0 + d) for d in range(0, int(n1) + 1, 10)]
    return _road(1, {"highway": "residential", "name": name, **(tags or {})}, pts, [1000 + k for k in range(len(pts))])


def _cross_at(i, n, node, name="Cross Street"):
    return _road(i, {"highway": "residential", "name": name}, [(E0 - 60, N0 + n), (E0, N0 + n), (E0 + 60, N0 + n)],
                 [100 * i + 1, node, 100 * i + 2])


def test_a_stop_line_signal_gets_a_nearside_primary_a_far_side_secondary_and_a_cabinet():
    road, cross = _ns_road(), _cross_at(2, 100, 1010)
    sig = _node(1008, E0, N0 + 80, {"highway": "traffic_signals", "traffic_signals:direction": "forward"})
    d = _build([sig], [road, cross])
    signals = _kind(d, "signal")
    prim, = [s for s in signals if s["role"] == "primary"]
    sec, = [s for s in signals if s["role"] == "secondary"]
    assert prim["e"] < E0 - 3 and _near(prim["n"], N0 + 80), "northbound traffic's nearside (west), at the stop line"
    assert _near(prim["brg"], 0, .01) and _near(prim["face"], math.pi, .01), "heads look south at the traffic coming"
    assert sec["e"] > E0 + 3 and sec["n"] > N0 + 100, "secondary past the junction, on the offside"
    cab, = _kind(d, "signal_cabinet")
    assert cab["n"] < prim["n"] and cab["e"] < prim["e"], "the controller stands behind the primary, back from the stop line"
    assert prim["osm"] == "node/1008" and isinstance(cab["osm"], str)


def test_a_signal_without_direction_serves_the_junction_it_is_nearest_and_a_junction_node_signs_every_arm():
    road, cross = _ns_road(), _cross_at(2, 100, 1010)
    sig = _node(1009, E0, N0 + 90, {"highway": "traffic_signals"})   # 10 m short of the junction northbound, 90 m south of nothing
    prim, = [s for s in _kind(_build([sig], [road, cross]), "signal") if s["role"] == "primary"]
    assert _near(prim["brg"], 0, .01), "the approach heading for the junction"
    centre = _node(1010, E0, N0 + 100, {"highway": "traffic_signals"})
    prims = [s for s in _kind(_build([centre], [road, cross]), "signal") if s["role"] == "primary"]
    assert len(prims) == 4, "four arms, four approaches"
    assert all(math.hypot(s["e"] - E0, s["n"] - N0 - 100) > 5 for s in prims), "each set back to its stop line"


def test_a_signal_crossing_gets_a_pedestrian_pole_on_each_kerb_and_kerb_mouths():
    road = _ns_road()
    x = _node(1005, E0, N0 + 50, {"highway": "crossing", "crossing": "traffic_signals", "crossing:island": "yes"})
    d = _build([x], [road])
    peds = [s for s in _kind(d, "signal") if s["role"] == "ped"]
    assert len(peds) == 2 and {s["e"] < E0 for s in peds} == {True, False}
    mouths = _kind(d, "crossing")
    assert len(mouths) == 2 and all(m["v"] == "signals" for m in mouths)
    assert all(_near(abs(m["e"] - E0), 3.0 + 0.4) for m in mouths), "at each kerb of a 6 m residential road"
    assert not _kind(d, "island") and d["dropped_in_lane"] == {"island_on_road": 1}, "an island on a single carriageway: none"


def test_give_way_and_stop_face_the_traffic_heading_for_the_junction():
    road, cross = _ns_road(n1=60), _cross_at(2, 60, 1006)
    gw = _node(1005, E0, N0 + 50, {"highway": "give_way"})
    sign, = _kind(_build([gw], [road, cross]), "give_way")
    assert sign["e"] < E0 and _near(sign["face"], math.pi, .01), "left of the northbound traffic, facing it"
    stop = _node(1005, E0, N0 + 50, {"highway": "stop", "direction": "backward"})
    sign, = _kind(_build([stop], [road, cross]), "stop")
    assert sign["e"] > E0 and _near(sign["face"], 0, .01)


def test_traffic_calming_is_flat_and_a_hump_gets_warning_signs_but_a_mouth_table_does_not():
    road = _ns_road()
    hump = _node(1010, E0, N0 + 100, {"traffic_calming": "hump"})
    d = _build([hump], [road])
    feat, = _kind(d, "calming")
    assert feat["v"] == "hump" and _near(feat["e"], E0)
    signs = _kind(d, "hump")
    assert sorted(round(s["n"]) for s in signs) == [N0 + 80, N0 + 120] and all(s["v"] == "hump" for s in signs)
    table = _node(1001, E0, N0 + 10, {"traffic_calming": "table"})   # 10 m in: northbound it is the mouth's table
    signs = _kind(_build([table], [road]), "hump")
    assert len(signs) == 1 and signs[0]["n"] > N0 + 10, "only the southbound approach, 170 m before it"


def test_a_turn_restriction_is_signed_on_its_from_way_before_the_junction():
    road, cross = _ns_road(n1=100), _cross_at(2, 100, 1010)
    rel = {"type": "relation", "id": 77, "tags": {"type": "restriction", "restriction": "no_right_turn"},
           "members": [{"type": "way", "ref": 1, "role": "from", "geometry": road["geometry"]},
                       {"type": "node", "ref": 1010, "role": "via", **_ll(E0, N0 + 100)},
                       {"type": "way", "ref": 2, "role": "to", "geometry": cross["geometry"]}]}
    sign, = _kind(_build([rel], [road, cross]), "restriction")
    assert sign["sign"] == "no_right_turn" and sign["osm"] == "relation/77"
    assert _near(sign["n"], N0 + 92, .1) and sign["e"] < E0 and _near(sign["face"], math.pi, .01)
    rel["tags"]["restriction"] = "only_straight_on"
    assert _kind(_build([rel], [road, cross]), "restriction")[0]["sign"] == "only_straight"


def test_bus_and_cycle_lanes_are_signed_at_their_start_by_their_kerb_and_repeated():
    road = _ns_road(tags={"busway:left": "lane", "cycleway": "track"}, n1=300)
    d = _build([], [road])
    bus = _kind(d, "bus_lane")
    assert [round(s["n"] - N0) for s in bus] == [5, 205] and all(s["e"] < E0 and s["sign"] == "start" for s in bus)
    cyc = _kind(d, "cycle_lane")
    assert {s["e"] < E0 for s in cyc} == {True, False} and all(s["sign"] == "track" for s in cyc), "a track each side"
    nxt = _road(3, {"highway": "residential", "name": "North Road", "busway:left": "lane"}, [(E0, N0 + 300), (E0, N0 + 400)], [1030, 9])
    assert len(_kind(_build([], [road, nxt]), "bus_lane")) == 2, "the next piece of the same lane is no new start"


def test_red_routes_line_each_nearside_kerb_of_a_tfl_road():
    road = _ns_road(tags={"highway": "trunk"}, n1=300)
    signs = _kind(_build([], [road]), "red_route")
    assert len(signs) == 6 and sum(s["e"] < E0 for s in signs) == 3
    one = _ns_road(tags={"highway": "primary", "operator": "Transport for London", "oneway": "yes"}, n1=300)
    assert all(s["e"] < E0 for s in _kind(_build([], [one]), "red_route")), "a one-way: its nearside only"


def test_a_school_warns_each_approach_on_its_nearest_road():
    road = _ns_road()
    school = _way(50, {"amenity": "school"}, [(E0 + 40, N0 + 90), (E0 + 80, N0 + 90), (E0 + 80, N0 + 130), (E0 + 40, N0 + 130),
                                              (E0 + 40, N0 + 90)])
    signs = _kind(_build([school], [road]), "school")
    assert sorted(round(s["n"] - N0) for s in signs) == [50, 170], "60 m before the school each way"
    assert signs[0]["osm"] == "way/50"


def test_a_20_zone_entry_gets_a_pair_and_a_same_limit_join_none():
    a = _road(1, {"highway": "residential", "maxspeed": "30 mph"}, [(E0, N0), (E0, N0 + 100)], [1, 2])
    b = _road(2, {"highway": "residential", "maxspeed": "20 mph"}, [(E0, N0 + 100), (E0, N0 + 200)], [2, 3])
    pair = _kind(_build([], [a, b]), "zone20")
    assert len(pair) == 2 and {s["e"] < E0 for s in pair} == {True, False} and all(_near(s["n"], N0 + 105) for s in pair)
    b["tags"]["maxspeed"] = "30 mph"
    assert not _kind(_build([], [a, b]), "zone20")


def test_mapped_points_become_their_kinds_with_variants_and_string_ids():
    road = _ns_road(n1=40)
    els = [_node(1, E0 + 10, N0, {"amenity": "waste_basket"}),
           _node(2, E0 + 10, N0 + 5, {"amenity": "recycling", "recycling_type": "container", "recycling:glass_bottles": "yes"}),
           _node(3, E0 + 10, N0 + 10, {"amenity": "telephone", "booth": "K6"}),
           _node(4, E0 + 10, N0 + 15, {"amenity": "telephone"}),
           _node(5, E0 + 10, N0 + 20, {"amenity": "telephone", "covered": "booth"}),
           _node(6, E0 + 10, N0 + 25, {"amenity": "parcel_locker"}),
           _node(7, E0 + 10, N0 + 30, {"amenity": "charging_station"}),
           _node(8, E0 + 20, N0, {"man_made": "surveillance", "surveillance:mount": "pole"}),
           _node(9, E0 + 20, N0 + 5, {"man_made": "street_cabinet", "street_cabinet": "telecom"}),
           _node(10, E0 + 20, N0 + 10, {"man_made": "street_cabinet", "street_cabinet": "traffic_signals"}),
           _node(11, E0 + 20, N0 + 15, {"emergency": "fire_hydrant", "fire_hydrant:type": "underground"}),
           _node(12, E0 + 20, N0 + 20, {"advertising": "screen"}),
           _node(13, E0 + 20, N0 + 25, {"advertising": "column"}),
           _node(14, E0 + 30, N0, {"barrier": "bollard", "bollard": "removable"}),
           _node(15, E0 + 30, N0 + 5, {"barrier": "bollard", "bollard": "rising"}),
           _node(16, E0 + 30, N0 + 10, {"amenity": "grit_bin"}),
           _node(17, E0 + 30, N0 + 15, {"highway": "street_lamp", "lamp_mount": "straight_mast"}),
           _node(18, E0 + 30, N0 + 20, {"barrier": "planter"}),
           _node(1002, E0, N0 + 20, {"amenity": "waste_basket"}),                 # on the road's centreline: side unknown
           _node(1003, E0, N0 + 30, {"barrier": "bollard"}),                      # a filter across the road: kept
           _way(60, {"barrier": "bollard", "bollard": "fixed"}, [(E0 + 40, N0), (E0 + 40, N0 + 14)])]
    d = _build(els, [road])
    k = {i["osm"]: i for i in d["items"]}
    assert k["node/1"]["k"] == "waste_basket" and k["node/2"]["v"] == "glass"
    assert "node/3" not in k and k["node/4"]["k"] == "telephone_hub" and k["node/5"]["k"] == "phone_kiosk"
    assert k["node/6"]["k"] == "parcel_locker" and k["node/7"]["k"] == "charging"
    assert k["node/8"]["v"] == "pole" and k["node/9"]["k"] == "cabinet" and k["node/10"]["k"] == "signal_cabinet"
    assert k["node/11"]["k"] == "hydrant" and k["node/12"]["k"] == "billboard" and k["node/12"]["v"] == "digital"
    assert k["node/13"]["k"] == "advert" and k["node/14"]["bollard"] == "removable" and k["node/15"]["k"] == "rising_bollard"
    assert k["node/16"]["k"] == "grit_bin" and k["node/17"]["k"] == "lamp" and k["node/18"]["k"] == "planter_block"
    assert "node/1002" not in k and d["dropped_on_centreline"]["waste_basket"] == 1 and k["node/1003"]["k"] == "bollard"
    line = [i for i in d["items"] if i.get("osm") == "way/60"]
    assert len(line) == 11 and all(i["bollard"] == "fixed" for i in line), "a bollard every 1.4 m along the 14 m line"
    assert all(isinstance(i["osm"], str) for i in d["items"] if "osm" in i)


def test_an_unmounted_camera_is_on_a_wall_beside_a_building_else_on_a_pole():
    road = _ns_road(n1=40)
    cams = [_node(1, E0 + 10, N0, {"man_made": "surveillance"}), _node(2, E0 + 30, N0, {"man_made": "surveillance"})]
    wall = box(E0 + 10.5, N0 - 5, E0 + 20, N0 + 5)
    d = _build(cams, [road], buildings=[wall])
    assert [c["v"] for c in sorted(_kind(d, "cctv"), key=lambda c: c["osm"])] == ["wall", "pole"]


def test_a_supermarket_links_the_car_park_beside_it_only():
    shop = _way(70, {"shop": "supermarket"}, [(E0 + 10, N0), (E0 + 40, N0), (E0 + 40, N0 + 30), (E0 + 10, N0 + 30), (E0 + 10, N0)])
    park = _way(71, {"amenity": "parking"}, [(E0 + 50, N0), (E0 + 90, N0), (E0 + 90, N0 + 30), (E0 + 50, N0 + 30), (E0 + 50, N0)])
    far = _way(72, {"amenity": "parking"}, [(E0 + 500, N0), (E0 + 540, N0), (E0 + 540, N0 + 30), (E0 + 500, N0 + 30), (E0 + 500, N0)])
    s, = _kind(_build([shop, park, far]), "supermarket")
    assert _near(s["e"], E0 + 25) and s["parking"] == [E0 + 70, N0 + 15]
    s, = _kind(_build([shop, far]), "supermarket")
    assert "parking" not in s


def test_works_sites_near_the_network_are_kept_with_a_centroid():
    site = _way(80, {"landuse": "construction"}, [(E0 + 6, N0), (E0 + 30, N0), (E0 + 30, N0 + 40), (E0 + 6, N0 + 40), (E0 + 6, N0)])
    far = _way(81, {"landuse": "construction"}, [(E0 + 600, N0), (E0 + 630, N0), (E0 + 630, N0 + 40), (E0 + 600, N0)])
    d = _build([site, far], graph=_graph([(E0, N0 - 50), (E0, N0 + 90)]))
    c, = _kind(d, "construction")
    assert c["osm"] == "way/80" and _near(c["e"], E0 + 18) and _near(c["n"], N0 + 20)


def test_the_lane_rule_leaves_out_standing_items_near_a_ridden_centreline_but_not_flat_ones():
    ridden = _graph([(E0, N0 - 50), (E0, N0 + 250)], width=3.0)   # a 3 m ridden path along the road's line
    road = _ns_road()
    els = [_node(1, E0 + 1.0, N0 + 20, {"amenity": "waste_basket"}), _node(2, E0 + 6.0, N0 + 30, {"amenity": "waste_basket"}),
           _node(1005, E0, N0 + 50, {"highway": "crossing", "crossing": "zebra"})]
    d = _build(els, [road], ridden)
    assert [i["osm"] for i in _kind(d, "waste_basket")] == ["node/2"] and d["dropped_in_lane"]["waste_basket"] == 1
    assert len(_kind(d, "crossing")) == 2


def test_name_plates_name_each_arm_at_a_network_junction_and_ads_carry_destinations():
    road = _ns_road(tags={"highway": "primary", "destination": "Oxford Circus;Marble Arch", "oneway": "yes"})
    cross = _cross_at(2, 100, 1010)
    sig = _node(1010, E0, N0 + 100, {"highway": "traffic_signals"})
    d = _build([sig], [road, cross], _graph([(E0 - 300, N0 + 108), (E0 + 300, N0 + 108)], [(E0, N0), (E0, N0 + 100)]))
    plates = _kind(d, "name_plate")
    assert {p["txt"] for p in plates} == {"North Road", "Cross Street"} and all(p["v"] == "posts" for p in plates)
    ads, = _kind(d, "ads")
    assert ads["txt"] == "Oxford Circus;Marble Arch" and ads["n"] < N0 + 50 and ads["e"] < E0


def test_ads_without_destinations_carry_the_junctions_road_numbers_and_generic_words_and_signals_their_lanes():
    road = _ns_road(tags={"highway": "primary", "ref": "A4", "lanes": "4"})
    cross = _road(2, {"highway": "primary", "name": "Cross Street", "ref": "A315;A4020"}, [(E0 - 120, N0 + 100), (E0, N0 + 100),
                                                                                           (E0 + 120, N0 + 100)], [201, 1010, 202])
    sig = _node(1010, E0, N0 + 100, {"highway": "traffic_signals"})
    d = _build([sig], [road, cross], _graph([(E0 - 300, N0 + 108), (E0 + 300, N0 + 108)], [(E0, N0), (E0, N0 + 100)]))
    north, = [a for a in _kind(d, "ads") if a["n"] < N0 + 60]
    assert north["txt"] == "^|The North|A4;<|The West|A315;>|The City|A315", "ahead, left and right from the northbound approach"
    assert all(s["ln"] == 2 for s in _kind(d, "signal") if s["role"] == "primary" and s["brg"] in (0.0, math.pi)), "half a two-way's 4"
    assert sf.lanes_toward({"lanes": "3", "oneway": "yes"}, 1) == 3 and sf.lanes_toward({"lanes": "3", "oneway": "yes"}, -1) is None
    assert sf.lanes_toward({"lanes:backward": "3", "lanes": "5"}, -1) == 3 and sf.lanes_toward({}, 1) is None
    quiet = _cross_at(3, 100, 1010, "Side Street")   # a residential crossroads with no road number: no sign
    d = _build([sig], [_ns_road(tags={"highway": "primary"}), quiet], _graph([(E0 - 300, N0 + 108), (E0 + 300, N0 + 108)]))
    assert not _kind(d, "ads")


def test_items_carry_their_borough_and_road_class():
    left = Polygon([(E0 - 1000, N0 - 1000), (E0 + 0.5, N0 - 1000), (E0 + 0.5, N0 + 1000), (E0 - 1000, N0 + 1000)])
    right = Polygon([(E0 + 0.5, N0 - 1000), (E0 + 1000, N0 - 1000), (E0 + 1000, N0 + 1000), (E0 + 0.5, N0 + 1000)])
    gj = {"features": [{"properties": {"LAD24CD": "E09000033", "LAD24NM": "Westminster"}, "geometry": mapping(left)},
                       {"properties": {"LAD24CD": "E09000011", "LAD24NM": "Greenwich"}, "geometry": mapping(right)}]}
    bor = bormod.Boroughs(gj, parks=[box(E0 - 100, N0 + 500, E0 - 50, N0 + 600)])
    assert bor.at(E0 - 10, N0) == "wcc" and bor.at(E0 + 10, N0) == "greenwich" and bor.at(E0 - 70, N0 + 550) == "rpk"
    assert bor.at(E0 + 5000, N0) is None
    d = _build([_node(1, E0 - 6, N0 + 20, {"amenity": "waste_basket"})], [_ns_road(tags={"highway": "secondary"})], boroughs=bor)
    b, = _kind(d, "waste_basket")
    assert b["b"] == "wcc" and b["rc"] == "secondary"
    assert any("Office for National Statistics" in a for a in d["attribution"])


def test_street_context_stretches_merge_per_side_with_frontage_class_and_flags():
    graph = _graph([(E0, N0), (E0, N0 + 100)])
    roads = [({"highway": "trunk", "name": "Ridden"}, [(E0, N0 - 10), (E0, N0 + 110)])]
    homes = [("osm-1", box(E0 - 20, N0 + k, E0 - 8, N0 + k + 8), 9.0) for k in range(0, 100, 10)]
    park = box(E0 + 4, N0 - 20, E0 + 60, N0 + 120)
    ctx = sc.build(graph, roads, None, homes, {"osm-1": {"building": "terrace"}}, [], [park], [(E0 + 35, N0 + n) for n in (10, 50, 90)] * 2)
    left = [r for r in ctx["e0"] if r["side"] == "l"]
    right = [r for r in ctx["e0"] if r["side"] == "r"]
    assert len(left) == 1 and left[0]["frontage"] == "residential" and _near(left[0]["s1"], 100, .2)
    assert len(right) == 1 and right[0]["frontage"] == "park" and right[0]["cons"] is True
    assert left[0]["rc"] == "trunk" and left[0]["tlrn"] is True and "b" not in left[0]
    shops = sc.build(graph, roads, None, homes, {}, [(E0 - 10, N0 + 5)], [], [])
    assert shops["e0"][0]["frontage"] == "shop" and shops["e0"][0]["s1"] < 30, "a shop node fronts its own stretch only"
    json.dumps(ctx)   # plain JSON types
    assert sc.building_use({"building": "church"}) == "civic" and sc.building_use({"building": "warehouse"}) == "industrial"
    assert sc.building_use({"building": "retail"}) == "shop" and sc.building_use({}) == "residential"
