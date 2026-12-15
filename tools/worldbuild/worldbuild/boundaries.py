"""python -m worldbuild.boundaries london_p1 --out ../../game/world_data/london_p1  (run from tools/worldbuild)

boundaries.json beside graph.json (release 1.4, street furniture): the typed boundary runs the game draws as fence, wall, hedge and
rail sections (Core Boundaries, game BoundaryDressing); where present it replaces the chunks' untyped `railings`.

  {attribution, runs: [{t, h, pts: [[e, n, h], ...], src, gaps: [[s0, s1], ...], piers?: [s, ...]}], counts}
  t     iron-rail | railing-on-wall | dwarf-wall | brick-wall-tall | stone-parapet | fence-closeboard | fence-palisade |
        fence-chainlink | fence-weldmesh | fence-bowtop | front-hedge | guard-rail-osm | hedge | heras-panel
  h     the run's height (m): OSM `height` where tagged, else 0 (the type's own)
  pts   the run's line, about every STEP_M, with the DTM's ground height (BNG metres; 2 dp, h 3 dp)
  src   "osm/way/<id>" (an OSM barrier, or a works site's hoarding), or "rule:front" (R-FRONT)
  gaps  stretches (metres along pts) with no section: a gate (OSM barrier=gate and kin on the run: its width, else GATE_M), and
        wherever the run comes within a carriageway's half width + CLEAR_M of its centreline (a ridden edge's at least the lane rule's
        LANE_M + CLEAR_M): an OSM fence across a road is a gate, never a wall
  piers R-FRONT only (not in the spec's schema, an extra the Core record ignores until it reads it): the plot boundaries (party
        walls projected) and the run's ends, metres along pts, where a wall pier stands

Sources, each within NEAR_M of the network as scatter.railings selects the chunks' railings (and a park's or garden's out to its
GARDEN_RAIL_M where the road sees it):
  - OSM barrier ways (fence, railing, wall, hedge, guard_rail, retaining_wall), typed by osm_type from barrier, fence_type, wall,
    material and height. An untyped fence stays an iron railing (the look the game had for every run).
  - R-FRONT (front_runs, a pure function of the buildings layer, so it improves when infill buildings land): a residential building
    whose front lies FRONT_MIN_M-FRONT_MAX_M behind a ridden edge's kerb gets a front-garden boundary along the back of the footway
    (kerb + FOOTWAY_M) across its frontage. Plots are the buildings' frontages, their boundaries the piers; each plot has a GATE_M gate
    gap and is left open (paved for parking) where OSM maps a lowered kerb in front of it, else OPEN_SHARE of the time by seed. The
    type is seeded per plot: SAME_SHARE of plots match their neighbour, so a terrace mostly matches. OSM wins: no rule run where an
    OSM barrier already runs within OSM_WINS_M.
  - Works sites (landuse=construction within NEAR_M of a ridden edge): `heras-panel` hoarding along their road-facing edges.
Optional for the game (it falls back to the chunks' railings); build.ps1 requires it for a release. (c) OpenStreetMap contributors,
ODbL; heights from the Environment Agency LiDAR DTM (OGL v3).
"""
import argparse
import json
import math
import random
import re
import tomllib
from collections import Counter
from pathlib import Path

import numpy as np
from shapely import STRtree, contains_xy, prepare
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import elevation, osm as osmmod, scatter
from .roads import highway_width
from .street_context import building_use, built_buildings, osm_tags
from .street_furniture import FURNITURE_SELECTORS, LANE_M, ROADS, _shape

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("fence", "railing", "wall", "hedge", "guard_rail", "retaining_wall")
GATES = {"gate", "swing_gate", "kissing_gate", "lift_gate", "sliding_gate", "wicket_gate", "entrance", "turnstile"}
NEAR_M = 30.0
STEP_M = 4.0
CLEAR_M = 0.3
GATE_M = 1.0
FOOTWAY_M = 2.0
FRONT_MIN_M, FRONT_MAX_M = 2.5, 12.0
FRONT_MAX_H_M, FRONT_MAX_M2 = 15.0, 600.0   # a house, not a block
FRONT_MIN_LEN_M = 3.0
OPEN_SHARE, SAME_SHARE = 0.10, 0.70
OSM_WINS_M = 2.0
FRONT_TYPES = [("railing-on-wall", 0.35), ("dwarf-wall", 0.35), ("front-hedge", 0.20), ("iron-rail", 0.10)]
ATTRIBUTION = ["Boundary runs: OSM barrier ways, buildings and works sites (c) OpenStreetMap contributors, ODbL",
               "Ground heights: contains Environment Agency information (c) Environment Agency and database right, Open Government "
               "Licence v3.0"]


