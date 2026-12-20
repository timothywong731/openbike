import math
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
NASH_BAND_M, NEAR_M, TALL_M, H_MIN, H_MAX = 60.0, 300.0, 50.0, 2.0, 60.0
ARCH_OPENING_M = 8.0  # an arch's clear opening: OSM tags none (Admiralty Arch's openings are about 8 m); never under the road width


def _num(v):
    m = re.match(r"\s*(\d+(?:\.\d+)?)", str(v))
    return float(m.group(1)) if m else None


def building_height(tags, dsm_dtm_p) -> float:
    """OSM height > building:levels*3.2 (both trusted) > DSM-DTM p75 clamped to 2-60 m (an air shaft or a kiosk stands 2.6-3.3 m)
    > 10.0."""
    h = _num(tags.get("height", ""))
    if h:
        return h
    lv = _num(tags.get("building:levels", ""))
    if lv:
        return round(lv * 3.2, 2)
    if dsm_dtm_p is not None and dsm_dtm_p >= H_MIN:  # below 2 m the DSM is just noise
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


def rise(poly, dtm_paths, dsm_paths):
    """(lowest DTM on the footprint, DSM - DTM p75 inside it or None), or None off the DTM."""
    pts = _footprint_samples(poly)
    dtm = elevation.sample(dtm_paths, pts)
    if np.isnan(dtm).all():
        return None
    inner = poly.buffer(-1.5)  # exterior samples pick up trees and neighbours
    ip = _footprint_samples(inner) if not inner.is_empty and inner.geom_type == "Polygon" else pts
    idtm = elevation.sample(dtm_paths, ip)
    c = (elevation.sample(dsm_paths, ip) - idtm)
    c = c[~np.isnan(c)]
    return float(np.nanmin(dtm)), float(np.percentile(c, 75)) if len(c) else None


def _measure(tags, poly, dtm_paths, dsm_paths):
    """(lowest DTM on the footprint, building height), or None off the DTM."""
    r = rise(poly, dtm_paths, dsm_paths)
    return None if r is None else (r[0], building_height(tags, r[1]))


def _drawn(tags):
    """A building the game extrudes: building=no maps an outline that is none (a campus, a site)."""
    return "building" in tags and tags["building"] != "no"


def _footprint(poly):
    fp = orient(Polygon(poly.exterior), 1.0)  # ponytail: exterior only; courtyards are roofed over. Add a holes field to the contract to keep them.
    return [[round(x, 2), round(y, 2)] for x, y in fp.exterior.coords[:-1]]


# OSM way ids that meet the road corridor but are clipped clear of it and kept, not dropped. Opt-in only: clipping
# every grazing building would also bring back footprints that landmark models stand in (Marble Arch, the Quadrant's
# Air Street passage).
CLIPPED_KEEP = frozenset({
    # The eased turn into Gunnersbury Lane cuts the curved corner of the Red Lion & Pineapple.
    # Keep its Acton High Street wall for WestElevation's pub frontage.
    1580241909,
    # Cable Street and Shadwell (palace-limehouse, W5): the OSM centreline runs 2.5-3.5 m from the real faces.
    96563206,     # Cable Street Studios
    192357239,    # Church of St Mary, Cable Street
    443612860, 443612861,   # four-storey flats at Shadwell
    390611693,    # The Ship Apartments
    432379979,    # four-storey flats, Horseferry Road
    390037599,    # six-storey flats, Royal Mint Street
})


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
        if not _drawn(tags):
            continue
        for k, poly in enumerate(getattr(geom, "geoms", [geom])):
            if poly.is_empty or poly.area < 10:
                continue
            x0, y0, x1, y1 = poly.bounds
            if bbox and not (x0 >= bbox[0] and y0 >= bbox[1] and x1 <= bbox[2] and y1 <= bbox[3]):
                continue
            if exclude is not None and poly.intersects(exclude):
                if wid not in CLIPPED_KEEP:
                    continue
                poly = poly.difference(exclude.buffer(.35)).simplify(.08)
                if poly.geom_type != "Polygon" or poly.area < 10:
                    continue
            d = line.distance(poly) if line else 0.0
            m = _measure(tags, poly, dtm_paths, dsm_paths)
            if m is None:
                continue
            base, height = m
            if near is not None and near.distance(poly) > NEAR_M and height < TALL_M:
                continue
            zone = bool(ring) and not ring.intersects(poly.representative_point()) and d <= NASH_BAND_M and not zoo.contains(poly.representative_point())  # zoo keeps its own style
            out.append({"id": f"osm-{wid}" + (f"-{k}" if k else ""), "name": tags.get("name", ""),
                        "footprint": _footprint(poly),
                        "base_h": round(base, 3),
                        "height_m": round(height, 2),
                        "style": style_for(tags, overrides, zone)})
    return out


def _lines_inside(line, poly):
    hit = line.intersection(poly)
    return (g for g in getattr(hit, "geoms", [hit]) if g.geom_type == "LineString" and g.length > 0)


def arches(osm, edges, dtm_paths, dsm_paths, passages=()) -> list:
    """Buildings a network edge runs through (Wellington Arch, Admiralty Arch): extract() never extrudes them (they meet the
    edge corridor); the game builds an arch with an opening over the road instead. edges: [(centreline LineString, width_m)].
    -> [{id, name, footprint, base_h, height_m, e, n, heading_rad, clear_opening_width_m}]: (e, n) is the middle of the
    longest passage through the footprint and heading_rad the edge's bearing there (from -> to, as TrackSample.HeadingRad)."""
    out = []
    for tags, geom, wid in osmmod.polygons(osm):
        if not _drawn(tags):
            continue
        for k, poly in enumerate(getattr(geom, "geoms", [geom])):
            if poly.is_empty or poly.area < 10:
                continue
            runs = [(g, w) for line, w in edges for g in _lines_inside(line, poly)]
            covered = [(line, w) for line, w in passages if line.distance(poly) <= w / 2 + 2]
            if covered:
                runs.extend((g, w) for line, w in covered for g in _lines_inside(line, poly))
            m = _measure(tags, poly, dtm_paths, dsm_paths) if runs else None
            if m is None:
                continue
            run, width = max(runs, key=lambda r: r[0].length)
            mid, (a, b) = run.interpolate(0.5, normalized=True), (run.coords[0], run.coords[-1])
            out.append({"id": f"osm-{wid}" + (f"-{k}" if k else ""), "name": tags.get("name", ""), "footprint": _footprint(poly),
                        "base_h": round(m[0], 3), "height_m": round(m[1], 2), "e": round(mid.x, 2), "n": round(mid.y, 2),
                        "heading_rad": round(math.atan2(b[0] - a[0], b[1] - a[1]), 6),
                        "clear_opening_width_m": max(ARCH_OPENING_M, width)})
            if covered:
                # Include the cycleway bend across both edges at the west portal. Leave room for the tunnel lining.
                cut = unary_union([line.buffer(w / 2 + 1.65) for line, w in covered])
                wings = poly.difference(cut).simplify(.08)
                out[-1]["piers"] = [_footprint(p) for p in getattr(wings, "geoms", [wings])
                                    if p.geom_type == "Polygon" and p.area >= 1]
    return out
