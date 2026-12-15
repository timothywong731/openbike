"""London's local-authority street trees: the fallback where OpenStreetMap maps few (owner, 2026-12-14: Chiswick High Road, King
Street and Hammersmith are lined with trees the game didn't draw).

Source: the London Datastore's "Local Authority Maintained Trees" (Greater London Authority, collated from the 32 boroughs and TfL),
Public_Realm_tree_list_2025_November.csv: https://data.london.gov.uk/dataset/local-authority-maintained-trees
cached as data/raw/london_trees/Borough_tree_list_2025Nov.csv (gitignored; fetch() downloads it once). Licence: Open Government
Licence v3.0.

Only street and grounds trees (`location` Highways or Other; parks keep scatter's grid) within NEAR_M of the network are taken, and OSM wins: a borough tree within DEDUP_M of an OSM tree is that tree. The rest become OSM-shaped natural=tree nodes (with
their genus), so scatter.trees steps them off roads and walls, and keeps them out of the ridden lane, exactly as OSM's.
"""
import csv
from pathlib import Path

import numpy as np
from shapely import STRtree, points

from . import net
from .geo import wgs84_to_bng

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "raw" / "london_trees" / "Borough_tree_list_2025Nov.csv"
URL = "https://data.london.gov.uk/download/2r45m/e62a6a1f-390d-4193-ae32-3aabd9846f36/Borough_tree_list_2025Nov.csv"
ATTRIBUTION = "Street trees: London Datastore, Local Authority Maintained Trees (Greater London Authority), Open Government Licence v3.0"
NEAR_M = 60.0     # as scatter's park grid: a tree further from the network stands behind the frontage
LOCATIONS = {"Highways", "Other"}   # street trees, and the estates' and grounds' trees; parks keep scatter's grid
DEDUP_M = 4.0     # a borough tree this near an OSM tree is that tree (the two surveys differ by a metre or two; street trees stand 8 m+ apart)


def fetch(path=CSV):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(net.request("GET", URL, timeout=600).content)
        tmp.replace(path)
    return path


def read(path=CSV):
    """[(lat, lon, genus or "")] of the highway and other non-park trees with a location."""
    out = []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            if row["location"] in LOCATIONS and row["lat"] and row["lon"]:
                out.append((float(row["lat"]), float(row["lon"]), row["taxon_genus"].strip().lower()))
    return out


def nodes(osm, network, path=None):
    """OSM-shaped natural=tree nodes for the borough trees within NEAR_M of `network` (a shapely geometry) and DEDUP_M or more from
    every OSM tree in `osm`. Ids are negative, so they never meet an OSM node's."""
    rows = read(path or fetch())
    if not rows:
        return []
    lat, lon = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
    e, n = wgs84_to_bng(lat, lon)
    x0, y0, x1, y1 = network.bounds
    box_ = (e > x0 - NEAR_M) & (e < x1 + NEAR_M) & (n > y0 - NEAR_M) & (n < y1 + NEAR_M)
    idx = np.flatnonzero(box_)
    pts = points(e[idx], n[idx])
    near = STRtree(pts).query(network, predicate="dwithin", distance=NEAR_M)
    idx, pts = idx[near], pts[near]
    osm_trees = [el for el in osm["elements"] if el["type"] == "node" and el.get("tags", {}).get("natural") == "tree"]
    if osm_trees:
        oe, on = wgs84_to_bng(np.array([t["lat"] for t in osm_trees]), np.array([t["lon"] for t in osm_trees]))
        twin = STRtree(points(oe, on)).query(pts, predicate="dwithin", distance=DEDUP_M)[0]
        keep = np.setdiff1d(np.arange(len(idx)), twin)
        idx = idx[keep]
    out = []
    for k in sorted(idx.tolist()):
        tags = {"natural": "tree", "source": "London Datastore"}
        if rows[k][2].isalpha():
            tags["genus"] = rows[k][2].capitalize()
        out.append({"type": "node", "id": -(k + 1), "lat": rows[k][0], "lon": rows[k][1], "tags": tags})
    return out


