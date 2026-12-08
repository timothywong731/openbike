import math

import numpy as np
import pytest
from shapely.geometry import LineString, MultiLineString, Point, box
from shapely.ops import unary_union

from worldbuild import chunks, lidar

X0, Y0 = 528000.0, 183000.0


def test_chunk_tiles_cover_the_corridor_and_nothing_else():
    roads = MultiLineString([[(X0 + 10, Y0 + 10), (X0 + 1700, Y0 + 30)], [(X0 + 1700, Y0 + 30), (X0 + 1750, Y0 - 1400)]])
    corridor = roads.buffer(200)
    ids = chunks.tiles(corridor)
    boxes = [box(*chunks.bounds(cid)) for cid in ids]
    assert unary_union(boxes).contains(corridor)
    assert all(b.intersects(corridor) for b in boxes)
    assert len(set(ids)) == len(ids) and all(b.area == lidar.TILE_M ** 2 for b in boxes)
    cid = ids[0]
    e0, n0, e1, n1 = chunks.bounds(cid)
    assert cid == f"{int(e0 // 500)}_{int(n0 // 500)}" and e1 - e0 == 500 == n1 - n0


def side(i, pts, name="", hw="residential"):
    return ({"highway": hw, "name": name}, [(X0 + x, Y0 + y) for x, y in pts], i)


def test_barriers_sit_on_side_streets_12m_in_from_the_network():
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    lines = [side(1, [(100, 0), (100, -100)], "Tee Mews"),               # T junction
             side(2, [(300, -100), (300, 100)], "Cross Street"),          # crosses the network: one barrier each side
             side(3, [(50, 4), (350, 4)], "Parallel Path"),               # runs alongside: never a junction
             side(4, [(100, 200), (300, 200)], "Far Street"),             # never meets the network
             side(5, [(390, 0), (395, -6)], "Stub")]                      # too short to set a barrier back 12 m
    z = lambda xy: np.full(len(xy), 20.0)
    bs = chunks.barriers(lines, net, net.buffer(3.5 + chunks.CLEAR_M), z)
    got = sorted((round(b["e"] - X0), round(b["n"] - Y0), b["road"]) for b in bs)
    assert got == [(100, -12, "Tee Mews"), (300, -12, "Cross Street"), (300, 12, "Cross Street")]
    for b in bs:
        assert net.distance(Point(b["e"], b["n"])) == pytest.approx(12, abs=0.5)
        assert b["z"] == 20.0 and b["width_m"] == 6.0 and b["gate"] is False
    tee = next(b for b in bs if b["road"] == "Tee Mews")
    assert tee["heading_rad"] == pytest.approx(math.pi, abs=1e-6)   # bearing along the side street, away from the junction (south)


def across(b):
    """The barrier as a segment across its side street."""
    dx, dy = math.cos(b["heading_rad"]) * b["width_m"] / 2, -math.sin(b["heading_rad"]) * b["width_m"] / 2   # perpendicular to the bearing
    return LineString([(b["e"] - dx, b["n"] - dy), (b["e"] + dx, b["n"] + dy)])


def test_barrier_walks_further_in_until_it_clears_the_road():
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    clear = net.buffer(3.5 + chunks.CLEAR_M)
    a = math.radians(30)   # a side street leaving at a shallow angle: 12 m in, its far kerb still reaches the road
    bs = chunks.barriers([side(1, [(100, 0), (100 + 100 * math.cos(a), -100 * math.sin(a))], "Slant Road")], net, clear, lambda xy: np.zeros(len(xy)))
    assert len(bs) == 1
    s = math.hypot(bs[0]["e"] - X0 - 100, bs[0]["n"] - Y0)
    assert 12 < s <= 20 and not across(bs[0]).intersects(clear)


