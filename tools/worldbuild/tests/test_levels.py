import numpy as np
import pytest
import shapely
from shapely import affinity
from shapely.geometry import LineString, Polygon, box

from worldbuild import levels, pads
from worldbuild.geo import bng_to_wgs84

# The tests draw in a local frame round (0, 0); OSM's lat/lon round trip drifts tens of metres that far from London, so every shape and
# sampler is shifted to (E0, N0) here.
E0, N0 = 529000.0, 182000.0


def _ll(e, n):
    lat, lon = bng_to_wgs84(np.array([float(e) + E0]), np.array([float(n) + N0]))
    return {"lat": float(lat[0]), "lon": float(lon[0])}


def osm(*elements):
    return {"elements": list(elements)}


def way(i, pts, **tags):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts]}


area = way   # a closed ring


def line_e(e0, e1, n):
    return [(e0, n), (e1, n)]


def square(e, n, w):
    return [(e - w / 2, n - w / 2), (e + w / 2, n - w / 2), (e + w / 2, n + w / 2), (e - w / 2, n + w / 2), (e - w / 2, n - w / 2)]


def _local(f):
    return lambda pts: f(np.asarray(pts, float).reshape(-1, 2) - (E0, N0))


def dtm(h):
    return _local(lambda p: np.full(len(p), float(h)))


def dsm_lift(base, top, e0, e1):
    return _local(lambda p: np.where((p[:, 0] >= e0) & (p[:, 0] <= e1), float(top), float(base)))


def dtm_pit(street, floor, ring):
    return _local(lambda p: np.where(shapely.contains_xy(Polygon(ring), p[:, 0], p[:, 1]), float(floor), float(street)))


def _shift(g):
    return affinity.translate(g, E0, N0)


def build(o, sample_dtm, sample_dsm, roads, exclude, buildings=(), widths=None):
    return levels.build(o, sample_dtm, sample_dsm, [[(e + E0, n + N0, *h) for e, n, *h in r] for r in roads],
                        [_shift(x) for x in exclude], [_shift(b) for b in buildings], **({"widths": widths} if widths else {}))


def test_footbridge_with_lift_becomes_a_deck():
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=40), [], [])
    assert d["decks"][0]["id"] == "osm-1" and all(10.5 <= h <= 11.5 for h in d["decks"][0]["top"])


def test_deck_needs_osm_tag_and_consistent_lift():
    canopy = build(osm(way(1, line_e(0, 40, n=10), highway="footway")), dtm(5), dsm_lift(5, 18, e0=0, e1=40), [], [])
    patchy = build(osm(way(2, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=10), [], [])
    assert canopy["decks"] == [] and patchy["decks"] == []


def test_low_deck_over_a_ridden_road_is_dropped():
    road = [[(20, -50), (20, 50)]]
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 8.5, e0=0, e1=40), road, [])
    assert d["decks"] == []


def test_sunken_square_reads_floor_and_street():
    sq = build(osm(area(3, square(20, 20, 16), highway="pedestrian", area="yes", layer="-1")), dtm_pit(9, 4, square(20, 20, 16)), dtm(9), [], [])
    s = sq["sunken"][0]
    assert s["floor"] == pytest.approx(4, abs=.2) and s["street"] == pytest.approx(9, abs=.2) and s["edge"] == "wall"


def test_wharf_hero_regions_are_excluded():
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=40), [], [box(-5, 0, 45, 20)])
    assert d["decks"] == []


def test_clearance_uses_the_networks_own_road_height(capsys):
    deck = osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes"))
    low = build(deck, dtm(5), dsm_lift(5, 11, e0=0, e1=40), [[(20, -50, 7.6), (20, 50, 7.6)]], [])   # 11 - .6 - 7.6 = 2.8
    assert low["decks"] == [] and "dropped deck osm-1: clearance 2.8 m" in capsys.readouterr().out
    high = build(deck, dtm(5), dsm_lift(5, 11, e0=0, e1=40), [[(20, -50, 7.0), (20, 50, 7.0)]], [])  # 3.4 m: kept
    assert [x["id"] for x in high["decks"]] == ["osm-1"]


