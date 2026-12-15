"""Facade data for the frontage kit (delivery plan F2): facades.json beside graph.json, read by OpenBike.Core.World.LondonFacadeData.

Per building of the area's chunks, what OSM and the EA LiDAR say about its street front, never invented:
- street: the named street it fronts (its addr:street when that street runs within FRONT_M of the footprint, else the nearest named
  street within FRONT_M);
- levels (building:levels), use (building=*; an OS OpenMap Local plot's is its house type, os_use), listed grade (listed_status / heritage), the Historic England entry (ref:GB:nhle);
- material and colour family from building:material and building:colour (brick, stucco, stone, glass, modern; stock, red, dark,
  white, grey);
- roof: OSM's roof:shape when mapped (mansard, pitched, flat, dome; a gabled or hipped roof is flat, behind its parapet, unless the
  LiDAR ridge stands 1.8 m above the front's eaves), else from the LiDAR: a roof whose top steps up behind the street front's eaves is
  a mansard (or attic) set back from the parapet, one level with them is flat;
- eaves and ridge: the street front's eaves (DSM - DTM in a band just inside the front wall) and the roof's 95th percentile, metres
  above ground; an eaves sample below EAVES_SHARE of the ridge hit a podium, porch, area or the street, not the eaves: unknown (no
  eaves, so no LiDAR roof);
- shop: the trade of its ground floor (food, pub, fashion, books, florist, grocer, shop) from the building's own shop/amenity tags and
  the OSM shop and food nodes inside it (the most common; a tie goes against the pub), and units, how many of those there are.
A building with nothing known beyond its street is listed by street alone. Schema: {attribution, buildings: {id: {...}}, streets: {name:
count}}. Keys are left out when unknown.
"""
import argparse
import colorsys
import json
import re
import tomllib
from collections import Counter
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

from . import buildings as bmod, elevation, osm as osmmod

ROOT = Path(__file__).resolve().parents[1]
FRONT_M = 30.0   # a building fronts a street whose centreline runs within this of its footprint
SHOP_SELECTORS = ['node["shop"]', 'node["amenity"~"^(cafe|restaurant|pub|bar|fast_food|ice_cream|bank)$"]']
STREET_HIGHWAYS = {"trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "pedestrian",
                   "trunk_link", "primary_link", "secondary_link", "tertiary_link", "service"}
ATTRIBUTION = ["Facade styles from OpenStreetMap building, roof, shop and listing tags: (c) OpenStreetMap contributors, ODbL",
               "Eaves and ridge heights: contains Environment Agency information (c) Environment Agency and database right, licensed "
               "under the Open Government Licence v3.0"]

MATERIAL = {"brick": "brick", "plaster": "stucco", "stucco": "stucco", "render": "stucco", "stone": "stone", "sandstone": "stone",
            "limestone": "stone", "granite": "stone", "glass": "glass", "concrete": "modern", "panels": "modern", "metal": "modern",
            "steel": "modern", "timber_framing": "tudor", "wood": "tudor"}
# OSM's colour words for buildings. "brown" is how London's stock brick is mapped (CSS brown is a red): words first, then hue.
COLOUR_WORDS = {"brown": "stock", "light_brown": "stock", "lightbrown": "stock", "tan": "stock", "khaki": "stock", "darkkhaki": "stock",
                "yellow": "stock", "beige": "white", "cream": "white", "white": "white", "ivory": "white", "red": "red", "maroon": "red",
                "darkred": "red", "brick": "red", "grey": "grey", "gray": "grey", "lightgrey": "grey", "lightgray": "grey",
                "darkgrey": "grey", "darkgray": "grey", "silver": "grey", "black": "dark", "darkbrown": "dark"}
ROOF = {"mansard": "mansard", "gambrel": "mansard", "double_saltbox": "mansard", "quadruple_saltbox": "mansard", "saltbox": "mansard",
        "gabled": "pitched", "hipped": "pitched", "half-hipped": "pitched", "side_hipped": "pitched", "pyramidal": "pitched",
        "skillion": "pitched", "many": "pitched", "flat": "flat", "dome": "dome", "round": "dome", "onion": "dome", "curved": "dome"}
