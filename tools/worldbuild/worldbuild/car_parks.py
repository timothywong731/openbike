"""python -m worldbuild.car_parks london_p1 --out ../../game/world_data/london_p1  (run from tools/worldbuild)

car_parks.json beside graph.json (1.4): the network's big surface car parks (a retail park's, a supermarket's), read by
OpenBike.Core.World.CarParksData and dressed by the game's CarParkDressing (asphalt ground, white bay lines, kerbed islands with a tree
or a lighting column, parked cars). Scenery only: graph.json and routes.json never change. BNG metres (2 dp), angles radians:
  car_parks[] {id: "osm-<way>", surface: [[ring, hole, ...], ...], bays: [[e, n, yaw], ...], trees: [[e, n, yaw], ...],
               lamps: [[e, n, yaw], ...]}
            An amenity=parking area (a closed way or a multipolygon) with parking=surface or no parking tag (not multi-storey,
            underground, rooftop or a street's lane), not covered and not a building, of MIN_M2 or more, with a point in the area's
            chunks. surface: its outline less the buildings in it (BUILDING_GAP_M round each) and the network's carriageways
            (their half width plus ROAD_GAP_M: everything on it stays clear of the lane rule's 1.9 m), simplified; pieces under
            MIN_PIECE_M2 dropped. bays: BAY_W by BAY_D rectangles, (e, n) the centre, yaw the bearing (atan2(dn, de)) from the aisle
            into the bay, every one inside the surface less EDGE_M and clear of every drawn street (a highway way's half width) and
            of the other bays. Two layouts are tried: along OSM's own service=parking_aisle ways
            (a row each side, AISLE_HALF_M from the aisle's centreline unless its width is tagged), and a grid of double rows
            (BAY_D + AISLE_M + BAY_D, back to back) along the surface's minimum rectangle's long side, at the cross offset (every
            GRID_TRY_M) that fits the most; the aisles' layout is kept while it holds AISLE_SHARE of the grid's bays (a car park
            with one of its aisles mapped gets the grid). trees, lamps: the islands: in each row's runs of MIN_RUN or more bays, every
            ISLAND_EVERY-th bay (from the run's ISLAND_FIRST) is a kerbed island instead (a bay's size and yaw), alternately a
            tree's and a lighting column's along the car park.
            A car park with under MIN_BAYS bays is left out. The game paints the surface asphalt, draws the bays' lines, raises
            the islands' kerbs (0.12 m: under the lane rule's floor), plants a tree or stands a column on each, and parks a car in
            most bays (by a hash of its position).
One extra query, cached as data/raw/osm_<area>[_<region>]_parking.json; buildings and streets come from build_area's caches. Optional
for the game: without it no car park is dressed. (c) OpenStreetMap contributors, ODbL."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

from . import osm as osmmod
from .roads import NON_ROAD, highway_width, underground

ROOT = Path(__file__).resolve().parents[1]
QUERY = ['way["amenity"="parking"]', 'relation["amenity"="parking"]']
ATTRIBUTION = ["Surface car parks and parking aisles (c) OpenStreetMap contributors, ODbL"]
SURFACE = {None, "surface"}
MIN_M2, MIN_PIECE_M2, MIN_BAYS = 400.0, 60.0, 8
BUILDING_GAP_M, ROAD_GAP_M, EDGE_M = 0.5, 3.0, 0.3
BAY_W, BAY_D, AISLE_M, AISLE_HALF_M = 2.5, 4.8, 6.0, 3.0
GRID_TRY_M = 1.0
AISLE_SHARE = 0.5   # OSM's aisles are the real layout: kept over the grid while they hold at least this share of its bays
MIN_RUN, ISLAND_EVERY, ISLAND_FIRST = 6, 8, 3
OVERLAP_M2 = 0.05


def _r(v):
    return round(float(v), 2)


def candidates(osm):
    """[(id, polygon)]: the surface car parks of at least MIN_M2 (module docstring)."""
    out = []
    for tags, g, i in osmmod.polygons(osm):
        if tags.get("amenity") != "parking" or tags.get("parking") not in SURFACE or "building" in tags:
            continue
        if tags.get("covered", "no") != "no" or underground(tags):
            continue
        g = shapely.make_valid(g)
        if g.area >= MIN_M2:
            out.append((f"osm-{i}", g))
    return out


def _rect(e, n, yaw, w=BAY_W, d=BAY_D):
    """A bay's rectangle: d along yaw, w across."""
    c, s = math.cos(yaw), math.sin(yaw)
    pts = [(e + c * a * d / 2 - s * b * w / 2, n + s * a * d / 2 + c * b * w / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return Polygon(pts)


class _Fit:
    """Accepts bays that fit: inside room, clear of the streets and of the bays accepted so far."""

    def __init__(self, room, streets):
        self.room, self.streets, self.bays, self.cells = prep(room), prep(streets) if streets is not None else None, [], {}

    def take(self, e, n, yaw, row):
        r = _rect(e, n, yaw)
        if not self.room.contains(r) or (self.streets is not None and self.streets.intersects(r)):
            return False
        ce, cn = int(e // BAY_D), int(n // BAY_D)   # a bay reaches under 2.7 m from its centre: the 3x3 cells round it hold any it meets
        near = [q for de in (-1, 0, 1) for dn in (-1, 0, 1) for q in self.cells.get((ce + de, cn + dn), ())]
        if any(r.intersection(q).area > OVERLAP_M2 for q in near):
            return False
        self.bays.append((e, n, yaw, row))
        self.cells.setdefault((ce, cn), []).append(r)
        return True


def _along_aisles(room, streets, aisles):
    """Bays in rows either side of each parking aisle (module docstring)."""
    fit = _Fit(room, streets)
    for k, (line, half) in enumerate(aisles):
        for side in (-1, 1):
            for d in np.arange(BAY_W / 2, line.length, BAY_W):
                p, q = line.interpolate(max(0.0, d - 0.5)), line.interpolate(min(line.length, d + 0.5))
                t = math.atan2(q.y - p.y, q.x - p.x)
                yaw = t + side * math.pi / 2
                c = line.interpolate(d)
                off = half + BAY_D / 2
                fit.take(c.x + math.cos(yaw) * off, c.y + math.sin(yaw) * off, yaw, (k, side))
    return fit.bays


def _grid(room, streets, poly):
    """Double rows of bays along poly's minimum rectangle's long side, at the cross offset that fits the most."""
    rect = list(poly.minimum_rotated_rectangle.exterior.coords)
    (x0, y0), (x1, y1), (x2, y2) = rect[0], rect[1], rect[2]
    a = math.atan2(y1 - y0, x1 - x0) if math.hypot(x1 - x0, y1 - y0) >= math.hypot(x2 - x1, y2 - y1) else math.atan2(y2 - y1, x2 - x1)
    c = poly.centroid
    local = affinity.rotate(poly, -a, origin=c, use_radians=True)   # u = local x along the long side, v across
    u0, v0, u1, v1 = local.bounds
    period = 2 * BAY_D + AISLE_M
    best = []
    for off in np.arange(0.0, period, GRID_TRY_M):
        fit = _Fit(room, streets)
        k = 0
        for base in np.arange(v0 - period + off, v1, period):
            # row A faces down (its aisle above it), row B up: back to back with the next module's row A
            for row, (dv, face) in enumerate(((BAY_D / 2, -math.pi / 2), (BAY_D + AISLE_M + BAY_D / 2, math.pi / 2))):
                for u in np.arange(u0 + BAY_W / 2, u1, BAY_W):
                    lu, lv = u - c.x, base + dv - c.y
                    e = c.x + lu * math.cos(a) - lv * math.sin(a)
                    n = c.y + lu * math.sin(a) + lv * math.cos(a)
                    fit.take(e, n, a + face, (k, row))
            k += 1
        if len(fit.bays) > len(best):
            best = fit.bays
    return best


def _islands(bays):
    """Split bays into (bays, tree islands, lamp islands): in each row's runs of MIN_RUN or more, every ISLAND_EVERY-th from
    ISLAND_FIRST is an island, alternately a tree's and a lamp's."""
    rows = {}
    for b in bays:
        rows.setdefault(b[3], []).append(b)
    keep, islands = [], []
    for row in rows.values():
        yaw = row[0][2]
        along = (math.cos(yaw + math.pi / 2), math.sin(yaw + math.pi / 2))
        row.sort(key=lambda b: b[0] * along[0] + b[1] * along[1])
        runs, run = [], [row[0]]
        for prev, b in zip(row, row[1:]):
            if math.hypot(b[0] - prev[0], b[1] - prev[1]) <= BAY_W * 1.2:
                run.append(b)
            else:
                runs.append(run)
                run = [b]
        runs.append(run)
        for run in runs:
            for j, b in enumerate(run):
                if len(run) >= MIN_RUN and j >= ISLAND_FIRST and (j - ISLAND_FIRST) % ISLAND_EVERY == 0 and j < len(run) - 1:
                    islands.append(b)
                else:
                    keep.append(b)
    islands.sort(key=lambda b: (b[0], b[1]))
    return keep, islands[::2], islands[1::2]


def _points(bays):
    return [[_r(e), _r(n), round(float(y) % math.tau, 4)] for e, n, y, _ in bays]


def _rings(g):
    """[[exterior, hole, ...]] of each polygon in g (2 dp, no repeat point)."""
    return [[[[_r(x), _r(y)] for x, y in ring.coords[:-1]] for ring in (p.exterior, *p.interiors)]
            for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area >= MIN_PIECE_M2]


def build(parking, base, buildings, net, chunks=None):
    """car_parks.json's dict. parking: the OSM parking layer; base: the OSM highways (streets and parking aisles); buildings:
    footprints; net: the network's ridden centrelines [([(e, n), ...], width_m)]; chunks: the area's 500 m chunk keys (None: all)."""
    bt = STRtree(list(buildings)) if len(buildings) else None
    roads = [LineString(p).buffer((w or 6.0) / 2 + ROAD_GAP_M) for p, w in net if len(p) >= 2]
    rt = STRtree(roads) if roads else None
    streets, aisles = [], []
    for tags, pts, _ in osmmod.lines(base):
        hw = tags.get("highway")
        if hw in NON_ROAD or len(pts) < 2 or underground(tags) or tags.get("area") == "yes":
            continue
        if hw == "service" and tags.get("service") == "parking_aisle":
            w = highway_width(tags) if "width" in tags else 2 * AISLE_HALF_M
            aisles.append((LineString(pts), max(w / 2, AISLE_HALF_M)))
        else:
            streets.append(LineString(pts).buffer(highway_width(tags) / 2))
    st = STRtree(streets) if streets else None
    at = STRtree([a for a, _ in aisles]) if aisles else None
    out = []
    for cid, poly in candidates(parking):
        if chunks is not None and not any((int(e // 500), int(n // 500)) in chunks
                                          for e, n in shapely.get_coordinates(poly.envelope)):
            continue
        cut = [buildings[i].buffer(BUILDING_GAP_M) for i in bt.query(poly)] if bt is not None else []
        cut += [roads[i] for i in rt.query(poly)] if rt is not None else []
        surface = shapely.make_valid(poly.difference(unary_union(cut)) if cut else poly).simplify(0.2)
        if surface.is_empty or surface.area < MIN_PIECE_M2:
            continue
        room = surface.buffer(-EDGE_M)
        near = unary_union([streets[i] for i in st.query(poly)]) if st is not None and len(st.query(poly)) else None
        mine = [(aisles[i][0].intersection(poly.buffer(1.0)), aisles[i][1]) for i in at.query(poly)] if at is not None else []
        mine = [(seg, h) for a, h in mine for seg in getattr(a, "geoms", [a]) if seg.geom_type == "LineString" and seg.length >= BAY_W]
        bays = _grid(room, near, surface)
        if mine and len(aisle := _along_aisles(room, near, mine)) >= AISLE_SHARE * len(bays):
            bays = aisle
        if len(bays) < MIN_BAYS:
            continue
        keep, trees, lamps = _islands(bays)
        out.append({"id": cid, "surface": _rings(surface), "bays": _points(keep), "trees": _points(trees), "lamps": _points(lamps)})
    return {"attribution": ATTRIBUTION, "car_parks": out}


def run(area, out_dir, raw=None):
    from .parkkit import buildings_of
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    bbox = tuple(osmmod.config(area)["bbox_bng"])
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    chunks = {(c["e0"] // 500, c["n0"] // 500) for c in ix["chunks"]}
    base = osmmod.fetch_area(area, bbox, raw)
    feats = osmmod.fetch_area(area, bbox, raw, "_features", osmmod.FEATURE_QUERY)
    parking = osmmod.fetch_area(area, bbox, raw, "_parking", QUERY)
    edges = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))["edges"]
    net = [([(q["e"], q["n"]) for q in e["points"]], e.get("widthM")) for e in edges]
    d = build(parking, base, [g for _, g in buildings_of(feats)], net, chunks)
    p = out_dir / "car_parks.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    cp = d["car_parks"]
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(cp)} car parks, {sum(len(c['bays']) for c in cp)} bays, "
          f"{sum(len(c['trees']) for c in cp)} tree and {sum(len(c['lamps']) for c in cp)} lamp islands")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write car_parks.json beside an area's graph.json (needs the cached OSM)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