def test_a_way_along_the_network_is_its_own_deck():
    d = build(osm(way(1, line_e(0, 40, n=11.5), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=40),
              [[(-10, 10, 5), (50, 10, 5)]], [])
    assert d["decks"] == []


def test_canopy_or_roof_at_a_decks_end_is_not_its_top():
    # A 60 m footbridge rising 11 -> 12 m whose last 6 m and a 10 m stretch of the middle run under canopies at 17 m: its top
    # keeps the ramp end to end (under the middle one, the deck's level beside it).
    dsm = _local(lambda p: np.where((p[:, 0] > 54) | (np.abs(p[:, 0] - 25) < 5), 17.0, 11 + p[:, 0] / 60))
    (deck,) = build(osm(way(1, line_e(0, 60, n=10), highway="footway", bridge="yes")), dtm(5), dsm, [], [])["decks"]
    assert deck["top"] == pytest.approx([11 + (e - E0) / 60 for e, _ in deck["line"]], abs=.25) and max(deck["top"]) < 12
    # ...and a layer-1 walk through a building is not lifted by its roof
    inside = build(osm(way(2, line_e(0, 40, n=10), highway="footway", layer="1")), dtm(5), dsm_lift(5, 11, 0, 40), [], [],
                   buildings=[box(-2, 5, 42, 15)])
    assert inside["decks"] == []


def test_deck_parapet_by_tag():
    def parapet(**tags):
        d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes", **tags)), dtm(5), dsm_lift(5, 11, 0, 40), [], [])
        return d["decks"][0]["parapet"]
    assert (parapet(), parapet(material="glass"), parapet(heritage="2")) == ("steel", "glass", "stone")


def test_stairs_rise_along_their_line_and_meet_a_deck():
    o = osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes"), way(5, [(52, 10), (42, 10)], highway="steps"),
            way(6, [(0, 40), (0, 50)], highway="steps"))
    slope = _local(lambda p: 5 + 0.1 * p[:, 1])                      # the ground rises 1 m per 10 m north
    lift = _local(lambda p: np.where((p[:, 0] >= 0) & (p[:, 0] <= 40) & (np.abs(p[:, 1] - 10) < 1), 11.0, 5 + 0.1 * p[:, 1]))
    d = build(o, slope, lift, [], [])
    stairs = {s["id"]: s["line"] for s in d["stairs"]}
    deck_end, hill = stairs["osm-5"], stairs["osm-6"]
    assert deck_end[0][2] == pytest.approx(6) and deck_end[-1][2] == pytest.approx(11)          # from the ground up to the deck's top
    assert [h for _, _, h in hill] == pytest.approx([9, 10]) and hill[0][1] < hill[-1][1]


def test_sunken_area_by_a_road_is_dropped_and_shallow_untagged_left_out(capsys):
    ring = square(20, 20, 16)                                         # its edge at e 28
    near = build(osm(area(3, ring, highway="pedestrian", area="yes", layer="-1")), dtm_pit(9, 4, ring), dtm(9),
                 [[(31.5, -50), (31.5, 50)]], [])
    assert near["sunken"] == [] and "dropped sunken osm-3: 3.5 m from the road" in capsys.readouterr().out
    far = build(osm(area(3, ring, highway="pedestrian", area="yes")), dtm_pit(9, 7, ring), dtm(9), [[(33, -50), (33, 50)]], [])
    assert [(s["id"], s["edge"]) for s in far["sunken"]] == [("osm-3", "balustrade")]           # 2 m deep, untagged: sunken
    flat = build(osm(area(3, ring, highway="pedestrian", area="yes")), dtm_pit(9, 8, ring), dtm(9), [], [])
    assert flat["sunken"] == []                                                                # 1 m: just paving


def test_sunken_pads_are_the_sunken_entries():
    ring = square(20, 20, 16)
    o = osm(area(3, ring, highway="pedestrian", area="yes", layer="-1"))
    (s,) = build(o, dtm_pit(9, 4, ring), dtm(9), [], [])["sunken"]
    (pad,) = levels.sunken_pads(o, dtm_pit(9, 4, ring), [], [])
    region, z, blend = pad
    assert region.equals(Polygon(s["ring"])) and z(np.array([1.0]), np.array([2.0]))[0] == s["floor"] and blend == 0.0
    assert levels.sunken_pads(o, dtm_pit(9, 4, ring), [_shift(box(0, 0, 40, 40))], []) == []   # the Wharf's own are excluded


