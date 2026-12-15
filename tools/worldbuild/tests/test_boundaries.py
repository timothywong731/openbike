"""boundaries.json (furniture 1.4): OSM barrier typing, gaps at roads and gates, R-FRONT and works hoardings."""
from shapely.geometry import LineString, box

from worldbuild import boundaries as bd
from worldbuild.geo import bng_to_wgs84

E0, N0 = 529000.0, 180000.0


def _ll(e, n):
    return dict(zip(("lat", "lon"), bng_to_wgs84(e, n)))


def _way(i, tags, pts, nodes=()):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts], "nodes": list(nodes)}


def test_osm_barriers_are_typed_from_their_tags():
    t = lambda **tags: bd.osm_type(tags)
    assert t(barrier="fence") == ("iron-rail", 0.0), "untyped: London's iron railing, the type's own height"
    assert t(barrier="fence", fence_type="railing", height="1.4") == ("iron-rail", 1.4)
    assert t(barrier="fence", fence_type="wood")[0] == "fence-closeboard"
    assert t(barrier="fence", fence_type="chain_link")[0] == "fence-chainlink"
    assert t(barrier="fence", fence_type="palisade")[0] == "fence-palisade"
    assert t(barrier="fence", fence_type="metal", height="2.4")[0] == "fence-weldmesh"
    assert t(barrier="fence", fence_type="hoarding")[0] == "heras-panel"
    assert t(barrier="wall")[0] == "dwarf-wall" and t(barrier="wall", height="0.9") == ("dwarf-wall", 0.9)
    assert t(barrier="wall", height="2.5")[0] == "brick-wall-tall" and t(barrier="wall", wall="brick")[0] == "brick-wall-tall"
    assert t(barrier="wall", wall="seawall")[0] == "stone-parapet" and t(barrier="retaining_wall")[0] == "stone-parapet"
    assert t(barrier="hedge")[0] == "hedge" and t(barrier="guard_rail")[0] == "guard-rail-osm"


def test_a_run_is_gapped_where_it_crosses_a_road_and_at_its_gates():
    road = (LineString([(E0 + 50, N0 - 50), (E0 + 50, N0 + 50)]), 3.0)
    ridden = (LineString([(E0 + 150, N0 - 50), (E0 + 150, N0 + 50)]), 1.5)
    clear = bd.Clear([road], [ridden], gates=[(E0 + 100, N0, 1.2)])
    gaps = clear.gaps([(E0, N0), (E0 + 200, N0)])
    assert len(gaps) == 3
    (a0, a1), (g0, g1), (r0, r1) = gaps
    assert abs(a0 - (50 - 3.3)) < 0.6 and abs(a1 - (50 + 3.3)) < 0.6, "the carriageway and CLEAR_M either side"
    assert abs(g0 - 99.4) < 0.01 and abs(g1 - 100.6) < 0.01, "the gate's width"
    assert abs(r0 - (150 - 2.2)) < 0.6 and abs(r1 - (150 + 2.2)) < 0.6, "a narrow ridden path: at least the lane rule's 1.9 m + 0.3"


def _terrace(n=6, depth=6.0, w=6.0, e_front=None):
    """n houses on the west side of a north-south edge along e = E0 (half width 4), fronts depth m behind the kerb."""
    x1 = e_front if e_front is not None else E0 - 4 - depth
    return [(f"osm-{k}", box(x1 - 10, N0 + k * w, x1, N0 + (k + 1) * w), 9.0) for k in range(n)]


EDGE = [("e1", [(E0, N0 - 20), (E0, N0 + 80)], 4.0)]


