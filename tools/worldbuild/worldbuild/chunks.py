"""500 m world chunks for [network] areas, on the LiDAR tile grid (chunk "<cx>_<cz>" = BNG e // 500, n // 500). Each chunk
directory holds M1's per-area layers (world.json with side streets, water, buildings, trees, railings, plus the arches the
network rides through; terrain.r32; landcover.u8), barriers.json, and its share of M5a's footpaths.json and lanes.json."""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from shapely import prepare
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from . import buildings, elevation, landcover, life, lidar, osm as osmmod, scatter, woodland
from .geo import road_points, wgs84_to_bng
from .roads import highway_width, resample, underground

SIZE = lidar.TILE_M
BARRIER_IN_M = 12.0   # set back along the side street from the junction, as M1's game placed them...
BARRIER_MAX_M = 40.0  # ...or further in, 2 m at a time, until it stands clear; a side street alongside never does
CLEAR_M = 1.0         # a barrier keeps this far off every network carriageway (edge half width + this)
JOIN_M = 10.0         # a side street ending this close to the network meets it
MEET_M = 20.0         # a side street eases to the height of the network road it meets over this far along it
RAISE_M = 0.3         # the bed raises the ground only this far past a side street's kerb; out to the burn's 2 m reach it only lowers
MIN_PIECE_M = 0.5     # a side street's piece in a chunk shorter than this is a sliver, not drawn (a longer one runs on to its junction)
CORRIDOR_M = 3.5      # no building is extruded within an edge's half width, nor this close to a narrow track's centreline
PAVEMENT_OUT_M = 2.0  # a network pavement runs this far beyond its edge's kerb (M1's 5.5 m on a 7 m road), clear of walkers' road margin
FAR_M = 50.0          # the far ground's vertex spacing (a multiple of the chunks' 2 m cells)...
FAR_REACH_M = 2000.0  # ...out this far past the chunks (the fog is total at 1.6 km)
FAR_BELOW_M = 1.5     # under the lowest chunk ground near each vertex (the game's far terrain LOD is 0.5 m down): never above it
FAR_DROP_M = 0.5      # past the chunks the ground carries on this much lower (once, not per step: far landmarks stay on it)
LANE_REACH_M = 20.0   # a ridden road this near a chunk can meet its trees' crowns (scatter.lane_clear: the widest reaches 18.4 m)
TREE_SEAM_M = 25.0    # a chunk steps the OSM trees this far round it too, and keeps those that step into it (scatter.trees)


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


def barriers(lines, net, clear, z, every=None):
    """Where a side street (lines: (tags, [(e, n)], id)) meets the network (shapely lines), a barrier 12 m in along it, or
    further in until the whole barrier stands outside `clear` (the carriageways plus a margin). Side streets on a bridge,
    in a tunnel or on another layer never meet the network, nor does a highway area's outline (ground, not a street: side_streets). Nor does one lying wholly within JOIN_M of it (a split that rejoins
    the track beside it, never leading away), and a short dead end (its far end, more than JOIN_M off, on no other carriageway
    of `every`, default lines; the way BARRIER_MAX_M + JOIN_M long at most) is closed by its own gate or fence: no row either.
    -> [{e, n, z, heading_rad, width_m, road, gate}]; heading is the bearing along the side street away from the junction
    (as TrackSample.HeadingRad), so the barrier lies across it."""
    near = net.buffer(JOIN_M)
    prepare(near)
    prepare(clear)
    key = lambda q: (round(q[0], 1), round(q[1], 1))
    verts = Counter(key(q) for _, p, _ in (lines if every is None else every) for q in p)
    found = []
    for t, p, i in lines:
        g = LineString(p)
        if len(p) < 2 or _grade_separated(t) or t.get("area") == "yes" or not near.intersects(g) or near.contains(g):
            continue
        far = max((p[0], p[-1]), key=lambda q: net.distance(Point(q)))
        if g.length <= BARRIER_MAX_M + JOIN_M and verts[key(far)] <= 1 and net.distance(Point(far)) > JOIN_M:
            continue   # ponytail: the whole way counts, so a short way crossing the track to a dead end loses both rows (none in OSM here)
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