STEP_RISE_M, FLAT_RISE_M = 1.8, 0.8   # LiDAR: a roof top this far above the street front's eaves is set back (mansard); within this, flat
# A London street front's eaves stand at least this share of the building's LiDAR height (a mansard or attic adds two storeys at
# most): lower, the sample hit a podium (Carlton House Terrace's colonnade, 4.4 m of 28.6), a porch or the street, not the eaves.
EAVES_SHARE = .4
# Only OSM's pubs get a pub front (0.17: a hotel's bar made a row of taverns); a bar is a cafe-bar, an off-licence (wine, alcohol) a shop.
TRADES = (("food", {"cafe", "restaurant", "fast_food", "ice_cream", "bakery", "pastry", "confectionery", "deli", "coffee", "tea",
                    "chocolate", "bar"}),
          ("pub", {"pub"}),
          ("fashion", {"clothes", "shoes", "jewelry", "boutique", "bag", "fashion_accessories", "tailor", "watches", "fabric",
                       "cosmetics", "perfumery", "beauty", "hairdresser", "optician"}),
          ("books", {"books", "newsagent", "stationery", "art", "gift", "music", "musical_instrument", "antiques", "frame", "games",
                     "toys", "video_games", "collector"}),
          ("florist", {"florist", "garden_centre"}),
          ("grocer", {"convenience", "supermarket", "greengrocer", "butcher", "seafood", "cheese", "farm", "health_food", "spices"}))


def material(tags):
    """building:material's family, or None."""
    first = tags.get("building:material", "").split(";")[0].strip().lower()
    return MATERIAL.get(first)


def _rgb(value):
    v = value.strip().lower()
    if re.fullmatch(r"#?[0-9a-f]{6}", v):
        v = v.lstrip("#")
        return tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return None


def colour(tags):
    """building:colour's family (stock, red, dark, white, grey), or None."""
    v = tags.get("building:colour", "").strip().lower()
    if v in COLOUR_WORDS:
        return COLOUR_WORDS[v]
    rgb = _rgb(v)
    if rgb is None:
        return None
    h, s, val = colorsys.rgb_to_hsv(*rgb)
    if val > .72 and s < .25:
        return "white"
    if s < .16:
        return "grey" if val > .3 else "dark"
    if val < .38:
        return "dark"
    hue = h * 360
    return "red" if hue < 20 or hue > 330 else "stock" if hue < 65 else None


def roof(tags, eaves, top, ridge=None):
    """OSM's roof:shape when mapped, else the LiDAR: a roof that steps up behind the street front (its top above the front's eaves) is
    a mansard or attic set back from a parapet; one level with the front is flat; else None (the LiDAR does not say). A mapped gabled
    or hipped (pitched) roof is a parapet from the street ("flat": London's Georgian and Victorian roofs sit behind parapets) unless
    the LiDAR ridge stands STEP_RISE_M or more above the front's eaves (M12)."""
    shape = ROOF.get(tags.get("roof:shape", "").strip().lower())
    if shape == "pitched":
        return "pitched" if eaves is not None and ridge is not None and ridge - eaves >= STEP_RISE_M else "flat"
    if shape:
        return shape
    if eaves is None or top is None:
        return None
    rise = top - eaves
    return "mansard" if rise >= STEP_RISE_M else "flat" if abs(rise) <= FLAT_RISE_M else None


def trade(tags):
    """The ground floor's trade from a shop/amenity tag set, or None."""
    for key in ("amenity", "shop", "craft", "cuisine"):
        v = tags.get(key, "").split(";")[0].strip().lower()
        if not v or v in ("vacant", "no"):
            continue
        for name, values in TRADES:
            if v in values:
                return name
        if key == "shop":
            return "shop"
    return None


def main_trade(trades):
    """A building's trade from its own and its shop nodes': the most common; a tie goes against the pub, so a pub front is one only
    a pub's own building, or a block mostly of pubs, wears on every unit."""
    counts = Counter(trades)
    return max(counts, key=lambda t: (counts[t], t != "pub"))


