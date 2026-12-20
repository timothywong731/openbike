"""The extra London sites share a single world frame with the ride."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import glb_inspect
import _glb_helpers

ASSETS = ROOT / "game/assets"
SITES = {m["name"]: m for m in json.loads((ASSETS / "manifest/heritage.json").read_text())["assets"]}

# Origin on the mapped footprint or bridge axis, highest point in m OD.
SURVEY = {
    "one-canada-square": (537550, 180303.7, 244.5),
    "eight-canada-square": (537693.1, 180363.3, 210.5),
    "newfoundland": (537165.7, 180216.3, 226),
    "one-park-drive": (537868.1, 180017, 212),
    "royal-albert-hall": (526604.2, 179583, 64.8),
    "great-pagoda": (518469.9, 176077.3, 57.15),
    "palm-house": (518655.6, 176948.2, 25.28),
    "richmond-gate-lodge": (518490.6, 173703.9, 51.45),
    "hammersmith-bridge": (522974, 178095, 24.79),
    "albert-bridge": (527401, 177511, 33.59),
    "adams-plaza": (537560.5, 180388.79, 10.84),
    "canada-square-link": (537569.35, 180392.3, 14.24),
    "jubilee-place": (537531.74, 180190.59, 9.49),
    "crossrail-place-edge": (537682.3, 180436.99, 21.59),
    "station-clocks": (537538, 180156, 11.2),
    "bank-street-quay": (537335, 180152, 12.1),
    "churchill-quay": (537852, 180222, 11.94),
    "cabot-fountain": (537313, 180339, 17.61),
    # 1.6.2 bridges: the tops of the towers' gilt galleons (the LiDAR's tower tops are 16.1-16.6 m over the deck)
    "chelsea-bridge": (528568.145, 177789.165, 28.75),
    "london-bridge": (532806, 180521, 16.26),   # its parapets' coping at the crown
    "pavilion-of-the-fountains": (526703.3, 180690.9, 28.54),
    "italian-gardens-fountains": (526710.8, 180646.2, 18.36),
    # 1.6.4 bridges-ridden
    "waterloo-bridge": (530837, 180428, 16.07),   # its parapets' coping at the crown
    "blackfriars-bridge": (531637, 180700, 13.97),
    "kew-bridge": (519002, 177845, 12.56),
}


WHARF = json.loads((ROOT / "tools/assets/wharf_survey.json").read_bytes())
PLOTS = json.loads((ROOT / "tools/assets/wharf_plots.json").read_bytes())
GLAZED_ROOFS = {name for name, _, kind, *_ in PLOTS.values() if kind in ("vault", "shell", "arcade", "lattice")}
SURVEY.update({name: (*WHARF[key]["site"], roof) for key, (name, roof, *_) in PLOTS.items()})


DISTRICTS = json.loads((ROOT / "tools/assets/districts.json").read_bytes())


@pytest.mark.parametrize("name", [*SURVEY, *DISTRICTS])
def test_footprint_height_finish_and_budget(name):
    plot = DISTRICTS.get(name)
    if plot:
        e, n = plot["site"]
    else:
        e, n, h = SURVEY[name]
    assert SITES[name]["site"] == {"e": e, "n": n}
    assert SITES[name]["kit_only"] and "lod1" not in SITES[name]
    path = ASSETS / "models/landmarks" / (name + ".glb")
    gltf, _ = _glb_helpers.read(path)
    assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"])
    mesh = glb_inspect.combine(glb_inspect.load(path))
    budget = 22000 if name in ("foreign-office", "defence-main", "treasury", "cabinet-office") else 15500 if name == "quadrant-north" else 15000
    budget = (plot or {}).get("budget", budget)
    assert len(mesh.faces) <= budget
    v = mesh.vertices
    assert np.isfinite(v).all()
    # The roof datum is the surface of the glass. The ribs above it have up to .34 m radius.
    if plot:
        assert min(v[:, 1]) <= plot["ground"]
        assert max(v[:, 1]) >= plot["eaves"] - .3
        # Ground plan may have projecting porches, steps or a marquee.
        for east, north in plot["outline"]:
            assert np.min(np.hypot(v[:, 0] - east, v[:, 2] + north)) < .03
    else:
        assert max(v[:, 1]) == pytest.approx(h, abs=.35 if name in GLAZED_ROOFS else .1)


def test_acton_town_hall_steps_clear_high_street_and_retain_the_downhill_plinth():
    v = glb_inspect.combine(glb_inspect.load(ASSETS / "models/landmarks/acton-town-hall.glb")).vertices
    front = v[(abs(v[:, 0] - 13.5) < 7) & (v[:, 2] < -26), 1]
    # The two steps on the portico meet the 16.8–17.1 m pavement. The rear court drops to 14.3 m.
    assert np.count_nonzero((17.1 < front) & (front < 17.25)) >= 4
    assert np.count_nonzero((17.3 < front) & (front < 17.5)) >= 4
    assert v[:, 1].min() < 14.3 and v[:, 1].max() == pytest.approx(37.2, abs=.01)


def test_cannon_street_station_carries_its_offices_over_upper_thames_street():
    mesh = glb_inspect.combine(glb_inspect.load(ASSETS / "models/landmarks/cannon-street-station.glb"))
    v = mesh.vertices
    t = np.radians(74.9)
    u = v[:, 0] * np.cos(t) - v[:, 2] * np.sin(t)
    # Test triangle extents, so a single wall across the whole street fails even with its vertices outside.
    along, h = u[mesh.faces], v[mesh.faces, 1]
    crossing = (along.max(axis=1) > 6) & (along.min(axis=1) < 18) & (h.max(axis=1) > 5)
    assert h[crossing].min() == pytest.approx(11.78, abs=.01)


def test_supreme_court_tower_and_glazing():
    """The tower's turrets reach the DSM crown (38.5 m OD); the recessed windows are on the glazing material (rich materials, night)."""
    path = ASSETS / "models/landmarks/supreme-court.glb"
    gltf, _ = _glb_helpers.read(path)
    assert {"District Stone", "Heritage Window"} <= {m["name"] for m in gltf["materials"]}
    v = glb_inspect.combine(glb_inspect.load(path)).vertices
    assert 38.3 <= max(v[:, 1]) <= 41


