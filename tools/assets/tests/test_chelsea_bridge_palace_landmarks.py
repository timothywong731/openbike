"""The chelsea-bridge-palace wave's landmarks (tools/assets/chelsea_bridge_palace_landmarks.py and its _chelsea_bridge_palace_<model>.py modules) against their survey
(tools/assets/chelsea_bridge_palace_survey.json: OSM outlines, EA LiDAR heights, written by _landmark_survey.py) and the lane rule along every road of
the game's graph near them. A model whose GLB is not built yet is skipped.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import chelsea_bridge_palace_landmarks  # noqa: E402
import build_assets  # noqa: E402
import glb_inspect  # noqa: E402
import _glb_helpers  # noqa: E402

LANDMARKS = ROOT / "game/assets/models/landmarks"
SURVEY = json.loads((ROOT / "tools/assets/chelsea_bridge_palace_survey.json").read_text(encoding="utf-8"))
WORLD = ROOT / "game/world_data/london_p1"
DTM = ROOT / "tools/worldbuild/data/raw/lidar/dtm"
LANE, LOW, HIGH = 1.9, .15, 2.3   # game/scripts/LaneCheck.cs
MODELS = sorted(chelsea_bridge_palace_landmarks.MODELS)
BUILT = [pytest.param(m, marks=pytest.mark.skipif(not (LANDMARKS / f"{m}.glb").exists(), reason=f"{m}.glb not built yet"))
         for m in MODELS]


def to_frame(model, e, n):
    """BNG points into the model's survey frame (x across, y along its bearing), as _city_survey.Frame.local."""
    s = SURVEY[model]
    b = math.radians(s["bearing"])
    de, dn = np.asarray(e) - s["site"][0], np.asarray(n) - s["site"][1]
    return de * math.cos(b) - dn * math.sin(b), de * math.sin(b) + dn * math.cos(b)


def to_bng(model, x, y):
    s = SURVEY[model]
    b = math.radians(s["bearing"])
    x, y = np.asarray(x, float), np.asarray(y, float)
    return s["site"][0] + x * math.cos(b) + y * math.sin(b), s["site"][1] - x * math.sin(b) + y * math.cos(b)


def framed(model):
    """The model's vertices and triangles in its survey frame, z metres OD. The GLB is y-up about the survey site, +X east and -Z
    north."""
    mesh = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{model}.glb"))
    s = SURVEY[model]
    x, y = to_frame(model, s["site"][0] + mesh.vertices[:, 0], s["site"][1] - mesh.vertices[:, 2])
    v = np.stack([x, y, mesh.vertices[:, 1]], 1)
    return v, v[mesh.faces]


def test_every_module_names_a_surveyed_model_and_the_script_runs_in_blender():
    assert MODELS and set(MODELS) <= set(SURVEY)
    assert build_assets.uses_blender("chelsea_bridge_palace_landmarks")
    assert "chelsea_bridge_palace_landmarks" in build_assets.scripts()
    assert not any(s.startswith("_chelsea_bridge_palace") for s in build_assets.scripts())


@pytest.mark.parametrize("model", BUILT)
def test_sited_at_survey(model):
    heritage = {a["name"]: a for a in json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]}
    entry = heritage.get(model)
    assert entry, f"{model} is not in heritage.json"
    assert entry.get("kit_only") is True and "lod1" not in entry
    assert entry["site"] == {"e": SURVEY[model]["site"][0], "n": SURVEY[model]["site"][1]}


@pytest.mark.parametrize("model", BUILT)
def test_top_matches_lidar(model):
    top = getattr(chelsea_bridge_palace_landmarks.MODELS[model], "TOP", None)
    if top:
        assert top[1].strip(), f"{model}: TOP needs a reason"
    want = top[0] if top else SURVEY[model]["top"]
    got = framed(model)[0][:, 2].max()
    assert abs(got - want) <= 1.5, (model, round(float(got), 2), want)


