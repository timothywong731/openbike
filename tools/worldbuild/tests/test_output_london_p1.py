"""Checks on the built london_p1 network (skipped until it is built): what Core's RoadGraph loader insists on, sane routes,
and chunks that cover the roads."""
import json
import math
import re
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from worldbuild import network
from worldbuild.geo import wgs84_to_bng

OUT = Path(__file__).resolve().parents[3] / "game" / "world_data" / "london_p1"
pytestmark = pytest.mark.skipif(not (OUT / "graph.json").exists(), reason="london_p1 not built")


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def graph():
    return load("graph.json")


@pytest.fixture(scope="module")
def routes():
    return load("routes.json")


@pytest.fixture(scope="module")
def index():
    return load("chunks/index.json")


def test_every_edge_runs_from_its_from_node_to_its_to_node(graph):
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert len(nodes) == len(graph["nodes"]) and len({e["id"] for e in graph["edges"]}) == len(graph["edges"])
    for e in graph["edges"]:
        p = e["points"]
        assert len(p) >= 2 and set(e) - {"roundaboutDir"} == {"id", "roadName", "from", "to", "points", "lengthM", "widthM", "cars"}
        for q, nid in ((p[0], e["from"]), (p[-1], e["to"])):
            assert math.hypot(q["e"] - nodes[nid]["e"], q["n"] - nodes[nid]["n"]) <= 0.5, e["id"]
            assert q["h"] == pytest.approx(nodes[nid]["h"], abs=1e-3), e["id"]


def test_no_node_joins_more_than_four_road_ends(graph):
    ends = {}
    for e in graph["edges"]:
        for k in (e["from"], e["to"]):
            ends[k] = ends.get(k, 0) + 1
    assert set(ends) == {n["id"] for n in graph["nodes"]} and max(ends.values()) <= 4


def configured():
    import tomllib
    cfg = tomllib.loads((Path(__file__).resolve().parents[1] / "areas" / "london_p1.toml").read_text(encoding="utf-8"))
    return {r["id"] for r in cfg["roads"]}


def test_edges_are_2m_dense_and_gentle(graph):
    own = configured()
    for e in graph["edges"]:
        a = np.array([(q["e"], q["n"], q["h"]) for q in e["points"]])
        step = np.hypot(*np.diff(a[:, :2], axis=0).T)
        assert step.max() <= 2.05 and e["lengthM"] == pytest.approx(step.sum(), abs=0.05), e["id"]
        if len(a) > 5:
            # under 8 % over 10 m (5 points); the rides' roads climb Richmond's real hills (rides.MAX_GRADE 12 %, plus the junction ramps)
            limit = 0.08 if e["id"].split("~")[0] in own else 0.13
            assert np.abs(a[5:, 2] - a[:-5, 2]).max() / 10 < limit, e["id"]


# W2 part B: the new rides, their length range in metres, and the owner's pins (lat, lon) each must pass within 40 m.
NEW_RIDES = {"palace-limehouse": (16000, 24000), "palace-tottenham-court-road": (5000, 9500), "chelsea-bridge-palace": (9000, 16000),
             "acton-kew-bridge": (7000, 12000), "acton-hammersmith": (11000, 18000),
             # 1.6.2
             "chelsea-bridge-westminster": (6000, 11000), "chelsea-bridge-knightsbridge": (3500, 7500), "south-bank-bank": (4000, 9000),
             "blackfriars-underpass": (7900, 8200), "blackfriars-tower-hill": (8700, 8900)}
OWNER_PINS = {
    "palace-limehouse": [(51.5020481, -0.1401028), (51.5010008, -0.1242413), (51.5094137, -0.0740904), (51.5096783, -0.0369437)],
    "palace-tottenham-court-road": [(51.5019628, -0.1400951), (51.5013187, -0.1298613), (51.5112474, -0.1284045), (51.5164681, -0.1304009)],
    "chelsea-bridge-palace": [(51.4833967, -0.1495351), (51.4795083, -0.1654168), (51.4906829, -0.1499526), (51.4950718, -0.1460787),
                              (51.4977407, -0.1441023), (51.5018725, -0.140034)],
    "acton-kew-bridge": [(51.501197, -0.2846126), (51.5084291, -0.276036), (51.4906091, -0.2844315), (51.4852191, -0.2873602)],
    "acton-hammersmith": [(51.501197, -0.2846126), (51.5084291, -0.276036), (51.4921469, -0.2785518), (51.492941, -0.2251646)],
    "chelsea-bridge-westminster": [(51.4858279, -0.149995), (51.496515, -0.125516), (51.5002434, -0.1267732), (51.4966065, -0.1436727)],
    "chelsea-bridge-knightsbridge": [(51.4830437, -0.1495443), (51.4918994, -0.1574326), (51.501695, -0.1603545)],
    "south-bank-bank": [(51.5048789, -0.1136318), (51.5071356, -0.1044241), (51.5049044, -0.0957427), (51.5063624, -0.0883707),
                        (51.5107868, -0.0867134), (51.5133626, -0.0888814)],
    "blackfriars-tower-hill": [(51.5111109, -0.0947427), (51.5106722, -0.0916627), (51.5100374, -0.0888871),
                               (51.5091637, -0.0828147), (51.5094618, -0.0804497), (51.5095023, -0.0771703),
                               (51.5102013, -0.0724358)],
    "blackfriars-underpass": [(51.51107, -0.10442), (51.51138, -0.099), (51.51165, -0.0915), (51.5061654, -0.0882957)],
}


def test_routes_are_closed_loops_of_legal_turns_with_sane_lengths(graph, routes):
    assert isinstance(routes, list)
    by = {r["id"]: r for r in routes}
    assert set(by) == {"regents-park-outer-circle", "hyde-park-loop", "regents-hyde-park",
                       "hyde-park-corner-charing-cross", "ealing-broadway-trafalgar-square", "trafalgar-three-parks",
                       "canary-wharf", "royal-exchange", "blackfriars", "tower-bridge", "albert-hall", "richmond", "barnes",
                       "albert-bridge", "inner-circle"} | set(NEW_RIDES)
    for r in routes:
        assert r["loop"] is True
        network.check_route(r, graph["nodes"], graph["edges"])
    assert 4300 <= by["regents-park-outer-circle"]["lengthM"] <= 4600
    assert 4000 <= by["hyde-park-loop"]["lengthM"] <= 5000
    assert by["regents-hyde-park"]["lengthM"] > by["regents-park-outer-circle"]["lengthM"] + by["hyde-park-loop"]["lengthM"]
    for rid in ("canary-wharf", "royal-exchange", "blackfriars", "tower-bridge", "albert-hall", "richmond", "barnes", "albert-bridge",
                "inner-circle"):
        assert 9000 < by[rid]["lengthM"] < 30000, rid


