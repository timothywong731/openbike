"""The City and river landmarks (tools/assets/city_landmarks.py): Tower Bridge, the Tower of London, St Paul's, the Royal Exchange,
the Bank of England and the Shard, against their survey (tools/assets/city_survey.json: OSM and the EA 1 m LiDAR, written by
_city_survey.py) and the lane rule along every mapped carriageway near them.
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402
import _glb_helpers  # noqa: E402

LANDMARKS = ROOT / "game/assets/models/landmarks"
SURVEY = json.loads((ROOT / "tools/assets/city_survey.json").read_text(encoding="utf-8"))
HERITAGE = {a["name"]: a for a in json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]}
MODELS = {"tower-bridge": "tower-bridge", "tower-of-london": "tower-of-london", "st-pauls-cathedral": "st-pauls",
          "royal-exchange": "royal-exchange", "bank-of-england": "bank-of-england", "the-shard": "the-shard"}
LANE, LOW, HIGH = 1.9, .15, 2.3   # game/scripts/LaneCheck.cs
LODS = {m: ("",) if m == "the-shard" else ("", "-lod1") for m in MODELS}   # the Shard's 124 triangles need no far LOD


def framed(model, suffix=""):
    """The model's triangles in its survey frame: x across, y along its bearing, z metres OD."""
    mesh = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{model}{suffix}.glb"))
    b = math.radians(SURVEY[MODELS[model]]["bearing"])
    e, n, h = mesh.vertices[:, 0], -mesh.vertices[:, 2], mesh.vertices[:, 1]
    v = np.stack([e * math.cos(b) - n * math.sin(b), e * math.sin(b) + n * math.cos(b), h], 1)
    return v, v[mesh.faces]


@pytest.mark.parametrize("model", MODELS)
def test_sited_at_the_survey_origin_with_a_far_lod(model):
    entry = HERITAGE[model]
    assert (entry["site"]["e"], entry["site"]["n"]) == tuple(SURVEY[MODELS[model]]["origin"])
    assert entry.get("kit_only") and bool(entry.get("lod1")) == ("-lod1" in LODS[model])
    assert (LANDMARKS / f"{model}-lod1.glb").exists() == ("-lod1" in LODS[model])
    near, far = (len(framed(model, s)[1]) for s in ("", LODS[model][-1]))
    assert near <= 20000 and far <= 4000 and far <= near            # art bible: well inside a hero's 50k and its 4k far LOD


@pytest.mark.parametrize("model", MODELS)
def test_every_primitive_carries_the_finish(model):
    for suffix in LODS[model]:
        gltf, _ = _glb_helpers.read(LANDMARKS / f"{model}{suffix}.glb")
        assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"]), (model, suffix)


@pytest.mark.parametrize("model, top, tol", [
    ("tower-bridge", SURVEY["tower-bridge"]["tops"]["south_tower"] + .7, .3),   # the flèches at the DSM's 70.5 m OD, gilt finials over
    ("tower-of-london", SURVEY["tower-of-london"]["turret_top"], .3),     # the White Tower's vanes, 45.9 m
    ("st-pauls-cathedral", 126.0, .3),                                    # the ball at the DSM's 119.0 m, the cross 7 m over it
    ("royal-exchange", 65.0, .3),                                         # the campanile's vane
    ("bank-of-england", SURVEY["bank-of-england"]["core_top"], .05),      # Baker's roof, 48.6 m
    ("the-shard", SURVEY["the-shard"]["ground"] + SURVEY["the-shard"]["height"], 1.0),   # OSM height 310 m
])
def test_tops_match_the_lidar(model, top, tol):
    assert abs(framed(model)[0][:, 2].max() - top) < tol
    assert top - 2.5 < framed(model, LODS[model][-1])[0][:, 2].max() < top + tol   # the far LOD drops the vanes and finials


def test_st_pauls_ball_stands_where_the_dsm_peaks():
    v, _ = framed("st-pauls-cathedral")
    ball = v[(v[:, 2] > 116.5) & (v[:, 2] < 119.5)]
    assert np.hypot(ball[:, 0], ball[:, 1]).max() < 1.2                   # the DSM's 119.0 m peak is the frame's origin
    assert abs(v[np.hypot(v[:, 0], v[:, 1]) < 1.5][:, 2].max() - 126.0) < .3


