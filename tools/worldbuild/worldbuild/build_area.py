"""python -m worldbuild.build_area regents_park --out ../../game/world_data/regents_park  (run from tools/worldbuild)
An area with a [network] table (london_p1) builds a road graph, preset routes and 500 m chunks instead of one loop."""
import argparse
import glob
import json
import shutil
import time
import tomllib
from pathlib import Path

import numpy as np
from shapely import contains_xy, make_valid
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import unary_union

from . import buildings, chunks, elevation, landcover, life, lidar, network, osm as osmmod, pads, scatter
from .geo import road_points
from .roads import NON_ROAD, chain_loop, measured_widths, orient_clockwise, resample, smooth_loop, start_near

ROOT = Path(__file__).resolve().parents[1]
DUPLICATE_M = 25.0   # a way named like a network road and lying wholly this close to it is that road's other carriageway
ATTRIBUTION = ["© OpenStreetMap contributors (ODbL)",
               "Contains Environment Agency information © Environment Agency and database right, licensed under the Open Government Licence v3.0"]


def _tiles(pattern, bbox):
    """Cached LiDAR tiles (e_n.tif) overlapping bbox, sorted: an area never mosaics another area's tiles."""
    e0, n0, e1, n1 = bbox
    out = []
    for f in sorted(glob.glob(pattern)):
        e, n = map(int, Path(f).stem.split("_"))
        if e < e1 and e + lidar.TILE_M > e0 and n < n1 and n + lidar.TILE_M > n0:
            out.append(f)
    return out


def _osm(area, bbox, widths=()):
    """The area's OSM ways and features, with its measured carriageway widths (the area's `widths`) where OSM has none."""
    osm = osmmod.fetch_area(area, bbox, ROOT / "data" / "raw")
    feats = osmmod.fetch_area(area, bbox, ROOT / "data" / "raw", "_features", osmmod.FEATURE_QUERY)
    return measured_widths({"elements": osm["elements"] + feats["elements"]}, widths)


def _check_loop(rc, pts, enclosed_pts):
    """Guard: the chosen face must be the carriageway, not a fragment or an outer ring."""
    if not rc["closed"]:
        return
    a = np.asarray(pts + pts[:1])
    perim = float(np.hypot(*np.diff(a, axis=0).T).sum())
    lo, hi = rc.get("length_m", [0, 1e9])
    if not lo <= perim <= hi:
        raise RuntimeError(f"road {rc['id']}: loop perimeter {perim:.0f} m outside {lo}-{hi} m; wrong OSM face chosen")
    if enclosed_pts:
        c = np.mean(enclosed_pts, axis=0)
        if not Polygon(pts).contains(Point(c)):
            raise RuntimeError(f"road {rc['id']}: loop does not enclose '{rc['must_enclose_osm_name']}'; wrong OSM face chosen")


def _water(osm, dtm, bbox):
    out = []
    e0, n0, e1, n1 = bbox
    for tags, geom, _ in osmmod.polygons(osm):
        if tags.get("natural") != "water":
            continue
        for poly in getattr(geom, "geoms", [geom]):
            minx, miny, maxx, maxy = poly.bounds
            if maxx < e0 or minx > e1 or maxy < n0 or miny > n1:
                continue
            xs, ys = np.meshgrid(np.arange(minx, maxx + 4, 4.0), np.arange(miny, maxy + 4, 4.0))
            inside = contains_xy(poly, xs.ravel(), ys.ravel())
            pts = np.column_stack([xs.ravel()[inside], ys.ravel()[inside]])
            if not len(pts):
                pts = np.array([[poly.centroid.x, poly.centroid.y]])
            h = elevation.sample(dtm, pts)
            if np.isnan(h).all():
                continue
            out.append({"polygon": [[round(x, 2), round(y, 2)] for x, y in poly.exterior.coords[:-1]],
                        "h": round(float(np.nanpercentile(h, 10)), 3)})
    return out


