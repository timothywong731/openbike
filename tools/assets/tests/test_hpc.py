"""Hyde Park Corner group (M10, E1): the rebuilt Wellington Arch and the two installed statues.

References: OSM way 24923117 (the arch) and 643034011 (the Achilles statue enclosure), the EA 1 m LiDAR DSM (cornice 15.0 m, attic
18.6-18.9 m, the quadriga plinth 19.6-19.9 m above the pavement; the Achilles pedestal 3.7 m above the grass), Commons photos look-only
(content/landmarks/SOURCES.md).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402

MODELS = ROOT / "game/assets/models"
MANIFEST = json.loads((ROOT / "game/assets/manifest/statues-hpc.json").read_text(encoding="utf-8"))
SITES = {a["name"]: a["site"] for a in MANIFEST["assets"]}
ARCH = (528445.05, 179799.05)        # HeritageDressing's site: the GLB's origin
GROUND = 14.28


def heritage_site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


def landmark(name):
    return glb_inspect.combine(glb_inspect.load(MODELS / "landmarks" / f"{name}.glb"))


def test_arch_fits_its_footprint_and_lidar_heights():
    v = landmark("wellington-arch").vertices
    east, north = v[:, 0] + ARCH[0], -v[:, 2] + ARCH[1]
    # OSM's outline (528436.4-528453.7 E, 179787.5-179809.6 N) and the LiDAR cornice (16 x 18 m), each within a metre
    assert 528435.5 < east.min() < 528437.5 and 528452.5 < east.max() < 528454.5
    assert 179788.5 < north.min() < 179790 and 179808 < north.max() < 179809.6
    assert abs(v[:, 1].max() - GROUND - 19.6) < 1e-3   # the plinth top; the statue stands on it
    assert len(landmark("wellington-arch").faces) <= 50000   # art bible: hero landmark LOD0


def test_arch_passage_is_open_for_the_lane():
    arch = landmark("wellington-arch")
    tris = arch.vertices[arch.faces]
    # along the passage (Godot x, east), across the lane's +-2.1 m (Godot z), from the road to 6 m up
    starts = np.array([(-12.0, GROUND + h, z) for h in np.arange(.2, 6.01, .2) for z in np.arange(-2.1, 2.11, .3)])
    ends = starts + [24.0, 0, 0]
    assert not glb_inspect._segment_hits(starts, ends, tris)
    # and the passage really is a passage: 3 m to either side is solid
    assert glb_inspect._segment_hits(np.array([(-12.0, GROUND + 3, 3.0)]), np.array([(12.0, GROUND + 3, 3.0)]), tris)


def test_statues_installed_from_the_ring_fenced_set():
    assert MANIFEST["dir"] == "res://assets/models/statues/"
    sources = {"wellington-quadriga": "quadriga", "achilles": "achilles"}
    for entry in MANIFEST["assets"]:
        name = entry["name"]
        assert entry["kit_only"] and entry["lod1"], name   # placed by StatueDressing, never by the kit
        for stem in (name, name + "-lod1"):
            shipped = MODELS / "statues" / f"{stem}.glb"
            built = ROOT / "tools/assets/statues" / sources[name] / f"{stem}.glb"
            assert shipped.read_bytes() == built.read_bytes(), stem


def test_quadriga_stands_on_the_arch_facing_west_down_the_passage():
    q = SITES["wellington-quadriga"]
    assert (q["e"], q["n"]) == ARCH == heritage_site("wellington-arch")
    assert abs(q["h"] - landmark("wellington-arch").vertices[:, 1].max()) < 1e-3
    assert abs(q["bearing"] - (270 + 0.44)) < 1e-6          # the arch's azimuth -90.44: its axis runs at bearing 90.44
    statue = glb_inspect.combine(glb_inspect.load(MODELS / "statues/wellington-quadriga.glb")).vertices
    half_w, half_l = q["scale"] * np.abs(statue[:, 0]).max(), q["scale"] * np.abs(statue[:, 2]).max()
    assert half_w < 3.3 and half_l < 3.95                   # inside the plinth top (6.6 x 7.9 m)
    assert 7 < q["scale"] * statue[:, 1].max() < 8          # photos: the group stands about 7-8 m over the plinth


def test_achilles_stands_on_its_pedestal_facing_south():
    a = SITES["achilles"]
    assert (a["e"], a["n"]) == heritage_site("achilles-pedestal")
    pedestal = landmark("achilles-pedestal").vertices
    assert abs(a["h"] - pedestal[:, 1].max()) < 1e-3
    assert abs(a["h"] - 20.8 - 3.7) < .05                    # 3.7 m over the grass round the mound (LiDAR)
    enclosure = [(528301.82, 180018.28), (528313.51, 180019.85), (528314.83, 180010.03), (528303.14, 180008.46)]
    (e0, n0), (e1, n1) = enclosure[0], enclosure[1]
    assert abs(a["bearing"] - (math.degrees(math.atan2(e1 - e0, n1 - n0)) + 90)) < .05   # square to the enclosure, front south
    xs, ns = zip(*enclosure)
    assert min(xs) < a["e"] < max(xs) and min(ns) < a["n"] < max(ns)


def test_apsley_house_stands_on_its_osm_footprint_at_its_lidar_height():
    # OSM way 120316250: front corners (528370.4, 179883.6) and (528399.3, 179894.7), the east wing to 528394-528400 E; the DSM roof
    # at 35-36.5 m against the front pavement's 16.9 m
    e0, n0 = heritage_site("apsley-house")
    v = landmark("apsley-house").vertices
    east, north, up = v[:, 0] + e0, -v[:, 2] + n0, v[:, 1]
    a = math.radians(21)
    along, across = (east - e0) * math.cos(a) + (north - n0) * math.sin(a), -(east - e0) * math.sin(a) + (north - n0) * math.cos(a)
    body = up > 19                                                   # above the forecourt railings and steps
    assert -16.2 < along[body].min() < -15.0 and 20.4 < along[body].max() < 21.4      # west face; the east wing
    assert -14.0 < across[body & (np.abs(along) > 8)].min() < -12.6                   # the front wall's sills, beside the portico
    assert 34.8 < np.percentile(up, 99) < 37.8 and up.max() < 37.8


def test_apsley_gate_sections_reach_their_lidar_heights():
    # The EA 1 m DSM (tile 528000_179500) sampled along the Screen's axis (origin 528321.14, 179867.14, azimuth 20.1; ground
    # 16.2-16.7): each section's top in absolute metres over the OSM plan's local x span (way 185548919), read as the DSM does:
    # the highest surface over a grid of vertical lines
    gate = landmark("apsley-gate")
    tris = gate.vertices[gate.faces]
    c, s = math.cos(math.radians(20.1)), math.sin(math.radians(20.1))
    for name, x0, x1, dsm in (("west arch", -3.94, 4.59, 26.35), ("west colonnade", 4.59, 14.17, 25.7),
                              ("central attic", 14.17, 24.78, 28.05), ("east colonnade", 24.78, 33.66, 25.75),
                              ("east arch", 33.66, 42.71, 26.4)):
        grid = [(x, y) for x in np.linspace(x0 + .5, x1 - .5, 12) for y in np.linspace(-3, 2, 11)]
        points = np.array([(x * c - y * s, 0, -(x * s + y * c)) for x, y in grid])
        top = np.nanmax(glb_inspect._vertical_hits(points, tris)[0])
        assert abs(top - dsm) < .5, (name, top, dsm)


def test_memorial_gate_piers_stand_on_osm_but_clear_the_constitution_hill_corridor():
    path = ROOT / "game/world_data/london_p1/graph.json"
    if not path.exists():
        pytest.skip("London world data (git-ignored) is missing")
    graph = json.loads(path.read_text(encoding="utf-8"))
    road = next(e for e in graph["edges"] if e["id"] == "constitution-hill")
    pts = np.array([(p["e"], p["n"]) for p in road["points"]])
    e0, n0 = heritage_site("memorial-gates")
    v = landmark("memorial-gates").vertices
    east, north, up = v[:, 0] + e0, -v[:, 2] + n0, v[:, 1]

    def off_centre(e, n):
        a, b = pts[:-1], pts[1:]
        t = np.clip(((e - a[:, 0]) * (b[:, 0] - a[:, 0]) + (n - a[:, 1]) * (b[:, 1] - a[:, 1])) / ((b - a) ** 2).sum(1), 0, 1)
        return np.hypot(e - a[:, 0] - t * (b[:, 0] - a[:, 0]), n - a[:, 1] - t * (b[:, 1] - a[:, 1])).min()
    for pe, pn, mapped in ((528558.7, 179804.6, True), (528572.2, 179804.3, True), (528558.1, 179785.1, False), (528571.6, 179784.45, False)):
        near = (np.abs(east - pe) < 2.5) & (np.abs(north - pn) < 4)
        ce, cn = (east[near].min() + east[near].max()) / 2, (north[near].min() + north[near].max()) / 2
        assert abs(ce - pe) < .35 and (abs(cn - pn) < .35 or mapped and 0 < pn - cn < .7), (pe, pn, ce, cn)
    low = up < up.min() + 3                                              # plinths and shafts, where a rider's corridor is
    assert min(off_centre(e, n) for e, n in zip(east[low], north[low])) > 1.9 + .2
