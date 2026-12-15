"""The greens and tree rows the 1.4 world left bare (owner, 2026-12-14: missing trees are London's biggest realism gap; on the aerials
trees line most routes). Network areas only.

- kind(tags): what a green polygon grows, for the tree fill (street_trees.canopy_nodes), the landcover, scatter's park grid and the
  game's understorey (vegetation.json woods, scrubs, heaths).
- row_nodes: OSM's natural=tree_row lines as natural=tree nodes every ROW_STEP_M, DEDUP_M from every mapped tree (OSM's own and the
  boroughs'), so scatter.trees steps them off roads and walls and out of the ridden lane exactly as OSM's.

Sources: OpenStreetMap (ODbL) for the shapes; the EA LiDAR canopy decides where the trees in them stand (street_trees.crowns)."""
import numpy as np
from shapely import STRtree, points
from shapely.geometry import LineString

from . import osm as osmmod
from .geo import bng_to_wgs84

ROW_STEP_M = 8.0   # a tree row's trees stand this far apart (London's street rows are planted 7-10 m apart)
DEDUP_M = 4.0      # as street_trees.DEDUP_M: a row's tree this near a mapped tree is that tree
PARK = "park"      # scatter's park grid plants these within its band (leisure park/garden, landuse grass)...
OPEN = ("heath", "pitch")   # ...but on this open ground only under LiDAR canopy (Barnes Common's clearings, its cricket ground)


def kind(tags):
    """"wood", "scrub", "heath" (heath, grassland, meadow: open ground), "pitch" (a sports pitch or court: open ground, its own surface),
    "park" (scatter's grid kinds), "green" (commons and village greens: mown grass the grid never fills), "reserve" (a nature reserve:
    a designation; its ground is the other kinds') or None."""
    nat, land, leis = tags.get("natural"), tags.get("landuse"), tags.get("leisure")
    if leis == "pitch":
        return "pitch"
    if nat == "wood" or land == "forest":
        return "wood"
    if nat == "scrub":
        return "scrub"
    if nat in ("heath", "grassland") or land == "meadow":
        return "heath"
    if leis in ("park", "garden") or land == "grass":
        return PARK
    if leis == "common" or land == "village_green":
        return "green"
    return "reserve" if leis == "nature_reserve" else None


def greens(osm):
    """[(kind, polygon)] of the green polygons in osm (any kind but None)."""
    out = []
    for tags, geom, _ in osmmod.polygons(osm):
        k = kind(tags)
        if k:
            out.append((k, geom))
    return out


def polygons_only(osm):
    """osm without its tree rows (lines, not ground): the greenery layer's polygons for the chunks' index."""
    return {"elements": [el for el in osm["elements"] if el.get("tags", {}).get("natural") != "tree_row"]}


def row_nodes(osm, mapped_xy):
    """OSM-shaped natural=tree nodes along the natural=tree_row ways in osm: every ROW_STEP_M from ROW_STEP_M / 2 in (a row shorter
    than that gets one at its middle), DEDUP_M or more from every mapped tree (mapped_xy: [(e, n)]) and from each other (rows drawn
    twice). A row's genus, species, taxon or leaf_type tags go on its trees. Ids are negative, past the boroughs' and the crowns'."""
    pts, tags = [], []
    for el in osm["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or t.get("natural") != "tree_row" or len(el.get("geometry", [])) < 2:
            continue
        line = LineString(osmmod._bng(el["geometry"]))
        at = np.arange(ROW_STEP_M / 2, line.length, ROW_STEP_M) if line.length >= ROW_STEP_M else [line.length / 2]
        keep = {k: t[k] for k in ("genus", "species", "taxon", "leaf_type") if k in t}
        for d in at:
            p = line.interpolate(float(d))
            pts.append((p.x, p.y))
            tags.append(keep)
    if not pts:
        return []
    xy = np.array(pts)
    ok = np.ones(len(xy), bool)
    if len(mapped_xy):
        ok[STRtree(points(np.asarray(mapped_xy, float).reshape(-1, 2))).query(points(xy), predicate="dwithin", distance=DEDUP_M)[0]] = False
    idx = np.flatnonzero(ok)
    p = points(xy[idx])
    earlier = {}
    for i, j in zip(*STRtree(p).query(p, predicate="dwithin", distance=DEDUP_M)):
        if j < i:
            earlier.setdefault(int(i), []).append(int(j))
    taken = set()
    for i in range(len(idx)):   # greedy in row order: two rows drawn over each other keep the first's trees
        if not any(j in taken for j in earlier.get(i, ())):
            taken.add(i)
    kept = [int(idx[i]) for i in sorted(taken)]
    lat, lon = bng_to_wgs84(xy[kept, 0], xy[kept, 1])
    return [{"type": "node", "id": -20_000_000 - k, "lat": round(float(a), 7), "lon": round(float(o), 7),
             "tags": {"natural": "tree", "source": "OSM tree_row", **tags[i]}} for k, (i, a, o) in enumerate(zip(kept, lat, lon))]
