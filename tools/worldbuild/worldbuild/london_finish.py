"""Finish the London road surfaces against the final (post-railway) 2 m grid.

Uses only the baked layers so the pass also upgrades a 1.8.4 survey offline.
Coordinates below are OSGB metres from the same OSM survey as the graph.
"""
import json
from pathlib import Path

import numpy as np
import shapely
from shapely import LineString, Point, STRtree

from .chunks import dump, edge_life, runs
from .geo import road_points
from .roads import resample


def read(path):
    return json.loads(path.read_bytes())


def axis(edge):
    return LineString([(p["e"], p["n"]) for p in edge["points"]])


def exhibition(edges):
    # Between the two surveyed lines 2693172 and 897247528, continuing along 34401602.
    # Reuse both junction nodes so every existing saved segment keeps its identity.
    south, north = edges["cromwell-road"], edges["kensington-gore"]
    a, b = south["points"][-1], north["points"][-1]
    samples = np.array([[a["e"], a["n"], a["h"]], [526874, 179050, 9.00],
                        [526854, 179176, 9.62], [526835, 179302, 10.44], [526816, 179428, 12.94],
                        [526809, 179481, 14.51], [526805, 179558, 16.76], [526800, 179640, 19.44],
                        [b["e"], b["n"], b["h"]]])
    xy = np.array(resample(samples[:, :2].tolist(), 1.99, closed=False))
    x = np.convolve(np.pad(xy[:, 0], 9, mode="edge"), np.ones(19)/19, mode="valid")
    xy[:, 0] = x + np.linspace(a["e"]-x[0], b["e"]-x[-1], len(x))
    z = np.interp(xy[:, 1], samples[:, 1], samples[:, 2])
    pts = [dict(zip(("e", "n", "h", "lat", "lon"), q)) for q in road_points(xy, z)]
    pts[0], pts[-1] = a, b
    edge = dict(id="exhibition-road", roadName="Exhibition Road", widthM=8., cars=False,
                points=pts, **{"from": south["to"], "to": north["to"]})
    edge["lengthM"] = round(axis(edge).length, 2)
    return edge


# Part of 320040501 becomes the ridden edge at Temple. The unshared part
# and the narrow links on King Street are missing from the side-street bake.
LINKS = [
    ("1062_361", 320040501, 8.9, [(531112.92,180813.43), (531099.57,180811.66), (531081.16,180808.77),
                                  (531054.49,180803.95), (531019.1,180797.11), (531008.76,180795.14),
                                  (530986.25,180789.57), (530935.01,180776.16), (530901.28,180766.25)]),
    ("1044_357", 988981511, 5.2, [(522317.09,178640.54), (522327.14,178639.82)]),
    ("1044_357", 1012624391, 4.8, [(522367.09,178638.5), (522375.54,178637.86)]),
    ("1044_357", 890854851, 4.8, [(522375.54,178637.86), (522388.92,178636.76), (522406.06,178634.5),
                                 (522418.82,178631.95), (522425.08,178630.37)]),
    ("1044_357", 1012624394, 3.6, [(522425.08,178630.37), (522434.08,178628.09)]),
    ("1044_357", 1012624393, 3.2, [(522434.08,178628.09), (522444.3,178625.5)]),
    ("1045_357", 988981523, 5.2, [(522587.41,178586.83), (522609.63,178584.52)]),
    ("1046_357", 1012624409, 3., [(523065.6,178552.8), (523054.19,178551.47), (523046.34,178551.15)]),
    ("1046_357", 312263571, 3., [(523046.34,178551.15), (523015.31,178551.56)]),
]


# The Embankment crosses a chunk seam.
LINKS.append(("1061_361", *LINKS[0][1:]))


def profile(edge, xy):
    p = edge["points"]
    distances = shapely.line_locate_point(axis(edge), shapely.points(xy))
    cumulative = np.r_[0, np.cumsum(np.linalg.norm(np.diff(axis(edge).coords, axis=0), axis=1))]
    return np.interp(distances, cumulative, [q["h"] for q in p])


