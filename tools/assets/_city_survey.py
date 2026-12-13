"""Measure the City of London and Tower Bridge landmarks from open data into tools/assets/city_survey.json (city_landmarks.py reads it).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_city_survey.py

Run by hand with the worldbuild venv (shapely, rasterio, pyproj). Inputs:
- OpenStreetMap (ODbL): the ways and the relation listed below, by id, from the Overpass API (cached in
  tools/worldbuild/data/raw/osm_city_landmarks.json);
- the EA LiDAR 1 m composite DSM and DTM (OGL v3): tools/worldbuild/data/raw/lidar/{dsm,dtm}, missing 500 m tiles fetched with
  worldbuild.lidar.
city_landmarks.py (Blender) reads only the JSON, so it builds without either. Every outline is counter-clockwise, simplified by 0.3 m,
in metres in the landmark's frame (x across, y along its axis; the frame's bearing is the direction of +y); heights are metres OD.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "tools/worldbuild/data/raw"
OUT = Path(__file__).resolve().parent / "city_survey.json"
sys.path.insert(0, str(ROOT / "tools/worldbuild"))

# Tower Bridge (Historic England 1357515 and 1385980): the road ways over it, south to north, the two river piers, the two abutment
# (shore) towers
BRIDGE_ROAD = [153173959, 153173957, 97440715, 153173958, 153173956, 24951423]
BRIDGE_PIERS = [367652791, 367652787]             # south, north
BRIDGE_SHORE = [367654912, 367654296]             # Surrey (south), Middlesex (north)
BRIDGE_OTHER = [934173812]                        # 'Northern Gate', mapped over the Middlesex abutment
# The Tower of London (scheduled monument 1002061): the keep, its stair, the inner and outer curtains and their towers
TOWER_KEEP, TOWER_STAIR = 369135772, 369135775
TOWER_TOWERS = {369135027: "Bell", 369135026: "Beauchamp", 369143424: "Devereux", 369143087: "Flint", 369143068: "Bowyer",
                369142725: "Brick", 369142726: "Martin", 369139029: "Constable", 369139028: "Broad Arrow", 369139030: "Salt",
                369125627: "Lanthorne", 369135029: "Wakefield", 369135025: "Bloody", 59213567: "Byward", 160628252: "Middle",
                370870740: "St Thomas's", 370868075: "Cradle", 370868077: "Well", 370865636: "Develin", 193463786: "Legge's Mount",
                925643342: "Brass Mount"}
TOWER_WALLS = [369135032, 369135044, 369135042, 369139035, 369139034, 369139031, 369142729, 369142727, 369143069, 369143089,
               369143427, 369143426, 369135035, 936720730, 936720732, 370868090, 370870742, 370870743, 370870747, 370868078,
               370868089, 370868091, 370868092, 933937189, 933942623, 933942624]
TOWER_BRIDGES = [370870746]                       # St Thomas's to Wakefield, from 4 m up (min_height)
ST_PAULS = 369161987                              # Historic England 1079157
ROYAL_EXCHANGE, EXCHANGE_PORTICO = 367646970, 367646971   # 1064713; the portico's roof, mapped as its own way
BANK = 553472                                     # relation: the Bank of England, 1079134
SHARD = 31110737                                  # height 310 (OSM)
WAYS = (BRIDGE_ROAD + BRIDGE_PIERS + BRIDGE_SHORE + BRIDGE_OTHER + [TOWER_KEEP, TOWER_STAIR] + list(TOWER_TOWERS) + TOWER_WALLS
        + TOWER_BRIDGES + [ST_PAULS, ROYAL_EXCHANGE, EXCHANGE_PORTICO, SHARD])
TO_BNG = Transformer.from_crs(4326, 27700, always_xy=True)
TO_WGS = Transformer.from_crs(27700, 4326, always_xy=True)
# The carriageways a rider could take past each landmark (worldbuild street_furniture.CARRIAGEWAY): the asset tests keep the models out
# of their lane corridors (AGENTS.md lane rule), riding the DTM, or the DSM's deck on a bridge
CARRIAGEWAY = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "motorway_link",
               "trunk_link", "primary_link", "secondary_link", "tertiary_link"}


def roads_near(sites):
    """{site: [way, ...]}: the carriageway ways within each (e, n, radius), from Overpass (cached), in BNG."""
    cache = RAW / "osm_city_roads.json"
    if not cache.exists():
        from worldbuild import net
        parts = []
        for e, n, r in sites.values():
            lon, lat = TO_WGS.transform(e, n)
            parts.append(f'way["highway"](around:{r},{lat:.6f},{lon:.6f});')
        query = f"[out:json][timeout:120];({''.join(parts)});out geom;"
        cache.write_text(net.request("POST", "https://overpass-api.de/api/interpreter", data={"data": query}).text, encoding="utf-8")
    doc = json.loads(cache.read_text(encoding="utf-8"))
    ways = [(e["id"], e.get("tags", {}), [TO_BNG.transform(p["lon"], p["lat"]) for p in e["geometry"]]) for e in doc["elements"]
            if e["type"] == "way" and e.get("tags", {}).get("highway") in CARRIAGEWAY
            and e.get("tags", {}).get("tunnel", "no") in ("no", "building_passage")]
    return {k: [w for w in ways if LineString(w[2]).distance(Point(e, n)) < r] for k, (e, n, r) in sites.items()}


def road_lines(ways, f, lid, deck=None):
    """Each way's centreline in the frame, every 2 m or less, with the road's height: the DTM, on a bridge (or another layer) the
    DSM's deck; Tower Bridge's own ways ride deck(e, n), its deck profile."""
    out = []
    for i, tags, pts in ways:
        line = LineString(pts)
        dense = [line.interpolate(d) for d in np.linspace(0, line.length, max(2, int(line.length / 2) + 1))]
        if deck is not None and i in BRIDGE_ROAD:
            h = [deck(q.x, q.y) for q in dense]
        elif tags.get("bridge", "no") != "no" or tags.get("layer", "0") != "0":
            h = [float(np.nanpercentile(lid.at("dsm", [(q.x + dx, q.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]), 30)) for q in dense]
        else:
            h = list(lid.at("dtm", [(q.x, q.y) for q in dense]))
        out.append(dict(id=i, highway=tags["highway"], bridge=tags.get("bridge", "no") != "no" or tags.get("layer", "0") != "0",
                        pts=[[*f.local((q.x, q.y)), round(float(z), 2)] for q, z in zip(dense, h)]))
    return out


def osm():
    cache = RAW / "osm_city_landmarks.json"
    if not cache.exists():
        from worldbuild import net
        query = f"[out:json][timeout:120];(way(id:{','.join(map(str, WAYS))});relation({BANK}););out geom;"
        r = net.request("POST", "https://overpass-api.de/api/interpreter", data={"data": query})
        cache.write_text(r.text, encoding="utf-8")
    doc = json.loads(cache.read_text(encoding="utf-8"))
    bng = lambda g: [TO_BNG.transform(p["lon"], p["lat"]) for p in g]
    ways = {e["id"]: (e.get("tags", {}), bng(e["geometry"])) for e in doc["elements"] if e["type"] == "way"}
    rel = next(e for e in doc["elements"] if e["type"] == "relation" and e["id"] == BANK)
    outer = next(bng(m["geometry"]) for m in rel["members"] if m["role"] == "outer")
    missing = set(WAYS) - set(ways)
    assert not missing, f"Overpass returned no geometry for {missing}"
    return ways, (rel["tags"], outer)


class Lidar:
    def __init__(self):
        self.tiles = {}

    def tile(self, kind, e, n):
        key = (kind, int(e // 500 * 500), int(n // 500 * 500))
        if key not in self.tiles:
            path = RAW / "lidar" / kind / f"{key[1]}_{key[2]}.tif"
            if not path.exists():
                from worldbuild import lidar
                lidar.ensure((key[1], key[2], key[1] + 1, key[2] + 1), path.parent, kind)
            with rasterio.open(path) as src:
                a = src.read(1).astype(float)
            a[a < -1000] = np.nan
            self.tiles[key] = a
        return self.tiles[key], key[1], key[2]

    def at(self, kind, pts):
        out = []
        for e, n in np.asarray(pts, float).reshape(-1, 2):
            a, e0, n0 = self.tile(kind, e, n)
            out.append(a[int(math.floor(n0 + 500 - n)), int(math.floor(e - e0))])
        return np.array(out)


def grid(poly, step=1.0):
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(y0, y1, step) + step / 2)
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    return pts[contains_xy(poly, pts[:, 0], pts[:, 1])]


class Frame:
    """A landmark's frame: origin (e, n) and the bearing (degrees from grid north) of its +y axis."""

    def __init__(self, origin, bearing):
        self.origin, self.bearing = origin, bearing
        b = math.radians(bearing)
        self.y = (math.sin(b), math.cos(b))
        self.x = (math.cos(b), -math.sin(b))

    def local(self, p):
        de, dn = p[0] - self.origin[0], p[1] - self.origin[1]
        return (round(de * self.x[0] + dn * self.x[1], 3), round(de * self.y[0] + dn * self.y[1], 3))

    def world(self, x, y):
        return (self.origin[0] + x * self.x[0] + y * self.y[0], self.origin[1] + x * self.x[1] + y * self.y[1])

    def outline(self, pts, tol=.3):
        poly = orient(Polygon(pts).simplify(tol), 1.0)
        return [list(self.local(p)) for p in list(poly.exterior.coords)[:-1]]