def test_r_front_runs_along_the_back_of_the_footway_with_piers_and_gates():
    runs = bd.front_runs(EDGE, _terrace(), {f"osm-{k}": {"building": "terrace"} for k in range(6)})
    assert runs, "a terrace 6 m behind the kerb has front gardens"
    for r in runs:
        assert r["src"] == "rule:front" and r["h"] == 0.0 and r["t"] in {t for t, _ in bd.FRONT_TYPES}
        assert all(abs(q[0] - (E0 - 4 - bd.FOOTWAY_M)) < 0.01 for q in r["pts"]), "kerb + footway, on the houses' side"
        length = abs(r["pts"][-1][1] - r["pts"][0][1])
        assert r["piers"][0] == 0 and abs(r["piers"][-1] - length) < 0.01
        assert all(abs((b - a) - bd.GATE_M) < 0.01 for a, b in r["gaps"]), "one gate gap per plot"
    plots = sum(len(r["piers"]) - 1 for r in runs)
    assert 4 <= plots <= 6, "most plots walled, the odd one open"
    assert runs == bd.front_runs(EDGE, _terrace(), {f"osm-{k}": {"building": "terrace"} for k in range(6)}), "seeded: the same every build"


def test_r_front_keeps_off_shops_blocks_tight_fronts_osm_runs_and_lowered_kerbs():
    homes = {f"osm-{k}": {"building": "house"} for k in range(6)}
    assert not bd.front_runs(EDGE, _terrace(), {f"osm-{k}": {"building": "retail"} for k in range(6)})
    assert not bd.front_runs(EDGE, [(i, g, 30.0) for i, g, _ in _terrace()], homes), "a tall block is no house"
    assert not bd.front_runs(EDGE, _terrace(depth=1.0), homes), "fronting the footway: no garden"
    assert not bd.front_runs(EDGE, _terrace(depth=20.0), homes), "set far back: not a front garden"
    osm = [LineString([(E0 - 6, N0 - 5), (E0 - 6, N0 + 50)])]
    assert not bd.front_runs(EDGE, _terrace(), homes, osm_lines=osm), "OSM's own railing wins"
    open_ = bd.front_runs(EDGE, _terrace(), homes, lowered=[(E0 - 4, N0 + 6 * k + 3) for k in range(6)])
    assert not open_, "a lowered kerb before every plot: all paved for parking"
    other = [LineString([(E0 - 40, N0 - 20), (E0 - 40, N0 + 80)])]   # a street right behind the houses' backs
    backs = [(i, box(E0 - 39, g.bounds[1], E0 - 30, g.bounds[3]), 9.0) for i, g, _ in _terrace()]
    assert not bd.front_runs(EDGE, backs, homes, roads=other), "they face the other street"


def test_works_hoarding_runs_along_the_road_facing_edges_only():
    site = box(E0 + 6, N0, E0 + 60, N0 + 40)
    ridden = [(LineString([(E0, N0 - 50), (E0, N0 + 90)]), 3.0)]
    runs = bd.works_runs([(5, site)], ridden)
    assert runs and all(r["t"] == "heras-panel" and r["src"] == "osm/way/5" for r in runs)
    assert all(q[0] <= E0 + 36.01 for r in runs for q in r["pts"]), "only within 30 m of the road"


def test_build_types_osm_runs_and_adds_rule_runs():
    graph = {"edges": [{"id": "e1", "widthM": 8.0, "points": [{"e": E0, "n": N0 - 20}, {"e": E0, "n": N0 + 80}]}]}
    roads = {"elements": []}
    furniture = {"elements": [_way(1, {"barrier": "wall", "wall": "brick"}, [(E0 + 8, N0), (E0 + 8, N0 + 40)]),
                              _way(2, {"barrier": "hedge"}, [(E0 + 12, N0), (E0 + 12, N0 + 40)]),
                              _way(3, {"barrier": "fence"}, [(E0 - 10, N0 + 70), (E0 + 10, N0 + 70)]),   # across the ridden road
                              _way(4, {"barrier": "fence"}, [(E0 + 500, N0), (E0 + 500, N0 + 40)])]}       # far away
    d = bd.build(graph, roads, furniture, _terrace(), {f"osm-{k}": {"building": "terrace"} for k in range(6)})
    by = {r["src"]: r for r in d["runs"]}
    assert by["osm/way/1"]["t"] == "brick-wall-tall" and by["osm/way/2"]["t"] == "hedge" and "osm/way/4" not in by
    (a, b), = by["osm/way/3"]["gaps"]
    assert a < 10 - 4 and b > 10 + 4, "cut where it crosses the carriageway"
    assert any(r["src"] == "rule:front" for r in d["runs"]) and d["counts"]["hedge"] == 40
