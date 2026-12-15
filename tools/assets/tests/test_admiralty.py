"""Admiralty Arch (tools/assets/admiralty.py), rebuilt from open references: its materials, its measured heights and its ridden
passage, checked on the exported GLB.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_admiralty.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
GLB = ROOT / "game/assets/models/landmarks/admiralty-arch.glb"
GRAPH = ROOT / "game/world_data/london_p1/graph.json"
ORIGIN = (529967.8, 180310.29)   # admiralty.ORIGIN: the GLB's x, -z are easting, northing from here; y is m OD
# admiralty.TONES by material
TONES = {
    "Portland Stone": ("d3c6af", "cdbea5", "d6cbb7", "d9d0be", "bdaf97", "ab9e86", "897f6e"),
    "London Finish": ("eee5d3", "b0aeb7", "897f80", "1c1b20", "59504e"),
    "London Glazing": ("526b7e", "d9a52a"),
}
SLATE, BRONZE = "897f80", "59504e"
LETTERING = ROOT / "build/lettering/admiralty.jsonl"
# The attic dedication's x-spans (m) in the Blender built-in font, stretched 1.43x, before it was set in Cinzel (2026-12-14)
OLD_SPANS = {"ANNO DECIMO EDWARDI SEPTIMI REGIS": 17.377, "VICTORIAE REGINAE CIVES GRATISSIMI MDCCCCX": 21.533}


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


@pytest.fixture
def logged_admiralty():
    if not LETTERING.exists():
        pytest.skip("no lettering log: build admiralty first (build/lettering/admiralty.jsonl)")
    return [json.loads(line) for line in LETTERING.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture(scope="module")
def parts():
    gltf, binary = raw.read(GLB)
    out = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            a = p["attributes"]
            out[gltf["materials"][p["material"]]["name"]] = dict(
                positions=raw.accessor(gltf, binary, a["POSITION"]), rgb=raw.accessor(gltf, binary, a["COLOR_0"])[:, :3],
                triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3))
    return out


def tone(part, hexcode):
    return np.abs(part["rgb"] - linear(hexcode)).max(1) < .004


def test_three_materials_each_tone_a_bible_swatch(parts):
    assert set(parts) == set(TONES), "three draw calls (0.12: thirteen)"
    for name, part in parts.items():
        known = np.any([tone(part, h) for h in TONES[name]], axis=0)
        assert known.all(), f"{name}: {np.unique(part['rgb'][~known].round(3), axis=0)[:5]} are not its swatches"


def test_hero_landmark_triangle_budget(parts):
    assert 18000 <= sum(len(p["triangles"]) for p in parts.values()) <= 50000


def test_measured_heights(parts):
    every = np.concatenate([p["positions"] for p in parts.values()])
    assert abs(every[:, 1].min() - 4.85) < .01, "the basement areas' floor"
    assert 38.3 < every[:, 1].max() < 38.5, "the attic flagpole's gilt ball"
    stone = parts["Portland Stone"]["positions"]
    body = stone[stone[:, 1] < 29.3]
    assert abs(body[:, 1].max() - 29.25) < .01, "the blind attic and its end blocks: LiDAR 29.2-29.3 m OD"
    above = stone[stone[:, 1] >= 29.3]
    assert np.ptp(above[:, 0]) < .2 and np.ptp(above[:, 2]) < .2, "only the flagpole stands above the attic"
    finish = parts["London Finish"]
    slate = finish["positions"][tone(finish, SLATE)]
    assert abs(slate[:, 1].max() - 26.0) < .01, "the dormered mansards: LiDAR 26.0 m OD"
    letters = finish["positions"][tone(finish, BRONZE)]
    assert 25.4 < letters[:, 1].min() and letters[:, 1].max() < 27.2, "the bronze inscription on the attic"
    # The impost under each arch's springing tops out 0.02 m below it (admiralty.passage): the springings measured on Diliff's photograph
    impost = stone[tone(parts["Portland Stone"], "d9d0be")][:, 1]
    for spring, what in ((14.13, "the carriage arches"), (10.60, "the pedestrian arches")):
        assert np.any(np.abs(impost - (spring - .02)) < .003), f"{what}' impost under their {spring} m springing"
    assert not np.any(np.abs(impost - (9.71 - .02)) < .003), "the 0.12 pedestrian springing, fitted to a supplied photo, is gone"


def test_the_ridden_passage_is_clear(parts):
    """Nothing within the Mall's ride width (+0.1 m) from 0.165 m to 6 m above its centreline through the arch."""
    if not GRAPH.exists():
        pytest.skip("local world data not present")
    edge = next(e for e in json.loads(GRAPH.read_text())["edges"] if e["id"] == "the-mall")
    line = np.array([(p["e"] - ORIGIN[0], -(p["n"] - ORIGIN[1]), p["h"]) for p in edge["points"]])
    every = np.concatenate([p["positions"] for p in parts.values()])
    near = every[np.hypot(every[:, 0], every[:, 2]) < 80]
    half = edge["widthM"] / 2 + .1
    for a, b in zip(line, line[1:]):
        step = b[[0, 1]] - a[[0, 1]]
        length = np.hypot(*step)
        if length == 0 or min(np.hypot(*a[[0, 1]]), np.hypot(*b[[0, 1]])) > 70:
            continue
        along = ((near[:, [0, 2]] - a[[0, 1]]) @ step) / length
        across = np.abs((near[:, 0] - a[0]) * step[1] - (near[:, 2] - a[1]) * step[0]) / length
        ground = a[2] + (b[2] - a[2]) * np.clip(along / length, 0, 1)
        inside = (along >= 0) & (along <= length) & (across < half) & (near[:, 1] > ground + .165) & (near[:, 1] < ground + 6)
        assert not inside.any(), f"vertices in the ride near {a.round(1)}: {near[inside][:3].round(2)}"


def test_dedication_is_set_in_the_roman_face_within_the_old_span(logged_admiralty):
    lines = {r["text"]: r for r in logged_admiralty}
    assert set(lines) == {"ANNO DECIMO EDWARDI SEPTIMI REGIS", "VICTORIAE REGINAE CIVES GRATISSIMI MDCCCCX"}
    for text, span in OLD_SPANS.items():
        assert lines[text]["font"] == "roman" and lines[text]["width"] <= span + 1e-6
