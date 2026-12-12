import json
import tomllib
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import linemerge, polygonize, unary_union

from . import net
from .geo import bng_to_wgs84, wgs84_to_bng

URL = "https://overpass-api.de/api/interpreter"
_SELECTORS = ['["natural"~"^(water|wood|scrub)$"]', '["leisure"~"^(park|garden)$"]', '["landuse"="grass"]']


FEATURE_QUERY = ['way["building"]', 'relation["building"]', 'node["natural"="tree"]', 'way["barrier"~"^(fence|railing|wall)$"]',
                 'way["tourism"="zoo"]', 'relation["tourism"="zoo"]']


def fetch(bbox_bng, cache_path, selectors=None) -> dict:
    cache = Path(cache_path)
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    e0, n0, e1, n1 = bbox_bng
    ll = [bng_to_wgs84(e, n) for e in (e0, e1) for n in (n0, n1)]
    bb = f"{min(p[0] for p in ll)},{min(p[1] for p in ll)},{max(p[0] for p in ll)},{max(p[1] for p in ll)}"
    sel = selectors or ['way["highway"]'] + [f"{k}{s}" for k in ("way", "relation") for s in _SELECTORS]
    q = "[out:json][timeout:180];(" + "".join(f"{s}({bb});" for s in sel) + ");out geom;"
    r = net.request("POST", URL, data={"data": q})
    result = r.json()
    if "elements" not in result or result.get("remark"):
        raise RuntimeError(f"Incomplete OSM response for {cache.name}: {result.get('remark', 'missing elements')}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(r.text, encoding="utf-8")
    return result


def fetch_area(area, bbox, raw, layer="", selectors=None):
    """Use the same regional caches for the graph and each scenery pass. First region wins at seams."""
    config = Path(__file__).resolve().parents[1] / "areas" / f"{area}.toml"
    regions = tomllib.loads(config.read_text(encoding="utf-8")).get("osm_regions") if config.exists() else None
    if not regions:
        return fetch(bbox, raw / f"osm_{area}{layer}.json", selectors)
    elements = {}
    for region in regions:
        path = raw / f"osm_{area}{region['suffix']}{layer}.json"
        for el in fetch(region["bbox"], path, selectors)["elements"]:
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
