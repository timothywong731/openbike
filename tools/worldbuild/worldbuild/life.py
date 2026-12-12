"""World-life data for walkers, traffic, the start gantry and ambient sound: footpaths.json, lanes.json, poi.json.
All coordinates are BNG metres (e, n, z) like world.json. Lateral offsets are positive to the LEFT of the ride direction
(shapely offset_curve convention), so the oncoming lane (UK, traffic keeps left) is -2.5 m: the rider's right."""
import math

import numpy as np
from shapely.ops import linemerge
from shapely.geometry import LineString, Point, Polygon, box

from . import elevation, osm as osmmod
from .roads import resample, signed_area, underground

STEP_M = 2.0
FOOTPATH_HW = {"footway", "path", "pedestrian"}
PAVEMENT_M = 5.5
MIN_PATH_M = 20.0
ONCOMING_M = -2.5
BAY_M = 2.6               # bay centreline from the road centre (half width 3.5 less half a car)
BAY_MIN_M, STRAIGHT_MIN_M, STRAIGHT_TOL_M, FALLBACK_EVERY = 10.0, 60.0, 0.5, 3
AMBIENT_NAMES = ("Marylebone Road", "Park Road")
LAKE_MIN_M2 = 500.0
CLUSTER_CELL_M, CLUSTER_MIN = 60.0, 8
_PARKING = ("lane", "street_side", "yes", "parallel", "diagonal", "perpendicular")


def _z(dtm, xy):
    h = elevation.sample(dtm, xy)
    bad = np.isnan(h)
    if bad.all():
        return np.zeros(len(h))
    if bad.any():
        h[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), h[~bad])
    return h


def _pts(xy, z):
    """[e, n, z] rows; non-finite points are dropped (a bare NaN in the JSON would make the consumer reject the whole file)."""
    return [[round(float(x), 2), round(float(y), 2), round(float(h), 3)] for (x, y), h in zip(xy, z) if np.isfinite([x, y, h]).all()]


def _dense(coords):
    return np.array(resample(list(coords), STEP_M, closed=False))


def _pieces(geom):
    return [g for g in getattr(geom, "geoms", [geom]) if g.geom_type == "LineString" and not g.is_empty]


class _Route:
    """The route centreline with its own (smoothed, as rendered) heights."""

    def __init__(self, pts, closed):
        a = np.asarray(pts, dtype=float)
        self.closed = closed
        self.xy = a[:, :2]
        ring = np.vstack([a, a[:1]]) if closed else a
        self.line = LineString(ring[:, :2])
        self.cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ring[:, :2], axis=0).T))])
        self.zs = ring[:, 2]

    def z(self, xy):
        return np.interp([self.line.project(Point(x, y)) for x, y in xy], self.cum, self.zs)

    def offset(self, d, min_m=None):
        """Densified offset polyline(s); positive = left of travel. Closed loops go through a buffer, which (unlike
        offset_curve) stays one clean ring where the inside offset would self-intersect at tight bends."""
        if not self.closed:
            return [_dense(p.coords) for p in _pieces(self.line.offset_curve(d)) if p.length >= (MIN_PATH_M if min_m is None else min_m)]
        cw = signed_area(self.xy) < 0                     # clockwise: left of travel is outside
        g = Polygon(self.xy).buffer(d if cw else -d)
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda x: x.area)
        ring = list(g.exterior.coords)
        if (signed_area(ring[:-1]) < 0) != cw:
            ring.reverse()
        return [_dense(ring)[:-1]]   # resample repeats the first point; a closed ring's last point connects back to it


def osm_paths(osm, dtm, bbox):
    """OSM footways/paths/pedestrian ways clipped to bbox, pieces >= 20 m, 2 m dense, z from the DTM; never one underground (a subway:
    its walkers would cross the surface over it, Hyde Park Corner's island among them)."""
    clip = box(*bbox)
    paths = []
    for tags, p, i in osmmod.lines(osm):
        if tags["highway"] not in FOOTPATH_HW or len(p) < 2 or underground(tags):
            continue
        for piece in _pieces(LineString(p).intersection(clip)):
            if piece.length < MIN_PATH_M:
                continue
            xy = _dense(piece.coords)
            paths.append({"id": f"osm-{i}", "kind": "osm", "closed": False, "points": _pts(xy, _z(dtm, xy))})
    return paths


def _footpaths(osm, route, dtm, bbox):
    paths = osm_paths(osm, dtm, bbox)
    for side, d in (("left", PAVEMENT_M), ("right", -PAVEMENT_M)):
        for k, xy in enumerate(route.offset(d)):
            paths.append({"id": f"pavement-{side}" + (f"-{k}" if k else ""), "kind": "pavement", "closed": route.closed,
                          "points": _pts(xy, route.z(xy))})
    return {"paths": paths}


def _parking_sides(tags):
    """Sides ('left'/'right', relative to the way's digitised direction) that have parking lanes."""
    out = set()
    for side in ("left", "right"):
        for key in (f"parking:{side}", f"parking:lane:{side}", "parking:both", "parking:lane:both"):
            if tags.get(key) in _PARKING:
                out.add(side)
    return out