def _below(pts, h, under, half=0.0):
    """h, but where the ribbon (drawn flat across, half wide) reaches into a network carriageway (under: [([(e, n, h)], width_m)])
    never above that road's height under its centreline or either edge."""
    p = np.asarray(pts, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    across = np.column_stack([-t[:, 1], t[:, 0]]) * half
    h = np.asarray(h, float).copy()
    for road, width in under:
        r = np.asarray(road, float)
        line = LineString(r[:, :2])
        s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(r[:, :2], axis=0).T))])
        for k in (-1, 0, 1):
            q = shapely.points(p + k * across)
            inside = shapely.distance(line, q) < width / 2
            if inside.any():
                h[inside] = np.minimum(h[inside], np.interp(shapely.line_locate_point(line, q[inside]), s, r[:, 2]))
    return h


def side_streets(lines, skip, extent, dtm, under=(), cts=None):
    """Visible, non-rideable roads clipped to extent (Overpass returns whole ways; the DTM only covers the area), every 4 m; never an
    underground one (roads.underground: the Piccadilly Underpass under Hyde Park Corner's island). Inside a network carriageway
    (under: [([(e, n, h)], width_m)]) a side street never stands above the road, so the ridden ribbon stays on top (the DTM put
    Spring Gardens' mouth 10 cm over The Mall's smoothed height: a raised slab on the route).
    Each eases to the network's height near where a street meets it (_meet; cts: contacts', from these lines if not given)."""
    cts = contacts(lines, skip, under) if cts is None else cts
    out = []
    for t, p, i in lines:
        if skip(t, i) or len(p) < 2 or t.get("area") == "yes" or underground(t):   # a highway area is ground (landcover), not a street
            continue
        clipped = LineString(p).intersection(extent)
        for k, piece in enumerate(getattr(clipped, "geoms", [clipped])):
            if piece.geom_type != "LineString" or piece.length < MIN_PIECE_M:
                continue
            pts = resample(list(piece.coords), 4.0, closed=False)
            h = elevation.profile(dtm, pts, False, 15.0, 4.0)
            if not _grade_separated(t):
                h = _meet(pts, h, cts)
            out.append({"id": f"osm-{i}" + (f"-{k}" if k else ""), "name": t.get("name", ""), "rideable": False,
                        "closed": False, "width_m": highway_width(t),
                        "points": road_points(pts, _below(pts, h, under, highway_width(t) / 2))})
    return out


def contacts(lines, skip, under):
    """(n, 3) [e, n, h]: where the side streets in lines (whole ways, every 2 m; none on a bridge, in a tunnel or on another layer)
    come within a network carriageway's burn reach plus their own half width (under: [([(e, n, h)], width_m)]; there the
    terrain is the road's), at the road's height there."""
    roads = []
    for road, width in under:
        r = np.asarray(road, float)
        roads.append((r, LineString(r[:, :2]), width, np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(r[:, :2], axis=0).T))])))
    out = []
    for t, p, i in lines:
        if skip(t, i) or len(p) < 2 or t.get("area") == "yes" or _grade_separated(t):
            continue
        reach = highway_width(t) / 2 + 2.0
        line, q = LineString(p), None
        for r, rl, width, s in roads:
            if line.distance(rl) > width / 2 + reach:
                continue
            q = shapely.points(resample(list(line.coords), 2.0, closed=False)) if q is None else q
            near = shapely.distance(rl, q) <= width / 2 + reach
            hc = np.interp(shapely.line_locate_point(rl, q[near]), s, r[:, 2])
            out += [(x, y, z) for (x, y), z in zip(shapely.get_coordinates(q[near]), hc)]
    return np.asarray(out, float).reshape(-1, 3)


