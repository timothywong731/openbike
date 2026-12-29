"""Survey placement, scale and geometry checks on the London street landmarks."""
import ast
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
SITES = json.loads((ROOT / "tools/assets/street_landmarks.json").read_bytes())


def test_distinct_sites_with_local_destinations():
    pins = json.loads((ROOT / "game/assets/manifest/destinations.json").read_bytes())["destinations"]
    by_id = {p["id"]: p for p in pins}
    assert len({s["way"] for s in SITES.values()}) == len(SITES) >= 454
    additions = [s for s in SITES.values() if "detail" in s]
    assert len(additions) >= 230
    assert len({s["title"] for s in additions}) == len(additions)
    for key, site in SITES.items():
        assert [by_id[key]["e"], by_id[key]["n"]] == site["site"]
        assert by_id[key]["name"] == site["title"]


def test_oxford_circus_has_four_separate_curved_corners():
    crossing = np.array([529023.3, 181234.8])
    for compass in ("nw", "ne", "sw", "se"):
        s = SITES["circus-" + compass]
        arc = np.array(s["outline"][:7]) + s["site"] - crossing
        assert s["kind"] == "quadrant"
        assert (arc[3, 0] > 0) == ("e" in compass)
        assert (arc[3, 1] > 0) == ("n" in compass)
        assert np.linalg.norm(arc[3] - (arc[0] + arc[-1]) / 2) > .5


@pytest.mark.parametrize("key", SITES)
def test_buildings_retain_their_surveyed_shell_and_roof(key, glb_triangles):
    site = SITES[key]
    tris = glb_triangles(key)
    assert np.isfinite(tris).all() and 2000 < len(tris) <= 36000
    points = tris.reshape(-1, 3)
    outline = np.asarray(site["outline"]) + site["site"]
    for corner in outline:
        assert np.min(np.linalg.norm(points[:, :2] - corner, axis=1)) < .08
    assert points[:, 2].min() < site["ground"]
    assert points[:, 2].max() >= site["ground"] + site["eaves"] - .1


def test_doorsteps_clear_the_median_pavement_height():
    chunks = ROOT / "game/world_data/london_p1/chunks"
    if not (chunks / "index.json").exists():
        pytest.skip("London terrain not built")

    @lru_cache(maxsize=16)
    def terrain(x, y):
        return np.fromfile(chunks / f"{x}_{y}/terrain.r32", dtype="<f4").reshape(251, 251)

    def height(e, n):
        grid = terrain(int(e//500), int(n//500))
        x, y = e%500/2, n%500/2
        i, j = int(x), int(y)
        return np.array([1-(y-j), y-j]) @ grid[j:j+2, i:i+2] @ np.array([1-(x-i), x-i])

    # The district builder imports Blender. Read just its authored offsets.
    assets = ROOT / "tools/assets"
    src = ast.parse((assets / "district_landmarks.py").read_text(encoding="utf8"))
    rises = ast.literal_eval(next(n.value for n in src.body if isinstance(n, ast.Assign)
                                 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "ENTRANCE_RISE"))
    districts = json.loads((assets / "districts.json").read_bytes())
    for name, plot in (districts | SITES).items():
        if not plot["outline"]:
            continue
        a, b = np.array(plot["outline"][:2]) + plot["site"]
        width = np.linalg.norm(b-a)
        axis = (b-a)/width
        out = np.array([axis[1], -axis[0]])
        reach = min(4, width*.3)
        levels = [height(*((a+b)/2 + out*r + axis*x))
                  for x in np.linspace(-reach, reach, 7) for r in (.55, 1.6, 2.6)]
        threshold = plot["ground"] + plot.get("entranceRise", rises.get(name, 0))
        assert np.median(levels) <= threshold + .25, name


def test_station_stairs_and_viaduct_span(glb_triangles):
    entries = json.loads((ROOT / "game/assets/manifest/heritage.json").read_bytes())["assets"]
    stairs = {e["name"]: e["site"] for e in entries if "stair_bearing" in e.get("site", {})}
    assert len({s["station"] for s in stairs.values()}) == 12
    for key, site in stairs.items():
        z = glb_triangles(key)[:, :, 2] - site["ground"]
        assert z.min() < -1 and z.max() > 2.8, key
    bridge = glb_triangles("holborn-viaduct")
    assert bridge[:, :, 2].min() < 8.5 and bridge[:, :, 2].max() > 21
    # The lower carriageway must remain open in the ironwork.
    corners = bridge.reshape(-1, 3)
    middle = corners[np.hypot(corners[:, 0]-531580.5, corners[:, 1]-181513.46) < 6]
    assert len(middle) and middle[:, 2].min() > 14


def test_river_and_skyline_models(glb_triangles):
    manifest = json.loads((ROOT / "game/assets/manifest/heritage.json").read_bytes())
    sites = {r["name"]: r["site"] for r in manifest["assets"] if "structureWay" in r.get("site", {})}
    assert len({s["structureWay"] for s in sites.values()}) == 8
    for name, height in {"hms-belfast": 40, "hqs-wellington": 23, "golden-hinde": 26, "tattershall-castle": 14,
                         "one-blackfriars": 166, "seventy-st-mary-axe": 91, "st-helens-tower": 118, "shard-place": 99}.items():
        site = sites[name]
        triangles = glb_triangles(name)
        assert np.isfinite(triangles).all() and 3000 < len(triangles) <= 36000
        z = triangles[:, :, 2] - site["ground"]
        assert z.min() < 0 and abs(z.max() - height) < 2, name
        if name == "hms-belfast":
            east = triangles[:, :, 0] - site["e"]
            assert east.min() < -87 and east.max() > 87


def test_public_art_sites_and_mounts(glb_triangles):
    assets = ROOT / "game/assets"
    heritage = json.loads((assets / "manifest/heritage.json").read_bytes())["assets"]
    art = {row["name"]: row["site"] for row in heritage if "artNode" in row["site"]}
    assert len(art) == len({s["artNode"] for s in art.values()}) == 35
    assert [k for k, s in art.items() if "plaque" in s] == ["cable-battle"]
    pins = json.loads((assets / "manifest/destinations.json").read_bytes())["destinations"]
    views = json.loads((assets / "cameos/views.json").read_bytes())
    for key, site in art.items():
        pin = next(p for p in pins if p["id"] == key)
        assert (site["e"], site["n"]) == (pin["e"], pin["n"])
        assert key in views and pin["cameo"] == f"res://assets/cameos/{key}.webp"
        tris = glb_triangles(key)
        assert np.isfinite(tris).all() and 0 < len(tris) <= 36000
        z = tris[:, :, 2] - site["ground"]
        if "plaque" in site:
            mount = site.get("mount", 3.65)
            assert mount > 3 and abs((z.max()+z.min())/2-mount) < .02, key
        else:
            assert z.min() < 0 < z.max(), key
