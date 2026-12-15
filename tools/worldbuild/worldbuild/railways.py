"""python -m worldbuild.railways london_p1 --out ../../game/world_data/london_p1 [--survey <md>]  (run from tools/worldbuild)

railways.json beside graph.json (1.4): the open-air railways in the area's chunks, read by OpenBike.Core.World.RailwaysData and drawn by
the game's RailwayDressing (procedural ballast, rails, conductor rails, sleepers, platform bodies, retaining walls and decks; the rail-kit
models for everything else). Scenery only: graph.json and routes.json never change; each chunk's terrain.r32 is bedded under the track.
BNG metres (2 dp). Heights: `line` is the rail head; the ballast's top is HEAD_M under it and its foot (the formation) FORMATION_M.

  lines[]     {id, way, kind, rail, tracks, gauge, spacing, elec, fence: [left, right], span?, line: [[e, n, h]], ground: [g]}
              One OSM railway way (rail, light_rail, subway, narrow_gauge; not tunnel=yes, not covered=yes, not underground: layer < 0
              with a tunnel, or layer <= DEEP_LAYER), clipped to the chunks, sampled every STEP_M and cut into runs of one kind:
              surface, embankment, cutting (OSM's tag, or the DTM beside the track SLOPE_M under or over it), viaduct-brick,
              viaduct-concrete (light rail) or girder (a short bridge, or one over water or a road), from OSM's bridge and layer
              tags. Heights: the DTM along the track (it sees the ballast) smoothed (a rolling median then mean, its grade held to
              MAX_GRADE), plus HEAD_ON_DTM_M; on a structure the DSM's deck (the lowest return across it, a rolling low quantile:
              trains and parapets are cut back), plus HEAD_ON_DSM_M; where a ridden road's bridge carries the railway over it
              (road_structures.json's span over a railway) the span's top, so the two layers meet (span: its id; the game draws no
              second deck there); at a level crossing the road's own height. Ends shared by two ways are joined and feathered over
              JOIN_M. tracks/spacing: OSM's `tracks` (London maps most lines a way per track: 1), TRACK_SPACING_M apart. elec: ole
              (25 kV contact line), 4th (London Underground), 3rd (750 V DC), ole+3rd or none. fence: per side, whether a lineside
              fence stands there (no other track within NEIGHBOUR_M that side, at grade).
  platforms[] {id, ring: [[e, n]], h, edges: [[[e, n]]]}  railway=platform / public_transport=platform areas (or lines, buffered) within
              PLATFORM_NEAR_M of a drawn track, h PLATFORM_M over the nearest rail head; edges: the ring's runs facing a track (the
              coping, yellow line and tactile strip go there). Clear of the lane rule's corridor.
  stations[]  {id, e, n, buildings: ["osm-<id>"]}  railway=station / halt nodes with a drawn track within STATION_NEAR_M; buildings:
              the building=train_station footprints within STATION_NEAR_M (drawn by the buildings layer). No names (signs stay blank).
  items[]     {model, e, n, h, yaw, w?, top?, ground?}  rail-kit models (game/assets/manifest/rail-kit.json) at (e, n, h), yaw the
              compass bearing (radians) of the model's along-track axis; w: the width it spans across; top and ground: a structure's
              deck top and the ground its feet stand on (the game scales it between). OSM's signals (railway=signal) snapped to a track,
              else one every SIGNAL_EVERY_M; OLE masts every MAST_EVERY_M on 25 kV lines (a portal over two to four tracks side by
              side); location cases, REBs, mileage posts, buffer stops; viaduct bays and piers, girder spans; footbridges over the
              tracks (highway=footway|path|steps + bridge); platform canopies, lamps, benches, shelters, signs and help points.
  decks[]     {id, line: [[e, n, h]], half, depth, ground}  a structure's slab where no kit piece carries the track (a low bridge).
  piers[]     {e, n, top, ground, yaw, w, l, kind}  a procedural pier (brick or concrete) under a girder.
  walls[]     {id, side, line: [[e, n, h]], top, kind}  a cutting's retaining wall (the DTM WALL_RISE_M over the formation within
              WALL_NEAR_M), its foot at the formation.
  fences[]    {id, kind, line: [[e, n, h]]}  lineside fences (palisade near stations and roads, mesh elsewhere) at FENCE_M off the outer
              track, on the ground.
  crossings[] {edge, e, n, kind, rail_h, road_h, clearance, osm, span?}  every place a drawn track crosses a ridden edge: over (the
              railway on a bridge over the road: clearance is its soffit over the road), under (the road over it), level.
Everything static keeps the lane rule: nothing from 0.15 to 2.3 m over a ridden road within 1.9 m of its centreline (LANE_M plus
LANE_MARGIN_M, plus the piece's own reach), unless it stands HEADROOM_M or more over the road.

One extra layer from the area's Geofabrik extract, cached as data/raw/osm_<area>_rail.json (the chunks' tiles). Optional for the game:
without it no railway is drawn. (c) OpenStreetMap contributors, ODbL; Environment Agency LiDAR DSM/DTM, OGL v3.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

from . import osm as osmmod
from . import road_structures as rs

ROOT = Path(__file__).resolve().parents[1]
QUERY = ['way["railway"~"^(rail|light_rail|subway|narrow_gauge|platform|station)$"]',
         'way["public_transport"="platform"]', 'relation["public_transport"="platform"]', 'relation["railway"="platform"]',
         'way["building"="train_station"]', 'relation["building"="train_station"]', 'way["landuse"="railway"]', 'relation["landuse"="railway"]',
         'node["railway"~"^(signal|level_crossing|crossing|station|halt|buffer_stop|switch|milestone)$"]',
         'way["highway"~"^(footway|path|steps|cycleway)$"]["bridge"]']
ATTRIBUTION = ["Railways, platforms, stations and signals (c) OpenStreetMap contributors, ODbL",
               "Track, deck and cutting heights: Environment Agency LiDAR DSM/DTM, OGL v3"]
LINES = {"rail", "light_rail", "subway", "narrow_gauge"}
DEEP_LAYER = -2
STEP_M = 2.0
GAUGE_M = 1.435
TRACK_SPACING_M = 3.4
HEAD_M, FORMATION_M = 0.17, 0.5
HEAD_ON_DTM_M, HEAD_ON_DSM_M = 0.2, 0.1
SPAN_HEAD_M = HEAD_M + 0.3   # on a ridden road's span the ballast's shoulders stand on its top (the span is a solid box)
MAX_GRADE = 0.035
JOIN_M = 40.0
SIDE_M = (4.0, 7.0, 10.0)
SLOPE_M = 2.0
LIFT_M = 2.5          # a structure's deck this far over the ground carries kit supports (under it: a slab, decks[])
MIN_RUN_M = 20.0
NEIGHBOUR_M = 5.0
FENCE_M = 3.2
PLATFORM_M = 0.915
PLATFORM_NEAR_M = 6.0
STATION_NEAR_M = 150.0
SIGNAL_EVERY_M, MAST_EVERY_M, CASE_EVERY_M, REB_EVERY_M, POST_EVERY_M = 800.0, 60.0, 400.0, 2000.0, 402.0
BAY_M, DLR_M, GIRDER_M = 10.0, 25.0, 15.0
GIRDER_MAX_M = 60.0
WALL_RISE_M, WALL_NEAR_M = 2.5, 6.0
LANE_M, LANE_MARGIN_M = rs.LANE_M, rs.LANE_MARGIN_M
HEADROOM_M = 2.4
OLE_MAST_M = 3.0         # rail-ole-mast serves a track 3 m off it (the kit's frame)
GIRDER_DECK_M = 0.7      # rail-girder-span-15m: its deck top over its bearings
FOOT_WALK_M = 0.3        # rail-footbridge-span: its walk over its base
STAIR_LANDING_M = 6.6    # rail-footbridge-stair: its top landing's middle this far along its -Z
DIVE_M = 0.5   # a track under a ridden carriageway (not a level crossing) runs this far under the road's surface (OSM's tunnel starts late)
RAIL_DEPTH_M = rs.SPAN_DEPTH_M["railway"]
CROSS_LEVEL_M = 1.0
LEVEL_HEAD_M = 0.17   # a level crossing's rail head: 2 cm over the ridden ribbon (drawn WorldLoader.RideableLift over the graph)
PIN_M, PIN_REACH_M = 10.0, 60.0   # a span pins the tracks within this of its ends along the road (its line is short), feathered this far


def _r(v):
    return round(float(v), 2)


# ---------------------------------------------------------------- tags

def _layer(t):
    return rs._layer(t)


def drawn(t):
    """A railway way the layer draws: open air, not underground."""
    if t.get("railway") not in LINES:
        return False
    if t.get("tunnel", "no") not in ("no",) or t.get("covered", "no") not in ("no",):
        return False
    return _layer(t) > DEEP_LAYER


def elevated_tag(t):
    return t.get("bridge", "no") not in ("no",) or (_layer(t) >= 1 and t.get("embankment", "no") == "no")


def electrification(t):
    e, v = t.get("electrified", ""), t.get("voltage", "")
    ole = "contact_line" in e
    rail = "rail" in e.split(";") or "4th_rail" in e or "3rd_rail" in e
    if ole and rail:
        return "ole+3rd"
    if ole:
        return "ole"
    if "4th_rail" in e or (rail and t.get("railway") == "subway"):
        return "4th"
    if rail:
        return "3rd"
    return "none"


# ---------------------------------------------------------------- geometry helpers

def resample(xy, step=STEP_M):
    """Points every `step` along a polyline (its ends kept)."""
    line = LineString(xy)
    n = max(2, int(math.ceil(line.length / step)) + 1)
    return np.array([line.interpolate(d).coords[0] for d in np.linspace(0, line.length, n)])


def frame(xy):
    return rs._frame(np.asarray(xy, float))


def runs(mask, min_n=1, gap=0):
    return rs._runs(mask, min_n, gap)


def rolling(v, k, fn):
    k = max(1, k | 1)
    p = np.pad(np.asarray(v, float), k // 2, mode="edge")
    return fn(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)


def smooth(v, med=9, mean=21):
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    if not ok.any():
        return v
    v = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
    return rolling(rolling(v, med, np.median), mean, np.mean)


def hold_grade(h, s, grade=MAX_GRADE):
    """h with no step between samples steeper than grade (forward then back: a ramp, never a spike)."""
    h = np.asarray(h, float).copy()
    for idx in (range(1, len(h)), range(len(h) - 2, -1, -1)):
        for i in idx:
            j = i - 1 if idx.step == 1 else i + 1
            lim = grade * abs(s[i] - s[j])
            h[i] = min(max(h[i], h[j] - lim), h[j] + lim)
    return h


def feather(h, s, at, target, reach=JOIN_M):
    """h moved to target at arc length `at`, the change faded linearly to nothing `reach` either side (longer where the change is
    big, so the fade never climbs faster than MAX_GRADE)."""
    d = target - np.interp(at, s, h)
    reach = max(reach, abs(d) / MAX_GRADE)
    w = np.clip(1 - np.abs(s - at) / reach, 0, 1)
    return h + d * w


def deck_height(dsm_low):
    """A structure's deck from the lowest DSM return across it: a rolling low quantile (a train or a parapet over it is cut back)."""
    v = np.asarray(dsm_low, float)
    ok = np.isfinite(v)
    if not ok.any():
        return v
    v = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
    return rolling(rolling(v, 31, lambda a, axis: np.quantile(a, 0.2, axis=axis)), 15, np.mean)