def grade(tags):
    """The listing grade (I, II*, II) from listed_status or heritage, or None."""
    s = tags.get("listed_status", "").replace("Grade", "").strip()
    if s in ("I", "II*", "II"):
        return s
    return {"1": "I", "2": "II"}.get(tags.get("heritage", ""))


def _grid(area, step=.5):
    """Sample points on a step grid inside a shapely area (empty for none)."""
    if area.is_empty:
        return np.empty((0, 2))
    x0, y0, x1, y1 = area.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step))
    xs, ys = xs.ravel(), ys.ravel()
    inside = contains_xy(area, xs, ys)
    return np.column_stack([xs[inside], ys[inside]])


def _rise(pts, dtm, dsm):
    if not len(pts):
        return np.empty(0)
    r = elevation.sample(dsm, pts) - elevation.sample(dtm, pts)
    return r[~np.isnan(r)]


def front_edge(poly, street):
    """The footprint's edge (3 m or longer) nearest the street's centreline, as a LineString, or None."""
    ring = list(poly.exterior.coords)
    edges = [LineString([a, b]) for a, b in zip(ring, ring[1:]) if Point(a).distance(Point(b)) >= 3]
    return min(edges, key=lambda e: street.distance(e.interpolate(.5, normalized=True)), default=None)


def heights(poly, front, dtm, dsm):
    """(eaves, top, ridge), metres above ground from DSM - DTM: the street front's eaves (the median of a band 0.5-2 m inside the
    front edge), the roof's top behind it (the median more than 3.5 m back, 1.5 m in from the other walls) and its ridge (95th
    percentile over the footprint, 1.5 m in from its edge). Without a front edge: (25th percentile, None, ridge). Eaves below
    EAVES_SHARE of the ridge: (None, None, ridge). Nones off the LiDAR."""
    inner = poly.buffer(-1.5)
    inner = inner if not inner.is_empty and inner.geom_type == "Polygon" else poly
    whole = _rise(bmod._footprint_samples(inner), dtm, dsm)
    if len(whole) < 3:
        return None, None, None
    ridge = round(float(np.percentile(whole, 95)), 1)
    band = [] if front is None else _rise(_grid(poly.intersection(front.buffer(2.0, cap_style="flat")).difference(front.buffer(.5))),
                                          dtm, dsm)
    eaves = round(float(np.median(band)), 1) if len(band) >= 3 else round(float(np.percentile(whole, 25)), 1)
    if eaves < EAVES_SHARE * ridge:
        return None, None, ridge
    back = [] if front is None else _rise(_grid(inner.difference(front.buffer(3.5))), dtm, dsm)
    top = round(float(np.median(back)), 1) if len(back) >= 3 else None
    return eaves, top, max(ridge, eaves)


def streets(lines):
    """[(name, LineString)] of the named streets among OSM highway lines [(tags, pts, id)]."""
    return [(t["name"], LineString(p)) for t, p, _ in lines
            if t.get("name") and t.get("highway") in STREET_HIGHWAYS and len(p) > 1]


def fronting(poly, tags, named, tree):
    """(street name, its centreline) the building fronts: its addr:street when within FRONT_M, else the nearest named street within
    FRONT_M; (None, None) when none is."""
    near = [(named[i][1].distance(poly), named[i][0], named[i][1]) for i in tree.query(poly.buffer(FRONT_M))]
    near = sorted([x for x in near if x[0] <= FRONT_M], key=lambda x: x[0])
    if not near:
        return None, None
    addr = tags.get("addr:street")
    pick = next((x for x in near if x[1] == addr), near[0]) if addr else near[0]
    return pick[1], pick[2]


HOUSE_H_M, SEMI_M2, SHOP_NEAR_M = 12.0, 300.0, 40.0


def os_use(bid, poly, height_m, plots, shops_near):
    """An OS OpenMap Local plot's house type, which OSM would tag (os_buildings: OS gives none), or None: one of several plots cut
    from a long block is a terrace; a house-sized building on its own a semi (OS draws a semi-detached pair as one); none over
    HOUSE_H_M (flats), none with an OSM shop or cafe within SHOP_NEAR_M (a high street's parade keeps the shop rules)."""
    if not bid.startswith("os-") or shops_near or height_m > HOUSE_H_M:
        return None
    if plots > 1:
        return "terrace"
    return "semidetached_house" if poly.area <= SEMI_M2 else None