@pytest.mark.parametrize("rid", NEW_RIDES)
def test_the_new_rides_are_loops_of_sane_length_through_the_owners_pins(graph, routes, rid):
    lo, hi = NEW_RIDES[rid]
    r = {r["id"]: r for r in routes}[rid]
    pts = {e["id"]: [(p["e"], p["n"]) for p in e["points"]] for e in graph["edges"]}
    assert r["loop"] is True and lo <= r["lengthM"] <= hi, (rid, r["lengthM"])
    line = LineString([q for s in r["segments"] for q in pts[s["edge"]][::s["dir"]]])
    for lat, lon in OWNER_PINS[rid]:
        e, n = wgs84_to_bng(lat, lon)
        assert line.distance(Point(e, n)) <= 40, (rid, lat, lon)


@pytest.mark.parametrize("rid", ["acton-kew-bridge", "acton-hammersmith"])
def test_the_acton_rides_join_the_ealing_ride_at_acton(graph, routes, rid):
    edges = {e["id"]: e for e in graph["edges"]}
    r = {r["id"]: r for r in routes}[rid]
    nodes = {n for s in r["segments"] for n in (edges[s["edge"]]["from"], edges[s["edge"]]["to"])}
    acton = {n for e in graph["edges"] if e["id"].split("~")[0] == "acton-high-street" for n in (e["from"], e["to"])}
    assert nodes & acton, rid


@pytest.mark.parametrize("rid, street", [("palace-tottenham-court-road", "birdcage-walk"), ("chelsea-bridge-palace", "buckingham-gate")])
def test_the_palace_rides_ride_the_streets_the_owner_named(routes, rid, street):
    r = {r["id"]: r for r in routes}[rid]
    assert any(re.fullmatch(street + r"(-[b-z])?(~\d+)?", s["edge"]) for s in r["segments"]), rid


@pytest.mark.parametrize("rid", ["palace-limehouse", "palace-tottenham-court-road", "chelsea-bridge-palace"])
def test_the_palace_rides_pass_the_victoria_memorial(graph, routes, rid):
    edges = {e["id"]: e["points"] for e in graph["edges"]}
    r = {r["id"]: r for r in routes}[rid]
    points = np.array([(q["e"], q["n"]) for s in r["segments"] for q in edges[s["edge"]]])
    assert np.linalg.norm(points - (529157.1, 179739.2), axis=1).min() <= 60, rid


# 1.6.2: the streets the owner's directions name, in the order the ride takes them on its way out (graph.json roadName). south-bank-bank
# crosses Blackfriars Road at the owner's second pin, where Stamford Street runs on as Southwark Street.
OWNER_STREETS = {
    "chelsea-bridge-westminster": ["Grosvenor Road", "Millbank", "Parliament Square", "Victoria Street"],
    "chelsea-bridge-knightsbridge": ["Chelsea Bridge", "Chelsea Bridge Road", "Lower Sloane Street", "Sloane Square", "Sloane Street"],
    "south-bank-bank": ["Stamford Street", "Southwark Street", "Borough High Street", "London Bridge",
                        "King William Street"],
    "blackfriars-tower-hill": ["Blackfriars Underpass", "Castle Baynard Street", "Upper Thames Street", "Lower Thames Street",
                               "Byward Street", "Tower Hill", "Shorter Street"],
    "blackfriars-underpass": ["Victoria Embankment", "Blackfriars Underpass", "Castle Baynard Street", "Cannon Street", "London Bridge"],
}


