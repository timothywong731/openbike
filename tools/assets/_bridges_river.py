"""1.6.4 bridges-river: the Thames bridges no ride crosses but rides see (Lambeth, Vauxhall, Southwark, the Millennium Bridge, the
Golden Jubilee and Hungerford bridges, Battersea, Putney and Richmond). Shared survey and kit.

Survey (the worldbuild venv: it reads the EA LiDAR):
  D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_bridges_river.py
writes tools/assets/lm164_bridges_river_survey.json. Per bridge: its frame (site: the midpoint of its OSM centreline, bearing: from
end a to end b, so +y runs a to b), its length, the deck's crown every STEP_M (the median of the EA 1 m DSM across the carriageway,
then a rolling median over 5 stations, which drops vehicles and lamps), the bank ground at each end (the DTM) and the river's level
(the chunks' water polygons). The OSM ways the model stands in for are NearbySite arms (their chunk ribbons, footpaths and levels.json
decks are left out when the GLB is there).

Kit (Blender 5.3, imported by each bridges_river_<name>.py): the frame is x across (east of the bearing), y along, z m OD; the GLB's
origin is the site at 0 m OD, yawed by the bearing, as city_landmarks.export does.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SURVEY = HERE / "lm164_bridges_river_survey.json"
WORLD = ROOT / "game/world_data/london_p1"
STEP_M = 4.0

# a, b: the ends of the OSM centreline (BNG) the frame runs along; half: the carriageway's half width the DSM is read across; ways: every
# OSM highway way on the river span (bridge=yes) that the model draws, so the game leaves it out.
BRIDGES = {
    "lambeth-bridge": dict(a=(530515.7, 178943.4), b=(530279.3, 178977.0), half=6.0, ways=[
        201619353, 1070252761, 119724182, 1358467398, 1227359387, 1409636119, 1417638424, 378460901, 683608887]),
}


def survey():
    """{name: survey} for BRIDGES, from the LiDAR (the shared tile cache) and the chunks' water."""
    sys.path[:0] = [str(HERE), str(ROOT / "tools/worldbuild")]
    from shapely.geometry import Point, Polygon
    from _city_survey import Lidar
    lidar = Lidar()
    water = []
    out = {}
    for name, cfg in BRIDGES.items():
        a, b = np.array(cfg["a"]), np.array(cfg["b"])
        site = (a + b) / 2
        d = (b - a) / np.hypot(*(b - a))
        bearing = math.degrees(math.atan2(d[0], d[1])) % 360
        nrm = np.array([d[1], -d[0]])   # +x: east of the bearing
        length = float(np.hypot(*(b - a)))
        ys = np.arange(-length / 2 - 24, length / 2 + 24 + 1e-6, STEP_M)
        across = np.linspace(-cfg["half"] + 1, cfg["half"] - 1, 9)
        dsm = np.array([[lidar.at("dsm", [site + d * y + nrm * x])[0] for x in across] for y in ys])
        crown = np.nanmedian(dsm, axis=1)
        crown = np.array([np.nanmedian(crown[max(0, i - 2):i + 3]) for i in range(len(crown))])
        dtm = np.array([lidar.at("dtm", [site + d * y])[0] for y in ys])
        if not water:
            for f in WORLD.glob("chunks/*/world.json"):
                for w in json.loads(f.read_text(encoding="utf-8"))["water"]:
                    if len(w["polygon"]) >= 3:
                        water.append((Polygon(w["polygon"]).buffer(0), w["h"]))
        river = [h for p, h in water if p.contains(Point(*site))]
        out[name] = {"site": [round(float(v), 2) for v in site], "bearing": round(bearing, 3), "length": round(length, 2),
                     "ways": [f"osm-{w}" for w in cfg["ways"]], "river": round(float(min(river)), 2) if river else None,
                     "profile": [[round(float(y), 1), round(float(h), 2), round(float(g), 2)] for y, h, g in zip(ys, crown, dtm)]}
    return out


# ---------------------------------------------------------------- the kit (Blender)

GRAPH = WORLD / "graph.json"
LANE_M, LANE_LO, LANE_HI = 1.9, .15, 2.3   # the lane rule: nothing static from 0.15 to 2.3 m over a ridden road within 1.9 m of it
SIDES = (-1, 1)


def load(name):
    """(survey, road(y), ground(y)): the bridge's survey entry, its deck crown and the DTM along its axis (station y, m OD)."""
    p = json.loads(SURVEY.read_text(encoding="utf-8"))[name]
    y, h, g = np.array(p["profile"]).T
    return p, (lambda s: float(np.interp(s, y, h))), (lambda s: float(np.interp(s, y, g)))


