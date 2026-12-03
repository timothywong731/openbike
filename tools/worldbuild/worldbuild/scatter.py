import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, MultiPoint, Point, box

from . import elevation, osm as osmmod
from .roads import resample

BAND_M = 60.0  # scatter only this close to the road
HEIGHT_FLOOR_M = 3.0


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


def trees(osm, road_pts, park_polys, dtm, dsm, spacing_m=12, setback_m=8, jitter_m=3, seed=1, bbox=None) -> list:
    """OSM natural=tree points plus jittered-grid scatter inside park polygons near the road (points, or any shapely lines)."""
    road = road_pts if hasattr(road_pts, "geom_type") else LineString(road_pts)
    near = road.buffer(BAND_M)
    min_d = setback_m - jitter_m
    ok = lambda x, y: road.distance(Point(x, y)) >= min_d and (not bbox or (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]))
    real = [p for p in _node_bng(osm) if ok(*p)]
    real_pts = MultiPoint(real) if real else None
    rng = np.random.default_rng(seed)
    pts = list(real)
    for g in park_polys:
        g = g.intersection(near)
        if g.is_empty:
            continue
        minx, miny, maxx, maxy = g.bounds
        xs, ys = np.meshgrid(np.arange(minx, maxx, spacing_m), np.arange(miny, maxy, spacing_m))
        xs = xs.ravel() + rng.uniform(-jitter_m, jitter_m, xs.size)
        ys = ys.ravel() + rng.uniform(-jitter_m, jitter_m, ys.size)
        inside = contains_xy(g, xs, ys)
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
