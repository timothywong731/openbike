"""Join Hammersmith Broadway to the museum district on the existing London bake."""
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from shapely import LineString, Point, Polygon

from . import chunks, elevation, lidar, life, markings, osm, street_context, street_furniture, facades
from .chunks import bounds, dump, runs
from .geo import road_points
from .london_finish import axis, profile, read
from .roads import NON_ROAD, resample

BBOX = (523000, 178000, 527000, 179500)
# Midpoints of the two OSM carriageways relative to BBOX. Follow the surface
# slip beside the flyover from Butterwick. Keep the existing roundabout intact.
CENTRE = [(526,454), (543,441), (562,439), (687,442), (725,436), (772,420), (825,396),
          (865,383), (913,375), (1036,382), (1086,381), (1146,378), (1296,357), (1334,355),
          (1384,357), (1432,363), (1463,370), (1586,407), (1641,425), (1751,466), (1882,493),
          (1907,505), (1941,526), (1970,546), (1990,569), (2011,599), (2034,624), (2065,651),
          (2131,691), (2196,728), (2364,826), (2398,847), (2422,851), (2600,864), (2842,856),
          (2886,856), (3005,874), (3245,908), (3510,947), (3603,961), (3781,992)]
CUTTING = shapely.box(524831,178420,524950,178620)
SECTIONS = [("talgarth-east", "Talgarth Road", 524586),
            ("west-cromwell-road", "West Cromwell Road", 525364),
            ("cromwell-west", "Cromwell Road", 526781)]


def connect(graph, dtm):
    edges = {e["id"]: e for e in graph["edges"]}
    a, b = edges["butterwick"], edges["cromwell-road"]
    start, end = a["points"][-1], b["points"][0]
    path = np.array(CENTRE, float) + BBOX[:2]
    path[0], path[-1] = [(p["e"], p["n"]) for p in (start, end)]
    xy = np.array(resample(path.tolist(), 1.98, closed=False))
    # Symmetric smoothing leaves the endpoints fixed and turns tangent at the name changes.
    for col in xy.T:
        col[:] = np.convolve(np.pad(col, 10, "reflect", reflect_type="odd"), np.ones(21)/21, "valid")
    z = elevation.profile(dtm, xy, False, 61, fill_m=42)
    # The DTM drops into the West London line cutting beneath the bridge.
    z = np.interp(xy[:, 0], [523525.69, 523635, 523860, 524240, 524560, 524720, 524820, 524937, 525050,
                             525230, 525370, 525520, 525880, 526400, 526780.57],
                  [start["h"], *np.interp([523635,523860,524240,524560,524720], xy[:,0], z),
                   9.1, 9.8, 7.1, *np.interp([525230,525370,525520,525880,526400], xy[:,0], z), end["h"]])
    z[12:-12] = elevation.smooth(z, 2, 35, closed=False)[12:-12]
    points = [dict(zip(("e","n","h","lat","lon"), p)) for p in road_points(xy, z)]
    points[0], points[-1] = start, end
    links = []
    lo, source = 0, a["to"]
    for key, name, x in SECTIONS:
        hi = int(np.argmin(abs(xy[:, 0]-x)))
        target = b["from"] if hi == len(points)-1 else "junction-" + key
        if target != b["from"]:
            graph["nodes"].append(dict(id=target, **points[hi]))
        edge = {"id": key, "roadName": name, "widthM": 13.6, "cars": True,
                "from": source, "to": target, "points": points[lo:hi+1]}
        edge["lengthM"] = round(axis(edge).length, 2)
        links.append(edge)
        lo, source = hi, target
    graph["edges"].extend(links)
    return links