@pytest.mark.parametrize("rid", OWNER_STREETS)
def test_rides_take_the_owners_streets_in_order(graph, routes, rid):
    names = {e["id"]: e["roadName"] for e in graph["edges"]}
    r = {r["id"]: r for r in routes}[rid]
    ridden = [names[s["edge"]] for s in r["segments"]]
    ridden = ridden[:len(ridden) // 2 + 1]   # out and back: the way out
    at = -1
    for street in OWNER_STREETS[rid]:
        assert street in ridden[at + 1:], (rid, street, ridden)
        at = ridden.index(street, at + 1)


def test_victoria_street_runs_on_past_the_station_to_a_junction(graph, routes):
    """1.6.3 (owner): chelsea-bridge-westminster turned back at a dead end on Victoria Street in front of the station, 95 m short of
    Buckingham Palace Road. It now runs on up Buckingham Palace Road to chelsea-bridge-palace's Victoria Square junction and turns there."""
    nodes = {n["id"]: (n["e"], n["n"]) for n in graph["nodes"]}
    ends = {}
    for e in graph["edges"]:
        for k in (e["from"], e["to"]):
            ends.setdefault(k, []).append(e["roadName"])
    assert not [k for k, v in ends.items() if len(v) == 1 and math.dist(nodes[k], (528930, 179160)) < 100]   # no dead end by the station
    hub = min(nodes, key=lambda k: math.dist(nodes[k], (528914, 179248)))
    assert math.dist(nodes[hub], (528914, 179248)) < 10
    assert sorted(ends[hub]) == ["Buckingham Palace Road", "Buckingham Palace Road", "Victoria Square"]
    edges = {e["id"]: e for e in graph["edges"]}
    r = {r["id"]: r for r in routes}["chelsea-bridge-westminster"]
    # Parliament Square uses different arcs on the outward and return legs.
    turn, = (a for a, b in zip(r["segments"], r["segments"][1:]) if a["edge"] == b["edge"] and a["dir"] == -b["dir"])
    assert (edges[turn["edge"]]["to"] if turn["dir"] == 1 else edges[turn["edge"]]["from"]) == hub


def test_the_nine_rides_pass_the_owners_places(graph, routes):
    # A point on each ride the owner named (BNG, metres): it passes within the tolerance.
    stops = {"canary-wharf": [(530060, 180440, 40), (533596, 180720, 40), (537600, 180250, 150)],     # Strand, Tower Hill, Canary Wharf
             "royal-exchange": [(528530, 179930, 60), (532800, 181130, 60), (530200, 179700, 80), (529584, 179647, 40)],   # Wellington Arch, Bank, Parliament, Birdcage Walk
             "blackfriars": [(530370, 179720, 60), (531600, 180600, 60)],                                # Westminster Bridge, Blackfriars Bridge
             "tower-bridge": [(532900, 180200, 120), (533700, 180350, 80)],                               # London Bridge station, Tower Bridge
             "albert-hall": [(519724, 180231, 40), (522700, 178500, 120), (526600, 179600, 80)],        # Acton, Hammersmith, Royal Albert Hall
             "richmond": [(520500, 172000, 80), (517900, 175100, 120), (519003, 177819, 30)],            # Broomfield Hill, Richmond, Kew Bridge
             "barnes": [(521900, 176500, 150), (522900, 177900, 60), (523342, 179853, 30)],            # Barnes, Hammersmith Bridge, Shepherd's Bush
             "albert-bridge": [(524000, 175500, 120), (527403, 177505, 30), (526828, 179000, 60)],    # Putney, Albert Bridge, Natural History Museum
             "inner-circle": [(530141, 180083, 30), (530800, 180450, 60), (528300, 182600, 120)]}       # Whitehall, Waterloo Bridge, Inner Circle
    edges = {e["id"]: e["points"] for e in graph["edges"]}
    for r in routes:
        if r["id"] not in stops:
            continue
        points = np.array([(q["e"], q["n"]) for s in r["segments"] for q in edges[s["edge"]][::s["dir"]]])
        for east, north, tolerance in stops[r["id"]]:
            assert np.linalg.norm(points - (east, north), axis=1).min() <= tolerance, (r["id"], east, north)


def test_three_parks_passes_the_requested_stops_in_order(graph, routes):
    # The nearest through ride at the Serpentine is on Rotten Row. Cumberland Gate
    # occurs twice, so each search starts after the previous stop.
    stops = [(530013, 180374, 10), (528776, 182136, 5), (528471, 183536, 5), (527819, 182299, 5),
             (527895, 180980, 26), (527211, 180154, 5), (527804, 179969, 67), (526605, 179947, 5),
             (525878, 180509, 5), (527826, 180898, 12)]
    route = next(r for r in routes if r["id"] == "trafalgar-three-parks")
    assert 19000 < route["lengthM"] < 19200
    edges = {e["id"]: e["points"] for e in graph["edges"]}
    points = np.array([(q["e"], q["n"]) for s in route["segments"] for q in edges[s["edge"]][::s["dir"]]])
    for east, north, tolerance in stops:
        distance = np.linalg.norm(points - (east, north), axis=1)
        assert distance.min() <= tolerance, (east, north)
        points = points[distance.argmin() + 1:]


def test_inferred_roof_runs_are_clear_of_mapped_buildings_and_each_other(index):
    from shapely import STRtree
    blocks = [b for w in chunk_json(index, "world.json").values() for b in w["buildings"]]
    polygons = [Polygon(b["footprint"]) for b in blocks]
    tree = STRtree(polygons)
    for i, b in enumerate(blocks):
        if b["id"].startswith("ea-"):
            assert polygons[i].is_valid and b["height_m"] >= 4
            assert list(tree.query(polygons[i], predicate="intersects")) == [i], b["id"]


def test_os_infill_never_doubles_a_mapped_building(index):
    """OS OpenMap Local plots (os-*) stand only where OSM and the roof runs have no building: each stands clear of every other
    footprint, at the LiDAR's 3 m or more; and Chiswick High Road and King Street, where OSM maps few, have them."""
    from shapely import STRtree
    from worldbuild import os_buildings
    blocks = [b for w in chunk_json(index, "world.json").values() for b in w["buildings"]]
    polygons = [Polygon(b["footprint"]) for b in blocks]
    tree = STRtree(polygons)
    infill = [i for i, b in enumerate(blocks) if b["id"].startswith("os-")]
    assert len(infill) > 2000
    for i in infill:
        assert polygons[i].is_valid and blocks[i]["height_m"] >= os_buildings.MIN_H_M, blocks[i]["id"]
        assert list(tree.query(polygons[i], predicate="intersects")) == [i], blocks[i]["id"]
    chiswick = [i for i in infill if 520424 <= polygons[i].centroid.x < 523200 and 178450 <= polygons[i].centroid.y < 178700]
    assert len(chiswick) > 200


def test_chunks_cover_every_road_point_and_hold_the_layers(graph, index):
    cs = index["chunks"]
    inside = lambda e, n: any(c["e0"] <= e < c["e1"] and c["n0"] <= n < c["n1"] for c in cs)
    assert all(inside(q["e"], q["n"]) for e in graph["edges"] for q in e["points"])
    for c in cs:
        d = OUT / "chunks" / c["id"]
        # terrain.r32.prerail: railways.py's backup of the chunk's terrain before it bedded the track (export_presets leaves it out)
        assert {f.name for f in d.iterdir()} - {"terrain.r32.prerail"} == {"world.json", "terrain.r32", "landcover.u8", "footpaths.json", "lanes.json", "barriers.json"}
        w = json.loads((d / "world.json").read_text(encoding="utf-8"))
        t = w["terrain"]
        assert (t["e0"], t["n0"], t["cols"], t["rows"]) == (c["e0"], c["n0"], 251, 251)
        assert (d / "terrain.r32").stat().st_size == 4 * 251 * 251 and (d / "landcover.u8").stat().st_size == 251 * 251
        assert w["origin"] == index["origin"] and not any(r["rideable"] for r in w["roads"])
        lanes = json.loads((d / "lanes.json").read_text(encoding="utf-8"))
        assert set(lanes) == {"oncoming", "bays", "ambient_roads", "edge_oncoming"}
        assert isinstance(w["arches"], list)


def test_terrain_meets_the_road_heights(graph, index):
    """The road is burned into each chunk's terrain, so the surface under every road point is the road height (except
    over water, where the terrain is pushed under the water surface and the road is a bridge, and on 1.4's road_structures decks,
    where the ground under keeps its own level)."""
    grids, water, own = {}, {}, configured()
    rs = OUT / "road_structures.json"
    decks = unary_union([LineString([p[:2] for p in d["line"]]).buffer(d["half"]) for d in
                         json.loads(rs.read_text(encoding="utf-8"))["decks"]]) if rs.exists() else Polygon()
    for e in graph["edges"]:
        ridden = e["id"].split("~")[0] not in own   # the rides cross bridges over land too (Holborn Viaduct): the ground under is the bank's
        for q in e["points"][::10]:
            deck = ridden or decks.contains(Point(q["e"], q["n"]))
            c = next(c for c in index["chunks"] if c["e0"] <= q["e"] < c["e1"] and c["n0"] <= q["n"] < c["n1"])
            if c["id"] not in grids:
                grids[c["id"]] = np.fromfile(OUT / "chunks" / c["id"] / "terrain.r32", dtype="<f4").reshape(251, 251)
                w = json.loads((OUT / "chunks" / c["id"] / "world.json").read_text(encoding="utf-8"))["water"]
                water[c["id"]] = unary_union([Polygon(x["polygon"]).buffer(4) for x in w])
            if water[c["id"]].contains(Point(q["e"], q["n"])):
                continue
            g = grids[c["id"]]
            x, y = (q["e"] - c["e0"]) / 2, (q["n"] - c["n0"]) / 2
            i, j = min(int(x), 249), min(int(y), 249)
            fx, fy = x - i, y - j
            h = g[j, i] * (1 - fx) * (1 - fy) + g[j, i + 1] * fx * (1 - fy) + g[j + 1, i] * (1 - fx) * fy + g[j + 1, i + 1] * fx * fy
            assert (h - q["h"] <= 0.3 if deck else abs(h - q["h"]) <= 0.1), (e["id"], q)


def chunk_json(index, name):
    return {c["id"]: json.loads((OUT / "chunks" / c["id"] / name).read_text(encoding="utf-8")) for c in index["chunks"]}


def test_barriers_stand_clear_of_every_edge(graph, index):
    """Each barrier, as a segment across its side street, stays outside every edge's carriageway."""
    bs = [b for c in chunk_json(index, "barriers.json").values() for b in c["barriers"]]
    assert len(bs) >= 20
    roads = [(LineString([(q["e"], q["n"]) for q in e["points"]]), e["widthM"] / 2) for e in graph["edges"]]
    for b in bs:
        dx, dy = math.cos(b["heading_rad"]) * b["width_m"] / 2, -math.sin(b["heading_rad"]) * b["width_m"] / 2
        seg = LineString([(b["e"] - dx, b["n"] - dy), (b["e"] + dx, b["n"] + dy)])
        assert all(line.distance(seg) >= half for line, half in roads), b


def test_outer_circle_route_starts_where_m1_does(graph, routes):
    legacy = OUT.parent / "regents_park" / "world.json"
    if not legacy.exists():
        pytest.skip("regents_park not built")
    w = json.loads(legacy.read_text(encoding="utf-8"))
    assert next(r for r in w["routes"] if r["id"] == "regents-park-outer-circle")["start_offset_m"] == 0
    m1 = next(r for r in w["roads"] if r["id"] == "outer-circle")["points"][0]
    s = next(r for r in routes if r["id"] == "regents-park-outer-circle")["segments"][0]
    e = next(e for e in graph["edges"] if e["id"] == s["edge"])
    start = e["points"][0] if s["dir"] == 1 else e["points"][-1]
    assert math.hypot(start["e"] - m1[0], start["n"] - m1[1]) <= 0.5


def test_area_poi_has_the_m5a_schema_and_the_m1_start():
    poi = load("poi.json")
    assert set(poi) == {"start", "lakes", "tree_clusters"} and poi["lakes"] and poi["tree_clusters"]
    legacy = OUT.parent / "regents_park" / "poi.json"
    if legacy.exists():
        m1 = json.loads(legacy.read_text(encoding="utf-8"))["start"]
        assert math.hypot(poi["start"]["e"] - m1["e"], poi["start"]["n"] - m1["n"]) <= 0.5
        assert poi["start"]["heading_rad"] == pytest.approx(m1["heading_rad"], abs=0.05)


def test_oncoming_lanes_cover_every_car_edge_and_none_on_cycle_tracks(graph, index):
    lanes = chunk_json(index, "lanes.json").values()
    for e in graph["edges"]:
        got = sum(LineString([q[:2] for q in x["points"]]).length for c in lanes for x in c["edge_oncoming"] if x["edge"] == e["id"])
        bays = [b for c in lanes for b in c["bays"] if b["edge"] == e["id"]]
        if e["cars"]:
            d = np.diff(np.array([(q["e"], q["n"]) for q in e["points"]]), axis=0)
            hd = np.unwrap(np.arctan2(d[:, 0], d[:, 1]))
            bend = 2.5 * (hd[0] - hd[-1])   # the lane runs 2.5 m right of the centreline: longer by 2.5 m x the left turn (rad)
            assert got == pytest.approx(e["lengthM"] + bend, rel=0.02, abs=4.5), e["id"]   # chunk pieces overlap one 2 m step at each seam
        else:
            assert got == 0 and not bays, e["id"]
    own = configured()   # the rides' car-free roads are the cycle tracks they take (CS3 on the Embankment, CS6 on Blackfriars Bridge)
    assert {e["id"] for e in graph["edges"] if not e["cars"] and e["id"].split("~")[0] in own} == {"park-lane", "cumberland-gate", "the-broadwalk", "marble-arch", "serpentine-road",
                                                                  "wellington-arch", "constitution-hill", "broad-walk", "mount-walk",
                                                                  "serpentine-lakeside", "rotten-row"}


def test_edges_turn_gently(graph):
    """No sudden kinks inside an edge (they would jerk the rider's camera). The Outer Circle is M1's loop, unchanged (its
    Park Square corner peaks at 8.2 degrees/m in M1 too); every other edge is eased."""
    own = configured()
    for e in graph["edges"]:
        # the rides' roads turn street corners, eased as the network's (more cuts the corner buildings); the ride camera's spring
        # (YawSpring) rounds them. The tightest is the slip off Westferry Circus's upper level.
        bound = 8.5 if e["roadName"] == "Outer Circle" else 5.0 if e["id"].split("~")[0] in own else 30.0
        a = np.array([(q["e"], q["n"]) for q in e["points"]])
        d = np.diff(a, axis=0)
        turn = np.abs(np.angle(np.exp(1j * np.diff(np.arctan2(d[:, 0], d[:, 1])))))
        per_m = np.degrees(turn / ((np.hypot(*d[:-1].T) + np.hypot(*d[1:].T)) / 2))
        assert per_m.max() < bound, (e["id"], per_m.max())


def test_life_ids_are_unique_across_chunks(graph, index):
    ids = [p["id"] for c in chunk_json(index, "footpaths.json").values() for p in c["paths"]]
    assert len(ids) == len(set(ids)) and not set(ids) & {e["id"] for e in graph["edges"]}


HYDE_PARK_CORNER = (528303, 179900)   # where the cycle crossing to the Wellington Arch island leaves South Carriage Drive
CHARING_CROSS = (530040, 180375)      # the Charles I statue: the junction of the Strand, Whitehall and Cockspur Street


def _line(e):
    return LineString([(q["e"], q["n"]) for q in e["points"]])


def _ends(graph):
    c = {}
    for e in graph["edges"]:
        for k in (e["from"], e["to"]):
            c[k] = c.get(k, 0) + 1
    return c


def _trafalgar_return(segs):
    half = (len(segs)-4)//2
    assert segs[half:half+4] == [
        dict(edge="charing-cross", dir=1), dict(edge="trafalgar-square", dir=1),
        dict(edge="whitehall~2", dir=-1), dict(edge="trafalgar-south", dir=1)]
    assert segs[half+4:] == [dict(edge=s["edge"], dir=-s["dir"]) for s in reversed(segs[:half])]
    return half+1


def test_clockwise_islands_and_west_end_links(graph):
    edges = {e["id"]: e for e in graph["edges"]}
    rings = {k: e for k, e in edges.items() if e.get("roundaboutDir")}
    assert len(rings) == 12
    for start in ("parliament-square", "imax-north", "trafalgar-square"):
        cursor = rings[start]
        points = []
        for _ in range(4):
            points += [(p["e"], p["n"]) for p in cursor["points"][::cursor["roundaboutDir"]]]
            end = cursor["to" if cursor["roundaboutDir"] == 1 else "from"]
            cursor, = [e for e in rings.values() if e["from" if e["roundaboutDir"] == 1 else "to"] == end]
        assert cursor["id"] == start and network.signed_area(points) < -1500
    for chain in (["bayswater-marble-arch", "-oxford-street", "oxford-selfridges", "oxford-circus", "oxford-street-b"],
                  ["piccadilly-east", "piccadilly-circus", "coventry-street"]):
        pts = []
        for key in chain:
            leg = edges[key.lstrip("-")]["points"][::-1 if key.startswith("-") else 1]
            if pts:
                assert leg[0] == pts[-1]
            pts.extend(leg)
        line = LineString([(p["e"], p["n"]) for p in pts])
        assert line.length < 1.1*math.dist(line.coords[0], line.coords[-1])


def test_charing_cross_route_rides_out_through_both_arches_and_back(graph, routes, index):
    """The extension's contract: out from Hyde Park Corner (on South Carriage Drive) through Wellington Arch, up Constitution
    Hill, down The Mall through Admiralty Arch to Charing Cross, and back the same way; the lap turns around the Trafalgar island."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    edges = {e["id"]: e for e in graph["edges"]}
    r = next(r for r in routes if r["id"] == "hyde-park-corner-charing-cross")
    assert r["name"] == "Hyde Park Corner ⇄ Charing Cross"
    segs = r["segments"]
    half = _trafalgar_return(segs)
    first, last = edges[segs[0]["edge"]], edges[segs[half - 1]["edge"]]
    start = nodes[first["from"] if segs[0]["dir"] == 1 else first["to"]]
    turn = nodes[last["to"] if segs[half - 1]["dir"] == 1 else last["from"]]
    assert math.dist((start["e"], start["n"]), HYDE_PARK_CORNER) <= 10 and math.dist((turn["e"], turn["n"]), CHARING_CROSS) <= 40
    ealing = next(n for n in graph["nodes"] if math.dist((n["e"], n["n"]), (517771, 180739)) < 2)
    assert {n["id"] for n in graph["nodes"] if n.get("uTurn")} >= {start["id"], ealing["id"]}
    assert not turn.get("uTurn")
    ends = _ends(graph)
    assert ends[turn["id"]] == 2 and ends[start["id"]] == 4   # Rotten Row joins at Hyde Park Corner, the rides' Strand at Charing Cross
    assert {edges[s["edge"]]["roadName"] for s in segs[:half]} >= {"Wellington Arch", "Constitution Hill", "The Mall", "Charing Cross"}
    out = sum(edges[s["edge"]]["lengthM"] for s in segs[:half])
    assert 1800 <= out <= 2800 and r["lengthM"] == pytest.approx(2 * (out - last["lengthM"]) + sum(edges[s["edge"]]["lengthM"] for s in segs[half-1:half+3]), abs=0.1)
    ride = []   # the way out as one polyline: Wellington Arch is passed before Admiralty Arch
    for s in segs[:half]:
        q = [(p["e"], p["n"]) for p in edges[s["edge"]]["points"]][::s["dir"]]
        ride += q if not ride else q[1:]
    ride = LineString(ride)
    arches = {a["name"]: a for w in chunk_json(index, "world.json").values() for a in w["arches"]}
    gates = [Point(arches[n]["e"], arches[n]["n"]) for n in ("Apsley Gate", "Wellington Arch", "Admiralty Arch")]
    at = [ride.project(p) for p in gates]
    assert at == sorted(at) and all(ride.distance(p) < 0.01 for p in gates)


def test_ealing_return_through_both_parks(graph, routes, index):
    edges = {e["id"]: e for e in graph["edges"]}
    route = next(r for r in routes if r["id"] == "ealing-broadway-trafalgar-square")
    assert 27000 < route["lengthM"] < 27500
    segs = route["segments"]
    half = _trafalgar_return(segs)
    out = [edges[s["edge"]] for s in segs[:half] if "~" not in s["edge"]]   # a ride's junction cuts Uxbridge Road and Acton High Street
    assert [e["roadName"] for e in out] == [
        "Ealing Broadway", "Uxbridge Road", "Acton High Street", "The Vale", "Uxbridge Road",
        "Holland Park Roundabout", "Holland Park Avenue", "Notting Hill Gate", "Bayswater Road",
        "The Broad Walk", "Mount Walk", "West Carriage Drive", "South Carriage Drive",
        "Wellington Arch", "Constitution Hill", "The Mall", "Charing Cross"]
    assert all(s["dir"] == 1 for s in segs[:half])
    assert _ends(graph)[out[0]["from"]] == 1 and _ends(graph)[out[10]["to"]] == 4
    # Check the western OSM features made it into the chunks as well as the road geometry.
    for edge in (out[0], out[2], out[7]):
        street = _line(edge)
        fronts = [b for c in index["chunks"] if c["e0"] <= street.bounds[2] and c["e1"] >= street.bounds[0]
                  for b in load(f"chunks/{c['id']}/world.json")["buildings"] if street.distance(Polygon(b["footprint"])) < 35]
        assert len(fronts) >= 10, edge["id"]


def test_arches_are_ridden_through_and_never_extruded(graph, index):
    worlds = chunk_json(index, "world.json")
    arches = [a for w in worlds.values() for a in w["arches"]]
    by = {a["name"]: a for a in arches}
    assert {"Apsley Gate", "Wellington Arch", "Admiralty Arch"} <= set(by) and len({a["id"] for a in arches}) == len(arches)
    blocks = {b["id"] for w in worlds.values() for b in w["buildings"]}
    lines = [_line(e) for e in graph["edges"]]
    for a in arches:
        p = Point(a["e"], a["n"])
        assert a["id"] not in blocks and Polygon(a["footprint"]).buffer(0.01).contains(p), a["name"]
        assert min(g.distance(p) for g in lines) < 0.01 and a["clear_opening_width_m"] >= 4 and a["height_m"] > 5, a["name"]
    assert by["Wellington Arch"]["height_m"] == 16.0   # OSM height=16


def test_blackfriars_passages_retain_the_occupied_floors_above_the_cycleway(graph, index):
    buildings = {a["id"]: a for w in chunk_json(index, "world.json").values() for a in w["arches"] if "piers" in a}
    assert {"osm-217215017", "osm-468181455", "osm-154381337", "osm-174644956", "osm-494878735", "osm-140208745"} <= buildings.keys()
    street = unary_union([_line(e) for e in graph["edges"] if e["roadName"] in {"Castle Baynard Street", "Upper Thames Street"}])
    for block in buildings.values():
        assert Polygon(block["footprint"]).intersects(street)
        assert block["piers"] and all(Polygon(ring).distance(street) > 4 for ring in block["piers"])


def test_tower_hill_links_the_thames_cycleway_to_tower_bridge(graph):
    edges = {e["id"]: e for e in graph["edges"]}
    assert edges["tower-hill"]["to"] == edges["tower-hill-b"]["from"]
    assert edges["tower-hill-b"]["to"] == edges["tower-bridge-approach"]["to"]
    assert edges["upper-thames-street-b"]["to"] == edges["upper-thames-street-c"]["from"] == edges["queen-street"]["from"]


def test_no_extruded_building_meets_an_edge_corridor(graph, index):
    """No building block stands within an edge's half width, or 3.5 m of its centreline on a narrow track."""
    from shapely import prepare
    zone = unary_union([_line(e).buffer(max(e["widthM"] / 2, 3.5)) for e in graph["edges"]])
    prepare(zone)
    hits = [b["id"] for w in chunk_json(index, "world.json").values() for b in w["buildings"] if zone.intersects(Polygon(b["footprint"]))]
    assert hits == []


def test_far_ground_lies_under_every_chunk_and_reaches_past_them(index):
    f = index["far"]
    h = np.fromfile(OUT / "chunks" / f["file"], dtype="<f4").reshape(f["rows"], f["cols"])
    assert f["cols"] == f["rows"] and not np.isnan(h).any() and (OUT / "chunks" / f["landcover"]).stat().st_size == h.size
    e1, n1 = f["e0"] + (f["cols"] - 1) * f["cell_m"], f["n0"] + (f["rows"] - 1) * f["cell_m"]
    for c in index["chunks"]:   # 1.5 km of it past every chunk (the fog is total at 1.6 km)
        assert f["e0"] <= c["e0"] - 1500 and f["n0"] <= c["n0"] - 1500 and e1 >= c["e1"] + 1500 and n1 >= c["n1"] + 1500
        g = np.fromfile(OUT / "chunks" / c["id"] / "terrain.r32", dtype="<f4").reshape(251, 251)
        # every corner of the far quad round each chunk node is under that node: no far triangle rises above the chunk's ground
        rr, cc = np.mgrid[0:251, 0:251]
        fc, fr = (c["e0"] + 2 * cc - f["e0"]) / f["cell_m"], (c["n0"] + 2 * rr - f["n0"]) / f["cell_m"]
        top = np.maximum.reduce([h[np.floor(fr).astype(int), np.floor(fc).astype(int)], h[np.ceil(fr).astype(int), np.floor(fc).astype(int)],
                                 h[np.floor(fr).astype(int), np.ceil(fc).astype(int)], h[np.ceil(fr).astype(int), np.ceil(fc).astype(int)]])
        assert (top <= g - 1.0).all(), c["id"]


def test_pavements_stand_clear_of_their_edges_walker_margin(graph, index):
    lines = {e["id"]: (LineString([(q["e"], q["n"]) for q in e["points"]]), e["widthM"]) for e in graph["edges"]}
    seen = set()
    for c in index["chunks"]:
        for p in json.loads((OUT / "chunks" / c["id"] / "footpaths.json").read_text(encoding="utf-8"))["paths"]:
            if p["kind"] != "pavement":
                continue
            eid = p["id"].split("/")[-1].split("-", 2)[2]   # <chunk>/<k>/pavement-<side>-<edge>
            line, w = lines[eid]
            seen.add(eid)
            assert min(line.distance(Point(q[0], q[1])) for q in p["points"]) >= w / 2 + 1.9, p["id"]
    assert seen == set(lines)   # every edge has its pavements



def test_northumberland_street_has_its_measured_width():
    """OSM gives Northumberland Street beside Grand Buildings no width; areas/london_p1.toml's `widths` give the LiDAR's 4 m, so Grand
    Buildings' side keeps a footway (the residential 6 m ran its kerb to the wall)."""
    world = load("chunks/1060_360/world.json")
    roads = {r["id"]: r for r in world["roads"]}
    gb = Polygon(next(b for b in world["buildings"] if b["id"] == "osm-179717015")["footprint"])
    for way in ("osm-450558287", "osm-603992626"):
        assert roads[way]["width_m"] == 4.0
    line = LineString([p[:2] for p in roads["osm-603992626"]["points"]])
    assert min(gb.exterior.distance(line.interpolate(s)) for s in range(12, 44, 2)) - 2.0 > 1.5   # its footway, 1.5-2.1 m


def _terrain_at(index):
    """Bilinear height from the chunk grids at BNG points."""
    grids = {}

    def at(e, n):
        c = next(c for c in index["chunks"] if c["e0"] <= e < c["e1"] and c["n0"] <= n < c["n1"])
        if c["id"] not in grids:
            grids[c["id"]] = np.fromfile(OUT / "chunks" / c["id"] / "terrain.r32", dtype="<f4").reshape(251, 251)
        g, x, y = grids[c["id"]], (e - c["e0"]) / 2, (n - c["n0"]) / 2
        i, j = min(int(x), 249), min(int(y), 249)
        fx, fy = x - i, y - j
        return float(g[j, i] * (1 - fx) * (1 - fy) + g[j, i + 1] * fx * (1 - fy) + g[j + 1, i] * (1 - fx) * fy + g[j + 1, i + 1] * fx * fy)
    return at


def test_regents_terraces_front_onto_level_ground(graph, index):
    """M12 terrain pads (pads.py): the basement areas the 2 m grid rolled 1-3 m against the plinths are levelled to the pavement.
    Straight out from every dressed front, 1-6 m out, the ground lies within 0.35 m of the pavement 7 m out and never over the
    survey's ground (the highest of the parts whose apron reaches it: Cornwall's east end meets York Terrace West's), away from a
    ridden carriageway, whose burn wins."""
    from worldbuild import pads
    at = _terrain_at(index)
    roads = unary_union([LineString([(q["e"], q["n"]) for q in e["points"]]).buffer(e["widthM"] / 2 + 3) for e in graph["edges"]])
    survey = json.loads(pads.SURVEY.read_text(encoding="utf-8"))
    parts = [(Polygon([(x + t["origin"][0], y + t["origin"][1]) for x, y in p["footprint"]]), p["ground"])
             for t in survey["terraces"].values() for p in t["parts"]]
    reach = pads.APRON_M + pads.BLEND_M
    worst = {}
    for name, t in survey["terraces"].items():
        o = t["origin"]
        for p in t["parts"]:
            for line in pads.runs([((a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1])) for a, b in p["front"]]):
                for s in np.arange(2.0, line.length - 2.0, 2.0):
                    a, b = line.interpolate(s - .5), line.interpolate(s + .5)
                    tx, ty = (b.x - a.x), (b.y - a.y)
                    k = math.hypot(tx, ty)
                    nx, ny = ty / k, -tx / k
                    q = line.interpolate(s)
                    out = [(q.x + nx * d, q.y + ny * d) for d in (1, 2, 3, 4, 5, 6, 7)]
                    if any(roads.contains(Point(x, y)) for x, y in out):
                        continue
                    h = [at(x, y) for x, y in out]
                    worst[name] = max(worst.get(name, 0.0), max(h[-1] - x for x in h[:-1]))
                    cap = [max(g for fp, g in parts if fp.distance(Point(x, y)) <= reach) for x, y in out[:-1]]
                    assert all(z <= c + .05 for z, c in zip(h, cap)), (name, round(q.x, 1), round(q.y, 1))
    assert len(worst) >= 15 and max(worst.values()) <= .35, {k: round(v, 2) for k, v in worst.items() if v > .35}