# ---------------------------------------------------------------- inputs

def rail_osm(area, raw):
    """The rail layer, from the area's extract within its chunks (cached as osm_<area>_rail.json)."""
    raw = Path(raw)
    cache = raw / f"osm_{area}_rail.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    out = ROOT.parents[1] / "game" / "world_data" / area / "chunks" / "index.json"
    tiles = [tuple(map(int, c["id"].split("_"))) for c in json.loads(out.read_text(encoding="utf-8"))["chunks"]]
    return osmmod.fetch(None, cache, QUERY, osmmod.pbf_path(area), tiles)


def chunk_area(wd):
    ix = json.loads((Path(wd) / "chunks" / "index.json").read_text(encoding="utf-8"))
    return unary_union([shapely.box(c["e0"], c["n0"], c["e1"], c["n1"]) for c in ix["chunks"]])


class Net:
    """The ridden centrelines: their points with heights and half widths, for the lane rule and the crossings."""

    def __init__(self, graph):
        self.edges = graph["edges"]
        pts, h, half, eid = [], [], [], []
        for e in self.edges:
            for q in e["points"]:
                pts.append((q["e"], q["n"]))
                h.append(q["h"])
                half.append(e["widthM"] / 2)
                eid.append(e["id"])
        self.xy, self.h, self.half, self.eid = np.array(pts), np.array(h), np.array(half), eid
        self.tree = STRtree(shapely.points(self.xy))
        self.lines = [LineString([(q["e"], q["n"]) for q in e["points"]]) for e in self.edges]
        self.ltree = STRtree(self.lines)

    def near(self, pts, reach):
        """Per point: (index of the nearest ridden point within reach or -1, its distance)."""
        P = shapely.points(np.asarray(pts, float).reshape(-1, 2))
        idx = np.full(len(P), -1)
        dist = np.full(len(P), np.inf)
        if not len(P):
            return idx, dist
        (pi, ni), d = self.tree.query_nearest(P, max_distance=reach, return_distance=True, all_matches=False)
        idx[pi], dist[pi] = ni, d
        return idx, dist

    def lane_ok(self, pts, base, top, reach=0.0):
        """Per point: a piece from base to top (absolute heights) at pts, reaching `reach` round it, keeps the lane rule (with the
        ribbon's own half width, so nothing stands on a carriageway at all)."""
        pts = np.asarray(pts, float).reshape(-1, 2)
        base = np.broadcast_to(np.asarray(base, float), (len(pts),))
        top = np.broadcast_to(np.asarray(top, float), (len(pts),))
        idx, dist = self.near(pts, 12.0 + reach)
        ok = np.ones(len(pts), bool)
        for i in np.flatnonzero(idx >= 0):
            j = idx[i]
            if dist[i] - reach > max(LANE_M + LANE_MARGIN_M, self.half[j] + 0.5):
                continue
            road = self.h[j]
            if base[i] >= road + HEADROOM_M or top[i] <= road + rs.LANE_MARGIN_M:
                continue
            ok[i] = False
        return ok


# ---------------------------------------------------------------- tracks

def tracks_of(rail, area_geom):
    """[(way id, tags, [(e, n)] pieces in the chunks, node ids at the way's ends)] for the drawn railway ways."""
    out = []
    for el in rail["elements"]:
        if el["type"] != "way" or not drawn(el.get("tags", {})):
            continue
        xy = osmmod._bng(el["geometry"])
        if len(xy) < 2:
            continue
        g = LineString(xy).intersection(area_geom)
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "LineString" and part.length >= 4.0:
                c = list(part.coords)
                ends = (el["nodes"][0] if Point(c[0]).distance(Point(xy[0])) < 0.5 else None,
                        el["nodes"][-1] if Point(c[-1]).distance(Point(xy[-1])) < 0.5 else None)
                out.append((el["id"], el["tags"], c, ends))
    return out


def read_track(xy, dtm, dsm):
    """A track's 2 m samples: xy, s, normals, the DTM along it, the lowest DSM across +-1 m, the DTM either side at SIDE_M."""
    xy = resample(xy)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
    _, nrm = frame(xy)
    low = np.nanmin(np.stack([dsm(xy + nrm * o) for o in (-1.0, 0.0, 1.0)]), axis=0)
    side = np.stack([np.stack([dtm(xy + sgn * nrm * d) for d in SIDE_M], axis=1) for sgn in (1, -1)], axis=1)
    return {"xy": xy, "s": s, "nrm": nrm, "dtm": dtm(xy), "dsm": low, "side": side}