@pytest.mark.skipif(not DTM.exists(), reason="needs the EA LiDAR DTM tiles (./build.ps1 -World)")
@pytest.mark.parametrize("model", BUILT)
def test_base_meets_lowest_ground(model):
    from _city_survey import Lidar
    s = SURVEY[model]
    v, _ = framed(model)
    assert v[:, 2].min() <= s["ground_min"] + .05, (model, round(float(v[:, 2].min()), 2), s["ground_min"])
    outline = np.array(s["outline"], float)
    ground = Lidar().at("dtm", np.column_stack(to_bng(model, outline[:, 0], outline[:, 1])))
    for (x, y), g in zip(outline, ground):
        near = v[np.hypot(v[:, 0] - x, v[:, 1] - y) < .5]
        assert len(near) and near[:, 2].min() <= g + .1, (model, (x, y), round(float(g), 2))


@pytest.mark.parametrize("model", BUILT)
def test_finish_and_budget(model):
    gltf, _ = _glb_helpers.read(LANDMARKS / f"{model}.glb")
    assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"]), model
    assert len(gltf.get("materials", [])) <= 2, model
    assert len(framed(model)[1]) <= 15000, model


def chunk_names(model, reach=50.0):
    """The OSM names of the chunk buildings within reach of the model's outline."""
    from shapely.geometry import Polygon
    s = SURVEY[model]
    outline = np.array(s["outline"], float)
    plan = Polygon(np.column_stack(to_bng(model, outline[:, 0], outline[:, 1])))
    e0, n0 = int(s["site"][0] // 500), int(s["site"][1] // 500)
    names = set()
    for de in (-1, 0, 1):
        for dn in (-1, 0, 1):
            path = WORLD / "chunks" / f"{e0 + de}_{n0 + dn}" / "world.json"
            if path.exists():
                names |= {b["name"].strip().lower() for b in json.loads(path.read_text(encoding="utf-8"))["buildings"]
                          if b.get("name", "").strip() and Polygon(b["footprint"]).distance(plan) <= reach}
    return names


@pytest.mark.skipif(not (WORLD / "chunks").exists(), reason="needs game/world_data (./build.ps1 -World)")
@pytest.mark.parametrize("model", MODELS)
def test_inscriptions_are_sourced(model):
    """Every inscription cites its source; none spells a nearby building's OSM name (a shop or pub's name is a brand), unless it is
    a carved dedication its Historic England list entry cites ("list entry 1234567" in the source)."""
    names = chunk_names(model)
    for text, source in chelsea_bridge_palace_landmarks.INSCRIPTIONS[model]:
        assert text.strip() and source.strip(), (model, text)
        if text.strip().lower() in names:
            assert re.search(r"list entry \d{7}", source, re.I), (model, text, "is a nearby building's OSM name")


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


def roads_near(model, reach=40.0):
    """The graph's edges as runs of their points (frame x, y, metres OD) within reach of the model's outline."""
    from shapely.geometry import Point, Polygon
    plan = Polygon(SURVEY[model]["outline"])
    for edge in json.loads((WORLD / "graph.json").read_text(encoding="utf-8"))["edges"]:
        pts = np.array([(p["e"], p["n"], p["h"]) for p in edge["points"]], float)
        x, y = to_frame(model, pts[:, 0], pts[:, 1])
        close = np.array([plan.distance(Point(a, b)) <= reach for a, b in zip(x, y)])
        run = []
        for keep, p in zip(close, np.column_stack([x, y, pts[:, 2]])):
            if keep:
                run.append(p)
            elif run:
                yield edge["id"], run
                run = []
        if run:
            yield edge["id"], run


@pytest.mark.skipif(not (WORLD / "graph.json").exists(), reason="needs game/world_data (./build.ps1 -World)")
@pytest.mark.parametrize("model", BUILT)
def test_lane_corridors_of_every_mapped_road_are_clear(model):
    """The lane rule along each rideable edge of the game's graph near the landmark, at the graph's road heights."""
    verts, tris = framed(model)
    for road, pts in roads_near(model):
        local = near(tris, pts)
        if len(pts) < 2 or not len(local):
            continue
        starts, ends = corridor(pts)
        hits = glb_inspect._segment_hits(starts, ends, local, each=True)
        assert not hits.any(), (model, road, starts[hits][:3].round(2).tolist())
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
            inside = (off < LANE) & (lift > LOW) & (lift < HIGH)
            assert not inside.any(), (model, road, verts[inside][:3].round(2).tolist())