def test_serpentine_lido_terrace_lies_on_its_plane(index):
    """The lido's gravel terrace (hyde_west.py lido(), 0.3 m over the plane it was fitted to) meets the ground everywhere over its
    slab, the cafe front included (the 0.15 terrain climbed 1-2.4 m over it there): within 0.1 m at the slab's edge, where the 2 m
    grid meets the blend, the gravel's 0.3 m to spare."""
    from worldbuild import pads
    at = _terrain_at(index)
    for s in np.arange(-12.0, 56.1, 4.0):
        for t in np.arange(-12.5, 7.1, 2.5):
            e, n = pads.lido_bng(s, t)
            plane = pads.LIDO_PLANE[0] + pads.LIDO_PLANE[1] * s + pads.LIDO_PLANE[2] * t
            assert abs(at(e, n) - plane) <= .1, (s, t, at(e, n), plane)


TRAFALGAR_TREES = [(529963.8, 180413.9), (529960.6, 180425.3), (529957.0, 180436.7), (529953.2, 180449.9),   # Canada House's row
                   (530061.9, 180472.6), (530058.2, 180486.0)]                                           # South Africa House's
DEEP_TREES = [(530069.7, 180441.9), (530066.7, 180457.9),   # 1.8-2 m inside the drawn 9 m Trafalgar Square carriageway (osm-267213247)
              (530092.5, 180381.4)]                         # 1.3 m inside Northumberland Avenue's (osm-377367118)


