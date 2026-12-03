"""500 m world chunks for [network] areas, on the LiDAR tile grid (chunk "<cx>_<cz>" = BNG e // 500, n // 500). Each chunk
directory holds M1's per-area layers (world.json with side streets, water, buildings, trees, railings, plus the arches the
network rides through; terrain.r32; landcover.u8), barriers.json, and its share of M5a's footpaths.json and lanes.json."""
import json
import math
from pathlib import Path

import numpy as np
from shapely import prepare
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from . import buildings, elevation, landcover, life, lidar, osm as osmmod, scatter
from .geo import road_points, wgs84_to_bng
from .roads import highway_width, resample

SIZE = lidar.TILE_M
BARRIER_IN_M = 12.0   # set back along the side street from the junction, as M1's game placed them...
BARRIER_MAX_M = 40.0  # ...or further in, 2 m at a time, until it stands clear; a side street alongside never does
CLEAR_M = 1.0         # a barrier keeps this far off every network carriageway (edge half width + this)
JOIN_M = 10.0         # a side street ending this close to the network meets it
CORRIDOR_M = 3.5      # no building is extruded within an edge's half width, nor this close to a narrow track's centreline


def bounds(cid):
    cx, cz = map(int, cid.split("_"))
    return (cx * SIZE, cz * SIZE, (cx + 1) * SIZE, (cz + 1) * SIZE)


def tiles(geom):
    """Ids of the chunks meeting geom (the road corridor): the same tiles lidar.ensure fetches for it."""
    return [f"{e // SIZE}_{n // SIZE}" for e, n in lidar.tiles(geom.bounds, geom)]


