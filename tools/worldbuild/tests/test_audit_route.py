"""Pure audit core (no world data), then the acceptance sites (skipped without the world and the raw cache)."""
import math

import numpy as np
import pytest

from worldbuild.audit_route import (
    ACCEPTED, HEADER, RAW, ROOT, Finding, audit, clusters, dedupe, deck_severity, frontage_severity, levels, main,
    ranked, resolve, sunken_severity, tree_radius, way_kind, write_csv, write_md,
)
from shapely.geometry import box

WORLD = ROOT / "game/world_data/london_p1"
needs_data = pytest.mark.skipif(
    not ((WORLD / "graph.json").exists() and any((RAW / "lidar/dsm").glob("*.tif"))
         and (RAW / "osm_london_p1_nine.json").exists()),
    reason="needs game/world_data/london_p1 and the raw LiDAR/OSM cache")


def _block(n, rise, flat=True, masked=False):
    gx, gy = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    xy = np.column_stack([gx.ravel(), gy.ravel()])
    k = n * n
    return xy, np.full(k, rise, float), np.full(k, flat), np.full(k, masked)


def test_levels_parse_lists_and_garbage():
    assert levels("1") == [1]; assert levels("-1;0") == [-1, 0]; assert levels("-1,-4") == [-1, -4]
    assert levels(None) == [] and levels("roof") == []


def test_way_kind_covered_bridge_vs_indoor():
    assert way_kind({"highway": "footway", "bridge": "yes", "covered": "yes", "layer": "1"}) == "deck"
    assert way_kind({"highway": "footway", "indoor": "yes", "covered": "yes", "layer": "-1"}) is None
    assert way_kind({"highway": "footway", "layer": "-1", "tunnel": "yes"}) is None
    assert way_kind({"highway": "steps", "level": "0;1", "bridge": "yes"}) == "deck"
    assert way_kind({"highway": "pedestrian", "area": "yes", "level": "0"}) == "sunken"
    assert way_kind({"highway": "primary"}) is None
    assert way_kind({"highway": "footway", "tunnel": "no", "bridge": "no", "layer": "x"}) == "sunken"
    assert way_kind({"highway": "footway", "layer": "2"}) == "deck"
    assert way_kind({"highway": "footway", "level": "1;2"}) == "deck"


def test_severity_cuts():
    assert deck_severity(2.4) == 0 and deck_severity(2.5) == 1 and deck_severity(3.5) == 2 and deck_severity(7.1) == 3
    assert sunken_severity(5.0) == 3 and frontage_severity(399) == 2 and frontage_severity(60) == 1
    assert sunken_severity(2.4) == 0 and frontage_severity(400) == 3 and frontage_severity(150) == 2


def test_nan_height_never_flags():
    assert deck_severity(float("nan")) == 0 == sunken_severity(float("nan"))


def test_tree_radius_clamped():
    assert tree_radius(1.0) == 2.0 and tree_radius(10.0) == 3.0 and tree_radius(100.0) == 8.0


def test_cluster_needs_area_flatness_and_no_mask():
    xy, rise, flat, masked = _block(10, 8.0)
    found = clusters(xy, rise, flat, masked)
    assert len(found) == 1
    assert abs(found[0]["area"] - 100.0) < 1e-6 and found[0]["max_rise"] == 8.0
    assert np.allclose(found[0]["centroid"], (5.0, 5.0))
    assert clusters(*_block(10, 8.0, masked=True)) == []
    assert clusters(*_block(10, 8.0, flat=False)) == []
    assert clusters(*_block(5, 8.0)) == []


def test_nan_cells_are_never_tall():
    assert clusters(*_block(10, np.nan)) == []


def test_findings_dedupe_by_key():
    a = Finding("r", 100, 1, 1, "deck", 2, "x", "way-7", 3.0); b = Finding("r", 900, 1, 1, "deck", 3, "x", "way-7", 6.0)
    assert dedupe([a, b]) == [b]
    c = Finding("r", 50, 1, 1, "deck", 3, "x", "way-7", 6.0)
    assert dedupe([b, c]) == [c]


def test_ranked_order():
    a = Finding("r", 5, 0, 0, "deck", 2, "x", "a", 9.0); b = Finding("r", 7, 0, 0, "deck", 3, "x", "b", 1.0)
    c = Finding("r", 6, 0, 0, "deck", 3, "x", "c", 4.0)
    assert ranked([a, b, c]) == [c, b, a]


def test_ranked_interleaves_kinds_within_a_severity():
    big = Finding("r", 900, 0, 0, "empty_frontage", 3, "x", "c1", 5000.0)
    mid = Finding("r", 100, 0, 0, "empty_frontage", 3, "x", "c2", 800.0)
    deck = Finding("r", 500, 0, 0, "deck", 3, "x", "w1", 6.0)
    low = Finding("r", 10, 0, 0, "deck", 2, "x", "w2", 9.0)
    assert ranked([big, mid, deck, low]) == [deck, big, mid, low]


