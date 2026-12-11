"""Victoria Memorial (palace.py memorial(), M10 rebuild at the surveyed layout): its plan against OSM and the EA LiDAR, seated on its
ground with nothing floating, the game's ground clamp hidden under it, and the ring-fenced statues' markers at their recipes'
heights and facings, clear of the stonework. Reads the exported GLBs, Core's PalaceSite constants, the statues' recipes and, where
present, the git-ignored London heightmap (those checks skip loudly without it)."""
import json
import math
import re
import struct
import warnings
from pathlib import Path

import numpy as np
import pytest

import glb_inspect as gi

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "game/assets/models/landmarks"
STATUES = ROOT / "tools/assets/statues"
CHUNK = ROOT / "game/world_data/london_p1/chunks/1058_359"
ANCHOR_E, ANCHOR_N = 529076, 179683     # GLB origin (palace.py E0, N0)
UE, UN = math.sin(math.radians(35)), -math.cos(math.radians(35))
ROAD_H = 5.8                            # palace.py: the pavement the recipes' plinth_m is measured from


def core(name):
    """A constant from Core's PalaceSite, which the game's terrain uses."""
    found = re.search(rf"\b{name}\s*=\s*([-\d.]+)", (ROOT / "src/OpenBike.Core/World/PalaceSite.cs").read_text())
    assert found, f"PalaceSite.{name} is missing"
    return float(found.group(1))


CENTRE_E, CENTRE_N = core("MemorialE"), core("MemorialN")
CENTRE_X, CENTRE_Z = CENTRE_E - ANCHOR_E, -(CENTRE_N - ANCHOR_N)   # the memorial in the GLB's Godot axes


def polar_xz(r, t):
    """Godot (x, z) r m from the centre at t degrees from the frame's +u toward +v (palace.py polar)."""
    a = math.radians(t)
    du, dv = r * math.cos(a), r * math.sin(a)
    de, dn = du * UE - dv * UN, du * UN + dv * UE
    return CENTRE_X + de, CENTRE_Z - dn


def to_site_dir(dx, dz):
    de, dn = dx, -dz
    return de * UE + dn * UN, -de * UN + dn * UE


def tops(tris, xz):
    """The highest surface above each Godot (x, z), -inf over nothing."""
    pts = np.column_stack([xz[:, 0], np.zeros(len(xz)), xz[:, 1]])
    return np.concatenate([np.nan_to_num(gi._vertical_hits(pts[i:i + 100], tris)[0], nan=-np.inf).max(1)
                           for i in range(0, len(pts), 100)])


def markers(path, prefix):
    """The GLB's empties named prefix*: name -> (position, front), front = the node's +Z (glTF), both in Godot axes."""
    data = path.read_bytes()
    size, = struct.unpack_from("<I", data, 12)
    doc = json.loads(data[20:20 + size])
    out = {}
    for node in doc["nodes"]:
        if node.get("name", "").startswith(prefix) and "mesh" not in node:
            x, y, z, w = node.get("rotation", (0, 0, 0, 1))
            front = np.array([2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)])
            out[node["name"]] = (np.array(node.get("translation", (0, 0, 0))), front)
    return out


def plinth(name):
    return json.loads((STATUES / name / "recipe.json").read_text())["plinth_m"]


@pytest.fixture(scope="module")
def meshes():
    return gi.load(MODELS / "victoria-memorial.glb")


@pytest.fixture(scope="module")
def statues():
    return markers(MODELS / "victoria-memorial.glb", "Statue_")


@pytest.fixture(scope="module")
def surround():
    return [m for m in gi.load(MODELS / "palace-furniture.glb") if m.name.rsplit("_", 1)[-1] in ("paving", "pavinglight", "trim")]


def solids(meshes):
    return [m for m in meshes if not m.name.endswith("_water")]  # water is a surface the pools' walls hold, not a part


