import json
import tomllib
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import linemerge, polygonize, unary_union

from . import net, pbf as pbfmod
from .geo import bng_to_wgs84, wgs84_to_bng

ROOT = Path(__file__).resolve().parents[1]
URL = "https://overpass-api.de/api/interpreter"
_SELECTORS = ['["natural"~"^(water|wood|scrub)$"]', '["leisure"~"^(park|garden)$"]', '["landuse"="grass"]']
MAIN_QUERY = ['way["highway"]'] + [f"{k}{s}" for k in ("way", "relation") for s in _SELECTORS]


# The greens MAIN_QUERY leaves out (woodland.py): heath, grassland, meadow, forest, commons and village greens, nature reserves (their
# designation only: what grows there comes from the others), and the tree rows OSM draws as lines
_GREENERY = ['["natural"~"^(heath|grassland)$"]', '["landuse"~"^(forest|meadow|village_green)$"]', '["leisure"~"^(common|nature_reserve|pitch)$"]']
GREENERY_QUERY = [f"{k}{s}" for k in ("way", "relation") for s in _GREENERY] + ['way["natural"="tree_row"]']

FEATURE_QUERY = ['way["building"]', 'relation["building"]', 'node["natural"="tree"]', 'way["barrier"~"^(fence|railing|wall)$"]',
                 'way["tourism"="zoo"]', 'relation["tourism"="zoo"]']


def fetch(bbox_bng, cache_path, selectors=None, pbf=None, tiles=None) -> dict:
    """The cached layer, else fetched: from the Geofabrik extract `pbf` when given (pbf.py; within the BNG box, or the 500 m tiles
    [(cx, cz)]), else from Overpass (the lat/lon box round bbox_bng)."""
    cache = Path(cache_path)
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    sel = selectors or MAIN_QUERY
    if pbf:
        if not Path(pbf).exists():
            raise RuntimeError(f"{cache.name} is not cached and {pbf} is missing: download Geofabrik's greater-london-latest.osm.pbf "
                               f"(README, Inputs) to that name")
        result = pbfmod.extract(pbf, sel, pbfmod.Region(bbox=None if tiles is not None else bbox_bng, tiles=tiles))
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix(".part")
        tmp.write_text(json.dumps(result, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        tmp.replace(cache)
        return result
    e0, n0, e1, n1 = bbox_bng
    ll = [bng_to_wgs84(e, n) for e in (e0, e1) for n in (n0, n1)]
    bb = f"{min(p[0] for p in ll)},{min(p[1] for p in ll)},{max(p[0] for p in ll)},{max(p[1] for p in ll)}"
    q = "[out:json][timeout:180];(" + "".join(f"{s}({bb});" for s in sel) + ");out geom;"
    r = net.request("POST", URL, data={"data": q})
    result = r.json()
    if "elements" not in result or result.get("remark"):
        raise RuntimeError(f"Incomplete OSM response for {cache.name}: {result.get('remark', 'missing elements')}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(r.text, encoding="utf-8")
    return result


def config(area):
    path = ROOT / "areas" / f"{area}.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def pbf_path(area):
    """The area's Geofabrik extract (`osm_pbf`, relative to tools/worldbuild), or None."""
    p = config(area).get("osm_pbf")
    return ROOT / p if p else None


def tiles_path(area, region, raw):
    """A `tiles = true` region's 500 m tiles, written by build_area from its routed rides before any layer is read."""
    return raw / f"osm_{area}{region['suffix']}_tiles.json"


def fetch_area(area, bbox, raw, layer="", selectors=None):
    """Use the same regional caches for the graph and each scenery pass. First region wins at seams. A region is a BNG `bbox`, or
    `tiles = true`: the corridor tiles build_area wrote for the area's rides (tiles_path), read from the area's `osm_pbf`."""
    regions = config(area).get("osm_regions")
    pbf = pbf_path(area)
    if not regions:
        return fetch(bbox, raw / f"osm_{area}{layer}.json", selectors, pbf)
    elements = {}
    for region in regions:
        path = raw / f"osm_{area}{region['suffix']}{layer}.json"
        tiles = None
        if region.get("tiles") and not path.exists():
            tp = tiles_path(area, region, raw)
            if not tp.exists():
                raise RuntimeError(f"{tp.name} is missing: run build_area {area} first (it routes the rides and writes their tiles)")
            tiles = json.loads(tp.read_text(encoding="utf-8"))
        for el in fetch(region.get("bbox"), path, selectors, pbf, tiles)["elements"]:
            elements.setdefault((el["type"], el["id"]), el)
    return {"elements": list(elements.values())}


def _bng(geom):
    e, n = wgs84_to_bng(np.array([g["lat"] for g in geom]), np.array([g["lon"] for g in geom]))
    return list(zip(map(float, e), map(float, n)))


def lines(osm):
    """Yield (tags, [(e,n),...], way_id) for highway ways, in BNG."""
    for el in osm["elements"]:
        if el["type"] == "way" and "highway" in el.get("tags", {}):
            yield el["tags"], _bng(el["geometry"]), el["id"]


def _rings(members):
    segs = [LineString(_bng(m["geometry"])) for m in members if len(m.get("geometry", [])) > 1]
    return list(polygonize(linemerge(segs))) if segs else []


def polygons(osm):
    """Yield (tags, shapely geometry, id) for closed ways and multipolygon relations, in BNG."""
    for el in osm["elements"]:
        t = el.get("tags", {})
        if "highway" in t:
            continue
        if el["type"] == "way" and len(el["geometry"]) >= 4 and el["geometry"][0] == el["geometry"][-1]:
            yield t, Polygon(_bng(el["geometry"])), el["id"]
        elif el["type"] == "relation":
            outer = unary_union(_rings([m for m in el["members"] if m["role"] == "outer"]))
            inner = unary_union(_rings([m for m in el["members"] if m["role"] == "inner"]))
            g = outer.difference(inner)
            if not g.is_empty:
                yield t, g, el["id"]