def test_grade_separated_side_streets_get_no_barriers():
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    lines = [({"highway": "residential", "name": "Under", "tunnel": "yes"}, [(X0 + 100, Y0 - 100), (X0 + 100, Y0 + 100)], 1),
             ({"highway": "residential", "name": "Over", "bridge": "yes", "layer": "1"}, [(X0 + 200, Y0 - 100), (X0 + 200, Y0 + 100)], 2),
             ({"highway": "residential", "name": "Raised", "layer": "1"}, [(X0 + 250, Y0 - 100), (X0 + 250, Y0)], 3),
             ({"highway": "residential", "name": "Level", "layer": "0"}, [(X0 + 300, Y0 - 100), (X0 + 300, Y0)], 4),
             ({"highway": "pedestrian", "area": "yes"}, [(X0 + 340, Y0 - 3), (X0 + 380, Y0 - 3), (X0 + 380, Y0 - 90), (X0 + 340, Y0 - 90),
                                                         (X0 + 340, Y0 - 3)], 5)]   # a highway area's outline: ground, no street to close
    bs = chunks.barriers(lines, net, net.buffer(4.5), lambda xy: np.zeros(len(xy)))
    assert [b["road"] for b in bs] == ["Level"]


def test_a_split_beside_the_network_gets_no_barrier():
    """A path that leaves the ridden track and rejoins it, never more than JOIN_M off (Constitution Hill's east end, OSM 451984382):
    both ends meet the network, yet it never leads away, so no facing rows; a side street off the same track keeps its row."""
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    lines = [side(1, [(100, 1), (106, 7), (124, 7), (130, 1)], hw="cycleway"), side(2, [(200, 0), (200, -100)], "Tee Mews")]
    bs = chunks.barriers(lines, net, net.buffer(3.5 + chunks.CLEAR_M), lambda xy: np.zeros(len(xy)))
    assert [b["road"] for b in bs] == ["Tee Mews"]


def test_a_short_dead_end_gets_no_barrier_but_a_stub_that_runs_on_does():
    """A service way that ends at a gate 37 m in (Canada Gate, OSM 570086237): the gate closes it, so no row. The same length running
    on into another carriageway is a street's first piece and keeps its row; a long cul-de-sac keeps its row too."""
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    z = lambda xy: np.zeros(len(xy))
    lines = [side(1, [(100, 0), (100, -37)], hw="service"),
             side(2, [(200, 0), (200, -37)], "Runs On"), side(3, [(200, -37), (200, -200)], "Runs On"),
             side(4, [(300, 0), (300, -100)], "Long Close")]
    bs = chunks.barriers(lines, net, net.buffer(3.5 + chunks.CLEAR_M), z)
    assert sorted(b["road"] for b in bs) == ["Long Close", "Runs On"]
    on = [side(5, [(100, -37), (130, -37)], hw="service")]   # a carriageway the barrier list does not hold still makes it run on
    assert len(chunks.barriers(lines[:1], net, net.buffer(3.5 + chunks.CLEAR_M), z, every=lines[:1] + on)) == 1


def test_a_side_street_keeps_its_short_last_piece_over_a_chunk_seam(monkeypatch):
    """Spring Gardens runs its last 1.75 m over the chunk seam into its junction: that piece is drawn too, else the ribbon ends
    square at the seam short of the junction, a raised slab by the road; a sliver under 0.5 m is not."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 9.0))
    lines = [side(1, [(-60, 0), (1.75, 0)], "Seam Street"), side(2, [(-60, 10), (0.3, 10)], "Sliver Street")]
    east = chunks.side_streets(lines, lambda t, i: False, box(X0, Y0 - 50, X0 + 500, Y0 + 50), "dtm")
    assert [(r["name"], round(r["points"][-1][0] - r["points"][0][0], 2)) for r in east] == [("Seam Street", 1.75)]


def test_a_tunnel_is_not_drawn_but_a_building_passage_and_an_open_cutting_are(monkeypatch):
    """The Piccadilly Underpass (tunnel=yes, layer=-2) runs under Hyde Park Corner's island: drawn on the DTM it was a phantom street
    with lane dashes over the grass. A building passage and an open cutting (layer=-1 alone) lie open to the sky: drawn."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 9.0))
    lines = [({"highway": "primary", "name": "Piccadilly Underpass", "tunnel": "yes", "layer": "-2"}, [(X0, Y0), (X0 + 100, Y0)], 1),
             ({"highway": "primary", "name": "", "layer": "-1"}, [(X0, Y0 + 20), (X0 + 100, Y0 + 20)], 2),
             ({"highway": "service", "name": "", "tunnel": "building_passage"}, [(X0, Y0 + 40), (X0 + 100, Y0 + 40)], 3)]
    got = chunks.side_streets(lines, lambda t, i: False, box(X0 - 10, Y0 - 10, X0 + 200, Y0 + 100), "dtm")
    assert sorted(r["id"] for r in got) == ["osm-2", "osm-3"]


