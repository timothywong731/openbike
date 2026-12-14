"""Measure Canary Wharf's sunken plazas and raised walkway into tools/assets/wharf_levels.json (Adams Plaza, Jubilee Place, the Canada
Square link and Crossrail Place's edge). Run by hand with the worldbuild venv (shapely, rasterio, pyproj):

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_wharf_levels_survey.py

Inputs: OpenStreetMap (ODbL) ways by id from Overpass (cached in tools/worldbuild/data/raw/osm_wharf_levels.json) and the EA 1 m LiDAR
DSM and DTM (OGL v3), tiles fetched with worldbuild.lidar when missing. Exits non-zero, naming the site, if OSM lacks an outline.
{"sites": {name: {outline [[e, n]] ccw BNG, floor, street, rim [h per edge], deck [[e, n, h]] | null, osm [way ids]}}}, heights in metres OD:
- floor: the 10th percentile of the DTM inside the outline (the lowest walkable level);
- street: the upper level beside the outline. Not the plain median of the ring 3-6 m outside it: on the Wharf podium that ring is mostly
  buildings (the DTM is interpolated under them) and ground at the plaza's own level, so it reads 6.3 for Adams Plaza (floor 4.5). Instead
  it is the median DTM of the ring's points more than 2 m above the floor; if the 3-6 m ring has under 20 such points (Jubilee Place's
  stair rises beyond it) the 6-12 m, then the 12-20 m ring is used. Adams Plaza's 9.28 agrees with the existing plaza model's upper
  paving at 9.51 m OD (wharf_public.py). Accepted for these four Wharf sites only;
- deck: the DSM every 2 m along the walkway's centreline, where the DSM is 2.5-15 m over the DTM: the top of Adams Plaza Bridge's covered
  shell (OSM covered=yes; its south end lands on Canada Square at 9.6 m OD, 2-3 m under these samples). The samples are median-filtered
  over 5 and an end sample more than 1 m from its neighbour is dropped: the first and last touch a tower or canopy edge;
- rim: one height per outline edge (edge i runs from outline[i] to outline[i + 1]): the median DTM 1-4 m outside it, the ground the
  terrain keeps beside a sunken site, so its retaining walls can stop there;
- cover (adams-plaza and jubilee-place): per edge, one height per 2 m along it, the highest ground within COVER_M either side of it. That
  is the game's terrain once Task 3 levels the outline to its floor with a hard edge (its 2 m grid's nodes from the DTM, those inside the
  outline at the floor, each cell split as MeshBuilders.TerrainTile splits it), which slopes across the edge, and the raw DTM outside it.
  The pieces' cover bands (R16) stand at least this high, so no terrain shows through or beside them.
"""
import json
import sys
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "tools/worldbuild/data/raw"
OUT = Path(__file__).resolve().parent / "wharf_levels.json"
sys.path.insert(0, str(ROOT / "tools/worldbuild"))
from worldbuild import elevation, lidar  # noqa: E402

TO_BNG = Transformer.from_crs(4326, 27700, always_xy=True)
# Adams Plaza: the pedestrian area and its two reflecting channels. Jubilee Place: the Jubilee Plaza and Reuters Plaza pedestrian areas
# (the mall itself is underground). Crossrail Place: the building. The link: the covered footbridge, 'Adams Plaza Bridge', that runs
# from One Canada Square's north side past Five Canada Square. OSM maps no other raised link between the two, so this way (704503449)
# stands for the Canada Square link.
SITES = {"adams-plaza": [342133421, 703111137, 703111138], "jubilee-place": [140132507, 140132513],
         "crossrail-place-edge": [281015404], "canada-square-link": [704503449]}
ONE_FIVE = [5986754, 175512094]           # One and Five Canada Square: the link must lie within LINK_REACH of both
LINK_REACH, LINK_WIDTH = 20.0, 6.0        # m; the footbridge is a mapped line, so its outline is the line grown by LINK_WIDTH / 2
SUNKEN = ("adams-plaza", "jubilee-place")  # Task 3 levels these outlines to their floor
COVER_M, CELL_M = 2.9, 2.0                # the cover band's reach either side of an edge (R16: a cell's diagonal and a margin); the game's grid


