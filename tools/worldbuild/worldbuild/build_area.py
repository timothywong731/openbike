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

from . import buildings, chunks, elevation, landcover, life, lidar, network, os_buildings, osm as osmmod, pads, rides as ridesmod, road_structures, scatter, street_trees, woodland
from .geo import road_points, wgs84_to_bng
from .roads import NON_ROAD, chain_loop, measured_widths, orient_clockwise, resample, smooth_loop, start_near

ROOT = Path(__file__).resolve().parents[1]
RIDE_MARGIN_M = 2000.0   # the rides' routing ways reach this far round their pins
DUPLICATE_M = 25.0   # a way named like a network road and lying wholly this close to it is that road's other carriageway
ATTRIBUTION = ["© OpenStreetMap contributors (ODbL)",
               "Contains Environment Agency information © Environment Agency and database right, licensed under the Open Government Licence v3.0"]
NETWORK_ATTRIBUTION = ATTRIBUTION + [os_buildings.ATTRIBUTION, street_trees.ATTRIBUTION, street_trees.ATTRIBUTION_CANOPY]   # the network's infill: OS buildings, borough trees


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


RIVER_M = 1500.0   # a water polygon wider than this (the Thames) is cut into its chunks' 500 m tiles, each at its own level


def _simple(poly):
    """poly cut into pieces without holes (the game fills a water polygon's outline): through each hole, north to south."""
    todo, out = [poly], []
    while todo:
        p = todo.pop()
        if not p.interiors:
            out.append(p)
            continue
        x = p.interiors[0].centroid.x
        minx, miny, maxx, maxy = p.bounds
        for half in (box(minx - 1, miny - 1, x, maxy + 1), box(x, miny - 1, maxx + 1, maxy + 1)):
            g = p.intersection(half)
            todo += [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1.0]
    return out


def _water(osm, dtm, bbox, tiles=None):
    """The water polygons in bbox, each at the 10th percentile of the DTM inside it (its hydro-flattened surface). A river (wider
    than RIVER_M) is cut into the chunk tiles it crosses (tiles: [(cx, cz)]), as its level falls along it."""
    out = []
    e0, n0, e1, n1 = bbox
    pieces = []
    for tags, geom, _ in osmmod.polygons(osm):
        if tags.get("natural") != "water":
            continue
        for poly in getattr(geom, "geoms", [geom]):
            minx, miny, maxx, maxy = poly.bounds
            if maxx < e0 or minx > e1 or maxy < n0 or miny > n1:
                continue
            if max(maxx - minx, maxy - miny) <= RIVER_M or tiles is None:
                pieces.append(poly)   # sampled with its islands out, drawn by its outline
                continue
            for cx, cz in tiles:
                g = poly.intersection(box(*chunks.bounds(f"{cx}_{cz}")))
                pieces += [q for part in getattr(g, "geoms", [g]) if part.geom_type == "Polygon" and part.area > 1.0
                           for q in _simple(part)]
    for poly in pieces:
        minx, miny, maxx, maxy = poly.bounds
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


def _level(dtm, bbox, roads, water, osm, sunken=False):
    """Levels the area's terrain pads (pads.py) into its DTM, clear of the ridden carriageways' burn reach (roads: [(centreline
    points, width_m)]) and the water, so the routes' heights and the lakes' levels never change, and never raising the ground
    against another building (osm's). sunken: a network area also drops osm's sunken squares to their floors (levels.py; the game
    walls them from levels.json, which only a network area has). Returns (the pads' regions and base blends, the buildings):
    chunks.bed never raises the ground in either (within elevation.OTHERS_M of a building)."""
    keep_out = unary_union([LineString([q[:2] for q in p]).buffer(w / 2 + 2.0) for p, w in roads] + [Polygon(x["polygon"]) for x in water])
    blds = [make_valid(g) for t, g, _ in osmmod.polygons(osm) if "building" in t]
    pl, others = pads.area_pads(bbox, lambda xy: elevation.sample(dtm, xy), blds, osm if sunken else None, [p for p, _ in roads])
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
    lc = landcover.rasterize(osm, terrain, water_under_bridges=False)   # the single-loop areas as they were built (test_legacy_build)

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