def _height(tags):
    m = re.match(r"\s*(\d+(\.\d+)?)\s*m?\s*$", tags.get("height", ""))
    return float(m.group(1)) if m else None


def osm_type(tags):
    """(t, h) for an OSM barrier way's tags."""
    bar, ft, wall, mat = tags.get("barrier"), tags.get("fence_type", ""), tags.get("wall", ""), tags.get("material", "")
    h = _height(tags)
    if bar == "hedge":
        t = "hedge"
    elif bar == "guard_rail":
        t = "guard-rail-osm"
    elif bar == "retaining_wall":
        t = "stone-parapet"
    elif bar == "wall":
        if wall in ("seawall", "flood_wall") or mat in ("stone", "granite", "sandstone", "limestone"):
            t = "stone-parapet"
        elif h is not None and h <= 1.2:
            t = "dwarf-wall"
        elif (h is not None and h > 1.2) or wall == "brick" or mat in ("brick", "concrete"):
            t = "brick-wall-tall"
        else:
            t = "dwarf-wall"
    elif ft in ("wood", "panel", "board", "close_boarded", "timber", "post_and_rail", "split_rail") or (not ft and mat == "wood"):
        t = "fence-closeboard"
    elif ft in ("chain_link", "wire", "mesh", "barbed_wire", "electric"):
        t = "fence-chainlink"
    elif ft in ("palisade", "pales"):
        t = "fence-palisade"
    elif ft in ("weld_mesh", "metal_panel") or (ft == "metal" and h is not None and h >= 1.8):
        t = "fence-weldmesh"
    elif ft == "hoarding":
        t = "heras-panel"
    else:   # railing, bars, metal, untyped: London's iron railings
        t = "iron-rail"
    return t, round(h, 2) if h is not None else 0.0


def _cum(pts):
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(np.asarray(pts, float)[:, :2], axis=0).T))])


def _intervals(flags, s, pad=0.0):
    """[[s0, s1]] runs of True in flags at stations s, widened by pad."""
    out = []
    for i, f in enumerate(flags):
        if not f:
            continue
        a, b = s[max(i - 1, 0)] if i else s[i], s[min(i + 1, len(s) - 1)]
        if out and a - pad <= out[-1][1]:
            out[-1][1] = b + pad
        else:
            out.append([a - pad, b + pad])
    return out


def _merge(gaps, length):
    out = []
    for a, b in sorted(gaps):
        a, b = max(0.0, a), min(length, b)
        if b <= a:
            continue
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [[round(a, 2), round(b, 2)] for a, b in out]


class Clear:
    """Where a run may not stand: within each carriageway's half width + CLEAR_M of its centreline (a ridden edge's at least LANE_M +
    CLEAR_M), and the gates mapped on it."""

    def __init__(self, roads, ridden, gates=()):
        """roads: [(LineString, half)] drawn carriageways; ridden: [(LineString, half)]; gates: [(e, n, width)]."""
        self.zones = [g.buffer(h + CLEAR_M) for g, h in roads] + [g.buffer(max(h, LANE_M) + CLEAR_M) for g, h in ridden]
        self.tree = STRtree(self.zones) if self.zones else None
        self.gates = list(gates)
        self.gtree = STRtree([Point(g[0], g[1]) for g in self.gates]) if self.gates else None

    def gaps(self, pts, step=0.5):
        line = LineString([q[:2] for q in pts])
        L = line.length
        s = np.arange(0.0, L + step, step)
        s[-1] = min(s[-1], L)
        xy = np.array([line.interpolate(v).coords[0] for v in s])
        out = []
        if self.tree is not None:
            near = [self.zones[j] for j in self.tree.query(line)]
            if near:
                z = unary_union(near)
                prepare(z)
                out += _intervals(contains_xy(z, xy[:, 0], xy[:, 1]), s)
        if self.gtree is not None:
            for j in self.gtree.query(line.buffer(0.5)):
                e, n, w = self.gates[j]
                c = line.project(Point(e, n))
                out.append([c - w / 2, c + w / 2])
        return _merge(out, L)