def test_tower_bridge_towers_stand_on_their_piers():
    s = SURVEY["tower-bridge"]
    v, _ = framed("tower-bridge")
    for _, y in s["towers"]:   # the DSM's tower centres: the body's walls, between the walkways and the deck arches
        body = v[(np.abs(v[:, 1] - y) < 7.5) & (np.abs(v[:, 0]) < 11) & (v[:, 2] > 32) & (v[:, 2] < 44)]
        assert abs((body[:, 1].min() + body[:, 1].max()) / 2 - y) < .3 and abs(body[:, 0].min() + body[:, 0].max()) < .6, y
        assert body[:, 0].max() - body[:, 0].min() > 19 and body[:, 1].max() - body[:, 1].min() > 12   # +-10.6 by +-7 m


LIDAR = ROOT / "tools/worldbuild/data/raw/lidar"


@lru_cache(maxsize=None)
def dtm_tile(e0, n0):
    path = LIDAR / "dtm" / f"{e0}_{n0}.tif"
    if not path.exists():
        pytest.skip(f"needs the EA LiDAR DTM tile {path.name} (gitignored; _city_survey.py fetches it)")
    with pytest.importorskip("rasterio").open(path) as src:
        return src.read(1).astype(float)


def dtm(e, n):
    """The EA 1 m DTM under BNG points, as _city_survey.Lidar reads it."""
    e0, n0 = (e // 500 * 500).astype(int), (n // 500 * 500).astype(int)
    out = np.empty(len(e))
    for te, tn in set(zip(e0.tolist(), n0.tolist())):
        k = (e0 == te) & (n0 == tn)
        out[k] = dtm_tile(te, tn)[np.floor(tn + 500 - n[k]).astype(int), np.floor(e[k] - te).astype(int)]
    return out


def underside(model, suffix, cell=.5):
    """The model's lowest surface over a grid of its plan (a vertical line through each cell's centre; inf off the plan), and the
    cells' BNG e and n."""
    mesh = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{model}{suffix}.glb"))
    e0, n0 = SURVEY[MODELS[model]]["origin"]
    v = mesh.vertices
    tri = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)[mesh.faces]          # x east, y north, z up, from the origin
    lo = np.floor(tri[:, :, :2].min((0, 1)))
    low = np.full(np.ceil((tri[:, :, :2].max((0, 1)) - lo) / cell).astype(int) + 1, np.inf)
    for a, b, c in tri:
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9:
            continue                                                       # upright faces never cross a vertical line
        (i0, j0), (i1, j1) = (np.floor((np.min([a, b, c], 0)[:2] - lo) / cell).astype(int),
                              np.ceil((np.max([a, b, c], 0)[:2] - lo) / cell).astype(int))
        x, y = np.meshgrid(lo[0] + (np.arange(i0, i1) + .5) * cell, lo[1] + (np.arange(j0, j1) + .5) * cell, indexing="ij")
        s = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d
        t = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
        z = np.where((s >= 0) & (t >= 0) & (s + t <= 1), a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2]), np.inf)
        low[i0:i1, j0:j1] = np.minimum(low[i0:i1, j0:j1], z)
    e, n = np.meshgrid(e0 + lo[0] + (np.arange(low.shape[0]) + .5) * cell, n0 + lo[1] + (np.arange(low.shape[1]) + .5) * cell,
                       indexing="ij")
    return e, n, low


def grow(mask, k, outside=False):
    """The cells within k cells of the mask's (chessboard); outside: whether the grid's surroundings count as in the mask."""
    p = np.pad(mask, k, constant_values=outside)
    return np.any([p[k + i:k + i + mask.shape[0], k + j:k + j + mask.shape[1]] for i in range(-k, k + 1) for j in range(-k, k + 1)], 0)


@pytest.mark.skipif(not (LIDAR / "dtm").exists(), reason="needs the EA LiDAR tiles (./build.ps1 -World)")
@pytest.mark.parametrize("model, suffix", [(m, s) for m in MODELS if m != "tower-bridge" for s in LODS[m]])   # the bridge spans the river
def test_nothing_hangs_just_over_the_ground(model, suffix):
    """Round the plan's edge (its outer metre) every part that comes down near the street reaches it: the lowest surface is in the
    ground (at most 0.3 m over the DTM) or a clear overhang 3.5 m or more up (a cornice, an arch, the Tower's bridge). Relief on a
    wall that reaches the ground (a blind panel a few centimetres proud) is the wall's."""
    e, n, low = underside(model, suffix)
    plan = np.isfinite(low)
    gap = np.where(plan, low, 0) - dtm(e.ravel(), n.ravel()).reshape(e.shape)
    grounded = plan & (gap <= .3)
    bad = plan & grow(~plan, 2, True) & (gap > .3) & (gap < 3.5) & ~grow(grounded, 1)
    assert not bad.any(), (model + suffix, int(bad.sum()), np.column_stack([e[bad], n[bad], gap[bad]])[np.argsort(-gap[bad])][:4].round(2).tolist())


