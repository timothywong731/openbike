"""Westminster (the nine routes): tools/assets/westminster.py's models against OSM and the EA 1 m LiDAR.

References: OSM ways 123557148 (Elizabeth Tower), 367642689 (Victoria Tower), 204068874 (London Eye), 364313092 (Westminster
Abbey), the carriageway of Westminster Bridge (ways 431794367, 1254907848, 920237507, 920237508, 216998718), the EA DSM (Elizabeth
Tower's finial about 100 m OD, the Eye's rim 137-140 m OD, County Hall's lantern about 53 m OD, the Abbey's west towers' roofs
63-64 m OD and its crossing's lantern 51-53), content/landmarks/SOURCES.md.
"""
import ast
import json
import math
import re
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ROOT / "game/assets/models/landmarks"
MODELS = ("palace-of-westminster", "westminster-bridge", "london-eye", "county-hall", "westminster-abbey")
# OSM's carriageway centreline over the bridge, BNG
BRIDGE_LINE = [(530340.29, 179666.29), (530377.56, 179664.59), (530406.73, 179663.2), (530444.63, 179662.5), (530451.13, 179662.41),
               (530589.01, 179659.91)]


def site(name):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    entry = next(a for a in doc["assets"] if a["name"] == name)   # HeritageDressing's site
    return entry


def points(name, lod=""):
    """The model's vertices as BNG (e, n, m OD) rows and its triangles."""
    whole = glb_inspect.combine(glb_inspect.load(LANDMARKS / f"{name}{lod}.glb"))
    s = site(name)["site"]
    v = whole.vertices
    return np.column_stack([v[:, 0] + s["e"], -v[:, 2] + s["n"], v[:, 1]]), whole.faces


@pytest.mark.parametrize("name", MODELS)
def test_heritage_lists_each_model_at_its_script_site_with_a_far_lod(name):
    entry = site(name)
    assert entry.get("kit_only") and entry.get("lod1")
    script = (ROOT / "tools/assets/westminster.py").read_text(encoding="utf-8")
    prefix = {"palace-of-westminster": "PALACE", "westminster-bridge": "BRIDGE", "london-eye": "EYE", "county-hall": "CH",
              "westminster-abbey": "ABBEY"}[name]
    e, n = re.search(rf"^{prefix}_SITE, {prefix}_BEARING = \(([\d.]+), ([\d.]+)\)", script, re.M).groups()
    assert (float(e), float(n)) == (entry["site"]["e"], entry["site"]["n"])
    near, far = (len(points(name, lod)[1]) for lod in ("", "-lod1"))
    assert far < .6 * near and near <= 40000


def near(p, centre, r):
    return np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1]) < r


def test_towers_stand_on_their_osm_footprints_at_their_lidar_heights():
    p, _ = points("palace-of-westminster")
    clock = p[near(p, (530271.74, 179640.82), 9)]       # Elizabeth Tower, OSM 123557148's centroid
    assert 98 < clock[:, 2].max() < 102
    spire = p[p[:, 2] > 85]
    clock_top = spire[near(spire, (530271.74, 179640.82), 9)]
    assert np.allclose(clock_top[:, :2].mean(axis=0), (530271.74, 179640.82), atol=2.5)
    victoria = p[near(p, (530223.83, 179375.41), 16)]   # Victoria Tower, OSM 367642689
    assert 95 < victoria[:, 2].max() < 103
    assert p[:, 2].min() > -1 and p[:, 2].max() < 103


def test_eye_turns_over_its_osm_wheel_at_its_lidar_height():
    p, _ = points("london-eye")
    top = p[p[:, 2] > 130]
    assert 135 < p[:, 2].max() < 141
    assert np.hypot(*(top[:, :2].mean(axis=0) - (530604.07, 179943.24))) < 4   # the DSM's wheel plane is 2 m riverward of OSM's


def test_county_hall_lantern_at_its_lidar_height():
    p, _ = points("county-hall")
    assert 52 < p[:, 2].max() < 55


def offsets(p):
    """Signed distance of BNG points from the bridge's OSM centreline (north positive)."""
    line = np.array(BRIDGE_LINE)
    best = np.full(len(p), np.inf)
    for a, b in zip(line, line[1:]):
        d = b - a
        t = np.clip(((p[:, :2] - a) @ d) / (d @ d), 0, 1)
        q = a + t[:, None] * d
        off = np.hypot(*(p[:, :2] - q).T) * np.sign(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0]))
        best = np.where(np.abs(off) < np.abs(best), off, best)
    return best


@pytest.mark.parametrize("lod", ["", "-lod1"])
def test_bridge_keeps_the_ridden_carriageway_clear(lod):
    """The lane rule: within 1.9 m of the centreline nothing above the piers (the deck is 8.8-10.6 m OD), so the network's road
    surface clears 0.15-2.3 m whatever its profile; no face straddles the strip either."""
    p, faces = points("westminster-bridge", lod)
    off = offsets(p)[faces]
    high = p[faces][:, :, 2].max(axis=1) > 4.3
    assert high.sum() > 1000
    assert (np.abs(off[high]).min(axis=1) >= 1.9).all()
    assert ((off[high] > 0).all(axis=1) | (off[high] < 0).all(axis=1)).all()
    assert 16 < p[:, 2].max() < 19   # the pilasters' triple lamps, about 6 m over the deck: nothing taller


