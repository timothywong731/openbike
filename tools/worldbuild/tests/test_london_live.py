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
    monkeypatch.setattr(live, "NINE", ["example"])
    points = [dict(e=x, n=0, lat=51.5, lon=x / 10000) for x in range(0, 101, 5)]
    (tmp_path / "graph.json").write_text(json.dumps(dict(edges=[dict(id="e", points=points, roadName="Test")])))
    (tmp_path / "routes.json").write_text(json.dumps([dict(id="example", name="Test", segments=[dict(edge="e", dir=-1)])]))
    stops = live.viewpoints(tmp_path)[0]["points"]
    assert [s["metres"] for s in stops] == [0, 25, 50, 75]
    assert stops[0]["lon"] == .01
    assert all(s["heading"] == 270 for s in stops)


@pytest.mark.parametrize("value", ["http://tile.googleapis.com/v1/3dtiles/a", "https://other.example/v1/3dtiles/a",
                                  live.TILES + "/v1/3dtiles/../a", live.TILES + "/v1/3dtiles/%2E%2E/a",
                                  live.TILES + "/v1/3dtiles/a?key=no", live.TILES + "/other"])
def test_invalid_tile_urls_are_never_requested(value):
    with pytest.raises(ValueError):
        live.tile_path(value)


def test_tile_session_is_preserved_and_key_stays_server_side(monkeypatch):
    monkeypatch.setattr(live.requests, "get", lambda url, **kwargs: (url, kwargs))
    tile = live.TILES + "/v1/3dtiles/datasets/test.glb?session=test"
    url, kwargs = live.service("/tiles", {"url": [tile]}, [], "example")
    assert url == tile and urlsplit(url).hostname == "tile.googleapis.com"
    assert kwargs["params"] == {"key": "example"}
    assert not kwargs["allow_redirects"]


def test_street_view_heading_wraps_and_unknown_stops_never_trigger_requests(monkeypatch):
    monkeypatch.setattr(live.requests, "get", lambda url, **kwargs: kwargs["params"])
    routes = [dict(points=[dict(heading=270, lat=51.5, lon=0)])]
    params = dict(route=["0"], index=["0"], turn=["180"])
    assert live.service("/street", params, routes, "example")["heading"] == 90
    with pytest.raises(ValueError):
        live.service("/places", dict(params, index=["-1"]), routes, "example")