REAL_STEP_M = 7.0   # the furthest a real tree steps today is 6.58 m (wave G): further is a dropped tree matched to another, or a new step


def test_every_real_osm_tree_in_the_chunks_stands(index):
    """An OSM tree with LiDAR canopy over 3 m within a metre of it is never dropped: it stands at its mapped point or stepped out of a
    drawn road or the ridden corridor (REAL_STEP_M at most), unless it is mapped inside a building the game extrudes (a courtyard
    or a roof garden: roofed over). Each has its own planted tree, matched one to one nearest first (vegetation.snap), so a dropped
    tree is not passed by a neighbour's, nor one whose crown could reach a ridden lane (scatter.lane_clear). Most stand within a metre;
    the Trafalgar Square rows are all there."""
    from shapely import STRtree, points, distance
    from worldbuild import build_area, elevation, scatter, vegetation, osm as osmmod
    raw = Path(__file__).resolve().parents[1] / "data" / "raw"
    if not all((raw / f"osm_london_p1{s}_features.json").exists() for s in ("", "_west")):
        pytest.skip("no OSM cache")
    osm = osmmod.fetch_area("london_p1", None, raw, "_features", osmmod.FEATURE_QUERY)
    mapped = np.array(scatter._node_bng(osm))
    worlds = [load(f"chunks/{c['id']}/world.json") for c in index["chunks"]]
    inside = np.zeros(len(mapped), bool)
    for c in index["chunks"]:
        inside |= (mapped[:, 0] >= c["e0"]) & (mapped[:, 0] < c["e1"]) & (mapped[:, 1] >= c["n0"]) & (mapped[:, 1] < c["n1"])
    mapped = mapped[inside]
    planted = points(np.array([t[:2] for w in worlds for t in w["trees"]]))
    near = lambda xy: distance(points(xy), planted[STRtree(planted).nearest(points(xy))])
    assert (near(np.array(TRAFALGAR_TREES)) <= scatter.STEP_OUT_M + 1).all()
    assert (near(np.array(DEEP_TREES)) <= 2.0 + scatter.STEP_OUT_M + 0.05).all()

    import tomllib
    cfg = tomllib.loads((build_area.ROOT / "areas" / "london_p1.toml").read_text(encoding="utf-8"))
    bb = (*mapped.min(axis=0), *mapped.max(axis=0))
    dtm, dsm = (build_area._tiles(str(build_area.ROOT / cfg["lidar"][k]), bb) for k in ("dtm", "dsm"))
    if not dtm or not dsm:
        pytest.skip("no LiDAR tiles")
    ring = (mapped[:, None, :] + scatter.CROWN_M * np.array([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]])).reshape(-1, 2)
    crown = np.nan_to_num(elevation.sample(dsm, ring) - elevation.sample(dtm, ring)).reshape(-1, 5).max(axis=1)
    roofed = unary_union([Polygon(b["footprint"]) for w in worlds for b in w["buildings"] + w.get("arches", [])])
    real = mapped[(crown > scatter.HEIGHT_FLOOR_M) & ~np.array([roofed.contains(Point(p)) for p in mapped])]
    # a tree whose crown could reach a ridden road's lane where it stands may go (scatter.lane_clear: below a raised road)
    roads = [[(q["e"], q["n"], q["h"]) for q in e["points"]] for e in load("graph.json")["edges"]]
    at = np.column_stack([real, elevation.sample(dtm, real),
                          np.nan_to_num(elevation.sample(dsm, real) - elevation.sample(dtm, real))]).tolist()
    clear = set(map(tuple, (t[:2] for t in scatter.lane_clear(at, roads))))
    lane_ok = np.array([tuple(t[:2]) in clear for t in at])
    flat = [t[:2] for w in worlds for t in w["trees"]]
    stands = set(map(tuple, flat))
    got = vegetation.snap({"real": real.tolist()}, flat)["real"]
    own = np.array([tuple(p) in stands for p in got])
    step = np.hypot(*(np.array(got) - real).T)
    # the nine routes' narrow streets (the City, Richmond) leave a few of 11,552 further to step: under 1 in 2,000 may go further
    assert len(real) > 3000 and (~own & lane_ok).sum() <= len(real) / 2000, real[~own & lane_ok]
    assert ((step > REAL_STEP_M) & lane_ok).sum() <= len(real) / 2000, real[(step > REAL_STEP_M) & lane_ok]
    assert (near(real) <= scatter.STEP_OUT_M + 1).mean() > 0.97   # 0.98 before the nine routes: their streets are narrower


