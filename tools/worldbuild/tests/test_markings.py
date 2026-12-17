from worldbuild import markings as mk
from worldbuild.geo import bng_to_wgs84


def _way(i, tags, pts, nodes):
    geom = [dict(zip(("lat", "lon"), bng_to_wgs84(e, n))) for e, n in pts]
    return {"type": "way", "id": i, "tags": tags, "geometry": geom, "nodes": nodes}


def test_kerbside_reads_restrictions_bays_and_the_old_scheme_per_side():
    assert mk.kerbside({"parking:both:restriction": "no_parking"}, "left") == "dy"
    assert mk.kerbside({"parking:both:restriction": "no_parking", "parking:both:restriction:conditional": "x"}, "right") == "sy"
    assert mk.kerbside({"parking:right:restriction": "no_stopping"}, "right") == "dr"
    assert mk.kerbside({"parking:left": "lane"}, "left") == "bay"
    assert mk.kerbside({"parking:left": "lane"}, "right") is None
    assert mk.kerbside({"parking:lane:both": "no_parking"}, "left") == "dy"
    assert mk.kerbside({}, "left") is None


def test_lane_sides_follow_the_way_and_flip_against_it():
    assert mk.lane_side({"busway:left": "lane"}, "busway", 0) == "left"
    assert mk.lane_side({"busway:left": "lane"}, "busway", -1) == "right"
    assert mk.lane_side({"cycleway:both": "lane"}, "cycleway", 0) == "both"
    assert mk.lane_side({"cycleway": "lane"}, "cycleway", 1) == "left"   # a one-way's untagged lane is on its nearside
    assert mk.lane_side({"cycleway:left": "separate"}, "cycleway", 0) is None


def test_bus_lanes_from_the_lanes_scheme_are_the_nearside_of_their_direction():
    assert mk.bus_lanes({"psv:lanes": "designated|yes|yes"}, 1) == "left"             # a one-way's first lane
    assert mk.bus_lanes({"lanes:psv": "1"}, 1) == "left"
    assert mk.bus_lanes({"lanes:bus": "1"}, -1) == "right"                             # a one-way against its nodes
    assert mk.bus_lanes({"psv:lanes:backward": "designated|yes"}, 0) == "right"
    assert mk.bus_lanes({"lanes:psv:forward": "1", "lanes:psv:backward": "1"}, 0) == "both"
    assert mk.bus_lanes({"bus:lanes": "yes|designated"}, 1) is None                    # an offside lane is not a kerbside bus lane
    assert mk.bus_lanes({"psv:lanes": "designated|yes|yes|designated"}, 0) == "both"   # two-way: first and last lanes
    assert mk.bus_lanes({"lanes:psv": "1"}, 0) is None                                 # one lane on a two-way road: which side?
    assert mk.bus_lanes({}, 0) is None
    rec = mk.way_record({"highway": "primary", "oneway": "yes", "lanes": "3", "lanes:psv": "1", "busway:right": "lane"})
    assert rec["bus"] == "both"                                                        # both schemes together


def test_crossing_kinds():
    assert mk.crossing_kind({"crossing": "traffic_signals", "crossing:markings": "dots"}) == "signals"
    assert mk.crossing_kind({"crossing": "uncontrolled", "crossing:markings": "zebra"}) == "zebra"
    assert mk.crossing_kind({"highway": "cycleway", "crossing": "marked", "crossing:markings": "dots"}) == "cycle"
    assert mk.crossing_kind({"crossing": "unmarked"}) == "plain"
    assert mk.crossing_kind({"crossing": "informal"}) is None


