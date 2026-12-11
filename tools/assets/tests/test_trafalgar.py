"""Trafalgar Square (trafalgar.py): the fountains, plinths, terrace and lamps stand where OSM and the EA LiDAR put them.

Sources: OSM (ODbL) multipolygons 5257684 and 13047719 (the fountains), ways 153342464, 153342457, 153342477 and node 12877095810 (the
four plinths), walls 267205319 and 267212515 (the terrace), the highway=street_lamp nodes on the square; EA LiDAR DTM (the lower
square 9.4-9.6 m OD, the terrace 12.1-12.3 m) and DSM over George IV (16.3-16.8 m).
"""
import ast
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402

MODELS = ROOT / "game/assets/models/landmarks"
DATA = ROOT / "game/world_data/london_p1"
C = (530018.74, 180419.57)       # the column's axis: the square frame's origin
T = math.radians(16.7)


def heritage_site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


def bng(u, w):
    return C[0] + u * math.cos(T) - w * math.sin(T), C[1] + u * math.sin(T) + w * math.cos(T)


def square(part=None):
    """The square's vertices as (u, w, height) in the square frame, from the GLB at its HeritageDressing site."""
    e0, n0 = heritage_site("trafalgar-square")
    meshes = [m for m in glb_inspect.load(MODELS / "trafalgar-square.glb") if part is None or m.name.endswith(part)]
    v = glb_inspect.combine(meshes).vertices
    de, dn = v[:, 0] + e0 - C[0], -v[:, 2] + n0 - C[1]
    return de * math.cos(T) + dn * math.sin(T), -de * math.sin(T) + dn * math.cos(T), v[:, 1]


# OSM (frame metres): the fountains' outer basins (bounding boxes of ways 95782138 and 150915494) and inner pools
BASINS = [((-38.46, -10.15), (20.39, 48.81)), ((12.07, 40.33), (20.02, 48.43))]
POOLS = [(-24.16, 34.12), (26.42, 33.73)]
LAMPS = [(-51.2, 10.9), (51.3, 10.6), (-38.5, 71.1), (40.4, 70.9), (-12.4, 61.3), (-21.3, 61.4), (-30.2, 61.4), (13.8, 61.2),
         (23.0, 61.2), (32.0, 61.2), (-12.3, 71.3), (13.9, 71.0), (-51.1, 28.2), (-51.1, 45.2), (-51.0, 61.9), (52.0, 27.7),
         (52.7, 44.6), (53.3, 61.4), (-16.1, 16.3), (17.4, 16.1)]


def test_fountains_fill_their_osm_basins():
    u, w, h = square("water")
    for (u0, u1), (w0, w1) in BASINS:
        inside = (u > u0 - 1) & (u < u1 + 1) & (w > w0 - 1) & (w < w1 + 1) & (h < 9.9)
        assert abs(u[inside].min() - u0) < .4 and abs(u[inside].max() - u1) < .4, (u0, u1)
        assert abs(w[inside].min() - w0) < .4 and abs(w[inside].max() - w1) < .4, (w0, w1)
    u, w, h = square()
    for pu, pw in POOLS:
        centre = np.hypot(u - pu, w - pw) < .15
        assert 15.5 < h[centre].max() < 17.5, h[centre].max()     # the jet over the bowls, about 7 m up