def test_md_top_lists_one_finding_of_a_kind_per_spot(tmp_path):
    a = Finding("r", 10, 0, 0, "sunken", 3, "a", "way-1", 7.6)
    b = Finding("r", 12, 5, 0, "sunken", 3, "b", "way-2", 7.4)     # 5 m from a: the same spot
    c = Finding("r", 12, 5, 0, "deck", 3, "c", "way-3", 9.0)       # another kind there is listed
    d = Finding("r", 90, 30, 0, "sunken", 3, "d", "way-4", 6.0)    # 30 m away is another spot
    write_md(tmp_path / "r.md", "r", [a, b, c, d], lambda r, m: "u")
    md = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert "- sunken s3: 3" in md
    assert [line[line.index("): ") + 3] for line in md.splitlines() if line.startswith("- **")] == ["a", "c", "d"]


def test_writers_follow_contract(tmp_path):
    f = Finding("r", 12.34, 5.0, 6.0, "sunken", 3, "drop 5.0 m", "way-1", 5.0)
    live = lambda r, m: f"u{m}"
    write_csv(tmp_path / "r.csv", [f], live)
    lines = (tmp_path / "r.csv").read_text().splitlines()
    assert lines[0] == ",".join(HEADER)
    assert lines[1] == "r,12.3,5.0,6.0,sunken,3,drop 5.0 m,u12.34"
    write_md(tmp_path / "r.md", "r", [f], live)
    md = (tmp_path / "r.md").read_text()
    assert "[look](u12.34)" in md
    assert "Google views are a look-only check. Take every shape and height from OSM and LiDAR." in md
    assert "- **sunken s3** at 12.3 m (E 5.0, N 6.0): drop 5.0 m. [look](u12.34)" in md


LEVELS = {"decks": [{"id": "osm-1", "line": [[0, 0], [40, 0]], "top": [9, 9], "width": 3.0, "parapet": "steel"}],
          "stairs": [{"id": "osm-2", "line": [[100, 0, 5], [100, 10, 8]], "width": 2.0}],
          "sunken": [{"id": "osm-3", "ring": [[200, 0], [220, 0], [220, 20], [200, 20]], "floor": 4, "street": 9, "edge": "wall"}]}


def _f(kind, e, n, wid, route="r", h=float("nan")):
    return Finding(route, 0, e, n, kind, 2, "x", f"way-{wid}", 4.0, h)


HERO = {"adams": box(250, 0, 300, 10)}


def test_findings_levels_json_draws_are_resolved():
    drawn = [_f("deck", 500, 500, 1), _f("sunken", 500, 500, 2),        # by id: the deck, and a stair way the audit saw as sunken
             _f("deck", 20, 2.5, 9, h=9.8), _f("sunken", 210, 10, 9, h=4.5),   # by spot, at its level: off the deck's line, in the ring
             _f("sunken", 100, 5, 9, h=6.0),                              # in a stair's buffer, inside its 5-8 m range
             _f("sunken", 302, 5, 9)]                                     # 2 m outside a hero outline: the hero builds both kinds
    kept = [_f("deck", 20, 4, 9, h=9), _f("sunken", 303.5, 5, 9), _f("empty_frontage", 210, 10, 9)]
    out, acc, by = resolve(drawn + kept, LEVELS, HERO, [])
    assert out == kept and acc == [] and [b for _, b in by] == ["osm-1", "osm-2", "osm-1 (spot)", "osm-3 (spot)", "osm-2 (spot)",
                                                                 "hero adams"]
    assert resolve(drawn, None, {}, [])[0] == drawn                      # no levels.json: nothing drawn
    assert resolve([_f("deck", 500, 500, 2)], {"stairs": [{"id": "osm-2.1", "line": [[0, 0, 1], [0, 9, 4]], "width": 2}]},
                   {}, [])[2][0][1] == "osm-2"                            # a flight of a split way is that way


def test_a_spot_in_another_kinds_structure_is_not_drawn():
    # A layer -2 escalator 4 m under the street whose spot falls in a deck's buffer (osm-1323674956 under deck osm-1411160470), and a
    # deck finding inside a sunken ring: neither is drawn by the other kind.
    assert resolve([_f("sunken", 20, 1, 9, h=9.0), _f("deck", 210, 10, 9, h=4.0)], LEVELS, {}, [])[2] == []


def test_a_spot_at_another_level_is_not_drawn():
    # Waterloo Bridge's east cycleway (DSM 14.7) at a spot in its west sidewalk's deck whose top there is 11.8: not drawn by it.
    lv = {"decks": [{"id": "osm-7", "line": [[0, 0], [40, 0]], "top": [11.8, 11.8], "width": 3.0, "parapet": "steel"}]}
    assert resolve([_f("deck", 20, 1, 9, h=14.7)], lv, {}, [])[2] == []
    assert len(resolve([_f("deck", 20, 1, 9, h=12.9)], lv, {}, [])[2]) == 1          # 1.1 m off: its level
    assert resolve([_f("deck", 20, 1, 9)], lv, {}, [])[2] == []                       # no level known: id matches only


