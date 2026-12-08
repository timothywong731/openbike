"""Nelson's Column (trafalgar.py) sits in Trafalgar Square's frame on its surveyed plan; Nelson and the four Landseer lions stand on it.

Sources: Historic England list entry 1276052 ("tall stepped plinth with lions at angles", NGR TQ3001780419); OpenStreetMap way
150920358 and its building:parts (the podium 1.7 m, the pedestal 14 m, the column 46 m), the lion nodes below, all with edges at
bearings 73.3 and 163.3 (mod 90); EA LiDAR 1 m DSM/DTM (the square 9.3 m OD, the podium top 11.0, the pedestal top 22.3-23.5 m);
the ring-fenced statues' recipes (tools/assets/statues/nelson, landseer-lion). (c) OpenStreetMap contributors, ODbL 1.0.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402

MODELS = ROOT / "game/assets/models"
SQUARE_YAW = 16.7            # the square frame: +u is bearing 90-16.7, -w is bearing 180-16.7
WHITEHALL = 180 - SQUARE_YAW  # 163.3, down Whitehall to Parliament
GROUND = 9.30                # the square round the column (EA LiDAR DTM 9.26-9.34 m OD)
MANIFEST = json.loads((ROOT / "game/assets/manifest/statues-trafalgar.json").read_text(encoding="utf-8"))
ENTRIES = {a["name"]: a for a in MANIFEST["assets"]}
# The OSM lion nodes (tourism=artwork, Landseer), converted to BNG with tools/worldbuild's geo.wgs84_to_bng
# (api.openstreetmap.org/api/0.6/map?bbox=-0.1300,51.5068,-0.1258,51.5092).
OSM_LIONS = {346364635: (530012.20, 180407.85), 346364721: (530006.84, 180425.87),
             346364767: (530030.35, 180413.23), 346364819: (530024.99, 180431.24)}


def heritage_site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


SITE = heritage_site("nelson-column")


def bearing(de, dn):
    return math.degrees(math.atan2(de, dn)) % 360


def diff(a, b, period=360):
    return abs((a - b + period / 2) % period - period / 2)


def column(part=None):
    meshes = glb_inspect.load(MODELS / "landmarks/nelson-column.glb")
    return glb_inspect.combine([m for m in meshes if part is None or m.name.endswith(part)]).vertices


def frame(v):
    """GLB vertices (x east, y up, z south) in the square frame: (u, w, height)."""
    t = math.radians(SQUARE_YAW)
    e, n = v[:, 0], -v[:, 2]
    return e * math.cos(t) + n * math.sin(t), -e * math.sin(t) + n * math.cos(t), v[:, 1]


def test_pedestal_is_square_to_the_square():
    u, w, h = frame(column("Portland Stone"))
    die = (h > GROUND + 6) & (h < GROUND + 11) & (np.hypot(u, w) < 4.2)
    assert np.abs(u[die]).max() < 2.9 and np.abs(w[die]).max() < 2.9   # square in the frame: the corners would reach 3.7 otherwise
    assert np.abs(u[die]).max() > 2.55 and np.abs(w[die]).max() > 2.55


def test_heights_follow_osm_and_lidar():
    u, w, h = frame(column())
    r = np.maximum(np.abs(u), np.abs(w))
    assert abs(h[(r > 2.0) & (r < 2.63) & (h < GROUND + 20)].max() - (GROUND + 14.0)) < .01     # the pedestal (OSM 14 m)
    assert abs(h[np.hypot(u, w) < 1.13].max() - (GROUND + 46.1)) < .01                          # the drum, the statue's feet
    assert abs(h[(r > 8) & (r < 14)].max() - 11.0) < .15                                         # the podium top: LiDAR 11.0
    assert h.min() < GROUND - .2                                                                 # footed below the paving


def test_four_bronze_reliefs_stand_out_of_the_die():
    u, w, h = frame(column("London Finish"))
    on_die = (h > GROUND + 5.7) & (h < GROUND + 11)
    for axis, sign in ((u, 1), (u, -1), (w, 1), (w, -1)):
        face = on_die & (sign * axis > 2.6) & (sign * axis < 2.95)
        depth = sign * axis[face] - 2.6
        assert face.sum() > 500 and depth.max() > .15 and depth.std() > .02, (sign, face.sum())


def test_nelson_stands_on_the_drum_facing_whitehall():
    s = ENTRIES["nelson"]["site"]
    assert (s["e"], s["n"]) == SITE
    assert abs(s["h"] - column()[:, 1].max()) < 1e-3          # the drum is the landmark's highest point
    assert abs(s["h"] - (GROUND + 46.1)) < .01                # the recipe's plinth_m above the square
    assert abs(s["bearing"] - WHITEHALL) < 1e-6
    recipe = json.loads((ROOT / "tools/assets/statues/nelson/recipe.json").read_text(encoding="utf-8"))
    assert recipe["plinth_m"] == 46.1


def test_lions_on_their_surveyed_spots_facing_outward():
    sites = ENTRIES["landseer-lion"]["sites"]
    assert len(sites) == 4
    found = set()
    v = column("Portland Stone")
    for s in sites:
        node, d = min(((k, math.dist((s["e"], s["n"]), p)) for k, p in OSM_LIONS.items()), key=lambda x: x[1])
        assert d < .5, (s, node, d)
        found.add(node)
        out = bearing(s["e"] - SITE[0], s["n"] - SITE[1])
        assert diff(s["bearing"], out) < .5, (s, out)              # outward, along the lion's own diagonal
        assert diff(s["bearing"] - (90 - SQUARE_YAW), 45, 90) < .5 # the diagonals of the square frame
        r = math.dist((s["e"], s["n"]), SITE)
        assert abs(r - 13.35) < .05                                # the OSM nodes: 13.2-13.4 m from the axis
        # its plinth: the arm's top at the lion's base, reaching past the 6.6 m slab's front
        de, dn = (s["e"] - SITE[0]) / r, (s["n"] - SITE[1]) / r
        along = v[:, 0] * de - v[:, 2] * dn
        across = np.abs(v[:, 0] * dn + v[:, 2] * de)
        arm = v[(across < 1.81) & (along > r - 3.3)]
        assert abs(arm[:, 1].max() - s["h"]) < 1e-3 and along[(across < 1.81)].max() > r + 3.3
        assert abs(s["h"] - (GROUND + 1.7)) < .01                  # OSM min_height 1.7
    assert found == set(OSM_LIONS)


def test_statues_installed_from_the_ring_fenced_set():
    assert MANIFEST["dir"] == "res://assets/models/statues/"
    for name, entry in ENTRIES.items():
        assert entry["kit_only"] and entry["lod1"], name
        for stem in (name, name + "-lod1"):
            assert (MODELS / f"statues/{stem}.glb").read_bytes() == (ROOT / f"tools/assets/statues/{name}/{stem}.glb").read_bytes()
    scene = (ROOT / "game/world/london_p1/trafalgar_statues.tscn").read_text(encoding="utf-8")
    assert 'Manifest = "statues-trafalgar"' in scene and "StatueDressing.cs" in scene


def test_landmark_is_scripted_geometry_in_two_draws():
    meshes = glb_inspect.load(MODELS / "landmarks/nelson-column.glb")
    assert sorted(m.name for m in meshes) == ["nelson-column_London Finish", "nelson-column_Portland Stone"]
    assert sum(len(m.faces) for m in meshes) < 50000            # the hero budget (art bible section 8)
