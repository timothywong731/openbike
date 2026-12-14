"""London's local-authority street trees: the fallback where OpenStreetMap maps few (owner, 2026-12-14: Chiswick High Road, King
Street and Hammersmith are lined with trees the game didn't draw).

Source: the London Datastore's "Local Authority Maintained Trees" (Greater London Authority, collated from the 32 boroughs and TfL),
Public_Realm_tree_list_2025_November.csv: https://data.london.gov.uk/dataset/local-authority-maintained-trees
cached as data/raw/london_trees/Borough_tree_list_2025Nov.csv (gitignored; fetch() downloads it once). Licence: Open Government
Licence v3.0.

Only highway trees (`location` Highways: the borough's street trees; parks keep scatter's grid) within NEAR_M of the network are
taken, and OSM wins: a borough tree within DEDUP_M of an OSM tree is that tree. The rest become OSM-shaped natural=tree nodes (with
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
    """[(lat, lon, genus or "")] of the highway trees with a location."""
    out = []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            if row["location"] == "Highways" and row["lat"] and row["lon"]:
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