def test_area_pads_drop_the_generic_sunken_areas_and_count_them_as_own():
    ring = square(20, 20, 16)
    o = osm(area(3, ring, highway="pedestrian", area="yes", layer="-1"))
    bbox = (E0 - 100, N0 - 100, E0 + 100, N0 + 100)
    out, others = pads.area_pads(bbox, dtm_pit(9, 4, ring), [_shift(Polygon(ring)), _shift(box(40, 0, 50, 10))], osm=o)
    assert out[-1][0].equals(_shift(Polygon(ring[:-1]))) and out[-1][2] == 0.0
    assert others.equals(_shift(box(40, 0, 50, 10)))                  # the square's own outline is the pad's, not another building
    assert len(pads.area_pads(bbox, dtm_pit(9, 4, ring))[0]) == len(out) - 1


def test_a_sidewalk_beside_a_ridden_bridge_is_the_bridge_models():
    # A footway 10 m off a ridden bridge's centreline at the bridge's own level: the game's bridge model carries it.
    walk = osm(way(1, line_e(0, 40, n=20), highway="footway", bridge="yes"))
    assert build(walk, dtm(5), dsm_lift(5, 11, 0, 40), [[(-10, 10, 11), (50, 10, 11)]], [])["decks"] == []
    assert len(build(walk, dtm(5), dsm_lift(5, 11, 0, 40), [[(-10, 10, 5), (50, 10, 5)]], [])["decks"]) == 1   # beside a street below


def test_stairs_by_a_ridden_road_are_dropped(capsys):
    d = build(osm(way(5, [(0, 0), (0, 10)], highway="steps")), dtm(5), dtm(5), [[(-50, 11.5), (50, 11.5)]], [])
    assert d["stairs"] == [] and "dropped stairs osm-5: 1.5 m from the road" in capsys.readouterr().out


def test_shafts_raised_areas_and_dry_layer_tags_are_not_sunken():
    ring = square(20, 20, 16)
    def sunk(floor, **tags):
        return build(osm(area(3, ring, highway="pedestrian", area="yes", **tags)), dtm_pit(9, floor, ring), dtm(9), [], [])["sunken"]
    assert sunk(-30) == []                                  # a 39 m pit is a shaft or a building site in the LiDAR
    assert sunk(8.8, layer="-1") == [] and sunk(8.3, layer="-1") == []   # OSM says below, the DTM sees under 1 m: a cover or a habit
    assert sunk(4, layer="1") == [] and sunk(4, building="air_shaft") == []
    assert len(sunk(8, layer="-1")) == 1                    # 1 m and tagged below: sunken


def test_a_square_on_a_slope_is_not_sunken():
    # A 40 m pedestrian square on a 10 % slope: the ring's median stands 1.6 m over the 10th-percentile floor, but its low quarter
    # does not: the slope, not a sunken square (R19). The pit test above still reads sunken.
    slope = _local(lambda p: 5 + 0.1 * p[:, 1])
    d = build(osm(area(3, square(20, 20, 40), highway="pedestrian", area="yes")), slope, slope, [], [])
    assert d["sunken"] == []


def test_stairs_rising_under_0_3_m_are_dropped(capsys):
    o = osm(way(5, [(0, 0), (0, 10)], highway="steps"), way(6, [(20, 0), (20, 10)], highway="steps"))
    d = build(o, _local(lambda p: 5 + np.where(p[:, 0] > 10, 0.05, 0.02) * p[:, 1]), dtm(5), [], [])
    assert [s["id"] for s in d["stairs"]] == ["osm-6"]                 # 0.2 m: dropped; 0.5 m: kept
    assert "dropped 1 stairs rising under 0.3 m" in capsys.readouterr().out


def test_a_stair_just_outside_a_hero_outline_is_skipped():
    # R22: a hero builds a solid cover band 2.9 m either side of its outline, so the exclusion reaches 3 m out.
    o = osm(way(5, [(31, 0), (31, 10)], highway="steps"))
    slope = _local(lambda p: 5 + 0.1 * p[:, 1])
    assert build(o, slope, slope, [], [box(0, 0, 30, 10)])["stairs"] == []     # 1 m outside the outline
    assert len(build(o, slope, slope, [], [box(0, 0, 27, 10)])["stairs"]) == 1  # 4 m outside: kept


