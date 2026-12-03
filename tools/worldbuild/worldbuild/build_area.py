"""python -m worldbuild.build_area regents_park --out ../../game/world_data/regents_park  (run from tools/worldbuild)"""
import argparse
import glob
import json
import tomllib
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon, box

from . import buildings, elevation, landcover, life, lidar, osm as osmmod, scatter
from .geo import bng_to_wgs84
from .roads import NON_ROAD, chain_loop, highway_width, orient_clockwise, resample, rotate_to_nearest, smooth_loop

ROOT = Path(__file__).resolve().parents[1]
ATTRIBUTION = ["© OpenStreetMap contributors (ODbL)",
               "Contains Environment Agency information © Environment Agency and database right, licensed under the Open Government Licence v3.0"]


def _heights(dtm, pts, closed, smooth_window=15.0, step=2.0):
    h = elevation.sample(dtm, pts)
    bad = np.isnan(h)
    if bad.all():
        raise RuntimeError("no DTM coverage under road")
    if bad.any():
        h[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), h[~bad])
    return elevation.smooth(h, step, smooth_window, closed=closed)


def _road_points(pts, h):
    a = np.asarray(pts)
    lat, lon = bng_to_wgs84(a[:, 0], a[:, 1])
    return [[round(float(e), 2), round(float(n), 2), round(float(z), 3), round(float(la), 7), round(float(lo), 7)]
            for (e, n), z, la, lo in zip(a, h, lat, lon)]


def _check_loop(rc, pts, enclosed_pts):
    """Guard: the chosen face must be the carriageway, not a fragment or an outer ring."""
    if not rc["closed"]:
        return
    a = np.asarray(pts + pts[:1])
    perim = float(np.hypot(*np.diff(a, axis=0).T).sum())
    lo, hi = rc.get("length_m", [0, 1e9])
    if not lo <= perim <= hi:
        raise RuntimeError(f"road {rc['id']}: loop perimeter {perim:.0f} m outside {lo}-{hi} m; wrong OSM face chosen")
    if enclosed_pts:
        c = np.mean(enclosed_pts, axis=0)
        if not Polygon(pts).contains(Point(c)):
            raise RuntimeError(f"road {rc['id']}: loop does not enclose '{rc['must_enclose_osm_name']}'; wrong OSM face chosen")


def _water(osm, dtm, bbox):
    out = []
    e0, n0, e1, n1 = bbox
    for tags, geom, _ in osmmod.polygons(osm):
        if tags.get("natural") != "water":
            continue
        for poly in getattr(geom, "geoms", [geom]):
            minx, miny, maxx, maxy = poly.bounds
            if maxx < e0 or minx > e1 or maxy < n0 or miny > n1:
                continue
            xs, ys = np.meshgrid(np.arange(minx, maxx + 4, 4.0), np.arange(miny, maxy + 4, 4.0))
            inside = contains_xy(poly, xs.ravel(), ys.ravel())
            pts = np.column_stack([xs.ravel()[inside], ys.ravel()[inside]])
            if not len(pts):
                pts = np.array([[poly.centroid.x, poly.centroid.y]])
            h = elevation.sample(dtm, pts)
            if np.isnan(h).all():
                continue
            out.append({"polygon": [[round(x, 2), round(y, 2)] for x, y in poly.exterior.coords[:-1]],
                        "h": round(float(np.nanpercentile(h, 10)), 3)})
    return out