def plan_rides(area, cfg, raw=None):
    """Routes the area's [[rides]] (rides.py) on its configured regions' ways plus the Geofabrik extract's (`osm_<area>_routing.json`:
    every highway within RIDE_MARGIN_M of the pins), and writes the corridor tiles of a `tiles = true` region (500 m tiles within
    corridor_m of the new roads, and the ring round them, less those inside a bbox region) if it has none yet. -> rides.Plan, or None."""
    if not cfg.get("rides"):
        return None
    raw = raw or ROOT / "data" / "raw"
    pins = np.array([wgs84_to_bng(p[0], p[1]) for rc in cfg["rides"] for p in rc["pins"]])
    box_ = [float(v) for v in (*(pins.min(0) - RIDE_MARGIN_M), *(pins.max(0) + RIDE_MARGIN_M))]
    regions = cfg.get("osm_regions") or []
    elements = {}
    for region in [r for r in regions if not r.get("tiles")]:
        for el in osmmod.fetch(region["bbox"], raw / f"osm_{area}{region['suffix']}.json", None, osmmod.pbf_path(area))["elements"]:
            elements.setdefault((el["type"], el["id"]), el)
    for el in osmmod.fetch(box_, raw / f"osm_{area}_routing.json", ['way["highway"]'], osmmod.pbf_path(area))["elements"]:
        elements.setdefault((el["type"], el["id"]), el)
    osm = measured_widths({"elements": list(elements.values())}, cfg.get("widths", []))
    every = list(osmmod.lines(osm))
    roads = network.centrelines([l for l in every if l[0]["highway"] not in NON_ROAD], cfg["roads"])
    plan = ridesmod.plan(cfg["rides"], every, roads)
    plan.base = {r["id"]: r["line"] for r in roads}
    for region in [r for r in regions if r.get("tiles")]:
        path = osmmod.tiles_path(area, region, raw)
        corridor = unary_union([LineString(r["line"]) for r in plan.roads]).buffer(cfg["network"]["corridor_m"])
        need = {tuple(map(int, t.split("_"))) for t in chunks.tiles(corridor)}
        ring = {(x + dx, z + dz) for x, z in need for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
        inside = lambda t: any(b[0] <= t[0] * chunks.SIZE and (t[0] + 1) * chunks.SIZE <= b[2] and b[1] <= t[1] * chunks.SIZE
                               and (t[1] + 1) * chunks.SIZE <= b[3] for b in (r["bbox"] for r in regions if r.get("bbox")))
        tiles = sorted(t for t in ring if not inside(t))
        if path.exists():
            have = {tuple(t) for t in json.loads(path.read_text(encoding="utf-8"))}
            if not set(tiles) <= have:
                raise RuntimeError(f"the rides now reach tiles {sorted(set(tiles) - have)[:5]}... outside {path.name}: delete it and "
                                   f"osm_{area}{region['suffix']}*.json to extract the region afresh")
        else:
            path.write_text(json.dumps([list(t) for t in tiles]), encoding="utf-8")
            print(f"rides: {len(tiles)} corridor tiles -> {path.name}")
    return plan


def network_roads(area, cfg):
    """The area's OSM, its highway lines, its roads (configured centrelines, then the rides' routed roads) and the rides' plan."""
    plan = plan_rides(area, cfg)   # first: it writes the corridor tiles a `tiles = true` region's layers are read for
    osm = _osm(area, tuple(cfg["bbox_bng"]), cfg.get("widths", []))
    lines = [(t, p, i) for t, p, i in osmmod.lines(osm) if t["highway"] not in NON_ROAD]
    roads = network.centrelines(lines, cfg["roads"])
    if plan:
        moved = [r["id"] for r in roads if r["line"] != plan.base[r["id"]]]
        if moved:
            raise RuntimeError(f"the rides were routed on other centrelines of {moved}: the OSM caches disagree")
        roads += [dict(r) for r in plan.roads if r["id"] not in cfg["network"].get("unrideable", [])]
    for link in network.centrelines(lines, cfg.get("links", [])):
        roads.append({**link, "routed": True, "parking": False})
    if area == "london_p1":
        from . import london_junctions
        london_junctions.connect(roads, plan.uturns)
    return osm, lines, roads, plan


def network_greenery(area, bbox, osm):
    """The area's greenery layer (osm.GREENERY_QUERY's polygons) plus its tree rows' trees (woodland.row_nodes, off osm's trees: OSM's
    and the boroughs'): what the network's chunks index beside osm. vegetation.py takes the same."""
    layer = osmmod.fetch_area(area, bbox, ROOT / "data" / "raw", "_greenery", osmmod.GREENERY_QUERY)
    mapped = [el for el in osm["elements"] if el["type"] == "node" and el.get("tags", {}).get("natural") == "tree"]
    xy = np.column_stack(wgs84_to_bng(np.array([el["lat"] for el in mapped]), np.array([el["lon"] for el in mapped]))) if mapped else []
    rows = woodland.row_nodes(layer, xy)
    print(f"tree rows: {len(rows)} trees along OSM's tree rows where no tree is mapped")
    return {"elements": woodland.polygons_only(layer)["elements"] + rows}


def _build_network(area, cfg, out):
    """graph.json, routes.json and chunks/<cx>_<cz>/ for the roads in cfg; LiDAR only along the road corridors."""
    t0 = time.monotonic()
    bbox = tuple(cfg["bbox_bng"])
    osm, lines, roads, plan = network_roads(area, cfg)
    corridor = unary_union([LineString(r["line"]) for r in roads]).buffer(cfg["network"]["corridor_m"])
    t1 = time.monotonic()
    fetched = {kind: lidar.ensure(corridor.bounds, (ROOT / cfg["lidar"][kind]).parent, kind, geom=corridor) for kind in ("dtm", "dsm")}
    t2 = time.monotonic()
    print(f"lidar: fetched {fetched} corridor tiles in {t2 - t1:.0f} s")
    dtm = _tiles(str(ROOT / cfg["lidar"]["dtm"]), bbox)
    dsm = _tiles(str(ROOT / cfg["lidar"]["dsm"]), bbox)
    turns = plan.uturns if plan else []
    dtm_at, dsm_at = (lambda xy: elevation.sample(dtm, xy)), (lambda xy: elevation.sample(dsm, xy))
    if plan:
        own = ridesmod.heights(plan, dtm_at, dsm_at)
        roads = [{**r, "heights": own[r["id"]]} if r["id"] in own else r for r in roads]

    def heights(pts, closed, fill_m):   # the configured roads: the smoothed DTM, its LiDAR decks raised (road_structures.refine)
        h = elevation.profile(dtm, pts, closed, fill_m=fill_m)
        return road_structures.refine(h, dtm_at(pts), road_structures.across(dsm_at, pts), road_structures.fitted(pts))[0]
    nodes, edges = network.graph(roads, heights, stops=turns)
    network.mark_uturns(nodes, cfg["network"].get("uturn", []) + turns)
    routes = [dict(r) for r in cfg["routes"]]
    network.connect(cfg["network"], nodes, edges, routes)
    ids = chunks.tiles(corridor)
    water = _water(osm, dtm, bbox, [tuple(map(int, cid.split("_"))) for cid in ids])
    held, walls = _level(dtm, bbox, [([(q["e"], q["n"]) for q in e["points"]], e["widthM"]) for e in edges], water, osm,
                         sunken=True)

    names = {r["id"]: set(r["osm_names"]) for r in roads}
    along = network.alongside(lines, roads)
    authored = cfg["network"].get("authored_carriageways", [])
    side = network.side_streets([s for s in lines if s[2] not in authored], roads, DUPLICATE_M, along)
    # Farringdon Street and its cycle tracks stay at the valley floor, including at the deck crossing.
    side = [(dict(t, layer="-1") if i in {461488082, 488516180, 488516181} else t, p, i) for t, p, i in side]
    net = MultiLineString([[(q["e"], q["n"]) for q in e["points"]] for e in edges])
    with_borough = {"elements": osm["elements"] + street_trees.nodes(osm, net)}   # + borough trees where OSM has none
    greenery = network_greenery(area, bbox, with_borough)
    xyz = [[(q["e"], q["n"], q["h"]) for q in e["points"]] for e in edges]
    parking = {"elements": [el for el in osm["elements"] if el["type"] == "way" and any(k.startswith("parking") for k in el.get("tags", {}))]}
    pav, onc, bays = chunks.edge_life(parking, edges, names, {r["id"] for r in roads if not r.get("parking", True)},
                                      {r["id"] for r in roads if r.get("parking") == "tagged"})
    centres = [(LineString([q[:2] for q in p]), e["widthM"]) for p, e in zip(xyz, edges)]
    routed_ids = {r["id"] for r in roads if r.get("routed")}
    shared = {
        "area": area, "origin": {"e": cfg["origin"][0], "n": cfg["origin"][1]}, "attribution": NETWORK_ATTRIBUTION,
        "index": chunks.index({"elements": with_borough["elements"] + greenery["elements"]}),   # + the greens MAIN_QUERY leaves out and the rows' trees
        "dtm": dtm, "dsm": dsm, "water": water, "pads": held, "walls": walls,
        "burn": [(p, e["widthM"], LineString(p).bounds) for p, e in zip(xyz, edges)],
        # The south arc overlaps the lower Whitehall approach just before the junction.
        "lower_roads": [(p, e["widthM"], LineString(p).bounds) for p, e in zip(xyz, edges) if e["id"] in ("blackfriars-underpass", "whitehall")
                        or e["roadName"] in {"Upper Thames Street", "Lower Thames Street"}],
        "loops": [r["line"] for r in roads if r.get("closed")], "overrides": cfg.get("style_overrides", []),
        "road_buf": chunks.corridor(centres), "edges": centres,
        # arches only on the configured roads: a ride's road clips corner buildings (no arch: not drawn, as any in the corridor), and the
        # passages it takes (Air Street under the Quadrant, Tower Bridge's towers) are left to their landmarks
        "arch_edges": [c for c, e in zip(centres, edges) if e["_road"] not in routed_ids],
        # Through buildings above the Thames cycleway, keep their upper floors and cut the actual winding passage below.
        "passages": [c for c, e in zip(centres, edges) if e["roadName"] in {"Castle Baynard Street", "Upper Thames Street"}],
        "net": net, "decks": road_structures.keep_out(landcover.decks(osm, net), edges, dtm_at), "side": side, "pavements": pav, "oncoming": onc, "bays": bays,
        "barriers": chunks.barriers([s for s in side if s[2] not in along], net, unary_union([g.buffer(w / 2 + chunks.CLEAR_M) for g, w in centres]),
                                    lambda xy: np.nan_to_num(elevation.sample(dtm, xy)), every=lines),
    }
    shared["chunks"] = set(ids)
    shared["built"] = {cid: chunks.structures(cid, shared) for cid in ids}   # first: a chunk's trees keep off its neighbours' walls too
    if area == "london_p1" and any(e["id"] == "the-vale" for e in edges):
        from . import west_london
        west_london.infill(shared)
    print(f"os infill: {os_buildings.infill(shared)} OS OpenMap Local buildings where OSM has none")   # after the roof runs: they keep their look
    mapped = [el for el, _ in shared["index"] if el["type"] == "node" and el.get("tags", {}).get("natural") == "tree"]
    mapped = np.column_stack(wgs84_to_bng(np.array([el["lat"] for el in mapped]), np.array([el["lon"] for el in mapped]))) if mapped else []
    kinds = {}
    canopy = street_trees.canopy_nodes(shared, (ROOT / cfg["lidar"]["dsm"]).parent.parent, mapped, kinds)   # off the new walls
    shared["index"] += chunks.index({"elements": canopy}) if canopy else []
    print(f"garden and green trees: {len(canopy)} LiDAR crowns where no tree is mapped: {json.dumps(kinds, sort_keys=True)}")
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
                                                 "chunk_m": chunks.SIZE, "attribution": NETWORK_ATTRIBUTION, "chunks": index,
                                                 "far": chunks.far(out / "chunks", ids, {"elements": osm["elements"] + greenery["elements"]})})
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
