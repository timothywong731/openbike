"""Regent's Park (tools/assets/regents.py, mosque.py): each GLB stands on its OSM footprint at the LiDAR's heights, within budget, in the
art bible's palette; the survey they are built from re-measures the same from the raw data where a checkout has it.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_regents.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import _regents as spec  # noqa: E402

SURVEY = json.loads((ROOT / "tools/assets/regents_survey.json").read_text(encoding="utf-8"))
MODELS = ROOT / "game/assets/models/landmarks"
NAMES = [t["name"] for t in spec.TERRACES]
PALETTE = ["eadcc1", "e2d3b6", "cbbc9f", "897f80", "1c1b20", "3a4046", "f1ece0", "b0aeb7", "a8664a", "f2d9a0", "d9d0bd"]


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def load(name):
    """{material: (east-north-height vertices about the GLB's origin, rgba, triangles)}."""
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    out = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            a = p["attributes"]
            g = raw.accessor(gltf, binary, a["POSITION"])
            out[gltf["materials"][p["material"]]["name"]] = (np.column_stack([g[:, 0], -g[:, 2], g[:, 1]]),
                                                            raw.accessor(gltf, binary, a["COLOR_0"]),
                                                            len(raw.accessor(gltf, binary, p["indices"])) // 3)
    return out


def near_ring(points, ring):
    """Each point's distance to the ring's outline (0 inside it)."""
    r = np.asarray(ring)
    a, b = r, np.roll(r, -1, axis=0)
    p = points[:, None, :]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1)
    d = np.linalg.norm(p - (a + t[..., None] * ab), axis=-1).min(1)
    x, y = points[:, 0:1], points[:, 1:2]
    crosses = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0])
    return np.where(crosses.sum(1) % 2 == 1, 0.0, d)


