"""The street context of every ridden edge (street_furniture.json `street_context`, release 1.4), for the game's furniture rules
(Core StreetRules: R-LAMP, R-BIN, R-CAB, R-POLE, R-EV).

Each edge (graph.json) is sampled every STEP_M along its points, each side; a sample's probe is the strip PROBE_DEEP_M deep behind
the kerb (the edge's half width), PROBE_LONG_M long. Equal neighbouring samples merge into stretches (the schema of
docs/superpowers/specs/2026-12-14-street-furniture-layers.md, section 1.3; Core StreetStretch):
  street_context: {edge id: [{s0, s1, side, frontage, rc, b?, tlrn, cons}, ...]}
  s0, s1    metres along the edge (from -> to), side "l" / "r" of that direction
  frontage  shop (a shop, cafe, pub, bank node in the probe, or a retail / commercial / office building), civic (a church, school,
            hospital, museum, public or government building), industrial (industrial, warehouse), residential (houses, flats, and
            any other building), park (park, garden, grass or wood over PARK_SHARE of the probe), else blank
  rc        road class of the OSM way under the edge there: trunk, primary, secondary, tertiary, residential, service, or path (a
            cycle track, footway or park path the network rides: not in the schema's list, so the rules take their default)
  b         borough code (boroughs.py) a few metres behind that kerb; absent outside every borough
  tlrn      true on a TfL road (highway=trunk, or operator Transport for London)
  cons      true where at least CONS_LISTED Historic England listed entries lie within CONS_M of the probe (a conservation-area
            proxy: OSM maps few conservation areas)
Inputs: the built chunks' buildings (chunks/*/world.json: OSM's and any infill), their OSM tags (the _features cache), the _shops
cache (facades.py's), the main cache's parks and the NHLE listed buildings (data/raw/nhle/listed_buildings_<area>.geojson, optional).
"""
import json
import math
from pathlib import Path

from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from . import osm as osmmod
from .street_furniture import RC, tlrn

ROOT = Path(__file__).resolve().parents[1]
STEP_M = 20.0
PROBE_DEEP_M, PROBE_LONG_M = 25.0, 20.0
PARK_SHARE = 0.4
CONS_M, CONS_LISTED = 50.0, 2
CIVIC = {"church", "chapel", "cathedral", "mosque", "synagogue", "temple", "religious", "civic", "public", "government", "school",
         "university", "college", "hospital", "museum", "library", "townhall", "train_station", "transportation", "fire_station",
         "police", "courthouse", "palace", "castle"}
INDUSTRIAL = {"industrial", "warehouse", "depot", "storage_tank", "service", "manufacture"}
COMMERCIAL = {"retail", "commercial", "office", "supermarket", "kiosk", "shop", "hotel"}
NHLE_ATTRIBUTION = ("Listed buildings: Historic England, National Heritage List for England, (c) Historic England, licensed under the "
                    "Open Government Licence v3.0")


def building_use(tags):
    """frontage class of a building from its OSM tags (none: residential)."""
    b = tags.get("building", "yes")
    if b in CIVIC or tags.get("amenity") in CIVIC:
        return "civic"
    if b in INDUSTRIAL:
        return "industrial"
    if b in COMMERCIAL or "shop" in tags:
        return "shop"
    return "residential"


def built_buildings(out_dir):
    """[(id, Polygon, height_m)] of the built chunks' buildings (OSM's and any infill), as the game draws them."""
    out = []
    for f in sorted((Path(out_dir) / "chunks").glob("*/world.json")):
        for b in json.loads(f.read_text(encoding="utf-8")).get("buildings", []):
            if len(b.get("footprint", [])) >= 3:
                p = Polygon(b["footprint"])
                out.append((b["id"], p if p.is_valid else p.buffer(0), b.get("height_m", 10.0)))
    return out


def osm_tags(features):
    """{"osm-<id>": tags} for the building ways and relations of a features cache."""
    return {f"osm-{el['id']}": el.get("tags", {}) for el in features.get("elements", []) if "building" in el.get("tags", {})}


def _frame(pts, s):
    """(point, bearing) s m along pts."""
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg >= s and seg > 0:
            t = s / seg
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), math.atan2(b[0] - a[0], b[1] - a[1])
        s -= seg
    a, b = pts[-2], pts[-1]
    return b, math.atan2(b[0] - a[0], b[1] - a[1])


def _strip(p, brg, side, near, far, long):
    """The rectangle beside p: from near to far metres to the side (1 left, -1 right) of bearing brg, long metres along it."""
    s, c = math.sin(brg), math.cos(brg)
    lx, ly = -c * side, s * side       # unit to that side
    h = long / 2
    corners = [(p[0] + lx * d + s * a, p[1] + ly * d + c * a) for d, a in ((near, -h), (near, h), (far, h), (far, -h))]
    return Polygon(corners)