def ring(f, poly, d, tol=.3):
    """The outline grown (d > 0) or shrunk by d metres, mitred, in the frame."""
    g = poly.buffer(d, join_style=2, mitre_limit=3)
    g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    return f.outline(g.exterior.coords, tol)


def chain(ways, ids):
    line = list(ways[ids[0]][1])
    for i in ids[1:]:
        seg = list(ways[i][1])
        if math.dist(seg[0], line[-1]) < .01:
            line += seg[1:]
        elif math.dist(seg[-1], line[-1]) < .01:
            line += seg[::-1][1:]
        elif math.dist(seg[-1], line[0]) < .01:
            line = seg[:-1] + line
        else:
            assert math.dist(seg[0], line[0]) < .01, i
            line = seg[::-1][:-1] + line
    return line


def centroid_above(lid, poly, h):
    pts = grid(poly, 1.0)
    z = lid.at("dsm", pts)
    pts = pts[z > h]
    return pts.mean(axis=0), z


def tower_bridge(ways, lid):
    piers = [Polygon(ways[i][1]) for i in BRIDGE_PIERS]
    (s, _), (n, _) = (centroid_above(lid, p, 53) for p in piers)   # the main towers: the DSM over 53 m OD on each pier
    origin = ((s[0] + n[0]) / 2, (s[1] + n[1]) / 2)
    f = Frame(origin, math.degrees(math.atan2(n[0] - s[0], n[1] - s[1])))
    dsm = lambda x, y: lid.at("dsm", [f.world(x, y)])[0]
    # The deck: the DSM's 30th percentile across the carriageway (buses and vans stand above it), every 5 m, but in the four towers
    # (their roofs over the road): a reader interpolates through them
    deck = [[y, round(float(np.nanpercentile([dsm(x, y) for x in np.arange(-6, 6.1, 1)], 30)), 2)] for y in range(-160, 166, 5)
            if not (32 <= abs(y) <= 49 or 131 <= abs(y) <= 146)]
    # The suspension chains' top every 2 m, the highest DSM point 8-10.5 m either side of the axis
    chains = {side: [[y, round(float(np.nanmax([dsm(side * x, y) for x in np.arange(8, 10.6, .5)])), 2)] for y in range(-136, 137, 2)]
              for side in (-1, 1)}
    walk = [dsm(x, y) for x in (-9, -8, -7, -6, 6, 7, 8, 9) for y in range(-28, 29, 2)]
    tops = {name: round(float(np.nanmax(lid.at("dsm", grid(Polygon(ways[i][1]))))), 2)
            for name, i in (("south_tower", BRIDGE_PIERS[0]), ("north_tower", BRIDGE_PIERS[1]),
                            ("south_shore", BRIDGE_SHORE[0]), ("north_shore", BRIDGE_SHORE[1]))}
    road = chain(ways, BRIDGE_ROAD)
    return dict(origin=[round(origin[0], 2), round(origin[1], 2)], bearing=round(f.bearing, 3),
                towers=[list(f.local(s)), list(f.local(n))], deck=deck, chains={"west": chains[-1], "east": chains[1]},
                walkway_top=round(float(np.nanmedian(walk)), 2), tops=tops,
                piers=[f.outline(ways[i][1]) for i in BRIDGE_PIERS], shore=[f.outline(ways[i][1]) for i in BRIDGE_SHORE],
                centreline=[list(f.local(p)) for p in road],
                water=round(float(np.nanmedian([dsm(x, y) for x in (-14, 14) for y in range(-110, 111, 10)])), 2))


