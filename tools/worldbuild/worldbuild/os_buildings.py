"""OS OpenMap Local building footprints: the fallback where OpenStreetMap maps no building (owner, 2026-12-14: Chiswick High Road,
King Street and Gunnersbury stood empty; OSM covers about 10 % of Chiswick High Road's frontage there).

Source: OS OpenMap Local, the OS Data Hub's OpenData downloads (no key), area TQ, ESRI Shapefile:
https://api.os.uk/downloads/v1/products/OpenMapLocal/downloads?area=TQ&format=ESRI%C2%AE+Shapefile&redirect
cached as data/raw/os_openmap_local/TQ_Building.{shp,shx,dbf} (gitignored; fetch() downloads and unpacks it once). Release 2026-10.
Licence: Open Government Licence v3.0. Contains OS data (c) Crown copyright and database right 2026.

Merge (infill): OSM wins. An OS polygon is added only where OSM's buildings (every drawn one, extruded or not: a landmark stands in
for some) and the area's other infill cover under OVERLAP of it (then trimmed clear of their walls); it is cut clear of every ridden
road's corridor, drawn side street, bridge and water; it lies within NEAR_M of the network, as OSM's do; and the EA LiDAR (DSM - DTM p75 inside it)
stands it at least MIN_H_M: no structure there, no building (demolished since the survey, or a garage). Heights and bases come from the LiDAR as for an untagged OSM building.
"""
import math
import mmap
import struct
import zipfile
from pathlib import Path

import numpy as np
from shapely import STRtree, make_valid, set_precision
from shapely.errors import GEOSException
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from . import buildings, chunks, net, osm as osmmod, roads

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "raw" / "os_openmap_local"
SHP = DIR / "TQ_Building.shp"
URL = "https://api.os.uk/downloads/v1/products/OpenMapLocal/downloads?area=TQ&format=ESRI%C2%AE+Shapefile&redirect"
ATTRIBUTION = "Contains OS data © Crown copyright and database right 2026 (OS OpenMap Local building outlines, Open Government Licence v3.0)"
OVERLAP = 0.2     # an OS polygon this much covered by OSM (or earlier infill) is OSM's building
MIN_H_M = 3.0     # LiDAR rise (p75) below this: a garage, a shed or a building since demolished
MIN_AREA_M2 = 10.0
PLOT_M, BLOCK_M, BLOCK_M2 = 24.0, 40.0, 1400.0   # plots(): a block over 40 m long or 1 400 m2 is cut into plots of at most 24 m
PARTY_M = 0.05   # the gap plots() leaves between neighbouring plots: footprints round to the cm, so touching plots would overlap
SLIVER_M = 1.0    # a strip narrower than twice this left beside an OSM building (the two surveys differ by a metre or so) is dropped
GAP_M = 0.3       # an OS plot stops this short of an OSM wall, so the two never share a face


