import json

import pytest

from worldbuild import osm


def test_london_layers_include_west_and_keep_original_at_seams(tmp_path):
    original = {"type": "way", "id": 1, "tags": {"name": "original"}}
    duplicate = {"type": "way", "id": 1, "tags": {"name": "updated"}}
    tree = {"type": "node", "id": 1}
    for suffix, elements in [("", [original]), ("_west", [duplicate, tree]), ("_nine", [])]:
        (tmp_path / f"osm_london_p1{suffix}_features.json").write_text(json.dumps({"elements": elements}))
    assert osm.fetch_area("london_p1", None, tmp_path, "_features")["elements"] == [original, tree]


def test_a_rides_tile_region_needs_its_tiles_before_its_layers(tmp_path):
    for suffix in ("", "_west"):
        (tmp_path / f"osm_london_p1{suffix}_street.json").write_text(json.dumps({"elements": []}))
    with pytest.raises(RuntimeError, match="run build_area london_p1 first"):
        osm.fetch_area("london_p1", None, tmp_path, "_street")


def test_incomplete_overpass_reply_is_not_cached(tmp_path, monkeypatch):
    class Incomplete:
        def json(self):
            return {"elements": [], "remark": "runtime error: Query timed out"}

    monkeypatch.setattr(osm.net, "request", lambda *a, **kw: Incomplete())
    path = tmp_path / "roads.json"
    with pytest.raises(RuntimeError, match="Query timed out"):
        osm.fetch((517000, 179000, 525500, 182000), path)
    assert not path.exists()