def classify(tags, r, water, roads, ridden_spans):
    """Per sample: kind (surface, embankment, cutting, viaduct-brick, viaduct-concrete, girder), and the span id per sample (or None)."""
    n = len(r["xy"])
    kind = np.array(["surface"] * n, dtype=object)
    base = smooth(r["dtm"])
    side = r["side"] - base[:, None, None]
    with np.errstate(all="ignore"):
        fall = np.nanmax(side[:, :, :2], axis=2)  # both sides' highest point within 7 m: under the track both ways = embankment
        rise = np.nanmax(side[:, :, :2], axis=2)
    emb = np.all(np.nan_to_num(fall, nan=0) < -SLOPE_M, axis=1) | (tags.get("embankment", "no") not in ("no",))
    cut = np.any(np.nan_to_num(rise, nan=0) > SLOPE_M, axis=1) | (tags.get("cutting", "no") not in ("no",))
    for a, b in runs(emb, int(MIN_RUN_M / STEP_M), 2):
        kind[a:b] = "embankment"
    for a, b in runs(cut & ~emb, int(MIN_RUN_M / STEP_M), 2):
        kind[a:b] = "cutting"
    if elevated_tag(tags):
        line = LineString(r["xy"])
        length = r["s"][-1]
        over_water = water is not None and len(water.query(line, predicate="intersects")) > 0
        over_road = roads is not None and len(roads.query(line, predicate="crosses")) > 0
        if tags.get("railway") == "light_rail":
            k = "viaduct-concrete"
        elif over_water or (length <= GIRDER_MAX_M and tags.get("bridge") != "viaduct"):
            k = "girder"
        else:
            k = "viaduct-brick"
        kind[:] = k
        if over_road and k == "viaduct-brick" and length <= GIRDER_MAX_M:
            kind[:] = "girder"
    span = np.array([None] * n, dtype=object)
    pin = np.array([None] * n, dtype=object)
    if ridden_spans:
        P = shapely.points(r["xy"])
        for sid, box, wide in ridden_spans:
            span[shapely.contains(box, P)] = sid
            pin[shapely.contains(wide, P)] = sid
    return kind, span, pin


def heights(tags, r, kind):
    """Rail head heights along a track (see the module docstring)."""
    s = r["s"]
    ground = hold_grade(smooth(r["dtm"]), s) + HEAD_ON_DTM_M
    h = ground.copy()
    el = np.array([k in ("viaduct-brick", "viaduct-concrete", "girder") for k in kind])
    if el.any():
        deck = deck_height(r["dsm"]) + HEAD_ON_DSM_M
        lifted = np.where(np.isfinite(deck) & (deck > ground), deck, ground)
        h = hold_grade(rolling(np.where(el, lifted, ground), 9, np.mean), s)
    return h


def anchor(tracks, spans_top, extra=None):
    """The anchors applied last, across the ways they join (an OSM bridge is its own short way): each run of a track under a ridden
    road's span (its pin) held at the span's top (the deck's surface the road layer drew), each level crossing at the road's height;
    the change faded linearly to nothing PIN_REACH_M past the run (longer where it is big: never over MAX_GRADE), through the ways
    sharing an end with it. Where fades overlap their changes are averaged by weight cubed (the nearer anchor all but wins, and with no
    step where it takes over); one alone gives weight x change. With extra (k, from s, to s, target): only those."""
    at = {}
    for k, t in enumerate(tracks):
        for end, node in zip((0, len(t["s"]) - 1), t["ends"]):
            if node is not None:
                at.setdefault(node, []).append((k, end))
    anchors = [(k, lo, hi, target, PIN_REACH_M) for k, lo, hi, target in extra or []]
    for k, t in enumerate(tracks if extra is None else []):
        for sid in {x for x in t["pin"] if x is not None}:
            idx = np.flatnonzero(t["pin"] == sid)
            anchors.append((k, t["s"][idx[0]], t["s"][idx[-1]], spans_top[sid] + SPAN_HEAD_M, PIN_REACH_M))
        for a, road_h in t["level"]:
            anchors.append((k, a, a, road_h + LEVEL_HEAD_M, PIN_REACH_M))
    wsum = [np.zeros(len(t["s"])) for t in tracks]
    dsum = [np.zeros(len(t["s"])) for t in tracks]
    for k, lo, hi, target, reach in anchors:
        t = tracks[k]
        d = target - float(np.interp((lo + hi) / 2, t["s"], t["h"]))
        reach = max(reach, abs(d) / MAX_GRADE)
        todo, seen = [(k, None, 0.0)], set()
        while todo:
            j, entry, off = todo.pop()
            if j in seen:
                continue
            seen.add(j)
            s = tracks[j]["s"]
            dist = np.maximum(0, np.maximum(s - hi, lo - s)) if entry is None else off + np.abs(s - s[entry])
            w = np.clip(1 - dist / reach, 0, 1)
            wsum[j] += w ** 3
            dsum[j] += w ** 4 * d
            for end, node in zip((0, len(s) - 1), tracks[j]["ends"]):
                if node is not None and dist[end] < reach:
                    todo += [(o, oe, float(dist[end])) for o, oe in at.get(node, []) if o not in seen]
    for t, w, d in zip(tracks, wsum, dsum):
        t["h"] = t["h"] + np.divide(d, w, out=np.zeros_like(d), where=w > 1e-12)


def dives(tracks, net):
    """Runs of track inside a ridden road's lane (within its half width plus 0.5 m, at least LANE_M + LANE_MARGIN_M, of the centreline)
    standing in the lane's band over the road, away from level crossings and span pins: the track goes under the road there (a portal
    ramp whose OSM tunnel starts late), held DIVE_M under the road's surface."""
    out = []
    for k, t in enumerate(tracks):
        idx, dist = net.near(t["xy"], 12.0)
        bad = np.zeros(len(t["s"]), bool)
        for i in np.flatnonzero(idx >= 0):
            j = idx[i]
            if dist[i] > max(LANE_M + LANE_MARGIN_M, net.half[j] + 0.5) or t["pin"][i] is not None:
                continue
            if any(abs(t["s"][i] - a) < 8 for a, _ in t["level"]):
                continue
            head = t["h"][i]
            bad[i] = net.h[j] - DIVE_M < head < net.h[j] + HEADROOM_M   # its rails, sleepers and ballast in the lane's band
        for a, b in runs(bad, 1, 2):
            road = float(np.min(net.h[idx[a:b][idx[a:b] >= 0]]))
            out.append((k, t["s"][a], t["s"][b - 1], road - DIVE_M))
    return out


def join(tracks, passes=2):
    """The ends two or more ways share (an OSM node) moved to their mean height, feathered back along each (twice: a junction joins
    three ways)."""
    for _ in range(passes):
        at = {}
        for k, t in enumerate(tracks):
            for end, node in zip((0, -1), t["ends"]):
                if node is not None:
                    at.setdefault(node, []).append((k, end))
        for users in at.values():
            if len(users) < 2:
                continue
            target = float(np.mean([tracks[k]["h"][end] for k, end in users]))
            for k, end in users:
                t = tracks[k]
                t["h"] = feather(t["h"], t["s"], t["s"][end], target)


def harmonise(tracks, passes=2):
    """Tracks side by side (within NEIGHBOUR_M, parallel, within 1.5 m of each other's height) averaged together: one bed, one deck."""
    lines = [LineString(t["xy"]) for t in tracks]
    tree = STRtree(lines)
    pairs = []
    for k, t in enumerate(tracks):
        P = shapely.points(t["xy"])
        pi, li = tree.query(P, predicate="dwithin", distance=NEIGHBOUR_M)
        for p, l in zip(pi, li):
            if l == k:
                continue
            o = tracks[l]
            j = int(np.argmin(np.hypot(*(o["xy"] - t["xy"][p]).T)))
            tan = np.array([t["nrm"][p][1], -t["nrm"][p][0]])
            otan = np.array([o["nrm"][j][1], -o["nrm"][j][0]])
            if abs(tan @ otan) > 0.95:
                pairs.append((k, p, l, j))
    for _ in range(passes):
        new = [t["h"].copy() for t in tracks]
        acc = [np.ones(len(t["h"])) for t in tracks]
        for k, p, l, j in pairs:
            a, b = tracks[k]["h"][p], tracks[l]["h"][j]
            if abs(a - b) < 1.5:
                new[k][p] += b
                acc[k][p] += 1
        for t, v, c in zip(tracks, new, acc):
            t["h"] = rolling(v / c, 15, np.mean)


