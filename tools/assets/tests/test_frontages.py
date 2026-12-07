"""The London frontage kit (tools/assets/frontages.py, delivery plan F1): every elevation the manifest lists, its width, budget and the
roofline the game fits to the building's height, and the roofscape's lead-dome corner turret.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_frontages.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "game/assets/models/frontages"
KIT = json.loads((ROOT / "game/assets/manifest/frontages.json").read_text(encoding="utf-8"))
FILES = [(family, f) for family in KIT["families"] for f in family["files"]]
SLATE = np.array([int("897f80"[i:i + 2], 16) / 255 for i in (0, 2, 4)])   # frontages.FINISH["roofslate"]
SLATE = np.where(SLATE <= .04045, SLATE / 12.92, ((SLATE + .055) / 1.055) ** 2.4)
LEAD = np.array([int("b0aeb7"[i:i + 2], 16) / 255 for i in (0, 2, 4)])   # frontages.FINISH["lead"]
LEAD = np.where(LEAD <= .04045, LEAD / 12.92, ((LEAD + .055) / 1.055) ** 2.4)
TURRET = KIT["turret"]


def bay(name):
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    positions, colours, tris = [], [], 0
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            positions.append(raw.accessor(gltf, binary, p["attributes"]["POSITION"]))
            colours.append(raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3])
            tris += len(raw.accessor(gltf, binary, p["indices"])) // 3
    return np.concatenate(positions), np.concatenate(colours), tris


def test_the_manifest_lists_every_frontage_once():
    assert sorted([f["file"] for _, f in FILES] + [TURRET["file"]]) == sorted(p.stem for p in MODELS.glob("*.glb"))
    assert len(FILES) == 72 and all(len(family["files"]) == 4 for family in KIT["families"])


@pytest.mark.parametrize("family,f", FILES, ids=[f["file"] for _, f in FILES])
def test_an_elevation_spans_its_bay_within_budget_and_tops_out_at_its_roofline(family, f):
    positions, colours, tris = bay(f["file"])
    assert tris <= 4500, "art bible: a frontage module's LOD0"
    width = family["width"]
    assert np.allclose([positions[:, 0].min(), positions[:, 0].max()], [-width / 2, width / 2], atol=.012)
    slate = (np.abs(colours / SLATE - 1) < .2).all(1) & (positions[:, 1] > 7)
    assert slate.any() == (f["roof"] == "mansard"), "only a mansard is slated"
    if f["roof"] in ("parapet", "mansard"):
        # A party-wall stack may stand at the bay's right end, above the roofline the game fits to the building's height.
        clear = positions[:, 0] < width / 2 - 1.1
        assert positions[clear, 1].max() == pytest.approx(f["height"], abs=.02)
    if f["roof"] == "mansard":
        assert positions[:, 1].max() > f["height"] + .8, "a mansard's chimney stack rises above it"


def test_each_family_with_a_roofline_has_two_parapets_then_two_mansards():
    own = {"CurtainWall", "Mews", "TudorCourt", "CarltonPavilion"}   # LondonFacades.HasRoofline
    for family in KIT["families"]:
        roofs = [f["roof"] for f in family["files"]]
        if family["bay"] not in own:
            assert roofs[2:] == ["mansard"] * 2 and "mansard" not in roofs[:2], family["bay"]


def test_the_corner_turret_is_a_lead_dome_on_a_drum_that_stands_in_the_roofline():
    """lead-dome-turret: the pivot on the drum's axis at the roofline, its foot buried below it, a lead dome and finial above, its
    street windows on the side that faces out (+Y in Blender, -Z in the GLB), its reach at and below the roofline as the manifest says."""
    positions, colours, tris = bay(TURRET["file"])
    assert tris <= 4500, "art bible: a frontage module's LOD0"
    assert positions[:, 1].max() == pytest.approx(TURRET["height"], abs=.01)
    assert positions[:, 1].min() < -2, "the drum's foot stands inside the corner, below the roofline"
    low = positions[:, 1] <= 1
    assert np.hypot(positions[low, 0], positions[low, 2]).max() == pytest.approx(TURRET["reach"], abs=.01)
    assert abs(positions[:, 0].min() + positions[:, 0].max()) < .1, "centred on its axis"
    lead = (np.abs(colours / LEAD - 1) < .1).all(1)
    assert lead.any() and positions[lead, 1].min() > 2.5, "the lead is the dome, above the cornice"
    assert 4 < positions[lead, 1].max() < TURRET["height"]
    # The windows (dark reveals) face the street: out along -Z, none on the back of the drum.
    dark = (colours.max(1) < .06) & (positions[:, 1] < 2.5)   # frontages.FINISH["reveal"]
    assert dark.any() and positions[dark, 2].max() < .5