def _run(t, h, pts, src, clear, **extra):
    gaps = clear.gaps(pts) if clear else []
    length = float(_cum(pts)[-1])
    if gaps and sum(b - a for a, b in gaps) >= length - 0.5:
        return None   # all gap: nothing stands
    return {"t": t, "h": h, "pts": [[round(q[0], 2), round(q[1], 2), round(q[2], 3) if len(q) > 2 else 0.0] for q in pts],
            "src": src, "gaps": gaps, **extra}


def osm_runs(osm, net, extent=None, dtm=None, gardens=(), blockers=(), clear=None):
    """The OSM barrier runs scatter.railings selects (all of KINDS), typed."""
    out = []
    for r in scatter.railings(osm, net, max_dist_m=NEAR_M, dtm=dtm, bbox=extent, step_m=STEP_M, gardens=gardens, blockers=blockers,
                              kinds=KINDS, tagged=True):
        t, h = osm_type(r["tags"])
        if len(r["pts"]) >= 2 and (run := _run(t, h, r["pts"], f"osm/way/{r['id']}", clear)):
            out.append(run)
    return out


def _frame(pts, cum, s):
    """(point, unit tangent) s m along pts (cum: their running lengths)."""
    i = min(max(int(np.searchsorted(cum, s, side="right")) - 1, 0), len(pts) - 2)
    a, b = pts[i], pts[i + 1]
    seg = cum[i + 1] - cum[i] or 1.0
    f = (s - cum[i]) / seg
    tx, ty = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), (tx, ty)


def _offset(pts, cum, a, b, off):
    """The line off m to the left (negative: right) of pts from a to b m along, a point every STEP_M at most."""
    n = max(1, math.ceil((b - a) / STEP_M))
    out = []
    for k in range(n + 1):
        (x, y), (tx, ty) = _frame(pts, cum, a + (b - a) * k / n)
        out.append((x - ty * off, y + tx * off))
    return out


def _pick(rng):
    r, acc = rng.random(), 0.0
    for t, w in FRONT_TYPES:
        acc += w
        if r < acc:
            return t
    return FRONT_TYPES[-1][0]


