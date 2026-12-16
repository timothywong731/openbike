"""1.6.4 bridges-river: the Thames bridges no ride crosses (tools/assets/_bridges_river.py, bridges_river_<name>.py)."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import glb_inspect
import _glb_helpers

ASSETS = ROOT / "game/assets"
SURVEY = json.loads((ROOT / "tools/assets/lm164_bridges_river_survey.json").read_text(encoding="utf-8"))
SITES = {m["name"]: m for m in json.loads((ASSETS / "manifest/heritage.json").read_text())["assets"]}
NEARBY = (ROOT / "src/OpenBike.Core/World/NearbySite.cs").read_text(encoding="utf-8")
BUILT = list(SURVEY)


def arms(model):
    """The OSM ids NearbySite.ReplacedBy maps to model."""
    out = set()
    for ids, name in re.findall(r'((?:"osm-[\d-]+"\s*(?:or\s*)?)+)\s*=>\s*"([\w-]+)"', NEARBY):
        if name == model:
            out |= set(re.findall(r'"(osm-[\d-]+)"', ids))
    return out


@pytest.mark.parametrize("name", BUILT)
def test_sited_finished_and_replacing_its_ways(name):
    p = SURVEY[name]
    assert SITES[name]["site"] == {"e": p["site"][0], "n": p["site"][1]} and SITES[name]["kit_only"]
    assert arms(name) == set(p["ways"])
    path = ASSETS / "models/landmarks" / (name + ".glb")
    gltf, _ = _glb_helpers.read(path)
    assert all("COLOR_0" in q["attributes"] for m in gltf["meshes"] for q in m["primitives"])
    assert len(glb_inspect.combine(glb_inspect.load(path)).faces) <= 15000
    assert path.stat().st_size < 1.5e6


@pytest.mark.parametrize("name", BUILT)
def test_deck_follows_the_lidar_and_piers_stand_in_the_river(name):
    """Along the middle half of the axis the model's top lies within 1.5 m of the DSM crown (its parapets, lamps and arches over it
    excepted: the highest hit under 2 m above the crown is taken); its lowest vertex is in the river."""
    p = SURVEY[name]
    mesh = glb_inspect.combine(glb_inspect.load(ASSETS / "models/landmarks" / (name + ".glb")))
    tris = mesh.vertices[mesh.faces]
    assert mesh.vertices[:, 1].min() < p["river"]
    b = math.radians(p["bearing"])
    checked = 0
    for y, crown, _ in p["profile"]:
        if abs(y) > p["length"] / 4:
            continue
        # The two walks flank the survey axis, which follows the railway.
        for x in ((-21, 28.5) if name == "golden-jubilee-bridges" else (0,)):
            east, north = y * math.sin(b) + x * math.cos(b), y * math.cos(b) - x * math.sin(b)
            hits, _ = glb_inspect._vertical_hits(np.array([[east, 0, -north]]), tris)
            h = hits[np.isfinite(hits) & (hits < crown + 2)]
            assert len(h) and abs(h.max() - crown) < 1.5, (name, x, y, crown, h)
            checked += 1
    assert checked >= 10