def test_a_side_street_never_stands_above_the_network_inside_its_carriageway(monkeypatch):
    """Spring Gardens' mouth at Admiralty Arch: the DTM put its last points 10 cm over The Mall's smoothed height, so its 6 m end
    lay over the ridden ribbon as a raised slab. Where a side street (drawn flat across) reaches into a network carriageway, at its
    centreline or either edge, it takes the road's height there when lower."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 10.5))
    road = [(X0, Y0, 10.0), (X0 + 200, Y0, 10.4)]                                                # 9 m wide, rising east
    lines = [side(1, [(100, -40), (100, 0)], "Mouth Street"), side(2, [(150, 40), (150, 0)], "Low Street"),
             side(3, [(20, 7), (60, 7)], "Kerb Street")]                                          # 6 m wide: its edge 1.5 m in
    under = [(road, 9.0)]
    got = {r["name"]: r["points"] for r in chunks.side_streets(lines, lambda t, i: False, box(X0 - 10, Y0 - 50, X0 + 210, Y0 + 50), "dtm", under)}
    for q in got["Mouth Street"]:
        if abs(q[1] - Y0) < 4.5:
            assert q[2] == pytest.approx(10.0 + .002 * 97, abs=1e-3), q                           # the road under its lower edge
    assert [q[2] for q in got["Kerb Street"]] == pytest.approx([10.0 + .002 * (q[0] - X0) for q in got["Kerb Street"]], abs=1e-3)


def test_a_side_street_meets_the_network_at_its_height(monkeypatch):
    """By Serpentine Road West Carriage Drive's profile bridges the Serpentine Bridge's pit 1.5 m over the dip, and the streets
    meeting it stood on the dip with a grass bank up to the road. A street eases to the height of the road it meets, from the
    road's burn reach (half width + 2 m, plus its own half width) out over MEET_M along it, then keeps its own profile; one on a
    bridge does not (a tunnel is not drawn at all)."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 9.0))
    under = [([(X0, Y0, 10.5), (X0 + 200, Y0, 10.5)], 9.0)]                                       # the road 1.5 m over the dip
    lines = [side(1, [(100, 60), (100, 0)], "Low Street"),
             ({"highway": "residential", "name": "Over Street", "bridge": "yes", "layer": "1"}, [(X0 + 150, Y0 + 60), (X0 + 150, Y0 - 60)], 2),
             ({"highway": "residential", "name": "Under Street", "tunnel": "yes"}, [(X0 + 170, Y0 + 60), (X0 + 170, Y0 - 60)], 3)]
    got = {r["name"]: r["points"] for r in chunks.side_streets(lines, lambda t, i: False, box(X0 - 10, Y0 - 70, X0 + 210, Y0 + 70), "dtm", under)}
    h = {round(q[1] - Y0): q[2] for q in got["Low Street"]}
    reach = 4.5 + 2.0 + 3.0
    assert all(z == pytest.approx(10.5) for y, z in h.items() if y <= reach)                      # on the road's ground: its height
    assert all(z == pytest.approx(9.0) for y, z in h.items() if y >= reach + chunks.MEET_M)       # past MEET_M: its own
    eased = [h[y] for y in sorted(h)]
    assert all(a >= b for a, b in zip(eased, eased[1:]))                                          # a ramp, not a step
    assert all(q[2] == 9.0 for q in got["Over Street"]) and "Under Street" not in got