def test_accepted_rows_move_to_the_md_section(tmp_path):
    a, b, c, d = _f("deck", 0, 0, 7), _f("sunken", 50, 50, 8), _f("sunken", 50, 50, 8, route="other"), _f("deck", 90, 0, 6)
    accepted = [{"route": "r", "kind": "deck", "osm": 7, "reason": "DSM lift is a canopy"},
                {"route": "r", "kind": "sunken", "e": 53, "n": 53, "reason": "the slope to the lake"}]
    out, acc, _ = resolve([a, b, c, d], None, {}, accepted)
    assert out == [c, d] and acc == [(a, "DSM lift is a canopy"), (b, "the slope to the lake")]
    drawn = [(_f("deck", 1, 1, 5), "osm-5"), (_f("deck", 2, 2, 6), "osm-1 (spot)")]
    write_md(tmp_path / "r.md", "r", out, lambda r, m: "u", acc, drawn)
    md = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert "2 deck and sunken findings are drawn" in md and "Drawn by osm-1 (spot)." in md and "Drawn by osm-5" not in md
    accepted_part = md.split("## Accepted")[1]
    assert "DSM lift is a canopy" in accepted_part and "the slope to the lake" in accepted_part


def test_the_accepted_list_is_well_formed():
    import json
    rows = json.loads(ACCEPTED.read_bytes())
    for a in rows:
        assert a["kind"] in ("deck", "sunken") and len(a["reason"]) > 40 and ("osm" in a or {"e", "n"} <= a.keys()), a
    assert len({(a["route"], a["kind"], a.get("osm"), a.get("e"), a.get("n")) for a in rows}) == len(rows)


CANADA_MID = (537583.0, 180341.0)     # between One Canada Square (OSM way 5986754, centroid 537550,180304)
                                      # and 5 Canada Square (way 175512094, centroid 537617,180378)
ADAMS_PLAZA_WAY = 342133421           # highway=pedestrian area, level 0; DTM 6.3, deck streets ~11.3
ADAMS_BRIDGE_WAY = 704503449          # bridge=yes covered=yes layer 1; DSM 13.3 over game ground 6.2 (2026-12-14 probe)


@pytest.fixture(scope="module")
def cw(survey_world):
    return audit("canary-wharf", world=survey_world)


@needs_data
def test_deck_between_one_and_five_canada_square(cw):
    assert any(f.kind == "deck" and math.dist((f.e, f.n), CANADA_MID) <= 30 for f in cw)


@needs_data
def test_adams_plaza_bridge_is_a_deck(cw):
    assert any(f.kind == "deck" and f.key == f"way-{ADAMS_BRIDGE_WAY}" and f.severity >= 2 for f in cw)


@needs_data
def test_adams_plaza_is_sunken(cw):
    assert any(f.kind == "sunken" and f.key == f"way-{ADAMS_PLAZA_WAY}" for f in cw)


@needs_data
def test_cable_street_shadwell_has_empty_frontage(cw):
    assert any(f.kind == "empty_frontage" and 535000 <= f.e <= 535800 and 180600 <= f.n <= 181000 for f in cw)


@pytest.fixture(scope="module")
def hp(survey_world):
    return audit("hyde-park-loop", world=survey_world)


@needs_data
def test_hyde_park_canopy_is_not_missing_buildings(hp):
    assert not [f for f in hp if f.kind == "empty_frontage" and f.severity == 3]


SERPENTINE_BRIDGE_WAYS = (574792157, 174625711)   # the cycleway and footway on the bridge the game raises


@needs_data
def test_the_games_raised_roads_are_drawn(hp):
    assert not [f for f in hp if f.kind == "deck" and f.key in {f"way-{w}" for w in SERPENTINE_BRIDGE_WAYS}]


@pytest.mark.skipif(not (WORLD / "routes.json").exists(), reason="needs game/world_data/london_p1/routes.json")
def test_unknown_route_lists_ids():
    with pytest.raises(SystemExit, match="routes: .*canary-wharf"):
        main(["no-such-route"])
    assert not (ROOT / "build/audit/no-such-route.csv").exists()
    assert not (ROOT / "build/audit/no-such-route.md").exists()


ADMIRALTY_ARCH = (529967.8, 180310.3)   # chunk arch osm-17074208, about 90 m across


@needs_data
def test_the_games_arches_are_drawn(survey_world):
    assert not [f for f in audit("trafalgar-three-parks", world=survey_world)
                if f.kind == "empty_frontage" and f.severity == 3 and math.dist((f.e, f.n), ADMIRALTY_ARCH) <= 60]


RICHMOND_TERRACE_STEPS = 91030900   # Terrace Gardens steps on the hillside: the street is above them, the slope is not a pit


@needs_data
def test_slope_only_sunken_is_demoted(survey_world):
    f, = [f for f in audit("richmond", world=survey_world) if f.key == f"way-{RICHMOND_TERRACE_STEPS}"]
    assert f.kind == "sunken" and f.severity == 1 and f.detail.endswith("(slope)")
