"""Survey placement, scale and geometry checks on the London street landmarks."""
import ast
import csv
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
    assert len({s["way"] for s in SITES.values()}) == len(SITES) >= 682
    additions = [s for s in SITES.values() if "detail" in s]
    assert len(additions) >= 566
    assert len({s["title"] for s in additions}) == len(additions)
    for key, site in SITES.items():
        assert [by_id[key]["e"], by_id[key]["n"]] == site["site"]
        assert by_id[key]["name"] == site["title"]


def test_street_detail_does_not_assign_generic_facade_emblems():
    retired = {"wheel", "gear", "crest", "book", "dial", "rose"}
    assert not {k for k, site in SITES.items() if site.get("detail") in retired}
    # Street-facing edges run counterclockwise with the street to the right.
    for key, outward in {"acton-mosque": (1, 1), "ark-soane-academy": (-1, 0),
                         "ismaili-centre": (0, 1), "barnabas-soho": (-1, 0),
                         "blewcoat": (0, 1), "london-rowing": (1, 1), "poppy-factory": (-1, 0)}.items():
        a, b = np.array(SITES[key]["outline"][:2])
        dx, dy = b-a
        assert np.dot([dy, -dx], outward) > 0, key


def test_photo_elevations_have_individual_references():
    # Inspect the Blender module without importing bpy in the test environment.
    module = ast.parse((ROOT / "tools/assets/photo_elevations.py").read_bytes())
    tables = [node.value for node in module.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "FRONTS" for t in node.targets)]
    tables.extend(node.args[0] for node in ast.walk(module) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr == "update"
                  and isinstance(node.func.value, ast.Name) and node.func.value.id == "FRONTS")
    keys = [ast.literal_eval(key) for table in tables for key in table.keys]
    assert keys and len(keys) == len(set(keys))
    with (ROOT / "content/landmarks/photographs.csv").open(encoding="utf8", newline="") as source:
        rows = list(csv.DictReader(source))
    by_id = {row["id"]: row for row in rows}
    assert len(rows) == len(by_id)
    for key in keys:
        row = by_id[key]
        assert row["title"] == SITES[key]["title"]
        assert row["reference"].startswith("https://") and row["observation"] and row["credit"], key
    assert len({by_id[key]["reference"] for key in keys}) == len(keys)


def test_additional_photo_views_keep_candidates_separate():
    directory = ROOT / "content/landmarks"
    with (directory / "photographs.csv").open(encoding="utf8", newline="") as source:
        main = {r["id"]: r["reference"] for r in csv.DictReader(source)}
    with (directory / "photo_views.csv").open(encoding="utf8", newline="") as source:
        views = list(csv.DictReader(source))
    assert {r["review"] for r in views} == {"Compared", "Candidate"}
    with (directory / "photo_review.csv").open(encoding="utf8", newline="") as source:
        review = list(csv.DictReader(source))
    ids = {r["id"] for r in review}
    assert len(ids) == len(review)
    assert set(main) | {r["id"] for r in views} <= ids
    for row in review:
        assert row["follow_up"].strip()
        assert "file://" not in str(row).lower() and ":\\" not in str(row)
        if row["status"] == "Inconclusive":
            assert row["inconclusive_link"].startswith("https://")
        else:
            assert not row["inconclusive_link"]
    with (directory / "photo_research.csv").open(encoding="utf8", newline="") as source:
        research = list(csv.DictReader(source))
    for row in research:
        assert row["id"] in ids and row["research_link"].startswith("https://")
    leads = set(main) | {r["id"] for r in views + research}
    leads.update(r["id"] for r in review if r["status"] == "Inconclusive")
    for row in review:
        assert row["id"].removesuffix("-lod1") in leads, row["id"]
    assert len({(r["id"], r["reference"]) for r in views}) == len(views)
    for row in views:
        assert row["reference"].startswith("https://commons.wikimedia.org/wiki/File:")
        assert row["view"].strip() and row["credit"].strip()
        assert row["reference"] != main.get(row["id"])
    assert "Cambridge_Theatre" not in main["arts-theatre"]
    assert "Cameroon" not in main["ukraine-embassy"]
    assert "Gateway_Training_Centre" not in main["passmore-centre"]
    assert "Hilton" not in main.get("queens-park-hotel", "")


def test_cromwell_landmarks_face_the_connection():
    models = ["the-ark", "lamda", "st-pauls-studios", "west-kensington-station",
              "holiday-inn-kensington-forum", "gloucester-road-station", "baden-powell-house"]
    eastings = [SITES[key]["site"][0] for key in models]
    assert eastings == sorted(eastings)
    assert all(178300 < SITES[key]["site"][1] < 179000 for key in models)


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
        # Some entrances face the opposite side of the mapped footprint.
        edge = {"beit-hall": 15, "waterloo-ambulance-station": 4, "shepherds-bush-rail": 2,
                "fenchurch-station": 2, "high-street-kensington-station": 2,
                "house-left-behind": 1, "gloucester-road-station": 8, "embassy-of-algeria": 1}.get(name, 0)
        a, b = np.array(plot["outline"][edge:edge+2]) + plot["site"]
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


@pytest.mark.parametrize("key,top", [
    ("prince-henrys-room", 13.52),  # flagstaff
    ("city-information-centre", 5.0),  # folded roof, excluding tree returns
    ("vintners-hall", 18.91),  # chimney
    ("bank-one-princes-street", 34.81),
    ("walbrook-building", 40.17),
    ("counting-house-cornhill", 22.38),
])
def test_city_street_heights_and_evidence(key, top, glb_triangles):
    site = SITES[key]
    assert abs(glb_triangles(key)[:, :, 2].max() - site["ground"] - top) < .1
    with (ROOT / "content/landmarks/photographs.csv").open(encoding="utf8", newline="") as f:
        reference = next(row for row in csv.DictReader(f) if row["id"] == key)
    assert reference["title"] == site["title"]
    assert reference["reference"].startswith("https://commons.wikimedia.org/wiki/File:")
    assert reference["credit"] and reference["observation"]