def _bay(piece, side):
    """Densified kerb-side polyline along a route stretch, or None when it is too short to park on."""
    parts = [g for g in _pieces(piece.offset_curve(BAY_M if side == "left" else -BAY_M)) if g.length >= BAY_MIN_M]
    return _dense(max(parts, key=lambda g: g.length).coords) if parts else None


def _tagged_bays(osm, route, names):
    out = []
    for tags, p, i in osmmod.lines(osm):
        sides = _parking_sides(tags)
        if not sides or tags.get("name") not in names or len(p) < 2:
            continue
        way = LineString(p)
        for piece in _pieces(route.line.intersection(way.buffer(4.0))):
            if piece.length < BAY_MIN_M:
                continue
            same = way.project(Point(piece.coords[-1])) >= way.project(Point(piece.coords[0]))
            for s in sides:
                side = s if same else ("right" if s == "left" else "left")
                if side != "left":
                    continue   # right bays would sit on the oncoming lane: parked cars use the left kerb only
                xy = _bay(piece, side)
                if xy is not None:
                    out.append({"side": side, "source": "osm", "points": _pts(xy, route.z(xy))})
    return out


def _straights(route):
    """Greedy runs of route points within STRAIGHT_TOL_M of the chord, as (i0, i1) index ranges, >= STRAIGHT_MIN_M."""
    a, n, runs, i = route.xy, len(route.xy), [], 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            c = LineString([a[i], a[j + 1]])
            if max(c.distance(Point(q)) for q in a[i:j + 2]) > STRAIGHT_TOL_M:
                break
            j += 1
        if route.cum[j] - route.cum[i] >= STRAIGHT_MIN_M:
            runs.append((i, j))
        i = j if j > i + 1 else i + 1
    return runs


def _fallback_bays(route):
    out = []
    for i0, i1 in _straights(route)[::FALLBACK_EVERY]:
        xy = _bay(LineString(route.xy[i0:i1 + 1]), "left")
        if xy is not None:
            out.append({"side": "left", "source": "fallback", "points": _pts(xy, route.z(xy))})
    return out


def ambient_roads(osm, dtm, bbox):
    """AMBIENT_NAMES roads clipped to bbox, merged per name, pieces >= 20 m, 2 m dense."""
    clip, ambient, merged = box(*bbox), [], {}
    for tags, p, i in osmmod.lines(osm):
        if tags.get("name") in AMBIENT_NAMES and len(p) >= 2:
            merged.setdefault(tags["name"], []).extend(_pieces(LineString(p).intersection(clip)))
    for name, geoms in merged.items():
        for piece in _pieces(linemerge(geoms)):
            if piece.length >= MIN_PATH_M:
                xy = _dense(piece.coords)
                ambient.append({"name": name, "points": _pts(xy, _z(dtm, xy))})
    return ambient


def _lanes(osm, route, dtm, bbox, names):
    cars = max(route.offset(ONCOMING_M), key=len)[::-1]   # cars travel against the ride direction
    bays = _tagged_bays(osm, route, names) or _fallback_bays(route)
    return {"oncoming": {"offset_m": ONCOMING_M, "points": _pts(cars, route.z(cars))}, "bays": bays, "ambient_roads": ambient_roads(osm, dtm, bbox)}


def _poi(route, start_offset_m, water, trees):
    n = len(route.xy)
    i = int(round(start_offset_m / STEP_M)) % n
    a, b = route.xy[i], route.xy[(i + 1) % n]
    start = {"e": round(float(a[0]), 2), "n": round(float(a[1]), 2), "z": round(float(route.zs[i]), 3),
             "heading_rad": round(math.atan2(b[0] - a[0], b[1] - a[1]), 6)}  # bearing from north, as RouteTrack.HeadingRad
    lakes = []
    for w in water:
        pg = Polygon(w["polygon"])
        if pg.area >= LAKE_MIN_M2:
            c = pg.centroid
            lakes.append({"e": round(c.x, 2), "n": round(c.y, 2), "z": w["h"], "area_m2": round(pg.area)})
    cells = {}
    for t in trees:
        cells.setdefault((int(t[0] // CLUSTER_CELL_M), int(t[1] // CLUSTER_CELL_M)), []).append(t)
    clusters = []
    for ts in cells.values():
        if len(ts) >= CLUSTER_MIN:
            m = np.mean(ts, axis=0)
            clusters.append({"e": round(float(m[0]), 2), "n": round(float(m[1]), 2), "z": round(float(m[2]), 3), "count": len(ts)})
    return {"start": start, "lakes": lakes, "tree_clusters": clusters}


def build(osm, route_pts, closed, start_offset_m, route_names, water, trees, dtm, bbox):
    """-> (footpaths, lanes, poi) dicts ready for json. route_pts: [(e, n, z)] centreline in ride order."""
    route = _Route(route_pts, closed)
    return (_footpaths(osm, route, dtm, bbox), _lanes(osm, route, dtm, bbox, route_names), _poi(route, start_offset_m, water, trees))
