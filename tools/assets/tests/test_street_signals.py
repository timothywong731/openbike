"""The 1.4 signal poles and controller (tools/assets/street_signals.py), checked on the exported GLBs with test_street_lighting's
shared checks.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_signals.py
"""
import pytest

import _variation as var
from test_street_lighting import (check_budget, check_finish, check_manifest, check_masks, check_no_brands, check_overhang,
                                  check_size_and_pivot, glb, manifest, swatches, with_lods)

SIGNALS = manifest("street-signals.json")
SW = swatches("street_signals.py")
STATES = {f"sticker-{c}": (0, 0b010) for c in "abcd"} | {"hood-long": (1, 0b001), "hood-short": (1, 0b010)} | \
    {"tag-a": (0, 0b010), "tag-b": (0, 0b010), "label-a": (1, 0b010), "label-b": (1, 0b010)}
POLE, MAST = (1200, 450), (1800, 700)
# name: (height m, (LOD0, LOD1) budget): the plan's 3.2 table
SPEC = {
    "signal-pole-primary": (3.62, POLE), "signal-pole-primary-plain": (3.62, POLE), "signal-pole-primary-puffin": (3.62, POLE),
    "signal-pole-cycle": (3.62, POLE), "signal-pole-secondary": (3.52, POLE), "signal-pole-secondary-b2b": (3.42, POLE),
    "signal-pole-secondary-high": (5.62, POLE), "signal-mast-arm": (6.52, MAST), "signal-mast-arm-twin": (6.52, MAST),
    "signal-cabinet-large": (1.42, (300, None)),
}


def test_manifest_is_the_frozen_row_24():
    assert set(SIGNALS) == set(SPEC)
    check_manifest(SIGNALS, {24})
    assert all(e["foot"] <= .3 for n, e in SIGNALS.items() if n != "signal-cabinet-large")
    assert not SIGNALS["signal-cabinet-large"].get("lod1")


@pytest.mark.parametrize("name", with_lods(SIGNALS))
def test_size_pivot_overhang(name):
    base = name.removesuffix("-lod1")
    check_size_and_pivot(name, SIGNALS[base], SPEC[base][0])
    check_overhang(name, SIGNALS[base])


@pytest.mark.parametrize("name", list(SIGNALS))
def test_budgets(name):
    check_budget(name, SIGNALS[name], SPEC[name][1])


@pytest.mark.parametrize("name", with_lods(SIGNALS))
def test_finish_masks_and_names(name):
    check_finish(name, SW)
    check_masks(name, SW, STATES)
    check_no_brands(name)


def codes(name):
    return {var.decode(tuple(uv))[1] for part in glb(name) for uv in part["mask"]}


@pytest.mark.parametrize("name", [n for n in SIGNALS if n.startswith("signal-pole") or n.startswith("signal-mast")])
def test_every_pole_has_its_stickers_and_both_visors(name):
    assert {var.state_code(0, 0b010), var.state_code(1, 0b001), var.state_code(1, 0b010)} <= codes(name)


def test_the_cabinet_has_graffiti_and_stickers():
    assert {var.state_code(0, 0b010), var.state_code(1, 0b010)} <= codes("signal-cabinet-large")
