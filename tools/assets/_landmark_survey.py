"""Shared landmark survey: measure named buildings from the world chunks' OSM footprints and the EA LiDAR.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_landmark_survey.py <wave> <name>=<id>[,<id>...][:<wall>] ... [--route <route-id>]

Writes or merges tools/assets/<wave>_survey.json (keys sorted, 1-space indent). Each entry has ways, site (e, n of the outline centroid),
bearing (degrees from grid north of the frame's +y, facing the nearest point of the route), ground (DTM median over the 1 m cells and
the outline's vertices), ground_min (their lowest), eaves (DSM 60th percentile), top (DSM max), levels, outline (CCW, 0.3 m simplified,
in the frame about site) and grade/nhle from facades.json.
wall is a chosen material word (brick, limestone, cream, clay, ...), not measured: default brick, or the :<wall> suffix, e.g.
harrods=osm-25739565:clay. A superset of districts.json's per-plot keys. Ids are "osm-123" or bare "123". Reuses _city_survey's Lidar, grid and Frame.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import nearest_points, unary_union

from _city_survey import Frame, Lidar, grid

HERE = Path(__file__).resolve().parent
AREA = HERE.parents[1] / "game/world_data/london_p1"


def _oid(i) -> str:
    i = str(i)
    return i if i.startswith("osm-") else f"osm-{i}"


def _way(i):
    """A plain id as an int (as districts.json); a split id such as osm-13132325-1 stays a string."""
    r = _oid(i)[4:]
    return int(r) if r.isdigit() else _oid(i)


def _footprints(world: Path, ids) -> dict:
    """{id: footprint} by scanning every chunk once (ponytail: one-off CLI, no index; a building stored in several chunks is deduped)."""
    want, found = set(map(_oid, ids)), {}
    for f in sorted((world / "chunks").glob("*/world.json")):
        text = f.read_text(encoding="utf-8")
        if not any(f'"{i}"' in text for i in want - found.keys()):
            continue
        for b in json.loads(text)["buildings"]:
            if b["id"] in want:
                found.setdefault(b["id"], b["footprint"])
    missing = want - found.keys()
    if missing:
        raise KeyError(f"no footprint in {world}/chunks for {sorted(missing)}")
    return found


def survey_site(name: str, ids: list, world: Path, lidar, toward=None, wall: str = "brick") -> dict:
    world = Path(world)
    fps = _footprints(world, ids)
    union = unary_union([Polygon(fp).buffer(0) for fp in fps.values()])
    main_part = max(union.geoms, key=lambda g: g.area) if isinstance(union, MultiPolygon) else union
    site = (round(union.centroid.x, 1), round(union.centroid.y, 1))
    bearing = 0.0 if toward is None else round(math.degrees(math.atan2(toward[0] - site[0], toward[1] - site[1])) % 360, 3)
    frame = Frame(site, bearing)
    pts = grid(union)
    # The outline's own vertices join the ground sample: a corner on a slope can stand below every 1 m cell centre (the models
    # reach down to the DTM under each outline vertex), and a footprint under 1 m wide holds no cell centre at all.
    ring = np.array([c for g in getattr(union, "geoms", [union]) for c in g.exterior.coords])
    dtm, dsm = lidar.at("dtm", np.vstack([pts, ring])), lidar.at("dsm", pts if len(pts) else ring)
    ground, eaves = float(np.nanmedian(dtm)), float(np.nanpercentile(dsm, 60))
    facades = {}
    if (world / "facades.json").exists():
        facades = json.loads((world / "facades.json").read_text(encoding="utf-8")).get("buildings", {})
    meta = next((facades[i] for i in map(_oid, ids) if i in facades), {})
    return dict(ways=[_way(i) for i in ids], site=list(site), bearing=bearing, ground=round(ground, 2),
                ground_min=round(float(np.nanmin(dtm)), 2), eaves=round(eaves, 2), top=round(float(np.nanmax(dsm)), 2),
                levels=max(1, round((eaves - ground) / 3.4)), outline=frame.outline(list(main_part.exterior.coords)),
                grade=meta.get("grade"), nhle=meta.get("nhle"), wall=wall)


def nearest_on_route(world: Path, route_id: str, site) -> tuple:
    """The point on the route's edges (routes.json segments -> graph.json edge points) nearest the site."""
    routes = json.loads((world / "routes.json").read_text(encoding="utf-8"))
    graph = json.loads((world / "graph.json").read_text(encoding="utf-8"))
    edges = {e["id"]: [(p["e"], p["n"]) for p in e["points"]] for e in graph["edges"]}
    route = next(r for r in routes if r["id"] == route_id)
    line = unary_union([LineString(edges[s["edge"]]) for s in route["segments"]])
    p = nearest_points(line, Point(site))[0]
    return (p.x, p.y)


def main(argv=None, lidar=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("wave")
    ap.add_argument("sites", nargs="+", help="<name>=<id>[,<id>...]")
    ap.add_argument("--route")
    ap.add_argument("--world", type=Path, default=AREA)
    a = ap.parse_args(argv)
    out_path = HERE / f"{a.wave}_survey.json"
    out = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    lidar = lidar or Lidar()
    for spec in a.sites:
        name, ids = spec.split("=", 1)
        ids, _, wall = ids.partition(":")
        ids, wall = ids.split(","), wall or "brick"
        s = survey_site(name, ids, a.world, lidar, wall=wall)
        if a.route:
            s = survey_site(name, ids, a.world, lidar, nearest_on_route(a.world, a.route, s["site"]), wall)
        out[name] = s
        print(f"{name}: levels {s['levels']}, top {s['top']}, bearing {s['bearing']}")
    out_path.write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