def streets(chunks, edges):
    link = edges["exhibition-road"]
    road = axis(link)
    pavements, _, _ = edge_life({}, [link], {})
    for cid in sorted({"1053_358", "1053_359"} | {row[0] for row in LINKS}):
        folder = chunks / cid
        w = read(folder / "world.json")
        if cid.startswith("1053_"):
            w["roads"] = [r for r in w["roads"] if r["name"] != "Exhibition Road"]
            w["trees"] = [q for q in w["trees"] if road.distance(Point(q[:2])) > 4.8]
            paths = read(folder/"footpaths.json")
            for edge, side, pts in pavements:
                for part in runs(pts, bounds(cid)):
                    key = f"{cid}/{len(paths['paths'])}/pavement-{side}-{edge}"
                    paths["paths"].append(dict(id=key, kind="pavement", closed=False, points=part))
            dump(folder/"footpaths.json", paths)
            barriers = read(folder / "barriers.json")
            barriers["barriers"] = [q for q in barriers["barriers"] if q["road"] != "Exhibition Road"
                                    and road.distance(Point(q["e"], q["n"])) > q["width_m"]/2+5]
            dump(folder / "barriers.json", barriers)
            # The surface is flush. Preserve the footways and side entrances but seat them at the plaza level.
            for r in w["roads"]:
                xy = np.array([p[:2] for p in r["points"]])
                dist = shapely.distance(road, shapely.points(xy))
                if dist.min() < 13:
                    for p, h, f in zip(r["points"], profile(link, xy), np.clip((dist-9)/4, 0, 1)):
                        p[2] = round(float(h*(1-f)+p[2]*f), 3)
        for tile, way, width, pts in LINKS:
            if tile != cid:
                continue
            host = edges["victoria-embankment-b" if way == 320040501 else "king-street"]
            for part in shapely.get_parts(LineString(pts).intersection(shapely.box(*bounds(cid)))):
                if part.length < .5 or any(r["id"] == f"osm-{way}" for r in w["roads"]):
                    continue
                xy = resample(list(part.coords), 3., closed=False)
                w["roads"].append(dict(id=f"osm-{way}", name=host["roadName"], width_m=width, closed=False,
                                       rideable=False, points=road_points(xy, profile(host, xy))))
        dump(folder / "world.json", w)


def bounds(cid):
    x, y = (int(v)*500 for v in cid.split("_"))
    return x, y, x+500, y+500


def underbridges(chunks, grids, edges):
    # The 2 m terrain follows the bridge deck here. The riverside road must stay at
    # the level of the cycle track through the arch, even where both ways are flat.
    profiles = {
        "victoria-embankment-b": {424889275},
        "upper-thames-street-c": {1525862299, 847806510, 1185517533, 1185517534, 1131169153},
        "blackfriars-bridge": {227372658, 35900748, 414225409},
    }
    for cid in ("1061_361", "1063_361", "1065_361"):
        path = chunks / cid / "world.json"
        world = read(path)
        for r in world["roads"]:
            way = int(r["id"].split("-")[1])
            xy = np.array([p[:2] for p in r["points"]])
            host = next((k for k, ids in profiles.items() if way in ids), None)
            if way == 182772640:  # Strand Underpass, below the Waterloo approach
                heights = np.minimum([p[2] for p in r["points"]], 4.49)
            elif host:
                heights = profile(edges[host], xy)
            else:
                continue
            for p, z in zip(r["points"], heights):
                p[2] = round(float(z), 3)
            if host != "blackfriars-bridge":
                lower(grids, xy, heights, r["width_m"]/2 + 1.8)
        dump(path, world)