def fetch(directory=DIR):
    """Downloads the TQ shapefile zip once and unpacks its building layer and licence."""
    shp = Path(directory) / "TQ_Building.shp"
    if shp.exists():
        return shp
    shp.parent.mkdir(parents=True, exist_ok=True)
    z = shp.parent / "opmplc_essh_tq.zip"
    if not z.exists():
        tmp = z.with_suffix(".part")
        with net.request("GET", URL, stream=True, timeout=600) as r, open(tmp, "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
        tmp.replace(z)
    with zipfile.ZipFile(z) as zf:
        for name in zf.namelist():
            if "/data/TQ_Building." in name or name.endswith("/doc/licence.txt"):
                (shp.parent / Path(name).name).write_bytes(zf.read(name))
    return shp


def _rings(buf, at):
    """The polygons of the shapefile Polygon record whose content starts at byte `at`: clockwise rings are outers, the rest holes."""
    parts, count = struct.unpack_from("<2i", buf, at + 36)
    starts = list(struct.unpack_from(f"<{parts}i", buf, at + 44)) + [count]
    xy = np.frombuffer(buf, "<f8", count * 2, at + 44 + 4 * parts).reshape(-1, 2)
    outers, holes = [], []
    for a, b in zip(starts, starts[1:]):
        ring = xy[a:b]
        signed = np.sum(ring[:-1, 0] * ring[1:, 1] - ring[1:, 0] * ring[:-1, 1])
        (outers if signed < 0 else holes).append(ring)
    polys = [Polygon(o) for o in outers]
    return [Polygon(p.exterior, [h for h in holes if p.contains(Polygon(h).representative_point())]) for p in polys]


def read(bbox, shp=SHP, tiles=None):
    """[(id, Polygon)] of the OS buildings whose box meets bbox (BNG e0, n0, e1, n1) and, given `tiles` (a set of chunk ids), whose
    box centre lies in one of them; id `os-<OS feature ID>`."""
    shp = Path(shp)
    e0, n0, e1, n1 = bbox
    out = []
    with open(shp, "rb") as fs, open(shp.with_suffix(".shx"), "rb") as fx, open(shp.with_suffix(".dbf"), "rb") as fd, \
            mmap.mmap(fs.fileno(), 0, access=mmap.ACCESS_READ) as buf, mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as dbf:
        offsets = np.frombuffer(fx.read(), ">i4", offset=100).reshape(-1, 2)[:, 0].astype(np.int64) * 2 + 8
        header, width = struct.unpack_from("<HH", dbf, 8)
        for k, at in enumerate(offsets.tolist()):
            if struct.unpack_from("<i", buf, at)[0] != 5:
                continue
            x0, y0, x1, y1 = struct.unpack_from("<4d", buf, at + 4)
            if x1 < e0 or x0 > e1 or y1 < n0 or y0 > n1:
                continue
            if tiles is not None and f"{int((x0 + x1) / 2 // chunks.SIZE)}_{int((y0 + y1) / 2 // chunks.SIZE)}" not in tiles:
                continue
            rec = header + k * width
            fid = dbf[rec + 1:rec + 39].decode("ascii").strip()
            for j, poly in enumerate(_rings(buf, at)):
                if poly.is_valid and not poly.is_empty:
                    out.append((f"os-{fid}" + (f"-{j}" if j else ""), poly))
    return out


def osm_footprints(index):
    """Every OSM building polygon (building != no) among the chunk index's elements, drawn or not."""
    els = [el for el, _ in index if "building" in el.get("tags", {}) and el["tags"]["building"] != "no"]
    return [p for _, g, _ in osmmod.polygons({"elements": els}) for p in getattr(g, "geoms", [g]) if not p.is_empty]


def decks(index, water):
    """Water and OSM's bridge ways (any bridge=* way in the chunk index, at its width): OS draws a covered footbridge as a building
    (Adams Plaza's over the dock, which W4's levels draw as a deck), so an OS outline is cut clear of them, never a block from the
    dock floor."""
    out = [Polygon(w["polygon"]).buffer(0) for w in water]
    for el, _ in index:
        t = el.get("tags", {})
        if el["type"] == "way" and t.get("bridge", "no") != "no" and len(el.get("geometry", [])) >= 2:
            out.append(LineString(osmmod._bng(el["geometry"])).buffer(roads.highway_width(t) / 2))
    return out


def plots(poly):
    """A block OS draws whole (a parade with its back ranges: up to 22 700 m2 on King Street) cut across its long axis into plots of
    at most PLOT_M, so each stands at its own LiDAR height and takes a frontage family's wall (3-40 m, 1 400 m2 at most); a smaller
    building is one plot."""
    poly = make_valid(poly)   # an OS ring can touch itself
    rect = np.array(poly.minimum_rotated_rectangle.exterior.coords[:4])
    axis = max((rect[1] - rect[0], rect[2] - rect[1]), key=np.linalg.norm)
    length = float(np.linalg.norm(axis))
    if length <= BLOCK_M and poly.area <= BLOCK_M2:
        return [poly]
    n = max(math.ceil(length / PLOT_M), math.ceil(poly.area / BLOCK_M2))
    u = axis / length
    v = np.array([-u[1], u[0]])
    t = rect @ u
    s = rect @ v
    t0, t1, s0, s1 = t.min(), t.max(), s.min() - 1, s.max() + 1
    out = []
    for i in range(n):
        a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
        a, b = a + (PARTY_M / 2 if i else 0), b - (PARTY_M / 2 if i < n - 1 else 0)   # neighbours never touch, even rounded to the cm
        strip = Polygon([a * u + s0 * v, b * u + s0 * v, b * u + s1 * v, a * u + s1 * v])
        out += parts(poly.intersection(strip))
    return out


def parts(geom):
    """The polygons of geom less slivers (opened by SLIVER_M) of MIN_AREA_M2 or more."""
    geom = make_valid(geom)   # a difference can leave a near-degenerate ring: GEOS then fails the intersection as non-noded
    # a mitre buffer can come back self-intersecting (os-32E71B2C-...): GEOS then fails the clip, and the 1 mm snap below too, as invalid
    opened = make_valid(geom.buffer(-SLIVER_M, join_style="mitre").buffer(SLIVER_M, join_style="mitre"))
    try:   # a mitre regrows past a sharp corner, so clip back to geom
        geom = opened.intersection(geom)
    except GEOSException:   # GEOS's robustness limit: both snapped to a 1 mm grid (set_precision gives valid shapes), then clipped there
        geom = set_precision(opened, 1e-3).intersection(set_precision(geom, 1e-3), grid_size=1e-3)
    return [g for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon" and g.area >= MIN_AREA_M2]


def fill(poly, taken, blocked):
    """OSM wins: the polygon cut clear (GAP_M) of `blocked` (an STRtree of road corridors and side-street ribbons: a service alley
    behind a parade clips its back, it doesn't drop the parade) and less the footprints in `taken` (an STRtree) that meet a piece,
    or no piece where they cover OVERLAP of it. -> [Polygon]."""
    poly = make_valid(poly)
    roads = [blocked.geometries[i] for i in blocked.query(poly, predicate="intersects")]
    out = []
    for piece in parts(poly.difference(unary_union(roads).buffer(GAP_M))) if roads else [poly]:
        hits = [taken.geometries[i] for i in taken.query(piece, predicate="intersects")]
        if not hits:
            out.append(piece)
        elif sum(piece.intersection(h).area for h in hits) < OVERLAP * piece.area:
            out += parts(piece.difference(unary_union(hits).buffer(GAP_M)))
    return out


def infill(c, shp=None):
    """Adds the OS buildings OSM lacks to the chunks in c["built"] (build_area's shared data). -> how many were added."""
    shp = shp or fetch()
    ids = sorted(c["built"])
    boxes = [chunks.bounds(cid) for cid in ids]
    bbox = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    taken = osm_footprints(c["index"]) + [Polygon(b["footprint"]) for bs, arches in c["built"].values() for b in bs + arches]
    taken = STRtree([p if p.is_valid else p.buffer(0) for p in taken])
    blocked = STRtree(list(getattr(c["road_buf"], "geoms", [c["road_buf"]])) + [LineString(pts).buffer(chunks.highway_width(tags) / 2)
                                                                               for tags, pts, _ in c["side"] if len(pts) >= 2]
                      + decks(c["index"], c["water"]))
    found = [(k, b) for k, b in read(bbox, shp, set(c["built"])) if b.area >= MIN_AREA_M2]
    near = STRtree([b for _, b in found]).query(list(getattr(c["net"], "geoms", [c["net"]])), predicate="dwithin",
                                                distance=buildings.NEAR_M)[1] if found else []
    added = skipped = 0
    for key, block in [found[i] for i in sorted(set(near.tolist() if len(near) else []))]:
        try:
            pieces = [q for p in plots(block) for q in fill(p, taken, blocked)]
        except GEOSException as e:   # one block GEOS cannot cut is left out, not the whole network build stopped
            skipped += 1
            print(f"warning: OS block {key} skipped: {e}")
            continue
        for j, plot in enumerate(pieces):
            x0, y0, x1, y1 = plot.bounds
            cid = f"{int((x0 + x1) / 2 // chunks.SIZE)}_{int((y0 + y1) / 2 // chunks.SIZE)}"   # by footprint centre, as OSM's
            rise = buildings.rise(plot, c["dtm"], c["dsm"]) if cid in c["built"] else None
            if rise is None or rise[1] is None or rise[1] < MIN_H_M:
                continue
            c["built"][cid][0].append({"id": f"{key}-{j}", "name": "", "footprint": buildings._footprint(plot),
                                       "base_h": round(rise[0], 3), "height_m": round(min(rise[1], buildings.H_MAX), 2),
                                       "style": "brick"})
            added += 1
    if skipped:
        print(f"warning: {skipped} OS blocks skipped on GEOS errors")
    return added