def build(area, out_dir):
    cfg = tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))
    bbox = tuple(cfg["bbox_bng"])
    for kind in ("dtm", "dsm"):
        pattern = str(ROOT / cfg["lidar"][kind])
        if not glob.glob(pattern):
            lidar.ensure(bbox, Path(pattern).parent, kind)
    dtm = sorted(glob.glob(str(ROOT / cfg["lidar"]["dtm"])))
    dsm = sorted(glob.glob(str(ROOT / cfg["lidar"]["dsm"])))
    osm = osmmod.fetch(bbox, ROOT / "data" / "raw" / f"osm_{area}.json")
    feats = osmmod.fetch(bbox, ROOT / "data" / "raw" / f"osm_{area}_features.json", osmmod.FEATURE_QUERY)
    osm = {"elements": osm["elements"] + feats["elements"]}
    lines = [(t, p, i) for t, p, i in osmmod.lines(osm) if t["highway"] not in NON_ROAD]

    roads, burn, rideable_names = [], [], set()
    extent = box(*bbox)
    for rc in cfg["roads"]:
        rideable_names.add(rc["osm_name"])
        rideable_names.update(rc.get("also_osm_names", []))
        names = {rc["osm_name"], *rc.get("also_osm_names", [])}
        loop = orient_clockwise(smooth_loop(chain_loop([p for t, p, _ in lines if t.get("name") in names])))
        pts = resample(loop, 2.0, closed=rc["closed"])
        _check_loop(rc, pts, [q for t, p, _ in osmmod.lines(osm) if t.get("name") == rc.get("must_enclose_osm_name") for q in p])
        near = [q for t, p, _ in lines if t.get("name") == rc["start_near_osm_name"] for q in p]
        a, b = np.asarray(pts), np.asarray(near)
        target = tuple(b[np.argmin(np.hypot(*(a[:, None, :] - b[None, :, :]).transpose(2, 0, 1)).min(axis=0))])
        pts = rotate_to_nearest(pts, target)
        h = _heights(dtm, pts, rc["closed"])
        roads.append({"id": rc["id"], "name": rc["osm_name"], "rideable": True, "closed": rc["closed"],
                      "width_m": rc["width_m"], "points": _road_points(pts, h)})
        burn.append((pts + ([pts[0]] if rc["closed"] else []), list(h) + ([h[0]] if rc["closed"] else []), rc["width_m"]))

    for t, p, i in lines:  # side streets, drawn but not rideable
        if t.get("name") in rideable_names or len(p) < 2:
            continue
        clipped = LineString(p).intersection(extent)  # Overpass returns whole ways; the DTM only covers the bbox
        for k, piece in enumerate(getattr(clipped, "geoms", [clipped])):
            if piece.geom_type != "LineString" or piece.length < 4:
                continue
            pts = resample(list(piece.coords), 4.0, closed=False)
            roads.append({"id": f"osm-{i}" + (f"-{k}" if k else ""), "name": t.get("name", ""), "rideable": False,
                          "closed": False, "width_m": highway_width(t),
                          "points": _road_points(pts, _heights(dtm, pts, False, 15.0, 4.0))})

    terrain = elevation.grid_info(bbox, 2.0)
    g = elevation.grid(dtm, bbox, 2.0)
    for pts, h, width in burn:
        elevation.burn_road(g, terrain, [(x, y, z) for (x, y), z in zip(pts, h)], width / 2)
    water = _water(osm, dtm, bbox)
    landcover.lower_under_water(g, terrain, [(Polygon(w["polygon"]), w["h"]) for w in water])
    lc = landcover.rasterize(osm, terrain)

    oc = next(r for r in roads if r["id"] == "outer-circle")
    centre = [(p[0], p[1]) for p in oc["points"]]
    landcover.park_side_to_grass(lc, terrain, centre)
    road_buf = LineString(centre).buffer(oc["width_m"] / 2)
    parks = [g for t, g, _ in osmmod.polygons(osm) if t.get("leisure") in ("park", "garden") or t.get("landuse") == "grass"]
    bld = buildings.extract(osm, dtm, dsm, cfg.get("style_overrides", []), bbox, road_buf, centre)
    tr = scatter.trees(osm, centre, parks, dtm, dsm, bbox=bbox)
    rl = scatter.railings(osm, centre, dtm=dtm, bbox=bbox)

    route = cfg["routes"][0]  # life data follows the ride route (first route; one closed road segment)
    seg = route["segments"][0]
    ride = next(r for r in roads if r["id"] == seg["road"])
    rpts = [(p[0], p[1], p[2]) for p in ride["points"]][::seg["dir"]]
    rcfg = next(r for r in cfg["roads"] if r["id"] == seg["road"])
    names = {rcfg["osm_name"], *rcfg.get("also_osm_names", [])}
    fp, lanes, poi = life.build(osm, rpts, ride["closed"], route["start_offset_m"], names, water, tr, dtm, bbox)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / terrain["file"]).write_bytes(g.astype("<f4").tobytes())
    (out / "landcover.u8").write_bytes(lc.tobytes())
    world = {"area": area, "crs": "EPSG:27700", "origin": {"e": cfg["origin"][0], "n": cfg["origin"][1]},
             "roads": roads,
             "routes": [{"id": r["id"], "name": r["name"], "segments": r["segments"], "start_offset_m": r["start_offset_m"]}
                        for r in cfg["routes"]],
             "terrain": terrain,
             "landcover": {"file": "landcover.u8", "classes": landcover.CLASSES},
             "water": water, "buildings": bld, "trees": tr, "railings": rl,
             "attribution": ATTRIBUTION}
    (out / "world.json").write_text(json.dumps(world, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    for name, data in (("footpaths", fp), ("lanes", lanes), ("poi", poi)):
        (out / f"{name}.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return world


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    w = build(args.area, args.out)
    print(f"wrote {args.out}: {len(w['roads'])} roads, {len(w['water'])} water bodies, {len(w['buildings'])} buildings, {len(w['trees'])} trees, {len(w['railings'])} railings, terrain {w['terrain']['cols']}x{w['terrain']['rows']}")
