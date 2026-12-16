"""The 1.6.4 memwest memorials (tools/assets/memwest_<name>.py) against lm164_memwest_survey.json (OSM and the EA 1 m LiDAR),
heritage.json and the lane rule along every mapped road near them. Each module's NAME, INSCRIPTIONS, TOPS and BUDGET are read with
ast, so no Blender is needed; the lane corridor and its sampling are the palace-tottenham-court-road wave's, as in the 1.6.3 Pall
Mall test."""
import ast
import json
import math
from pathlib import Path

import numpy as np
import pytest

import glb_inspect
import _glb_helpers
from test_palace_tottenham_court_road_landmarks import HERITAGE, HIGH, LANE, LOW, WORLD, corridor, near

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ROOT / "game/assets/models/landmarks"
SURVEY = json.loads((ROOT / "tools/assets/lm164_memwest_survey.json").read_text(encoding="utf-8"))


def declared():
    out = {}
    for path in sorted((ROOT / "tools/assets").glob("memwest_*.py")):
        names = {t.id: n.value for n in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(n, ast.Assign)
                 for t in n.targets if isinstance(t, ast.Name)}
        name = ast.literal_eval(names["NAME"])
        out[name] = {k: ast.literal_eval(names[k]) if k in names else d for k, d in
                     (("INSCRIPTIONS", {}), ("TOPS", {}), ("BUDGET", 15000))}
    return out


DECLARED = declared()
MODELS = list(DECLARED)


def framed(model):
    """The GLB's vertices and triangles in the survey frame (x east, y north, metres from the site; z metres OD)."""
    mesh = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{model}.glb"))
    b = math.radians(SURVEY[model]["bearing"])
    e, n, h = mesh.vertices[:, 0], -mesh.vertices[:, 2], mesh.vertices[:, 1]
    v = np.stack([e * math.cos(b) - n * math.sin(b), e * math.sin(b) + n * math.cos(b), h], 1)
    return v, v[mesh.faces]


def bng(model, pts):
    """Survey-frame points to BNG (e, n)."""
    b = math.radians(SURVEY[model]["bearing"])
    e0, n0 = SURVEY[model]["site"]
    x, y = np.asarray(pts, float).T
    return np.column_stack([e0 + x * math.cos(b) + y * math.sin(b), n0 - x * math.sin(b) + y * math.cos(b)])


