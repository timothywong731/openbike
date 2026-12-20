"""Road structures (1.4): LiDAR decks raised into the profile without steps or grade spikes, draping bumps eased, real hills kept;
the elevated runs the chunks' burn keeps off; and the layer's lane rule on the built world."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import LineString

from worldbuild import road_structures as rs

OUT = Path(__file__).resolve().parents[3] / "game" / "world_data" / "london_p1"


def _bridge(n=200, a=80, b=120, lift=6.0):
    """A level road over a pit (a railway cutting): the DTM falls lift m under [a, b); the deck's DSM stays at the road's level."""
    dtm = np.full(n, 10.0)
    dtm[a:b] = 10.0 - lift
    dsm = np.full((n, rs.SURF_N), 10.0)
    return dtm, dsm


def _max_grade(h):
    return float(np.max(np.abs(np.diff(h))) / rs.STEP_M)


def test_a_deck_the_dtm_filtered_out_is_raised_to_its_surface():
    dtm, dsm = _bridge()
    h = np.convolve(np.pad(dtm, 4, mode="edge"), np.ones(9) / 9, mode="valid")   # the profile as smoothed before refine
    h2, runs = rs.refine(h, dtm, dsm)
    assert runs and runs[0][0] <= 82 and runs[0][1] >= 118
    assert np.allclose(h2[85:115], 10.0, atol=0.05)
    assert _max_grade(h2) <= 0.12   # no profile jump: the eases hold the network's grade limit


def test_a_structure_over_the_road_is_no_deck():
    # the DSM steps up 5 m over a level road (a bridge over it): not the road's own deck
    n = 200
    dtm = np.full(n, 10.0)
    dsm = np.full((n, rs.SURF_N), 10.0)
    dsm[90:100] = 15.0
    h2, runs = rs.refine(dtm.copy(), dtm, dsm)
    assert not runs
    assert np.allclose(h2, 10.0)


def test_a_canopy_is_no_deck():
    # trees over a road dipping into a pit: the DSM over it is rough across the carriageway
    dtm, dsm = _bridge()
    rng = np.random.default_rng(1)
    dsm[80:120] = 10.0 + rng.uniform(-3, 3, size=(40, rs.SURF_N))
    _, runs = rs.refine(dtm.copy(), dtm, dsm)
    assert not runs


def test_keep_leaves_a_hand_fitted_bridge():
    dtm, dsm = _bridge()
    keep = np.zeros(len(dtm), bool)
    keep[60:140] = True
    h2, runs = rs.refine(dtm.copy(), dtm, dsm, keep)
    assert not runs
    assert np.allclose(h2, dtm)


def test_bumps_are_eased_and_hills_kept():
    s = np.arange(400) * rs.STEP_M
    hill = 10 + 20 * np.clip((s - 200) / 400, 0, 1)   # 5 % for 400 m: a real hill
    h = hill.copy()
    h[150:155] += 0.8                                  # a 10 m spike: draping noise (a parked bus)
    flat = np.full((len(h), rs.SURF_N), np.nan)
    h2, _ = rs.refine(h, hill, flat)
    assert np.max(np.abs(h2 - hill)) < 0.15
    assert abs((h2[-1] - h2[0]) - (hill[-1] - hill[0])) < 1e-6   # the hill's climb is kept


def test_feather_is_continuous_and_holds_its_grade():
    h = np.zeros(300)
    out = rs._feather(h, [(100, 150, np.full(50, 4.0))])
    assert np.max(np.abs(np.diff(out))) <= 0.08 * rs.STEP_M   # smoothstep peaks at 1.5x the mean ramp grade
    assert out[0] == 0 and out[-1] == 0 and np.allclose(out[100:150], 4.0)


def test_elevated_runs_need_the_ground_to_fall_both_sides():
    pts = [{"e": float(x), "n": 0.0, "h": 10.0} for x in range(0, 60, 2)]
    edge = {"id": "e", "points": pts, "widthM": 6.0}
    pit = lambda xy: np.where(np.abs(np.asarray(xy)[:, 0] - 30) < 10, 4.0, 10.0)
    assert rs.elevated([edge], pit) == {"e": [(11, 20)]}
    ramp = lambda xy: np.where((np.abs(np.asarray(xy)[:, 0] - 30) < 10) & (np.asarray(xy)[:, 1] > 1), 4.0, 10.0)   # one side only
    assert rs.elevated([edge], ramp) == {}
    out = rs.keep_out(None, [edge], pit)
    assert out.contains(LineString([(25, 0), (35, 0)]))
    fill = lambda xy: np.where(np.abs(np.asarray(xy)[:, 0] - 30) < 10, 8.0, 10.0)   # 2 m of fill: burned, no deck
    assert rs.keep_out(None, [edge], fill) is None   # nothing added to the OSM decks


def test_fitted_masks_the_serpentine_bridge_but_not_its_neighbours():
    assert rs.fitted([(526919.5, 180172.8)]).all()
    assert not rs.fitted([(527015.0, 180225.0)], modelled=True).any()
    assert rs.fitted([(528568.145, 177789.165), (532806, 180521)], modelled=True).all()   # 1.6.2 bridges: Chelsea and London Bridges are heritage models
    assert not rs.fitted([(532764.7, 180310.0)], modelled=True).any()   # London Bridge's model stops at Duke Street Hill: Borough High Street's deck
    assert rs.fitted([(531637, 180700), (519002, 177670)], modelled=True).all()   # Blackfriars and Kew's long south approach
    assert not rs.fitted([(531637, 180850), (519002, 177660)], modelled=True).any()   # beyond the abutments
    assert rs.fitted([(530837, 180428), (530689.5, 180662.8)], modelled=True).all()   # 1.6.4 bridges-ridden: Waterloo Bridge, over the Embankment


@pytest.mark.skipif(not (OUT / "road_structures.json").exists(), reason="london_p1 not built")
def test_layer_keeps_the_lane_rule():
    """Every barrier face, retaining wall foot and span wall stands clear of every ridden centreline (the lane rule: 1.9 m)."""
    from shapely.strtree import STRtree
    g = json.loads((OUT / "graph.json").read_text(encoding="utf-8"))
    d = json.loads((OUT / "road_structures.json").read_text(encoding="utf-8"))
    tree = STRtree([LineString([(q["e"], q["n"]) for q in e["points"]]) for e in g["edges"]])
    lines = [b["line"] for b in d["barriers"]] + [w["line"] for w in d["walls"]]
    for ln in lines:
        geom = LineString([p[:2] for p in ln])
        assert not len(tree.query(geom, predicate="dwithin", distance=rs.LANE_M)), ln[0]
    for s in d["spans"]:
        assert s["walls"] >= rs.LANE_M and s["soffit"] - max(p[2] for p in s["line"]) >= rs.SPAN_CLEAR_M


@pytest.mark.skipif(not (OUT / "road_structures.json").exists(), reason="london_p1 not built")
def test_castle_baynard_span_covers_the_mapped_tunnel():
    d = json.loads((OUT / "road_structures.json").read_text(encoding="utf-8"))
    span, = [s for s in d["spans"] if s["edge"] == "castle-baynard-street"]
    assert span["over"] == "tunnel"
    assert span["line"][0][0] == pytest.approx(531847, abs=2)
    assert span["line"][-1][0] == pytest.approx(532151, abs=2)


@pytest.mark.skipif(not (OUT / "road_structures.json").exists(), reason="london_p1 not built")
def test_no_generic_span_under_a_bridge_model():
    """1.6.4 bridges-ridden: a heritage bridge model's arch spans the road under it (Waterloo Bridge's north arch over the Embankment),
    so the layer draws no generic structure over the road there."""
    d = json.loads((OUT / "road_structures.json").read_text(encoding="utf-8"))
    assert not [s["id"] for s in d["spans"] if rs.fitted([s["line"][len(s["line"]) // 2][:2]], modelled=True).any()]


@pytest.mark.skipif(not (OUT / "graph.json").exists(), reason="london_p1 not built")
def test_built_profiles_have_no_jumps():
    """No 2 m step over 0.35 m on any edge (a 17.5 % grade over one sample: a profile jump, not a hill)."""
    g = json.loads((OUT / "graph.json").read_text(encoding="utf-8"))
    worst = max((float(np.max(np.abs(np.diff([q["h"] for q in e["points"]])))), e["id"]) for e in g["edges"] if len(e["points"]) > 1)
    assert worst[0] <= 0.35, worst