def test_stair_towers_steeper_than_45_degrees_are_dropped(capsys):
    # A deck at 11 m over ground at 5: a 10 m flight up to it climbs 6 m (kept); a 4 m one is a stair tower mapped as a line.
    o = osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes"), way(5, [(52, 10), (42, 10)], highway="steps"),
            way(6, [(-6, 10), (-2, 10)], highway="steps"))
    d = build(o, dtm(5), dsm_lift(5, 11, 0, 40), [], [])
    assert [s["id"] for s in d["stairs"]] == ["osm-5"]
    assert "dropped 1 stairs rising more than their run" in capsys.readouterr().out


def test_a_square_open_on_one_side_to_low_ground_is_not_sunken():
    # A 16 m pit (floor 4, street 9) whose ring has a 12 m gap at the floor's level on its south side (about 13 % of the ring): the
    # low quarter clears SUNKEN_M, the low tenth does not. That is a slope or a quay, open to the low side (Hyde Park osm-372965965).
    ring = square(20, 20, 16)
    gap = box(14, 6, 26, 12)
    open_pit = _local(lambda p: np.where(shapely.contains_xy(Polygon(ring), p[:, 0], p[:, 1]) | shapely.contains_xy(gap, p[:, 0], p[:, 1]),
                                         4.0, 9.0))
    assert build(osm(area(3, ring, highway="pedestrian", area="yes")), open_pit, dtm(9), [], [])["sunken"] == []
    assert len(build(osm(area(3, ring, highway="pedestrian", area="yes")), dtm_pit(9, 4, ring), dtm(9), [], [])["sunken"]) == 1


def test_a_level_1_walkway_is_a_deck_candidate():
    # The South Bank's raised walks are mapped level=1 with no bridge or layer tag (osm-1121726012); the audit already reads them as
    # decks. level=0;1 (a ramp between storeys) is not one.
    def decks(**tags):
        return build(osm(way(1, line_e(0, 40, n=10), highway="footway", **tags)), dtm(5), dsm_lift(5, 9, 0, 40), [], [])["decks"]
    assert [x["id"] for x in decks(level="1")] == ["osm-1"] and decks(level="0;1") == [] and decks() == []


def test_a_bridge_landing_level_on_its_banks_counts_its_span_not_its_ends():
    # Outer Zoo Bridge (osm-9709917): a 40 m path bridge at 5.2 m over a 24 m cutting (DTM 1), landing on banks at 5 m: its ends are
    # not lifted, so only 57 % of it is. The DSM runs on level onto the banks, so the fraction counts the span: a deck.
    cutting = _local(lambda p: np.where(np.abs(p[:, 0] - 20) <= 12, 1.0, 5.0))
    bridge = osm(way(1, line_e(0, 40, n=10), highway="path", bridge="yes", layer="1"))
    (deck,) = build(bridge, cutting, dtm(5.2), [], [])["decks"]
    assert all(5.0 <= h <= 5.4 for h in deck["top"])
    # A tree crown 12 m up over the middle of a low bridge on flat ground steps 7 m at its edges: not banks, so still dropped.
    assert build(bridge, dtm(5), dsm_lift(5, 12, 8, 32), [], [])["decks"] == []


def test_a_flight_mapped_downhill_keeps_its_heights_along_its_points():
    # Mapped from the top (n 10) through n 2 to the foot (n 0) on ground rising 0.1 m a metre: turned uphill, its middle point
    # stands at 5.2 m, 2 m along from the foot.
    (s,) = build(osm(way(5, [(0, 10), (0, 2), (0, 0)], highway="steps")), _local(lambda p: 5 + 0.1 * p[:, 1]), dtm(5), [], [])["stairs"]
    assert [h for _, _, h in s["line"]] == pytest.approx([5.0, 5.2, 6.0])



def test_a_canopy_edge_tapering_onto_the_ends_is_not_a_bank():
    # A low path bridge on flat ground (DTM 5) under a crown: 7.6 m over 8 m of it (5 samples lifted), tapering to 7.0 one sample
    # either side, then the ground's 5.0. The taper's first step is under JUMP_M, the rest of the end run falls 2.6 m: not a bank.
    bridge = osm(way(1, line_e(0, 40, n=10), highway="path", bridge="yes"))
    taper = _local(lambda p: np.select([np.abs(p[:, 0] - 20) <= 4.5, np.abs(p[:, 0] - 20) <= 6.5], [7.6, 7.0], 5.0))
    assert build(bridge, dtm(5), taper, [], [])["decks"] == []
    # One lifted sample (7.6) on a DSM level within a metre of it everywhere else (7.0): too few to count a span.
    one = _local(lambda p: np.where(np.abs(p[:, 0] - 20) <= 0.5, 7.6, 7.0))
    assert build(bridge, dtm(5), one, [], [])["decks"] == []