def test_a_street_that_carries_on_as_another_way_meets_the_network_without_a_step(monkeypatch):
    """Serpentine Road's 12 m stub up to West Carriage Drive (OSM 441541736) eased to the road's fill, but the way it carries on
    as (its own id) kept the dip's height: a 1.1 m step where they join, on a grey skirt. The ease is by distance from where any
    street meets the road, so two ways meeting at a node agree there; one 30 m off keeps its own profile."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 9.0))
    under = [([(X0, Y0, 10.5), (X0 + 200, Y0, 10.5)], 9.0)]
    lines = [side(1, [(100, 12), (100, 0)], "Stub"), side(2, [(100, 12), (100, 40), (60, 40)], "Carry On"),
             side(3, [(140, 40), (180, 40)], "Far Lane")]
    got = {r["name"]: r["points"] for r in chunks.side_streets(lines, lambda t, i: False, box(X0 - 10, Y0 - 70, X0 + 210, Y0 + 70), "dtm", under)}
    end = lambda name, xy: next(q[2] for q in got[name] if (round(q[0] - X0), round(q[1] - Y0)) == xy)
    assert end("Stub", (100, 12)) == pytest.approx(end("Carry On", (100, 12))) and end("Carry On", (100, 12)) > 9.5
    assert all(q[2] == 9.0 for q in got["Far Lane"])


def test_the_terrain_beds_a_side_street_but_not_the_networks_ground():
    """The ground under a drawn side street is its ribbon's: never through it (a crest under its 15 m smoothed profile), never
    below it (Serpentine Road met up to the network's fill bank at rhp 7779 stood on a grey skirt). Where two reach a cell the
    lowest wins, so neither is poked through and two chunks sharing the cell agree whatever the order."""
    info = {"e0": 0.0, "n0": 0.0, "cell_m": 2.0, "rows": 21, "cols": 21}
    g = np.full((21, 21), 10.0)
    drawn = [{"id": "osm-1", "width_m": 6.0, "points": [[0.0, 20.0, 9.6], [40.0, 20.0, 9.6]]},
             {"id": "osm-2", "width_m": 6.0, "points": [[20.0, 0.0, 9.0], [20.0, 40.0, 9.0]]},
             {"id": "osm-3", "width_m": 4.0, "points": [[0.0, 6.0, 10.8], [40.0, 6.0, 10.8]]},
             {"id": "osm-4", "width_m": 4.0, "points": [[0.0, 0.0, 10.4], [40.0, 0.0, 10.4]]}]
    lines = [({"highway": "residential"}, [], 1), ({"highway": "residential", "bridge": "yes"}, [], 2),
             ({"highway": "service"}, [], 3), ({"highway": "service"}, [], 4)]
    want = g.copy()
    for order in (drawn, drawn[::-1]):
        g = want.copy()
        chunks.bed(g, info, order, lines, keep=box(0, 30, 40, 40))
        assert g[10, 2] == 9.6 and g[10, 0] == 9.6 and g[8, 2] == 9.6                             # under it and its 2 m reach
        assert g[6, 6] == 10.0 and g[15, 2] == 10.0                                                # past it, and in keep
        assert g[10, 10] == 9.6                                                                    # the bridge's: not its
        assert g[4, 8] == 10.8                                                                     # raised to a ribbon above it
        assert g[2, 8] == 10.4 and g[1, 8] == 10.4 and g[0, 8] == 10.4                             # two reach: the lower
    g = want.copy()
    chunks.bed(g, info, drawn, lines, keep=box(0, 30, 40, 40), hold=box(0, 0, 40, 12))
    assert g[4, 8] == 10.0 and g[2, 8] == 10.0 and g[10, 2] == 9.6                                # a pad's ground: lowered, never raised


def test_the_bed_never_raises_the_ground_against_a_wall():
    """A building's base is the lowest ground under it, so a bed raised against its wall stood as a pale bank up it (behind
    Cumberland Terrace, +2.15 m 0.9 m off a wall beside a service way). Within OTHERS_M of a building the bed only lowers."""
    info = {"e0": 0.0, "n0": 0.0, "cell_m": 2.0, "rows": 21, "cols": 21}
    drawn = [{"id": "osm-1", "width_m": 6.0, "points": [[0.0, 20.0, 12.0], [40.0, 20.0, 12.0]]}]
    lines = [({"highway": "service"}, [], 1)]
    wall = box(0, 24.5, 40, 40)                         # 1.5 m off the kerb (n 23), on ground 2 m below the ribbon
    g = np.full((21, 21), 10.0)
    chunks.bed(g, info, drawn, lines, keep=box(0, 0, 0, 0), walls=wall)
    assert g[12, 5] == 10.0                             # 0.5 m off the wall: not raised
    assert g[11, 5] == 12.0 and g[10, 5] == 12.0 and g[9, 5] == 12.0    # 2.5 m off and under the ribbon: its height
    g = np.full((21, 21), 13.0)
    chunks.bed(g, info, drawn, lines, keep=box(0, 0, 0, 0), walls=wall)
    assert g[12, 5] == 12.0                             # but lowered, so it never stands through the ribbon


def test_the_bed_raises_the_ground_only_under_the_ribbon():
    """Past a side street's kerb the bed only lowers: ground falling away beside it stays down. Raised to the ribbon out to the burn's
    2 m reach, it stood as a ridge up the foot of Trafalgar Square's west wall beside the 9 m street osm-4082588 (0.18)."""
    info = {"e0": 0.0, "n0": 0.0, "cell_m": 2.0, "rows": 21, "cols": 21}
    drawn = [{"id": "osm-1", "width_m": 6.0, "points": [[0.0, 20.0, 12.0], [40.0, 20.0, 12.0]]}]   # kerbs at n 17 and 23
    lines = [({"highway": "primary"}, [], 1)]
    g = np.full((21, 21), 10.0)
    chunks.bed(g, info, drawn, lines, keep=box(0, 0, 0, 0))
    assert g[10, 5] == 12.0 and g[11, 5] == 12.0 and g[9, 5] == 12.0    # under it: its height
    assert g[12, 5] == 10.0 and g[8, 5] == 10.0                         # 1 m past its kerbs, in its reach: not raised
    g = np.full((21, 21), 13.0)
    chunks.bed(g, info, drawn, lines, keep=box(0, 0, 0, 0))
    assert g[12, 5] == 12.0 and g[13, 5] == 13.0                        # lowered to it out to its 2 m reach (n 25), never through it