def _meet(pts, h, cts):
    """h eased to the height of the nearest contact (contacts: where a street meets a network carriageway) by smoothstep over MEET_M
    from it, so a street joins the road it meets at its height (West Carriage Drive's profile bridges the Serpentine Bridge's pit
    1.5 m over the dip by Serpentine Road, whose streets stood below it with a grass bank between). By distance from the contact,
    not along the way, so a way that carries on from the one that meets the road (a 12 m stub of Serpentine Road) agrees with it
    where they join."""
    p = np.asarray(pts, float)[:, :2]
    c = cts[(cts[:, 0] > p[:, 0].min() - MEET_M) & (cts[:, 0] < p[:, 0].max() + MEET_M)
            & (cts[:, 1] > p[:, 1].min() - MEET_M) & (cts[:, 1] < p[:, 1].max() + MEET_M)]
    if not len(c):
        return h
    d = np.hypot(p[:, None, 0] - c[None, :, 0], p[:, None, 1] - c[None, :, 1])
    k = d.argmin(axis=1)
    u = np.clip(d[np.arange(len(p)), k] / MEET_M, 0, 1)
    return h + (c[k, 2] - h) * (1 - u * u * (3 - 2 * u))


def bed(grid, info, drawn, lines, keep, hold=None, walls=None):
    """Sets the terrain under the drawn side streets (world.json roads), to RAISE_M past their kerbs, to their ribbons' height, and
    lowers it to that out to their reach (elevation.burn_road's half width + 2 m): their profile is smoothed over 15 m and eased to
    the network where they meet it (_meet), so the ground stood through them on a crest and left them on a skirt where they climb a
    fill bank. Past the kerb it is never raised: ground falling away beside a street (the foot of Trafalgar Square's west wall
    below its 9 m street, 0.18) stood raised to the ribbon as a ridge up it. Where two reach a cell the lowest wins: no ribbon has
    ground through it, and the chunks sharing a node agree whatever the order. Not under one on a bridge, in a tunnel or on another
    layer, nor in keep (the network's burn reach: its ground is the road's). In hold (the terrain pads: their ground is the survey's)
    and within elevation.OTHERS_M of walls (the buildings: a base is the lowest ground under it, so ground raised against a wall
    stands as a bank up it) only lowered. Before lower_under_water, which wins. lines: the OSM (tags, pts, id) they come from."""
    sep = {i for t, _, i in lines if _grade_separated(t)}
    bed_h = np.full(grid.shape, np.inf)
    under = np.full(grid.shape, np.inf)   # finite under a ribbon, to RAISE_M past its kerb
    for r in drawn:
        if int(r["id"].split("-")[1]) not in sep:
            pts = [q[:3] for q in r["points"]]
            elevation.burn_road(bed_h, info, pts, r["width_m"] / 2, keep=keep, lower=True)
            elevation.burn_road(under, info, pts, r["width_m"] / 2, keep=keep, lower=True, out_m=RAISE_M)
    only_lower = ~np.isfinite(under)
    held = [] if hold is None else [hold]
    if walls is not None:
        m, x0, y0 = elevation.OTHERS_M, info["e0"], info["n0"]
        x1, y1 = x0 + (grid.shape[1] - 1) * info["cell_m"], y0 + (grid.shape[0] - 1) * info["cell_m"]
        held.append(shapely.clip_by_rect(walls, x0 - m, y0 - m, x1 + m, y1 + m).buffer(m + 0.05))   # + the footprints' 1 cm rounding and the buffer's arcs
    if held:
        ee, nn = np.meshgrid(info["e0"] + np.arange(grid.shape[1]) * info["cell_m"], info["n0"] + np.arange(grid.shape[0]) * info["cell_m"])
        only_lower |= shapely.contains_xy(unary_union(held), ee, nn)
    bed_h = np.where(only_lower, np.minimum(grid, bed_h), bed_h)
    np.copyto(grid, bed_h, where=np.isfinite(bed_h))