# 1.6.2 bridges: the hero bridges whose decks the rides cross (road_structures.MODELLED draws no generic deck under them)
GRAPH = ROOT / "game/world_data/london_p1/graph.json"


@pytest.mark.skipif(not GRAPH.exists(), reason="london_p1 not built")
@pytest.mark.parametrize("name, edges", [("chelsea-bridge", {"chelsea-bridge"}),
                                         ("london-bridge", {"london-bridge", "king-william-street-b"}),
                                         ("waterloo-bridge", {"waterloo-bridge"}),
                                         ("blackfriars-bridge", {"blackfriars-bridge"}),
                                         ("kew-bridge", {"kew-bridge"})])   # 1.6.4 bridges-ridden
def test_hero_bridge_deck_is_the_ridden_road(name, edges):
    """Along the ridden road over the bridge the model's top surface lies just under the ribbon (the road + 0.15 m) at the centreline
    and 1.9 m either side, so there is no gap under the ride and nothing of the model stands in the lane."""
    e0, n0 = SITES[name]["site"]["e"], SITES[name]["site"]["n"]
    mesh = glb_inspect.combine(glb_inspect.load(ASSETS / "models/landmarks" / (name + ".glb")))
    tris = mesh.vertices[mesh.faces]
    lo, hi = tris[..., [0, 2]].reshape(-1, 2).min(0), tris[..., [0, 2]].reshape(-1, 2).max(0)
    edges_pts = [p for x in json.loads(GRAPH.read_text(encoding="utf-8"))["edges"] if x["id"] in edges for p in x["points"]]
    checked = 0
    for a, b in zip(edges_pts, edges_pts[1:]):
        d = np.array([b["e"] - a["e"], b["n"] - a["n"]])
        side = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        for off in (-1.9, 0, 1.9):
            x, north = a["e"] - e0 + side[0] * off, a["n"] - n0 + side[1] * off
            if not (lo[0] < x < hi[0] and lo[1] < -north < hi[1]):
                continue
            hits, _ = glb_inspect._vertical_hits(np.array([[x, 0, -north]]), tris)
            if np.isnan(hits).all():
                continue
            top = np.nanmax(hits)
            assert a["h"] - .05 < top <= a["h"] + .15, (name, a, off, top)
            checked += 1
    assert checked > 200