def runs(pts, bbox):
    """Pieces of a polyline inside the half-open bbox [e0, e1) x [n0, n1), each with one more point either side so the
    pieces of neighbouring chunks meet."""
    e0, n0, e1, n1 = bbox
    inside = [e0 <= p[0] < e1 and n0 <= p[1] < n1 for p in pts]
    out, i = [], 0
    while i < len(pts):
        if not inside[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(pts) and inside[j + 1]:
            j += 1
        out.append(list(pts[max(0, i - 1):j + 2]))
        i = j + 1
    return [r for r in out if len(r) >= 2]


def corridor(edges):
    """The no-build zone along the network: each edge ([(centreline LineString, width_m)]) buffered by its half width, at
    least CORRIDOR_M. A building meeting it is never extruded (the ones an edge runs through become arches)."""
    return unary_union([g.buffer(max(w / 2, CORRIDOR_M)) for g, w in edges])


def _grade_separated(t):
    return t.get("tunnel", "no") != "no" or t.get("bridge", "no") != "no" or t.get("layer", "0") != "0"


def _across(q, heading, width):
    """A barrier: the segment of `width` across a side street at point q whose bearing is `heading`."""
    dx, dy = math.cos(heading) * width / 2, -math.sin(heading) * width / 2
    return LineString([(q.x - dx, q.y - dy), (q.x + dx, q.y + dy)])


def barriers(lines, net, clear, z):
    """Where a side street (lines: (tags, [(e, n)], id)) meets the network (shapely lines), a barrier 12 m in along it, or
    further in until the whole barrier stands outside `clear` (the carriageways plus a margin). Side streets on a bridge,
    in a tunnel or on another layer never meet the network.
    -> [{e, n, z, heading_rad, width_m, road, gate}]; heading is the bearing along the side street away from the junction
    (as TrackSample.HeadingRad), so the barrier lies across it."""
    near = net.buffer(JOIN_M)
    prepare(near)
    prepare(clear)
    found = []
    for t, p, i in lines:
        g = LineString(p)
        if len(p) < 2 or _grade_separated(t) or not near.intersects(g):
            continue
        x = g.intersection(net)
        at = [q.coords[0] for q in getattr(x, "geoms", [x]) if q.geom_type == "Point"]
        for end in (p[0], p[-1]):
            if net.distance(Point(end)) <= JOIN_M and all(math.dist(end, a) > JOIN_M for a in at):
                at.append(end)
        for a in at:
            s = g.project(Point(a))
            for sign in (-1, 1):
                for step in np.arange(BARRIER_IN_M, BARRIER_MAX_M + 1e-9, 2.0):
                    d = s + sign * step
                    if not 0 <= d <= g.length:
                        break
                    q = g.interpolate(d)
                    u, v = g.interpolate(max(0.0, d - 0.5)), g.interpolate(min(g.length, d + 0.5))
                    heading = math.atan2(sign * (v.x - u.x), sign * (v.y - u.y))
                    if not clear.intersects(_across(q, heading, highway_width(t))):
                        found.append((q.x, q.y, heading, t))
                        break
    zs = z(np.array([(e, n) for e, n, _, _ in found]).reshape(-1, 2))
    return [{"e": round(e, 2), "n": round(n, 2), "z": round(float(h), 3), "heading_rad": round(hd, 6), "width_m": highway_width(t),
             "road": t.get("name", ""), "gate": t.get("name", "").endswith(" Gate")} for (e, n, hd, t), h in zip(found, zs)]


def side_streets(lines, skip, extent, dtm):
    """Visible, non-rideable roads clipped to extent (Overpass returns whole ways; the DTM only covers the area), every 4 m."""
    out = []
    for t, p, i in lines:
        if skip(t, i) or len(p) < 2:
            continue
        clipped = LineString(p).intersection(extent)
        for k, piece in enumerate(getattr(clipped, "geoms", [clipped])):
            if piece.geom_type != "LineString" or piece.length < 4:
                continue
            pts = resample(list(piece.coords), 4.0, closed=False)
            out.append({"id": f"osm-{i}" + (f"-{k}" if k else ""), "name": t.get("name", ""), "rideable": False,
                        "closed": False, "width_m": highway_width(t),
                        "points": road_points(pts, elevation.profile(dtm, pts, False, 15.0, 4.0))})
    return out


def edge_life(osm, edges, names, no_parking=()):
    """M5a's route life per edge, with the edge's From->To as the ride direction: pavements both sides and, unless the edge
    is car-free (cars false), the oncoming lane (-2.5 m; points run To->From, the cars' way) and left-kerb parking bays
    (OSM-tagged on the edge's road, else fallback; none on roads in no_parking). A self-loop edge is a closed route. Every
    offset piece is kept. names: road id -> its OSM names. -> (pavements [(edge, side, pts)], oncoming [(edge, pts)], bays [(edge, bay)])."""
    pav, onc, bays = [], [], []
    for e in edges:
        pts = [(p["e"], p["n"], p["h"]) for p in e["points"]]
        closed = e["from"] == e["to"]
        route = life._Route(pts[:-1] if closed else pts, closed)
        for side, d in (("left", life.PAVEMENT_M), ("right", -life.PAVEMENT_M)):
            pav += [(e["id"], side, life._pts(xy, route.z(xy))) for xy in route.offset(d)]
        if not e["cars"]:
            continue
        onc += [(e["id"], life._pts(xy[::-1], route.z(xy[::-1]))) for xy in route.offset(life.ONCOMING_M)]
        if e["_road"] not in no_parking:
            bays += [(e["id"], b) for b in life._tagged_bays(osm, route, names[e["_road"]]) or life._fallback_bays(route)]
    return pav, onc, bays


def index(osm):
    """[(element, (e0, n0, e1, n1))]: each OSM element with its BNG bounds, for picking a chunk's share."""
    els, la, lo = [], [], []
    for el in osm["elements"]:
        b = el.get("bounds") or ({"minlat": el["lat"], "maxlat": el["lat"], "minlon": el["lon"], "maxlon": el["lon"]} if "lat" in el else None)
        if b:
            els.append(el)
            la.append([b["minlat"], b["minlat"], b["maxlat"], b["maxlat"]])
            lo.append([b["minlon"], b["maxlon"], b["minlon"], b["maxlon"]])
    e, n = wgs84_to_bng(np.array(la), np.array(lo))
    return list(zip(els, zip(e.min(1), n.min(1), e.max(1), n.max(1))))


def dump(path, data):
    path.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf-8")


def write(out, cid, c):
    """Writes chunk cid into out/cid. c: the area's shared data (built once in build_area._build_network).
    -> (its chunks/index.json entry, its world.json data)."""
    bb = bounds(cid)
    clip = box(*bb)
    meets = lambda b, m=0.0: b[0] <= bb[2] + m and b[2] >= bb[0] - m and b[1] <= bb[3] + m and b[3] >= bb[1] - m
    sub = {"elements": [el for el, b in c["index"] if meets(b)]}
    mine = {"elements": [el for el, b in c["index"] if bb[0] <= (b[0] + b[2]) / 2 < bb[2] and bb[1] <= (b[1] + b[3]) / 2 < bb[3]
                         and "building" in el.get("tags", {})]
            + [el for el in sub["elements"] if el.get("tags", {}).get("tourism") == "zoo"]}   # buildings by centre; the zoo keeps its style
    dtm, dsm = c["dtm"], c["dsm"]

    terrain = elevation.grid_info(bb, 2.0)
    g = elevation.grid(dtm, bb, 2.0)
    for pts, width, b in c["burn"]:
        if meets(b, width):
            elevation.burn_road(g, terrain, pts, width / 2)
    landcover.lower_under_water(g, terrain, [(Polygon(w["polygon"]), w["h"]) for w in c["water"]])
    lc = landcover.rasterize(sub, terrain)
    for loop in c["loops"]:
        landcover.park_side_to_grass(lc, terrain, loop)

    water = []
    for w in c["water"]:
        piece = Polygon(w["polygon"]).buffer(0).intersection(clip)
        water += [{"polygon": [[round(x, 2), round(y, 2)] for x, y in q.exterior.coords[:-1]], "h": w["h"]}
                  for q in getattr(piece, "geoms", [piece]) if q.geom_type == "Polygon" and q.area > 1]
    ids = {el["id"] for el in sub["elements"] if el["type"] == "way"}
    parks = [p for t, p, _ in osmmod.polygons(sub) if t.get("leisure") in ("park", "garden") or t.get("landuse") == "grass"]
    world = {"area": c["area"], "crs": "EPSG:27700", "origin": c["origin"],
             "roads": side_streets([s for s in c["side"] if s[2] in ids], lambda t, i: False, clip, dtm),
             "routes": [], "terrain": terrain, "landcover": {"file": "landcover.u8", "classes": landcover.CLASSES},
             "water": water,
             "buildings": buildings.extract(mine, dtm, dsm, c["overrides"], None, c["road_buf"], c["loops"][0] if c["loops"] else None, near=c["net"]),
             "arches": buildings.arches(mine, c["edges"], dtm, dsm),
             "trees": scatter.trees(sub, c["net"], parks, dtm, dsm, bbox=bb),
             "railings": scatter.railings(sub, c["net"], dtm=dtm, bbox=bb),
             "attribution": c["attribution"]}

    fp = life.osm_paths(sub, dtm, bb) + [
        {"id": f"pavement-{side}-{edge}", "kind": "pavement", "closed": False, "points": r}
        for edge, side, pts in c["pavements"] for r in runs(pts, bb)]
    for k, f in enumerate(fp):   # unique across chunks, ways cut into pieces, and edge ids
        f["id"] = f"{cid}/{k}/{f['id']}"
    lanes = {"oncoming": None,   # M5a's single route lane; a network has one per edge (edge_oncoming)
             "bays": [{**b, "points": r, "edge": edge} for edge, b in c["bays"] for r in runs(b["points"], bb)],
             "ambient_roads": life.ambient_roads(sub, dtm, bb),
             "edge_oncoming": [{"edge": edge, "offset_m": life.ONCOMING_M, "points": r} for edge, pts in c["oncoming"] for r in runs(pts, bb)]}

    d = Path(out) / cid
    d.mkdir(parents=True, exist_ok=True)
    (d / terrain["file"]).write_bytes(g.astype("<f4").tobytes())
    (d / "landcover.u8").write_bytes(lc.tobytes())
    dump(d / "world.json", world)
    dump(d / "footpaths.json", {"paths": fp})
    dump(d / "lanes.json", lanes)
    dump(d / "barriers.json", {"barriers": [b for b in c["barriers"] if bb[0] <= b["e"] < bb[2] and bb[1] <= b["n"] < bb[3]]})
    return {"id": cid, "e0": bb[0], "n0": bb[1], "e1": bb[2], "n1": bb[3], "bytes": sum(f.stat().st_size for f in d.iterdir())}, world
