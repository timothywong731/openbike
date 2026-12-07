"""python -m worldbuild.parkkit london_p1 --out ../../game/world_data/london_p1  (run from tools/worldbuild)

park_kit.json beside graph.json: where OSM puts the park and street kit of delivery plan D P2 (read by OpenBike.Core.World.ParkKitData,
placed by the game's ParkKitDressing). One list, `items: [{kind, e, n, fe, fn, w, d, replaces?, osm}]`, BNG metres (2 dp):
  kind      kiosk     amenity=cafe/kiosk/ice_cream (or shop=kiosk/ice_cream) inside a park, a node or a building up to KIOSK_M2
            pavilion  the same, a building of KIOSK_M2-PAVILION_M2 (bigger cafes keep their extruded building)
            hut       building=hut/shed/kiosk inside a park, up to HUT_M2
            cabmen    a cabmen's shelter (name ~ "Cabmen"), anywhere
            k2, k6    amenity=telephone with booth=K2 / K6 (the modern booths are not drawn)
            bandstand leisure=bandstand
            drinking  amenity=drinking_water outside buildings
            fountain  amenity=fountain outside buildings, a node or a basin up to FOUNTAIN_M2, free-standing: never Trafalgar Square's
                      (M11 builds them), nor one in a water polygon or mapped as water itself (the water is drawn), nor a named,
                      wikidata, historic or memorial one (a statue fountain, the statues' track), nor an area filling under BASIN_FILL of
                      its minimum rectangle (a water wall or channel, not a basin)
  fe, fn    the unit direction the front faces: toward the nearest path or road within FACE_M, else the footprint's long side's normal
  w, d      the footprint's minimum rectangle, w across the front and d deep (the front squared to its side nearest the path), or 0
  replaces  the world.json building id ("osm-<way>") the model stands in for: the game leaves that extrusion out, and e, n are its
            footprint's centre (a cafe node mapped inside its building moves there)
A kiosk, pavilion or hut footprint longer than its model stretches (MAX_W, a pavilion over MAX_ASPECT) keeps its own building. Only
items inside the area's chunks are kept (the game has no ground elsewhere), but the cabmen's shelters all are: london_p1 has none
inside its chunks (the nearest, Grosvenor Gardens, is 0.5 km from Constitution Hill), so they stand once the network reaches them. One extra Overpass query, cached as
data/raw/osm_<area>_parkkit.json; parks, paths and buildings come from build_area's caches. Optional for the game: without it no park kit
stands. (c) OpenStreetMap contributors, ODbL."""
import argparse
import json
import math
import tomllib
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree

from . import osm as osmmod

ROOT = Path(__file__).resolve().parents[1]
QUERY = ['nwr["amenity"~"^(cafe|kiosk|ice_cream)$"]', 'nwr["shop"~"^(kiosk|ice_cream)$"]', 'way["building"~"^(hut|shed|kiosk)$"]',
         'nwr["name"~"[Cc]abmen"]', 'nwr["amenity"="telephone"]', 'nwr["leisure"="bandstand"]',
         'nwr["amenity"~"^(drinking_water|fountain)$"]']
ATTRIBUTION = ["Park and street kit positions (c) OpenStreetMap contributors, ODbL"]
KIOSK_M2, PAVILION_M2, HUT_M2, FOUNTAIN_M2 = 40, 220, 60, 160
MAX_W = {"kiosk": 8, "pavilion": 20, "hut": 9}   # the longest footprint a model stretches over (ParkKit.Fit clamps at 2x)
MAX_ASPECT = 2.6
BASIN_FILL = 0.6           # a round basin fills pi/4 of its rectangle, a crescent wall far less
STATUE_KEYS = ("name", "wikidata", "historic", "memorial")
PARK_M2 = 5_000            # leisure=park shapes smaller than this are squares, not parks
FACE_M = 40                # a front turns to the nearest path or road this close
TRAFALGAR = (529938, 180400, 530065, 180546)   # the whole square (its fountains, by the column, are M11's; InMonument's box is the terrace)
CAFE = {"cafe", "kiosk", "ice_cream"}
BOOTHS = {"K2": "k2", "K6": "k6"}


def _r(v):
    return round(float(v), 2)


