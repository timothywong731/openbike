"""Measure the Regent's Park terraces, lodges and the London Central Mosque from open data into tools/assets/regents_survey.json.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_regents_survey.py

Run by hand with the worldbuild venv (shapely, rasterio): it needs the network's chunk data (game/world_data/london_p1, the OSM
footprints, ODbL) and the EA LiDAR 1 m composite tiles (tools/worldbuild/data/raw/lidar/{dsm,dtm}, OGL v3), which a checkout gets with
./build.ps1 -World. regents.py and mosque.py (Blender) read only the JSON, so they build without either. Each terrace part is the
union of its OSM ways (tools/assets/_regents.py), counter-clockwise, simplified by 0.25 m, in metres east and north of the terrace's
origin. Heights are metres OD:
- ground: the pavement the raised ground floor stands over: the DTM's 90th percentile 3-7 m in front of the dressed (front) edges,
  past the basement area, or its median 2 m out where that is higher; base: the DTM's lowest point on the footprint;
- cornice: the median of the front's skyline (the DSM's highest point 0.5-5 m inside the front, every 2 m), the parapet line;
- top: the DSM's 90th percentile 2-10 m behind the front (the attic or mansard a rider sees; rear wings and mews left out).
"""
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _regents as spec  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LIDAR = ROOT / "tools/worldbuild/data/raw/lidar"
OUT = Path(__file__).resolve().parent / "regents_survey.json"
FRONT_DEG = 60.0  # an edge is on the front when its outward normal is within this of the front's bearing
MOSQUE = 5983916


def footprints():
    found = {}
    for f in sorted(glob.glob(str(ROOT / "game/world_data/london_p1/chunks/*/world.json"))):
        for b in json.loads(Path(f).read_text(encoding="utf-8"))["buildings"]:
            if b["id"][4:].isdigit():
                found.setdefault(int(b["id"][4:]), Polygon(b["footprint"]))
    return found


class Lidar:
    def __init__(self, e0, n0, e1, n1):
        self.arr = {}
        for kind in ("dsm", "dtm"):
            paths = []
            for p in glob.glob(str(LIDAR / kind / "*.tif")):
                e, n = (int(v) for v in Path(p).stem.split("_"))
                if e < e1 and e + 500 > e0 and n < n1 and n + 500 > n0:
                    paths.append(p)
            srcs = [rasterio.open(p) for p in paths]
            try:
                a, tf = merge(srcs, bounds=(e0, n0, e1, n1), nodata=np.nan, dtype="float32")
            finally:
                for s in srcs:
                    s.close()
            a = a[0]
            a[a < -1e30] = np.nan
            self.arr[kind] = (a, tf)

    def at(self, kind, pts):
        a, tf = self.arr[kind]
        p = np.asarray(pts, float).reshape(-1, 2)
        c = ((p[:, 0] - tf.c) / tf.a).astype(int)
        r = ((p[:, 1] - tf.f) / tf.e).astype(int)
        ok = (c >= 0) & (c < a.shape[1]) & (r >= 0) & (r < a.shape[0])
        out = np.full(len(p), np.nan)
        out[ok] = a[r[ok], c[ok]]
        return out


def grid(poly, step=1.0):
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(y0, y1, step) + step / 2)
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    from shapely import contains_xy
    return pts[contains_xy(poly, pts[:, 0], pts[:, 1])]


def along(a, b, step):
    n = max(1, int(math.dist(a, b) / step))
    return [(a[0] + (b[0] - a[0]) * (i + .5) / n, a[1] + (b[1] - a[1]) * (i + .5) / n) for i in range(n)]


