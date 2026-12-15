"""Railways (1.4): which ways are drawn, electrification, smooth heights that meet their anchors, the lane rule, and the built layer."""
import json
from pathlib import Path

import numpy as np
import pytest

from worldbuild import railways as rw

OUT = Path(__file__).resolve().parents[3] / "game" / "world_data" / "london_p1"


def test_drawn_leaves_tunnels_covered_and_deep_ways_out():
    assert rw.drawn({"railway": "rail"})
    assert rw.drawn({"railway": "subway", "layer": "-1", "cutting": "yes"})   # cut and cover in the open
    assert not rw.drawn({"railway": "subway", "tunnel": "yes", "layer": "-1"})
    assert not rw.drawn({"railway": "subway", "layer": "-3"})
    assert not rw.drawn({"railway": "rail", "covered": "yes"})
    assert not rw.drawn({"railway": "platform"})
    assert not rw.drawn({"railway": "abandoned"})


def test_electrification():
    assert rw.electrification({"electrified": "contact_line", "voltage": "25000"}) == "ole"
    assert rw.electrification({"electrified": "4th_rail", "voltage": "630"}) == "4th"
    assert rw.electrification({"electrified": "rail", "voltage": "750", "railway": "rail"}) == "3rd"
    assert rw.electrification({"electrified": "rail", "voltage": "630", "railway": "subway"}) == "4th"
    assert rw.electrification({"electrified": "contact_line;rail", "voltage": "25000;750"}) == "ole+3rd"
    assert rw.electrification({"electrified": "no"}) == "none"


def test_hold_grade_ramps_a_step():
    s = np.arange(0, 200, 2.0)
    h = np.where(s < 100, 0.0, 5.0)
    out = rw.hold_grade(h, s, 0.03)
    assert np.max(np.abs(np.diff(out))) <= 0.03 * 2 + 1e-9


def test_feather_reaches_its_target_and_holds_the_grade():
    s = np.arange(0, 600, 2.0)
    h = np.zeros_like(s)
    out = rw.feather(h, s, 300.0, 6.0, reach=40.0)
    assert out[150] == pytest.approx(6.0)
    assert np.max(np.abs(np.diff(out)) / 2.0) <= rw.MAX_GRADE + 1e-9   # 6 m over at least 171 m either side, not 40
    assert out[0] == 0.0


def test_deck_height_cuts_a_train_back():
    v = np.full(200, 10.0)
    v[80:100] = 13.8   # a 40 m train on the deck
    d = rw.deck_height(v)
    assert np.max(d) < 10.8


class _Net(rw.Net):
    def __init__(self):
        super().__init__({"edges": [{"id": "r", "roadName": "R", "widthM": 7.0,
                                     "points": [{"e": float(x), "n": 0.0, "h": 5.0} for x in range(0, 101, 2)]}]})


def test_lane_ok():
    net = _Net()
    assert not net.lane_ok([(50, 1.0)], 5.0, 7.0)[0]          # on the road
    assert not net.lane_ok([(50, 3.0)], 5.0, 7.0)[0]          # on the carriageway past 1.9 m: kept off it too
    assert net.lane_ok([(50, 6.0)], 5.0, 7.0)[0]              # off it
    assert net.lane_ok([(50, 1.0)], 7.5, 9.0)[0]              # a deck 2.5 m over the road
    assert net.lane_ok([(50, 1.0)], 3.0, 5.1)[0]              # under the road (a cutting below it)
    assert not net.lane_ok([(50, 7.0)], 5.0, 7.0, reach=4.0)[0]   # a wide piece reaching into it


def test_resample_keeps_the_ends():
    xy = rw.resample([(0, 0), (10, 0), (10, 7)])
    assert tuple(xy[0]) == (0, 0) and tuple(xy[-1]) == (10, 7)
    assert len(xy) == 10   # 17 m at 2 m: 9 steps


built = pytest.mark.skipif(not (OUT / "railways.json").exists(), reason="london_p1 railways not built")


