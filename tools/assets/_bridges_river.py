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
    # 1.5 m east of the OSM carriageway: the deck's middle (its footways are 10 and 12 m either side)
    "vauxhall-bridge": dict(a=(530248.55, 178103.63), b=(530031.65, 178253.93), half=8.0, ways=[
        749336136, 742204207, 742204209, 742204210, 1083956949]),
    "southwark-bridge": dict(a=(532328.9, 180495.6), b=(532401.1, 180709.2), half=6.0, ways=[
        2700151, 290644470, 290644472, 1555346830, 1555346833]),
    "millennium-bridge": dict(a=(532051.6, 180514.6), b=(532056.2, 180839.3), half=1.5, ways=[
        7225371, 7225360, 7225364, 3713268, 7225356]),
    # the railway's axis (OSM way 256367743) from the south bank to the north river wall; the footbridges' ways run either side of it
    "hungerford-bridge": dict(a=(530722.96, 180176.86), b=(530431.67, 180310.84), half=6.0, ways=[]),
    "golden-jubilee-bridges": dict(a=(530722.96, 180176.86), b=(530431.67, 180310.84), half=6.0, ways=[4254123, 4254120]),
    "battersea-bridge": dict(a=(527063.3, 177271.7), b=(526939.9, 177477.8), half=4.5, ways=[23017704, 536788085, 536788089]),
    "putney-bridge": dict(a=(524172.1, 175644.8), b=(524289.8, 175823.5), half=7.0, ways=[
        739664513, 739664512, 739664511, 1443360236, 220100006, 292718364, 292718369]),
    "richmond-bridge": dict(a=(517664.7, 174463.3), b=(517766.4, 174562.3), half=3.5, ways=[22957506]),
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
    """A solid spandrel wall from x0 to x1 over an arch: the intrados below, top(y) above (a stone bridge's face and fill), swept
    along y as a box section (its ends are quads, never a concave cap)."""
    from city_landmarks import solid
    solid(m, [[(x0, y, z), (x1, y, z), (x1, y, max(top(y), z + .1)), (x0, y, max(top(y), z + .1))]
              for (y, z), _ in arc(ya, yb, zs, zc, n)], colour)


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