def build(graph, roads, boroughs=None, buildings=(), tags=None, shops=(), parks=(), listed=()):
    """{edge id: [{s0, s1, side, frontage, rc, b?, tlrn, cons}]}. roads: [(tags, [(e, n)])] highway ways; buildings: [(id, Polygon,
    height)]; tags: {building id: OSM tags}; shops: [(e, n)]; parks: [Polygon]; listed: [(e, n)]."""
    tags = tags or {}
    rways = [(t, LineString(p)) for t, p in roads if len(p) >= 2]
    rtree = STRtree([g for _, g in rways]) if rways else None
    btree = STRtree([g for _, g, _ in buildings]) if buildings else None
    stree = STRtree([Point(q) for q in shops]) if shops else None
    ptree = STRtree(list(parks)) if parks else None
    ltree = STRtree([Point(q) for q in listed]) if listed else None
    out = {}
    for e in graph["edges"]:
        pts = [(q["e"], q["n"]) for q in e["points"]]
        if len(pts) < 2:
            continue
        half, name = e.get("widthM", 6.0) / 2, e.get("roadName", "")
        L = LineString(pts).length
        rows = []
        n = max(1, round(L / STEP_M))
        for j in range(n):
            s0, s1 = L * j / n, L * (j + 1) / n
            p, brg = _frame(pts, (s0 + s1) / 2)
            pt = Point(p)
            way = None
            if rtree is not None:
                near = [k for k in rtree.query(pt.buffer(half + 6)) if rways[k][1].distance(pt) <= half + 6]
                if near:
                    way = rways[min(near, key=lambda k: (rways[k][0].get("name", "") != name, rways[k][1].distance(pt)))][0]
            hw = (way or {}).get("highway", "").removesuffix("_link")
            rc = RC.get(hw, "path" if way else None)
            red = int(bool(way) and tlrn(way))
            for side, sgn in (("l", 1), ("r", -1)):
                probe = _strip(p, brg, sgn, half, half + PROBE_DEEP_M, PROBE_LONG_M)
                mid = _strip(p, brg, sgn, half + 2, half + 4, 0.1).centroid
                b = boroughs.at(mid.x, mid.y) if boroughs else None
                front = "blank"
                if stree is not None and len(stree.query(probe, predicate="intersects")):
                    front = "shop"
                elif ptree is not None and sum(parks[k].intersection(probe).area for k in ptree.query(probe)) >= PARK_SHARE * probe.area:
                    front = "park"
                elif btree is not None:
                    hits = [(buildings[k][1].intersection(probe).area, buildings[k][0]) for k in btree.query(probe, predicate="intersects")]
                    if hits:
                        front = building_use(tags.get(max(hits)[1], {}))
                cons = 0
                if ltree is not None:
                    c = probe.centroid
                    cons = int(len(ltree.query(c.buffer(CONS_M), predicate="intersects")) >= CONS_LISTED)
                row = [side, front, rc, b, red, cons]
                prev = next((r for r in reversed(rows) if r[2] == side), None)
                if prev is not None and prev[3:] == row[1:] and abs(prev[1] - s0) < 1e-6:
                    prev[1] = s1
                else:
                    rows.append([s0, s1, *row])
        out[e["id"]] = [{"s0": round(r[0], 1), "s1": round(r[1], 1), "side": r[2], "frontage": r[3], "rc": r[4],
                         **({"b": r[5]} if r[5] else {}), "tlrn": bool(r[6]), "cons": bool(r[7])}
                        for r in sorted(rows, key=lambda r: (r[2] != "l", r[0]))]
    return out


def listed_points(raw, area):
    p = Path(raw) / "nhle" / f"listed_buildings_{area}.geojson"
    if not p.exists():
        return []
    d = json.loads(p.read_text(encoding="utf-8"))
    out = []
    for f in d.get("features", []):
        g = f.get("geometry") or {}
        c = g.get("coordinates")
        if g.get("type") == "Point":
            out.append(tuple(c[:2]))
        elif g.get("type") == "MultiPoint" and c:
            out.append(tuple(c[0][:2]))
    return out


def run(area, out_dir, raw, graph, roads_osm, boroughs, buildings=None):
    """The area's street context from its caches and built chunks (street_furniture.run calls it)."""
    from .facades import SHOP_SELECTORS
    raw = Path(raw)
    ix = json.loads((Path(out_dir) / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    feats = osmmod.fetch_area(area, extent, raw, "_features", osmmod.FEATURE_QUERY)
    shops = osmmod.fetch_area(area, extent, raw, "_shops", SHOP_SELECTORS)
    roads = [(t, p) for t, p, _ in osmmod.lines(roads_osm)]
    parks = [g if g.is_valid else g.buffer(0) for t, g, _ in osmmod.polygons(roads_osm)
             if t.get("leisure") in ("park", "garden") or t.get("landuse") == "grass" or t.get("natural") in ("wood", "scrub")]
    clip = box(*extent)
    parks = [g for g in parks if g.intersects(clip)]
    shop_pts = [osmmod._bng([el])[0] for el in shops["elements"] if el["type"] == "node"]
    return build(graph, roads, boroughs, buildings if buildings is not None else built_buildings(out_dir), osm_tags(feats), shop_pts,
                 parks, listed_points(raw, area))
