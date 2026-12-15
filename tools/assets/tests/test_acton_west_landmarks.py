"""The acton_west wave (R4 acton-kew-bridge, R5 acton-hammersmith)'s landmarks (tools/assets/acton_west_landmarks.py and its _acton_west_<slug>.py modules) against
acton_west_survey.json (OSM and the EA 1 m LiDAR), the world data's names and the lane rule along every mapped road near them.
Models and their literal tables (INSCRIPTIONS, BUDGET, TOPS) are read from the modules with ast, so no Blender is needed.
"""
import ast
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
WORLD = ROOT / "game/world_data/london_p1"
SURVEY = json.loads((ROOT / "tools/assets/acton_west_survey.json").read_text(encoding="utf-8"))
HERITAGE = {a["name"]: a for a in json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]}
LANE, LOW, HIGH = 1.9, .15, 2.3   # game/scripts/LaneCheck.cs


def declared():
    """{model: {"inscriptions": [...], "budget": int, "top": (m OD, source) | None}} from every _acton_west_*.py module."""
    out = {}
    for path in sorted((ROOT / "tools/assets").glob("_acton_west_*.py")):
        names = {}
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name):
                        names[target.id] = node.value
        models = [k.value for k in names["MODELS"].keys if isinstance(k, ast.Constant)]
        table = {key: ast.literal_eval(names[key]) if key in names else {} for key in ("INSCRIPTIONS", "BUDGET", "TOPS")}
        for model in models:
            out[model] = {"inscriptions": table["INSCRIPTIONS"].get(model, []), "budget": table["BUDGET"].get(model, 15000),
                          "top": table["TOPS"].get(model)}
    return out


DECLARED = declared()
MODELS = list(DECLARED)


def framed(model):
    """The model's vertices and triangles in its survey frame: x across, y along its bearing, z metres OD."""
    mesh = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{model}.glb"))
    b = math.radians(SURVEY[model]["bearing"])
    e, n, h = mesh.vertices[:, 0], -mesh.vertices[:, 2], mesh.vertices[:, 1]
    v = np.stack([e * math.cos(b) - n * math.sin(b), e * math.sin(b) + n * math.cos(b), h], 1)
    return v, v[mesh.faces]


def bng(model, x, y):
    """Survey-frame points to BNG (e, n)."""
    b = math.radians(SURVEY[model]["bearing"])
    e0, n0 = SURVEY[model]["site"]
    x, y = np.asarray(x, float), np.asarray(y, float)
    return e0 + x * math.cos(b) + y * math.sin(b), n0 - x * math.sin(b) + y * math.cos(b)


@pytest.mark.parametrize("model", MODELS)
def test_sited_at_survey(model):
    entry = HERITAGE[model]
    assert (entry["site"]["e"], entry["site"]["n"]) == tuple(SURVEY[model]["site"])
    assert entry.get("kit_only") and "lod1" not in entry


@pytest.mark.parametrize("model", MODELS)
def test_top_matches_lidar(model):
    """Within 1.5 m of the DSM top, or within 0.3 m of a cited top (TOPS) where the DSM top is trees or a spire."""
    top = framed(model)[0][:, 2].max()
    cited = DECLARED[model]["top"]
    assert abs(top - SURVEY[model]["top"]) <= 1.5 or (cited and cited[1] and abs(top - cited[0]) <= .3), (model, top, SURVEY[model]["top"], cited)