def drawn_streets(cid, c):
    """The side streets chunk cid draws, cached in c (build_area's shared data): a chunk's terrain beds its neighbours'
    too, so the nodes two chunks share agree."""
    cache = c.setdefault("drawn", {})
    if cid not in cache:
        bb = bounds(cid)
        meets = lambda b, m=0.0: b[0] <= bb[2] + m and b[2] >= bb[0] - m and b[1] <= bb[3] + m and b[3] >= bb[1] - m
        ids = {el["id"] for el, b in c["index"] if meets(b) and el["type"] == "way"}
        near = {el["id"] for el, b in c["index"] if meets(b, MEET_M) and el["type"] == "way"}   # their contacts reach in
        under = [(pts, width) for pts, width, b in c["burn"] if meets(b, 2 * width + MEET_M)]
        cache[cid] = side_streets([s for s in c["side"] if s[2] in ids], lambda t, i: False, box(*bb), c["dtm"], under,
                                  contacts([s for s in c["side"] if s[2] in near], lambda t, i: False, under))
    return cache[cid]


def neighbours(cid, built):
    """cid and the built chunks round it."""
    cx, cz = map(int, cid.split("_"))
    return [n for n in (f"{cx + dx}_{cz + dz}" for dz in (-1, 0, 1) for dx in (-1, 0, 1)) if n == cid or n in built]


def edge_life(osm, edges, names, no_parking=(), tagged_only=()):
    """M5a's route life per edge, with the edge's From->To as the ride direction: pavements both sides (PAVEMENT_OUT_M beyond the
    edge's kerb, so a wide road's are not inside it) and, unless the edge
    is car-free (cars false), the oncoming lane (-2.5 m; points run To->From, the cars' way) and left-kerb parking bays
    (OSM-tagged on the edge's road, else fallback; none on roads in no_parking, no fallback on roads in tagged_only: a ride's
    routed road, a main road whose kerb is a bus lane as often as a parking bay). A self-loop edge is a closed route. Every
    offset piece is kept. names: road id -> its OSM names. -> (pavements [(edge, side, pts)], oncoming [(edge, pts)], bays [(edge, bay)])."""
    pav, onc, bays = [], [], []
    for e in edges:
        pts = [(p["e"], p["n"], p["h"]) for p in e["points"]]
        closed = e["from"] == e["to"]
        route = life._Route(pts[:-1] if closed else pts, closed)
        off = e["widthM"] / 2 + PAVEMENT_OUT_M
        short = min(life.MIN_PATH_M, route.line.length / 2)   # a ride's junction can leave a 14 m edge: it keeps its pavements and lane
        for side, d in (("left", off), ("right", -off)):
            pav += [(e["id"], side, life._pts(xy, route.z(xy))) for xy in route.offset(d, short)]
        if not e["cars"]:
            continue
        onc += [(e["id"], life._pts(xy[::-1], route.z(xy[::-1]))) for xy in route.offset(life.ONCOMING_M, short)]
        if e["_road"] not in no_parking:
            bays += [(e["id"], b) for b in life._tagged_bays(osm, route, names[e["_road"]])
                     or (life._fallback_bays(route) if e["_road"] not in tagged_only else [])]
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


def structures(cid, c):
    """Chunk cid's extruded buildings (by footprint centre) and the arches the network rides through. -> (buildings, arches)."""
    bb = bounds(cid)
    mine = {"elements": [el for el, b in c["index"] if bb[0] <= (b[0] + b[2]) / 2 < bb[2] and bb[1] <= (b[1] + b[3]) / 2 < bb[3]
                         and "building" in el.get("tags", {})]
            + [el for el, b in c["index"] if el.get("tags", {}).get("tourism") == "zoo"
               and b[0] <= bb[2] and b[2] >= bb[0] and b[1] <= bb[3] and b[3] >= bb[1]]}   # buildings by centre; the zoo keeps its style
    return (buildings.extract(mine, c["dtm"], c["dsm"], c["overrides"], None, c["road_buf"], c["loops"][0] if c["loops"] else None, near=c["net"]),
            buildings.arches(mine, c.get("arch_edges", c["edges"]), c["dtm"], c["dsm"], c.get("passages", ())))