def test_rim_jets_are_pale_spray_arcs():
    """Each fountain's eight rim jets (stand-ins for the omitted 1948 bronzes' spouts; Commons photographs, looked at only, show a crown of
    inclined jets round the central plume): round streams of spray (the glazing draw, pale like the central plume: in the water shader
    0.17's jets read as dark-blue wire at riding distance), each in its radial plane, rising from the inner pool's water just inside the
    coping steeply inward over the big bowl's rim to a peak 4-6 m up, and falling into the bowl. No jet is left in the water draw."""
    u, w, h = square("Glazing")
    wu, ww, wh = square("water")
    for pu, pw in POOLS:
        wr = np.hypot(wu - pu, ww - pw)
        water = np.median(wh[np.abs(wr - 3.0) < .05])                  # the inner pool's sheet (its ring 0.2 m inside the wall)
        assert not ((wr < 2.95) & (wh > water + .05)).any(), "a jet left in the water draw"
        r = np.hypot(u - pu, w - pw)
        jets = (r > .5) & (r < 2.95) & (h > water - .1)                 # not the central plume; the nozzles a few cm under the water
        a = np.arctan2(w[jets] - pw, u[jets] - pu)
        k = np.round((a - a[0]) / (np.pi / 4)).astype(int) % 8
        assert sorted(set(k)) == list(range(8)), sorted(set(k))
        for j in range(8):
            ju, jw, jh, jr = u[jets][k == j] - pu, w[jets][k == j] - pw, h[jets][k == j] - water, r[jets][k == j]
            m = np.arctan2(jw.mean(), ju.mean())
            side = np.abs(ju * np.sin(m) - jw * np.cos(m))                  # off its radial plane: the stream's radius
            assert side.max() < .11 and side[jh < 1.2].max() < .05, (j, side.max(), side[jh < 1.2].max())
            top = jh.argmax()
            assert 4 < jh[top] < 6.5, jh[top]
            assert jr[jh < .3].min() > 2.6 and jr[top] < jr[jh < .3].min() - .5 and jr.min() < 1.8, (jr[jh < .3].min(), jr[top], jr.min())
            band = (jh > 1.6) & (jh < 2.6)                                    # the big bowl from its foot to its rim (2.42-3.22 over the floor)
            assert not ((jr[band] > 1.95) & (jr[band] < 2.5)).any(), "a jet through the bowl's rim"


def test_plinths_stand_at_their_osm_corners():
    u, w, h = square()
    # centre, the LiDAR DTM beside it, the pedestal's height (OSM min_height 2 m; north: LiDAR over George IV)
    for (pu, pw), floor, top in (((-40.11, 10.97), 9.34, 2.0), ((40.48, 10.38), 9.34, 2.0), ((-39.88, 59.5), 9.66, 6.6),
                                 ((41.2, 59.5), 9.97, 6.6)):
        die = (np.abs(u - pu) < (1.35 if top < 3 else 1.5)) & (np.abs(w - pw) < (1.35 if top < 3 else 2.6))
        assert np.any(np.abs(h[die] - floor - top) < .4), ((pu, pw), sorted(set(np.round(h[die] - floor, 2)))[-6:])
    bu, bw, bh = square("London Finish")
    fourth = (np.abs(bu + 39.88) < 1.6) & (np.abs(bw - 59.5) < 2.5)
    assert not fourth.any()                                      # the Fourth Plinth stands empty
    george = (np.abs(bu - 41.2) < 1.6) & (np.abs(bw - 59.5) < 2.5)
    assert 19.5 < bh[george].max() < 21.5                        # George IV's group: OSM 7-11 m up, the floor 9.97


def test_terrace_wall_on_its_osm_line_at_the_terrace():
    u, w, h = square("Portland Stone")
    for a, b in (((-38.48, 61.52), (-12.42, 61.3)), ((13.82, 61.17), (40.38, 61.24))):
        for t in (.2, .5, .8):
            pu, pw = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            near = (np.abs(u - pu) < 2) & (np.abs(w - pw) < .5)
            assert 13.1 < h[near].max() < 13.6, h[near].max()   # the terrace (DTM 12.1-12.3) and its 1.1 m balustrade
        wall = (u > a[0]) & (u < b[0]) & (np.abs(w - (a[1] + b[1]) / 2) < .6)
        assert h[wall].min() < 9.4                               # footed in the lower square