def edge(eid, xy, closed=False, cars=True, width=7.0):
    pts = [{"e": X0 + x, "n": Y0 + y, "h": 10.0} for x, y in xy]
    return {"id": eid, "from": "a", "to": "a" if closed else "b", "points": pts, "cars": cars, "_road": eid, "widthM": width}


def lane_length(onc, eid):
    return sum(LineString([q[:2] for q in pts]).length for e, pts in onc if e == eid)


def test_edge_lanes_cover_closed_curvy_and_skip_car_free_edges():
    t = np.linspace(0, 2 * np.pi, 943)                               # r = 300 m circle, 2 m steps, clockwise, first == last
    ring = [(300 * math.sin(a), 300 * math.cos(a)) for a in t]
    s_curve = [(x, 60 * math.sin(x / 40)) for x in np.arange(0, 600, 2.0)]
    edges = [edge("ring", ring, closed=True), edge("wiggle", s_curve), edge("track", [(0, -500), (400, -500)], cars=False)]
    for e in edges:
        e["lengthM"] = LineString([(q["e"], q["n"]) for q in e["points"]]).length
    pav, onc, bays = chunks.edge_life({"elements": []}, edges, {e["id"]: set() for e in edges})
    for e in edges[:2]:
        assert lane_length(onc, e["id"]) == pytest.approx(e["lengthM"], rel=0.02), e["id"]
    assert lane_length(onc, "track") == 0 and not [b for eid, b in bays if eid == "track"]
    assert {(eid, side) for eid, side, _ in pav} >= {("track", "left"), ("track", "right")}   # walkers still get pavements


def test_runs_split_a_polyline_by_chunk_with_one_point_of_overlap():
    pts = [[X0 + 490 + i, Y0 + 100, 1.0] for i in range(21)]          # 490..510 crosses the chunk edge at 500
    a = chunks.runs(pts, (X0, Y0, X0 + 500, Y0 + 500))
    b = chunks.runs(pts, (X0 + 500, Y0, X0 + 1000, Y0 + 500))
    assert len(a) == len(b) == 1
    assert a[0][0][0] == X0 + 490 and a[0][-1][0] == X0 + 500       # one point past the edge, so pieces meet
    assert b[0][0][0] == X0 + 499 and b[0][-1][0] == X0 + 510
    assert chunks.runs(pts, (X0 + 2000, Y0, X0 + 2500, Y0 + 500)) == []