def write(out, cid, c):
    """Writes chunk cid into out/cid. c: the area's shared data (built once in build_area._build_network, with every chunk's
    `structures` in c["built"]). -> (its chunks/index.json entry, its world.json data)."""
    bb = bounds(cid)
    clip = box(*bb)
    meets = lambda b, m=0.0: b[0] <= bb[2] + m and b[2] >= bb[0] - m and b[1] <= bb[3] + m and b[3] >= bb[1] - m
    sub = {"elements": [el for el, b in c["index"] if meets(b)]}
    near = {"elements": [el for el, b in c["index"] if meets(b, TREE_SEAM_M)]}   # the OSM trees round the chunk too
    dtm, dsm = c["dtm"], c["dsm"]
    built, arched = c["built"][cid]

    terrain = elevation.grid_info(bb, 2.0)
    g = elevation.grid(dtm, bb, 2.0)
    for pts, width, b in c["burn"]:
        if meets(b, width):
            elevation.burn_road(g, terrain, pts, width / 2, keep=c["decks"])
    # Under a deck or an overlapping junction the lower road sets the floor.
    for pts, width, b in c.get("lower_roads", []):
        if meets(b, width):
            elevation.burn_road(g, terrain, pts, width / 2, lower=True)
    reach = unary_union([LineString([q[:2] for q in pts]).buffer(width / 2 + 2.0) for pts, width, b in c["burn"] if meets(b, width + 2.0)])
    bed(g, terrain, [r for n in neighbours(cid, c["chunks"]) for r in drawn_streets(n, c)], c["side"], reach, c["pads"], c["walls"])
    landcover.lower_under_water(g, terrain, [(Polygon(w["polygon"]), w["h"]) for w in c["water"]])
    lc = landcover.rasterize(sub, terrain)
    landcover.under_decks(lc, terrain, c["decks"])
    for loop in c["loops"]:
        landcover.park_side_to_grass(lc, terrain, loop)

    water = []
    for w in c["water"]:
        piece = Polygon(w["polygon"]).buffer(0).intersection(clip)
        water += [{"polygon": [[round(x, 2), round(y, 2)] for x, y in q.exterior.coords[:-1]], "h": w["h"]}
                  for q in getattr(piece, "geoms", [piece]) if q.geom_type == "Polygon" and q.area > 1]
    greens = woodland.greens(sub)
    parks = [p for k, p in greens if k == woodland.PARK]
    heath = unary_union([p.buffer(0) for k, p in greens if k in woodland.OPEN])   # the park grid plants it only under LiDAR canopy
    reach = TREE_SEAM_M + scatter.STEP_REACH_M   # the no-trunk zone wherever a tree the chunk steps can go
    drawn = [(LineString(p), highway_width(t)) for t, p, _ in c["side"]
             if t.get("area") != "yes" and not underground(t)]   # an area's outline is no ribbon a trunk stands in; a tunnel is not drawn
    avoid, walls = scatter.no_trunk([(g, w) for g, w in drawn if meets(g.bounds, reach)],
                                    [x["footprint"] for k, (bs, ar) in c["built"].items() if meets(bounds(k), reach) for x in bs + ar],
                                    ride=[(g, w) for g, w in c["edges"] if meets(g.bounds, reach)])
    world = {"area": c["area"], "crs": "EPSG:27700", "origin": c["origin"],
             "roads": drawn_streets(cid, c),
             "routes": [], "terrain": terrain, "landcover": {"file": "landcover.u8", "classes": landcover.CLASSES},
             "water": water,
             "buildings": built,
             "arches": arched,
             "trees": scatter.trees(near, c["net"], parks, dtm, dsm, bbox=bb, avoid=avoid, walls=walls, open_ground=heath,
                                    bare=unary_union([LineString(p).buffer(highway_width(t) / 2) for t, p, _ in c["side"]
                                                      if underground(t) and len(p) >= 2 and meets(LineString(p).bounds, reach)])),
             "railings": scatter.railings(sub, c["net"], dtm=dtm, bbox=bb, gardens=[p for t, p, _ in osmmod.polygons(sub) if t.get("leisure") in ("park", "garden")],
                                          blockers=[x["footprint"] for k, (bs, _) in c["built"].items() if meets(bounds(k), scatter.GARDEN_RAIL_M) for x in bs]),
             "attribution": c["attribution"]}
    world["trees"] = scatter.lane_clear(world["trees"], [pts for pts, width, b in c["burn"] if meets(b, LANE_REACH_M)])   # no crown in a lane
    m = landcover.TREE_GRASS_M
    landcover.grass_under_trees(lc, terrain, [t[:2] for t in world["trees"]], parks,
                                unary_union([g.buffer(w / 2) for g, w in drawn + list(c["edges"]) if meets(g.bounds, m + w)]))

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


