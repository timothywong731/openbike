"""Coverage CLI: a straight 1 km edge with 10 m square buildings at known distances (no real world data needed)."""
import json
from types import SimpleNamespace

import pytest

from worldbuild import coverage
from worldbuild.coverage import ROOT

REAL = ROOT / "game/world_data/london_p1"


def _b(bid, x, y, h=10.0):
    return {"id": bid, "name": "", "footprint": [[x, y], [x + 10, y], [x + 10, y + 10], [x, y + 10]],
            "base_h": 0, "height_m": h, "style": "x"}


@pytest.fixture
def world(tmp_path):
    root, area = tmp_path, "t"
    d = root / "game/world_data" / area
    # distances from the edge: osm-1 10 m (named), osm-7 12 m (two chunk files), osm-3 20 m, osm-2 25 m, osm-9 50 m
    b1, b2, b3, b7, b9 = _b("osm-1", 100, 10), _b("osm-2", 600, 25), _b("osm-3", 300, 20), _b("osm-7", 490, 12), _b("osm-9", 700, 50)
    for name, bs in {"0_0": [b1, b3, b7], "1_0": [b2, b7, b9]}.items():
        (d / "chunks" / name).mkdir(parents=True)
        (d / "chunks" / name / "world.json").write_text(json.dumps({"buildings": bs}), encoding="utf-8")
    (d / "graph.json").write_text(json.dumps({"edges": [
        {"id": "e1", "points": [{"e": 0, "n": 0, "h": 0}, {"e": 1000, "n": 0, "h": 0}]}]}), encoding="utf-8")
    (d / "routes.json").write_text(json.dumps([
        {"id": "r", "name": "r", "segments": [{"edge": "e1", "dir": 1}], "lengthM": 1000, "loop": False},
        {"id": "rb", "name": "rb", "segments": [{"edge": "e1", "dir": 1}, {"edge": "e1", "dir": -1}], "lengthM": 2000, "loop": False}]),
        encoding="utf-8")
    facades = {"osm-3": {"street": "High St", "grade": "II*"}}
    (d / "facades.json").write_text(json.dumps({"attribution": [], "buildings": facades, "streets": {}}), encoding="utf-8")
    cs = root / "src/OpenBike.Core/World/NearbySite.cs"
    cs.parent.mkdir(parents=True)
    cs.write_text('"osm-1" => "hero-a",\n"osm-2" => "hero-b",\n', encoding="utf-8")
    (root / "game/assets/models/landmarks").mkdir(parents=True)
    (root / "game/assets/models/landmarks/hero-a.glb").write_bytes(b"glb")
    (root / "tools/worldbuild").mkdir(parents=True)
    (root / "tools/worldbuild/local_types.json").write_text(json.dumps(
        {"districts": [{"name": "t", "box": [250, 0, 350, 100], "families": ["F"], "max_height_m": 22}]}), encoding="utf-8")
    nhle = root / "nhle.geojson"
    nhle.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "MultiPoint", "coordinates": [[495, 17]]},
         "properties": {"ListEntry": 1021941, "Name": "Old Hall", "Grade": "I"}},
        {"type": "Feature", "geometry": {"type": "MultiPoint", "coordinates": [[705, 55]]},   # osm-9, beyond 30 m
         "properties": {"ListEntry": 5, "Name": "Far", "Grade": "II"}}]}), encoding="utf-8")
    return SimpleNamespace(root=root, dir=d, area=area, nhle=nhle, facades=facades,
                           named=coverage.named_ids(root), districts=coverage.load_local_types(root),
                           buildings=[b1, b2, b3, b7])


def test_named_needs_its_glb(world): assert coverage.named_ids(world.root) == {"osm-1": "hero-a"}


def test_the_palaces_replaced_footprints_are_named(world):
    ps = world.root / "src/OpenBike.Core/World/PalaceSite.cs"
    ps.write_text('available && id is "osm-11" or "osm-374945234" or "osm-12";', encoding="utf-8")
    for m in ("buckingham-palace", "victoria-memorial"):
        (world.root / "game/assets/models/landmarks" / f"{m}.glb").write_bytes(b"glb")
    assert coverage.named_ids(world.root) == {"osm-1": "hero-a", "osm-11": "buckingham-palace",
                                              "osm-374945234": "victoria-memorial", "osm-12": "buckingham-palace"}


def test_classify_named_local_generic(world):
    assert [coverage.classify(b, world.facades.get(b["id"]), world.named, world.districts) for b in world.buildings] == \
        ["named", "generic", "local_type", "generic"]          # osm-1, osm-2 (no GLB), osm-3 (in box, fronts a street), osm-7


