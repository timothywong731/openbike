"""Checks on the built london_p1 network (skipped until it is built): what Core's RoadGraph loader insists on, sane routes,
and chunks that cover the roads."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import MultiLineString, Point, Polygon
from shapely.ops import unary_union

from worldbuild import network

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
        assert len(p) >= 2 and set(e) == {"id", "roadName", "from", "to", "points", "lengthM", "widthM"}
        for q, nid in ((p[0], e["from"]), (p[-1], e["to"])):
            assert math.hypot(q["e"] - nodes[nid]["e"], q["n"] - nodes[nid]["n"]) <= 0.5, e["id"]
            assert q["h"] == pytest.approx(nodes[nid]["h"], abs=1e-3), e["id"]


def test_no_node_joins_more_than_four_road_ends(graph):
    ends = {}
    for e in graph["edges"]:
        for k in (e["from"], e["to"]):
            ends[k] = ends.get(k, 0) + 1
    assert set(ends) == {n["id"] for n in graph["nodes"]} and max(ends.values()) <= 4


def test_edges_are_2m_dense_and_gentle(graph):
    for e in graph["edges"]:
        a = np.array([(q["e"], q["n"], q["h"]) for q in e["points"]])
        step = np.hypot(*np.diff(a[:, :2], axis=0).T)
        assert step.max() <= 2.05 and e["lengthM"] == pytest.approx(step.sum(), abs=0.05), e["id"]
        if len(a) > 5:
            assert np.abs(a[5:, 2] - a[:-5, 2]).max() / 10 < 0.08, e["id"]   # under 8 % over 10 m (5 points)


def test_routes_are_closed_loops_of_legal_turns_with_sane_lengths(graph, routes):
    assert isinstance(routes, list)
    by = {r["id"]: r for r in routes}
    assert set(by) == {"regents-park-outer-circle", "hyde-park-loop", "regents-hyde-park"}
    for r in routes:
        assert r["loop"] is True
        network.check_route(r, graph["nodes"], graph["edges"])
    assert 4300 <= by["regents-park-outer-circle"]["lengthM"] <= 4600
    assert 4000 <= by["hyde-park-loop"]["lengthM"] <= 5000
    assert by["regents-hyde-park"]["lengthM"] > by["regents-park-outer-circle"]["lengthM"] + by["hyde-park-loop"]["lengthM"]


def test_chunks_cover_every_road_point_and_hold_the_layers(graph, index):
    cs = index["chunks"]
    inside = lambda e, n: any(c["e0"] <= e < c["e1"] and c["n0"] <= n < c["n1"] for c in cs)
    assert all(inside(q["e"], q["n"]) for e in graph["edges"] for q in e["points"])
    for c in cs:
        d = OUT / "chunks" / c["id"]
        assert {f.name for f in d.iterdir()} == {"world.json", "terrain.r32", "landcover.u8", "footpaths.json", "lanes.json", "barriers.json"}
        w = json.loads((d / "world.json").read_text(encoding="utf-8"))
        t = w["terrain"]
        assert (t["e0"], t["n0"], t["cols"], t["rows"]) == (c["e0"], c["n0"], 251, 251)
        assert (d / "terrain.r32").stat().st_size == 4 * 251 * 251 and (d / "landcover.u8").stat().st_size == 251 * 251
        assert w["origin"] == index["origin"] and not any(r["rideable"] for r in w["roads"])
        lanes = json.loads((d / "lanes.json").read_text(encoding="utf-8"))
        assert set(lanes) == {"oncoming", "bays", "ambient_roads", "edge_oncoming"}


def test_terrain_meets_the_road_heights(graph, index):
    """The road is burned into each chunk's terrain, so the surface under every road point is the road height (except
    over water, where the terrain is pushed under the water surface and the road is a bridge)."""
    grids, water = {}, {}
    for e in graph["edges"]:
        for q in e["points"][::10]:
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
            assert abs(h - q["h"]) <= 0.1, (e["id"], q)


def test_barriers_sit_on_side_streets_off_the_network(graph, index):
    net = MultiLineString([[(q["e"], q["n"]) for q in e["points"]] for e in graph["edges"]])
    bs = [b for c in index["chunks"] for b in json.loads((OUT / "chunks" / c["id"] / "barriers.json").read_text(encoding="utf-8"))["barriers"]]
    assert len(bs) >= 20
    for b in bs:
        assert 4.0 < net.distance(Point(b["e"], b["n"])) <= 22.5, b   # 12 m in from a junction up to 10 m off the road