def front_runs(edges, buildings, tags=None, roads=(), osm_lines=(), lowered=(), clear=None):
    """R-FRONT: front-garden boundaries, a pure function of the buildings layer.
    edges: [(id, [(e, n)], half width)] ridden edges; buildings: [(id, Polygon, height_m)]; tags: {building id: OSM tags};
    roads: [LineString] every carriageway (a building faces its nearest); osm_lines: [LineString] OSM barrier runs (OSM wins);
    lowered: [(e, n)] OSM lowered kerbs (open plots). -> runs without heights (pts [e, n, 0])."""
    tags = tags or {}
    homes = [(i, g) for i, g, h in buildings
             if h <= FRONT_MAX_H_M and g.area <= FRONT_MAX_M2 and building_use(tags.get(i, {})) == "residential"]
    if not homes:
        return []
    htree = STRtree([g for _, g in homes])
    alltree = STRtree([g for _, g, _ in buildings])
    rtree = STRtree(list(roads)) if roads else None
    otree = STRtree(list(osm_lines)) if osm_lines else None
    ktree = STRtree([Point(q) for q in lowered]) if lowered else None
    out = []
    for eid, pts, half in edges:
        if len(pts) < 2:
            continue
        line = LineString(pts)
        cum = _cum(pts)
        L = float(cum[-1])
        plots = {1: [], -1: []}
        for j in htree.query(line.buffer(half + FRONT_MAX_M)):
            bid, g = homes[j]
            d = g.distance(line) - half
            if not FRONT_MIN_M <= d <= FRONT_MAX_M:
                continue
            if rtree is not None and any(r.distance(g) < g.distance(line) - 1.0 for r in (roads[k] for k in rtree.query(g.buffer(d + half)))):
                continue   # it faces another street
            ss = [line.project(Point(q)) for q in g.exterior.coords]
            a, b = max(0.0, min(ss)), min(L, max(ss))
            if b - a < FRONT_MIN_LEN_M:
                continue
            (x, y), (tx, ty) = _frame(pts, cum, (a + b) / 2)
            c = g.centroid
            side = 1 if tx * (c.y - y) - ty * (c.x - x) > 0 else -1
            plots[side].append([a, b, bid])
        for side, ps in plots.items():
            ps.sort()
            # party walls: neighbouring frontages meet halfway across their overlap or gap (a gap over 1.5 m ends the terrace)
            terraces, cur = [], []
            for p in ps:
                if cur and p[0] - cur[-1][1] > 1.5:
                    terraces.append(cur)
                    cur = []
                if cur:
                    m = (cur[-1][1] + p[0]) / 2
                    if m <= cur[-1][0] + 1.0 or p[1] <= m + 1.0:
                        continue   # one frontage inside the other: a back extension, not a plot
                    cur[-1][1], p[0] = m, m
                cur.append(p)
            if cur:
                terraces.append(cur)
            off = side * (half + FOOTWAY_M)
            for terrace in terraces:
                prev = None
                runs = []   # [type, a, b, piers, gates]
                for a, b, bid in terrace:
                    mid = _offset(pts, cum, a, b, off)
                    cx, cy = mid[len(mid) // 2]
                    rng = random.Random(f"front:{round(cx)}:{round(cy)}")
                    t = prev if prev and rng.random() < SAME_SHARE else _pick(rng)
                    prev = t
                    ml = LineString(mid)
                    paved = ktree is not None and len(ktree.query(ml.buffer(half + 1.0), predicate="intersects")) > 0
                    if paved or rng.random() < OPEN_SHARE:
                        runs.append(None)   # an open plot breaks the run
                        continue
                    if otree is not None and len(otree.query(ml.buffer(OSM_WINS_M), predicate="intersects")):
                        runs.append(None)
                        continue
                    if any(alltree.geometries[k].intersects(ml) for k in alltree.query(ml)):
                        runs.append(None)   # too tight to the building: no garden
                        continue
                    gate = a + (b - a) * rng.uniform(0.3, 0.7) if b - a >= FRONT_MIN_LEN_M else None
                    last = runs[-1] if runs else None
                    if last and last[0] == t and abs(last[2] - a) < 1e-6:
                        last[2] = b
                        last[3].append(a)
                        last[4].append(gate)
                    else:
                        runs.append([t, a, b, [a], [gate]])
                for r in runs:
                    if r is None:
                        continue
                    t, a, b, piers, gates = r
                    line_pts = _offset(pts, cum, a, b, off)
                    run = {"t": t, "h": 0.0, "pts": [[round(x, 2), round(y, 2), 0.0] for x, y in line_pts], "src": "rule:front",
                           "gaps": [], "piers": [round(p - a, 2) for p in piers] + [round(b - a, 2)]}
                    extra = [[g - a - GATE_M / 2, g - a + GATE_M / 2] for g in gates if g is not None]
                    run["gaps"] = _merge((clear.gaps(run["pts"]) if clear else []) + extra, b - a)
                    out.append(run)
    return out


def works_runs(sites, ridden, clear=None):
    """Heras hoarding along each works site's edges within NEAR_M of a ridden edge. sites: [(osm id, Polygon)]."""
    out = []
    if not ridden:
        return out
    near = unary_union([g.buffer(NEAR_M) for g, _ in ridden])
    for wid, g in sites:
        edge = g.boundary.intersection(near)
        for piece in getattr(edge, "geoms", [edge]):
            if piece.geom_type != "LineString" or piece.length < 4.0:
                continue
            n = max(1, math.ceil(piece.length / STEP_M))
            pts = [piece.interpolate(piece.length * k / n).coords[0] + (0.0,) for k in range(n + 1)]
            if run := _run("heras-panel", 0.0, pts, f"osm/way/{wid}", clear):
                out.append(run)
    return out


def _ground(runs, dtm):
    """Each run's points at the DTM's height (0 off it)."""
    for r in runs:
        xy = np.array([q[:2] for q in r["pts"]])
        h = np.nan_to_num(elevation.sample(dtm, xy)) if dtm else np.zeros(len(xy))
        r["pts"] = [[q[0], q[1], round(float(z), 3)] for q, z in zip(r["pts"], h)]
    return runs


def build(graph, roads_osm, furniture, buildings, tags, extent=None, dtm=None):
    """boundaries.json's dict. roads_osm: the main cache (highways, parks and gardens); furniture: the _furniture cache (barrier ways
    and nodes, works sites); buildings: [(id, Polygon, height_m)] as built; tags: their OSM tags."""
    edges = [(e["id"], [(q["e"], q["n"]) for q in e["points"]], e.get("widthM", 6.0) / 2) for e in graph["edges"] if len(e["points"]) > 1]
    ridden = [(LineString(p), h) for _, p, h in edges]
    net = unary_union([g for g, _ in ridden])
    cars = [(LineString(p), highway_width(t) / 2) for t, p, _ in osmmod.lines(roads_osm) if t.get("highway") in ROADS and len(p) > 1]
    els = furniture.get("elements", [])
    gates = []
    for el in els:
        t = el.get("tags", {})
        if el["type"] == "node" and t.get("barrier") in GATES:
            m = re.match(r"\s*(\d+(\.\d+)?)", t.get("width", ""))
            e, n = osmmod._bng([el])[0]
            gates.append((e, n, float(m.group(1)) if m else GATE_M if t["barrier"] != "lift_gate" else 3.5))
    clear = Clear(cars, ridden, gates)
    gardens = [g for t, g, _ in osmmod.polygons(roads_osm) if t.get("leisure") in ("park", "garden")]
    runs = osm_runs({"elements": [el for el in els if el["type"] == "way"]}, net, extent, dtm, gardens,
                    [list(g.exterior.coords) for _, g, _ in buildings if g.geom_type == "Polygon"], clear)
    osm_lines = [LineString([q[:2] for q in r["pts"]]) for r in runs]
    lowered = [osmmod._bng([el])[0] for el in els if el["type"] == "node" and el.get("tags", {}).get("barrier") == "kerb"
               and el["tags"].get("kerb") in ("lowered", "flush")]
    front = front_runs(edges, buildings, tags, [g for g, _ in cars], osm_lines, lowered, clear)
    sites = [(el["id"], g) for el in els if el.get("tags", {}).get("landuse") == "construction" and el["type"] != "node"
             and (g := _shape(el)) is not None and g.geom_type in ("Polygon", "MultiPolygon")]
    works = works_runs(sites, ridden, clear)
    out = runs + _ground(front + works, dtm)
    if extent:
        e0, n0, e1, n1 = extent
        out = [r for r in out if any(e0 <= q[0] < e1 and n0 <= q[1] < n1 for q in r["pts"])]
    metres = Counter()
    for r in out:
        metres[r["t"] + (" (rule)" if r["src"].startswith("rule") else "")] += float(_cum(r["pts"])[-1])
    return {"attribution": ATTRIBUTION, "runs": out, "counts": {k: round(v) for k, v in sorted(metres.items())}}


def run(area, out_dir, raw=None):
    from .build_area import _tiles
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    cfg = tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    graph = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))
    roads = osmmod.fetch_area(area, extent, raw)
    furniture = osmmod.fetch_area(area, extent, raw, "_furniture", FURNITURE_SELECTORS)
    feats = osmmod.fetch_area(area, extent, raw, "_features", osmmod.FEATURE_QUERY)
    dtm = _tiles(str(ROOT / cfg["lidar"]["dtm"]), tuple(cfg["bbox_bng"])) if "lidar" in cfg else None
    d = build(graph, roads, furniture, built_buildings(out_dir), osm_tags(feats), extent, dtm)
    p = out_dir / "boundaries.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['runs'])} runs, metres {d['counts']}")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write boundaries.json beside an area's graph.json (needs the cached OSM and built chunks)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