def neighbours(tracks):
    """Per track, per sample: the signed offset of the nearest other drawn track to its left (+) and right (-) within NEIGHBOUR_M
    (NaN: none), parallel to it."""
    lines = [LineString(t["xy"]) for t in tracks]
    tree = STRtree(lines)
    out = []
    for k, t in enumerate(tracks):
        xy, nrm = t["xy"], t["nrm"]
        tan = np.column_stack([nrm[:, 1], -nrm[:, 0]])
        left = np.full(len(xy), np.nan)
        right = np.full(len(xy), np.nan)
        P = shapely.points(xy)
        pi, li = tree.query(P, predicate="dwithin", distance=NEIGHBOUR_M)
        for p, l in zip(pi, li):
            if l == k:
                continue
            other = lines[l]
            q = other.interpolate(other.project(P[p]))
            d = np.array(q.coords[0]) - xy[p]
            off = float(d @ nrm[p])
            if abs(off) < 1.5 or abs(float(d @ tan[p])) > 1.0:
                continue
            u = other.project(q)
            a, b = other.interpolate(max(0, u - 2)), other.interpolate(min(other.length, u + 2))
            v = np.array(b.coords[0]) - np.array(a.coords[0])
            if np.hypot(*v) < 1e-6 or abs(v @ tan[p]) / np.hypot(*v) < 0.9:
                continue
            if off > 0:
                left[p] = off if np.isnan(left[p]) else min(left[p], off)
            else:
                right[p] = off if np.isnan(right[p]) else max(right[p], off)
        out.append((left, right))
    return out


# ---------------------------------------------------------------- crossings with the ridden roads

def crossings(tracks, net, spans):
    """[{edge, e, n, kind, rail_h, road_h, clearance, osm, span}] for every drawn track crossing a ridden edge."""
    out = []
    for t in tracks:
        line = LineString(t["xy"])
        for li in net.ltree.query(line, predicate="intersects"):
            x = line.intersection(net.lines[li])
            for p in getattr(x, "geoms", [x]):
                if p.geom_type != "Point":
                    continue
                k = int(np.argmin(np.hypot(*(t["xy"] - (p.x, p.y)).T)))
                e = net.edges[li]
                pts = np.array([[q["e"], q["n"]] for q in e["points"]])
                j = int(np.argmin(np.hypot(*(pts - (p.x, p.y)).T)))
                road_h = e["points"][j]["h"]
                rail_h = float(t["h"][k])
                sp = t["span"][k]
                if rail_h - road_h > CROSS_LEVEL_M:
                    kind = "over"
                    soffit = spans[sp]["soffit"] if sp else rail_h - HEAD_ON_DSM_M - RAIL_DEPTH_M
                    clear = soffit - road_h
                elif road_h - rail_h > CROSS_LEVEL_M:
                    kind, clear = "under", road_h - rail_h
                else:
                    kind, clear = "level", 0.0
                out.append({"edge": e["id"], "road": e["roadName"], "e": _r(p.x), "n": _r(p.y), "kind": kind, "rail_h": _r(rail_h),
                            "road_h": _r(road_h), "clearance": _r(clear), "osm": t["way"], "span": sp, "rail": t["rail"]})
    # one row per crossing site: tracks a few metres apart crossing the same road
    rows = []
    for c in sorted(out, key=lambda c: (c["edge"], c["e"])):
        if rows and rows[-1]["edge"] == c["edge"] and math.hypot(rows[-1]["e"] - c["e"], rows[-1]["n"] - c["n"]) < 25 \
                and rows[-1]["kind"] == c["kind"]:
            rows[-1]["tracks"] += 1
            rows[-1]["clearance"] = min(rows[-1]["clearance"], c["clearance"])
            continue
        rows.append({**c, "tracks": 1})
    return rows


# ---------------------------------------------------------------- the layer

