"""The 1.4 street signs (tools/assets/street_signs.py): TSRGD signs, advance direction signs, name plates and finger posts, checked on
the exported GLBs with test_street_lighting's shared checks.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_signs.py
"""
import re

import numpy as np
import pytest

import _variation as var
from test_street_lighting import (ROOT, check_budget, check_finish, check_manifest, check_masks, check_no_brands, check_overhang,
                                  check_size_and_pivot, glb, linear, manifest, swatches, with_lods)

SIGNS = manifest("street-signs.json")
SW = swatches("street_signs.py")
SRC = (ROOT / "tools/assets/street_signs.py").read_text(encoding="utf-8")
STATES = {"post": (1, 0b001), "sign-sticker-a": (0, 0b010), "sign-sticker-b": (0, 0b010), "district-red": (0, 0b010),
          "name-ink": (1, 0b001), "ads-legend": (0, 0b001), "ads-route": (0, 0b001)}
ADS, PLATE, FINGER, SIGN = (700, 250), (150, None), (300, 120), (400, None)
# name: (height m, (LOD0, LOD1) budget)
SPEC = {
    "ads-sign": (3.69, ADS), "ads-sign-map": (3.95, ADS), "ads-sign-small": (3.6, ADS),
    "street-name-plate": (2.35, PLATE), "street-name-plate-posts": (.82, PLATE), "street-name-plate-cast": (2.36, PLATE),
    "cycle-finger-post-1": (3.06, FINGER), "cycle-finger-post-2": (3.06, FINGER), "cycle-finger-post-3": (3.06, FINGER),
    "sign-give-way": (2.75, SIGN), "sign-stop": (2.85, SIGN), "sign-no-right-turn": (2.7, SIGN), "sign-no-left-turn": (2.7, SIGN),
    "sign-no-u-turn": (2.7, SIGN), "sign-turn-left-ahead": (2.7, SIGN), "sign-turn-right-ahead": (2.7, SIGN),
    "sign-ahead-only": (2.7, SIGN), "sign-keep-left": (2.7, SIGN), "sign-bus-lane-ahead": (2.88, SIGN), "sign-bus-lane": (2.88, SIGN),
    "sign-cycle-lane": (2.88, SIGN), "sign-cycle-track": (2.7, SIGN), "sign-shared-route": (2.7, SIGN),
    "sign-red-route": (2.88, SIGN), "sign-school": (2.96, SIGN), "sign-hump": (2.75, SIGN), "sign-zone-20": (2.92, SIGN),
    "sign-no-motor-vehicles": (2.7, SIGN), "sign-no-cycling": (2.7, SIGN), "sign-cpz": (2.96, SIGN),
    "sign-plate-time": (2.35, SIGN), "sign-plate-distance": (2.25, SIGN), "sign-plate-text": (2.25, SIGN),
    "sign-bracket": (2.64, SIGN),
}
POSTED = [n for n, e in SIGNS.items() if e["kit_row"] == 26 and e.get("mount") != "column"]
# Generic words, real place names and road numbers: nothing else may be lettered (no brand, operator or borough name).
ALLOWED = {"GIVE", "WAY", "STOP", "Red", "route", "School", "ZONE", "Controlled", "zone", "Mon", "Fri", "Sat", "am", "pm", "yds",
           "Except", "buses", "Central", "London", "Hammersmith", "Richmond", "Ealing", "Chiswick", "Kensington", "A4", "A315", "A316",
           "-", "P"}


def test_manifest_is_the_frozen_rows_25_and_26():
    assert set(SIGNS) == set(SPEC)
    check_manifest(SIGNS, {25, 26})
    assert all(SIGNS[n]["stack"] > 0 for n in SIGNS if n.startswith("sign-plate-"))


