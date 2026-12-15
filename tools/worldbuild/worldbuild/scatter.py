import functools
import json
import struct
from pathlib import Path

import numpy as np
from shapely import STRtree, contains_xy, points, prepare
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from . import elevation, landcover, osm as osmmod
from .roads import resample

BAND_M = 60.0  # scatter only this close to the road
HEIGHT_FLOOR_M = 3.0  # LiDAR canopy over this is a real tree: its height, and an OSM tree that is never dropped
STEP_M = 1.0      # an OSM tree this far or less into a drawn road or a wall's margin steps straight out of it...
STEP_OUT_M = 0.3  # ...to this far past its edge; one further in is dropped, unless it has canopy and is not in a building
STEP_REACH_M = 15.0  # how far a stepped OSM tree may have moved, at most (vegetation.snap's reach; a 9 m ribbon's is 4.8 m)
CROWN_M = 1.0   # OSM maps a trunk to about this: a crown over HEIGHT_FLOOR_M this near the mapped point makes it a real tree
WALL_M = 0.6      # a trunk keeps this far off a building's wall
GARDEN_RAIL_M = 160.0  # a park's or garden square's railings are drawn this far from the route when seen across open ground...
GARDEN_EDGE_M = 15.0   # ...a run lying this close to the park's or garden's edge (OSM maps railings on the pavement's edge)
RIDE_M = 5.0      # ...and this far off a ridden road's centreline, or its kerb if wider: the lane rule's 1.9 m plus a crown's reach
                  # (OSM trees always kept it; the lane check has passed with it since M5)


def default_height(e, n):
    """Deterministic 8-14 m from position (so rebuilds are stable)."""
    return 8.0 + 6.0 * ((np.sin(e * 12.9898 + n * 78.233) * 43758.5453) % 1.0)


def _heights(dtm, dsm, xy, canopy_xy=None):
    """Ground at xy and the canopy height, read at canopy_xy (default xy: an OSM tree's crown stands over its mapped point)."""
    g = elevation.sample(dtm, xy)
    cxy = xy if canopy_xy is None else canopy_xy
    ch = elevation.sample(dsm, cxy) - elevation.sample(dtm, cxy)
    dflt = np.isnan(ch) | (ch <= HEIGHT_FLOOR_M)
    print(f"trees: {dflt.mean():.0%} use the seeded default height (LiDAR canopy <= 3 m)")
    ch = np.where(dflt, default_height(xy[:, 0], xy[:, 1]), ch)
    return np.where(np.isnan(g), 0.0, g), ch


def no_trunk(roads, footprints, ride=()):
    """Where no trunk stands -> (avoid, walls): the drawn side streets ([(centreline, width_m)]) between their kerbs, the ridden roads
    (ride, the same) to RIDE_M of their centreline or their kerb if wider, and walls: the buildings and arches as the game extrudes them
    (footprint rings, exterior only: a courtyard is roofed over, so its trees would come up through the roof) plus WALL_M. Walls come
    from the extracted buildings, so an outline the game never draws (building=no, an underground one off route) is none."""
    walls = unary_union([Polygon(f).buffer(WALL_M) for f in footprints if len(f) >= 3])
    return unary_union([g.buffer(w / 2) for g, w in roads] + [g.buffer(max(w / 2, RIDE_M)) for g, w in ride] + [walls]), walls


def _step_off(p, avoid, grown, deep):
    """p, or p moved out of avoid to STEP_OUT_M past its nearest edge (the nearest point of grown, avoid grown by STEP_OUT_M): at any
    depth when deep, else only when that edge is STEP_M or less away; None when further."""
    q = Point(p)
    if not avoid.contains(q):
        return p
    out = nearest_points(grown.boundary, q)[0]
    if not deep and out.distance(q) > STEP_M + STEP_OUT_M + 1e-6:
        return None
    return out.x, out.y