def near_segment(points, a, b):
    a, b = np.asarray(a), np.asarray(b)
    t = np.clip(((points - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(points - (a + t[:, None] * (b - a)), axis=1) - 1.5   # the screen and its columns: 1.5 m either side


@pytest.mark.parametrize("name", NAMES)
def test_terrace_on_its_footprint_and_heights(name):
    data = SURVEY["terraces"][name]
    ((verts, rgba, tris),) = load(name).values()
    assert tris <= 50000, f"{name}: {tris} triangles > the hero landmark LOD0 budget"
    # Every vertex stands on one of its parts' footprints, within 3.2 m: porticoes, loggias and colonnades stand proud of the front,
    # cornices 0.45 m; nothing reaches further into the street. Arch screens stand between the blocks they join.
    d = np.min([near_ring(verts[:, :2], p["footprint"]) for p in data["parts"]]
               + [near_segment(verts[:, :2], a["a"], a["b"]) for a in data["arches"]], axis=0)
    assert d.max() <= 3.2, f"{name}: a vertex {d.max():.2f} m off its footprint"
    for p in data["parts"]:
        ring = np.asarray(p["footprint"])
        on = near_ring(verts[:, :2], p["footprint"]) < .05
        roofline = np.percentile(verts[on, 2], 99.5)
        # its roof (mansard or attic parapet) meets the LiDAR's roof band behind the front; chimneys and domes rise above it
        assert p["top"] - 1.0 <= roofline <= p["top"] + 3.5, (name, roofline, p["top"])
        assert verts[on, 2].min() <= p["base"], f"{name}: walls start above the lowest ground"
        assert ring.shape[0] >= 4


@pytest.mark.parametrize("name", NAMES + [lg["name"] for lg in spec.LODGES] + ["regents-gate-pier"])
def test_palette_and_one_material(name):
    meshes = load(name)
    assert list(meshes) == ["Stucco and finish"], f"{name}: one material, not {list(meshes)}"
    (_, rgba, _), = meshes.values()
    allowed = np.array([linear(c) for c in PALETTE])
    dist = np.abs(rgba[:, None, :3] - allowed[None]).max(-1).min(1)
    assert dist.max() < 2.5 / 255, f"{name}: a colour outside the palette"
    assert set(np.round(rgba[:, 3], 2)) <= {0.0, .5, .75, 1.0}, f"{name}: finish classes are alpha 0, 0.5, 0.75, 1"


@pytest.mark.parametrize("lg", spec.LODGES, ids=lambda lg: lg["name"])
def test_lodge_on_its_footprints_and_heights(lg):
    d = SURVEY["lodges"][lg["name"]]
    ((verts, rgba, _),) = load(lg["name"]).values()
    # every vertex on one of its outlines: the eaves band stands 0.3 m proud, sills 0.13 m
    near = np.min([near_ring(verts[:, :2], fp) for fp in d["footprints"]], axis=0)
    assert near.max() <= .5, f"{lg['name']}: a vertex {near.max():.2f} m off its outlines"
    for fp in d["footprints"]:   # each outline is built, from below the lowest ground
        on = near_ring(verts[:, :2], fp) < .05
        assert on.any() and verts[on, 2].min() <= d["base"]
    top = 7.6 if lg.get("canopy") else d["top"] - d["ground"]   # Hanover's LiDAR is canopy: Clarence's heights
    assert top <= verts[:, 2].max() - d["ground"] <= top + 2.0, (lg["name"], verts[:, 2].max() - d["ground"], top)
    glass = np.all(np.abs(rgba[:, :3] - linear("3a4046")) < 2 / 255, axis=1)
    rows = np.unique(np.round(verts[glass, 2] - d["ground"], 1))
    storeys = lg.get("storeys", 1)
    assert (rows.max() - rows.min() > 2.5) == (storeys > 1), f"{lg['name']}: a row of windows a storey ({storeys})"


def test_gate_pier_fits_the_generic_pier():
    ((verts, _, _),) = load("regents-gate-pier").values()
    assert np.abs(verts[:, :2]).max() <= .58, "wider than the 1.2 m generic pier it replaces: it would reach into the lane"
    assert 4.0 <= verts[:, 2].max() <= 5.0


def test_sussex_place_domes_where_the_lidar_peaks():
    ((verts, rgba, _),) = load("sussex-place").values()
    lead = np.all(np.abs(rgba[:, :3] - linear("b0aeb7")) < 2 / 255, axis=1)
    for x, y, h in SURVEY["terraces"]["sussex-place"]["parts"][0]["peaks"]:
        near = lead & (np.hypot(verts[:, 0] - x, verts[:, 1] - y) < 2.5)
        assert near.any() and abs(verts[near, 2].max() - h) < .5, (x, y, h)


def test_mosque_from_open_data():
    m = SURVEY["mosque"]
    site = np.array([527382.0, 182715.23])
    meshes = load("london-central-mosque")
    assert sorted(meshes) == ["Dome gold", "Stone"]
    gold = meshes["Dome gold"][0] + [*site, 0]
    stone = meshes["Stone"][0] + [*site, 0]
    dome = gold[np.hypot(gold[:, 0] - m["dome"][0], gold[:, 1] - m["dome"][1]) < m["dome_radius"] + .5]
    # the dome's crown at the LiDAR's, its widest ring the LiDAR disc's radius about its centre
    crown = dome[dome[:, 2] < m["dome"][2] + .1]
    assert abs(crown[:, 2].max() - m["dome"][2]) < .5
    widest = dome[np.argmax(np.hypot(dome[:, 0] - m["dome"][0], dome[:, 1] - m["dome"][1]))]
    assert abs(math.hypot(widest[0] - m["dome"][0], widest[1] - m["dome"][1]) - m["dome_radius"]) < .6
    # the minaret's cap reaches the LiDAR's top there; its finial rises to the list entry's ~44 m
    r = np.hypot(gold[:, 0] - m["minaret"][0], gold[:, 1] - m["minaret"][1])
    assert np.linalg.norm(gold - m["minaret"], axis=1).min() < .3, "the gold cap's point is not at the LiDAR's top"
    assert 42.5 < gold[r < 2][:, 2].max() - m["ground"] < 45
    # the ranges stand on the OSM outline, their roof at the LiDAR's
    d = near_ring(stone[:, :2], m["footprint"])
    assert d.max() < 3.0
    ranges = stone[(np.hypot(stone[:, 0] - m["minaret"][0], stone[:, 1] - m["minaret"][1]) > 4)
                   & (np.hypot(stone[:, 0] - m["dome"][0], stone[:, 1] - m["dome"][1]) > m["dome_radius"] + 1.5)]
    assert abs(ranges[:, 2].max() - m["ranges"]) < 1.0


def test_manifest_lists_every_glb_with_its_replaced_buildings():
    doc = json.loads((ROOT / "game/assets/manifest/regents.json").read_text(encoding="utf-8"))
    sited = {a["name"]: a for a in doc["assets"] if "site" in a}
    assert set(sited) == set(NAMES) | {lg["name"] for lg in spec.LODGES}
    for t in spec.TERRACES:
        a = sited[t["name"]]
        assert a["site"]["e"] == SURVEY["terraces"][t["name"]]["origin"][0] and a["site"]["bearing"] == 180
        assert set(a["replaces"]) == {f"osm-{w}" for p in t["parts"] for w in p["ways"]}
        assert a["batch"] in ("west", "south", "east")
    for lg in spec.LODGES:
        assert set(sited[lg["name"]]["replaces"]) == {f"osm-{w}" for w in lg["ways"]}
    for a in doc["assets"]:
        assert (MODELS / f"{a['name']}.glb").exists()


def test_park_bounds_are_the_manifests_and_hold_every_site():
    """The park's one source is regents.json's "park" (RegentsSet.InPark reads it; _regents.PARK too): every terrace and lodge
    stands inside it, so its gates are inside it as well."""
    doc = json.loads((ROOT / "game/assets/manifest/regents.json").read_text(encoding="utf-8"))
    e0, n0, e1, n1 = spec.PARK
    assert doc["park"] == dict(e0=e0, n0=n0, e1=e1, n1=n1)
    for a in doc["assets"]:
        if "site" in a:
            assert e0 < a["site"]["e"] < e1 and n0 < a["site"]["n"] < n1, a["name"]


LIDAR = ROOT / "tools/worldbuild/data/raw/lidar"


@pytest.mark.skipif(not (LIDAR / "dsm").exists(), reason="needs the EA LiDAR tiles (./build.ps1 -World)")
def test_survey_matches_lidar():
    """Four roof lines re-measured straight from the DSM: the committed survey is the data's, not a hand edit."""
    rasterio = pytest.importorskip("rasterio")
    for name in ("chester-terrace", "york-terrace-west", "park-crescent-east", "park-square-west"):
        t = SURVEY["terraces"][name]
        o = np.array(t["origin"])
        for p in t["parts"]:
            (a, b) = max(p["front"], key=lambda e: math.dist(*e))
            a, b = np.array(a) + o, np.array(b) + o
            mid = (a + b) / 2
            tile = LIDAR / "dsm" / f"{int(mid[0] // 500 * 500)}_{int(mid[1] // 500 * 500)}.tif"
            with rasterio.open(tile) as src:
                dx, dy = (b - a) / np.linalg.norm(b - a)
                hs = [next(src.sample([tuple(mid - np.array([dy, -dx]) * k)]))[0] for k in np.arange(2, 11)]
            assert abs(np.percentile(hs, 90) - p["top"]) < 1.5, (name, np.percentile(hs, 90), p["top"])
