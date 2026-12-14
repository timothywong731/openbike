"""Pure audit core. No world data needed."""
import numpy as np

from worldbuild.audit_route import (
    HEADER, Finding, clusters, dedupe, deck_severity, frontage_severity, levels,
    ranked, sunken_severity, tree_radius, way_kind, write_csv, write_md,
)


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