def trees(osm, road_pts, park_polys, dtm, dsm, spacing_m=12, setback_m=8, jitter_m=3, seed=1, bbox=None, avoid=None, walls=None,
          bare=None, open_ground=None) -> list:
    """OSM natural=tree points plus jittered-grid scatter inside park polygons near the road (points, or any shapely lines).
    avoid: where no trunk stands (no_trunk). An OSM tree in it steps out (_step_off): one with LiDAR canopy over HEIGHT_FLOOR_M within
    CROWN_M of its mapped point is a real tree and steps out at any depth unless it lies in walls (a drawn building: never moved through it), any
    other only from STEP_M or less; else it goes. An OSM tree is kept where its stepped point lies in bbox (half-open, as the game's
    chunk test), so give the OSM trees round a chunk too: a tree stepping over a seam is its new chunk's. The scatter never puts a
    tree in avoid, nor in a paved highway area (landcover paints it asphalt or paving), where only the OSM trees mapped in it stand
    (Canada Gate's apron), nor in bare (more ground it leaves to OSM's trees: the ways in a tunnel, so the Hyde Park Corner island's
    lawn over the Piccadilly Underpass, under 3 m of LiDAR canopy, has no invented tree before Wellington Arch). In open_ground (the
    heaths, grassland, meadows and pitches in a park: Barnes Common's clearings and cricket ground) the grid plants only where the LiDAR canopy is over
    HEIGHT_FLOOR_M."""
    road = road_pts if hasattr(road_pts, "geom_type") else LineString(road_pts)
    near = road.buffer(BAND_M)
    min_d = setback_m - jitter_m
    ok = lambda x, y: road.distance(Point(x, y)) >= min_d and (not bbox or (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]))
    mine = lambda x, y: not bbox or (bbox[0] <= x < bbox[2] and bbox[1] <= y < bbox[3])
    mapped = _node_bng(osm)
    canopy = np.zeros(len(mapped))
    if mapped:   # the crown at the mapped point or CROWN_M north, east, south or west of it (ponytail: 5 reads, not a disc)
        xy = (np.array(mapped)[:, None, :] + CROWN_M * np.array([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]])).reshape(-1, 2)
        canopy = np.nan_to_num(elevation.sample(dsm, xy) - elevation.sample(dtm, xy)).reshape(-1, 5).max(axis=1)
    if avoid is None:   # the legacy rule: no trunk zone, the setback from the road only
        stepped = [p if ok(*p) else None for p in mapped]
    else:
        prepare(avoid)
        if walls is not None:
            prepare(walls)
        grown = avoid.buffer(STEP_OUT_M)
        stepped = [_step_off(p, avoid, grown, c > HEIGHT_FLOOR_M and (walls is None or not walls.contains(Point(p))))
                   for p, c in zip(mapped, canopy)]
    kept = [(q, p) for q, p in zip(stepped, mapped) if q is not None and mine(*q)]
    real = [q for q, _ in kept]
    real_pts = MultiPoint([q for q in stepped if q is not None]) if any(q is not None for q in stepped) else None
    rng = np.random.default_rng(seed)
    pts = list(real)
    no_grid = unary_union([g for _, g in landcover._paved_areas(osm)] + [x for x in (avoid, bare) if x is not None])
    prepare(no_grid)
    for g in park_polys:
        g = g.intersection(near)
        if g.is_empty:
            continue
        minx, miny, maxx, maxy = g.bounds
        xs, ys = np.meshgrid(np.arange(minx, maxx, spacing_m), np.arange(miny, maxy, spacing_m))
        xs = xs.ravel() + rng.uniform(-jitter_m, jitter_m, xs.size)
        ys = ys.ravel() + rng.uniform(-jitter_m, jitter_m, ys.size)
        inside = contains_xy(g, xs, ys) & ~contains_xy(no_grid, xs, ys)
        if open_ground is not None and not open_ground.is_empty:
            o = inside & contains_xy(open_ground, xs, ys)
            if o.any():
                q = np.column_stack([xs[o], ys[o]])
                inside[o] = np.nan_to_num(elevation.sample(dsm, q) - elevation.sample(dtm, q)) > HEIGHT_FLOOR_M
        for x, y in zip(xs[inside], ys[inside]):
            if ok(x, y) and (real_pts is None or real_pts.distance(Point(x, y)) > 4.0):
                pts.append((float(x), float(y)))
    if not pts:
        return []
    xy = np.array(pts)
    h, ch = _heights(dtm, dsm, xy, np.array([p for _, p in kept] + pts[len(kept):]))
    return [[round(float(x), 2), round(float(y), 2), round(float(z), 3), round(float(c), 2)] for (x, y), z, c in zip(xy, h, ch)]