def arc(ya, yb, zs, zc, n):
    """A segmental arch's intrados from (ya, zs) over its crown zc to (yb, zs): n + 1 (y, z) points and the outward normals."""
    w, h = (yb - ya) / 2, zc - zs
    r = (w * w + h * h) / (2 * h)
    cy, cz = (ya + yb) / 2, zc - r
    t0 = math.asin(min(1.0, w / r))
    out = []
    for i in range(n + 1):
        t = -t0 + 2 * t0 * i / n
        out.append(((cy + r * math.sin(t), cz + r * math.cos(t)), (math.sin(t), math.cos(t))))
    return out


def rib(m, x0, x1, ya, yb, zs, zc, depth, colour, n=12):
    """An arch rib (or a barrel, wide in x) from x0 to x1: the intrados arc and `depth` over it, radially."""
    from city_landmarks import solid
    solid(m, [[(x0, y, z), (x1, y, z), (x1, y + ny * depth, z + nz * depth), (x0, y + ny * depth, z + nz * depth)]
              for (y, z), (ny, nz) in arc(ya, yb, zs, zc, n)], colour)


def spandrel(m, x0, x1, ya, yb, zs, zc, top, colour, n=12):
    """A solid spandrel wall from x0 to x1 over an arch: the intrados below, top(y) above (a stone bridge's face and fill)."""
    from city_landmarks import solid
    pts = [p for p, _ in arc(ya, yb, zs, zc, n)]
    ring = pts + [(yb, top(yb))] + [(y, top(y)) for y in np.linspace(yb, ya, n + 1)[1:-1]] + [(ya, top(ya))]
    solid(m, [[(x0, y, z) for y, z in ring], [(x1, y, z) for y, z in ring]], colour)


def pier(m, y, half, x0, x1, nose, z0, z1, colour, taper=0.0):
    """A river pier: its plan from x0 to x1 across the bridge (along the stream), `half` either side of station y, pointed cutwaters
    `nose` long at both ends; from z0 to z1, its sides drawn in by `taper` at the top."""
    from city_landmarks import solid
    def plan(k):
        return [(x0 + k, y - half + k), (x1 - k, y - half + k), (x1 + nose - k, y), (x1 - k, y + half - k), (x0 + k, y + half - k),
                (x0 - nose + k, y)]
    solid(m, [[(u, v, z0) for u, v in plan(0)], [(u, v, z1) for u, v in plan(taper)]], colour)


def ridden(p, reach=60.0):
    """The ridden centrelines near the bridge, in its frame: [(x, y, h)] per graph edge, within reach of its ends or its axis."""
    e, n = p["site"]
    b = math.radians(p["bearing"])
    out = []
    for edge in json.loads(GRAPH.read_text(encoding="utf-8"))["edges"]:
        pts = [((q["e"] - e) * math.cos(b) - (q["n"] - n) * math.sin(b), (q["e"] - e) * math.sin(b) + (q["n"] - n) * math.cos(b), q["h"])
               for q in edge["points"]]
        if any(abs(x) < reach and abs(y) < p["length"] / 2 + reach for x, y, _ in pts):
            out.append(np.array(pts))
    return out


def lane_clear(m, p):
    """The lane rule, asserted on the model in its frame: no vertex from LANE_LO to LANE_HI over a ridden road within LANE_M of its
    centreline (2 m sampled; the vertices of a face spanning the lane are as near as its corners, so faces are kept small there)."""
    v = np.array(m.verts)
    bad = 0
    for pts in ridden(p):
        for (xa, ya, ha), (xb, yb, hb) in zip(pts, pts[1:]):
            d = np.array([xb - xa, yb - ya])
            L = max(float(np.hypot(*d)), 1e-9)
            t = np.clip(((v[:, 0] - xa) * d[0] + (v[:, 1] - ya) * d[1]) / L ** 2, 0, 1)
            dist = np.hypot(v[:, 0] - (xa + t * d[0]), v[:, 1] - (ya + t * d[1]))
            h = ha + t * (hb - ha)
            bad += int(((dist < LANE_M) & (v[:, 2] > h + LANE_LO) & (v[:, 2] < h + LANE_HI)).sum())
    assert not bad, (p["ways"][0], "vertices in a ridden lane", bad)


def build(name, make, finish, budget=15000):
    """Blender main: the shared palettes plus `finish`, one London Finish material, the GLB at the survey's site, yawed by its bearing,
    after the lane check."""
    import bpy
    from city_landmarks import PALETTE, export
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    p = load(name)[0]
    m = make()
    lane_clear(m, p)
    export(name, m, budget, p["bearing"])


if __name__ == "__main__":
    old = json.loads(SURVEY.read_text(encoding="utf-8")) if SURVEY.exists() else {}
    SURVEY.write_text(json.dumps(old | survey(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for k, v in json.loads(SURVEY.read_text(encoding="utf-8")).items():
        print(k, v["site"], v["bearing"], v["length"], "river", v["river"])
        print("  ", " ".join(f"{y:.0f}:{h:.1f}/{g:.1f}" for y, h, g in v["profile"]))
