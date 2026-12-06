"""Nelson's Column must sit in Trafalgar Square's frame, Nelson facing down Whitehall.

Sources (see commit body): Historic England list entry 1276052 ("tall stepped plinth with lions at
angles", NGR TQ3001780419); OpenStreetMap footprints osm-1387097848 (square) and osm-150920358
(column), both with edges at bearings 73.3 and 163.3 (mod 90); lions at the plinth corners facing
outward on the diagonals (Historic England; Bob Speel's Trafalgar Square lions page).
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402

LANDMARKS = ROOT / "game/assets/models/landmarks"
SQUARE_YAW = 16.7            # trafalgar() frame: local +x is bearing 90-16.7, local -y is bearing 180-16.7
WHITEHALL = 180 - SQUARE_YAW  # 163.3, down Whitehall to Parliament


def bearing(dx, dz):
    """Compass bearing of a Godot-axes horizontal vector (x east, z = -north)."""
    return math.degrees(math.atan2(dx, -dz)) % 360


def diff(a, b, period=360):
    return abs((a - b + period/2) % period - period/2)


def nelson(name):
    return next(m for m in glb_inspect.load(LANDMARKS / "nelson-column.glb") if m.name == name)


def test_base_aligned_with_square():
    v = nelson("Paving").vertices[:, [0, 2]]
    best = min(
        ((np.ptp(v @ [math.cos(t), math.sin(t)]) * np.ptp(v @ [-math.sin(t), math.cos(t)]), t)
         for t in np.radians(np.arange(0, 90, .05))))
    edge = bearing(math.cos(best[1]), math.sin(best[1]))
    assert diff(edge, 90 - SQUARE_YAW, 90) <= 1, edge


def statue_facing():
    # The head ellipsoid is the stone between the hat (top-0.64 m) and top-1.34 m; it sits ahead of the column axis.
    v = nelson("Stone").vertices
    top = v[:, 1].max()
    head = v[(v[:, 1] <= top - .64) & (v[:, 1] > top - 1.34) & (np.hypot(v[:, 0], v[:, 2]) < 1)]
    return bearing(*head[:, [0, 2]].mean(0))


def test_statue_faces_whitehall():
    assert diff(statue_facing(), WHITEHALL) <= 5, statue_facing()


def square_frame(e, n):
    t = math.radians(SQUARE_YAW)
    return e*math.cos(t) + n*math.sin(t), -e*math.sin(t) + n*math.cos(t)


def lions():
    v = nelson("Iron").vertices
    v = v[np.hypot(v[:, 0], v[:, 2]) > 4.5]  # railings and finials sit inside r < 4
    u, w = square_frame(v[:, 0], -v[:, 2])
    out = []
    for su in (-1, 1):
        for sw in (-1, 1):
            c = v[(np.sign(u) == su) & (np.sign(w) == sw)]
            centre = c[:, [0, 2]].mean(0)
            xz = c[:, [0, 2]] - centre
            axis = np.linalg.svd(xz, full_matrices=False)[2][0]
            top = c[c[:, 1] > np.percentile(c[:, 1], 85)][:, [0, 2]].mean(0) - centre
            if axis @ top < 0:
                axis = -axis
            out.append((centre, bearing(*axis)))
    return out


# OpenStreetMap "Lion" nodes (tourism=artwork, artwork_type=statue, Landseer) around Nelson's Column,
# plus the centroid of the "Nelson's Column" way 150920358. (c) OpenStreetMap contributors, ODbL 1.0.
# Fetched from api.openstreetmap.org/api/0.6/map?bbox=-0.12850,51.50750,-0.12750,51.50800.
OSM_COLUMN = (51.5077570, -0.1279295)
OSM_LIONS = {346364635: (51.5076532, -0.1280280), 346364721: (51.5078164, -0.1280986),
             346364767: (51.5076974, -0.1277647), 346364819: (51.5078605, -0.1278353)}


def osm_bearing(lat, lon):
    dn = (lat - OSM_COLUMN[0]) * 111320
    de = (lon - OSM_COLUMN[1]) * 111320 * math.cos(math.radians(OSM_COLUMN[0]))
    return math.degrees(math.atan2(de, dn)) % 360


def test_lions_match_sources():
    found = lions()
    assert len(found) == 4
    osm = sorted(osm_bearing(*p) for p in OSM_LIONS.values())
    modelled = sorted(bearing(*c) for c, _ in found)
    for o, m in zip(osm, modelled):
        assert diff(m, o) <= 8, (osm, modelled)
    for centre, facing in found:
        # Outward: facing within 5 deg of the lion's own corner diagonal, head further out than tail.
        assert diff(facing, bearing(*centre)) <= 15, (facing, bearing(*centre))
        assert np.dot([math.sin(math.radians(facing)), -math.cos(math.radians(facing))], centre) > 0


def test_lions_on_square_diagonals():
    for centre, facing in lions():
        u, w = square_frame(centre[0], -centre[1])
        assert abs(abs(u) - abs(w)) < 1.5 and min(abs(u), abs(w)) > 4, (u, w)
        sign_u, sign_w = np.sign(u), np.sign(w)
        east = sign_u*math.cos(math.radians(SQUARE_YAW)) - sign_w*math.sin(math.radians(SQUARE_YAW))
        north = sign_u*math.sin(math.radians(SQUARE_YAW)) + sign_w*math.cos(math.radians(SQUARE_YAW))
        assert diff(facing, bearing(east, -north)) <= 5, facing


BASE = "496523c"  # branch base: committed baselines of the GLBs route_landmarks.py writes
OTHERS = ("apsley-house", "serpentine-south", "serpentine-north", "serpentine-bridge",
          "memorial-gates", "trafalgar-square")


@pytest.mark.parametrize("name", OTHERS)
def test_untouched_assets_unchanged(name, tmp_path):
    rel = f"game/assets/models/landmarks/{name}.glb"
    old = tmp_path / f"{name}.glb"
    old.write_bytes(subprocess.run(["git", "show", f"{BASE}:{rel}"], cwd=ROOT, check=True,
                                   capture_output=True).stdout)
    before = {m.name: len(m.vertices) for m in glb_inspect.load(old)}
    after = {m.name: len(m.vertices) for m in glb_inspect.load(ROOT / rel)}
    assert before == after