def _level(dtm, bbox, roads, water, osm):
    """Levels the area's terrain pads (pads.py) into its DTM, clear of the ridden carriageways' burn reach (roads: [(centreline
    points, width_m)]) and the water, so the routes' heights and the lakes' levels never change, and never raising the ground
    against another building (osm's). Returns (the pads' regions and base blends, the buildings): chunks.bed never raises the
    ground in either (within elevation.OTHERS_M of a building)."""
    keep_out = unary_union([LineString([q[:2] for q in p]).buffer(w / 2 + 2.0) for p, w in roads] + [Polygon(x["polygon"]) for x in water])
    blds = [make_valid(g) for t, g, _ in osmmod.polygons(osm) if "building" in t]
    pl, others = pads.area_pads(bbox, lambda xy: elevation.sample(dtm, xy), blds)
    elevation.level(dtm, pl, keep_out=keep_out, others=others)
    return unary_union([r[0].buffer(r[2]) for r in pl]), unary_union(blds)


def build(area, out_dir):
    cfg = tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))
    if "network" in cfg:
        return _build_network(area, cfg, Path(out_dir))
    bbox = tuple(cfg["bbox_bng"])
    for kind in ("dtm", "dsm"):
        pattern = str(ROOT / cfg["lidar"][kind])
        if not glob.glob(pattern):
            lidar.ensure(bbox, Path(pattern).parent, kind)
    dtm = _tiles(str(ROOT / cfg["lidar"]["dtm"]), bbox)
    dsm = _tiles(str(ROOT / cfg["lidar"]["dsm"]), bbox)
    osm = _osm(area, bbox, cfg.get("widths", []))
    lines = [(t, p, i) for t, p, i in osmmod.lines(osm) if t["highway"] not in NON_ROAD]

    roads, burn, rideable_names = [], [], set()
    extent = box(*bbox)
    for rc in cfg["roads"]:
        rideable_names.add(rc["osm_name"])
        rideable_names.update(rc.get("also_osm_names", []))
        names = {rc["osm_name"], *rc.get("also_osm_names", [])}
        loop = orient_clockwise(smooth_loop(chain_loop([p for t, p, _ in lines if t.get("name") in names])))
        pts = resample(loop, 2.0, closed=rc["closed"])
        _check_loop(rc, pts, [q for t, p, _ in osmmod.lines(osm) if t.get("name") == rc.get("must_enclose_osm_name") for q in p])
        pts = start_near(pts, [q for t, p, _ in lines if t.get("name") == rc["start_near_osm_name"] for q in p])
        h = elevation.profile(dtm, pts, rc["closed"])
        roads.append({"id": rc["id"], "name": rc["osm_name"], "rideable": True, "closed": rc["closed"],
                      "width_m": rc["width_m"], "points": road_points(pts, h)})
        burn.append((pts + ([pts[0]] if rc["closed"] else []), list(h) + ([h[0]] if rc["closed"] else []), rc["width_m"]))

    water = _water(osm, dtm, bbox)
    held, walls = _level(dtm, bbox, [(pts, width) for pts, h, width in burn], water, osm)
    side = chunks.side_streets(lines, lambda t, i: t.get("name") in rideable_names, extent, dtm,   # drawn, not rideable
                               [([(x, y, z) for (x, y), z in zip(pts, h)], width) for pts, h, width in burn])
    roads += side

    terrain = elevation.grid_info(bbox, 2.0)
    g = elevation.grid(dtm, bbox, 2.0)
    for pts, h, width in burn:
        elevation.burn_road(g, terrain, [(x, y, z) for (x, y), z in zip(pts, h)], width / 2)
    chunks.bed(g, terrain, side, lines, unary_union([LineString(pts).buffer(width / 2 + 2.0) for pts, h, width in burn]), held, walls)
    landcover.lower_under_water(g, terrain, [(Polygon(w["polygon"]), w["h"]) for w in water])
    lc = landcover.rasterize(osm, terrain)

    oc = next(r for r in roads if r["id"] == "outer-circle")
    centre = [(p[0], p[1]) for p in oc["points"]]
    landcover.park_side_to_grass(lc, terrain, centre)
    road_buf = LineString(centre).buffer(oc["width_m"] / 2)
    parks = [g for t, g, _ in osmmod.polygons(osm) if t.get("leisure") in ("park", "garden") or t.get("landuse") == "grass"]
    bld = buildings.extract(osm, dtm, dsm, cfg.get("style_overrides", []), bbox, road_buf, centre)
    outline = {i for t, p, i in lines if t.get("area") == "yes"}   # an area's outline is no ribbon a trunk stands in
    line = lambda r: (LineString([q[:2] for q in r["points"]]), r["width_m"])
    avoid, walls = scatter.no_trunk([line(r) for r in roads if not r["rideable"] and int(r["id"].split("-")[1]) not in outline],
                                    [b["footprint"] for b in bld], ride=[line(r) for r in roads if r["rideable"]])
    tr = scatter.trees(osm, centre, parks, dtm, dsm, bbox=bbox, avoid=avoid, walls=walls)
    rl = scatter.railings(osm, centre, dtm=dtm, bbox=bbox, gardens=[g for t, g, _ in osmmod.polygons(osm) if t.get("leisure") in ("park", "garden")],
                          blockers=[b["footprint"] for b in bld])

    route = cfg["routes"][0]  # life data follows the ride route (first route; one closed road segment)
    seg = route["segments"][0]
    ride = next(r for r in roads if r["id"] == seg["road"])
    rpts = [(p[0], p[1], p[2]) for p in ride["points"]][::seg["dir"]]
    rcfg = next(r for r in cfg["roads"] if r["id"] == seg["road"])
    names = {rcfg["osm_name"], *rcfg.get("also_osm_names", [])}
    fp, lanes, poi = life.build(osm, rpts, ride["closed"], route["start_offset_m"], names, water, tr, dtm, bbox)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / terrain["file"]).write_bytes(g.astype("<f4").tobytes())
    (out / "landcover.u8").write_bytes(lc.tobytes())
    world = {"area": area, "crs": "EPSG:27700", "origin": {"e": cfg["origin"][0], "n": cfg["origin"][1]},
             "roads": roads,
             "routes": [{"id": r["id"], "name": r["name"], "segments": r["segments"], "start_offset_m": r["start_offset_m"]}
                        for r in cfg["routes"]],
             "terrain": terrain,
             "landcover": {"file": "landcover.u8", "classes": landcover.CLASSES},
             "water": water, "buildings": bld, "trees": tr, "railings": rl,
             "attribution": ATTRIBUTION}
    (out / "world.json").write_text(json.dumps(world, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    for name, data in (("footpaths", fp), ("lanes", lanes), ("poi", poi)):
        (out / f"{name}.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return world


def _build_network(area, cfg, out):
    """graph.json, routes.json and chunks/<cx>_<cz>/ for the roads in cfg; LiDAR only along the road corridors."""
    t0 = time.monotonic()
    bbox = tuple(cfg["bbox_bng"])
    osm = _osm(area, bbox, cfg.get("widths", []))
    lines = [(t, p, i) for t, p, i in osmmod.lines(osm) if t["highway"] not in NON_ROAD]
    roads = network.centrelines(lines, cfg["roads"])
    corridor = unary_union([LineString(r["line"]) for r in roads]).buffer(cfg["network"]["corridor_m"])
    t1 = time.monotonic()
    fetched = {kind: lidar.ensure(corridor.bounds, (ROOT / cfg["lidar"][kind]).parent, kind, geom=corridor) for kind in ("dtm", "dsm")}
    t2 = time.monotonic()
    print(f"lidar: fetched {fetched} corridor tiles in {t2 - t1:.0f} s")
    dtm = _tiles(str(ROOT / cfg["lidar"]["dtm"]), bbox)
    dsm = _tiles(str(ROOT / cfg["lidar"]["dsm"]), bbox)
    nodes, edges = network.graph(roads, lambda pts, closed, fill_m: elevation.profile(dtm, pts, closed, fill_m=fill_m))
    network.mark_uturns(nodes, cfg["network"].get("uturn", []))
    routes = network.routes(cfg["routes"], nodes, edges)
    water = _water(osm, dtm, bbox)
    held, walls = _level(dtm, bbox, [([(q["e"], q["n"]) for q in e["points"]], e["widthM"]) for e in edges], water, osm)

    names = {r["id"]: set(r["osm_names"]) for r in cfg["roads"]}
    side = network.side_streets(lines, roads, DUPLICATE_M)   # every other road, less a road's own other carriageway
    along = network.alongside(lines, roads)      # the car road a ridden track is named after: an open road, no barrier
    net = MultiLineString([[(q["e"], q["n"]) for q in e["points"]] for e in edges])
    xyz = [[(q["e"], q["n"], q["h"]) for q in e["points"]] for e in edges]
    parking = {"elements": [el for el in osm["elements"] if el["type"] == "way" and any(k.startswith("parking") for k in el.get("tags", {}))]}
    pav, onc, bays = chunks.edge_life(parking, edges, names, {r["id"] for r in cfg["roads"] if not r.get("parking", True)})
    centres = [(LineString([q[:2] for q in p]), e["widthM"]) for p, e in zip(xyz, edges)]
    shared = {
        "area": area, "origin": {"e": cfg["origin"][0], "n": cfg["origin"][1]}, "attribution": ATTRIBUTION,
        "index": chunks.index(osm), "dtm": dtm, "dsm": dsm, "water": water, "pads": held, "walls": walls,
        "burn": [(p, e["widthM"], LineString(p).bounds) for p, e in zip(xyz, edges)],
        "loops": [r["line"] for r in roads if r.get("closed")], "overrides": cfg.get("style_overrides", []),
        "road_buf": chunks.corridor(centres), "edges": centres,
        "net": net, "decks": landcover.decks(osm, net), "side": side, "pavements": pav, "oncoming": onc, "bays": bays,
        "barriers": chunks.barriers([s for s in side if s[2] not in along], net, unary_union([g.buffer(w / 2 + chunks.CLEAR_M) for g, w in centres]),
                                    lambda xy: np.nan_to_num(elevation.sample(dtm, xy)), every=lines),
    }
    ids = chunks.tiles(corridor)
    shared["chunks"] = set(ids)
    shared["built"] = {cid: chunks.structures(cid, shared) for cid in ids}   # first: a chunk's trees keep off its neighbours' walls too
    if area == "london_p1" and any(e["id"] == "the-vale" for e in edges):
        from . import west_london
        west_london.infill(shared)
    shutil.rmtree(out / "chunks", ignore_errors=True)   # a rebuild never leaves an orphan chunk for the MSI to pack
    index, trees = [], []
    for k, cid in enumerate(ids):
        entry, world = chunks.write(out / "chunks", cid, shared)
        index.append(entry)
        trees += world["trees"]
        print(f"chunk {cid} ({k + 1}/{len(ids)}) {entry['bytes'] / 1e6:.1f} MB")
    # area poi.json (M5a schema) beside graph.json: the start line is the first route's start, as M1's; lakes inside the chunks
    by = {e["id"]: e for e in edges}
    ring = []
    for st in routes[0]["segments"]:
        q = [(p["e"], p["n"], p["h"]) for p in by[st["edge"]]["points"]][::st["dir"]]
        ring += q if not ring else q[1:]
    lakes = [w for w in shared["water"] if any(box(*chunks.bounds(cid)).contains(Polygon(w["polygon"]).centroid) for cid in ids)]
    chunks.dump(out / "poi.json", life._poi(life._Route(ring[:-1], True), 0.0, lakes, trees))
    for e in edges:
        del e["_road"]
    chunks.dump(out / "graph.json", {"nodes": nodes, "edges": edges})
    chunks.dump(out / "routes.json", routes)
    chunks.dump(out / "chunks" / "index.json", {"area": area, "crs": "EPSG:27700", "origin": shared["origin"],
                                                 "chunk_m": chunks.SIZE, "attribution": ATTRIBUTION, "chunks": index,
                                                 "far": chunks.far(out / "chunks", ids, osm)})
    stats = {"nodes": len(nodes), "edges": len(edges), "routes": {r["id"]: r["lengthM"] for r in routes},
             "chunks": len(index), "chunk_mb": round(sum(c["bytes"] for c in index) / 1e6, 1),
             "barriers": len(shared["barriers"]), "lidar_fetched": fetched, "lidar_s": round(t2 - t1),
             "build_s": round(time.monotonic() - t0)}
    print(json.dumps(stats))
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    w = build(args.area, args.out)
    if "roads" in w:
        print(f"wrote {args.out}: {len(w['roads'])} roads, {len(w['water'])} water bodies, {len(w['buildings'])} buildings, {len(w['trees'])} trees, {len(w['railings'])} railings, terrain {w['terrain']['cols']}x{w['terrain']['rows']}")