def peak(a, size):
    return np.lib.stride_tricks.sliding_window_view(np.pad(a, size//2, mode="edge"), size).max(axis=1)


def cuttings(edges, grids):
    """Scan both verges every two metres for steep returns from the lower road to a higher street."""
    index = STRtree([axis(e) for e in edges.values()])
    for edge in edges.values():
        xy = np.array(axis(edge).coords)
        z = np.array([q["h"] for q in edge["points"]])
        v = np.gradient(xy, axis=0)
        normal = np.column_stack((-v[:, 1], v[:, 0])) / np.maximum(np.linalg.norm(v, axis=1)[:, None], .01)
        for name, sign in (("left", 1), ("right", -1)):
            face = xy + sign*normal*(edge["widthM"]/2+1.18)
            def height_at(d):
                a = face + sign*normal*d
                return np.array([grids[tile][round(y/2)%250, round(x/2)%250] if (tile := (round(x/2)//250, round(y/2)//250)) in grids else np.nan
                                 for x, y in a])
            outer = np.maximum(height_at(3.3), height_at(4.3))
            rise = outer-z
            # Avoid wrapping gentle hills or a park verge in masonry.
            steep = (rise > 1.65) & (outer-height_at(0) > 1.22)
            # Bridge approaches can touch an upper road. Keep the entire wall out of every rideable lane.
            close = index.query(shapely.points(face), predicate="dwithin", distance=2.95)[0]
            ok = peak(steep, size=5) & (rise > .59)
            ok[close] = False
            if edge["id"] == "blackfriars-underpass":
                # Stop at the portal. The upper road and abutments occupy the east side.
                ok &= face[:, 0] < 531625
            for start, end in np.diff(np.r_[False, ok, False].astype(int)).nonzero()[0].reshape(-1, 2):
                if end-start < 5 or not steep[start:end].any():
                    continue
                p = face[start:end]
                if np.linalg.norm(np.diff(p, axis=0), axis=1).max() > 4:
                    continue
                top = peak(outer[start:end], 3) + .13
                yield dict(id=f"{edge['id']}:cut-{name}-{start}", edge=edge["id"], side=name, kind="brick",
                           line=np.column_stack((p, z[start:end])).round(2).tolist(), top=top.astype(float).round(2).tolist())


def lower(grids, line, heights, width, flat=False):
    """Recess the grid below a road ribbon or wall foot, writing both copies at tile seams."""
    shape = LineString(line)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    for x, y in grids:
        x0, y0 = x*500, y*500
        if shape.distance(shapely.box(x0, y0, x0+500, y0+500)) > width:
            continue
        grid = grids[x, y]
        j, i = np.indices(grid.shape)
        west, south, east, north = shape.bounds
        mask = (x0+i*2 >= west-width) & (x0+i*2 <= east+width) & (y0+j*2 >= south-width) & (y0+j*2 <= north+width)
        j, i = j[mask], i[mask]
        pts = shapely.points(x0+i*2, y0+j*2)
        hit = shapely.distance(pts, shape) <= width
        h = np.interp(shapely.line_locate_point(shape, pts[hit]), lengths, heights)
        idx = j[hit], i[hit]
        grid[idx] = h if flat else np.minimum(grid[idx], h)


def finish(out):
    out = Path(out)
    graph = read(out/"graph.json")
    edges = {e["id"]: e for e in graph["edges"]}
    if "exhibition-road" in edges:
        return
    link = exhibition(edges)
    edges[link["id"]] = link
    graph["edges"].append(link)
    chunks = out/"chunks"
    index = read(chunks/"index.json")
    grids = {tuple(map(int, c["id"].split("_"))): np.fromfile(chunks/c["id"]/"terrain.r32", "<f4").reshape(251,251)
             for c in index["chunks"]}
    streets(chunks, edges)
    lower(grids, axis(link).coords, [q["h"] for q in link["points"]], 10, flat=True)
    for _, way, width, p in LINKS:
        host = edges["victoria-embankment-b" if way == 320040501 else "king-street"]
        xy = resample(p, 3., closed=False)
        lower(grids, xy, profile(host, xy), width/2+1.45)
    underbridges(chunks, grids, edges)
    structures = read(out/"road_structures.json")
    walls = list(cuttings(edges, grids))
    old = structures["walls"]
    keep = [w for w in old if not any(v["edge"] == w["edge"] and v["side"] == w["side"]
                                      and LineString(w["line"]).distance(LineString(v["line"])) < 3 for v in walls)]
    structures["walls"] = keep + walls
    structures["counts"]["walls"] = len(keep)+len(walls)
    for wall in walls:
        p = np.array(wall["line"])
        lower(grids, p[:,:2], p[:,2], 2.4)
    for c in index["chunks"]:
        folder = chunks/c["id"]
        terrain = folder/"terrain.r32"
        data = grids[tuple(map(int, c["id"].split("_")))].tobytes()
        if data != terrain.read_bytes():
            terrain.write_bytes(data)
        c["bytes"] = sum(p.stat().st_size for p in folder.iterdir() if p.name != "terrain.r32.prerail")
    dump(chunks/"index.json", index)
    dump(out/"road_structures.json", structures)
    dump(out/"graph.json", graph)
    print(f"Exhibition Road {link['lengthM']} m, {len(walls)} retaining walls fitted, {len(keep)} retained")


if __name__ == "__main__":
    import sys
    finish(sys.argv[1])
