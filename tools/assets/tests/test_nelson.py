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


def test_lions_match_sources():
    # Corner positions in the square's frame (u along local +x, v along local +y), facing outward on the diagonal.
    found = lions()
    assert len(found) == 4
    for centre, facing in found:
        u, w = square_frame(centre[0], -centre[1])
        assert abs(abs(u) - abs(w)) < 1.5 and min(abs(u), abs(w)) > 4, (u, w)  # at a corner, not on an axis
        outward = bearing(math.sin(math.radians(90 - SQUARE_YAW))*np.sign(u) + math.sin(math.radians(-SQUARE_YAW))*np.sign(w),
                          -(math.cos(math.radians(90 - SQUARE_YAW))*np.sign(u) + math.cos(math.radians(-SQUARE_YAW))*np.sign(w)))
        assert diff(facing, outward) <= 5, (facing, outward)


def test_untouched_assets_unchanged():
    for p in LANDMARKS.glob("*.glb"):
        if p.name in ("nelson-column.glb",):
            continue
        out = subprocess.run(["git", "diff", "--quiet", "--", str(p)], cwd=ROOT)
        assert out.returncode == 0, p.name