# The lane rule (game/scripts/LaneCheck.cs): nothing static LANE_LOW_M to LANE_HIGH_M over a ridden road within LANE_HALF_M of its
# centreline. A crown over a road at its own level is clear (RIDE_M), but one standing below a raised road reaches its lane at the
# crown's widest (Blackfriars Bridge's approach). The game picks the species, so a tree is judged at every size TreeSizing.Size may
# give it (each species' range: keep in step) against the widest any kit model reaches at each height (crown_envelope).
LANE_LOW_M, LANE_HIGH_M, LANE_HALF_M = 0.15, 2.3, 1.9
TREE_SIZES = [(10, 24), (8, 20), (9, 20), (14, 26), (4, 9), (10, 22), (6, 20)]   # TreeSizing.Size: metres, lo-hi, per species
TREE_MODELS = Path(__file__).resolve().parents[3] / "game/assets/models/urban"
ENVELOPE_BANDS = 50


def _glb_vertices(path):
    """A GLB's mesh vertices (glTF y up), with each node's translation (the kit's trees have no rotation or scale)."""
    b = Path(path).read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    doc, data = json.loads(b[20:20 + n]), b[20 + n + 8:]
    out = []
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        for pr in doc["meshes"][node["mesh"]]["primitives"]:
            a = doc["accessors"][pr["attributes"]["POSITION"]]
            v = doc["bufferViews"][a["bufferView"]]
            xyz = np.frombuffer(data, "<f4", a["count"] * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3)
            out.append(xyz + np.array(node.get("translation", [0, 0, 0])))
    return np.vstack(out)


@functools.cache
def crown_envelope(models=TREE_MODELS):
    """The widest any tree model (tree-*.glb, unit height) reaches from its trunk, radius / height, per ENVELOPE_BANDS height bands;
    a band takes its neighbours' too (a face spans its vertices' bands)."""
    env = np.zeros(ENVELOPE_BANDS)
    for p in Path(models).glob("tree-*.glb"):
        v = _glb_vertices(p)
        top = v[:, 1].max()
        np.maximum.at(env, np.clip((v[:, 1] / top * ENVELOPE_BANDS).astype(int), 0, ENVELOPE_BANDS - 1), np.hypot(v[:, 0], v[:, 2]) / top)
    return np.maximum.reduce([env, np.r_[env[1:], 0], np.r_[0, env[:-1]]])


def lane_clear(trees, roads, envelope=None):
    """The trees ([e, n, h, canopy]) whose crown, at any size and species, keeps out of every ridden road's lane (roads: [(e, n, h)]
    points, sampled each metre). -> the kept trees."""
    if not trees or not roads:
        return trees
    env = crown_envelope() if envelope is None else np.asarray(envelope)
    bands = len(env)
    samples = []
    for r in roads:
        a = np.asarray(r, dtype=float)
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a[:, :2], axis=0).T))])
        t = np.linspace(0, d[-1], max(2, int(d[-1]) + 2))
        samples.append(np.column_stack([np.interp(t, d, a[:, k]) for k in range(3)]))
    q = np.vstack(samples)
    t = np.asarray(trees, dtype=float)
    ti, qi = STRtree(points(q[:, :2])).query(points(t[:, :2]), predicate="dwithin", distance=env.max() * max(hi for _, hi in TREE_SIZES) + LANE_HALF_M)
    reach = np.hypot(*(t[ti, :2] - q[qi, :2]).T) - LANE_HALF_M
    low, high = q[qi, 2] + LANE_LOW_M - t[ti, 2], q[qi, 2] + LANE_HIGH_M - t[ti, 2]   # the lane over the tree's trunk base
    span = np.array([[env[a:b + 1].max(initial=0) for b in range(bands)] for a in range(bands)])   # span[a, b]: the widest in bands a-b
    bad = np.zeros(len(t), bool)
    for lo, hi in TREE_SIZES:
        for s in np.linspace(0.9, 1.1, 5):   # TreeSizing.Size's seeded +-10 %
            size = np.clip(t[ti, 3] * s, lo, hi)
            b0 = np.floor(low / size * bands).astype(int)
            b1 = np.floor(high / size * bands).astype(int)
            wide = np.where((b1 < 0) | (b0 >= bands), 0, span[np.clip(b0, 0, bands - 1), np.clip(b1, 0, bands - 1)])
            bad[ti[wide * size > reach]] = True
    return [tr for tr, b in zip(trees, bad) if not b]