def build(chunk_buildings, features, roads, shops, dtm, dsm):
    """facades.json's dict for chunk_buildings [{id, footprint}], from the OSM features (building ways), roads (highway ways) and
    shop/food nodes, and the LiDAR rasters."""
    tags_by_id = {f"osm-{el['id']}": el.get("tags", {}) for el in features.get("elements", []) if "building" in el.get("tags", {})}
    named = streets(osmmod.lines(roads))
    tree = STRtree([g for _, g in named])
    nodes = [(Point(osmmod._bng([{"lat": el["lat"], "lon": el["lon"]}])[0]), el.get("tags", {}))
             for el in shops.get("elements", []) if el["type"] == "node"]
    node_tree = STRtree([p for p, _ in nodes]) if nodes else None
    out, per_street = {}, Counter()
    blocks = Counter(b["id"].rsplit("-", 1)[0] for b in chunk_buildings if b["id"].startswith("os-"))
    for b in chunk_buildings:
        poly = Polygon(b["footprint"])
        if not poly.is_valid or poly.area < 1:
            continue
        tags = tags_by_id.get(b["id"].split("-")[0] + "-" + b["id"].split("-")[1], {})
        rec = {}
        street, line = fronting(poly, tags, named, tree)
        # The retail parade on the A4020 shares a name with the ceremonial road by the Palace.
        if street == "The Mall" and poly.centroid.x < 519000:
            street = "The Mall (Ealing)"
        if street:
            rec["street"] = street
            per_street[street] += 1
        near = node_tree is not None and len(node_tree.query(poly, predicate="dwithin", distance=SHOP_NEAR_M)) > 0
        use = os_use(b["id"], poly, b.get("height_m", 0.0), blocks[b["id"].rsplit("-", 1)[0]], near)
        if use:
            tags = {**tags, "building": use}
        lv = bmod._num(tags.get("building:levels", ""))
        if lv:
            rec["levels"] = int(round(lv))
        for key, value in (("use", tags.get("building")), ("material", material(tags)), ("colour", colour(tags)),
                           ("grade", grade(tags)), ("nhle", tags.get("ref:GB:nhle"))):
            if value and value != "yes":
                rec[key] = value
        eaves, top, ridge = heights(poly, front_edge(poly, line) if line else None, dtm, dsm) if dtm and dsm else (None,) * 3
        if eaves is not None:
            rec["eaves"] = eaves
        if ridge is not None:
            rec["ridge"] = ridge
        r = roof(tags, eaves, top, ridge)
        if r:
            rec["roof"] = r
        trades = [t for t in [trade(tags)] if t]
        if node_tree is not None:
            trades += [t for t in (trade(nodes[i][1]) for i in node_tree.query(poly, predicate="contains")) if t]
        if trades:
            rec["shop"] = main_trade(trades)
            rec["units"] = len(trades)
        if rec:
            out[b["id"]] = rec
    return {"attribution": ATTRIBUTION, "buildings": out, "streets": dict(per_street.most_common())}


def run(area, out_dir, raw=None):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    cfg = tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    blds = []
    for d in sorted((out_dir / "chunks").glob("*/world.json")):
        blds += json.loads(d.read_text(encoding="utf-8"))["buildings"]
    features = osmmod.fetch_area(area, extent, raw, "_features", osmmod.FEATURE_QUERY)
    roads = osmmod.fetch_area(area, extent, raw)
    shops = osmmod.fetch_area(area, extent, raw, "_shops", SHOP_SELECTORS)
    dtm = sorted(str(p) for p in (ROOT / cfg["lidar"]["dtm"]).parent.glob("*.tif"))
    dsm = sorted(str(p) for p in (ROOT / cfg["lidar"]["dsm"]).parent.glob("*.tif"))
    d = build(blds, features, roads, shops, dtm, dsm)
    p = out_dir / "facades.json"
    p.write_text(json.dumps(d, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['buildings'])} of {len(blds)} buildings, streets {list(d['streets'].items())[:12]}")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write facades.json beside an area's graph.json (needs its chunks, the cached OSM and LiDAR)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