def test_a_sagging_sidewalk_beside_a_ridden_bridge_is_still_the_bridges():
    # Waterloo Bridge's west sidewalk (osm-1234377484): at the road's 11 m on 43 % of it, its DSM sagging to 8 m where the line strays
    # off the deck's edge. Its median top misses the road by 2.5 m; its upper tenth meets it, so it is the bridge's.
    walk = osm(way(1, line_e(0, 40, n=17), highway="footway", bridge="yes"))
    sag = _local(lambda p: np.where(p[:, 0] < 17, 11.0, 8.0))
    road = [[(-10, 10, 11), (50, 10, 11)]]
    assert build(walk, dtm(2), sag, road, [], widths=[6])["decks"] == []
    # ...and the reach is the road's half width plus BRIDGE_SIDE_M: 7 m off a 6 m road is the bridge's, 12 m off it is a deck.
    level = dsm_lift(2, 11, 0, 40)
    assert build(walk, dtm(2), level, road, [], widths=[6])["decks"] == []
    far = osm(way(1, line_e(0, 40, n=22), highway="footway", bridge="yes"))
    assert len(build(far, dtm(2), level, road, [], widths=[6])["decks"]) == 1
    assert build(far, dtm(2), level, road, [], widths=[16])["decks"] == []
    # A bridge's approach (Kew Bridge's, osm-683464822): the road climbs from 8 to 16 m and its sidewalk with it, so the sidewalk is
    # the bridge's though its top spans 8 m (its upper tenth stands 3 m over the road's median, level with the road beside it).
    ramp = _local(lambda p: 8 + np.clip(p[:, 0], 0, 40) / 5)
    climbing = [[(x, 10, 8 + x / 5) for x in range(-10, 51, 2)]]
    assert build(walk, dtm(2), ramp, climbing, [], widths=[6])["decks"] == []


def test_a_flight_down_and_up_again_is_two_flights_from_its_low_point():
    # Victoria Subway's steps (osm-68238994): 34 m from DTM 12.2 down to 7.5 and back up to 12.3. Each half rises from the low point.
    v = _local(lambda p: 7.5 + np.abs(p[:, 1] - 17) * 4.7 / 17)
    d = build(osm(way(5, [(0, 0), (0, 34)], highway="steps")), v, v, [], [])
    a, b = sorted(d["stairs"], key=lambda s: s["id"])
    assert (a["id"], b["id"]) == ("osm-5.1", "osm-5.2")
    for s in (a, b):
        assert s["line"][0][2] == pytest.approx(7.5, abs=.3) and s["line"][-1][2] == pytest.approx(12.2, abs=.1)
        assert abs(s["line"][0][1] - (N0 + 17)) < 1.1
    # Under a cover (DSM 12.5 over the low point: the ground under a deck the flight crosses), the dip is not a subway's: the level
    # ends make it no flight at all.
    assert build(osm(way(5, [(0, 0), (0, 34)], highway="steps")), v, dtm(12.5), [], [])["stairs"] == []


def test_a_bridge_footway_beside_a_ridden_bridge_takes_the_roads_heights():
    # Waterloo Bridge's west sidewalk (osm-1234377484): a bridge=yes footway 15 m off the 5 m bridge road's centreline (outside
    # the side reach), its DSM sagging to 8 m where its line strays off the deck's edge over the river. It takes the road's
    # heights (11 m rising to 13 m), sampled at its nearest points on the road. The bridge's OSM carriageway lies 4 m off the
    # graph's centreline (one of a dual carriageway's two ways), within the road's half width plus OWN_DECK_M.
    road = [[(-10, 10, 11.0), (50, 10, 13.0)]]
    carriageway = way(9, [(-10, 14), (50, 14)], highway="primary", bridge="yes")
    walk = way(1, line_e(0, 40, n=-5), highway="footway", bridge="yes")
    sag = _local(lambda p: np.where((p[:, 0] > 16) & (p[:, 0] < 30), 8.0, 11.0 + p[:, 0] / 30))
    (deck,) = build(osm(walk, carriageway), dtm(2), sag, road, [], widths=[5])["decks"]
    e = np.array([q[0] for q in deck["line"]]) - E0
    assert deck["top"] == pytest.approx(11.0 + (e + 10) / 30, abs=.01)


