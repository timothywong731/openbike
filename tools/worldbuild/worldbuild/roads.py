import re

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

# Default full widths (m) when OSM has no `width` tag; used for landcover buffers and non-rideable road output.
_DEFAULT_WIDTH = {"motorway": 12, "trunk": 10, "primary": 9, "secondary": 8, "tertiary": 7, "residential": 6,
                  "unclassified": 6, "living_street": 5, "service": 4, "cycleway": 3, "pedestrian": 4}
# Not drawn as roads (footpaths etc.)
NON_ROAD = {"footway", "path", "steps", "bridleway", "corridor", "proposed", "construction", "elevator"}


def underground(tags) -> bool:
    """A way out of sight below ground: a tunnel (not a building passage or a roofed one), or a passage or covered way on a layer below 0.
    A way on layer -1 alone lies open in a cutting the DTM follows (the Piccadilly Underpass ramps, the Regent's Canal towpath): not."""
    tunnel = tags.get("tunnel", "no")
    if tunnel not in ("no", "building_passage", "covered"):
        return True
    m = re.fullmatch(r"\s*(-?\d+)\s*", tags.get("layer", "0"))
    return bool(m) and int(m.group(1)) < 0 and (tunnel != "no" or tags.get("covered", "no") != "no")


def highway_width(tags) -> float:
    m = re.match(r"\s*(\d+(\.\d+)?)", tags.get("width", ""))
    return float(m.group(1)) if m else float(_DEFAULT_WIDTH.get(tags.get("highway"), 5))


def measured_widths(osm, widths):
    """Write an area's measured carriageway widths ([{osm_id, width_m}]) into its OSM ways' tags where OSM has no width, so every
    highway_width() (side streets, landcover, trees, barriers) uses them; OSM's own width tag wins. -> osm."""
    by_id = {w["osm_id"]: w["width_m"] for w in widths}
    for el in osm["elements"]:
        if el.get("type") == "way" and el["id"] in by_id:
            el.setdefault("tags", {}).setdefault("width", str(by_id[el["id"]]))
    return osm


def signed_area(pts) -> float:
    a = np.asarray(pts, dtype=float)
    x, y = a[:, 0], a[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def orient_clockwise(pts):
    """Clockwise viewed north-up (e right, n up): negative shoelace area."""
    pts = list(pts)
    return pts[::-1] if signed_area(pts) > 0 else pts


def chain_loop(ways):
    """Join ways (lists of (e,n), any direction) into one closed loop; last point != first.
    Planarises the linework and takes the largest enclosed face, so junction spurs and slip-road
    clusters (extra ways meeting the loop) are ignored. Raises ValueError if nothing encloses."""
    faces = list(polygonize(unary_union([LineString(w) for w in ways])))
    if not faces:
        raise ValueError("ways do not form a closed loop")
    return [tuple(p) for p in max(faces, key=lambda f: f.area).exterior.coords[:-1]]


def smooth_loop(pts, r=10.0):
    """Morphological open then close of the loop polygon: removes spurs/bulges narrower than 2r (junction
    slip-road cells) and fills notches, leaving the smooth carriageway. Returns the exterior without the repeat point."""
    g = Polygon(pts).buffer(-r).buffer(r).buffer(r).buffer(-r)
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda x: x.area)
    return [tuple(p) for p in g.simplify(0.2).exterior.coords[:-1]]


def resample(pts, step_m, closed):
    a = np.asarray(list(pts) + ([pts[0]] if closed else []), dtype=float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    total = d[-1]
    n = max(1, round(total / step_m)) if closed else max(1, int(np.ceil(total / step_m - 1e-9)))
    t = np.linspace(0, total, n + (0 if closed else 1), endpoint=not closed)
    return [(float(x), float(y)) for x, y in zip(np.interp(t, d, a[:, 0]), np.interp(t, d, a[:, 1]))]


def rotate_to_nearest(pts, target):
    a = np.asarray(pts, dtype=float)
    i = int(np.argmin(np.hypot(a[:, 0] - target[0], a[:, 1] - target[1])))
    return list(pts[i:]) + list(pts[:i])


def start_near(pts, near):
    """Loop pts rotated to start where they come closest to any of `near` (M1: the Outer Circle starts at York Gate)."""
    a, b = np.asarray(pts), np.asarray(near)
    target = tuple(b[np.argmin(np.hypot(*(a[:, None, :] - b[None, :, :]).transpose(2, 0, 1)).min(axis=0))])
    return rotate_to_nearest(pts, target)