def _shape(el):
    """A closed way's polygon, an open way's or a node's point; None for anything else (relations)."""
    if el["type"] == "node":
        return Point(osmmod._bng([el])[0])
    geom = el.get("geometry") or []
    if el["type"] != "way" or not geom:
        return None
    pts = osmmod._bng(geom)
    if len(geom) >= 4 and geom[0] == geom[-1]:
        return Polygon(pts)
    return LineString(pts).centroid if len(pts) >= 2 else Point(pts[0])


def rectangle(poly):
    """(w, d, (ae, an)) of a footprint's minimum rotated rectangle: long side w, short side d, the long side's unit direction."""
    pts = list(poly.minimum_rotated_rectangle.exterior.coords)
    sides = [(pts[0], pts[1]), (pts[1], pts[2])]
    lens = [math.dist(a, b) for a, b in sides]
    k = 0 if lens[0] >= lens[1] else 1
    (a, b), w = sides[k], lens[k]
    return w, lens[1 - k], ((b[0] - a[0]) / max(w, 1e-9), (b[1] - a[1]) / max(w, 1e-9))


def kind_of(tags, area_m2, in_park, w=0, d=0):
    """The kit model an OSM feature stands for, or None to leave it out. area_m2, w, d: its footprint (0 for a point); a footprint too
    long for the model to stretch over (MAX_W, or a pavilion over MAX_ASPECT) keeps its own building."""
    if "cabmen" in tags.get("name", "").lower():
        return "cabmen"
    if tags.get("leisure") == "bandstand":
        return "bandstand"
    if tags.get("amenity") == "telephone":
        return BOOTHS.get(tags.get("booth", ""))
    if tags.get("amenity") == "drinking_water":
        return "drinking"
    if tags.get("amenity") == "fountain":
        return "fountain" if area_m2 <= FOUNTAIN_M2 else None
    if not in_park:
        return None
    kind = None
    if tags.get("amenity") in CAFE or tags.get("shop") in ("kiosk", "ice_cream"):
        kind = "kiosk" if area_m2 <= KIOSK_M2 else "pavilion" if area_m2 <= PAVILION_M2 else None
    elif tags.get("building") in ("hut", "shed", "kiosk"):
        kind = "hut" if area_m2 <= HUT_M2 else None
    if kind and (w > MAX_W[kind] or kind == "pavilion" and w > MAX_ASPECT * d):
        return None
    return kind


def facing(at, paths, axis=None):
    """The unit (fe, fn) from point at toward the nearest path line within FACE_M (paths: (STRtree, lines)), else the normal of the
    footprint's long side (axis), else north."""
    tree, lines = paths
    if lines:
        near = [lines[i] for i in tree.query(at.buffer(FACE_M))]
        if near:
            line = min(near, key=at.distance)
            p = line.interpolate(line.project(at))
            de, dn = p.x - at.x, p.y - at.y
            if at.distance(line) <= FACE_M and math.hypot(de, dn) > 0.05:
                return de / math.hypot(de, dn), dn / math.hypot(de, dn)
    if axis:
        return -axis[1], axis[0]
    return 0.0, 1.0


def free_standing(tags, shape, in_water):
    """Is this amenity=fountain one the stock stone basin stands for? Not in water or mapped as water, not a statue fountain, not a wall."""
    if tags.get("natural") == "water" or any(k in tags for k in STATUE_KEYS) or in_water(shape.centroid):
        return False
    return shape.geom_type != "Polygon" or shape.area >= BASIN_FILL * shape.minimum_rotated_rectangle.area