def test_bands(world):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    # 15 m: osm-1 (10 m) and osm-7 (12 m); 30 m adds osm-3 (20) and osm-2 (25); osm-9 (50) is in neither
    assert (r.near15.total, r.near30.total) == (2, 4)
    assert (r.near30.named, r.near30.local_type, r.near30.generic) == (1, 1, 2)


def test_out_and_back_counts_once(world):
    r, rb = coverage.route_coverage(world.dir, world.root, ["r", "rb"])
    assert rb.near30 == r.near30 and rb.near30.total == 4
    assert rb.built_km == r.built_km


def test_footprint_in_two_chunks_counts_once(world):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert r.near30.generic == 2                                # osm-2 and osm-7 (once)


def test_only_touched_chunks_load(world):
    w = coverage._World(world.dir, world.root)
    w.near(w.swept("r"), 30)
    assert set(w._chunks) == {(i, j) for i in range(-1, 3) for j in (-1, 0)}


def test_footprint_overhanging_its_chunk_is_found(world, monkeypatch):
    # 50 m chunks: osm-8 is stored in chunk 0_1 (N 50..100), whose square lies outside the 30 m buffer (N -30..30),
    # but its footprint reaches down to N 20, 20 m from the edge.
    monkeypatch.setattr(coverage, "CHUNK", 50)
    d = world.root / "game/world_data/o"
    (d / "chunks/0_1").mkdir(parents=True)
    big = _b("osm-8", 100, 20)
    big["footprint"] = [[100, 20], [110, 20], [110, 70], [100, 70]]
    (d / "chunks/0_1/world.json").write_text(json.dumps({"buildings": [big]}), encoding="utf-8")
    for f in ("graph.json", "routes.json"):
        (d / f).write_text((world.dir / f).read_text(encoding="utf-8"), encoding="utf-8")
    r, = coverage.route_coverage(d, world.root, ["r"])
    assert r.near30.total == 1


def test_local_type_respects_height(world):
    b = dict(world.buildings[2], height_m=23)
    assert coverage.classify(b, world.facades["osm-3"], world.named, world.districts) == "generic"


def test_in_box_but_not_in_the_walls_file_is_generic(world):
    assert coverage.classify(world.buildings[2], world.facades["osm-3"], world.named, world.districts, walls={}) == "generic"
    assert coverage.classify(world.buildings[2], world.facades["osm-3"], world.named, world.districts,
                             walls={"osm-3": ["BrickShop"]}) == "generic"      # walls, but none of the district's families


def test_a_family_wall_in_the_walls_file_is_local_type(world):
    b = dict(world.buildings[2], height_m=30)                   # the file, not the box rule's height guard, decides
    assert coverage.classify(b, None, world.named, world.districts, walls={"osm-3": ["BrickShop", "F"]}) == "local_type"
    out = dict(b, footprint=[[200, 20], [210, 20], [210, 30], [200, 30]])
    assert coverage.classify(out, None, world.named, world.districts, walls={"osm-3": ["F"]}) == "generic"   # outside the box


def test_box_rule_uses_the_first_vertex_and_cores_edges(world):
    # LocalDistricts.At(ring[0]): e >= E0 && e < E1 && n > N0 && n < N1. Box [250, 0, 350, 100].
    at = lambda x, y: coverage.classify(dict(_b("osm-5", x, y), footprint=[[x, y], [x - 20, y], [x - 20, y + 10]]),
                                        {"street": "S"}, {}, world.districts)
    assert [at(250, 20), at(350, 20), at(300, 0), at(260, 50)] == ["local_type", "generic", "generic", "local_type"]


def test_walls_file_is_read_and_warns_once_when_absent(world, capsys):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert r.near30.local_type == 1 and capsys.readouterr().err.count("OPENBIKE_WRITE_LOCAL_WALLS=1") == 1
    f = world.root / "build/coverage" / f"{world.area}_local_walls.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"osm-2": ["F"]}), encoding="utf-8")           # osm-3 absent; osm-2 outside the box
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert r.near30.local_type == 0 and capsys.readouterr().err == ""


def test_built_km_and_rates(world):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert (r.built_km, r.named_models, r.per_km, r.share30) == (1.0, 1, 1.0, 0.5)


def test_cli_json(world, capsys):
    coverage.main(["--area", world.area, "--route", "r", "--json"], root=world.root)
    assert json.loads(capsys.readouterr().out)[0]["route"] == "r"