def tower_of_london(ways, lid):
    keep = Polygon(ways[TOWER_KEEP][1])
    f = Frame((round(keep.centroid.x, 2), round(keep.centroid.y, 2)), 0.0)
    parts, claimed = [], Polygon()
    # Each part keeps only the plan no earlier part claimed (keep, towers, then curtains), so no two overlap; slivers under 1 m2 go
    for kind, ids in (("keep", [TOWER_KEEP]), ("stair", [TOWER_STAIR]), ("tower", list(TOWER_TOWERS)), ("bridge", TOWER_BRIDGES),
                      ("wall", TOWER_WALLS)):
        for i in ids:
            tags, pts = ways[i]
            poly = Polygon(pts)
            inner = poly.buffer(-.6)
            inner = inner if not inner.is_empty and inner.area > 2 else poly
            z = lid.at("dsm", grid(inner, .5))
            skirt = np.array(poly.buffer(1.0).exterior.coords)
            ground = lid.at("dtm", np.vstack([grid(poly, 1.0).reshape(-1, 2), skirt]))
            own = orient(poly.simplify(.25), 1.0).difference(claimed)
            claimed = claimed.union(poly.simplify(.25))
            pieces = [g for g in getattr(own, "geoms", [own]) if g.geom_type == "Polygon" and g.area > 1]
            for k, piece in enumerate(pieces):
                parts.append(dict(id=i, name=TOWER_TOWERS.get(i) or tags.get("name", ""), kind=kind,
                                  base=round(float(np.nanmin(ground)), 2), ground=round(float(np.nanmedian(ground)), 2),
                                  top=round(float(np.nanpercentile(z, 60)), 2), peak=round(float(np.nanmax(z)), 2),
                                  min_height=float(tags.get("min_height", 0)), footprint=f.outline(piece.exterior.coords, .05)))
    # The keep's parapet: the DSM's median over its roof. Its turrets: the round one in the NE (the centre of the outline's arc), the
    # square ones 2.6 m in from the outline's NW, SW and SE corners (the DSM shows the two north ones, to 45.5-45.9 m with their vanes)
    parapet = float(np.nanmedian(lid.at("dsm", grid(keep.buffer(-3), .5))))
    outline = [f.local(p) for p in ways[TOWER_KEEP][1][:-1]]
    nw = min(outline, key=lambda p: p[0] - p[1])
    sw = min(outline, key=lambda p: p[0] + p[1])
    se = min((p for p in outline if p[0] > 0), key=lambda p: p[1])
    arc = [p for p in outline if p[0] > 8 and p[1] > 12]
    ne = (sum(p[0] for p in arc) / len(arc), sum(p[1] for p in arc) / len(arc))
    turrets = [[nw[0] + 2.6, nw[1] - 2.6, 0], [sw[0] + 2.6, sw[1] + 2.6, 0], [se[0] - 2.6, se[1] + 2.6, 0],
               [round(ne[0], 3), round(ne[1], 3), round(max(math.dist(ne, p) for p in arc), 2)]]   # x, y, radius (0: square)
    hull = orient(MultiPoint(np.vstack([p["footprint"] for p in parts])).convex_hull.buffer(.5, join_style=2).simplify(.3), 1.0)
    return dict(origin=list(f.origin), bearing=0.0, parts=parts, keep_parapet=round(parapet, 2), turrets=turrets,
                turret_top=round(float(np.nanmax(lid.at("dsm", grid(keep, .5)))), 2), hull=[list(map(lambda v: round(v, 3), q)) for q in list(hull.exterior.coords)[:-1]])


