"""Constants copied from sources other code owns, checked against those sources (as test_hyde_west's heritage_site reads
heritage.json), so a rebuild or a re-survey there cannot leave the copy silently wrong:

- the worldbuild terrain pad's lido frame and plane (tools/worldbuild/worldbuild/pads.py) against hyde_west.py and the
  serpentine-lido.glb built on the levelled terrace (a GLB built on the old terrain stands its cafe front 1-2.4 m over the terrace);
- RegentsSet.cs's Park Crescent colonnade lines (the walkers' clearings) against tools/assets/regents_survey.json's fronts.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point

import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT / "tools/worldbuild"))
from worldbuild import pads  # noqa: E402

CHUNKS = ROOT / "game/world_data/london_p1/chunks"


def source(path):
    return (ROOT / path).read_text(encoding="utf-8")


def lido(name):
    """serpentine-lido.glb's mesh `name` at its heritage.json site, as (s, t, height) in the pad's lido frame."""
    site = next(a["site"] for a in json.loads(source("game/assets/manifest/heritage.json"))["assets"]
                if a["name"] == "serpentine-lido")   # HeritageDressing's site (heritage.json since M12)
    e0, n0 = float(site["e"]), float(site["n"])
    v = next(m for m in glb_inspect.load(ROOT / "game/assets/models/landmarks/serpentine-lido.glb") if m.name == name).vertices
    de, dn = v[:, 0] + e0 - pads.LIDO_P0[0], -v[:, 2] + n0 - pads.LIDO_P0[1]
    return de * pads.LIDO_U[0] + dn * pads.LIDO_U[1], de * pads.LIDO_N[0] + dn * pads.LIDO_N[1], v[:, 1]


def plane(s, t):
    return pads.LIDO_PLANE[0] + pads.LIDO_PLANE[1] * s + pads.LIDO_PLANE[2] * t


def terrain(e, n):
    """The chunk terrain, bilinear on terrain.r32 as the game samples it."""
    folder = CHUNKS / f"{int(e // 500)}_{int(n // 500)}"
    g = json.loads((folder / "world.json").read_text(encoding="utf-8"))["terrain"]
    h = np.fromfile(folder / g["file"], "<f4").reshape(g["rows"], g["cols"])
    x, y = (e - g["e0"]) / g["cell_m"], (n - g["n0"]) / g["cell_m"]
    i, j = int(x), int(y)
    fx, fy = x - i, y - j
    return float(h[j, i] * (1 - fx) * (1 - fy) + h[j, i + 1] * fx * (1 - fy) + h[j + 1, i] * (1 - fx) * fy + h[j + 1, i + 1] * fx * fy)


def test_pads_lido_frame_is_hyde_wests():
    text = source("tools/assets/hyde_west.py")       # read, not imported: hyde_west imports bpy
    for name in ("LIDO_P0", "LIDO_U", "LIDO_N"):
        assert tuple(map(float, re.search(rf"^{name} = \(([-\d.]+), ([-\d.]+)\)", text, re.M).groups())) == getattr(pads, name), name


def test_lido_gravel_lies_on_the_pads_plane():
    """slab(flat=True)'s gravel top (s -12..56, t -12.5..7) stands 0.3 m over the plane the pad levels the terrace to."""
    s, t, z = lido("Slate")
    slab = (s > -12.01) & (s < 56.01) & (t > -12.51) & (t < 7.01)
    assert np.sum(slab & (np.abs(z - plane(s, t) - .3) <= .01)) > 1000


def test_lido_cafe_front_stands_on_the_levelled_terrace():
    """The cafe loggia's five columns (t -11.05, s 41.03-49.17; wave G, for 0.17's pilasters on the front) stand 0.05 m into the
    gravel, 0.3 m over the ground the GLB was built on: the pad's plane, and, with world data, the chunk terrain there."""
    s, t, z = lido("Stone")
    for k in range(1, 6):
        at = 39.0 + k * 12.2 / 6
        sel = (np.abs(s - at) < .25) & (np.abs(t + 11.05) < .25)
        assert sel.any(), f"no column at s {at}"
        foot = z[sel].min()
        assert abs(plane(at, -11.05) + .25 - foot) < .02, (at, foot)
        if CHUNKS.exists():
            assert abs(terrain(*pads.lido_bng(at, -11.05)) + .25 - foot) < .02, (at, foot)


def test_colonnade_lines_follow_the_surveys_park_crescent_fronts():
    """RegentsSet.Colonnades: one line per front run of each Park Crescent quadrant, every vertex half ColonnadeM out from it, and
    spanning it (no point of either more than 7 cm further than that from the other)."""
    text = source("src/OpenBike.Core/World/RegentsSet.cs")
    half = float(re.search(r"ColonnadeM = ([\d.]+);", text).group(1)) / 2
    block = re.search(r"Colonnades = \[(.*?)\];", text, re.S).group(1)
    lines = [(name, LineString([tuple(map(float, p)) for p in re.findall(r"\[([\d.]+), ([\d.]+)\]", pts)]))
             for name, pts in re.findall(r'\("([\w-]+)", \[(.*?)\]\)', block, re.S)]
    survey = json.loads(source("tools/assets/regents_survey.json"))["terraces"]
    for quadrant in ("park-crescent-west", "park-crescent-east"):
        o = survey[quadrant]["origin"]
        runs = [r for p in survey[quadrant]["parts"]
                for r in pads.runs([((a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1])) for a, b in p["front"]])]
        mine = [line for name, line in lines if name == quadrant]
        assert len(mine) == len(runs), quadrant
        for run in runs:
            line = min(mine, key=run.hausdorff_distance)
            assert all(abs(run.distance(Point(p)) - half) <= .03 for p in line.coords), (quadrant, line.coords[0])
            assert run.hausdorff_distance(line) <= half + .07, (quadrant, run.length, line.length)
