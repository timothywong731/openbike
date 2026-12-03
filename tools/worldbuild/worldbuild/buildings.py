import re

import numpy as np
from shapely import contains_xy

from . import elevation, osm as osmmod

CIVIC = {"civic", "public", "church", "mosque", "museum"}
MODERN = {"office", "commercial", "retail"}


def _num(v):
    m = re.match(r"\s*(\d+(?:\.\d+)?)", str(v))
    return float(m.group(1)) if m else None


def building_height(tags, dsm_dtm_p90) -> float:
    """OSM height > building:levels*3.2 > DSM-DTM p90 (if plausible, >= 3 m) > 10.0."""
    h = _num(tags.get("height", ""))
    if h:
        return h
    lv = _num(tags.get("building:levels", ""))
    if lv:
        return round(lv * 3.2, 2)
    if dsm_dtm_p90 is not None and dsm_dtm_p90 >= 3.0:  # below 3 m the DSM is just noise/trees
        return float(dsm_dtm_p90)
    return 10.0


def style_for(tags, overrides) -> str:
    for o in overrides:
        if o["osm_name"] in (tags.get("name"), tags.get("addr:street")):  # terraces are often only tagged via addr:street
            return o["style"]
    b = tags.get("building", "yes")
    return "modern" if b in MODERN else "civic" if b in CIVIC else "brick"


def _footprint_samples(poly, step=2.0):
    minx, miny, maxx, maxy = poly.bounds
    xs, ys = np.meshgrid(np.arange(minx, maxx + step, step), np.arange(miny, maxy + step, step))
    inside = contains_xy(poly, xs.ravel(), ys.ravel())
    return np.vstack([np.array(poly.exterior.coords), np.column_stack([xs.ravel()[inside], ys.ravel()[inside]])])


def extract(osm, dtm_paths, dsm_paths, overrides, bbox=None, exclude=None) -> list:
    """Buildings fully inside bbox and not touching `exclude` (e.g. the road buffer)."""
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
            pts = _footprint_samples(poly)
            dtm = elevation.sample(dtm_paths, pts)
            if np.isnan(dtm).all():
                continue
            dsm = elevation.sample(dsm_paths, pts)
            d = (dsm - dtm)[~np.isnan(dsm - dtm)]
            p90 = float(np.percentile(d, 90)) if len(d) else None
            out.append({"id": f"osm-{wid}" + (f"-{k}" if k else ""), "name": tags.get("name", ""),
                        "footprint": [[round(x, 2), round(y, 2)] for x, y in poly.exterior.coords[:-1]],
                        "base_h": round(float(np.nanmin(dtm)), 3),
                        "height_m": round(building_height(tags, p90), 2),
                        "style": style_for(tags, overrides)})
    return out