def test_build_finds_give_way_ends_crossings_red_roads_and_edge_runs():
    osm = {"elements": [
        _way(1, {"highway": "primary", "name": "Main", "lanes": "2", "parking:both:restriction": "no_parking"},
             [(529000, 180000), (529100, 180000), (529200, 180000)], [11, 12, 13]),
        _way(2, {"highway": "residential", "name": "Side"}, [(529100, 180080), (529100, 180000)], [21, 12]),
        _way(3, {"highway": "tertiary", "name": "The Mall", "surface": "asphalt"}, [(529200, 180000), (529300, 180000)], [13, 31]),
        _way(4, {"highway": "footway", "footway": "crossing", "crossing": "zebra"}, [(529050, 179995), (529050, 180005)], [41, 42]),
        _way(5, {"highway": "footway"}, [(529000, 179990), (529300, 179990)], [51, 52]),
    ]}
    graph = {"edges": [{"id": "main", "roadName": "Main", "widthM": 9,
                        "points": [{"e": 529200 - 2 * k, "n": 180000.5} for k in range(101)]}]}
    d = mk.build(osm, graph)
    assert d["ways"]["osm-1"]["kerb_l"] == d["ways"]["osm-1"]["kerb_r"] == "dy"
    assert d["ways"]["osm-2"]["giveway"] == [[529100.0, 180000.0]]       # the side road's end on the primary
    assert "giveway" not in d["ways"]["osm-1"]
    assert "giveway" in d["ways"]["osm-3"]                                # a tertiary ending on a primary's end still gives way
    assert d["ways"]["osm-3"]["red"] == 1 and "red" not in d["ways"]["osm-1"]
    assert mk.way_record({"highway": "tertiary", "name": "Queens Gardens"})["red"] == 1   # OSM spells the Memorial's ring without the apostrophe
    assert d["ways"]["osm-5"]["path_m"] == 1.8 and "giveway" not in d["ways"]["osm-5"]
    assert d["crossings"] == [{"kind": "zebra", "points": [[529050.0, 179995.0], [529050.0, 180005.0]]}]
    runs = d["edges"]["main"]
    assert [r["way"] for r in runs] == ["osm-1"] and runs[0]["rev"] == 1 and runs[0]["to"] == 200.0
    assert any("Crown copyright" in a for a in d["attribution"])


def test_a_controlled_crossing_carries_how_far_its_street_runs_clear_of_other_roads_each_way():
    # Main runs north, carried straight on by Upper Main at 180200 (a continuation, not a junction); Side joins from the east 12 m
    # north of the signal crossing; a driveway and a cycle track beside the kerb are no junctions (zig-zags run past them). "clear":
    # metres along the street from the crossing to the next road's edge, [left, right] of the crossing drawn first point to last.
    osm = {"elements": [
        _way(1, {"highway": "primary", "name": "Main"}, [(529000, 180000), (529000, 180112), (529000, 180200)], [11, 12, 13]),
        _way(2, {"highway": "primary", "name": "Upper Main"}, [(529000, 180200), (529000, 180400)], [13, 14]),
        _way(3, {"highway": "residential", "name": "Side"}, [(529080, 180112), (529000, 180112)], [31, 12]),
        _way(4, {"highway": "service", "service": "driveway"}, [(529030, 180090), (529004.5, 180090)], [41, 42]),
        _way(5, {"highway": "cycleway"}, [(529007, 180000), (529007, 180400)], [51, 52]),
        _way(6, {"highway": "footway", "footway": "crossing", "crossing": "traffic_signals"}, [(528990, 180100), (529010, 180100)], [61, 62]),
        _way(7, {"highway": "footway", "footway": "crossing", "crossing": "zebra"}, [(529010, 180196), (528990, 180196)], [71, 72]),
        _way(8, {"highway": "footway", "footway": "crossing", "crossing": "unmarked"}, [(528990, 180300), (529010, 180300)], [81, 82]),
    ]}
    cs = {c["kind"]: c for c in mk.build(osm, {"edges": []})["crossings"]}
    north, south = cs["signals"]["clear"]                 # drawn west to east: north (ahead along Main) is its left
    assert 12 - 3 - 0.2 < north <= 12 - 3                 # Side's 6 m carriageway meets Main 12 m on: its near edge 9 m on
    assert south == mk.CLEAR_LOOK_M                       # the driveway and the cycle track are not roads that make a junction
    assert "clear" not in cs["zebra"]                     # clear both ways: Upper Main carries Main straight on; Side is 84 m back
    assert "clear" not in cs["plain"]                     # only a controlled crossing has zig-zags to place


def test_a_crossing_piece_ending_a_few_millimetres_short_of_its_street_still_measures_its_clearance():
    """OSM splits a crossing way at the road's node: a piece can end 1-4 mm short of the road once projected (Pall Mall's junction
    crossings at 529724,180367 and 529676,180339; Horse Guards Road's at 529905,179712), and it is a junction crossing all the same."""
    osm = {"elements": [
        _way(1, {"highway": "primary", "name": "Main"}, [(529000, 180000), (529000, 180112), (529000, 180200)], [11, 12, 13]),
        _way(3, {"highway": "residential", "name": "Side"}, [(529080, 180112), (529000, 180112)], [31, 12]),
        _way(6, {"highway": "footway", "footway": "crossing", "crossing": "traffic_signals"}, [(528990, 180100), (528999.997, 180100)], [61, 62]),
    ]}
    (c,) = mk.build(osm, {"edges": []})["crossings"]
    assert 12 - 3 - 0.2 < c["clear"][0] <= 12 - 3


