"""Requests are mocked. The local viewer is independent of the offline product."""
import json
from urllib.parse import urlsplit

import pytest

from worldbuild import london_live as live


def test_lookup_in_primary_checkout_without_disclosing_other_keys(tmp_path, monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    (tmp_path / ".env").write_text('UNRELATED_KEY=x\nGOOGLE_API_KEY="example"\n')
    assert live.api_key(tmp_path / ".git/wt/test") == "example"
    monkeypatch.setenv("GOOGLE_API_KEY", "override")
    assert live.api_key(tmp_path) == "override"


def test_reversed_route_positions_face_against_edge(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "ROUTE_IDS", ("example",))
    points = [dict(e=x, n=0, lat=51.5, lon=x / 10000) for x in range(0, 101, 5)]
    (tmp_path / "graph.json").write_text(json.dumps(dict(edges=[dict(id="e", points=points, roadName="Test")])))
    (tmp_path / "routes.json").write_text(json.dumps([dict(id="example", name="Test", segments=[dict(edge="e", dir=-1)])]))
    stops = live.viewpoints(tmp_path)[0]["points"]
    assert [s["metres"] for s in stops] == [0, 25, 50, 75]
    assert stops[0]["lon"] == .01
    assert all(s["heading"] == 270 for s in stops)


def test_live_url_is_local_and_rounds_metres():
    assert live.live_url("canary-wharf", 1234.6) == "http://127.0.0.1:8769/#route=canary-wharf&m=1235"
    assert live.live_url("richmond", 0, port=9000) == "http://127.0.0.1:9000/#route=richmond&m=0"


def test_viewpoints_default_to_every_route(tmp_path):
    points = [dict(e=x, n=0, lat=51.5, lon=x / 10000) for x in range(0, 101, 5)]
    (tmp_path / "graph.json").write_text(json.dumps(dict(edges=[dict(id="e", points=points, roadName="Test")])))
    (tmp_path / "routes.json").write_text(json.dumps(
        [dict(id=i, name=i, segments=[dict(edge="e", dir=1)]) for i in ("a", "b")]))
    assert live.ROUTE_IDS is None
    assert [r["id"] for r in live.viewpoints(tmp_path)] == ["a", "b"]


@pytest.mark.parametrize("value", ["http://tile.googleapis.com/v1/3dtiles/a", "https://other.example/v1/3dtiles/a",
                                  live.TILES + "/v1/3dtiles/../a", live.TILES + "/v1/3dtiles/%2E%2E/a",
                                  live.TILES + "/v1/3dtiles/a?key=no", live.TILES + "/other",
                                  live.TILES + "/v1/3dtiles/a?session=a&session=b",
                                  live.TILES + "/v1/3dtiles/a?extra=x", live.TILES + "/v1/3dtiles//a",
                                  live.TILES + "/v1/3dtiles/a\nb", live.TILES + "/v1/3dtiles/a%2Fb"])
def test_invalid_tile_urls_are_never_requested(value):
    with pytest.raises(ValueError):
        live.tile_path(value)


def test_tile_session_is_preserved_and_key_stays_server_side(monkeypatch):
    monkeypatch.setattr(live.requests, "get", lambda url, **kwargs: (url, kwargs))
    tile = live.TILES + "/v1/3dtiles/datasets/AB-c_d/test.glb?session=test%2Bvalue"
    url, kwargs = live.service("/tiles", {"url": [tile]}, [], "example")
    assert url == tile.split("?")[0] and urlsplit(url).hostname == "tile.googleapis.com"
    assert kwargs["params"] == {"session": ["test+value"], "key": "example"}
    assert not kwargs["allow_redirects"]


def test_view_types_are_fixed_by_resource():
    assert live.view_type("/street", "/streetview") == "image/jpeg"
    assert live.view_type("/tiles", "/v1/3dtiles/root.json") == "application/json"
    assert live.view_type("/tiles", "/v1/3dtiles/a.glb") == "application/octet-stream"
    assert live.view_type("/places", "/searchNearby") == "application/json"


def test_street_view_heading_wraps_and_unknown_stops_never_trigger_requests(monkeypatch):
    monkeypatch.setattr(live.requests, "get", lambda url, **kwargs: kwargs["params"])
    routes = [dict(points=[dict(heading=270, lat=51.5, lon=0)])]
    params = dict(route=["0"], index=["0"], turn=["180"])
    assert live.service("/street", params, routes, "example")["heading"] == 90
    with pytest.raises(ValueError):
        live.service("/places", dict(params, index=["-1"]), routes, "example")