def st_pauls(ways, lid):
    tags, pts = ways[ST_PAULS]
    poly = Polygon(pts)
    c, _ = centroid_above(lid, poly, 88)            # the dome's crown and lantern: the DSM over 88 m OD
    cells = grid(poly, 1.0)                           # the axis: the principal axis of the plan, toward the east end
    w, v = np.linalg.eigh(np.cov((cells - cells.mean(axis=0)).T))
    bearing = math.degrees(math.atan2(v[0, 1], v[1, 1])) % 180
    f = Frame((round(c[0], 2), round(c[1], 2)), round(bearing, 2))
    dsm = lambda x, y: lid.at("dsm", [f.world(x, y)])[0]
    # The dome's profile: the median DSM round rings about its centre, every metre out to 24 m
    dome = [[r, round(float(np.nanmedian([dsm(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, math.tau, 48, endpoint=False)])), 2)]
            for r in range(0, 25)]
    ground = lid.at("dtm", np.array(poly.buffer(4).exterior.coords))
    return dict(origin=list(f.origin), bearing=f.bearing, footprint=f.outline(pts, .5), dome=dome, cornice=ring(f, poly, .45, .5),
                balustrade=ring(f, poly, -.35, .5),
                ground=round(float(np.nanmedian(ground)), 2), base=round(float(np.nanmin(ground)), 2),
                west_ground=round(float(np.nanmedian([lid.at("dtm", [f.world(x, -96)])[0] for x in range(-10, 11, 2)])), 2))


