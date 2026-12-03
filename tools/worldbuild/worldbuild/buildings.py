import re

import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from . import elevation, osm as osmmod

CIVIC = {"civic", "public", "church", "mosque", "museum"}
MODERN = {"office", "commercial", "retail"}
KEEP_STYLE = MODERN | {"industrial", "hospital", "university"}  # never restyled by the Nash proximity rule
NASH_BAND_M, NEAR_M, TALL_M, H_MIN, H_MAX = 60.0, 300.0, 50.0, 3.0, 60.0


def _num(v):
    m = re.match(r"\s*(\d+(?:\.\d+)?)", str(v))
    return float(m.group(1)) if m else None


def building_height(tags, dsm_dtm_p) -> float:
    """OSM height > building:levels*3.2 (both trusted) > DSM-DTM p75 clamped to 3-60 m > 10.0."""
    h = _num(tags.get("height", ""))
    if h:
        return h
    lv = _num(tags.get("building:levels", ""))
    if lv:
        return round(lv * 3.2, 2)
    if dsm_dtm_p is not None and dsm_dtm_p >= H_MIN:  # below 3 m the DSM is just noise/trees
        return float(min(dsm_dtm_p, H_MAX))
    return 10.0


def style_for(tags, overrides, nash_zone=False) -> str:
    for o in overrides:
        nm = tags.get("name", "")
        if nm == o["osm_name"] or (o.get("match_addr") and (tags.get("addr:street") == o["osm_name"] or o["osm_name"] in nm)):
            return o["style"]
    b = tags.get("building", "yes")
    if b in KEEP_STYLE:
        return "modern" if b in MODERN else "brick"
    if b in CIVIC:
        return "civic"
    return "nash_stucco" if nash_zone else "brick"


def _footprint_samples(poly, step=2.0):
    minx, miny, maxx, maxy = poly.bounds
    xs, ys = np.meshgrid(np.arange(minx, maxx + step, step), np.arange(miny, maxy + step, step))
    inside = contains_xy(poly, xs.ravel(), ys.ravel())
    return np.vstack([np.array(poly.exterior.coords), np.column_stack([xs.ravel()[inside], ys.ravel()[inside]])])


def extract(osm, dtm_paths, dsm_paths, overrides, bbox=None, exclude=None, loop=None, near=None) -> list:
    """Buildings fully inside bbox, not touching `exclude` (road buffer).
    With `loop` (centreline pts): keep those within 300 m of it (or of `near`, any shapely geometry, when given) plus any
    >= 50 m tall, and style non-office buildings just outside the loop (<= 60 m) as nash_stucco."""
    zoo = unary_union([g for t, g, _ in osmmod.polygons(osm) if t.get("tourism") == "zoo"] or [Polygon()])
    ring = Polygon(loop) if loop else None
    line = LineString(loop) if loop else None
    near = line if near is None else near
    out = []
    for tags, geom, wid in osmmod.polygons(osm):
        if "building" not in tags:
            continue
        for k, poly in enumerate(getattr(geom, "geoms", [geom])):
            if poly.is_empty or poly.area < 10:
                continue
            x0, y0, x1, y1 = poly.bounds
            if bbox and not (x0 >= bbox[0] and y0 >= bbox[1] and x1 <= bbox[2] and y1 <= bbox[3]):
                continue
            if exclude is not None and poly.intersects(exclude):
                continue
            d = line.distance(poly) if line else 0.0
            pts = _footprint_samples(poly)
            dtm = elevation.sample(dtm_paths, pts)
            if np.isnan(dtm).all():
                continue
            inner = poly.buffer(-1.5)  # exterior samples pick up trees and neighbours
            ip = _footprint_samples(inner) if not inner.is_empty and inner.geom_type == "Polygon" else pts
            idtm = elevation.sample(dtm_paths, ip)
            c = (elevation.sample(dsm_paths, ip) - idtm)
            c = c[~np.isnan(c)]
            height = building_height(tags, float(np.percentile(c, 75)) if len(c) else None)
            if near is not None and near.distance(poly) > NEAR_M and height < TALL_M:
                continue
            zone = bool(ring) and not ring.intersects(poly.representative_point()) and d <= NASH_BAND_M and not zoo.contains(poly.representative_point())  # zoo keeps its own style
            fp = orient(Polygon(poly.exterior), 1.0)  # ponytail: exterior only; courtyards are roofed over. Add a holes field to the contract to keep them.
            out.append({"id": f"osm-{wid}" + (f"-{k}" if k else ""), "name": tags.get("name", ""),
                        "footprint": [[round(x, 2), round(y, 2)] for x, y in fp.exterior.coords[:-1]],
                        "base_h": round(float(np.nanmin(dtm)), 3),
                        "height_m": round(height, 2),
                        "style": style_for(tags, overrides, zone)})
    return out
