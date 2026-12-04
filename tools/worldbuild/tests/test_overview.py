import json

import pytest
from shapely.geometry import LineString, Point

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


def test_size_under_1mb():
    assert len(json.dumps(ov.build(_osm(), NET), separators=(",", ":"))) < 1_000_000