def corridor(pts, lift=0.0):
    """Segments that fill a carriageway's lane volume: across it at every half metre and along it at every 0.24 m across, each at
    heights from 0.15 to 2.3 m over the road, and upright ones from 0.15 to 2.3 m on a 0.5 by 0.475 m grid (lift raises or lowers
    the road)."""
    p = np.array(pts, float)
    p[:, 2] += lift
    starts, ends = [], []
    for a, b in zip(p[:-1], p[1:]):
        d = b[:2] - a[:2]
        length = float(np.hypot(*d))
        if length < 1e-6:
            continue
        side = np.array([-d[1], d[0]]) / length
        for h in np.linspace(LOW + .01, HIGH - .01, 7):
            for t in np.linspace(0, 1, max(2, int(length / .5) + 1)):
                c = a + (b - a) * t
                starts.append((*(c[:2] - side * LANE), c[2] + h))
                ends.append((*(c[:2] + side * LANE), c[2] + h))
            for o in np.linspace(-LANE, LANE, 17):
                starts.append((*(a[:2] + side * o), a[2] + h))
                ends.append((*(b[:2] + side * o), b[2] + h))
        for t in np.linspace(0, 1, max(2, int(length / .5) + 1)):
            c = a + (b - a) * t
            for o in np.linspace(-LANE, LANE, 9):
                starts.append((*(c[:2] + side * o), c[2] + LOW))
                ends.append((*(c[:2] + side * o), c[2] + HIGH))
    return np.array(starts), np.array(ends)


def near(tris, pts, reach=4.0):
    """The triangles whose bounds come within reach of a road's points, in plan, and its height band."""
    p = np.array(pts)
    lo, hi = tris.min(1), tris.max(1)
    keep = ((lo[:, 0] < p[:, 0].max() + reach) & (hi[:, 0] > p[:, 0].min() - reach) & (lo[:, 1] < p[:, 1].max() + reach)
            & (hi[:, 1] > p[:, 1].min() - reach) & (lo[:, 2] < p[:, 2].max() + HIGH + 1) & (hi[:, 2] > p[:, 2].min()))
    return tris[keep]


@pytest.mark.parametrize("model", MODELS)
def test_lane_corridors_of_every_mapped_road_are_clear(model):
    """The lane rule along each OSM carriageway near the landmark, at the survey's road heights (DTM; the deck's DSM profile on
    Tower Bridge, there also 0.35 m either way, for the network's own deck heights)."""
    for suffix in LODS[model]:
        verts, tris = framed(model, suffix)
        for road in SURVEY[MODELS[model]]["roads"]:
            pts = road["pts"]
            local = near(tris, pts)
            if not len(local):
                continue
            for lift in (-.35, 0, .35) if road["bridge"] and model == "tower-bridge" else (0,):
                starts, ends = corridor(pts, lift)
                hits = glb_inspect._segment_hits(starts, ends, local, each=True)
                assert not hits.any(), (model + suffix, road["id"], lift, starts[hits][:3].round(2).tolist())
            # nothing small enough to slip between the segments: no vertex inside the lane volume
            p = np.array(pts)
            for a, b in zip(p[:-1], p[1:]):
                d = b[:2] - a[:2]
                length = float(np.hypot(*d))
                if length < 1e-6:
                    continue
                rel = verts[:, :2] - a[:2]
                t = np.clip(rel @ d / length ** 2, 0, 1)
                off = np.hypot(*(rel - t[:, None] * d).T)
                lift = verts[:, 2] - (a[2] + t * (b[2] - a[2]))
                pad = .35 if road["bridge"] and model == "tower-bridge" else 0
                inside = (off < LANE) & (lift > LOW - pad) & (lift < HIGH + pad)
                assert not inside.any(), (model + suffix, road["id"], verts[inside][:3].round(2).tolist())