def build(kit, parks, buildings, paths, chunks, water=()):
    """kit: the park-kit Overpass JSON; parks: shapely park polygons; buildings: [(world id, polygon)]; paths: [LineString] the fronts
    turn to; chunks: {(e // 500, n // 500)} the area's chunk keys; water: the drawn water polygons (natural=water). Returns
    park_kit.json's dict."""
    park_tree = STRtree(parks) if parks else None
    water_tree = STRtree(water) if water else None
    b_tree = STRtree([p for _, p in buildings]) if buildings else None
    path_index = (STRtree(paths), paths) if paths else (None, [])
    items = []

    def building_at(pt):
        hits = [buildings[i] for i in b_tree.query(pt)] if b_tree is not None else []
        return next((b for b in hits if b[1].contains(pt)), None)

    def in_park(pt):
        return park_tree is not None and any(parks[i].contains(pt) for i in park_tree.query(pt))

    def in_water(pt):
        return water_tree is not None and any(water[i].contains(pt) for i in water_tree.query(pt))

    for el in kit["elements"]:
        tags = el.get("tags", {})
        shape = _shape(el)
        if shape is None or shape.is_empty:
            continue
        at = centre = shape.centroid   # at: where OSM puts the feature (the park test); centre: where its model stands
        if tags.get("amenity") == "fountain" and (box(*TRAFALGAR).contains(at) or not free_standing(tags, shape, in_water)):
            continue
        poly = shape if shape.geom_type == "Polygon" else None
        replaces, footprint = None, None
        if poly is not None and "building" in tags:
            replaces, footprint = f"osm-{el['id']}", poly
        elif poly is not None and tags.get("amenity") == "fountain":
            footprint = poly   # a mapped basin: its size, no building to stand in for
        else:   # a point, or an area that is no building (a cafe's terrace): where it is, and the building there if any
            host = building_at(at)
            if host is not None:   # indoor taps and fountains stay out; a cafe or kiosk may be its building
                if tags.get("amenity") in ("drinking_water", "fountain", "telephone"):
                    continue
                replaces, footprint = host
                centre = footprint.centroid   # the model fills the building it stands in for, not the node's spot in it
        cabmen = "cabmen" in tags.get("name", "").lower()
        if (int(centre.x // 500), int(centre.y // 500)) not in chunks and not cabmen:   # a shelter waits for the network to reach it
            continue
        w, d, axis = rectangle(footprint) if footprint is not None else (0, 0, None)
        kind = kind_of(tags, footprint.area if footprint is not None else 0, in_park(at), w, d)
        if kind is None:
            continue
        if kind in ("drinking", "k2", "k6"):   # small: a point, and whatever footprint it sits in stays
            replaces, w, d = None, 0, 0
        fe, fn = facing(centre, path_index, axis)
        if axis and w:   # a footprint: square the front to the side nearest that way, w across it and d deep
            normals = [(-axis[1], axis[0]), (axis[1], -axis[0]), axis, (-axis[0], -axis[1])]
            k = max(range(4), key=lambda i: normals[i][0] * fe + normals[i][1] * fn)
            fe, fn = normals[k]
            if k >= 2:
                w, d = d, w
        item = {"kind": kind, "e": _r(centre.x), "n": _r(centre.y), "fe": round(fe, 4), "fn": round(fn, 4), "w": _r(w), "d": _r(d),
                "osm": f"{el['type']}/{el['id']}"}
        if replaces:
            item["replaces"] = replaces
        items.append(item)
    out, taken = [], set()   # one model per building: a cafe node and its kiosk building both name it; the first is kept
    for it in items:
        if it.get("replaces") and it["replaces"] in taken:
            continue
        taken.add(it.get("replaces"))
        out.append(it)
    return {"attribution": ATTRIBUTION, "items": out}


def water_of(base):
    return [p for t, g, _ in osmmod.polygons(base) if t.get("natural") == "water" for p in getattr(g, "geoms", [g])]


def parks_of(base):
    return [g for t, g, _ in osmmod.polygons(base) if t.get("leisure") == "park" and g.area >= PARK_M2]


def buildings_of(feats):
    return [(f"osm-{i}", g) for t, g, i in osmmod.polygons(feats) if "building" in t and g.geom_type == "Polygon" and g.is_valid]


def paths_of(base):
    return [LineString(pts) for _, pts, _ in osmmod.lines(base) if len(pts) >= 2]


def run(area, out_dir, raw=None):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    bbox = tuple(tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))["bbox_bng"])
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    chunks = {(c["e0"] // 500, c["n0"] // 500) for c in ix["chunks"]}
    base = osmmod.fetch(bbox, raw / f"osm_{area}.json")
    feats = osmmod.fetch(bbox, raw / f"osm_{area}_features.json", osmmod.FEATURE_QUERY)
    kit = osmmod.fetch(bbox, raw / f"osm_{area}_parkkit.json", QUERY)
    d = build(kit, parks_of(base), buildings_of(feats), paths_of(base), chunks, water_of(base))
    p = out_dir / "park_kit.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    kinds = {}
    for it in d["items"]:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['items'])} items {dict(sorted(kinds.items()))}, "
          f"{sum('replaces' in it for it in d['items'])} replace a building")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write park_kit.json beside an area's graph.json (needs the cached OSM)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