def _node_bng(osm):
    from .geo import wgs84_to_bng
    n = [e for e in osm["elements"] if e["type"] == "node" and e.get("tags", {}).get("natural") == "tree"]
    if not n:
        return []
    e, nn = wgs84_to_bng(np.array([x["lat"] for x in n]), np.array([x["lon"] for x in n]))
    return list(zip(map(float, e), map(float, nn)))


def railings(osm, road_pts, max_dist_m=30, dtm=None, bbox=None, step_m=5.0, gardens=(), blockers=(), kinds=("fence", "railing", "wall"),
             tagged=False) -> list:
    """OSM fences, railings and walls (barrier ways, never one that is a building: the Bakerloo air shafts' wall rings) within max_dist_m
    of the road, and a park's or garden's (gardens: their polygons; a run within GARDEN_EDGE_M of one's edge) out to GARDEN_RAIL_M
    where the run's middle sees the road: the line to the road's nearest point crosses no building (blockers: footprint rings, as
    the game draws them). Park Crescent Gardens' railings across Park Square from the Outer Circle. -> [[[e, n, h], ...]]; kinds: the
    barrier values taken; tagged: each run as {tags, id, pts} instead (boundaries.py keeps their types)."""
    road = road_pts if hasattr(road_pts, "geom_type") else LineString(road_pts)
    near = road.buffer(max_dist_m)
    far = road.buffer(GARDEN_RAIL_M).difference(near) if gardens else None
    edges = unary_union([g.boundary for g in gardens]).buffer(GARDEN_EDGE_M) if gardens else None
    walls = unary_union([Polygon(f) for f in blockers if len(f) >= 3])
    prepare(walls)
    clip = box(*bbox) if bbox else None
    out = []

    def seen(seg):   # ponytail: one sight line, to the road's nearest point; a run seen only obliquely stays out
        mid = seg.interpolate(0.5, normalized=True)
        return edges.intersection(seg).length >= 0.5 * seg.length and not walls.intersects(LineString([mid, nearest_points(road, mid)[0]]))

    for el in osm["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or t.get("barrier") not in kinds or "building" in t:
            continue
        line = LineString(osmmod._bng(el["geometry"]))
        if clip is not None:
            line = line.intersection(clip)
        for piece in getattr(line, "geoms", [line]):
            if piece.geom_type != "LineString" or piece.length < 2:
                continue
            segs = [g for g in getattr(piece.intersection(near), "geoms", [piece.intersection(near)])]
            if far is not None:
                x = piece.intersection(far)
                segs += [g for g in getattr(x, "geoms", [x]) if g.geom_type == "LineString" and g.length >= 2 and seen(g)]
            for seg in segs:
                if seg.geom_type != "LineString" or seg.length < 2:
                    continue
                xy = np.array(resample(list(seg.coords), step_m, closed=False))
                h = elevation.sample(dtm, xy) if dtm is not None else np.zeros(len(xy))
                h = np.where(np.isnan(h), 0.0, h)
                run = [[round(float(x), 2), round(float(y), 2), round(float(z), 3)] for (x, y), z in zip(xy, h)]
                out.append({"tags": t, "id": el["id"], "pts": run} if tagged else run)
    return out