@pytest.mark.parametrize("edge, east, north, crown", [
    ("westminster-bridge", 530465, 179662, 10.57),
    ("tower-bridge", 533674, 180265, 13.65),
    ("albert-bridge", 527401, 177511, 10.65),
    ("hammersmith-bridge", 522974, 178095, 9),
    ("blackfriars-bridge", 531637, 180700, 12.8),
    ("waterloo-bridge", 530837, 180428, 14.8),
    ("kew-bridge", 519002, 177845, 11.4),
    ("chelsea-bridge", 528568, 177789, 12.31),   # 1.6.2: chelsea-bridge-knightsbridge crosses it
    ("london-bridge", 532806, 180521, 15.12),    # 1.6.2: south-bank-bank crosses it
    ("borough-high-street-b", 532743, 180280, 8.39),   # 1.6.2: its approach, past the railway bridge (bridges.GROUND)
])
def test_thames_road_meets_surveyed_crown(graph, edge, east, north, crown):
    pts = next(e["points"] for e in graph["edges"] if e["id"] == edge)
    point = min(pts, key=lambda p: math.hypot(p["e"] - east, p["n"] - north))
    assert point["h"] == pytest.approx(crown, abs=.12)


def test_large_wharf_towers_have_dedicated_models():
    """Flag holes in the skyline when refreshing OSM. Use LondonArchitecture's Wharf rectangle.
    Height and plan area screen out kiosks, chimneys, narrow piers and plant enclosures.
    """
    plots = json.loads((Path(__file__).resolve().parents[2] / "assets/wharf_plots.json").read_bytes())
    heroes = {"5986754", "5986805", "532616070", "534219763"}
    nested = {"183242123", "1449335671"}   # Eight Canada Square podium and Ten Park Drive
    towers = set()
    for path in OUT.glob("chunks/107[3-6]_*/world.json"):
        for building in json.loads(path.read_bytes())["buildings"]:
            if building["height_m"] < 45:
                continue
            plan = Polygon(building["footprint"])
            x, y = plan.centroid.coords[0]
            if 536900 < x < 538300 and 179800 < y < 180700 and plan.area > 280:
                towers.add(building["id"].removeprefix("osm-"))
    assert heroes <= towers
    assert not towers.difference(plots, heroes, nested)