def soup(meshes):
    return np.concatenate([m.vertices[m.faces] for m in meshes])


@pytest.fixture(scope="module")
def heights():
    if not (CHUNK / "world.json").exists():
        reason = (f"London world data {CHUNK.relative_to(ROOT)} is missing (git-ignored): the ground checks did NOT run; "
                  "the GLB-only checks did")
        warnings.warn(reason)
        pytest.skip(reason)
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


def floating(comps, ground=None):
    """Parts more than 5 cm above what is beneath them. Without the ground, a part with nothing beneath passes only if it
    reaches down to the asset's lowest level (the pools' floor), where the ground is."""
    floor = min(c[..., 1].min() for c in comps)
    out = []
    for i, comp in enumerate(comps):
        gap = gi.lowest_gap(comp, [c for j, c in enumerate(comps) if j != i] + ([ground] if ground is not None else []))
        low = comp[..., 1].min()
        if gap > 0.05 and not (ground is None and math.isinf(gap) and low <= floor + 0.35):
            out.append(f"{len(comp)} tris from y {low:.2f}: {gap:.2f} m up")
    return out


def test_centre_is_the_surveyed_footprint():
    """Core's centre is OSM 374945234's: (0.45, 98.7) in the east-front frame; palace.py derives its own from the same BNG."""
    de, dn = CENTRE_E - ANCHOR_E, CENTRE_N - ANCHOR_N
    assert de * UE + dn * UN == pytest.approx(0.45, abs=0.1)
    assert -de * UN + dn * UE == pytest.approx(98.7, abs=0.1)
    assert f"site({CENTRE_E}, {CENTRE_N})" in (ROOT / "tools/assets/palace.py").read_text()


def test_palace_script_mirrors_core():
    """palace.py's ground clamp and surround kerb share Core's radii."""
    text = (ROOT / "tools/assets/palace.py").read_text()
    for script, name in (("MEMORIAL_GROUND_R", "MemorialGroundRadius"), ("MEMORIAL_M", "MemorialM")):
        found = re.search(rf"^{script}\s*=\s*([\d.]+)", text, re.M)
        assert found and float(found.group(1)) == core(name), script


def test_no_floating_parts(meshes, ground):
    assert not floating(gi.components(gi.combine(solids(meshes))), ground)


def test_no_floating_parts_glb_only(meshes):
    assert not floating(gi.components(gi.combine(solids(meshes))))


def test_pools_and_flights_follow_the_survey(meshes):
    """Water at the LiDAR's 5.4 m in the crescent pools (OSM: 16-26 m out, 132 degrees each side) and none on the flights east and
    west, which climb in eleven even steps from the surround to the podium (7.6 m AOD inside 16 m)."""
    water = next(m for m in meshes if m.name.endswith("_water"))
    assert np.ptp(water.vertices[:, 1]) < 1e-3 and water.vertices[0, 1] == pytest.approx(5.4, abs=0.01)
    w = soup([water])
    pools = np.array([polar_xz(r, t) for r in (17, 21, 25) for t in (-60, -30, 0, 30, 60, 120, 150, 180, 210, 240)])
    assert np.all(tops(w, pools) == pytest.approx(5.4, abs=0.01))
    flights = np.array([polar_xz(r, t) for r in (17, 21, 25) for t in (70, 90, 110, 250, 270, 290)])
    assert np.all(np.isinf(tops(w, flights)))
    stone = soup(solids(meshes))
    for t in (90, 270):
        h = tops(stone, np.array([polar_xz(r, t) for r in np.arange(16.4, 26.4, 0.973)]))
        assert np.all(np.diff(h) < -0.1) and np.all(np.diff(h) > -0.2), h
        assert 7.3 < h[0] < 7.55 and h[-1] > 5.8, h
    podium = tops(stone, np.array([polar_xz(r, t) for r in (12, 14) for t in (20, 160, 200, 340)]))
    assert np.all(podium == pytest.approx(7.6, abs=0.01))