def test_only_chunks_near_the_line_load(world):
    # a diagonal edge: chunk 2_0 (E 1000..1500, N 0..500) is inside the route's padded bounds but 500 m from the line
    d = world.dir
    (d / "graph.json").write_text(json.dumps({"edges": [
        {"id": "e1", "points": [{"e": 0, "n": 0, "h": 0}, {"e": 1000, "n": 1000, "h": 0}]}]}), encoding="utf-8")
    w = coverage._World(d, world.root)
    w.near(w.swept("r"), 30)
    assert (0, 0) in w._chunks and (1, 1) in w._chunks and (2, 0) not in w._chunks and (0, 2) not in w._chunks


def test_cli_json_has_all_row(world, capsys):
    coverage.main(["--area", world.area, "--json"], root=world.root)
    rows = json.loads(capsys.readouterr().out)
    assert [r["route"] for r in rows] == ["r", "rb", "ALL"]
    assert rows[2]["near30"]["total"] == 4 and rows[2]["named_models"] == 1


def test_cli_table_has_all_row(world, capsys):
    assert coverage.main(["--area", world.area], root=world.root) == 0
    assert "ALL (unique footprints)" in capsys.readouterr().out


def test_candidates_from_tags_and_nhle(world):                  # osm-3 tagged II*; osm-7 holds a fixture NHLE point (grade I)
    got = coverage.candidates(world.dir, "r", world.nhle)
    assert [(c.id, c.grade) for c in got] == [("osm-3", "II*"), ("osm-7", "I")]
    assert got[1].nhle == "1021941" and got[1].name == "Old Hall"
    assert [c.id for c in coverage.candidates(world.dir, "r", None)] == ["osm-3"]


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_real_baseline(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["albert-bridge"])}["albert-bridge"]
    # 2026-12-14 after the albert-bridge wave (before: 5 named, 0 local, 4 models); each wave updates these figures (named:
    # other waves add landmarks on its streets). local_type: 370 from the written walls, 650 by the box rule without them.
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 1326 -> 1342
    assert r.near30.total == 1350 and r.near30.named >= 28 and r.near30.local_type >= 370 and r.named_models >= 27


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_real_richmond(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["richmond"])}["richmond"]
    # W5 richmond, 2026-12-14: 3 named footprints within 30 m before the wave, 11 after (eight new landmarks). 658 since the
    # 1.4 rebuild: Chiswick Place (osm-44689348) is now 29.5 m off, as Chiswick High Road is measured with the Acton rides
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 658 -> 692
    assert r.near30.total == 695 and r.near30.named >= 11


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_real_acton_west(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["acton-kew-bridge", "acton-hammersmith"])}
    # W5 acton-west, 2026-12-14: five landmark models
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: acton-kew-bridge 322 -> 366, acton-hammersmith 728 -> 818
    assert r["acton-kew-bridge"].near30.total == 366 and r["acton-kew-bridge"].near30.named >= 5
    assert r["acton-hammersmith"].near30.total == 818 and r["acton-hammersmith"].near30.named >= 5


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_barnes_meets_the_w5_targets(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["barnes"])}["barnes"]
    # W5 barnes (2026-12-14): 12 named and 351 local of 724 at 30 m, 11 models on 7.3 built km
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 724 -> 730
    assert r.near30.total == 744 and r.near30.named >= 12 and r.per_km >= 1.0 and r.share30 >= 0.10


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_ealing_meets_the_w5_targets(survey_world):
    route = "ealing-broadway-trafalgar-square"
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, [route])}[route]
    # W5 ealing (2026-12-14): 15 named at 30 m and 10 models (0.86/km) before, 28 named and 21 models on 11.6 built km after
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 900 -> 927
    assert r.near30.total == 930 and r.near30.named >= 38 and r.per_km >= 1.0 and r.share30 >= 0.10


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_albert_hall_meets_the_w5_targets(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["albert-hall"])}["albert-hall"]
    # W5 albert-hall (2026-12-14), at 30 m on 10.8 built km: before, 10 named and 20 local of 712, 5 models (0.46/km, 4.2 %);
    # after, 21 named and 292 local, 16 models (1.48/km, 44.0 %)
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 712 -> 797
    assert r.near30.total == 808 and r.near30.named >= 21 and r.per_km >= 1.0 and r.share30 >= 0.10


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_chelsea_bridge_palace_meets_the_w5_targets(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["chelsea-bridge-palace"])}["chelsea-bridge-palace"]
    # W5 chelsea-bridge-palace (2026-12-14): 0 named and 0 local of 245 at 30 m before; 10 named and 142 local after,
    # 9 models (eight new plus the Palace) on 5.0 built km
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 245 -> 252
    # The Victoria T-junction removes the Grosvenor Gardens detour and 28 adjacent plots.
    assert r.near30.total == 224 and r.near30.named >= 10 and r.per_km >= 1.0 and r.share30 >= 0.10


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_palace_limehouse_meets_the_w5_targets(survey_world):
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, ["palace-limehouse"])}["palace-limehouse"]
    # W5 palace-limehouse (2026-12-14): 7 named and 0 local of 447 at 30 m and 5 models before; 17 named, 109 local and
    # 15 models after on 8.7 built km. The 1.4 world rebuild keeps CLIPPED_KEEP's seven Cable Street and Shadwell buildings
    # (St Mary's and Cable Street Studios among them): 20 named and 111 local of 454, 18 models.
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 454 -> 466
    # The new split on Victoria Embankment brings osm-1467972278 within 30 m here and on royal-exchange.
    # 1.7.3 moves Cannon Street station (osm-140208745) from solid footprints into ride-through arches.
    assert r.near30.total == 469 and r.near30.named >= 27 and r.per_km >= 1.0 and r.share30 >= 0.10