def test_a_footbridge_across_or_beside_an_unbridged_road_keeps_its_dsm_top():
    road = [[(-10, 10, 11.0), (50, 10, 13.0)]]
    carriageway = way(9, [(-10, 10), (50, 10)], highway="primary", bridge="yes")
    level = dsm_lift(2, 9.0, -20, 60)
    # at 45 degrees to the bridge road, ending 13 m short of it: not its sidewalk
    skew = way(1, [(0, -30), (20, -10)], highway="footway", bridge="yes")
    (deck,) = build(osm(skew, carriageway), dtm(2), level, road, [], widths=[5])["decks"]
    assert set(deck["top"]) == {9.0}
    # parallel, but beside a road that is on no bridge (no bridge road way along the centreline)
    walk = way(1, line_e(0, 40, n=-5), highway="footway", bridge="yes")
    (deck,) = build(osm(walk, way(9, [(-10, 10), (50, 10)], highway="primary")), dtm(2), level, road, [], widths=[5])["decks"]
    assert set(deck["top"]) == {9.0}


def test_a_deck_whose_slab_reaches_a_ridden_carriageway_needs_clearance_there(capsys):
    # The Albert Bridge sidewalk (osm-536751573): a bridge footway 7 m off a 16 m bridge road's centreline (its 3 m slab reaches
    # 1.5 m into the carriageway), its DSM 3 m over the road. R30 sets it at the road's 9 m, so its slab stands in the road: it
    # is dropped, though no sample lies within LANE_M of the centreline.
    road = [[(-10, 10, 9.0), (50, 10, 9.0)]]
    carriageway = way(9, [(-10, 10), (50, 10)], highway="primary", bridge="yes")
    walk = way(1, line_e(0, 40, n=3), highway="footway", bridge="yes", width="3")
    assert build(osm(walk, carriageway), dtm(2), dtm(12), road, [], widths=[16])["decks"] == []
    assert "dropped deck osm-1: clearance -0.6 m" in capsys.readouterr().out
    # 3 m further out (10 m off) its slab clears the carriageway: kept, at the road's height
    clear = way(1, line_e(0, 40, n=0), highway="footway", bridge="yes", width="3")
    (deck,) = build(osm(clear, carriageway), dtm(2), dtm(12), road, [], widths=[16])["decks"]
    assert set(deck["top"]) == {9.0}


def test_a_footway_crossing_a_ridden_bridge_keeps_its_dsm_top():
    # Within 20 m of the bridge road all along, its ends' projections 10 m apart, but 63 degrees off its bearing: the bearing guard
    # alone keeps R30 off it.
    road = [[(-10, 10, 11.0), (50, 10, 11.0)]]
    carriageway = way(9, [(-10, 10), (50, 10)], highway="primary", bridge="yes")
    cross = way(1, [(10, 0), (20, 20)], highway="footway", bridge="yes")
    (deck,) = build(osm(cross, carriageway), dtm(8), dtm(20), road, [], widths=[5])["decks"]
    assert set(deck["top"]) == {20.0}


def test_decks_shorter_than_2_m_are_dropped(capsys):
    stub = osm(way(1, line_e(0, 1.5, n=10), highway="footway", bridge="yes"), way(2, line_e(0, 3, n=30), highway="footway", bridge="yes"))
    assert [x["id"] for x in build(stub, dtm(5), dtm(9), [], [])["decks"]] == ["osm-2"]
    assert "skipped 1 deck candidates shorter than 2.0 m" in capsys.readouterr().out


def test_a_layer_minus_1_square_open_on_one_side_is_not_sunken():
    # Heron Square (osm-1102180532) qualified on layer=-1 alone. Its low tenth must clear OPEN_M too: the 12 m gap at the floor's
    # level of test_a_square_open_on_one_side_to_low_ground_is_not_sunken drops it, tagged or not.
    ring = square(20, 20, 16)
    gap = box(14, 6, 26, 12)
    open_pit = _local(lambda p: np.where(shapely.contains_xy(Polygon(ring), p[:, 0], p[:, 1]) | shapely.contains_xy(gap, p[:, 0], p[:, 1]),
                                         4.0, 9.0))
    assert build(osm(area(3, ring, highway="pedestrian", area="yes", layer="-1")), open_pit, dtm(9), [], [])["sunken"] == []