def osm_ways():
    cache = RAW / "osm_wharf_levels.json"
    ids = sorted({i for v in SITES.values() for i in v} | set(ONE_FIVE))
    if not cache.exists():
        from worldbuild import net
        query = f"[out:json][timeout:60];way(id:{','.join(map(str, ids))});out geom;"
        cache.write_text(net.request("POST", "https://overpass-api.de/api/interpreter", data={"data": query}).text, encoding="utf-8")
    doc = json.loads(cache.read_text(encoding="utf-8"))
    return {e["id"]: [TO_BNG.transform(p["lon"], p["lat"]) for p in e["geometry"]] for e in doc["elements"] if e["type"] == "way"}


def grid(poly, step=1.0):
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(y0, y1, step) + step / 2)
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    return pts[contains_xy(poly, pts[:, 0], pts[:, 1])]


def tiles(kind, bbox):
    d = RAW / "lidar" / kind
    lidar.ensure(bbox, d, kind)
    return [d / f"{e}_{n}.tif" for e, n in lidar.tiles(bbox)]


def survey_site(name, shapes, dtm, dsm, centreline=None):
    outline = orient(unary_union(shapes), 1.0)
    if outline.geom_type != "Polygon":
        sys.exit(f"{name}: the OSM ways {SITES[name]} do not join into one outline")
    inside = elevation.sample(dtm, grid(outline))
    floor = float(np.nanpercentile(inside, 10))
    street = None
    for near, far in ((3, 6), (6, 12), (12, 20)):
        ring = elevation.sample(dtm, grid(outline.buffer(far).difference(outline.buffer(near))))
        upper = ring[ring > floor + 2]
        if street is None and near == 3:
            street = float(np.nanmedian(ring))            # no upper level beside the outline: its own surroundings
        if upper.size >= 20:
            street = float(np.nanmedian(upper))
            break
    deck = None
    if centreline is not None:
        pts = np.array([centreline.interpolate(d).coords[0] for d in np.arange(0, centreline.length, 2.0)])
        h, g = elevation.sample(dsm, pts), elevation.sample(dtm, pts)
        keep = (h - g >= 2.5) & (h - g <= 15)
        deck = [[round(float(e), 2), round(float(n), 2), round(float(z), 2)] for (e, n), z in zip(pts[keep], clean(h[keep]))]
        while len(deck) > 2 and abs(deck[0][2] - deck[1][2]) > 1:
            deck.pop(0)
        while len(deck) > 2 and abs(deck[-1][2] - deck[-2][2]) > 1:
            deck.pop()
    ring = list(outline.simplify(.3).exterior.coords)[:-1]
    site = dict(outline=[[round(e, 2), round(n, 2)] for e, n in ring], floor=round(floor, 2), street=round(street, 2),
                rim=[round(r, 2) for r in rims(ring, dtm)], deck=deck, osm=SITES[name])
    if name in SUNKEN:
        site["cover"] = cover(site["outline"], site["floor"], dtm)
    return site


def clean(h, window=5):
    """A running median over `window` samples (fewer at the ends)."""
    k = window // 2
    return np.array([np.median(h[max(0, i - k):i + k + 1]) for i in range(len(h))])


def rims(ring, dtm):
    """The median DTM 1-4 m outside each edge of a ccw ring, sampled every metre along it."""
    out = []
    for (e0, n0), (e1, n1) in zip(ring, ring[1:] + ring[:1]):
        length = np.hypot(e1 - e0, n1 - n0)
        ue, un = (e1 - e0) / length, (n1 - n0) / length          # outward normal of a ccw edge: (un, -ue)
        pts = [(e0 + ue * t + un * d, n0 + un * t - ue * d) for t in np.arange(.5, length, 1.0) for d in (1.5, 2.5, 3.5)]
        out.append(float(np.nanmedian(elevation.sample(dtm, np.array(pts)))))
    return out