PALACE_HUB = (529157.1, 179739.2)


def test_the_palace_hub_joins_the_mall_constitution_hill_and_spur_road(graph):
    nodes = {n["id"]: n for n in graph["nodes"]}
    near = {k for k, n in nodes.items() if math.hypot(n["e"] - PALACE_HUB[0], n["n"] - PALACE_HUB[1]) <= 60}
    names = {e["roadName"] for e in graph["edges"] if e["from"] in near or e["to"] in near}
    assert {"The Mall", "Constitution Hill"} <= names
    assert names & {"Spur Road", "Queen's Gardens", "Queens Gardens"}
    assert "Birdcage Walk" in {e["roadName"] for e in graph["edges"]}
    # Buckingham Gate is not asserted: no Part-A ride routes it; a later Part-B ride (chelsea-bridge-palace) brings it.
    mall = [e for e in graph["edges"] if e["id"].split("~")[0] == "the-mall"]
    assert sum(e["lengthM"] for e in mall) == pytest.approx(1021, abs=3)    # the Mall cut, not moved
    # A hard cut would give pieces named the-mall-N / constitution-hill-N, whose base id Core doesn't recognise (it expects "~").
    assert not [e["id"] for e in graph["edges"] if re.match(r"^(the-mall|constitution-hill)-\d", e["id"])]


def test_levels_layer_has_decks_and_no_low_crossings():
    d = json.loads((OUT / "levels.json").read_text(encoding="utf-8"))
    assert d["attribution"] and len(d["decks"]) >= 5 and d["sunken"] is not None
    assert all(len(x["line"]) == len(x["top"]) for x in d["decks"])
