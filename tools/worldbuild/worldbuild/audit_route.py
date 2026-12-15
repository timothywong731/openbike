"""python -m worldbuild.audit_route <route-id> [--area london_p1] [--world PATH] [--raw PATH]  (run from tools/worldbuild)

Audits a route against EA LiDAR and OSM for empty frontage, decks and sunken plazas the game does not draw, and writes
build/audit/<route-id>.csv and .md. The pure core (tags, thresholds, clusters, writers) comes first, then the data glue.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable

import numpy as np
import rasterio
import shapely
from affine import Affine
from numpy.lib.stride_tricks import sliding_window_view
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from . import elevation, lidar, osm
from .levels import BRIDGE_SIDE_M, EXCLUDE_M, WHARF
from .london_live import live_url

TALL_M = 3.0
FLAT_M = 0.5
MIN_FLAT = 0.7
MIN_AREA_M2 = 60.0
FRONTAGE_NEAR_M = 6.0
FRONTAGE_FAR_M = 40.0
LEVEL_FAR_M = 60.0
DECK_GAP_M = 2.5
SUNKEN_DROP_M = 2.5
SUNKEN_RELIEF_M = 1.0   # a sunken way must sit this far below its own 10-30 m surroundings, else it is the slope
SPOT_M = 25.0   # the .md lists one finding of a kind per spot this wide
PLACED_PAD_M = 1.5
SITE_RADIUS_M = 8.0
# The graph/chunk widths are carriageway only: a raised road's reach past its half width is levels.BRIDGE_SIDE_M, shared with
# levels.py's side rule. ponytail: only the heritage bridges' models draw that reach; elsewhere the game draws the ribbon alone.
GENUS_CROWN_M = 5.0
ACCEPT_M = 5.0   # an accepted e/n entry matches a finding this close
LEVEL_MATCH_M = 1.5   # a structure covers a finding's spot only at the finding's level, give or take this
HEADER = ("route", "along_m", "e", "n", "kind", "severity", "detail", "live_url")

_WALKWAYS = {"footway", "path", "pedestrian", "steps", "cycleway", "corridor"}


@dataclass(frozen=True)
class Finding:
    route: str
    along_m: float
    e: float
    n: float
    kind: str
    severity: int
    detail: str
    key: str
    magnitude: float
    h: float = field(default=float("nan"), compare=False)   # its level (m OD): a deck's median DSM, a sunken floor; no CSV column


def levels(value: str | None) -> list[int]:
    if not value:
        return []
    try:
        return [int(p) for p in re.split(r"[;,]", value)]
    except ValueError:
        return []


def way_kind(tags: dict) -> str | None:
    if tags.get("tunnel", "no") != "no" or tags.get("indoor") == "yes":
        return None
    if tags.get("highway") not in _WALKWAYS:
        return None
    lv = levels(tags.get("level"))
    if tags.get("bridge", "no") != "no" or max(levels(tags.get("layer")), default=0) >= 1 \
            or (lv and min(lv) >= 1):
        return "deck"
    return "sunken"


def _severity(value: float, floor: float) -> int:
    if not value >= floor:  # NaN never flags
        return 0
    return 3 if value >= 5.0 else 2 if value >= 3.5 else 1


def deck_severity(dsm_minus_game: float) -> int:
    return _severity(dsm_minus_game, DECK_GAP_M)


def sunken_severity(street_minus_dtm: float) -> int:
    return _severity(street_minus_dtm, SUNKEN_DROP_M)


def frontage_severity(area_m2: float) -> int:
    return 3 if area_m2 >= 400 else 2 if area_m2 >= 150 else 1


def tree_radius(height_m: float) -> float:
    return min(8.0, max(2.0, 0.3 * height_m))


def clusters(xy: np.ndarray, rise: np.ndarray, flat: np.ndarray, masked: np.ndarray,
             cell: float = 1.0) -> list[dict]:
    keep = (rise > TALL_M) & ~masked   # NaN compares False, so never tall
    if not keep.any():
        return []
    pts, r, fl = xy[keep], rise[keep], flat[keep]
    h = cell / 2
    # ponytail: unary_union of cell boxes, O(cells); a raster labeller if routes ever exceed ~200k tall cells
    union = shapely.unary_union(shapely.box(pts[:, 0] - h, pts[:, 1] - h, pts[:, 0] + h, pts[:, 1] + h))
    out = []
    for poly in getattr(union, "geoms", [union]):
        if poly.area < MIN_AREA_M2:
            continue
        inside = shapely.contains_xy(poly, pts[:, 0], pts[:, 1])
        if fl[inside].mean() < MIN_FLAT:
            continue
        c = poly.centroid
        out.append({"centroid": (c.x, c.y), "area": poly.area, "max_rise": float(r[inside].max())})
    return out


def dedupe(findings: list[Finding]) -> list[Finding]:
    best: dict[str, Finding] = {}
    for f in findings:
        o = best.get(f.key)
        if o is None or (-f.severity, f.along_m) < (-o.severity, o.along_m):
            best[f.key] = f
    return list(best.values())


def ranked(findings) -> list[Finding]:
    """Severity first; within it the kinds interleave (magnitude is m² for frontage, m otherwise): each finding's rank by
    magnitude within its (kind, severity), then along_m."""
    groups: dict[tuple, list[Finding]] = {}
    for f in findings:
        groups.setdefault((f.kind, f.severity), []).append(f)
    rank = {id(f): i for g in groups.values() for i, f in enumerate(sorted(g, key=lambda f: -f.magnitude))}
    return sorted((f for g in groups.values() for f in g), key=lambda f: (-f.severity, rank[id(f)], f.along_m))


def write_csv(path: Path, findings, live: Callable[[str, float], str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEADER)
        for f in findings:
            w.writerow([f.route, round(f.along_m, 1), round(f.e, 1), round(f.n, 1), f.kind,
                        f.severity, f.detail, live(f.route, f.along_m)])


def _way_id(f: Finding) -> int | None:
    return int(f.key[4:]) if f.key.startswith("way-") else None


def resolve(findings, levels_doc: dict | None, heroes: dict, accepted: list[dict]):
    """(open findings, [(finding, reason)] accepted, [(finding, what draws it)] drawn). A deck or sunken finding is drawn when
    levels.json has its way (osm-<id>, or a flight osm-<id>.1/.2 of it), or when its spot lies in a structure of its own kind at
    its level: a deck in a deck or stair line buffered half its width plus PLACED_PAD_M, a sunken way in a sunken ring or such a
    stair, with the structure's height there (a stair's: its range) within LEVEL_MATCH_M of the finding's h. A spot within
    EXCLUDE_M of a Wharf hero outline (heroes: name -> outline) is drawn by that hero, which builds both kinds. An accepted
    entry {route, kind, osm | e, n, reason} (audit_accepted.json) matches a finding of its route and kind by way id, or within
    ACCEPT_M of e, n."""
    doc = levels_doc or {}
    ids = {x["id"].split(".")[0] for k in ("decks", "stairs", "sunken") for x in doc.get(k, [])}
    shapes, cover = [], []   # cover[i]: (kinds, id, (e, n) -> (lowest, highest) height there, or None for any)
    for x in doc.get("decks", []):
        line = LineString(x["line"])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(x["line"]), axis=0).T))]
        shapes.append(shapely.buffer(line, x["width"] / 2 + PLACED_PAD_M))
        cover.append(({"deck"}, x["id"], lambda p, line=line, d=d, t=x["top"]: (np.interp(line.project(p), d, t),) * 2))
    for x in doc.get("stairs", []):
        z = [q[2] for q in x["line"]]
        shapes.append(shapely.buffer(LineString([q[:2] for q in x["line"]]), x["width"] / 2 + PLACED_PAD_M))
        cover.append(({"deck", "sunken"}, x["id"], lambda p, z=z: (min(z), max(z))))
    for x in doc.get("sunken", []):
        shapes.append(shapely.Polygon(x["ring"]))
        cover.append(({"sunken"}, x["id"], lambda p, f=x["floor"]: (f, f)))
    for name, outline in heroes.items():
        shapes.append(shapely.buffer(outline, EXCLUDE_M))
        cover.append(({"deck", "sunken"}, f"hero {name}", None))
    tree = shapely.STRtree(shapes)
    out, acc, drawn = [], [], []
    for f in findings:
        wid = _way_id(f)
        by = f"osm-{wid}" if f.kind in ("deck", "sunken") and f"osm-{wid}" in ids else None
        if by is None and f.kind in ("deck", "sunken"):
            p = Point(f.e, f.n)
            for i in sorted(tree.query(p, predicate="intersects")):
                kinds, sid, level = cover[i]
                if f.kind in kinds and (level is None or level(p)[0] - LEVEL_MATCH_M <= f.h <= level(p)[1] + LEVEL_MATCH_M):
                    by = sid if level is None else f"{sid} (spot)"
                    break
        if by:
            drawn.append((f, by))
            continue
        hit = next((a for a in accepted if a["route"] == f.route and a["kind"] == f.kind
                    and (a["osm"] == wid if "osm" in a else math.dist((a["e"], a["n"]), (f.e, f.n)) <= ACCEPT_M)), None)
        if hit:
            acc.append((f, hit["reason"]))
        else:
            out.append(f)
    return out, acc, drawn


def wharf_heroes() -> dict:
    """The Canary Wharf hero outlines by site name (tools/assets/wharf_levels.json)."""
    return {k: shapely.Polygon(v["outline"]) for k, v in json.loads(WHARF.read_text(encoding="utf-8"))["sites"].items()}


def write_md(path: Path, route_id: str, findings, live: Callable[[str, float], str], accepted=(), drawn=()) -> None:
    counts = Counter((f.kind, f.severity) for f in findings)
    lines = [f"# Audit: {route_id}", "", "## Counts", ""]
    lines += [f"- {k} s{s}: {n}" for (k, s), n in sorted(counts.items())]
    lines += ["", "## Top 20", ""]
    top: list[Finding] = []
    for f in ranked(findings):   # one per spot: parallel ways and neighbouring steps are one place to look at
        if len(top) == 20:
            break
        if not any(t.kind == f.kind and math.dist((t.e, t.n), (f.e, f.n)) <= SPOT_M for t in top):
            top.append(f)
    for f in top:
        lines.append(f"- **{f.kind} s{f.severity}** at {round(f.along_m, 1)} m "
                     f"(E {round(f.e, 1)}, N {round(f.n, 1)}): {f.detail}. "
                     f"[look]({live(f.route, f.along_m)})")
    if drawn:
        lines += ["", f"{len(drawn)} deck and sunken findings are drawn by levels.json or a Wharf hero."]
        spot = [f"- **{f.kind} s{f.severity}** at {round(f.along_m, 1)} m (E {round(f.e, 1)}, N {round(f.n, 1)}): {f.detail}. "
                f"Drawn by {by}." for f, by in sorted(drawn, key=lambda d: d[0].along_m) if by != f"osm-{_way_id(f)}"]
        lines += ["", "Drawn by another structure at the finding's spot and level, or by a Wharf hero:", "", *spot] if spot else []
    if accepted:
        lines += ["", "## Accepted", ""]
        lines += [f"- **{f.kind} s{f.severity}** at {round(f.along_m, 1)} m (E {round(f.e, 1)}, N {round(f.n, 1)}): {f.detail}. "
                  f"{reason}" for f, reason in sorted(accepted, key=lambda a: a[0].along_m)]
    lines += ["", "Google views are a look-only check. Take every shape and height from OSM and LiDAR.", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


# --- Data glue: world data, LiDAR tiles, OSM ---

ROOT = Path(__file__).resolve().parents[3]
ACCEPTED = ROOT / "tools/worldbuild/audit_accepted.json"
CHUNK_M = 500


def _raw_default() -> Path:
    """The raw cache is gitignored: a worktree under <primary>/.git/wt/<x> reads the primary checkout's."""
    homes = [ROOT]
    if ROOT.parent.name == "wt" and ROOT.parents[1].name == ".git":
        homes.append(ROOT.parents[2])
    for home in homes:
        if (home / "tools/worldbuild/data/raw").is_dir():
            return home / "tools/worldbuild/data/raw"
    return homes[0] / "tools/worldbuild/data/raw"