@pytest.mark.needs("game/world_data/london_p1")
def test_lamps_on_their_osm_nodes_and_off_every_carriageway():
    u, w, h = square("Glazing")
    roads = [(np.array([(p["e"], p["n"]) for p in e["points"]]), e["widthM"])
             for e in json.loads((DATA / "graph.json").read_text(encoding="utf-8"))["edges"]]
    for chunk in ("1059_360", "1060_360", "1059_361", "1060_361"):   # the drawn streets (4 m: the paved pedestrian areas' outlines)
        world = json.loads((DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))
        roads += [(np.array(r["points"])[:, :2], r["width_m"]) for r in world["roads"] if r["width_m"] > 4]
    for pu, pw in LAMPS:
        near = np.hypot(u - pu, w - pw) < .5
        assert near.sum() >= 12, (pu, pw)                        # its lantern's glass
        e, n = bng(pu, pw)
        for points, width in roads:
            a, b = points[:-1], points[1:]
            d = b - a
            t = np.clip(((e - a[:, 0]) * d[:, 0] + (n - a[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-9), 0, 1)
            gap = np.hypot(a[:, 0] + t * d[:, 0] - e, a[:, 1] + t * d[:, 1] - n).min()
            assert gap > width / 2 + .3, ((pu, pw), width, gap)


def test_square_is_scripted_geometry_in_four_draws():
    meshes = glb_inspect.load(MODELS / "trafalgar-square.glb")
    assert sorted(m.name.split("_", 1)[1] for m in meshes) == ["London Finish", "London Glazing", "Portland Stone", "water"]
    assert sum(len(m.faces) for m in meshes) < 50000


# ---- TrafalgarSite.cs (the walkers' cuts round the square's solids) mirrors trafalgar.py's outlines and lamp nodes ----------------------
def script_constants():
    """trafalgar.py's module constants and podium_outline's defaults, read without bpy."""
    tree = ast.parse((ROOT / "tools/assets/trafalgar.py").read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue
            for target in node.targets:
                names = target.elts if isinstance(target, ast.Tuple) else [target]
                values = value if isinstance(target, ast.Tuple) else [value]
                out.update({n.id: v for n, v in zip(names, values)})
        elif isinstance(node, ast.FunctionDef) and node.name == "podium_outline":
            args = [a.arg for a in node.args.args][-len(node.args.defaults):]
            out["podium"] = [out[d.id] if isinstance(d, ast.Name) else ast.literal_eval(d) for d in node.args.defaults]
            assert args == ["half", "arm", "end"], args
    source = (ROOT / "tools/assets/trafalgar.py").read_text(encoding="utf-8")
    out["pedestals"] = [tuple(map(float, m)) for m in re.findall(r"pedestal\(b, cx, cy, ([\d.]+), ([\d.]+),", source)]
    return out


def site_constants():
    """TrafalgarSite.cs's podium call, basins, plinths, walls and posts."""
    text = (ROOT / "src/OpenBike.Core/World/TrafalgarSite.cs").read_text(encoding="utf-8")
    num = r"-?[\d.]+"

    def block(name):
        return re.search(rf"{name}\s*=\s*\[(.*?)\];", text, re.S).group(1)

    def points(chunk):
        return [tuple(float(v) for v in p) for p in re.findall(rf"\(({num}), ({num})\)", chunk)]

    def lines(name):
        return [points(c) for c in re.findall(r"\[([^\[\]]*)\]", block(name))]

    return {
        "podium": [float(v) for v in re.search(rf"Podium\(({num}), ({num}), ({num})\)", text).groups()],
        "basins": lines("Basins"),
        "plinths": [tuple(float(v) for v in p) for p in re.findall(rf"\(({num}), ({num}), ({num}), ({num})\)", block("Plinths"))],
        "terrace": lines("TerraceWalls"),
        "sides": lines("SideWalls"),
        "posts": [tuple(float(v) for v in p) for p in re.findall(rf"\(({num}), ({num}), ({num})\)", block("Posts"))],
    }


def same_line(a, b, tol=.03):
    return len(a) == len(b) and all(math.dist(p, q) <= tol for p, q in zip(a, b))


def test_trafalgar_site_mirrors_the_script():
    """The walkers' cuts (TrafalgarSite.cs) stand where trafalgar.py builds the solids, within 3 cm: a moved basin, plinth, wall or lamp
    in one file and not the other fails here."""
    py, cs = script_constants(), site_constants()
    assert cs["podium"] == py["podium"]
    assert len(cs["basins"]) == 2 and same_line(cs["basins"][0], py["WEST_BASIN"]) and same_line(cs["basins"][1], py["EAST_BASIN"])
    south, north = py["pedestals"]
    want = [(*py["NAPIER"], *south), (*py["HAVELOCK"], *south), (*py["FOURTH"], *north), (*py["GEORGE"], *north)]
    assert len(cs["plinths"]) == 4 and all(math.dist(p, q) <= .03 for p, q in zip(cs["plinths"], want)), (cs["plinths"], want)
    walls = py["TERRACE_WALLS"] + py["CHEEKS"]
    assert len(cs["terrace"]) == len(walls) and all(same_line(a, b) for a, b in zip(cs["terrace"], walls))
    assert len(cs["sides"]) == 2 and all(same_line(a, b) for a, b in zip(cs["sides"], py["SIDE_WALLS"]))
    lamps = list(py["LAMPS"])
    posts = [(x, y) for x, y, _ in cs["posts"]]
    assert len(posts) == len(lamps)
    assert all(min(math.dist(p, q) for q in lamps) <= .03 for p in posts), "a post with no lamp under it"
    assert all(min(math.dist(p, q) for q in posts) <= .03 for p in lamps), "a lamp with no post round it"
