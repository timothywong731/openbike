"""Hyde Park west (M11, delivery plan E5 and E7): tools/assets/hyde_west.py's models against OSM and the EA 1 m LiDAR.

References: OSM ways 33849701, 633596100, 633596101, 379084043, 379084044, 633596102 (Hyde Park Barracks), the EA DSM (tiles
527000_179500 and 527500_179500: the tower's roof 106 m OD and its blades to 114.4 m; the blocks' roofs 30-31, 24, 23, 36, 40-41 and
25 m), the pediment gate in the DSM (527452-527471 E, 10-11 m off South Carriage Drive's centreline), content/landmarks/SOURCES.md.
"""
import math
import re
from pathlib import Path

import numpy as np
import pytest

import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ROOT / "game/assets/models/landmarks"


def heritage_site(model):
    text = (ROOT / "game/scripts/world/HeritageDressing.cs").read_text(encoding="utf-8")
    e, n = re.search(rf'\("{model}", ([\d.]+), ([\d.]+)\)', text).groups()
    return float(e), float(n)


def model(name):
    meshes = glb_inspect.load(LANDMARKS / f"{name}.glb")
    e0, n0 = heritage_site(name)
    return meshes, glb_inspect.combine(meshes), (e0, n0)


def bng(mesh, origin):
    v = mesh.vertices
    return v[:, 0] + origin[0], -v[:, 2] + origin[1], v[:, 1]


def tops(mesh, origin, points):
    """The highest surface over each BNG point, as the DSM sees it."""
    tris = mesh.vertices[mesh.faces]
    p = np.array([(e - origin[0], 0, -(n - origin[1])) for e, n in points])
    return np.nanmax(glb_inspect._vertical_hits(p, tris)[0], axis=1)


@pytest.fixture(scope="module")
def barracks():
    return model("hyde-park-barracks")


def test_barracks_is_one_hero_asset_in_three_materials(barracks):
    meshes, whole, _ = barracks
    assert sorted(m.name for m in meshes) == ["Brick", "Slate", "Stone"]
    assert 8000 < len(whole.faces) <= 50000                  # art bible: hero landmark LOD0


def test_tower_stands_on_its_footprint_at_its_lidar_height(barracks):
    _, whole, origin = barracks
    e, n, up = bng(whole, origin)
    high = up > 60
    # OSM 33849701 spans 527331.3-527352.5 E and 179703.8-179725.8 N; fins and corner piers stand up to 0.45 m proud
    assert 527330.3 < e[high].min() < 527331.6 and 527352.2 < e[high].max() < 527353.5
    assert 179702.8 < n[high].min() < 179704.1 and 179725.5 < n[high].max() < 179726.8
    assert 113.9 < up.max() < 114.8                            # the crown's blades (DSM p99 114.4 m OD)
    roof = tops(whole, origin, [(527342, 179715), (527338, 179709), (527346, 179720)])
    assert np.all(np.abs(roof - 105.5) < 1.0), roof              # the roof inside the crown (DSM 105-106)


@pytest.mark.parametrize("where, points, dsm", [
    ("633596100", [(527250, 179710), (527262, 179715)], 31.0),
    ("633596101", [(527285, 179713), (527310, 179714)], 30.0),
    ("riding school", [(527370, 179720), (527395, 179722)], 24.0),
    ("379084043 east", [(527415, 179720), (527425, 179725)], 31.0),
    ("379084044 west range", [(527425, 179699), (527435, 179700)], 23.0),
    ("main range ridge", [(527465, 179703), (527495, 179706)], 40.3),
    ("north wing", [(527505, 179725), (527515, 179730)], 36.0),
    ("633596102 south-west", [(527550, 179715), (527560, 179725)], 31.0),
    ("stables", [(527580, 179715), (527585, 179740)], 25.5),
])
def test_blocks_reach_their_dsm_roofs(barracks, where, points, dsm):
    _, whole, origin = barracks
    roof = tops(whole, origin, points)
    assert np.all(np.abs(roof - dsm) < 1.0), (where, roof, dsm)


def test_park_gate_and_wall_stand_on_the_frontage(barracks):
    meshes, _, origin = barracks
    stone = next(m for m in meshes if m.name == "Stone")
    e, n, up = bng(stone, origin)
    pediment = (np.abs(e - 527462) < 10) & (up > 24)
    # the pediment: 18 m wide, its apex 11 m over the pavement (DSM 12-13 m over the DTM's 17), 10 m off the centreline
    assert 527452 < e[pediment].min() < 527454 and 527470 < e[pediment].max() < 527472
    assert 28.5 < up[pediment].max() < 30.5
    assert 179734 < n[pediment].min() and n[pediment].max() < 179738
    brick = next(m for m in meshes if m.name == "Brick")
    e, n, up = bng(brick, origin)
    wall = (n > 179728) & (e > 527440) & (e < 527452)            # the wall west of the gate, along the drive
    assert wall.any() and 3.0 < up[wall].max() - up[wall].min() < 4.5