def scenery(out, ix, survey, dtm, dsm, links, road):
    # Use the same chunk builder as the original network. Only fill holes in its
    # coverage. Preserve hand-placed scenery and existing routes in shared tiles.
    ids = sorted(set(chunks.tiles(road.buffer(325))) - {c["id"] for c in ix["chunks"]})
    lines = [(t,p,i) for t,p,i in osm.lines(survey) if t["highway"] not in NON_ROAD]
    names = {e["roadName"] for e in links} | {"Hammersmith Flyover"}
    side = [(t,p,i) for t,p,i in lines if t.get("name") not in names]
    centres = [(axis(e), e["widthM"]) for e in links]
    pav, onc, _ = chunks.edge_life({}, [dict(e, _road=e["id"]) for e in links], {}, {e["id"] for e in links})
    burn = [([(q["e"], q["n"], q["h"]) for q in e["points"]], w, g.bounds) for (g,w),e in zip(centres,links)]
    zone = chunks.corridor(centres)
    shared = dict(area="london_p1", origin=ix["origin"], attribution=ix["attribution"], index=chunks.index(survey),
                  dtm=dtm, dsm=dsm, water=[], pads=None, walls=None, burn=burn, loops=[], overrides=[],
                  road_buf=zone, edges=centres, arch_edges=[], net=road, decks=CUTTING, side=side, chunks=set(ids),
                  pavements=[], oncoming=[], bays=[], barriers=chunks.barriers(side, road, zone.buffer(1),
                      lambda xy: np.nan_to_num(elevation.sample(dtm, xy)), every=lines))
    shared["built"] = {cid: chunks.structures(cid, shared) for cid in ids}
    for cid in ids:
        print("Building", cid)
        entry, _ = chunks.write(out, cid, shared)
        ix["chunks"].append(entry)
    for c in ix["chunks"]:
        cid = c["id"]
        bb = bounds(cid)
        if road.distance(shapely.box(*bb)) > 60:
            continue
        folder = out/cid
        world = read(folder/"world.json")
        if cid in ("1047_356", "1048_356", "1049_357"):
            # The original 300 m visibility cut missed the studios and college
            # on the far side of the road. Keep existing LiDAR infill intact.
            occupied = shapely.STRtree([Polygon(b["footprint"]) for b in world["buildings"]])
            for plot in chunks.structures(cid, shared)[0]:
                shape = Polygon(plot["footprint"])
                if road.distance(shape) < 145 and not len(occupied.query(shape, predicate="intersects")):
                    world["buildings"].append(plot)
        world["buildings"] = [b for b in world["buildings"] if not zone.intersects(Polygon(b["footprint"]))]
        # New chunks already checked each trunk against both kerbs and each crown
        # against the lane. Only legacy chunks predate the A4 carriageway.
        if cid not in ids:
            world["trees"] = [p for p in world["trees"] if road.distance(Point(p[:2])) > 8.4]
        world["roads"] = [r for r in world["roads"] if r["name"] not in names or
                          LineString([p[:2] for p in r["points"]]).distance(road) > 19]
        for r in world["roads"]:
            xy = np.array([p[:2] for p in r["points"]])
            if LineString(xy).distance(road) > 17:
                continue
            host = min(links, key=lambda e: axis(e).distance(LineString(xy)))
            dist = shapely.distance(road, shapely.points(xy))
            for p, h, f in zip(r["points"], profile(host, xy), np.clip((dist-9)/8, 0, 1)):
                p[2] = round(float(h*(1-f)+p[2]*f), 3)
        dump(folder/"world.json", world)
        barriers = read(folder/"barriers.json")
        barriers["barriers"] = [r for r in barriers["barriers"] if road.distance(Point(r["e"],r["n"])) > 8+r["width_m"]/2]
        dump(folder/"barriers.json", barriers)
        paths = read(folder/"footpaths.json")
        for edge, side_name, pts in pav:
            for part in runs(pts, bb):
                key = f"{cid}/{len(paths['paths'])}/pavement-{side_name}-{edge}"
                paths["paths"].append(dict(id=key, kind="pavement", closed=False, points=part))
        dump(folder/"footpaths.json", paths)
        lanes = read(folder/"lanes.json")
        lanes["edge_oncoming"].extend(dict(edge=edge, offset_m=life.ONCOMING_M, points=part)
                                      for edge, pts in onc for part in runs(pts, bb))
        dump(folder/"lanes.json", lanes)
        c["bytes"] = sum(f.stat().st_size for f in folder.iterdir() if not f.name.endswith(".prerail"))

        grid = np.fromfile(folder/"terrain.r32", "<f4").reshape(251,251)
        elevation.burn_road(grid, world["terrain"], [p for pts, _, _ in burn for p in pts], 8.25,
                            keep=CUTTING)
        grid.tofile(folder/"terrain.r32")
    # Carry the original tile seam into the new survey, including the rail bed.
    for cid in ids:
        x,y = map(int, cid.split("_"))
        path = out/cid/"terrain.r32"
        grid = np.fromfile(path, "<f4").reshape(251,251)
        for i,j in [(1,0),(-1,0),(0,1),(0,-1)]:
            other = f"{x+i}_{y+j}"
            src = out/other/"terrain.r32"
            if src.exists() and other not in ids:
                g = np.fromfile(src, "<f4").reshape(251,251)
                if i:
                    grid[:, -1 if i>0 else 0] = g[:, 0 if i>0 else -1]
                else:
                    grid[-1 if j>0 else 0] = g[0 if j>0 else -1]
        grid.tofile(path)
    chunks.far_heights(out, [c["id"] for c in ix["chunks"]])