def names_near(model, reach=50):
    """OSM names of the world data's buildings with a footprint vertex within reach metres of the site."""
    e0, n0 = SURVEY[model]["site"]
    out = set()
    for ce in range(int((e0 - reach) // 500), int((e0 + reach) // 500) + 1):
        for cn in range(int((n0 - reach) // 500), int((n0 + reach) // 500) + 1):
            path = WORLD / "chunks" / f"{ce}_{cn}" / "world.json"
            if path.exists():
                for b in json.loads(path.read_text(encoding="utf-8"))["buildings"]:
                    if b.get("name") and any(math.hypot(p[0] - e0, p[1] - n0) <= reach for p in b["footprint"]):
                        out.add(b["name"].casefold())
    return out


def test_every_module_is_surveyed():
    assert MODELS and all(m in SURVEY for m in MODELS)


@pytest.mark.parametrize("model", MODELS)
def test_sited_at_survey(model):
    entry = HERITAGE[model]
    assert (entry["site"]["e"], entry["site"]["n"]) == tuple(SURVEY[model]["site"])
    assert entry.get("kit_only") and "lod1" not in entry


@pytest.mark.parametrize("model", MODELS)
def test_top_matches_lidar(model):
    """Within 1.5 m of the DSM top, or within 0.3 m of a cited top (TOPS: {model: (m OD, source)}) where the DSM misses it."""
    top = framed(model)[0][:, 2].max()
    cited = DECLARED[model]["TOPS"].get(model)
    assert abs(top - SURVEY[model]["top"]) <= 1.5 or (cited and cited[1] and abs(top - cited[0]) <= .3), (model, top, cited)


@pytest.mark.parametrize("model", MODELS)
def test_base_meets_lowest_ground(model):
    """The model reaches down to the lowest DTM point of its footprint, and to the DTM under every outline vertex."""
    s = SURVEY[model]
    v = framed(model)[0]
    assert v[:, 2].min() <= s["ground_min"] + .05, (model, v[:, 2].min(), s["ground_min"])
    assert v[:, 2].min() >= s["ground_min"] - 1.0, (model, "sunk too deep")
    cities = pytest.importorskip("_city_survey")
    pts = bng(model, s["outline"])
    for t in {(int(a // 500 * 500), int(b // 500 * 500)) for a, b in pts}:
        if not (cities.RAW / "lidar/dtm" / f"{t[0]}_{t[1]}.tif").exists():
            pytest.skip(f"needs the EA LiDAR DTM tile {t[0]}_{t[1]}.tif (gitignored; _city_survey.py fetches it)")
    for (x, y), g in zip(s["outline"], cities.Lidar().at("dtm", pts)):
        close = v[np.hypot(v[:, 0] - x, v[:, 1] - y) < 3.0]
        assert len(close) and close[:, 2].min() <= g + .1, (model, (x, y), g)


@pytest.mark.parametrize("model", MODELS)
def test_finish_and_budget(model):
    path = LANDMARKS / f"{model}.glb"
    gltf, _ = _glb_helpers.read(path)
    assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"]), model
    assert {m["name"] for m in gltf["materials"]} <= {"London Finish", "Heritage Window"}
    assert len(glb_inspect.combine(glb_inspect.load(path)).faces) <= DECLARED[model]["BUDGET"] <= 22000
    assert path.stat().st_size < 1_500_000


@pytest.mark.parametrize("model", MODELS)
def test_inscriptions_are_sourced(model):
    """A cited historic inscription, never a name on the map (unless the list entry carries it)."""
    if not WORLD.exists():
        pytest.skip("needs game/world_data/london_p1 (./build.ps1 -World)")
    names = names_near(model)
    for text, source in DECLARED[model]["INSCRIPTIONS"].get(model, []):
        assert source.strip(), (model, text)
        cited = "list entry" in source.casefold() or "nhle" in source.casefold()
        assert cited or text.casefold() not in names, (model, text, "is the OSM name of a building within 50 m")


def roads_near(model, reach=90):
    """The graph's edges with a point within reach of the site: points in the survey frame, z the point's h."""
    graph = json.loads((WORLD / "graph.json").read_text(encoding="utf-8"))
    e0, n0 = SURVEY[model]["site"]
    for edge in graph["edges"]:
        pts = edge["points"]
        hit = [i for i, p in enumerate(pts) if math.hypot(p["e"] - e0, p["n"] - n0) <= reach]
        if hit:
            local = np.array([(p["e"] - e0, p["n"] - n0, p["h"]) for p in pts[max(hit[0] - 1, 0):hit[-1] + 2]])
            b = math.radians(SURVEY[model]["bearing"])
            x = local[:, 0] * math.cos(b) - local[:, 1] * math.sin(b)
            y = local[:, 0] * math.sin(b) + local[:, 1] * math.cos(b)
            yield edge["id"], np.column_stack([x, y, local[:, 2]])


@pytest.mark.parametrize("model", MODELS)
def test_lane_corridors_of_every_mapped_road_are_clear(model):
    if not WORLD.exists():
        pytest.skip("needs game/world_data/london_p1 (./build.ps1 -World)")
    verts, tris = framed(model)
    for road, pts in roads_near(model):
        local = near(tris, pts)
        if len(local):
            starts, ends = corridor(pts)
            hits = glb_inspect._segment_hits(starts, ends, local, each=True)
            assert not hits.any(), (model, road, starts[hits][:3].round(2).tolist())
        for a, b in zip(pts[:-1], pts[1:]):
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