def test_a_tunnel_is_never_marked_nor_an_edge_run():
    """The Piccadilly Underpass under Hyde Park Corner: no lane lines for it on the island above, and the edge over it never takes its tags."""
    osm = {"elements": [
        _way(1, {"highway": "primary", "name": "Piccadilly Underpass", "tunnel": "yes", "layer": "-2", "lanes": "2"},
             [(528300, 179850), (528500, 179850)], [11, 12]),
        _way(2, {"highway": "cycleway", "name": "Over"}, [(528300, 179853), (528500, 179853)], [21, 22]),
    ]}
    graph = {"edges": [{"id": "over", "roadName": "Over", "widthM": 3, "points": [{"e": 528300 + 2 * k, "n": 179850.0} for k in range(101)]}]}
    d = mk.build(osm, graph)
    assert "osm-1" not in d["ways"] and all(r["way"] != "osm-1" for r in d["edges"]["over"])
    assert d["ways"]["osm-2"]["hw"] == "cycleway"


def test_paths_keep_their_own_width_and_surface_without_stealing_car_lanes():
    osm = {"elements": [
        _way(1, {"highway": "footway", "width": "2.6", "bicycle": "designated", "segregated": "yes"},
             [(528300, 179851), (528500, 179851)], [11, 12]),
        _way(2, {"highway": "cycleway"}, [(528300, 179852), (528500, 179852)], [21, 22]),
        _way(3, {"highway": "primary", "lanes": "3"}, [(528300, 179855), (528500, 179855)], [31, 32]),
    ]}
    data = mk.build(osm, {"edges": [{"id": "test", "cars": True, "points": [{"e": x, "n": 179852} for x in (528310, 528490)]}]})
    assert data["ways"]["osm-1"] == {"hw": "footway", "path_m": 2.6, "surf": "flags", "split": 1}
    assert data["edges"]["test"][0]["way"] == "osm-3"
    assert mk.way_record({"highway": "service", "service": "alley"})["surf"] == "sett"
    assert "surf" not in mk.way_record({"highway": "service", "service": "alley", "surface": "asphalt"})


def test_tracks_lanes_and_separately_mapped_ways_are_distinct():
    rec = mk.way_record({"highway": "primary", "cycleway": "lane", "cycleway:left": "track"})
    assert rec["track"] == "left" and rec["cycle"] == "right"
    rec = mk.way_record({"highway": "primary", "cycleway": "track", "cycleway:right": "separate"})
    assert rec["track"] == "left" and "cycle" not in rec
    assert mk.lane_side({"cycleway": "track"}, "cycleway", -1, "track") == "right"


def test_run_measures_clearances_with_the_areas_measured_widths(tmp_path, monkeypatch):
    """markings reads the area's measured carriageway widths (areas/<area>.toml widths, as build_area does): Side measured 4 m wide
    starts 2 m short of its centreline, not the residential default's 3 m."""
    import json
    (tmp_path / "areas").mkdir(); (tmp_path / "raw").mkdir(); (tmp_path / "out" / "chunks").mkdir(parents=True)
    (tmp_path / "areas" / "t.toml").write_text("widths = [{ osm_id = 3, width_m = 4.0 }]\n", encoding="utf-8")
    osm = {"elements": [
        _way(1, {"highway": "primary", "name": "Main"}, [(529000, 180000), (529000, 180112), (529000, 180200)], [11, 12, 13]),
        _way(3, {"highway": "residential", "name": "Side"}, [(529080, 180112), (529000, 180112)], [31, 12]),
        _way(6, {"highway": "footway", "footway": "crossing", "crossing": "traffic_signals"}, [(528990, 180100), (529010, 180100)], [61, 62]),
    ]}
    (tmp_path / "raw" / "osm_t.json").write_text(json.dumps(osm), encoding="utf-8")
    (tmp_path / "out" / "graph.json").write_text(json.dumps({"edges": []}), encoding="utf-8")
    (tmp_path / "out" / "chunks" / "index.json").write_text(json.dumps({"chunks": [{"e0": 528500, "n0": 179500, "e1": 529500, "n1": 180500}]}),
                                                            encoding="utf-8")
    monkeypatch.setattr(mk, "ROOT", tmp_path)
    (tmp_path / "raw" / "osm_t_nodes.json").write_text(json.dumps({"elements": []}), encoding="utf-8")
    (c,) = mk.run("t", tmp_path / "out", tmp_path / "raw")["crossings"]
    assert 12 - 2 - 0.2 < c["clear"][0] <= 12 - 2


def test_ealing_mall_is_not_ceremonial_red():
    assert "red" not in mk.way_record({"highway": "primary", "name": "The Mall", "ref": "A4020"})
    assert mk.way_record({"highway": "tertiary", "name": "The Mall"})["red"] == 1