def test_abbey_stands_on_its_osm_plan_at_its_lidar_heights():
    """The frame turns 4 degrees with the church's axis (OSM 364313092): the west towers at x -78..-69, the north transept's front
    at y 36, Henry VII's chapel to x 80; the towers' roofs 63-64 m OD under their pinnacles, the crossing's lantern 51-53."""
    p, _ = points("westminster-abbey")
    s = site("westminster-abbey")["site"]
    b = math.radians(4.0)
    de, dn = p[:, 0] - s["e"], p[:, 1] - s["n"]
    x, y = de * math.cos(b) - dn * math.sin(b), de * math.sin(b) + dn * math.cos(b)
    assert x.min() > -81.5 and x.max() < 81.5 and y.min() > -36 and y.max() < 38
    for ty in (10.55, -10.55):
        tower = (np.abs(x + 73.7) < 6) & (np.abs(y - ty) < 6)
        assert 66 < p[tower, 2].max() < 73
    lantern = (np.abs(x - 3) < 7) & (np.abs(y) < 7.5)
    assert 51 < p[lantern, 2].max() < 56.5
    assert p[:, 2].max() < 73


def roof_heights(p, faces, origin, shape, cell=1.0):
    """The highest point of the triangles over each plan cell, each triangle sampled every half cell."""
    grid = np.full(shape, -np.inf)
    for tri in p[faces]:
        n = max(1, int(np.ceil(np.ptp(tri[:, :2], axis=0).max() * 2 / cell)))
        i, j = np.mgrid[0:n + 1, 0:n + 1]
        w = np.column_stack([i[i + j <= n], j[i + j <= n]]) / n
        pts = tri[0] + w[:, :1] * (tri[1] - tri[0]) + w[:, 1:] * (tri[2] - tri[0])
        k = np.floor((pts[:, :2] - origin) / cell).astype(np.int64)
        np.maximum.at(grid, (k[:, 0], k[:, 1]), pts[:, 2])
    return grid


@pytest.mark.parametrize("name", MODELS)
def test_far_version_keeps_the_outline(name):
    """Art bible section 5: LOD1 keeps the LOD0 outline, so nothing appears at the 400 m swap (County Hall's chimneys and dormers,
    the Palace's pinnacles, the Abbey's flyers and aisle roofs, the bridge's triple lamps). Every near vertex has the far version's
    surface as high within its 1 m plan cell or the next (fewer sides move a turret's ring, not its tip; flat detail on a wall is
    under its top)."""
    near, _ = points(name)
    far, faces = points(name, "-lod1")
    origin = np.minimum(near.min(axis=0), far.min(axis=0))[:2] - 2
    shape = tuple((np.ceil(np.maximum(near.max(axis=0), far.max(axis=0))[:2] - origin) + 2).astype(int))
    grid = roof_heights(far, faces, origin, shape)
    reach = np.max([np.roll(grid, (i, j), axis=(0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)
    k = np.floor(near[:, :2] - origin).astype(np.int64)
    lost = near[near[:, 2] - .5 > reach[k[:, 0], k[:, 1]]]
    assert not len(lost), lost[:5].round(1)


def test_colours_are_the_script_palette_and_the_bible_swatches():
    """Art bible sections 2 and 8: the swatches the bible names keep its values, and every vertex colour is a palette swatch
    (KitMesh darkens the lowest 0.45 m of a model to 0.82)."""
    script = (ROOT / "tools/assets/westminster.py").read_text(encoding="utf-8")
    call = next(n.value for n in ast.parse(script).body if isinstance(n, ast.Assign) and n.targets[0].id == "PALETTE")
    palette = {k.arg: k.value.value for k in call.keywords} | {"ink": "22272d"}   # urban.PALETTE's ink: the clock's hands
    assert {k: palette[k] for k in ("slate", "gilt", "asphalt", "lglass", "portland")} == dict(
        slate="897f80", gilt="d9a52a", asphalt="807579", lglass="d6c9a2", portland="d3c6af")   # Portland x 0.78, as Admiralty Arch
    swatches = np.array([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] for h in palette.values()])
    swatches = np.where(swatches <= .04045, swatches / 12.92, ((swatches + .055) / 1.055) ** 2.4)
    for name in MODELS:
        for lod in ("", "-lod1"):
            gltf, binary = raw.read(LANDMARKS / f"{name}{lod}.glb")
            rgb = np.concatenate([raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3]
                                  for m in gltf["meshes"] for p in m["primitives"]])
            ratio = rgb[:, None, :] / swatches[None]                            # (vertex, swatch, channel)
            fits = (np.ptp(ratio, axis=2) < .03) & (ratio.mean(axis=2) > .8) & (ratio.mean(axis=2) < 1.02)
            assert fits.any(axis=1).all(), (name, lod, np.unique(rgb[~fits.any(axis=1)].round(3), axis=0)[:5])