def build_layer(area, wd, raw, log=print):
    wd, raw = Path(wd), Path(raw)
    graph = json.loads((wd / "graph.json").read_text(encoding="utf-8"))
    net = Net(graph)
    rail = rail_osm(area, raw)
    dtm, dsm = rs.sampler(raw, "dtm"), rs.sampler(raw, "dsm")
    area_geom = chunk_area(wd)
    bbox = tuple(osmmod.config(area)["bbox_bng"])
    base = osmmod.fetch_area(area, bbox, raw)
    water_polys = [g for t, g, _ in osmmod.polygons(base) if t.get("natural") == "water" or t.get("waterway") == "riverbank"]
    water = STRtree(water_polys) if water_polys else None
    hw = [(t, LineString(p)) for t, p, _ in osmmod.lines(base) if t.get("highway") not in rs.NOT_ROAD and t.get("area") != "yes"
          and not rs.is_tunnel(t) and not rs.is_bridge(t)]
    roads = STRtree([g for _, g in hw]) if hw else None
    road_half = [rs.highway_width_tag(t) / 2 for t, _ in hw]
    rsj = wd / "road_structures.json"
    spans = {}
    if rsj.exists():
        for sp in json.loads(rsj.read_text(encoding="utf-8")).get("spans", []):
            if sp["over"] == "railway":
                spans[sp["id"]] = sp
    span_polys = []
    for sid, sp in spans.items():
        a, b = np.array(sp["line"][0][:2]), np.array(sp["line"][-1][:2])
        d = b - a
        L = max(np.hypot(*d), 1e-6)
        d = d / L if L > 0.5 else np.array([1.0, 0.0])
        nrm = np.array([-d[1], d[0]])
        reach = sp["reach"]
        def rect(along):
            return Polygon([a - d * along + nrm * reach, b + d * along + nrm * reach, b + d * along - nrm * reach, a - d * along - nrm * reach])
        span_polys.append((sid, rect(0.5), rect(PIN_M)))
    spans_top = {k: v["top"] for k, v in spans.items()}
    levels = [el for el in rail["elements"] if el["type"] == "node" and el["tags"].get("railway") == "level_crossing"]
    level_pts = [Point(osmmod._bng([{"lat": el["lat"], "lon": el["lon"]}])[0]) for el in levels]

    # --- tracks, read and classified
    tracks = []
    for wid, tags, xy, ends in tracks_of(rail, area_geom):
        r = read_track(xy, dtm, dsm)
        kind, span, pin = classify(tags, r, water, roads, span_polys)
        level = []
        for lp in level_pts:   # a level crossing on a ridden road: the track meets the road's own height there
            if LineString(r["xy"]).distance(lp) < 3.0:
                idx, dist = net.near([(lp.x, lp.y)], 8.0)
                if idx[0] >= 0:
                    k = int(np.argmin(np.hypot(*(r["xy"] - (lp.x, lp.y)).T)))
                    level.append((r["s"][k], net.h[idx[0]]))
        h = heights(tags, r, kind)
        tracks.append({"way": wid, "tags": tags, "rail": tags["railway"], "ends": ends, **r, "kind": kind, "span": span, "pin": pin, "h": h,
                       "elec": electrification(tags), "level": level})
    join(tracks)
    harmonise(tracks)
    for t in tracks:
        t["h"] = hold_grade(rolling(t["h"], 7, np.mean), t["s"], MAX_GRADE * 1.4)
    join(tracks)
    anchor(tracks, spans_top)
    for _ in range(4):   # a dive's fade can pull the track beside it into the lane's band: dive again until none does
        dv = dives(tracks, net)
        if not dv:
            break
        anchor(tracks, spans_top, dv)
    for t in tracks:   # a pinned track standing clear of the ground is on a bridge
        up = (t["h"] - HEAD_M - FORMATION_M - np.nan_to_num(t["dtm"], nan=-99) > LIFT_M) & np.array([p is not None for p in t["pin"]])
        t["kind"] = np.where(up & np.isin(t["kind"], ["surface", "embankment", "cutting"]), "girder", t["kind"])
    nb = neighbours(tracks)
    out = {"attribution": ATTRIBUTION, "lines": [], "platforms": [], "stations": [], "items": [], "decks": [], "piers": [],
           "walls": [], "fences": [], "crossings": []}
    items = out["items"]
    taken = {}   # model -> STRtree-free spatial hash of placed centres (dedupe items shared by tracks side by side)

    def free(model, e, n, gap):
        key = (model, int(e // gap), int(n // gap))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for q in taken.get((model, key[1] + dx, key[2] + dy), []):
                    if math.hypot(q[0] - e, q[1] - n) < gap:
                        return False
        taken.setdefault(key, []).append((e, n))
        return True

    def bearing(t, i):
        j0, j1 = max(0, i - 1), min(len(t["xy"]) - 1, i + 1)
        d = t["xy"][j1] - t["xy"][j0]
        return math.atan2(d[0], d[1])

    def item(model, e, n, h, yaw, **kw):
        items.append({"model": model, "e": _r(e), "n": _r(n), "h": _r(h), "yaw": round(float(yaw), 4), **{k: _r(v) for k, v in kw.items()}})

    counts = {}

    def count(k, v=1):
        counts[k] = counts.get(k, 0) + v

    road_buf = unary_union([g.buffer(road_half[i] + 1.5) for i, (_, g) in enumerate(hw)]) if hw else None
    road_prep = prep(road_buf) if road_buf is not None else None

    for k, t in enumerate(tracks):
        xy, s, h, nrm, kind = t["xy"], t["s"], t["h"], t["nrm"], t["kind"]
        n = len(xy)
        left, right = nb[k]
        g = np.where(np.isfinite(t["dtm"]), t["dtm"], h - HEAD_ON_DTM_M)
        tr = int(str(t["tags"].get("tracks", "1")).split(";")[0]) if str(t["tags"].get("tracks", "1")).split(";")[0].isdigit() else 1
        at_grade = np.array([x in ("surface", "embankment", "cutting") for x in kind])
        elevated = ~at_grade
        lift = h - HEAD_M - FORMATION_M - g
        # --- the runs of one kind (the span runs split out)
        label = np.array([f"{kk}|{sp}" for kk, sp in zip(kind, t["span"])], dtype=object)
        cut = [0] + [i for i in range(1, n) if label[i] != label[i - 1]] + [n]
        for a, b in zip(cut, cut[1:]):
            if b - a < 2:
                a = max(0, a - 1)
            fence = [bool(at_grade[a] and np.isnan(left[a:b]).mean() > 0.5), bool(at_grade[a] and np.isnan(right[a:b]).mean() > 0.5)]
            line = {"id": f"w{t['way']}:{a}", "way": t["way"], "kind": kind[a], "rail": t["rail"], "tracks": max(1, tr),
                    "gauge": GAUGE_M if t["rail"] != "narrow_gauge" else 0.6, "spacing": TRACK_SPACING_M, "elec": t["elec"],
                    "fence": fence, "line": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(xy[a:b + 1], h[a:b + 1])],
                    "ground": [_r(v) for v in g[a:b + 1]]}
            if t["span"][a] is not None:
                line["span"] = t["span"][a]
            if t["level"]:
                line["level"] = [_r(at - s[a]) for at, _ in t["level"] if s[a] <= at <= s[min(b, n - 1)]]
            out["lines"].append(line)
            count(f"km {kind[a] if t['span'][a] is None else 'girder'}", (s[min(b, n - 1)] - s[a]) / 1000 * max(1, tr))
        # --- the structures under elevated runs
        for a, b in runs(elevated & np.array([x is None for x in t["span"]]), 1, 0):
            kk = kind[a]
            every = {"viaduct-brick": BAY_M, "viaduct-concrete": DLR_M, "girder": GIRDER_M}[kk]
            model = {"viaduct-brick": "rail-viaduct-bay-brick", "viaduct-concrete": "rail-viaduct-pier-concrete", "girder": "rail-girder-span-15m"}[kk]
            for d in np.arange(s[a] + every / 2, s[b - 1] - every / 2 + 0.01, every) if s[b - 1] - s[a] >= every else [(s[a] + s[b - 1]) / 2]:
                i = int(np.clip(np.searchsorted(s, d), a, b - 1))
                lo = (np.nan_to_num(left[i], nan=0) if np.isfinite(left[i]) and left[i] < NEIGHBOUR_M else 0)
                ro = (np.nan_to_num(right[i], nan=0) if np.isfinite(right[i]) and right[i] > -NEIGHBOUR_M else 0)
                mid = xy[i] + nrm[i] * (lo + ro) / 2
                width = 3.4 * max(1, tr) + abs(lo - ro) + 1.6
                top = h[i] - HEAD_M - 0.3
                gi = float(g[i]) if np.isfinite(g[i]) else top - 6
                if not free(model, mid[0], mid[1], every * 0.6):
                    continue
                if top - gi < LIFT_M:
                    sl = slice(max(a, i - 3), min(b, i + 4))
                    if not net.lane_ok(xy[sl], np.nan_to_num(g[sl], nan=gi) - 0.3, top, reach=width / 2).all():
                        continue   # its fascias would wall a ridden road: the road layer's span carries the track there
                    out["decks"].append({"id": f"w{t['way']}:d{i}", "line": [[_r(x), _r(y), _r(z)] for (x, y), z in
                                                                            zip(xy[max(a, i - 3):min(b, i + 4)], h[max(a, i - 3):min(b, i + 4)])],
                                         "half": _r(width / 2), "depth": 0.8, "ground": [_r(v) for v in g[max(a, i - 3):min(b, i + 4)]]})
                    count("decks")
                    continue
                foot = Point(mid).buffer(max(every, width) / 2)
                on_road = road_prep is not None and road_prep.intersects(foot)
                ok_lane = net.lane_ok([mid], gi, top, reach=max(every, width) / 2)[0]
                if kk == "viaduct-brick" and (on_road or not ok_lane):
                    model_here = "rail-girder-span-15m"
                else:
                    model_here = model
                if not ok_lane and kk != "girder":   # its legs would stand in the lane: a girder over the road instead
                    model_here = "rail-girder-span-15m"
                yaw = bearing(t, i)
                if model_here == "rail-viaduct-bay-brick":
                    seed = (int(mid[0] * 4) * 73856093 ^ int(mid[1] * 4) * 19349663) & 0xFFFF
                    if seed % 6 == 0 and not on_road:
                        model_here = "rail-viaduct-bay-brick-infill"
                    item(model_here, mid[0], mid[1], gi, yaw, w=width, top=top, ground=gi)
                elif model_here == "rail-viaduct-pier-concrete":
                    item(model_here, mid[0], mid[1], gi, yaw, w=width, top=top, ground=gi)
                else:
                    item("rail-girder-span-15m", mid[0], mid[1], top - GIRDER_DECK_M, yaw, w=width)
                    # piers at its ends where the ground is free (no road, no water)
                    for sgn in (-1, 1):
                        pe = mid + np.array([math.sin(yaw), math.cos(yaw)]) * sgn * GIRDER_M / 2
                        pt = Point(pe)
                        if (road_prep is not None and road_prep.intersects(pt.buffer(1.0))) or \
                                (water is not None and len(water.query(pt, predicate="intersects"))):
                            continue
                        pg = float(dtm(np.array([pe]))[0])
                        if not np.isfinite(pg) or top - GIRDER_DECK_M - pg < 1.0 or not net.lane_ok([pe], pg, top, reach=width / 2)[0]:
                            continue
                        if free("pier", pe[0], pe[1], 4.0):
                            out["piers"].append({"e": _r(pe[0]), "n": _r(pe[1]), "top": _r(top - GIRDER_DECK_M), "ground": _r(pg - 0.5), "yaw": round(yaw, 4),
                                                 "w": _r(width), "l": 1.5, "kind": "brick" if kk == "viaduct-brick" else "concrete"})
                            count("piers")
                count(model_here)
        # --- lineside: signals, masts, cases, REBs, mileage posts (at grade or on a structure, never in a lane)
        def lineside(every, model, off, base_dh=0.0, gap=None, top_dh=4.0, phase=0.0):
            for d in np.arange(phase % every, s[-1], every):
                i = int(min(np.searchsorted(s, d), n - 1))
                side = 1 if np.isnan(left[i]) else -1 if np.isnan(right[i]) else 0
                if side == 0:
                    continue
                p = xy[i] + nrm[i] * side * off
                base = (h[i] - HEAD_M - 0.1) if elevated[i] else float(g[i] if np.isfinite(g[i]) else h[i] - HEAD_ON_DTM_M)
                if not net.lane_ok([p], base, base + top_dh, reach=1.0)[0]:
                    continue
                if road_prep is not None and road_prep.intersects(Point(p)) and not elevated[i]:
                    continue
                if not free(model, p[0], p[1], gap or every * 0.5):
                    continue
                yaw = bearing(t, i) + (math.pi if side > 0 else 0)   # -X (and a signal's -Z face) towards the track's trains
                item(model, p[0], p[1], base, yaw)
                count(model)

        if t["tags"].get("service") not in ("yard", "siding", "spur"):
            lineside(CASE_EVERY_M, "rail-location-case", 2.6, gap=60.0, top_dh=1.6, phase=t["way"] % 97)
            lineside(REB_EVERY_M, "rail-reb", 4.2, gap=300.0, top_dh=3.0, phase=t["way"] % 911)
            lineside(POST_EVERY_M, "rail-mileage-post", 2.4, gap=200.0, top_dh=1.2, phase=t["way"] % 53)
            lineside(SIGNAL_EVERY_M, "rail-signal-led-3", 2.3, gap=300.0, top_dh=5.0, phase=t["way"] % 331)
        if "ole" in t["elec"]:
            for d in np.arange((t["way"] % 7) * 3.0, s[-1], MAST_EVERY_M):
                i = int(min(np.searchsorted(s, d), n - 1))
                lo = left[i] if np.isfinite(left[i]) else 0.0
                ro = right[i] if np.isfinite(right[i]) else 0.0
                group = 1 + (lo != 0) + (ro != 0)
                base = float(h[i])   # the kit's OLE stands with y 0 at the rail head
                yaw = bearing(t, i)
                if group == 1:
                    p = xy[i] + nrm[i] * OLE_MAST_M
                    model, w = "rail-ole-mast", None
                    yaw += math.pi   # its cantilever (-X) back over the track on its right
                else:
                    p = xy[i] + nrm[i] * (lo + ro) / 2
                    model, w = ("rail-ole-portal-2" if group == 2 else "rail-ole-portal-4"), abs(lo - ro) + 3.4 * 2 + 2.0
                if not free("ole", p[0], p[1], MAST_EVERY_M * 0.45):
                    continue
                if not net.lane_ok([p], base - 1.0, base + 8.0, reach=(w or 1.0) / 2)[0]:
                    continue
                if w:
                    item(model, p[0], p[1], base, yaw, w=w)
                else:
                    item(model, p[0], p[1], base, yaw)
                count(model)
    # --- OSM's own signals and buffer stops, snapped to a drawn track
    lines_all = [LineString(t["xy"]) for t in tracks]
    ltree = STRtree(lines_all) if lines_all else None
    for el in rail["elements"]:
        if el["type"] != "node" or ltree is None:
            continue
        kind = el["tags"].get("railway")
        if kind not in ("signal", "buffer_stop"):
            continue
        e, nn = osmmod._bng([{"lat": el["lat"], "lon": el["lon"]}])[0]
        li = ltree.query_nearest(Point(e, nn), max_distance=6.0)
        if not len(li):
            continue
        t = tracks[int(li[0])]
        i = int(np.argmin(np.hypot(*(t["xy"] - (e, nn)).T)))
        base = float(t["h"][i] - HEAD_M - 0.1) if t["kind"][i] not in ("surface", "embankment", "cutting") else float(
            t["dtm"][i] if np.isfinite(t["dtm"][i]) else t["h"][i] - HEAD_ON_DTM_M)
        yaw = math.atan2(*(t["xy"][min(i + 1, len(t["xy"]) - 1)] - t["xy"][max(i - 1, 0)]))
        if kind == "buffer_stop":
            p = t["xy"][i]
            model = "rail-buffer-stop"
            if i >= len(t["xy"]) / 2:   # at the way's end: its face (-Z) back along the track
                yaw += math.pi
        else:
            minor = any("shunting" in k or "minor" in k for k in el["tags"]) or t["tags"].get("service") in ("yard", "siding")
            off = float((np.array([e, nn]) - t["xy"][i]) @ t["nrm"][i])
            side = 1 if off >= 0 else -1
            p = t["xy"][i] + t["nrm"][i] * side * (1.6 if minor else 2.3)
            model = "rail-signal-ground" if minor else "rail-signal-led-3"
            if side > 0:   # left of the way: it faces trains running along it (-Z back towards them)
                yaw += math.pi
        if not net.lane_ok([p], base, base + 5.0, reach=1.0)[0] or not free(model, p[0], p[1], 3.0):
            continue
        item(model, p[0], p[1], base, yaw)
        count(model + " (osm)")
    # --- fences: along the outer tracks at grade, off the roads and platforms
    platforms(rail, tracks, net, out, count)
    plat_buf = unary_union([Polygon(p["ring"]).buffer(4.0) for p in out["platforms"]]) if out["platforms"] else None
    near_station = unary_union([Point(st["e"], st["n"]).buffer(250) for st in out["stations"]]) if out["stations"] else None
    for k, t in enumerate(tracks):
        left, right = nb[k]
        at_grade = np.array([x in ("surface", "embankment", "cutting") for x in t["kind"]])
        for sgn, other in ((1, left), (-1, right)):
            want = at_grade & np.isnan(other)
            if t["tags"].get("service") in ("yard", "siding"):
                want[:] = False
            p = t["xy"] + t["nrm"] * sgn * FENCE_M
            gh = dtm(p)
            ok = want & np.isfinite(gh)
            ok &= net.lane_ok(p, gh, gh + 2.4, reach=0.3)
            if road_prep is not None:
                ok &= ~np.array([road_prep.contains(Point(q)) for q in p])
            if plat_buf is not None:
                ok &= ~shapely.contains_xy(plat_buf, p[:, 0], p[:, 1])
            for a, b in runs(ok, 5, 0):
                kind = "palisade" if near_station is not None and near_station.contains(Point(p[(a + b) // 2])) else "mesh"
                out["fences"].append({"id": f"w{t['way']}:f{'l' if sgn > 0 else 'r'}{a}", "kind": kind,
                                      "line": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(p[a:b], gh[a:b])]})
                count(f"fence m {kind}", (t["s"][b - 1] - t["s"][a]))
        # --- cutting retaining walls
        for sgn, side_i, other in ((1, 0, left), (-1, 1, right)):
            near_rise = t["side"][:, side_i, 0] - (t["h"] - HEAD_M - FORMATION_M)
            m = (np.array([x == "cutting" for x in t["kind"]]) & np.isnan(other) & (np.nan_to_num(near_rise, nan=0) > WALL_RISE_M))
            for a, b in runs(m, int(10 / STEP_M), 1):
                foot = t["xy"][a:b] + t["nrm"][a:b] * sgn * (FENCE_M - 0.4)
                fh = t["h"][a:b] - HEAD_M - FORMATION_M
                top = np.nanmax(np.stack([dtm(t["xy"][a:b] + t["nrm"][a:b] * sgn * d) for d in (5.0, 6.5, 8.0)]), axis=0)
                top = np.where(np.isfinite(top), top, fh + WALL_RISE_M)
                okw = net.lane_ok(foot, fh, top, reach=0.5)
                for c0, c1 in runs(okw, 5, 0):
                    out["walls"].append({"id": f"w{t['way']}:w{'l' if sgn > 0 else 'r'}{a + c0}", "side": "left" if sgn > 0 else "right",
                                         "line": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(foot[c0:c1], fh[c0:c1])],
                                         "top": [_r(v) for v in top[c0:c1]], "kind": "brick"})
                    count("walls")
    footbridges(rail, tracks, net, dtm, dsm, item, count, free)
    out["crossings"] = crossings(tracks, net, spans)
    out["counts"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sorted(counts.items())}
    return out, tracks


def platforms(rail, tracks, net, out, count):
    """Platforms, stations and the platform furniture (module docstring)."""
    if not tracks:
        return
    lines = [LineString(t["xy"]) for t in tracks]
    tree = STRtree(lines)
    polys = []
    for el in rail["elements"]:
        t = el.get("tags", {})
        if not (t.get("railway") == "platform" or t.get("public_transport") == "platform"):
            continue
        if t.get("railway") != "platform" and t.get("train") != "yes" and t.get("subway") != "yes" and t.get("light_rail") != "yes":
            continue
        if _layer(t) < 0 or str(t.get("level", "0")).startswith("-") or t.get("indoor") == "yes" or t.get("tunnel", "no") != "no":
            continue
        if el["type"] == "way":
            xy = osmmod._bng(el["geometry"])
            if len(xy) >= 4 and xy[0] == xy[-1]:
                g = Polygon(xy)
            elif len(xy) >= 2:
                g = LineString(xy).buffer(1.5, cap_style="flat")
            else:
                continue
        else:
            got = [g for tg, g, _ in osmmod.polygons({"elements": [el]})]
            if not got:
                continue
            g = got[0]
        g = g.buffer(0)
        if g.is_empty or g.area < 20:
            continue
        polys.append((el["id"], g))
    for pid, g in polys:
        li = tree.query(g, predicate="dwithin", distance=PLATFORM_NEAR_M)
        if not len(li):
            continue
        c = g.centroid
        best = None
        for l in li:
            t = tracks[int(l)]
            i = int(np.argmin(np.hypot(*(t["xy"] - (c.x, c.y)).T)))
            d = lines[int(l)].distance(g)
            if best is None or d < best[0]:
                best = (d, t, i)
        d, t, i = best
        top = float(t["h"][i]) + PLATFORM_M
        # clear of the ridden roads' corridors (ponytail: even a platform over a road is cut back; none in london_p1 needs it)
        keep = g
        for k in net.ltree.query(g, predicate="dwithin", distance=LANE_M + 1.0):
            keep = keep.difference(net.lines[int(k)].buffer(LANE_M + LANE_MARGIN_M + 0.5))
        for part in getattr(keep, "geoms", [keep]):
            if part.geom_type != "Polygon" or part.area < 20:
                continue
            part = part.simplify(0.2)
            ring = list(part.exterior.coords)[:-1]
            # the edges facing a track: ring segments within 0.8-3 m of a drawn track centreline
            edges, cur = [], []
            for a, b in zip(ring, ring[1:] + ring[:1]):
                mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                near_track = any(0.8 < lines[int(l)].distance(mid) < 3.0 for l in tree.query(mid, predicate="dwithin", distance=3.0))
                if near_track and math.hypot(b[0] - a[0], b[1] - a[1]) > 0.3:
                    if not cur:
                        cur = [a]
                    cur.append(b)
                else:
                    if len(cur) >= 2:
                        edges.append(cur)
                    cur = []
            if len(cur) >= 2:
                edges.append(cur)
            out["platforms"].append({"id": f"osm-{pid}" + (f":{len(out['platforms'])}" if keep is not g else ""),
                                     "ring": [[_r(x), _r(y)] for x, y in ring], "h": _r(top),
                                     "edges": [[[_r(x), _r(y)] for x, y in e] for e in edges]})
            count("platforms")
            furnish(part, top, lines, tree, net, out, count)
    # stations
    blds = []
    for el in rail["elements"]:
        if el.get("tags", {}).get("building") == "train_station" and el["type"] == "way":
            blds.append((el["id"], Polygon(osmmod._bng(el["geometry"])) if len(el["geometry"]) >= 4 else None))
    for el in rail["elements"]:
        if el["type"] == "node" and el["tags"].get("railway") in ("station", "halt"):
            e, n = osmmod._bng([{"lat": el["lat"], "lon": el["lon"]}])[0]
            if not len(tree.query(Point(e, n), predicate="dwithin", distance=STATION_NEAR_M)):
                continue
            b = [f"osm-{i}" for i, g in blds if g is not None and g.distance(Point(e, n)) < STATION_NEAR_M]
            out["stations"].append({"id": f"osm-{el['id']}", "e": _r(e), "n": _r(n), "buildings": b})
            count("stations")


def furnish(poly, top, lines, tree, net, out, count):
    """A platform's furniture: canopies along its middle, lamps, benches, a shelter, blank signs and a help point (module docstring)."""
    rect = poly.minimum_rotated_rectangle
    c = list(rect.exterior.coords)[:4]
    a, b, d = np.array(c[0]), np.array(c[1]), np.array(c[3])
    u, v = b - a, d - a
    if np.hypot(*u) < np.hypot(*v):
        u, v = v, u
    length, width = np.hypot(*u), np.hypot(*v)
    if length < 20 or width < 2.5:
        return
    ud = u / length
    yaw = math.atan2(ud[0], ud[1])
    mid = np.array(rect.centroid.coords[0])

    left = np.array([-ud[1], ud[0]])

    def put(model, along, across=0.0, **kw):
        p = mid + ud * along + left * across
        if not poly.contains(Point(p)) or not net.lane_ok([p], top, top + 3.5, reach=1.5)[0]:
            return
        # one-sided pieces face (-X: the left of yaw) the nearest track centreline. Not the nearer "edge": on a narrow platform the
        # far side can be one too (a side shared with a second OSM platform polygon, or within 3 m of a track beyond it)
        t = lines[int(tree.query_nearest(Point(p))[0])]
        q = np.array(t.interpolate(t.project(Point(p))).coords[0])
        y = yaw + (math.pi if (q - p) @ left < 0 else 0.0)
        out["items"].append({"model": model, "e": _r(p[0]), "n": _r(p[1]), "h": _r(top), "yaw": round(y, 4), **kw})
        count(model)

    seed = int(abs(mid[0] * 13 + mid[1] * 7)) % 3
    canopy = "rail-platform-canopy-bay" if seed else "rail-platform-canopy-modern"
    if width >= 4.0:
        half = min(length * 0.3, 60.0)
        for along in np.arange(-half, half + 0.01, 6.0):
            put(canopy, along, w=_r(min(width - 1.0, 8.0)))
    else:
        put("rail-platform-shelter", 0.0)
    for along in np.arange(-length / 2 + 6, length / 2 - 5, 15.0):
        put("rail-platform-lamp", along, (width / 2 - 0.9) if width > 4 else 0.0)
    for along in np.arange(-length / 2 + 15, length / 2 - 10, 30.0):
        put("rail-platform-bench", along + 3, 0.0)
    for along in np.arange(-length / 2 + 20, length / 2 - 10, 40.0):
        put("rail-platform-sign-blank", along + 7, 0.0)
    put("rail-help-point", -length / 2 + 12, 0.0)


def footbridges(rail, tracks, net, dtm, dsm, item, count, free):
    """Footbridges over the tracks: a lattice span every 12 m across them at the DSM's deck (at least 4.8 m over the rails), stairs at
    both ends of the bridge way."""
    if not tracks:
        return
    lines = [LineString(t["xy"]) for t in tracks]
    tree = STRtree(lines)
    for el in rail["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or t.get("highway") not in ("footway", "path", "steps", "cycleway") or t.get("bridge", "no") == "no":
            continue
        xy = np.array(osmmod._bng(el["geometry"]))
        line = LineString(xy)
        hits = tree.query(line, predicate="crosses")
        if not len(hits) or line.length > 120:
            continue
        def head_at(l):
            t, x = tracks[int(l)], line.intersection(lines[int(l)]).centroid
            return float(t["h"][int(np.argmin(np.hypot(*(t["xy"] - (x.x, x.y)).T)))])
        rail_h = max(head_at(l) for l in hits)
        mid_d = np.linspace(0, line.length, max(3, int(line.length / 2)))
        pts = np.array([line.interpolate(d).coords[0] for d in mid_d])
        deck = float(np.nanmedian(dsm(pts)))
        deck = max(deck if np.isfinite(deck) else 0.0, rail_h + 4.8)
        ok = net.lane_ok(pts, np.nanmin(dtm(pts)), deck + 1.5, reach=1.5)
        if not ok.all():
            continue
        d = xy[-1] - xy[0]
        yaw = math.atan2(d[0], d[1])
        n = max(1, int(math.ceil(line.length / 12.0)))
        span_yaw = yaw - math.pi / 2   # the kit's span runs along its X
        for k in range(n):
            p = line.interpolate((k + 0.5) * line.length / n).coords[0]
            if free("rail-footbridge-span", p[0], p[1], 5.0):
                item("rail-footbridge-span", p[0], p[1], deck - FOOT_WALK_M, span_yaw)
                count("rail-footbridge-span")
        for end, sgn in ((xy[0], -1), (xy[-1], 1)):
            gh = float(dtm(np.array([end]))[0])
            if np.isfinite(gh) and deck - gh > 2.0:
                inward = yaw + (0 if sgn < 0 else math.pi)   # from this end towards the span
                st = inward - math.pi / 2                    # the stair's +X (its open landing side) towards the span
                o = np.array(end) - np.array([math.sin(st), math.cos(st)]) * STAIR_LANDING_M
                item("rail-footbridge-stair", o[0], o[1], gh, st, top=deck, ground=gh)
                count("rail-footbridge-stair")


# ---------------------------------------------------------------- the track bed in the chunks' terrain

BED_M, BLEND_M = 2.4, 4.5


def bed(wd, tracks, net):
    """Sets each chunk's terrain under the at-grade tracks to their formation (BED_M either side, blended back to the ground by
    BLEND_M), never on a ridden road's ribbon (its half width plus 2 m). The terrain as build_area wrote it is kept beside it
    (terrain.r32.prerail) and always read back first, so a rerun beds the same."""
    by = {}
    for t in tracks:
        at = np.array([k in ("surface", "embankment", "cutting") for k in t["kind"]])
        for a, b in runs(at, 2, 0):
            p = np.column_stack([t["xy"][a:b], t["h"][a:b] - HEAD_M - FORMATION_M])
            for cid in {(int(x // 500), int(y // 500)) for x, y in p[:, :2]} | {(int((x + dx) // 500), int((y + dy) // 500))
                                                                                    for x, y in p[::10, :2] for dx in (-6, 6) for dy in (-6, 6)}:
                by.setdefault(cid, []).append(p)
    changed, beds = 0, {}
    road_lines = [(LineString([(q["e"], q["n"]) for q in e["points"]]), e["widthM"] / 2 + 2.0) for e in net.edges]
    for (cx, cz), parts in by.items():
        f = Path(wd) / "chunks" / f"{cx}_{cz}" / "terrain.r32"
        if not f.exists():
            continue
        keep = f.with_name("terrain.r32.prerail")
        if not keep.exists():
            keep.write_bytes(f.read_bytes())
        grid = np.frombuffer(keep.read_bytes(), "<f4").reshape(251, 251).astype(float)
        ee, nn = np.meshgrid(cx * 500 + np.arange(251) * 2.0, cz * 500 + np.arange(251) * 2.0)
        best = np.full(grid.shape, np.inf)
        val = np.zeros(grid.shape)
        for p in parts:
            for a, b in zip(p[:-1], p[1:]):
                lo_e, hi_e = min(a[0], b[0]) - BLEND_M, max(a[0], b[0]) + BLEND_M
                lo_n, hi_n = min(a[1], b[1]) - BLEND_M, max(a[1], b[1]) + BLEND_M
                c0, c1 = max(0, int((lo_e - cx * 500) // 2)), min(250, int((hi_e - cx * 500) // 2) + 1)
                r0, r1 = max(0, int((lo_n - cz * 500) // 2)), min(250, int((hi_n - cz * 500) // 2) + 1)
                if c0 > c1 or r0 > r1:
                    continue
                win = (slice(r0, r1 + 1), slice(c0, c1 + 1))
                d = b[:2] - a[:2]
                tt = np.clip(((ee[win] - a[0]) * d[0] + (nn[win] - a[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
                dist = np.hypot(ee[win] - (a[0] + tt * d[0]), nn[win] - (a[1] + tt * d[1]))
                hit = (dist < best[win]) & (dist <= BLEND_M)
                val[win] = np.where(hit, a[2] + tt * (b[2] - a[2]), val[win])
                best[win] = np.where(hit, dist, best[win])
        w = np.clip((BLEND_M - best) / (BLEND_M - BED_M), 0, 1)
        w = w * w * (3 - 2 * w)
        cells = shapely.points(ee.ravel(), nn.ravel()).reshape(grid.shape)
        sel = w > 0
        if sel.any():
            box = shapely.box(cx * 500 - 10, cz * 500 - 10, cx * 500 + 510, cz * 500 + 510)
            for ln, reach in road_lines:
                if ln.distance(box) < reach:
                    sel &= ~shapely.dwithin(cells, ln, reach)
        new = np.where(sel, grid + w * (val - grid), grid)
        changed += int(sel.sum())
        f.write_bytes(new.astype("<f4").tobytes())
        beds[(cx, cz)] = new
    far_under(wd, beds)
    return changed


def far_under(wd, beds):
    """Keeps the far ground (index.json's far grid) a metre under every bedded chunk node, as build_area leaves it: each node's four
    surrounding far corners no higher than its new ground less 1 m (a cutting bedded lower than the LiDAR's ground). The far grid as
    build_area wrote it is kept beside it (.prerail) and read back first."""
    idx = Path(wd) / "chunks" / "index.json"
    if not idx.exists() or "far" not in (index := json.loads(idx.read_text(encoding="utf-8"))):
        return
    far = index["far"]
    f = Path(wd) / "chunks" / far["file"]
    keep = f.with_name(f.name + ".prerail")
    if not keep.exists():
        keep.write_bytes(f.read_bytes())
    h = np.frombuffer(keep.read_bytes(), "<f4").reshape(far["rows"], far["cols"]).astype(float)
    rr, cc = np.mgrid[0:251, 0:251]
    for (cx, cz), g in beds.items():
        fc, fr = (cx * 500 + 2 * cc - far["e0"]) / far["cell_m"], (cz * 500 + 2 * rr - far["n0"]) / far["cell_m"]
        for r in (np.floor(fr), np.ceil(fr)):
            for c in (np.floor(fc), np.ceil(fc)):
                np.minimum.at(h, (r.astype(int).ravel(), c.astype(int).ravel()), (g - 1.0).ravel())
    f.write_bytes(h.astype("<f4").tobytes())


# ---------------------------------------------------------------- survey

def write_survey(path, layer, tracks):
    from .geo import bng_to_wgs84
    c = layer["counts"]
    km = {k[3:]: v for k, v in c.items() if k.startswith("km ")}
    lines = ["# Railways survey, release 1.4", "",
             "Every open-air railway way in london_p1's chunks (OSM rail, light_rail, subway, narrow_gauge; tunnels, covered and deep ways",
             "left out), drawn from `game/world_data/london_p1/railways.json` (`tools/worldbuild/worldbuild/railways.py`). Track km count each",
             "track once (OSM maps most London lines a way per track). Heights from the EA 1 m LiDAR: the DTM along at-grade track, the DSM's",
             "deck on structures, road_structures.json's span top where a ridden road's bridge carries the railway. Google views were used",
             "look-only; nothing was traced or stored.", "",
             "## Track km by kind", "", "| kind | km |", "| --- | --- |"]
    groups = {"surface": ["surface"], "viaduct": ["viaduct-brick", "viaduct-concrete"], "cutting": ["cutting"],
              "embankment": ["embankment"], "bridge (girder)": ["girder"]}
    for g, ks in groups.items():
        lines.append(f"| {g} | {sum(km.get(k, 0) for k in ks):.1f} |")
    lines.append(f"| **total** | {sum(km.values()):.1f} |")
    lines += ["", "| of which | km |", "| --- | --- |"] + [f"| {k} | {v:.1f} |" for k, v in sorted(km.items())]
    lines += ["", "## Written (railways.json)", "", "| layer | count |", "| --- | --- |"]
    for k in ("lines", "platforms", "stations", "items", "decks", "piers", "walls", "fences"):
        lines.append(f"| {k} | {len(layer[k])} |")
    lines += ["", "| item or length | count |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in c.items() if not k.startswith("km ")]
    lines += ["", "## Where rail crosses a ridden road", "",
              "over: the railway on a bridge over the road, clearance its soffit (the span's, else the rail head less the ballast,",
              f"formation and a {RAIL_DEPTH_M} m deck) over the road. under: the road over the railway, clearance the road over the rail head.",
              "level: a level crossing. Lane rule: an over-bridge needs its soffit over 2.3 m.", "",
              "| kind | road | edge | location | clearance m | rail head | road | span | OSM way | tracks | note |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in sorted(layer["crossings"], key=lambda x: (x["kind"], x["clearance"])):
        lat, lon = bng_to_wgs84(x["e"], x["n"])
        note = ""
        if x["kind"] == "over" and x["clearance"] < HEADROOM_M:
            note = "LOW: under the lane rule's 2.3 m (as surveyed; not faked)"
        lines.append(f"| {x['kind']} | {x['road']} | {x['edge']} | {lat:.5f},{lon:.5f} | {x['clearance']} | {x['rail_h']} | {x['road_h']} | "
                     f"{x['span'] or ''} | [{x['osm']}](https://www.openstreetmap.org/way/{x['osm']}) | {x['tracks']} | {note} |")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(area, out_dir, raw=None, survey_md=None, bed_terrain=True):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    layer, tracks = build_layer(area, out_dir, raw)
    p = out_dir / "railways.json"
    p.write_text(json.dumps(layer, separators=(",", ":")), encoding="utf-8")
    bedded = bed(out_dir, tracks, Net(json.loads((out_dir / "graph.json").read_text(encoding="utf-8")))) if bed_terrain else 0
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(layer['lines'])} lines, {len(layer['items'])} items, {bedded} terrain cells bedded")
    if survey_md:
        write_survey(survey_md, layer, tracks)
        print(f"wrote {survey_md}")
    return layer


def main():
    ap = argparse.ArgumentParser(description="Write railways.json beside an area's graph.json (needs the cached OSM and LiDAR)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM and LiDAR cache folder (default tools/worldbuild/data/raw)")
    ap.add_argument("--survey", help="also write the survey (markdown) here")
    ap.add_argument("--no-bed", action="store_true", help="leave the chunks' terrain as it is")
    a = ap.parse_args()
    run(a.area, a.out, a.raw, a.survey, not a.no_bed)


if __name__ == "__main__":
    main()
