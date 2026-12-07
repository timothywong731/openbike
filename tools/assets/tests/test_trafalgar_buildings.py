"""The buildings round Trafalgar Square (trafalgar_buildings.py) stand on their OSM footprints at the EA LiDAR's heights.

Heights: the EA LiDAR DSM over each building (m OD): the National Gallery's dome 40.2, its east cupola 36.0 and its front's
balustrade 28.5-30; St Martin's spire 68 (the DSM's top: the LiDAR misses the thin tip), ridge 31-32, eaves 28-29; Canada House's
square front 28-30, the attic over its centre 33, the block behind 43-46; South Africa House's front 29-30, its attic storeys 36;
Grand Buildings' mansard 42-44.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402

MODELS = ROOT / "game/assets/models/landmarks"
DATA = ROOT / "game/world_data/london_p1"
# name: (OSM building, chunk, frame origin and angle the script lays it out in)
BUILDINGS = {
    "national-gallery": ("osm-1387097848", "1059_361", (530018.74, 180419.57, 16.7)),
    "st-martin-in-the-fields": ("osm-30734422", "1060_361", (530093.98, 180540.79, 1.9)),
    "canada-house": ("osm-20346396", "1059_360", (529919.7, 180433.01, 106.7)),
    "south-africa-house": ("osm-30734455", "1060_360", (530094.86, 180466.32, 91.5)),
    "grand-buildings": ("osm-179717015", "1060_360", (530142.23, 180389.0, -15.1)),
}


def site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


def mesh(model):
    """The model's vertices in BNG metres (east, north, metres OD) as HeritageDressing places it, and its triangles."""
    e0, n0 = site(model)
    m = glb_inspect.combine(glb_inspect.load(MODELS / f"{model}.glb"))
    v = m.vertices
    return np.column_stack([v[:, 0] + e0, -v[:, 2] + n0, v[:, 1]]), np.asarray(m.faces)


def footprint(model):
    osm, chunk, _ = BUILDINGS[model]
    world = json.loads((DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))
    return np.array(next(b for b in world["buildings"] if b["id"] == osm)["footprint"])[:, :2]


def top_at(model, x, y):
    """The highest surface of the model over a point of its script's frame (metres OD)."""
    e, n, a = BUILDINGS[model][2]
    t = math.radians(a)
    v, f = mesh(model)
    pe, pn = e + x * math.cos(t) - y * math.sin(t), n + x * math.sin(t) + y * math.cos(t)
    a_, b_, c_ = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    d = (b_[:, 1] - c_[:, 1]) * (a_[:, 0] - c_[:, 0]) + (c_[:, 0] - b_[:, 0]) * (a_[:, 1] - c_[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    l1 = ((b_[:, 1] - c_[:, 1]) * (pe - c_[:, 0]) + (c_[:, 0] - b_[:, 0]) * (pn - c_[:, 1])) / d
    l2 = ((c_[:, 1] - a_[:, 1]) * (pe - c_[:, 0]) + (a_[:, 0] - c_[:, 0]) * (pn - c_[:, 1])) / d
    l3 = 1 - l1 - l2
    hit = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    assert hit.any(), (model, x, y)
    return (l1 * a_[:, 2] + l2 * b_[:, 2] + l3 * c_[:, 2])[hit].max()


@pytest.mark.parametrize("model", BUILDINGS)
def test_stands_on_its_osm_footprint(model):
    v, fp = mesh(model)[0], footprint(model)
    # out to its footprint's edges (porticoes inside them); South Africa House's balcony stands 2 m out over the pavement
    for k in (0, 1):
        assert fp[:, k].min() - 2.3 < v[:, k].min() < fp[:, k].min() + 1.0, (model, "min", k)
        assert fp[:, k].max() - 1.0 < v[:, k].max() < fp[:, k].max() + 2.3, (model, "max", k)


def test_national_gallery_heights():
    assert abs(top_at("national-gallery", .8, 105.05) - 40.2) < 1.2         # the dome and its lantern
    assert abs(top_at("national-gallery", 52.6, 107.75) - 36.0) < 1.2       # the east cupola
    assert 28.3 < top_at("national-gallery", -20, 105.15) < 30.0             # the front's balustrade


def test_st_martin_heights():
    assert 68 < top_at("st-martin-in-the-fields", -6.2, .3) < 75             # the spire above the DSM's top
    assert abs(top_at("st-martin-in-the-fields", 15, 0) - 31.7) < .8         # the ridge
    assert abs(top_at("st-martin-in-the-fields", 15, 12.7) - 29.0) < 1.0     # the balustrade over the eaves


def test_canada_house_heights():
    assert abs(top_at("canada-house", -18, -12) - 28.6) < 1.2                # the square front's range
    assert abs(top_at("canada-house", 1, -12) - 33.3) < 1.0                  # the attic over its centre (the street 9.9)
    assert abs(top_at("canada-house", 5, 20) - 44.5) < 1.5                   # the block behind


def test_south_africa_house_heights():
    assert abs(top_at("south-africa-house", 0, 6.0) - 29.8) < 1.0            # the front's balustrade
    assert abs(top_at("south-africa-house", 28, -6) - 36.3) < 1.0            # the attic storeys


def test_grand_buildings_heights():
    assert abs(top_at("grand-buildings", -10, 0) - 43.0) < 1.5               # the mansard


@pytest.mark.parametrize("model", BUILDINGS)
def test_scripted_geometry_in_few_draws(model):
    meshes = glb_inspect.load(MODELS / f"{model}.glb")
    names = sorted(m.name.split("_", 1)[1] for m in meshes)
    assert names in (["London Finish", "Portland Stone"], ["London Finish", "London Glazing", "Portland Stone"]), names
    assert sum(len(m.faces) for m in meshes) < 45000