@built
def test_layer_is_smooth_and_joined():
    d = json.loads((OUT / "railways.json").read_text(encoding="utf-8"))
    assert len(d["lines"]) > 500
    worst = 0.0
    for ln in d["lines"]:
        p = np.array(ln["line"])
        assert ln["kind"] in ("surface", "embankment", "cutting", "viaduct-brick", "viaduct-concrete", "girder")
        assert ln["elec"] in ("ole", "4th", "3rd", "ole+3rd", "none")
        assert len(ln["ground"]) == len(p)
        if len(p) > 2:
            ds = np.hypot(*np.diff(p[:, :2], axis=0).T)
            worst = max(worst, float(np.max(np.abs(np.diff(p[:, 2])) / np.maximum(ds, 0.5))))
    assert worst < 0.14   # the DLR's dive under Cable Street (its OSM tunnel starts late) and its flying junction at Canary Wharf
    ends = {}
    for ln in d["lines"]:
        for p in (ln["line"][0], ln["line"][-1]):
            ends.setdefault((round(p[0]), round(p[1])), []).append(p[2])
    steps = [max(v) - min(v) for v in ends.values() if len(v) > 1]
    assert sum(x > 0.5 for x in steps) <= 2   # ends that touch without sharing an OSM node (one line over another's end)


@built
def test_layer_keeps_the_lane_rule():
    d = json.loads((OUT / "railways.json").read_text(encoding="utf-8"))
    g = json.loads((OUT / "graph.json").read_text(encoding="utf-8"))
    net = rw.Net(g)
    pts = np.array([[i["e"], i["n"]] for i in d["items"]])
    base = np.array([i["h"] for i in d["items"]])
    assert net.lane_ok(pts, base, base + 1.0).all()
    for f in d["fences"]:
        p = np.array(f["line"])
        assert net.lane_ok(p[:, :2], p[:, 2], p[:, 2] + 2.4).all()
    for x in d["crossings"]:
        if x["kind"] == "over":
            assert x["clearance"] > 2.3, x
    for ln in d["lines"]:   # the track itself: under a ridden road, over it on a span, or at a level crossing; never in its lane
        if ln.get("span") or ln.get("level"):
            continue
        p = np.array(ln["line"])
        ok = net.lane_ok(p[:, :2], p[:, 2] - rw.HEAD_M - 0.3, p[:, 2])
        assert ok.all(), (ln["id"], p[~ok][:3].tolist())


@built
def test_spans_and_rails_meet():
    """A ridden road's bridge over a railway carries its tracks at its own top (one source of truth)."""
    d = json.loads((OUT / "railways.json").read_text(encoding="utf-8"))
    spans = {s["id"]: s for s in json.loads((OUT / "road_structures.json").read_text(encoding="utf-8"))["spans"]}
    seen = 0
    for ln in d["lines"]:
        if "span" in ln:
            top = spans[ln["span"]]["top"]
            dev = [p[2] - rw.SPAN_HEAD_M - top for p in ln["line"]]
            assert abs(np.mean(dev)) < 0.4 and max(map(abs, dev)) < 1.0, ln["id"]   # on its top, at the track's own grade
            seen += 1
    assert seen > 5


def test_platform_furniture_faces_its_track():
    """One-sided pieces (-X the track side, rail-kit frame) face the nearest track on narrow platforms either side of it, and on an
    island between two tracks each faces the nearer one."""
    import math
    from shapely.geometry import LineString, box
    from shapely.strtree import STRtree
    net = rw.Net({"edges": [{"id": "r", "roadName": "R", "widthM": 7.0,
                             "points": [{"e": float(x), "n": 1000.0, "h": 5.0} for x in range(0, 101, 2)]}]})
    lines = [LineString([(0, 0), (200, 0)]), LineString([(0, 13), (200, 13)])]
    tree = STRtree(lines)
    for plat in (box(20, 1.6, 180, 4.8), box(20, -4.8, 180, -1.6), box(20, 1.6, 180, 10.4)):   # left, right, island
        out = {"items": []}
        rw.furnish(plat, 5.0, lines, tree, net, out, lambda *a: None)
        one = [it for it in out["items"] if it["model"] in ("rail-platform-lamp", "rail-platform-bench", "rail-platform-shelter",
                                                            "rail-help-point")]
        assert one
        for it in one:
            neg_x = np.array([-math.cos(it["yaw"]), math.sin(it["yaw"])])   # the kit's -X in BNG: the left of the bearing
            track_n = 0.0 if abs(it["n"]) < abs(it["n"] - 13) else 13.0
            assert neg_x @ np.array([0.0, track_n - it["n"]]) > 0, it