def test_far_ground_stays_under_every_chunk_and_carries_on_past_them(tmp_path):
    ids = ["1000_400", "1001_400"]   # two chunks side by side: a slope, a pit and a ridge
    n = chunks.SIZE // 2 + 1
    for cid in ids:
        e0, n0, _, _ = chunks.bounds(cid)
        ee, nn = np.meshgrid(e0 + np.arange(n) * 2.0, n0 + np.arange(n) * 2.0)
        g = 20 + 0.02 * (ee - 500000) + 3 * np.sin(nn / 37.0) - 8 * (np.hypot(ee - 500700, nn - 200210) < 10)
        (tmp_path / cid).mkdir()
        (tmp_path / cid / "terrain.r32").write_bytes(g.astype("<f4").tobytes())
    info = chunks.far(tmp_path, ids, {"elements": []})
    h = np.fromfile(tmp_path / "far.r32", dtype="<f4").reshape(info["rows"], info["cols"])
    lc = np.fromfile(tmp_path / "far.u8", dtype=np.uint8)
    assert info["cols"] == info["rows"] and lc.size == h.size and info["landcover"] == "far.u8" and not np.isnan(h).any()
    assert info["e0"] <= 500000 - chunks.FAR_REACH_M and info["n0"] <= 200000 - chunks.FAR_REACH_M
    assert info["e0"] + (info["cols"] - 1) * chunks.FAR_M >= 501000 + chunks.FAR_REACH_M
    # every chunk node lies in a far quad whose four corners are all FAR_BELOW_M or more under it: so is any triangle of it
    for cid in ids:
        e0, n0, _, _ = chunks.bounds(cid)
        g = np.fromfile(tmp_path / cid / "terrain.r32", dtype="<f4").reshape(n, n)
        for r in range(n):
            for c in range(n):
                fc, fr = (e0 + 2 * c - info["e0"]) / chunks.FAR_M, (n0 + 2 * r - info["n0"]) / chunks.FAR_M
                corners = h[int(fr):int(math.ceil(fr)) + 1, int(fc):int(math.ceil(fc)) + 1]
                assert corners.max() <= g[r, c] - chunks.FAR_BELOW_M + 1e-4, (cid, r, c)
    # past the chunks it carries on FAR_DROP_M under the known heights, however far out (no drop that adds up a step at a time)
    inside = np.zeros(h.shape, bool)
    inside[round((200000 - info["n0"]) / chunks.FAR_M):round((200500 - info["n0"]) / chunks.FAR_M) + 1,
           round((500000 - info["e0"]) / chunks.FAR_M):round((501000 - info["e0"]) / chunks.FAR_M) + 1] = True
    known = h[inside]
    assert h[~inside].min() >= known.min() - chunks.FAR_DROP_M - 1e-4 and h[~inside].max() <= known.max() - chunks.FAR_DROP_M + 1e-4


def test_pavements_run_two_metres_beyond_each_edges_kerb():
    # M1's 5.5 m on a 7 m road; a 10 m road's are wider out, a 4 m track's nearer in: never inside the road's walker margin
    edges = [edge("drive", [(x, 0) for x in range(0, 300, 2)]), edge("street", [(x, 100) for x in range(0, 300, 2)], width=10.0),
             edge("track", [(x, 200) for x in range(0, 300, 2)], cars=False, width=4.0)]
    pav, _, _ = chunks.edge_life({"elements": []}, edges, {e["id"]: set() for e in edges})
    for e in edges:
        line = LineString([(q["e"], q["n"]) for q in e["points"]])
        for side in ("left", "right"):
            d = [line.distance(Point(q[:2])) for eid, s, pts in pav if eid == e["id"] and s == side for q in pts]
            assert d and min(d) == pytest.approx(e["widthM"] / 2 + chunks.PAVEMENT_OUT_M, abs=0.01), (e["id"], side)



def test_a_highway_area_is_not_drawn_as_a_street(monkeypatch):
    """Marble Arch's island (OSM 249179470: highway=pedestrian, area=yes) was drawn as a 4 m paved ribbon round its outline, a
    raised paving slab over the carriageway beside it. A highway area is ground (landcover paves it), not a street."""
    monkeypatch.setattr(chunks.elevation, "profile", lambda dtm, pts, closed, *a: np.full(len(pts), 9.0))
    ring = [(0, 0), (30, 0), (30, 20), (0, 20), (0, 0)]
    lines = [({"highway": "pedestrian", "area": "yes"}, [(X0 + x, Y0 + y) for x, y in ring], 1), side(2, [(0, 40), (60, 40)], "Real Street")]
    got = chunks.side_streets(lines, lambda t, i: False, box(X0 - 10, Y0 - 10, X0 + 100, Y0 + 100), "dtm")
    assert [r["name"] for r in got] == ["Real Street"]