# Garden trees: no open dataset maps the trees in private gardens and grounds, but the EA LiDAR sees their crowns. A crown is a
# local maximum of DSM - DTM over CROWN_TOP_M, the highest within SPACING_M, with CROWN_CELLS or more 1 m cells over 3 m round it
# (a lamp post or a bus has no crown that wide), within NEAR_M of the network. It stands off every building (CLEAR_M: a roof
# isn't a crown), park, garden, grass, wood and water (scatter plants those), road (RIDE_M of a ridden road, a side street's
# ribbon: a crown over a street is a street tree, which OSM or the boroughs map) and DEDUP_M from every mapped tree.
CROWN_TOP_M, SPACING_M, CROWN_CELLS, CLEAR_M, RIDE_M = 5.0, 9, 13, 1.5, 6.0
ATTRIBUTION_CANOPY = "Garden trees from Environment Agency LiDAR canopy (Open Government Licence v3.0)"


def crowns(chm, e0, n1):
    """[(e, n)] of the crowns in a 1 m canopy height grid (row 0 at northing n1, column 0 at easting e0; NaN where unknown)."""
    from numpy.lib.stride_tricks import sliding_window_view
    h = np.nan_to_num(chm, nan=0.0)
    r = SPACING_M // 2
    top = sliding_window_view(np.pad(h, r, constant_values=0), (SPACING_M, SPACING_M)).max(axis=(2, 3))
    wide = sliding_window_view(np.pad(h >= 3.0, 2, constant_values=False), (5, 5)).sum(axis=(2, 3))
    rows, cols = np.nonzero((h >= CROWN_TOP_M) & (h >= top) & (wide >= CROWN_CELLS))
    keep, seen = [], set()
    for i, j in zip(rows.tolist(), cols.tolist()):   # a flat-topped crown has several equal maxima: the first in each window
        k = (i // SPACING_M, j // SPACING_M)
        if k not in seen:
            seen.add(k)
            keep.append((e0 + j + .5, n1 - i - .5))
    return keep


def canopy_nodes(c, lidar_dir, mapped_xy):
    """OSM-shaped natural=tree nodes for the garden crowns in the chunks of c (build_area's shared data, after the buildings are
    placed), off everything listed above. mapped_xy: [(e, n)] of the OSM and borough trees."""
    import rasterio
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    from . import osm as osmmod, roads
    from .geo import bng_to_wgs84
    lidar_dir = Path(lidar_dir)
    walls = [Polygon(b["footprint"]).buffer(CLEAR_M) for bs, ar in c["built"].values() for b in bs + ar]
    els = [el for el, _ in c["index"] if el["type"] != "node"]
    green = [g for t, g, _ in osmmod.polygons({"elements": els}) if t.get("leisure") in ("park", "garden")
             or t.get("landuse") == "grass" or t.get("natural") in ("wood", "scrub", "water")]
    blocked = STRtree(walls + [g.buffer(0) for g in green] + [Polygon(w["polygon"]).buffer(0) for w in c["water"]]
                      + [LineString(p).buffer(roads.highway_width(t) / 2) for t, p, _ in c["side"] if len(p) >= 2])
    nets = list(getattr(c["net"], "geoms", [c["net"]]))
    mapped = STRtree(points(np.array(mapped_xy).reshape(-1, 2))) if len(mapped_xy) else None
    xy = []
    for cid in sorted(c["built"]):
        cx, cz = map(int, cid.split("_"))
        e0, n0 = cx * 500, cz * 500
        paths = [lidar_dir / k / f"{e0}_{n0}.tif" for k in ("dsm", "dtm")]
        if not all(p.exists() for p in paths):
            continue
        grids = []
        for p in paths:
            with rasterio.open(p) as f:
                g = f.read(1).astype(float)
                g[g < -1e30] = np.nan
                grids.append(g)
        xy += crowns(grids[0] - grids[1], e0, n0 + 500)
    if not xy:
        return []
    pts = points(np.array(xy))
    near = np.zeros(len(xy), bool)
    near[STRtree(pts).query(nets, predicate="dwithin", distance=NEAR_M)[1]] = True
    ride = STRtree(pts).query(nets, predicate="dwithin", distance=RIDE_M)[1]
    near[ride] = False
    near[blocked.query(pts, predicate="intersects")[0]] = False
    if mapped is not None:
        near[mapped.query(pts, predicate="dwithin", distance=DEDUP_M)[0]] = False
    keep = np.flatnonzero(near)
    lat, lon = bng_to_wgs84(np.array([xy[k][0] for k in keep]), np.array([xy[k][1] for k in keep]))
    return [{"type": "node", "id": -10_000_000 - k, "lat": round(float(a), 7), "lon": round(float(o), 7),
             "tags": {"natural": "tree", "source": "EA LiDAR canopy"}} for k, a, o in zip(keep.tolist(), lat, lon)]