@pytest.mark.skipif(not (REAL / "routes.json").exists(),
                    reason="game/world_data not built")
def test_palace_tottenham_court_road_meets_the_w5_targets(survey_world):
    rid = "palace-tottenham-court-road"
    r = {c.route: c for c in coverage.route_coverage(survey_world, ROOT, [rid])}[rid]
    # W5 palace-tottenham-court-road (2026-12-14): 23 named and 75 local of 252 at 30 m (38.9%), 22 models on 3.3 built km
    # 1.4 footprint infill (OS OpenMap Local plots where OSM has none) adds footprints within 30 m: 252 -> 253
    assert r.near30.total == 258 and r.near30.named >= 36 and r.per_km >= 1.0 and r.share30 >= 0.10


# footprints within 15 m and 30 m per route, from the 2026-12-14 baseline script (parse every chunk, buffer, intersect). After the
# 1.4 rebuild the five rides 1.4 re-routes by the Victoria Memorial junction (docs/releases/1.4.md) count their new courses (before:
# canary-wharf (492, 739), royal-exchange (547, 836), blackfriars (139, 243), tower-bridge (251, 357), inner-circle (278, 504)), and
# richmond gains Chiswick Place at 29.5 m (test_real_richmond; before (366, 657)).
LM_BASELINE = {   # 1.4 footprint infill: every route gains the OS OpenMap Local plots OSM lacks (before, in the order below: (20, 66),
    # (12, 30), (129, 225), (4, 10), (525, 900), (242, 423), (499, 745), (527, 820), (141, 243), (231, 341), (443, 712), (366, 658),
    # (372, 724), (874, 1326), (264, 484))
    "west-london-city": (869, 1375), "canary-wharf-hyde-park": (273, 504),
    "waterloo-oxford-circus": (92, 154), "richmond-park-loop": (1, 5),
    "regents-park-outer-circle": (22, 69), "hyde-park-loop": (13, 32), "regents-hyde-park": (132, 230),
    "hyde-park-corner-charing-cross": (7, 13), "ealing-broadway-trafalgar-square": (541, 930),
    "trafalgar-three-parks": (245, 427), "canary-wharf": (509, 761), "royal-exchange": (524, 822),
    "blackfriars": (131, 226), "tower-bridge": (233, 349), "albert-hall": (496, 808), "richmond": (376, 695),
    "barnes": (388, 744), "albert-bridge": (882, 1350), "inner-circle": (266, 490)}
# 1.6.2: tower-bridge 343 -> 342 at 30 m: south-bank-bank rides London Bridge, so OSM way 658688686 (a one-level footprint under its
# south end, across the carriageway) is no longer drawn.
# 1.7.3: Tower Bridge now passes osm-445072785. Canary Wharf and Royal Exchange lose the solid station
# footprint in both bands, as on palace-limehouse above.
# 1.8.1 remeasures the 15 m and 30 m bands along the new approaches and Trafalgar circle.
# 1.8 adds the four new presets and remeasures surveys round Wellington Arch, Hammersmith and Victoria.
# 1.7.5 measures the clockwise circuits at Charing Cross, Parliament and Waterloo and the direct West End links.


@pytest.mark.skipif(not (REAL / "routes.json").exists(), reason="game/world_data not built")
def test_every_route_matches_the_baseline_script(survey_world):
    got = {r.route: (r.near15.total, r.near30.total) for r in coverage.route_coverage(survey_world, ROOT, list(LM_BASELINE))}
    assert got == LM_BASELINE                                   # only the baseline's routes: later waves add routes