def test_a_square_with_one_edge_open_at_its_floor_is_not_sunken(capsys):
    # The Tate Modern ramp (osm-542253510): a 30 m square whose south edge has 13 m open to ground at the floor's level (the
    # ramp's foot). That is 8 % of the 3-6 m ring, under its low tenth, so only the edge rule sees it. A 6 m opening is kept.
    ring = square(30, 30, 30)
    def pit(gap):
        return _local(lambda p: np.where(shapely.contains_xy(Polygon(ring), p[:, 0], p[:, 1]) | shapely.contains_xy(gap, p[:, 0], p[:, 1]),
                                         4.0, 9.0))
    sq = osm(area(3, ring, highway="pedestrian", area="yes"))
    assert build(sq, pit(box(24, 6, 37, 15)), dtm(9), [], [])["sunken"] == []
    assert "dropped sunken osm-3:" in capsys.readouterr().out
    assert len(build(sq, pit(box(27, 6, 33, 15)), dtm(9), [], [])["sunken"]) == 1


def test_a_motorway_viaduct_nobody_rides_is_a_road_deck():
    d = build(osm(way(1, line_e(0, 120, n=10), highway="motorway", bridge="viaduct", layer="1", lanes="3", oneway="yes")),
              dtm(5), dsm_lift(5, 13, e0=0, e1=120), [], [])
    deck = d["decks"][0]
    assert deck["kind"] == "road" and deck["lanes"] == 3 and deck["parapet"] == "concrete"
    assert deck["width"] == pytest.approx(3 * levels.ROAD_LANE_M + 2 * levels.ROAD_EDGE_M)


def test_a_road_bridge_over_water_is_left_to_the_bridge_models():
    river = _shift(box(40, -50, 80, 50))
    d = levels.build(osm(way(1, line_e(0, 120, n=10), highway="primary", bridge="yes")), dtm(5), dsm_lift(5, 13, e0=0, e1=120), [], [],
                     water=[river])
    assert d["decks"] == []


def test_a_flyover_over_a_ridden_road_needs_clearance_under_its_deeper_slab(capsys):
    road = [[(60, -50), (60, 50)]]
    # 4 m over the road: a footbridge's 0.6 m slab would clear 3 m, a road deck's 1.5 m does not
    low = build(osm(way(1, line_e(0, 120, n=10), highway="trunk", bridge="yes")), dtm(5), dsm_lift(5, 9, e0=0, e1=120), road, [])
    high = build(osm(way(1, line_e(0, 120, n=10), highway="trunk", bridge="yes")), dtm(5), dsm_lift(5, 12, e0=0, e1=120), road, [])
    assert low["decks"] == [] and "dropped deck osm-1" in capsys.readouterr().out
    assert high["decks"][0]["kind"] == "road"


def test_a_ridden_road_bridge_is_the_networks_own():
    d = build(osm(way(1, line_e(0, 120, n=10), highway="primary", bridge="yes")), dtm(5), dsm_lift(5, 13, e0=0, e1=120),
              [[(0, 10), (120, 10)]], [])
    assert d["decks"] == []


def test_a_bridge_model_draws_its_footways():
    """1.6.2 bridges: London Bridge's model draws its east footway, so levels leaves the OSM footway decks on it out."""
    import math
    from worldbuild.bridges import SPANS
    e, n, bearing, _ = SPANS["london-bridge"]
    b = math.radians(bearing)
    at = lambda side, along: (e + side * math.cos(b) + along * math.sin(b), n - side * math.sin(b) + along * math.cos(b))
    assert levels._on_model([at(18, 0), at(-10, 150)]).all()
    assert not levels._on_model([at(25, 0), at(18, 230), at(0, -215)]).any()
    # 1.6.4 bridges-ridden: Waterloo Bridge's west footway and cycle track, on a deck skewed off its SPANS axis
    e, n, bearing, _ = SPANS["waterloo-bridge"]
    b = math.radians(bearing)
    assert levels._on_model([at(-8, -300), at(-19, 250)]).all()
    assert not levels._on_model([at(-30, 0), at(20, 150), at(0, 330)]).any()
    assert levels._on_model([(531660, 180700), (519010, 177845)]).all()   # east footways at Blackfriars and Kew
    assert not levels._on_model([(531669, 180700), (519020, 177845)]).any()