def royal_exchange(ways, lid):
    tags, pts = ways[ROYAL_EXCHANGE]
    poly = Polygon(pts)
    rect = list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = max(((rect[i], rect[(i + 1) % 4]) for i in range(4)), key=lambda s: math.dist(*s))
    bearing = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360
    if not 180 < bearing < 360:
        bearing = (bearing + 180) % 360               # +y toward the west front, the portico on Bank junction
    f = Frame((round(poly.centroid.x, 2), round(poly.centroid.y, 2)), round(bearing, 2))
    dsm = lambda x, y: lid.at("dsm", [f.world(x, y)])[0]
    ground = lid.at("dtm", np.array(Polygon(pts).buffer(2.5, join_style=2).exterior.coords))
    return dict(origin=list(f.origin), bearing=f.bearing, footprint=f.outline(pts, .3), portico=f.outline(ways[EXCHANGE_PORTICO][1], .2),
                cornice=ring(f, poly, .4), attic=ring(f, poly, -3.0, .5),
                ground=round(float(np.nanmedian(ground)), 2), base=round(float(np.nanmin(ground)), 2),
                west_ground=round(float(np.nanmedian([lid.at("dtm", [f.world(x, 62)])[0] for x in range(-12, 13, 3)])), 2),
                east_ground=round(float(np.nanmedian([lid.at("dtm", [f.world(x, -50)])[0] for x in range(-12, 13, 3)])), 2),
                parapet=round(float(np.nanmedian([dsm(x, y) for x in (-22, -19, 15, 18) for y in range(-18, 43, 3)])), 2),
                court=round(float(np.nanmedian([dsm(x, y) for x in range(-6, 7, 2) for y in range(-12, 31, 3)])), 2))


