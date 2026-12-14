"""Furniture 1.4 WP-C shop props (tools/assets/shop_props.py), with the street-clutter checks (test_street_clutter.check_*).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_shop_props.py
"""
import numpy as np

import _variation as var
import test_street_clutter as sc

S = var.state_code


def budgets(name):
    return (2500, 800) if name.startswith(("market", "newsstand", "trolley-")) else (400, 150)


def test_shapes_budgets_and_lods():
    sc.check_family("shop-props", budgets)


def test_paint_slots_and_states():
    assert sc.check_uv2("shopping-trolley") == ({1}, {S(0, 2)})            # the handle; bags in the basket
    assert sc.check_uv2("newsstand") == ({1}, {S(0, 1), S(0, 2)})          # shutter down / up
    assert sc.check_uv2("trolley-bay-4") == ({1}, {S(0, 2), S(1, 2), S(2, 2)})
    assert sc.check_uv2("trolley-bay-2") == ({1}, {S(0, 2), S(1, 2)})
    for n in ("a-board-chalk", "cafe-barrier-glass", "market-stall-fruit"):
        assert sc.check_uv2(n) == ({1}, set()), n


def test_nested_rows_are_one_pitch_apart():
    """trolley-row-n is n trolleys 0.24 m apart, each 12 mm higher than the one before."""
    for n in (4, 8):
        p = np.concatenate([q["positions"] for q in sc.glb(f"trolley-row-{n}")[1]])
        one = np.concatenate([q["positions"] for q in sc.glb("shopping-trolley-lod1")[1]])
        length = np.ptp(p[:, 2])
        assert abs(length - (np.ptp(one[:, 2]) + (n - 1) * .24)) < .02, (n, length)
        assert abs(p[:, 1].max() - (1.02 + (n - 1) * .012)) < .01


def test_posters_use_the_atlas():
    sc.check_posters("shop-props")


def test_no_brand_names():
    sc.check_no_brands("shop-props")
