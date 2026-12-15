"""WP-B fences, hedges and walls (tools/assets/street_boundaries.py), checked on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_boundaries.py
"""
import json

import pytest

from test_street_barriers import BUDGET, ROOT, STREET, assets, check_rules, glb, names, sections_tile, slots

BOUNDARIES = assets("street_boundaries.py")
STATES = {
    "fence-closeboard": {1: [0]}, "fence-palisade": {2: [0]}, "fence-weldmesh": {2: [0]},
    "front-hedge-privet": {0: [0, 3]}, "front-hedge-laurel": {0: [0, 3]},   # shaggy lumps shown in state 1
    "dwarf-wall-brick-600": {0: [0], 1: [0]},
    "railing-on-wall": {0: [0], 1: [0], 2: [0, 10]},   # the bar a vandal took: slot 1, shown in state 0
    "brick-wall-tall": {0: [0, 3], 1: [0]},            # graffiti in state 1
}


@pytest.mark.parametrize("name,cls,far", names(BOUNDARIES))
def test_boundary_rules_and_tiling(name, cls, far):
    g = check_rules(STREET / f"{name}.glb", BUDGET[cls][far])
    if not name.startswith("wall-pier"):   # piers stand between sections
        sections_tile(g)


def test_lods_are_lighter():
    for name, _, lod in BOUNDARIES:
        assert lod, f"{name}: every boundary has a far LOD"
        assert len(glb(STREET / f"{name}-lod1.glb")["t"]) < len(glb(STREET / f"{name}.glb")["t"]), name


@pytest.mark.parametrize("name", sorted(STATES))
def test_paint_and_state_slots(name):
    assert slots(glb(STREET / f"{name}.glb")) == STATES[name]


def test_manifest():
    doc = json.loads((ROOT / "game/assets/manifest/street-boundaries.json").read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/street/"
    want = {n: (True, 29 if n.startswith(("fence", "front-hedge")) else 30) for n, _, _ in BOUNDARIES}
    assert {a["name"]: (a.get("lod1", False), a["kit_row"]) for a in doc["assets"]} == want