def ground(pts, poly, floor, dtm):
    """The game's terrain at pts with poly levelled to floor: bilinear DTM at the CELL_M grid's nodes (BNG multiples of CELL_M), nodes
    inside poly at floor, and each cell's two triangles split from its south-east to its north-west corner (MeshBuilders.TerrainTile)."""
    c, r = np.floor(pts[:, 0] / CELL_M), np.floor(pts[:, 1] / CELL_M)
    fx, fy = pts[:, 0] / CELL_M - c, pts[:, 1] / CELL_M - r

    def node(dc, dr):
        e, n = (c + dc) * CELL_M, (r + dr) * CELL_M
        return np.where(contains_xy(poly, e, n), floor, elevation.sample(dtm, np.column_stack([e, n])))
    a, b, up, d = node(0, 0), node(1, 0), node(0, 1), node(1, 1)
    return np.where(fx + fy <= 1, a + fx * (b - a) + fy * (up - a), d + (1 - fx) * (up - d) + (1 - fy) * (b - d))


def cover(ring, floor, dtm, step=2.0):
    """Per edge of a ccw ring, per `step` m along it: the highest ground within COVER_M of the edge (see the module docstring), in cm
    rounded up."""
    poly, out = Polygon(ring), []
    offsets = np.arange(-COVER_M, COVER_M + 1e-6, .2)
    for (e0, n0), (e1, n1) in zip(ring, ring[1:] + ring[:1]):
        length = np.hypot(e1 - e0, n1 - n0)
        ue, un = (e1 - e0) / length, (n1 - n0) / length          # outward normal of a ccw edge: (un, -ue)
        row = []
        for t0 in np.arange(0, length, step):
            t, d = (a.ravel() for a in np.meshgrid(np.append(np.arange(t0, min(t0 + step, length), .2), min(t0 + step, length)), offsets))
            pts = np.column_stack([e0 + ue * t + un * d, n0 + un * t - ue * d])
            h = max(np.nanmax(ground(pts, poly, floor, dtm)), np.nanmax(elevation.sample(dtm, pts[d >= 0])))
            row.append(float(np.ceil(h * 100) / 100))
        out.append(row)
    return out


def main():
    ways = osm_ways()
    for name, ids in SITES.items():
        if any(i not in ways for i in ids):
            sys.exit(f"{name}: OSM has no outline (missing ways {[i for i in ids if i not in ways]})")
    link = LineString(ways[SITES["canada-square-link"][0]])
    far = [i for i in ONE_FIVE if Polygon(ways[i]).distance(link) > LINK_REACH]
    if far:
        sys.exit(f"canada-square-link: the mapped footbridge is not within {LINK_REACH} m of OSM way(s) {far}")
    shapes = {n: [Polygon(ways[i]) for i in ids] for n, ids in SITES.items() if n != "canada-square-link"}
    shapes["canada-square-link"] = [link.buffer(LINK_WIDTH / 2, cap_style=2)]
    allpts = np.array([p for w in ways.values() for p in w])
    bbox = (*(allpts.min(axis=0) - 20), *(allpts.max(axis=0) + 20))
    dtm, dsm = tiles("dtm", bbox), tiles("dsm", bbox)
    sites = {n: survey_site(n, shapes[n], dtm, dsm, link if n == "canada-square-link" else None) for n in SITES}
    OUT.write_text(json.dumps({"note": "tools/assets/_wharf_levels_survey.py: OSM (ODbL) and EA LiDAR 1 m DSM/DTM (OGL v3); metres, OD",
                               "sites": sites}, indent=1) + "\n", encoding="utf-8")
    for n, s in sites.items():
        print(n, "floor", s["floor"], "street", s["street"], "deck", None if s["deck"] is None else len(s["deck"]))


if __name__ == "__main__":
    main()
