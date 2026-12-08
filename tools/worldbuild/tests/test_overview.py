import json

import pytest
from shapely.geometry import LineString, Point, Polygon

from worldbuild import overview as ov


def _geom(pts):
    from worldbuild.geo import bng_to_wgs84
    out = []
    for e, n in pts:
        la, lo = bng_to_wgs84(e, n)
        out.append({"lat": la, "lon": lo})
    return out


def _closed(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h), (x0, y0)]


def _way(i, tags, pts):
    return {"type": "way", "id": i, "tags": tags, "geometry": _geom(pts)}


NET = {"nodes": [{"e": 527000, "n": 180000}, {"e": 530000, "n": 183000}],
       "edges": [{"points": [{"e": 526500, "n": 179800}, {"e": 530100, "n": 183200}]}]}


def _osm():
    wiggle = [(527000 + i * 10, 181000 + (3 if i % 2 else 0)) for i in range(200)]
    return {"elements": [
        _way(1, {"leisure": "park", "name": "Big Park"}, _closed(527000, 181000, 800, 800)),
        _way(2, {"leisure": "park", "name": "Tiny"}, _closed(527000, 181000, 50, 50)),      # < 1 ha: dropped
        _way(3, {"natural": "water"}, _closed(528000, 180000, 300, 300)),
        _way(4, {"highway": "primary"}, wiggle),
        _way(5, {"highway": "residential"}, wiggle),                                         # not a major road
        _way(6, {"highway": "tertiary"}, [(527000, 180000), (528000, 180000)]),
    ]}


def test_bbox_margin():
    assert ov.network_bbox(NET) == [526500, 179800, 530100, 183200]
    # 1.5 km each side gives 6600 x 6400 m; widened evenly east and west to 1.8 x 6400 = 11520 m for the picker's wide map pane.
    bb = ov.build(_osm(), NET)["bbox"]
    assert bb == [522540, 178300, 534060, 184700]
    assert (bb[2] - bb[0]) / (bb[3] - bb[1]) == pytest.approx(ov.MIN_ASPECT)
    wide = {"nodes": [{"e": 520000, "n": 180000}, {"e": 540000, "n": 181000}], "edges": []}
    assert ov.overview_bbox(wide) == [518500, 178500, 541500, 182500]   # already wider than 1.8: the margin alone


def test_simplify_within_tolerance():
    pts = [(i * 5.0, 4.0 * ((i // 3) % 2)) for i in range(400)]
    s = ov.simplify(pts, 8)
    assert len(s) < len(pts) / 2
    line = LineString(s)
    assert all(line.distance(Point(p)) <= 8 + 1e-6 for p in pts)


def test_content_and_schema():
    d = ov.build(_osm(), NET)
    assert set(d) == {"bbox", "water", "parks", "roads", "labels"}
    assert len(d["parks"]) == 1 and len(d["water"]) == 1
    assert sorted(r["cls"] for r in d["roads"]) == ["primary", "tertiary"]
    assert all(len(p) >= 4 and len(p[0]) == 2 for p in d["parks"] + d["water"])
    e0, n0, e1, n1 = d["bbox"]
    for l in d["labels"]:
        assert l["kind"] in ("park", "place", "landmark") and l["text"]
        assert e0 <= l["e"] <= e1 and n0 <= l["n"] <= n1
    assert json.loads(json.dumps(d)) == d


def test_park_label_only_for_big_named_park():
    big = _closed(527000, 181000, 800, 800)   # 64 ha
    osm = {"elements": [_way(1, {"leisure": "park", "name": "Big Park"}, big),
                        _way(2, {"leisure": "park", "name": "Mid"}, _closed(527000, 181000, 200, 200))]}
    names = [l["text"] for l in ov.build(osm, NET)["labels"] if l["kind"] == "park"]
    assert names == ["Big Park"]


def test_holes_kept():
    # A 600 m park with a 100 m lake in it (a multipolygon's inner ring) and a 10 m pond (under MIN_HOLE_M2: filled). The map's
    # triangulator takes simple rings, so the park comes out as hole-free pieces that tile it and leave the lake open.
    lake = _closed(527200, 181200, 100, 100)
    rel = {"type": "relation", "id": 7, "tags": {"leisure": "park", "name": "Lake Park"}, "members": [
        {"role": "outer", "geometry": _geom(_closed(527000, 181000, 600, 600))},
        {"role": "inner", "geometry": _geom(lake)},
        {"role": "inner", "geometry": _geom(_closed(527450, 181450, 10, 10))}]}
    parks = [Polygon(p) for p in ov.build({"elements": [rel]}, NET)["parks"]]
    assert len(parks) >= 2 and all(p.is_valid for p in parks)
    assert sum(p.area for p in parks) == pytest.approx(600 * 600 - 100 * 100, rel=0.01)
    assert not any(p.contains(Point(527250, 181250)) for p in parks)      # the lake stays open
    assert any(p.contains(Point(527455, 181455)) for p in parks)          # the pond is filled
    assert sum(p.intersection(q).area for i, p in enumerate(parks) for q in parks[i + 1:]) < 1   # no overlaps
    rings = ov.build({"elements": [rel]}, NET)["parks"]
    assert all(a != b for r in rings for a, b in zip(r, r[1:]))                # no point twice in a row

    # Pieces of a polygon with two holes side by side tile it too.
    two = Polygon(_closed(0, 0, 500, 100), [_closed(50, 25, 50, 50), _closed(300, 25, 50, 50)])
    pieces = ov.holeless(two)
    assert all(not p.interiors for p in pieces) and sum(p.area for p in pieces) == pytest.approx(two.area)


def test_holeless_stops_where_a_cut_leaves_its_hole(monkeypatch):
    """A cut that leaves the hole whole (a degenerate split) no longer recurses for ever: past HOLELESS_DEPTH cuts the piece is drawn
    without its holes (0.16 B0.3)."""
    from shapely.geometry import GeometryCollection
    monkeypatch.setattr(ov, "split", lambda p, cut: GeometryCollection([p]))
    lake = Polygon(_closed(0, 0, 500, 100), [_closed(50, 25, 50, 50)])
    (piece,) = ov.holeless(lake)
    assert not piece.interiors and piece.area == pytest.approx(500 * 100)


def test_size_under_1mb():
    assert len(json.dumps(ov.build(_osm(), NET), separators=(",", ":"))) < 1_000_000