def bank(rel, lid):
    tags, pts = rel
    poly = orient(Polygon(pts), 1.0)
    f = Frame((round(poly.centroid.x, 2), round(poly.centroid.y, 2)), 0.0)
    outline = [tuple(p) for p in list(poly.simplify(.3).exterior.coords)[:-1]]
    out, inner = poly.buffer(2.0, join_style=2).exterior, poly.buffer(-1.0, join_style=2).exterior
    near = lambda line, p: line.interpolate(line.project(Point(p))).coords[0]
    # The pavement under each corner (2 m out), and the screen wall's top over it: the DSM 1 m inside, every 2 m round
    ground = [round(float(lid.at("dtm", [near(out, p)])[0]), 2) for p in outline]
    edge = poly.exterior
    wall = [float(lid.at("dsm", [near(inner, edge.interpolate(d))])[0] - lid.at("dtm", [near(out, edge.interpolate(d))])[0])
            for d in np.arange(1, edge.length, 2)]
    core = poly.buffer(-15, join_style=2)
    top = [float(lid.at("dsm", [near(inner, edge.interpolate(d))])[0]) for d in np.arange(1, edge.length, 2)]
    return dict(origin=list(f.origin), bearing=0.0, outline=[list(f.local(p)) for p in outline], ground=ground,
                wall=round(float(np.nanpercentile(wall, 60)), 2), wall_top=round(float(np.nanpercentile(top, 60)), 2),
                cornice=ring(f, poly, .35),
                core=f.outline(list(core.exterior.coords), .5),
                core_top=round(float(np.nanpercentile(lid.at("dsm", grid(core.buffer(-3), 1.0)), 60)), 2))


def shard(ways, lid):
    tags, pts = ways[SHARD]
    poly = Polygon(pts)
    f = Frame((round(poly.centroid.x, 2), round(poly.centroid.y, 2)), 0.0)
    g = grid(poly.buffer(12), 1.0)
    h = lid.at("dsm", g)
    top = g[np.nanargmax(h)]
    ground = lid.at("dtm", np.array(poly.buffer(3).exterior.coords))
    axis = g[h > 150].mean(axis=0)                    # the tower's axis: the DSM over 150 m OD (the plot is the podium's)
    return dict(origin=list(f.origin), bearing=0.0, footprint=f.outline(pts, .5), ground=round(float(np.nanmedian(ground)), 2),
                axis=list(f.local(axis)), widths={str(z): round(float(np.ptp(g[h > z], axis=0).mean()), 1) for z in (50, 100, 150, 200, 250)},
                base=round(float(np.nanmin(ground)), 2), height=float(tags["height"]),
                dsm_top=[*f.local(top), round(float(np.nanmax(h)), 2)])


def main():
    ways, rel = osm()
    lid = Lidar()
    doc = {"note": "tools/assets/_city_survey.py: OSM ways and relation 553472 (ODbL) and EA LiDAR 1 m DSM/DTM (OGL v3); metres, OD",
           "tower-bridge": tower_bridge(ways, lid), "tower-of-london": tower_of_london(ways, lid), "st-pauls": st_pauls(ways, lid),
           "royal-exchange": royal_exchange(ways, lid), "bank-of-england": bank(rel, lid), "the-shard": shard(ways, lid)}
    reach = {"tower-bridge": 200, "tower-of-london": 200, "st-pauls": 130, "royal-exchange": 90, "bank-of-england": 110, "the-shard": 90}
    near = roads_near({k: (*doc[k]["origin"], r) for k, r in reach.items()})
    profile, bridge = np.array(doc["tower-bridge"]["deck"]), Frame(doc["tower-bridge"]["origin"], doc["tower-bridge"]["bearing"])
    deck = lambda e, n: float(np.interp(bridge.local((e, n))[1], profile[:, 0], profile[:, 1]))
    for k in reach:
        doc[k]["roads"] = road_lines(near[k], Frame(doc[k]["origin"], doc[k]["bearing"]), lid, deck)
    OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
