"""Victoria Memorial (palace.py memorial()): seated on its ground, nothing floating, side figures clear of the shaft, and the
other Palace exports untouched. Reads the exported GLB, the London heightmap and Core's PalaceSite constants."""
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

import glb_inspect as gi

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "game/assets/models/landmarks"
CHUNK = ROOT / "game/world_data/london_p1/chunks/1058_359"
CENTRE_E, CENTRE_N = 529154, 179739     # the memorial, BNG
ANCHOR_E, ANCHOR_N = 529076, 179683     # GLB origin (palace.py E0, N0)
UE, UN = math.sin(math.radians(35)), -math.cos(math.radians(35))


def core(name):
    """A constant from Core's PalaceSite, which the game's terrain uses."""
    found = re.search(rf"\b{name}\s*=\s*([-\d.]+)", (ROOT / "src/OpenBike.Core/World/PalaceSite.cs").read_text())
    assert found, f"PalaceSite.{name} is missing"
    return float(found.group(1))


def site(points):
    """Godot (x, y, z) -> the Palace frame (u, v, height) that memorial() is authored in."""
    e, n = points[:, 0], -points[:, 2]
    return np.column_stack([e * UE + n * UN, -e * UN + n * UE, points[:, 1]])


@pytest.fixture(scope="module")
def meshes():
    return gi.load(MODELS / "victoria-memorial.glb")


def solids(meshes):
    return [m for m in meshes if not m.name.endswith("_water")]  # water is a surface the basin walls hold, not a part


@pytest.fixture(scope="module")
def heights():
    if not (CHUNK / "world.json").exists():
        pytest.skip("London world data (git-ignored) is not present")
    info = json.loads((CHUNK / "world.json").read_text())["terrain"]
    grid = np.fromfile(CHUNK / info["file"], "<f4").reshape(info["rows"], info["cols"]).astype(float)
    return info, grid


def sample(heights, e, n):
    info, grid = heights
    x, y = (e - info["e0"]) / info["cell_m"], (n - info["n0"]) / info["cell_m"]
    ix, iy = int(x), int(y)
    fx, fy = x - ix, y - iy
    return ((grid[iy, ix] * (1 - fx) + grid[iy, ix + 1] * fx) * (1 - fy)
            + (grid[iy + 1, ix] * (1 - fx) + grid[iy + 1, ix + 1] * fx) * fy)


@pytest.fixture(scope="module")
def ground(heights):
    """The terrain the game draws around the memorial: heightmap cells, PalaceSite.MemorialGround applied."""
    info, grid = heights
    base, radius = core("MemorialBase"), core("MemorialGroundRadius")
    cells = info["cell_m"]
    c0, c1 = int((CENTRE_E - 46 - info["e0"]) / cells), int((CENTRE_E + 46 - info["e0"]) / cells)
    r0, r1 = int((CENTRE_N - 46 - info["n0"]) / cells), int((CENTRE_N + 46 - info["n0"]) / cells)
    e = info["e0"] + np.arange(c0, c1 + 1) * cells
    n = info["n0"] + np.arange(r0, r1 + 1) * cells
    h = grid[r0:r1 + 1, c0:c1 + 1].copy()
    ee, nn = np.meshgrid(e, n)
    inside = np.hypot(ee - CENTRE_E, nn - CENTRE_N) <= radius
    h[inside] = np.minimum(h[inside], base)
    p = np.stack([ee - ANCHOR_E, h, -(nn - ANCHOR_N)], -1)
    a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, :-1], p[1:, 1:]   # c and d are one cell north
    return np.concatenate([np.stack([a, b, c], -2), np.stack([b, d, c], -2)]).reshape(-1, 3, 3)


def test_no_floating_parts(meshes, ground):
    comps = gi.components(gi.combine(solids(meshes)))
    floating = []
    for i, comp in enumerate(comps):
        gap = gi.lowest_gap(comp, [c for j, c in enumerate(comps) if j != i] + [ground])
        if gap > 0.05:
            lo = comp.reshape(-1, 3).min(0)
            floating.append(f"{len(comp)} tris from y {lo[1]:.2f}: {gap:.2f} m up")
    assert not floating, floating


def test_victory_seated(meshes):
    gold = next(m for m in meshes if m.name.endswith("_gold"))
    parts = gi.components(gold)
    victory = max(parts, key=lambda c: c[..., 1].max())
    others = [c for c in parts if c is not victory] + [m.vertices[m.faces] for m in solids(meshes) if m is not gold]
    gap = gi.lowest_gap(victory, others)
    assert gap <= 0.05, f"Victory {gap:.2f} m above what is beneath her"
    # The figure keeps its height above the steps (skyline): only the drum grows to meet it.
    bottom = min(m.vertices[:, 1].min() for m in solids(meshes)) + 0.3     # lowest step, above its 0.3 m skirt
    assert victory[..., 1].max() - bottom == pytest.approx(24.308, abs=0.01)


def test_no_interpenetration_side_figures(meshes):
    stone = next(m for m in meshes if m.name.endswith("_stone"))
    parts = [site(p.reshape(-1, 3)) for p in gi.components(stone, touching=False)]
    shaft = max(parts, key=lambda p: np.ptp(p[:, 2]))
    lo, hi = shaft.min(0), shaft.max(0)
    figures = {}
    for p in parts:
        if p is shaft or p[:, 2].min() < lo[2] - 0.01 or p[:, 2].max() > lo[2] + 5.5:
            continue
        d = p.mean(0)[:2] - (lo[:2] + hi[:2]) / 2
        if np.hypot(*d) < 7:
            axis = int(np.argmax(np.abs(d)))
            figures.setdefault((axis, np.sign(d[axis])), []).append(p)
    assert len(figures) == 3, figures.keys()
    for side, ps in figures.items():
        pts = np.vstack(ps)
        overlap = np.minimum(pts.max(0)[:2], hi[:2]) - np.maximum(pts.min(0)[:2], lo[:2])
        assert (overlap.min() if (overlap > 0).all() else 0) <= 0.05, (side, overlap)


def test_seated_on_rim_low_point(meshes, heights):
    rim = min(sample(heights, CENTRE_E + 25.8 * math.cos(a), CENTRE_N + 25.8 * math.sin(a))
              for a in np.linspace(0, math.tau, 720, endpoint=False))
    assert core("MemorialBase") == pytest.approx(rim, abs=0.005)       # the game's ground agrees with the asset
    assert min(m.vertices[:, 1].min() for m in solids(meshes)) == pytest.approx(rim - 0.3, abs=0.005)


@pytest.mark.parametrize("name", ["buckingham-palace", "palace-furniture"])
def test_untouched_assets_unchanged(name, tmp_path):
    path = f"game/assets/models/landmarks/{name}.glb"
    committed = tmp_path / f"{name}.glb"
    committed.write_bytes(subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, check=True).stdout)
    count = lambda p: sum(len(m.vertices) for m in gi.load(p))
    assert count(ROOT / path) == count(committed)