@pytest.mark.parametrize("model", MODELS)
def test_base_meets_lowest_ground(model):
    s = SURVEY[model]
    v = framed(model)[0]
    assert v[:, 2].min() <= s["ground_min"] + .05, (model, v[:, 2].min(), s["ground_min"])
    cities = pytest.importorskip("_city_survey")
    outline = np.array(s["outline"], float)
    e, n = bng(model, outline[:, 0], outline[:, 1])
    pts = np.column_stack([e, n])
    for t in {(int(a // 500 * 500), int(b // 500 * 500)) for a, b in pts}:
        if not (cities.RAW / "lidar/dtm" / f"{t[0]}_{t[1]}.tif").exists():
            pytest.skip(f"needs the EA LiDAR DTM tile {t[0]}_{t[1]}.tif (gitignored; _city_survey.py fetches it)")
    ground = cities.Lidar().at("dtm", pts)
    for (x, y), g in zip(outline, ground):
        near = v[np.hypot(v[:, 0] - x, v[:, 1] - y) < .5]
        assert len(near) and near[:, 2].min() <= g + .1, (model, (x, y), g, near[:, 2].min() if len(near) else None)


@pytest.mark.parametrize("model", MODELS)
def test_finish_and_budget(model):
    path = LANDMARKS / f"{model}.glb"
    gltf, _ = _glb_helpers.read(path)
    assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"]), model
    assert len(glb_inspect.combine(glb_inspect.load(path)).faces) <= DECLARED[model]["budget"]
    assert path.stat().st_size < 1_500_000


@lru_cache(maxsize=None)
def names_near(model, reach=50):
    """OSM names of the world data's buildings with a footprint vertex within reach metres of the site."""
    e0, n0 = SURVEY[model]["site"]
    out = set()
    for ce in range(int((e0 - reach) // 500), int((e0 + reach) // 500) + 1):
        for cn in range(int((n0 - reach) // 500), int((n0 + reach) // 500) + 1):
            path = WORLD / "chunks" / f"{ce}_{cn}" / "world.json"
            if not path.exists():
                continue
            for b in json.loads(path.read_text(encoding="utf-8"))["buildings"]:
                if b.get("name") and any(math.hypot(p[0] - e0, p[1] - n0) <= reach for p in b["footprint"]):
                    out.add(b["name"].casefold())
    return out


@pytest.mark.parametrize("model", MODELS)
def test_inscriptions_are_sourced(model):
    """A cited historic inscription or a generic trade word, never a name on the map (unless the list entry carries it)."""
    if not WORLD.exists():
        pytest.skip("needs game/world_data/london_p1 (./build.ps1 -World)")
    names = names_near(model)
    for text, source in DECLARED[model]["inscriptions"]:
        assert source.strip(), (model, text)
        cited = "list entry" in source.casefold() or "nhle" in source.casefold()
        assert cited or text.casefold() not in names, (model, text, "is the OSM name of a building within 50 m")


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


def roads_near(model, reach=None):
    """The graph's edges (all rideable) with a point within reach of the site (default 60 m past the outline's farthest corner): id
    and points in the survey frame, z the point's h. Each is cut to the stretch from one point before its first to one after its
    last point in reach."""
    reach = reach or 60 + max(math.hypot(*p) for p in SURVEY[model]["outline"])
    graph = json.loads((WORLD / "graph.json").read_text(encoding="utf-8"))
    e0, n0 = SURVEY[model]["site"]
    b = math.radians(SURVEY[model]["bearing"])
    out = []
    for edge in graph["edges"]:
        pts = edge["points"]
        hit = [i for i, p in enumerate(pts) if math.hypot(p["e"] - e0, p["n"] - n0) <= reach]
        if hit:
            e, n = (np.array([p[k] for p in pts[max(hit[0] - 1, 0):hit[-1] + 2]]) - c for k, c in (("e", e0), ("n", n0)))
            h = [p["h"] for p in pts[max(hit[0] - 1, 0):hit[-1] + 2]]
            out.append((edge["id"], np.stack([e * math.cos(b) - n * math.sin(b), e * math.sin(b) + n * math.cos(b), h], 1)))
    return out


@pytest.mark.parametrize("model", MODELS)
def test_lane_corridors_of_every_mapped_road_are_clear(model):
    """The lane rule along each edge of graph.json near the landmark, at the graph's own road heights."""
    if not WORLD.exists():
        pytest.skip("needs game/world_data/london_p1 (./build.ps1 -World)")
    verts, tris = framed(model)
    for road, pts in roads_near(model):
        local = near(tris, pts)
        if not len(local):
            continue
        starts, ends = corridor(pts)
        hits = glb_inspect._segment_hits(starts, ends, local, each=True)
        assert not hits.any(), (model, road, starts[hits][:3].round(2).tolist())
        # nothing small enough to slip between the segments: no vertex inside the lane volume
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