# Marble Arch (M11 refit, park_landmarks.marble): Historic England 1239534, the EA DSM (tile 527500_180500), OSM way 41772567.
MARBLE_AZIMUTH = math.radians(12.77)


def marble_point(x, y):
    """park_landmarks' local frame (x along the arch, y through it) in BNG."""
    c, s = math.cos(MARBLE_AZIMUTH), math.sin(MARBLE_AZIMUTH)
    return 527852.0 + x * c - y * s, 180968.0 + x * s + y * c


@pytest.fixture(scope="module")
def marble():
    return model("marble-arch")


def test_marble_arch_attic_at_its_lidar_height(marble):
    meshes, whole, origin = marble
    assert len(whole.faces) <= 25000                            # the London design's ceiling
    assert 40.3 < whole.vertices[:, 1].max() < 40.6              # DSM attic 40.45 m OD
    assert {m.name for m in meshes} <= {"Stone", "Iron", "Lantern glass"}


@pytest.mark.parametrize("x, crown", [(2.12, 36.10), (-3.31, 32.65), (7.54, 32.65)])
def test_marble_arch_openings_rise_to_their_measured_crowns(marble, x, crown):
    """Through each archway the first surface over the pavement is its soffit (the lanterns hang at y -0.75)."""
    _, whole, origin = marble
    tris = whole.vertices[whole.faces]
    e, n = marble_point(x, 1.5)
    hits = glb_inspect._vertical_hits(np.array([(e - origin[0], 0, -(n - origin[1]))]), tris)[0][0]
    hits = np.sort(hits[~np.isnan(hits)])
    assert abs(hits[hits > 28.0][0] - crown) < .15, hits[:4]


# Serpentine Bridge (M11 rebuild, route_landmarks.serpentine_bridge): OSM's five bridge ways, the EA DSM, Historic England 1217600.
BRIDGE_AZIMUTH = math.radians(64.9)


def bridge_point(x, y):
    """route_landmarks' bridge frame (x along the bridge to the north-north-east, y across to the west) in BNG."""
    c, s = math.cos(BRIDGE_AZIMUTH), math.sin(BRIDGE_AZIMUTH)
    return 526919.5 + x * c - y * s, 180172.8 + x * s + y * c


@pytest.fixture(scope="module")
def bridge():
    return model("serpentine-bridge")


def first_hits(mesh, origin, points, above):
    tris = mesh.vertices[mesh.faces]
    p = np.array([(e - origin[0], 0, -(n - origin[1])) for e, n in points])
    hits = glb_inspect._vertical_hits(p, tris)[0]
    return [np.sort(h[~np.isnan(h) & (h > above)]) for h in hits]


def test_bridge_parts_and_budget(bridge):
    meshes, whole, _ = bridge
    assert sorted(m.name for m in meshes) == ["Slate", "Stone"]   # stone, and the asphalt of its footways, cycleway and bridleway
    assert len(whole.faces) <= 27000


@pytest.mark.parametrize("x", [-27.2, -13.6, 0.0, 13.6, 27.2])
def test_five_segmental_arches_rise_to_their_crowns(bridge, x):
    """Under each river arch the first surface over the lake is the vault's crown, 18.3 m OD; beside it the vault is lower."""
    _, whole, origin = bridge
    crown, side = first_hits(whole, origin, [bridge_point(x, -3), bridge_point(x + 4.5, -3)], 15.0)
    assert abs(crown[0] - 18.3) < .05, crown[:3]
    assert 16.0 < side[0] < 17.5, side[:3]                       # segmental: radius 7.87 m, centre 10.43 m OD


@pytest.mark.parametrize("x", [-38.6, 38.6])
def test_dry_arches_at_each_end(bridge, x):
    _, whole, origin = bridge
    (crown,) = first_hits(whole, origin, [bridge_point(x, -3)], 14.0)
    assert abs(crown[0] - 17.2) < .05, crown[:3]                 # semicircular, 3.2 m across, springing at 15.6


def test_deck_spans_the_mapped_ways(bridge):
    """The faces stand where the DSM ends the deck, outside the five OSM ways (west footway +3.9 ... east footway -11.4)."""
    _, whole, origin = bridge
    c, s = math.cos(BRIDGE_AZIMUTH), math.sin(BRIDGE_AZIMUTH)
    e, n = whole.vertices[:, 0], -whole.vertices[:, 2]
    y = -e * s + n * c + (origin[0] - 526919.5) * -s + (origin[1] - 180172.8) * c
    deck = whole.vertices[:, 1] > 19.4                            # the balustrade
    assert -12.0 < y[deck].min() < -11.8 and 5.5 < y[deck].max() < 5.7
    road = first_hits(whole, origin, [bridge_point(x, 0) for x in (-30, 0, 30)], 19.0)
    assert all(abs(h[0] - 19.33) < .01 for h in road)              # under the game's road ribbon (19.29 + its lift)