def test_ground_clamp_hidden(meshes, surround):
    """Inside the clamp (and one cell beyond, where its triangles slope back up) the game's ground, lowered to MemorialBase, is
    under the memorial or its paved surround at every radius."""
    tris = soup(meshes + surround)
    reach = core("MemorialGroundRadius") + 2 * math.sqrt(2)
    r, a = np.meshgrid(np.arange(0, reach, 0.5), np.linspace(0, 360, 72, endpoint=False))
    xz = np.array([polar_xz(rr, aa) for rr, aa in zip(r.ravel(), a.ravel())])
    h = tops(tris, xz)
    lowest = h.argmin()
    assert h[lowest] >= core("MemorialBase") + 0.05, (r.ravel()[lowest], a.ravel()[lowest], h[lowest])


def test_surround_meets_the_kerb_and_the_ground(surround, heights):
    """The surround runs to Core's MemorialM, 0.1 m above the unlowered ground there; nothing of it lies beyond."""
    pave = soup([m for m in surround if m.name.rsplit("_", 1)[-1] != "trim"])
    for t in range(0, 360, 30):
        x, z = polar_xz(core("MemorialM") - 0.3, t)
        top = tops(pave, np.array([[x, z]]))[0]
        assert top == pytest.approx(sample(heights, x + ANCHOR_E, ANCHOR_N - z) + 0.1, abs=0.08), t
        x, z = polar_xz(core("MemorialM") + 0.3, t)
        near = pave.reshape(-1, 3)
        assert np.hypot(near[:, 0] - x, near[:, 2] - z).min() > 0.25 or \
            np.isinf(tops(pave, np.array([[x, z]]))[0]), t


def test_statue_markers_follow_the_recipes(statues):
    """The ring-fenced statues stand at their recipes' plinth_m above the road: Victory on the axis, the Queen on the east face looking
    down The Mall, the lion group at the pools' four ends either side of each flight, facing out along the axis."""
    by = {}
    for name, (p, front) in statues.items():
        by.setdefault(name.split("_")[1], []).append((p, front))
    assert {k: len(v) for k, v in by.items()} == {"victory": 1, "queen-victoria": 1, "memorial-lion": 4}
    for name, items in by.items():
        for p, front in items:
            assert p[1] == pytest.approx(ROAD_H + plinth(name), abs=0.01), name
    (vp, vf), = by["victory"]
    assert math.hypot(vp[0] - CENTRE_X, vp[2] - CENTRE_Z) < 0.05
    (qp, qf), = by["queen-victoria"]
    du, dv = to_site_dir(qp[0] - CENTRE_X, qp[2] - CENTRE_Z)
    assert abs(du) < 0.05 and 5 < dv < 7
    for front in (vf, qf):
        fu, fv = to_site_dir(front[0], front[2])
        assert fv == pytest.approx(1, abs=1e-3)   # east, down The Mall
    lions = []
    for p, front in by["memorial-lion"]:
        du, dv = to_site_dir(p[0] - CENTRE_X, p[2] - CENTRE_Z)
        fu, fv = to_site_dir(front[0], front[2])
        assert math.hypot(du, dv) == pytest.approx(22.5, abs=0.05)
        assert abs(fu) < 1e-3 and fv == pytest.approx(math.copysign(1, dv), abs=1e-3)   # outward, toward The Mall or the Palace
        lions.append((du, dv))
    east = sorted(u for u, v in lions if v > 0)
    assert len(east) == 2 and 20 < east[1] - east[0] < 24