RAW = _raw_default()


def route_points(world: Path, route_id: str) -> list[tuple[float, float, float]]:
    """(e, n, h) along the route: its segments' graph edges in `dir` order, as london_live.viewpoints walks them."""
    routes = {r["id"]: r for r in json.loads((world / "routes.json").read_bytes())}
    if route_id not in routes:
        raise SystemExit(f"unknown route '{route_id}'; routes: {', '.join(routes)}")
    edges = {e["id"]: e for e in _edges(world)}
    return [(q["e"], q["n"], q["h"]) for seg in routes[route_id]["segments"]
            for q in edges[seg["edge"]]["points"][::seg["dir"]]]


@lru_cache(maxsize=None)
def _edges(world: Path) -> list[dict]:
    return json.loads((world / "graph.json").read_bytes())["edges"]


@lru_cache(maxsize=None)
def _chunk(world: Path, cid: str):
    """(terrain info, building and arch footprints by id, trees, roads) of a chunk, or None where it has no such chunk."""
    f = world / "chunks" / cid / "world.json"
    if not f.exists():
        return None
    c = json.loads(f.read_bytes())
    return c["terrain"], {b["id"]: b["footprint"] for b in c["buildings"] + c.get("arches", [])}, c["trees"], c["roads"]


def _chunks(world: Path, bbox):
    """Every chunk meeting bbox, and its neighbours (a footprint or crown can reach across a chunk edge)."""
    e0, n0, e1, n1 = bbox
    for cx in range(int(e0 // CHUNK_M) - 1, int(e1 // CHUNK_M) + 2):
        for cz in range(int(n0 // CHUNK_M) - 1, int(n1 // CHUNK_M) + 2):
            if (c := _chunk(world, f"{cx}_{cz}")) is not None:
                yield cx, cz, c


@lru_cache(maxsize=None)
def _terrain(world: Path, cid: str):
    c = _chunk(world, cid)
    if c is None:
        return None
    t = c[0]
    arr = np.fromfile(world / "chunks" / cid / t["file"], "<f4").reshape(t["rows"], t["cols"])
    # Nodes sit at e0 + i * cell_m, row 0 at n0: as pixel centres for elevation's bilinear, rows running north.
    return arr, Affine(t["cell_m"], 0, t["e0"] - t["cell_m"] / 2, 0, t["cell_m"], t["n0"] - t["cell_m"] / 2)


def game_ground(world: Path, pts: np.ndarray) -> np.ndarray:
    """The game's terrain height at each (e, n), bilinear in its chunk's terrain.r32; NaN where there is no chunk."""
    p = np.asarray(pts, dtype=float).reshape(-1, 2)
    out = np.full(len(p), np.nan)
    cx, cz = (p[:, 0] // CHUNK_M).astype(int), (p[:, 1] // CHUNK_M).astype(int)
    for x, z in set(zip(cx.tolist(), cz.tolist())):
        if (g := _terrain(world, f"{x}_{z}")) is not None:
            m = (cx == x) & (cz == z)
            out[m] = elevation._bilinear(*g, p[m, 0], p[m, 1])
    return out


def _sites(node):
    if isinstance(node, dict):
        s = node.get("site")
        if isinstance(s, dict) and "e" in s and "n" in s:
            yield s["e"], s["n"]
        for v in node.values():
            yield from _sites(v)
    elif isinstance(node, list):
        for v in node:
            yield from _sites(v)


@lru_cache(maxsize=8)   # drawn and audit both want it for the same bbox
def raised_roads(world: Path, bbox):
    """The game's raised roads (bridge decks): segments of the chunk roads and the graph's ridden edges with an end over
    DECK_GAP_M above the game's ground, buffered by half their width plus BRIDGE_SIDE_M."""
    e0, n0, e1, n1 = bbox
    roads = [(r["width_m"], np.asarray(r["points"], dtype=float)[:, :3]) for _, _, c in _chunks(world, bbox) for r in c[3]]
    roads += [(g["widthM"], np.asarray([(q["e"], q["n"], q["h"]) for q in g["points"]]))
              for g in _edges(world) if any(e0 <= q["e"] <= e1 and n0 <= q["n"] <= n1 for q in g["points"])]
    parts = []
    for width, q in roads:
        up = q[:, 2] - game_ground(world, q[:, :2]) > DECK_GAP_M   # NaN (no chunk) is never raised
        for i in np.flatnonzero(up[:-1] | up[1:]):
            parts.append(shapely.buffer(LineString(q[i:i + 2, :2]), width / 2 + BRIDGE_SIDE_M))
    return shapely.union_all(parts)


@lru_cache(maxsize=8)
def footprints(world: Path, bbox):
    """The chunk building and arch footprints (replaced buildings too: their model stands on the footprint), buffered
    PLACED_PAD_M."""
    feet = {i: f for _, _, c in _chunks(world, bbox) for i, f in c[1].items()}
    return shapely.union_all(shapely.buffer(shapely.make_valid([shapely.Polygon(f) for f in feet.values()]), PLACED_PAD_M))


def drawn(world: Path, bbox):
    """What the game stands near the road: the footprints, the manifests' asset sites and the raised roads."""
    # ponytail: hand-placed game/world/london_p1/*.tscn content is not read; it sits at the Palace and
    # Trafalgar, where the spec's gaps are not
    sites = [s for f in sorted((world.parents[1] / "assets/manifest").glob("*.json"))
             for s in _sites(json.loads(f.read_bytes()))]
    return shapely.union_all(np.concatenate([
        [footprints(world, bbox), raised_roads(world, bbox)],
        shapely.buffer(shapely.points(np.asarray(sites, dtype=float).reshape(-1, 2)), SITE_RADIUS_M)]))


def tree_mask(world: Path, bbox):
    """The game's tree crowns: chunk trees buffered by tree_radius(height), and vegetation.json genus points."""
    e0, n0, e1, n1 = bbox
    trees = np.asarray([t for _, _, c in _chunks(world, bbox) for t in c[2]], dtype=float).reshape(-1, 4)
    genera = np.asarray([p for pts in json.loads((world / "vegetation.json").read_bytes())["genera"].values()
                         for p in pts], dtype=float).reshape(-1, 2)
    genera = genera[(genera[:, 0] >= e0 - GENUS_CROWN_M) & (genera[:, 0] <= e1 + GENUS_CROWN_M)
                    & (genera[:, 1] >= n0 - GENUS_CROWN_M) & (genera[:, 1] <= n1 + GENUS_CROWN_M)]
    return shapely.union_all(np.concatenate([
        shapely.buffer(shapely.points(trees[:, :2]), [tree_radius(h) for h in trees[:, 3]]),
        shapely.buffer(shapely.points(genera), GENUS_CROWN_M)]))


@lru_cache(maxsize=256)
def _lidar_tile(path: Path):
    """A cached 500 m EA tile at 1 m (lidar.py), NaN for no data; None if absent."""
    if not path.exists():
        return None
    with rasterio.open(path) as src:
        a = src.read(1)
    a[a < -1e30] = np.nan
    return a


def _lidar(raw: Path, kind: str, pts) -> np.ndarray:
    """The 1 m LiDAR cell under each (e, n); NaN outside the cached tiles."""
    p = np.asarray(pts, dtype=float).reshape(-1, 2)
    out = np.full(len(p), np.nan)
    te, tn = (p[:, 0] // lidar.TILE_M * lidar.TILE_M).astype(int), (p[:, 1] // lidar.TILE_M * lidar.TILE_M).astype(int)
    for e, n in set(zip(te.tolist(), tn.tolist())):
        if (a := _lidar_tile(raw / "lidar" / kind / f"{e}_{n}.tif")) is not None:
            m = (te == e) & (tn == n)
            col = np.clip((p[m, 0] - e).astype(int), 0, lidar.TILE_M - 1)
            row = np.clip((n + lidar.TILE_M - p[m, 1]).astype(int), 0, lidar.TILE_M - 1)
            out[m] = a[row, col]
    return out


def _tall_cells(corridor, raw: Path):
    """Corridor 1 m cells standing over TALL_M: their centres, rise (DSM - DTM) and flatness (|DSM - its 3x3 median|)."""
    xy, rise, flat = [], [], []
    for e, n in lidar.tiles(corridor.bounds, corridor):
        dsm = _lidar_tile(raw / "lidar/dsm" / f"{e}_{n}.tif")
        dtm = _lidar_tile(raw / "lidar/dtm" / f"{e}_{n}.tif")
        if dsm is None or dtm is None:
            continue
        piece = shapely.clip_by_rect(corridor, e, n, e + lidar.TILE_M, n + lidar.TILE_M)
        cells = np.arange(lidar.TILE_M) + 0.5
        ee, nn = np.meshgrid(e + cells, n + lidar.TILE_M - cells)   # row 0 is the tile's north edge
        r = dsm - dtm
        tall = shapely.contains_xy(piece, ee, nn) & (r > TALL_M)
        med = np.median(sliding_window_view(np.pad(dsm, 1, mode="edge"), (3, 3)), axis=(-2, -1))
        xy.append(np.column_stack([ee[tall], nn[tall]]))
        rise.append(r[tall])
        flat.append(np.abs(dsm - med)[tall] < FLAT_M)
    if not xy:
        return np.zeros((0, 2)), np.zeros(0), np.zeros(0, bool)
    return np.concatenate(xy), np.concatenate(rise), np.concatenate(flat)


def _median(v) -> float:
    v = np.asarray(v)[~np.isnan(v)]
    return float(np.median(v)) if v.size else float("nan")


def _relief(raw: Path, geom, floor: float) -> float:
    """Median DTM in the 10-30 m ring round geom, less floor (the way's own median DTM)."""
    ring = geom.buffer(30.0).difference(geom.buffer(10.0))
    x0, y0, x1, y1 = ring.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1, 2.0) + 1.0, np.arange(y0, y1, 2.0) + 1.0)
    inside = shapely.contains_xy(ring, gx, gy)
    return _median(_lidar(raw, "dtm", np.column_stack([gx[inside], gy[inside]]))) - floor


def _walkways(area: str, raw: Path, near):
    """(tags, line, id) of the OSM walkways way_kind keeps, meeting `near`."""
    els = [el for el in osm.fetch_area(area, osm.config(area).get("bbox_bng"), raw)["elements"]
           if el["type"] == "way" and way_kind(el.get("tags", {}))]
    out = [(t, LineString(p), i) for t, p, i in osm.lines({"elements": els}) if len(p) >= 2]
    hit = shapely.intersects([g for _, g, _ in out], near)
    return [w for w, h in zip(out, hit) if h]


def audit(route_id: str, area: str = "london_p1", world: Path | None = None, raw: Path | None = None) -> list[Finding]:
    world = Path(world) if world else ROOT / "game/world_data" / area
    raw = Path(raw) if raw else RAW
    pts = np.asarray(route_points(world, route_id))
    line = LineString(pts[:, :2])
    along = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))])
    reach = line.buffer(LEVEL_FAR_M)
    for kind in ("dsm", "dtm"):
        lidar.ensure(reach.bounds, raw / "lidar" / kind, kind, geom=reach)
    placed = drawn(world, reach.bounds)
    shapely.prepare(placed)
    built = shapely.union_all([raised_roads(world, reach.bounds), footprints(world, reach.bounds)])
    shapely.prepare(built)
    stops = shapely.points(pts[:, :2])
    lift = pts[:, 2] - game_ground(world, pts[:, :2])   # the street over the game's ground: 0 where the road is burned in

    def finding(e, n, kind, severity, detail, key, magnitude, h=float("nan")):
        return Finding(route_id, line.project(Point(e, n)), e, n, kind, severity, detail, key, magnitude, h)

    found = []
    # (a) Empty frontage: standing structure in the 6-40 m band that nothing drawn or planted covers.
    band = line.buffer(FRONTAGE_FAR_M).difference(line.buffer(FRONTAGE_NEAR_M))
    xy, rise, flat = _tall_cells(band, raw)
    crowns = tree_mask(world, band.bounds)
    masked = shapely.contains_xy(placed, xy[:, 0], xy[:, 1]) | shapely.contains_xy(crowns, xy[:, 0], xy[:, 1])
    for c in clusters(xy, rise, flat, masked):
        e, n = c["centroid"]
        found.append(finding(e, n, "empty_frontage", frontage_severity(c["area"]),
                             f"{round(c['area'])} m² standing {c['max_rise']:.1f} m, nothing drawn",
                             f"cluster-{round(e / 5) * 5}-{round(n / 5) * 5}-{round(c['area'])}", c["area"]))
    # (b) Decks and (c) sunken ways, sampled every 2 m.
    for tags, way, wid in _walkways(area, raw, reach):
        d = np.append(np.arange(0.0, way.length, 2.0), way.length)
        s = shapely.get_coordinates(shapely.line_interpolate_point(way, d))
        on_route, at_way = nearest_points(line, way)
        e, n = at_way.x, at_way.y
        if way_kind(tags) == "deck":
            # Samples on a road the game raises or in a footprint it draws are drawn (a building's DSM is its roof): a way
            # mostly on them is the game's bridge or a walk through a building, not a missing deck.
            free = ~shapely.contains_xy(built, s[:, 0], s[:, 1])
            if free.sum() < len(s) / 2:
                continue
            s = s[free]
            gap = _median(_lidar(raw, "dsm", s) - game_ground(world, s))
            if sev := deck_severity(gap):
                found.append(finding(e, n, "deck", sev, f"deck {gap:.1f} m over the game's ground (OSM way {wid})",
                                     f"way-{wid}", gap, _median(_lidar(raw, "dsm", s))))
            continue
        closed_area = way.is_closed and tags.get("area") == "yes"
        below = min(levels(tags.get("level")) + levels(tags.get("layer")), default=0) < 0
        if not (closed_area or tags.get("highway") == "steps" or below) or placed.contains(way):
            continue
        floor = _median(_lidar(raw, "dtm", s))
        drop = float(np.interp(line.project(on_route), along, pts[:, 2])) - floor
        # The median of h(route) - game_ground over the route within LEVEL_FAR_M of the way: where the route already
        # stands that far over the game's ground (a deck it rides), the game has lowered it.
        raised = _median(lift[shapely.dwithin(stops, way, LEVEL_FAR_M)])
        if not ((sev := sunken_severity(drop)) and drop >= raised + 1.0):
            continue
        detail = f"{drop:.1f} m below the street (OSM way {wid})"
        # A way no lower than its own surroundings, beside a street on the ground, is the hillside's gradient: kept, as s1.
        if _relief(raw, shapely.Polygon(way.coords) if closed_area else way, floor) < SUNKEN_RELIEF_M \
                and not raised >= DECK_GAP_M:
            sev, detail = 1, detail + " (slope)"
        found.append(finding(e, n, "sunken", sev, detail, f"way-{wid}", drop, floor))
    return sorted(dedupe(found), key=lambda f: f.along_m)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m worldbuild.audit_route", description="Audit a route against EA LiDAR and OSM.")
    ap.add_argument("route")
    ap.add_argument("--area", default="london_p1")
    ap.add_argument("--world", type=Path)
    ap.add_argument("--raw", type=Path)
    a = ap.parse_args(argv)
    world = a.world or ROOT / "game/world_data" / a.area
    found = audit(a.route, a.area, world, a.raw)
    lv = world / "levels.json"
    found, accepted, drawn = resolve(found, json.loads(lv.read_bytes()) if lv.exists() else None, wharf_heroes(),
                                       json.loads(ACCEPTED.read_bytes()) if ACCEPTED.exists() else [])
    out = ROOT / "build/audit"
    out.mkdir(parents=True, exist_ok=True)
    csv_path, md_path = out / f"{a.route}.csv", out / f"{a.route}.md"
    write_csv(csv_path, found, live_url)
    write_md(md_path, a.route, found, live_url, accepted, drawn)
    print(csv_path)
    print(md_path)
    counts = Counter(f.kind for f in found)
    for kind in ("empty_frontage", "deck", "sunken"):
        print(f"{kind}: {counts[kind]}")
    print(f"drawn: {len(drawn)}, accepted: {len(accepted)}")


if __name__ == "__main__":
    main()