def arch_bridge(m, name, c):
    """A deck-arch river bridge (Lambeth's build, generalised): c holds piers (the river piers' centre stations: OSM's water stops at
    them), pier_w, faces (the abutment faces), y0, y1 (the deck's ends), half (the deck's half width), road_half, spring (m OD), drop (the
    crown's soffit under the road), rib (the outer ribs' depth), post (the open spandrels' standards' pitch; 0: solid spandrels), nose
    (cutwaters), solid (a solid parapet, else a railing of balusters every `baluster` m), and the colours barrel, rib_colour,
    post_colour, fascia, parapet, cap, pier, road, paving. pier_w may be one per pier, and spring and drop one per span (a stone
    bridge's land arches). Returns (survey, road, ground) for the bridge's own fittings."""
    from _bridges_deck import TOP, sweep
    p, road, ground = load(name)
    assert abs(c["rib"] - .8) > .01, "the outer ribs' extrados (crown - .1 + rib) would lie on the barrel's (crown + .7)"
    centres, (a0, a1) = c["piers"], c["faces"]
    pws = list(c["pier_w"]) if np.ndim(c["pier_w"]) else [c["pier_w"]] * len(centres)
    span = lambda key, i: c[key][i] if np.ndim(c[key]) else c[key]
    river, half, Y0, Y1 = p["river"], c["half"], c["y0"], c["y1"]
    st = np.unique(np.concatenate([np.linspace(Y0, Y1, c.get("stations", 46)), [a0, a1], centres]))

    def run(x0, x1, z0, z1, colour, inset, lo=Y0, hi=Y1):
        for s in SIDES:
            sweep(m, st, road, s * x0, s * x1, z0, z1, colour, lo, hi, inset)

    sweep(m, st, road, -half + .3, half - .3, -1.0, -.05, c["barrel"], Y0, Y1)
    sweep(m, st, road, -c["road_half"], c["road_half"], -.1, TOP, c["road"], Y0, Y1, .03)
    run(c["road_half"] - .1, half - .25, -.2, .18, c["paving"], .06)
    run(half - .4, half + .05, -1.25, .25, c["fascia"], .09)
    if c.get("solid"):
        run(half - .45, half - .05, .15, 1.05, c["parapet"], .12)
        run(half - .5, half, 1.0, 1.15, c["cap"], .15)
    else:
        run(half - .3, half - .08, .22, .34, c["parapet"], .12)
        run(half - .32, half - .06, 1.02, 1.16, c["parapet"], .15)
        run(half - .26, half - .12, .62, .7, c["parapet"], .18)
        for s in SIDES:
            for y in np.arange(Y0 + 1.2, Y1 - 1, c.get("baluster", 2.5)):
                m.box(s * (half - .19), y, road(y) + .3, .07, .07, .76, c["parapet"])

    ends = [a0] + [y + k * w / 2 for y, w in zip(centres, pws) for k in (-1, 1)] + [a1]
    for i, (lo, hi) in enumerate(zip(ends[::2], ends[1::2])):
        mid, spring = (lo + hi) / 2, span("spring", i)
        crown = road(mid) - span("drop", i)
        rib(m, -half + .6, half - .6, lo - .1, hi + .1, spring, crown, .7, c["barrel"])
        for s in SIDES:
            rib(m, s * (half - .7), s * (half - .05), lo - .05, hi + .05, spring, crown - .1, c["rib"], c["rib_colour"])
            if not c["post"]:
                spandrel(m, s * (half - .5), s * (half - .15), lo, hi, spring + c["rib"] / 2, crown - .1 + c["rib"] / 2,   # on the rib
                         lambda y: road(y) - .98, c["post_colour"])
                continue
            w, h = (hi - lo) / 2, crown - .1 - spring
            r = (w * w + h * h) / (2 * h)
            for y in np.arange(lo + c["post"], hi - c["post"] * .8, c["post"]):
                ext = crown - .1 - r + (r * r - (y - mid) ** 2) ** .5 + c["rib"] - .1
                if road(y) - 1.0 - ext > .25:
                    m.box(s * (half - .38), y, ext - .05, .22, .22, road(y) - 1.0 - ext + .1, c["post_colour"])

    for i, (y, pw) in enumerate(zip(centres, pws)):
        spring = min(span("spring", i), span("spring", i + 1))
        pier(m, y, pw / 2, -half + 1.2, half - 1.2, c["nose"], river - 1.0, spring - .3, c["pier"], .15)
        pier(m, y, pw / 2 + .2, -half + 1.0, half - 1.0, c["nose"] + .2, spring - .35, spring, c["pier"])
        m.rectangular(0, y, [(spring - .05, 2 * half + .3, pw - .3), (road(y) - .95, 2 * half + .3, pw - .3)], c["pier"])
    low = min(span("spring", 0), span("spring", len(centres)))
    for lo, hi in ((Y0 + .2, a0 + .3), (a1 - .3, Y1 - .2)):
        sweep(m, np.linspace(lo, hi, 5), road, -half + .2, half - .2, lambda y: min(ground(y), low) - .6 - road(y), -.95,
              c["pier"], lo, hi)
    return p, road, ground


def figure(m, x, y, z, height, facing, colour, attribute=None):
    """A stylised standing robed figure (bronze or stone), faceted: the robe's skirt and body as one lathe, the head, two arms (one
    raised holding an attribute rod if given), facing +x (facing=1) or -x (-1). From z up `height` m."""
    from _bridges_deck import lathe as lth, rod as rd
    k = height / 3.0
    lth(m, x, y, [(z, .55 * k), (z + 1.2 * k, .42 * k), (z + 2.0 * k, .36 * k), (z + 2.35 * k, .3 * k), (z + 2.45 * k, .14 * k)], colour, 7)
    lth(m, x, y, [(z + 2.4 * k, .12 * k), (z + 2.6 * k, .19 * k), (z + 2.85 * k, .17 * k), (z + 3.0 * k, .06 * k)], colour, 6)
    rd(m, (x, y - .32 * k, z + 2.2 * k), (x + facing * .3 * k, y - .45 * k, z + 1.5 * k), .08 * k, colour)
    hand = (x + facing * .25 * k, y + .5 * k, z + 2.7 * k)
    rd(m, (x, y + .32 * k, z + 2.2 * k), hand, .08 * k, colour)
    if attribute:
        rd(m, (hand[0], hand[1], hand[2] - .6 * k), (hand[0], hand[1], hand[2] + attribute * k), .05 * k, colour)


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