@pytest.mark.parametrize("name", ["victory", "queen-victoria", "memorial-lion"])
def test_statues_stand_on_stone_and_clear_of_it(meshes, statues, name):
    """Each statue's base is on the stonework beneath (within 5 cm) and no stonework enters its bounding box above that base."""
    v = np.vstack([m.vertices for m in gi.load(STATUES / name / f"{name}.glb")])
    lo, hi = v.min(0), v.max(0)
    stone = soup(solids(meshes))
    for key, (p, front) in statues.items():
        if key.split("_")[1] != name:
            continue
        right = np.cross([0, 1, 0], front)
        under = tops(stone, np.array([[p[0], p[2]]]))[0]
        assert p[1] - 0.05 <= under <= p[1] + 0.01, (key, under, p[1])
        pts = stone.reshape(-1, 3) - p
        local = np.column_stack([pts @ right, pts[:, 1], pts @ front])
        inside = np.all((local > lo + 0.05) & (local < hi - [0.05, 0.0, 0.05]), 1)
        assert not inside.any(), (key, local[inside][:3])


def test_victory_crowns_the_memorial_at_25_m(statues):
    """Victory's wingtip is the memorial's top, 25 m above the road (the recipe's note)."""
    (p, _), = [s for k, s in statues.items() if "_victory_" in k]
    g = np.vstack([m.vertices for m in gi.load(STATUES / "victory" / "victory.glb")])
    assert p[1] + g[:, 1].max() == pytest.approx(ROAD_H + 25, abs=0.5)


def test_side_figures_clear_of_the_pylon(meshes):
    """Motherhood, Justice and Truth sit on their pedestals before the pylon's faces (4.5 m from the axis), not inside it."""
    marble = next(m for m in meshes if m.name.endswith("_marble"))
    found = 0
    for part in gi.components(marble, touching=False):
        pts = part.reshape(-1, 3)
        if pts[:, 1].min() < 11.5 or pts[:, 1].max() > 16:
            continue
        du, dv = to_site_dir(pts[:, 0] - CENTRE_X, pts[:, 2] - CENTRE_Z)
        if np.hypot(du.mean(), dv.mean()) > 8 or dv.mean() > 4:   # the east face is the Queen's (a statue, checked above)
            continue
        found += 1
        assert np.maximum(np.abs(du), np.abs(dv)).min() >= 4.5 - 0.05, (du.mean(), dv.mean())
    assert found >= 9   # three figures, several pieces each


LIDAR = ROOT / "tools/worldbuild/data/raw/lidar"


def test_lion_pedestals_meet_the_lidar(statues):
    """Each lion group stands on its pedestal's top as the EA LiDAR 1 m DSM (first return, OGL v3) reads it near that lion: the median of
    the cells within 6 m of it, 19.3-28 m from the centre (out past the podium's parapet ring) and above 7.9 m AOD (not the pools'
    walls, the steps or the pavement). M12 samples: 8.10, 8.10, 8.13 and 8.17 m AOD. Skips loudly without the git-ignored tile."""
    tile = LIDAR / "dsm/529000_179500.tif"
    if not tile.exists():
        reason = f"EA LiDAR DSM {tile.relative_to(ROOT)} is missing (git-ignored): the pedestal check did NOT run"
        warnings.warn(reason)
        pytest.skip(reason)
    rasterio = pytest.importorskip("rasterio")
    with rasterio.open(tile) as dsm:
        a, transform = dsm.read(1), dsm.transform
    rows, cols = np.indices(a.shape)
    e, n = transform @ (cols + .5, rows + .5)
    from_centre = np.hypot(e - CENTRE_E, n - CENTRE_N)
    lions = [p for name, (p, _) in statues.items() if name.startswith("Statue_memorial-lion")]
    assert len(lions) == 4
    for p in lions:
        le, ln = ANCHOR_E + p[0], ANCHOR_N - p[2]
        cells = a[(np.hypot(e - le, n - ln) <= 6) & (from_centre >= 19.3) & (from_centre <= 28) & (a > 7.9)]
        assert len(cells) >= 4, (le, ln)
        assert p[1] == pytest.approx(float(np.median(cells)), abs=.15), (le, ln, sorted(cells))