def far_heights(chunks_dir, ids):
    """The far ground (M5b): a coarse heightmap and landcover under and around the chunks, drawn whole by the game so the view
    past the loaded chunks, and past the corridor's edge, reads as ground. Inside the chunks each vertex is FAR_BELOW_M under the
    lowest chunk ground within one step (plus the far LOD's 8 m) of it, so no triangle rises above a chunk's ground; past them
    the heights carry on outward from the known ones, FAR_DROP_M lower. Writes far.r32 and far.u8 into chunks_dir.
    -> the index.json "far" entry (grid info + landcover file)."""
    b = [bounds(c) for c in ids]
    e0, n0 = min(x[0] for x in b) - FAR_REACH_M, min(x[1] for x in b) - FAR_REACH_M
    side = max(max(x[2] for x in b) + FAR_REACH_M - e0, max(x[3] for x in b) + FAR_REACH_M - n0)  # square: the game tiles it so
    info = elevation.grid_info((e0, n0, e0 + side, n0 + side), FAR_M, file="far.r32")
    h = np.full((info["rows"], info["cols"]), np.nan)
    step = int(FAR_M / 2.0)
    r = step + 4   # cells: one far step, plus the far terrain LOD's 8 m cells, which can reach past it
    for cid in ids:
        g = np.fromfile(Path(chunks_dir) / cid / "terrain.r32", dtype="<f4").reshape(SIZE // 2 + 1, SIZE // 2 + 1).astype(float)
        lo = np.pad(g, r, constant_values=np.inf)   # separable min over a (2r+1)^2 window, the chunk only
        lo = np.lib.stride_tricks.sliding_window_view(lo, 2 * r + 1, axis=1).min(axis=-1)
        lo = np.lib.stride_tricks.sliding_window_view(lo, 2 * r + 1, axis=0).min(axis=-1)
        c0, r0 = round((bounds(cid)[0] - e0) / FAR_M), round((bounds(cid)[1] - n0) / FAR_M)
        k = SIZE // int(FAR_M) + 1
        h[r0:r0 + k, c0:c0 + k] = np.fmin(h[r0:r0 + k, c0:c0 + k], lo[::step, ::step] - FAR_BELOW_M)
    outside = np.isnan(h)
    while np.isnan(h).any():   # outward, a ring a pass: the mean of the known neighbours
        p = np.pad(h, 1, constant_values=np.nan)
        nb = np.stack([p[1 + dr:p.shape[0] - 1 + dr, 1 + dc:p.shape[1] - 1 + dc] for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc])
        known = ~np.isnan(nb)
        mean = np.where(known.any(0), np.where(known, nb, 0).sum(0) / np.maximum(known.sum(0), 1), np.nan)
        fill = np.isnan(h) & ~np.isnan(mean)
        h[fill] = mean[fill]
    h[outside] -= FAR_DROP_M
    (Path(chunks_dir) / "far.r32").write_bytes(h.astype("<f4").tobytes())
    return info


def far(chunks_dir, ids, osm):
    info = far_heights(chunks_dir, ids)
    lc = landcover.rasterize(osm, info)
    lc[lc == landcover.ROAD] = landcover.URBAN   # a 50 m vertex on a road would be a grey speck: ground is ground out there
    (Path(chunks_dir) / "far.u8").write_bytes(lc.tobytes())
    return {**info, "landcover": "far.u8"}