def outward(a, b):
    """The outward normal of edge a -> b of a counter-clockwise ring."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    return dy / length, -dx / length


def front_edges(ring, bearing=None, toward=None, poly=None):
    out = []
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        if math.dist(a, b) < .8:
            continue
        nx, ny = outward(a, b)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if poly is not None and any(poly.contains(Point(mx + nx * d, my + ny * d)) for d in range(1, 16)):
            continue  # faces a courtyard or a wing of the same block
        if toward is not None:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            tx, ty = toward[0] - mx, toward[1] - my
            want = math.atan2(tx, ty)
        else:
            want = math.radians(bearing)
        dev = abs((math.degrees(math.atan2(nx, ny) - want) + 180) % 360 - 180)
        if dev <= FRONT_DEG:
            out.append(i)
    return out


def chain(ring, edges):
    """The front edges in order round the ring, starting after the longest stretch of other edges (the back): [(a, b), ...]."""
    if not edges:
        return []
    n = len(ring)
    s = set(edges)

    def gap(i):   # the length of the non-front edges just before edge i
        total, j = 0.0, (i - 1) % n
        while j not in s:
            total += math.dist(ring[j], ring[(j + 1) % n])
            j = (j - 1) % n
        return total
    starts = [i for i in edges if (i - 1) % n not in s] or [edges[0]]
    start = max(starts, key=gap)
    order = [(start + k) % n for k in range(n) if (start + k) % n in s]
    return [(ring[i], ring[(i + 1) % n]) for i in order]


def part_survey(poly, front, lid, origin, cupolas=False):
    ring = list(orient(poly, 1.0).exterior.coords)[:-1]
    idx = front_edges(ring, front.get("front"), front.get("toward"), poly)
    edges = chain(ring, idx)
    inside, outside = [], []
    for a, b in edges:
        nx, ny = outward(a, b)
        for x, y in along(a, b, 1.0):
            inside.append((x - nx * 1.5, y - ny * 1.5))
            outside.append((x + nx * 2.0, y + ny * 2.0))
    ground = float(np.nanmedian(lid.at("dtm", outside)))   # 2 m out: the basement area's floor where a terrace has one
    # Nash's raised ground floor stands over the pavement, beyond the area: the pavement 3-7 m out (its 90th percentile) when it is
    # higher; the walls still go down to the lowest ground (base), so the area shows the plinth with no gap.
    pavement = []
    for a, b in edges:
        nx, ny = outward(a, b)
        pavement += [(x + nx * d, y + ny * d) for x, y in along(a, b, 1.0) for d in range(3, 8)]
    ground = max(ground, float(np.nanpercentile(lid.at("dtm", pavement), 90)))
    band = []  # the roof a rider sees: 2-10 m behind the front
    for a, b in edges:
        nx, ny = outward(a, b)
        band += [(x - nx * d, y - ny * d) for x, y in along(a, b, 1.0) for d in range(2, 11)]
    band = [p for p in band if poly.contains(Point(p))]
    top = float(np.nanpercentile(lid.at("dsm", band), 90))
    base = float(np.nanmin(lid.at("dtm", np.vstack([grid(poly), np.array(ring)]))))
    # The front's skyline: the DSM's highest point 0.5-5 m inside the front, every 2 m along it (porticoes, pediments, attics)
    skyline = []
    for a, b in edges:
        nx, ny = outward(a, b)
        for x, y in along(a, b, 2.0):
            skyline.append(round(float(np.nanmax(lid.at("dsm", [(x - nx * d, y - ny * d) for d in np.arange(.5, 5.01, .5)]))), 1))
    cornice = float(np.nanmedian(skyline))  # the parapet line along the front; porticoes and attics stand above it
    roof = poly.buffer(-1.6, join_style=2).simplify(.3)
    if roof.geom_type == "MultiPolygon":
        roof = max(roof.geoms, key=lambda g: g.area)
    # Chimney stacks on the party walls: along the outline's long axis every 7.5 m (three windows a house), inside the roof
    rect = list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    sides = sorted(((rect[i], rect[(i + 1) % 4]) for i in range(4)), key=lambda s: -math.dist(*s))
    (a0, a1), (b0, b1) = sides[0], sides[1]
    mid = LineString([((a0[0] + b1[0]) / 2, (a0[1] + b1[1]) / 2), ((a1[0] + b0[0]) / 2, (a1[1] + b0[1]) / 2)])
    chimneys = [mid.interpolate(d) for d in np.arange(3.75, mid.length, 7.5)]
    keep = roof.buffer(-1.0)
    chimneys = [(p.x, p.y) for p in chimneys if keep.contains(p)]
    peaks = []
    if cupolas:  # the pointed domes: DSM points 0.6 m over the roof band, the highest within 3 m, 4 m apart
        pts = grid(poly, 0.5)
        h = lid.at("dsm", pts)
        for k in np.argsort(-h):
            if h[k] < top + 0.6:
                break
            if all(math.dist(pts[k], (q[0], q[1])) > 4 for q in peaks):
                peaks.append((float(pts[k][0]), float(pts[k][1]), float(h[k])))
    o = origin
    loc = lambda p: [round(p[0] - o[0], 3), round(p[1] - o[1], 3)]
    return dict(
        ground=round(ground, 2), base=round(base, 2), cornice=round(cornice, 2), top=round(top, 2),
        footprint=[loc(p) for p in ring], front=[[loc(a), loc(b)] for a, b in edges], roof=[loc(p) for p in list(orient(roof, 1.0).exterior.coords)[:-1]],
        chimneys=[loc(p) for p in chimneys], peaks=[loc(p) + [round(p[2], 2)] for p in peaks], skyline=skyline)


def arch_between(pa, pb, lid, origin):
    """The two nearest front ends of consecutive parts, and the ground between them."""
    ends = lambda p: [p["front"][0][0], p["front"][-1][1]]
    a, b = min(((x, y) for x in ends(pa) for y in ends(pb)), key=lambda q: math.dist(*q))
    mid = [((a[0] + b[0]) / 2 + origin[0], (a[1] + b[1]) / 2 + origin[1])]
    return dict(a=a, b=b, ground=round(float(np.nanmedian(lid.at("dtm", mid))), 2))


def link_between(pav, block, bearing, lid, origin):
    """Chester Terrace's thin triumphal arches (list entry 1271885): an end pavilion stands forward of the main block across its
    private road, and the arch spans the road from the pavilion's back to the block's front, near the pavilion's end nearer the
    block's middle. The arch's line is where the DSM over the road stands highest, 0.5-6 m in from that end; a and b where the line
    leaves the pavilion and meets the block; ground the DTM's median along it, top the DSM's 90th percentile (its blocking course);
    inner the way along the road to the block's middle (the arch's inner elevation faces it)."""
    nx, ny = math.sin(math.radians(bearing)), math.cos(math.radians(bearing))   # the way the front faces
    tx, ty = -ny, nx
    along = [x * tx + y * ty for x, y in pav.exterior.coords]
    mid = block.centroid.x * tx + block.centroid.y * ty
    sc = pav.centroid.x * nx + pav.centroid.y * ny
    end, inward = (max(along), -1) if mid > max(along) else (min(along), 1)

    def span(t):
        c = (tx * t + nx * sc, ty * t + ny * sc)   # on the pavilion's line across the road
        line = LineString([(c[0] + nx * 300, c[1] + ny * 300), (c[0] - nx * 300, c[1] - ny * 300)])
        s = lambda p: p[0] * nx + p[1] * ny
        a = min((p for g in getattr(line.intersection(pav), "geoms", [line.intersection(pav)]) for p in g.coords), key=s)
        b = max((p for g in getattr(line.intersection(block), "geoms", [line.intersection(block)]) for p in g.coords), key=s)
        return a, b

    def over_road(t):
        a, b = span(t)
        return float(np.nanmedian(lid.at("dsm", [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in np.linspace(.15, .85, 9)])))
    t = max(np.arange(.5, 6.01, .25), key=lambda k: over_road(end + inward * k))
    a, b = span(end + inward * t)
    pts = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in np.linspace(0, 1, 13)]
    loc = lambda p: [round(p[0] - origin[0], 3), round(p[1] - origin[1], 3)]
    return dict(a=loc(a), b=loc(b), ground=round(float(np.nanmedian(lid.at("dtm", pts))), 2), inner=[round(-tx * inward, 3), round(-ty * inward, 3)],
                top=round(float(np.nanpercentile(lid.at("dsm", pts[2:-2]), 90)), 2))


def main():
    fps = footprints()
    out = {"note": "tools/assets/_regents_survey.py: OSM footprints (ODbL) and EA LiDAR 1 m DSM/DTM (OGL v3) heights, m OD",
           "terraces": {}, "lodges": {}}
    for t in spec.TERRACES:
        polys = [unary_union([fps[w] for w in p["ways"]]).buffer(.05, join_style=2).buffer(-.05, join_style=2).simplify(.25) for p in t["parts"]]
        for p, poly in zip(t["parts"], polys):
            assert poly.geom_type == "Polygon", (t["name"], p["ways"], poly.geom_type)
        allp = unary_union(polys)
        origin = (round(allp.centroid.x, 1), round(allp.centroid.y, 1))
        x0, y0, x1, y1 = allp.bounds
        lid = Lidar(x0 - 20, y0 - 20, x1 + 20, y1 + 20)
        own = {w for p in t["parts"] for w in p["ways"]}
        # the buildings within 3 m (regents.py keeps cornices, windows and railings out of them)
        near = {w: fp for w, fp in fps.items() if w not in own and fp.distance(allp) < 3.0}
        parts = [part_survey(poly, t, lid, origin, cupolas=t.get("domes", False)) for poly in polys]
        arches = [arch_between(parts[i], parts[j], lid, origin) for i, j in t.get("arches", [])]
        links = [link_between(polys[i], polys[j], t["front"], lid, origin) for i, j in t.get("links", [])]
        loc = lambda p: [round(p[0] - origin[0], 2), round(p[1] - origin[1], 2)]
        neighbours = [dict(id=f"osm-{w}", footprint=[loc(p) for p in list(fp.exterior.coords)[:-1]]) for w, fp in sorted(near.items())]
        out["terraces"][t["name"]] = dict(origin=list(origin), parts=parts, arches=arches, links=links, neighbours=neighbours)
        print(t["name"], origin, [(p["ground"], p["cornice"], p["top"], len(p["front"])) for p in parts])
    for lodge in spec.LODGES:
        poly = unary_union([fps[w] for w in lodge["ways"]])
        origin = (round(poly.centroid.x, 1), round(poly.centroid.y, 1))
        x0, y0, x1, y1 = poly.bounds
        lid = Lidar(x0 - 10, y0 - 10, x1 + 10, y1 + 10)
        rings = [list(orient(p, 1.0).exterior.coords)[:-1] for p in getattr(poly, "geoms", [poly])]
        around = [(x + dx, y + dy) for ring in rings for x, y in ring for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                  if not poly.contains(Point(x + dx, y + dy))]
        ground = float(np.nanmedian(lid.at("dtm", around)))
        h = lid.at("dsm", grid(poly, .5))
        if "roof_over" in lodge:
            h = h[h > ground + lodge["roof_over"]]
        # eaves and top: the DSM's 40th and 98th percentiles; under a canopy (No 12 Park Square East's garden office) its own flat
        # roof shows between the branches at the low quartile (its median is the canopy's)
        lo, hi = (25, 50) if lodge.get("under_canopy") else (40, 98)
        # the buildings within 3 m, as the terraces' (Clarence Gate Lodge stands against Clarence Terrace)
        near = {w: fp for w, fp in fps.items() if w not in lodge["ways"] and fp.distance(poly) < 3.0}
        loc = lambda p: [round(p[0] - origin[0], 2), round(p[1] - origin[1], 2)]
        out["lodges"][lodge["name"]] = dict(origin=list(origin), ground=round(ground, 2),
                                           base=round(float(np.nanmin(lid.at("dtm", np.vstack([grid(poly, .5)] + rings)))), 2),
                                           eaves=round(float(np.nanpercentile(h, lo)), 2), top=round(float(np.nanpercentile(h, hi)), 2),
                                           footprints=[[[round(x - origin[0], 3), round(y - origin[1], 3)] for x, y in ring] for ring in rings],
                                           neighbours=[dict(id=f"osm-{w}", footprint=[loc(q) for q in list(fp.exterior.coords)[:-1]])
                                                       for w, fp in sorted(near.items())])
        print(lodge["name"], {k: v for k, v in out["lodges"][lodge["name"]].items() if k != "neighbours"})
    # The mosque: its OSM outline (way 5983916), the courtyard ranges' roofs, the dome and the minaret where the DSM peaks
    poly = fps[MOSQUE]
    x0, y0, x1, y1 = poly.bounds
    lid = Lidar(x0 - 15, y0 - 15, x1 + 15, y1 + 15)
    pts = grid(poly.buffer(8), .5)
    h = lid.at("dsm", pts)
    k = int(np.nanargmax(h))
    minaret = (float(pts[k][0]), float(pts[k][1]), float(h[k]))
    far = np.hypot(pts[:, 0] - minaret[0], pts[:, 1] - minaret[1]) > 12
    k2 = int(np.nanargmax(np.where(far, h, -1)))
    dome = (float(pts[k2][0]), float(pts[k2][1]), float(h[k2]))
    ring = list(orient(poly, 1.0).exterior.coords)[:-1]
    inner = grid(poly.buffer(-1.5), 1.0)
    ground = float(np.nanmedian(lid.at("dtm", inner)))
    # The dome: the DSM disc standing 15 m over the ground round its peak; its centre and the radius of a disc of equal area
    near = np.hypot(pts[:, 0] - dome[0], pts[:, 1] - dome[1]) < 15
    disc = pts[near & (h > ground + 15)]
    centre = disc.mean(axis=0)
    radius = math.sqrt(len(disc) * .25 / math.pi)
    hin = lid.at("dsm", inner)
    dd = np.hypot(inner[:, 0] - centre[0], inner[:, 1] - centre[1])
    dm = np.hypot(inner[:, 0] - minaret[0], inner[:, 1] - minaret[1])
    hall = hin[(dd > radius + 1.5) & (dd < 22) & (dm > 4)]
    ranges = hin[(dd > 28) & (dm > 4)]
    shaft = pts[(np.hypot(pts[:, 0] - minaret[0], pts[:, 1] - minaret[1]) < 4) & (h > ground + 22)]
    out["mosque"] = dict(way=MOSQUE, footprint=[[round(x, 2), round(y, 2)] for x, y in ring], ground=round(ground, 2),
                         ranges=round(float(np.nanmedian(ranges)), 2), hall=round(float(np.nanpercentile(hall, 60)), 2),
                         minaret=[round(v, 2) for v in minaret], shaft_m=round(2 * math.sqrt(len(shaft) * .25 / math.pi), 2),
                         dome=[round(float(centre[0]), 2), round(float(centre[1]), 2), round(dome[2], 2)], dome_radius=round(radius, 2))
    print("mosque", {k: v for k, v in out["mosque"].items() if k != "footprint"})
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