def dressing(out, survey, features, links, road, dtm, dsm):
    shops = osm.fetch(BBOX, osm.ROOT/"data/raw/cromwell_shops.json", facades.SHOP_SELECTORS, pbf=osm.pbf_path("london_p1"))
    buildings = []
    for f in sorted((out/"chunks").glob("*/world.json")):
        if road.distance(shapely.box(*bounds(f.parent.name))) < 175:
            buildings.extend(b for b in read(f)["buildings"] if road.distance(Polygon(b["footprint"])) < 175)
    layer = read(out/"facades.json")
    extra = facades.build([b for b in buildings if b["id"] not in layer["buildings"]], survey, survey, shops, dtm, dsm)
    layer["buildings"].update(extra["buildings"])
    layer["streets"] = Counter(layer["streets"]) + Counter(extra["streets"])
    dump(out/"facades.json", layer)

    old = read(out/"markings.json")
    fresh = markings.build(survey, {"edges":[]}, BBOX, features)
    old["ways"].update(fresh["ways"])
    # Consolidate the divided A4 into one two-way paved strip. Following
    # whichever one-way way is nearest swaps lane arrows at the central reservation.
    old["ways"]["a4-paired"] = dict(hw="trunk", lanes=4, kerb_l="dr", kerb_r="dr")
    for link in links:
        old["edges"][link["id"]] = [{"from":0., "to":link["lengthM"], "way":"a4-paired"}]
    for key in ("signals","boxes","crossings"):
        for item in fresh[key]:
            xy = item["points"][0] if key == "crossings" else item
            if road.distance(Point(xy)) < 45 and item not in old[key]:
                old[key].append(item)
    dump(out/"markings.json", old)
    kit = read(out/"street_furniture.json")
    plots = [(b["id"], Polygon(b["footprint"]).buffer(0), b["height_m"]) for b in buildings]
    kit["street_context"].update(street_context.build({"edges":links}, [(t,p) for t,p,_ in osm.lines(survey)],
        buildings=plots, tags=street_context.osm_tags(survey),
        shops=[osm._bng([el])[0] for el in shops["elements"] if el["type"]=="node"]))
    new = street_furniture.build(features, survey, BBOX, features, {"edges":links})
    def keep(item):
        return road.distance(Point(item["e"],item["n"]))
    kit["items"] = [i for i in kit["items"] if keep(i) >= 45] + [i for i in new["items"] if 7.4 < keep(i) < 45]
    kit["counts"] = Counter(":".join(str(i[k]) for k in ("k","sign","role") if k in i) for i in kit["items"])
    dump(out/"street_furniture.json", kit)


def flyover_landing(out):
    # The game widens the surface slip to a two-way road. Ease both decks
    # south together as they descend, keeping the parapets off its pavement.
    levels = read(out/"levels.json")
    for deck in levels["decks"]:
        if deck["id"] not in ("osm-2970100", "osm-23556392"):
            continue
        for i, (e, n) in enumerate(deck["line"]):
            if e <= 523550:
                continue
            shift = np.interp(e, [523550, 523610, 523675, 523720, 523778], [0, 1, 5, 8, 14])
            deck["line"][i][1] = round(n - float(shift), 2)
            # Continue the descent across the flat DSM tail to the south verge.
            deck["top"][i] = min(deck["top"][i], round(4.45 + (523778 - e)*.046, 2))
    dump(out/"levels.json", levels)


def finish(out):
    out = Path(out)
    graph = read(out/"graph.json")
    if any(e["id"] == "cromwell-west" for e in graph["edges"]):
        return
    raw = osm.ROOT/"data/raw"
    pbf = osm.pbf_path("london_p1")
    survey = osm.fetch(BBOX, raw/"cromwell.json", osm.MAIN_QUERY+osm.FEATURE_QUERY+osm.GREENERY_QUERY, pbf=pbf)
    features = osm.fetch(BBOX, raw/"cromwell_street.json",
                         street_furniture.SELECTORS+street_furniture.FURNITURE_SELECTORS+markings.NODE_SELECTORS, pbf=pbf)
    def tiles(kind):
        folder = raw/"lidar"/kind
        bbox = (BBOX[0], BBOX[1], BBOX[2], 179000)
        lidar.ensure(bbox, folder, kind)
        return [folder/f"{e}_{n}.tif" for e,n in lidar.tiles(bbox)]
    dtm = tiles("dtm")
    links = connect(graph, dtm)
    road = LineString([(p["e"],p["n"]) for e in links for p in e["points"]])
    ix = read(out/"chunks/index.json")
    dsm = tiles("dsm")
    scenery(out/"chunks", ix, survey, dtm, dsm, links, road)
    dressing(out, survey, features, links, road, dtm, dsm)
    flyover_landing(out)
    structures = read(out/"road_structures.json")
    line = [[p["e"],p["n"],p["h"]] for p in links[1]["points"] if 524823 <= p["e"] <= 524960]
    ground = elevation.sample(dtm, [p[:2] for p in line])
    structures["decks"].append(dict(id="west-cromwell-road:rail", edge=links[1]["id"], line=line,
        half=10.2, ground=np.round(ground,2).tolist(), depth=1.1, parapet="concrete", over="rail",
        ends=[True,True], piers=[], rails=[True]*len(line)))
    structures["counts"]["decks"] = len(structures["decks"])
    dump(out/"road_structures.json", structures)
    dump(out/"chunks/index.json", ix)
    dump(out/"graph.json", graph)
    print("New roads", [(e["id"], e["lengthM"]) for e in links])


if __name__ == "__main__":
    import sys
    finish(sys.argv[1])