@pytest.mark.parametrize("name", with_lods(SIGNS))
def test_size_pivot_overhang(name):
    base = name.removesuffix("-lod1")
    check_size_and_pivot(name, SIGNS[base], SPEC[base][0])
    if SIGNS[base].get("mount") == "wall":   # a name plate lies flat on the building face: nothing reaches out
        p = np.concatenate([part["positions"] for part in glb(name)])
        assert -p[:, 2].max() <= SIGNS[base]["foot"], name
    else:
        check_overhang(name, SIGNS[base])


@pytest.mark.parametrize("name", list(SIGNS))
def test_budgets(name):
    check_budget(name, SIGNS[name], SPEC[name][1])


@pytest.mark.parametrize("name", with_lods(SIGNS))
def test_finish_masks_and_names(name):
    check_finish(name, SW)
    check_masks(name, SW, {k: v for k, v in STATES.items() if not (name == "sign-bracket" and k == "post")})
    check_no_brands(name)


@pytest.mark.parametrize("name", POSTED)
def test_a_posted_sign_hides_its_post_and_carries_a_sticker(name):
    """Variation: the post on state slot 1 (shown in state 0, hidden when the sign is on a bracket), a sticker on slot 0."""
    codes = {var.decode(tuple(uv))[1] for part in glb(name) for uv in part["mask"]}
    assert {var.state_code(1, 0b001), var.state_code(0, 0b010)} <= codes, name


@pytest.mark.parametrize("name", ["ads-sign", "ads-sign-small"])
def test_a_direction_signs_legend_blanks_for_the_games_lettering(name):
    """Its words and route numbers on state slot 0 (shown in state 0); the far LOD's bars stay."""
    codes = {var.decode(tuple(uv))[1] for part in glb(name) for uv in part["mask"]}
    far = {var.decode(tuple(uv))[1] for part in glb(name + "-lod1") for uv in part["mask"]}
    assert var.state_code(0, 0b001) in codes and var.state_code(0, 0b001) not in far, name


@pytest.mark.parametrize("name", [n for n in SIGNS if n.startswith("street-name-plate")])
def test_name_plate_states(name):
    codes = {var.decode(tuple(uv))[1] for part in glb(name) for uv in part["mask"]}
    assert {var.state_code(0, 0b010), var.state_code(1, 0b001)} <= codes, name


@pytest.mark.parametrize("name", [n for n in SIGNS if n.startswith("sign-") and n != "sign-bracket"])
def test_a_sign_faces_blender_plus_y(name):
    """The plate's coloured face is toward Blender +Y (glTF -Z), the side placement turns to the traffic; its back is post grey."""
    grey = linear(SW["post-grey"])
    for part in glb(name):
        n, p, rgb = part["normals"], part["positions"], part["rgba"][:, :3]
        front = (n[:, 2] < -.99) & (p[:, 1] > 2.0)
        assert front.any() and not np.isclose(rgb[front], grey, atol=.01).all(axis=1).all(), "a coloured face toward -Z"
        back = (n[:, 2] > .99) & (p[:, 1] > 2.12) & (p[:, 2] < -.045)   # the plate's back, not the post's flats
        assert np.isclose(rgb[back], grey, atol=.01).all(), "the plate's back is the post's grey"


def test_legends_use_only_allowed_words():
    texts = re.search(r"^TEXTS = \[(.*?)\]", SRC, re.S | re.M).group(1)
    listed = set(re.findall(r'"([^"]+)"', texts))
    drawn = set(re.findall(r'(?:text|write)\(m, [^,]+, "([^"]+)"', SRC))
    drawn |= {s for row in re.findall(r'\((?:UP|LEFT|RIGHT|None), "([^"]*)", "([^"]*)"\)', SRC) for s in row if s}
    drawn |= {s for lines in re.findall(r"sub_plate\(m, \[([^\]]+)\]", SRC) for s in re.findall(r'"([^"]+)"', lines)}
    assert drawn and drawn <= listed, drawn - listed
    words = {w for s in listed for w in s.split() if not re.fullmatch(r"[0-9.]+", w)}
    assert words <= ALLOWED, words - ALLOWED
