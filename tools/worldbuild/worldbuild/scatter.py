import numpy as np
from shapely import contains_xy, prepare
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from . import elevation, landcover, osm as osmmod
from .roads import resample

BAND_M = 60.0  # scatter only this close to the road
HEIGHT_FLOOR_M = 3.0
STEP_M = 1.0      # an OSM tree this far or less into a drawn road or a wall's margin steps straight out of it...
STEP_OUT_M = 0.3  # ...to this far past its edge; one further in is dropped
WALL_M = 0.6      # a trunk keeps this far off a building's wall


def default_height(e, n):
    """Deterministic 8-14 m from position (so rebuilds are stable)."""
    return 8.0 + 6.0 * ((np.sin(e * 12.9898 + n * 78.233) * 43758.5453) % 1.0)


def _heights(dtm, dsm, xy):
    g = elevation.sample(dtm, xy)
    ch = elevation.sample(dsm, xy) - g
    dflt = np.isnan(ch) | (ch <= HEIGHT_FLOOR_M)
    print(f"trees: {dflt.mean():.0%} use the seeded default height (LiDAR canopy <= 3 m)")
    ch = np.where(dflt, default_height(xy[:, 0], xy[:, 1]), ch)
    return np.where(np.isnan(g), 0.0, g), ch


def no_trunk(roads, osm):
    """Where no trunk stands: the drawn roads ([(centreline, width_m)]) between their kerbs, and each OSM building as the game draws
    it plus WALL_M (any building tag, exterior only: a courtyard is roofed over, so its trees would come up through the roof)."""
    walls = [Polygon(q.exterior).buffer(WALL_M) for t, g, _ in osmmod.polygons(osm) if "building" in t
             for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"]
    return unary_union([g.buffer(w / 2) for g, w in roads] + walls)


def _step_off(p, avoid):
    """p, or p moved straight out of avoid to STEP_OUT_M past its edge when that edge is STEP_M or less away; None when further."""
    q = Point(p)
    if not avoid.contains(q):
        return p
    edge = nearest_points(avoid.boundary, q)[0]
    d = edge.distance(q)
    if d > STEP_M:
        return None
    out = (edge.x + (edge.x - q.x) / d * STEP_OUT_M, edge.y + (edge.y - q.y) / d * STEP_OUT_M)
    return None if avoid.contains(Point(out)) else out


def trees(osm, road_pts, park_polys, dtm, dsm, spacing_m=12, setback_m=8, jitter_m=3, seed=1, bbox=None, avoid=None) -> list:
    """OSM natural=tree points plus jittered-grid scatter inside park polygons near the road (points, or any shapely lines).
    avoid: where no trunk stands (the drawn roads, the buildings plus WALL_M): an OSM tree in it steps out (_step_off) or goes,
    and the scatter never puts one there. Nor in a paved highway area (landcover paints it asphalt or paving), where only the
    OSM trees mapped in it stand (Canada Gate's apron)."""
    road = road_pts if hasattr(road_pts, "geom_type") else LineString(road_pts)
    near = road.buffer(BAND_M)
    min_d = setback_m - jitter_m
    ok = lambda x, y: road.distance(Point(x, y)) >= min_d and (not bbox or (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]))
    real = _node_bng(osm)
    if avoid is not None:
        prepare(avoid)
        real = [q for q in (_step_off(p, avoid) for p in real if ok(*p)) if q is not None]
    real = [p for p in real if ok(*p)]
    real_pts = MultiPoint(real) if real else None
    rng = np.random.default_rng(seed)
    pts = list(real)
    no_grid = unary_union([g for _, g in landcover._paved_areas(osm)] + ([avoid] if avoid is not None else []))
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
        for x, y in zip(xs[inside], ys[inside]):
            if ok(x, y) and (real_pts is None or real_pts.distance(Point(x, y)) > 4.0):
                pts.append((float(x), float(y)))
    if not pts:
        return []
    xy = np.array(pts)
    h, ch = _heights(dtm, dsm, xy)
    return [[round(float(x), 2), round(float(y), 2), round(float(z), 3), round(float(c), 2)] for (x, y), z, c in zip(xy, h, ch)]


def _node_bng(osm):
    from .geo import wgs84_to_bng
    n = [e for e in osm["elements"] if e["type"] == "node" and e.get("tags", {}).get("natural") == "tree"]
    if not n:
        return []
    e, nn = wgs84_to_bng(np.array([x["lat"] for x in n]), np.array([x["lon"] for x in n]))
    return list(zip(map(float, e), map(float, nn)))


def railings(osm, road_pts, max_dist_m=30, dtm=None, bbox=None, step_m=5.0) -> list:
    road = road_pts if hasattr(road_pts, "geom_type") else LineString(road_pts)
    near = road.buffer(max_dist_m)
    clip = box(*bbox) if bbox else None
    out = []
    for el in osm["elements"]:
        if el["type"] != "way" or el.get("tags", {}).get("barrier") not in ("fence", "railing", "wall"):
            continue
        line = LineString(osmmod._bng(el["geometry"]))
        if clip is not None:
            line = line.intersection(clip)
        for piece in getattr(line, "geoms", [line]):
            if piece.geom_type != "LineString" or piece.length < 2:
                continue
            for seg in getattr(piece.intersection(near), "geoms", [piece.intersection(near)]):
                if seg.geom_type != "LineString" or seg.length < 2:
                    continue
                xy = np.array(resample(list(seg.coords), step_m, closed=False))
                h = elevation.sample(dtm, xy) if dtm is not None else np.zeros(len(xy))
                h = np.where(np.isnan(h), 0.0, h)
                out.append([[round(float(x), 2), round(float(y), 2), round(float(z), 3)] for (x, y), z in zip(xy, h)])
    return out
