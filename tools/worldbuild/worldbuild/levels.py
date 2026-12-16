"""python -m worldbuild.levels london_p1 --out ../../game/world_data/london_p1  (run from tools/worldbuild)

levels.json beside graph.json (W4, index contract 3): London's raised decks, stairs and sunken squares, read by
OpenBike.Core.World.LevelsData and built by the game's LevelsDressing. Scenery only: graph.json and routes.json never change. BNG
metres, heights m OD (2 dp):
  decks[]   {id: "osm-<way>", line: [[e, n], ...] every STEP_M, top: [h per point], width, parapet: glass|steel|stone}
            A walkway (DECK_WAYS) with bridge != no, layer >= 1 or level >= 1 (its lowest storey), or a closed man_made=bridge
            area (its minimum rectangle's long axis), not indoors or in a tunnel. A way within OWN_DECK_M of a network centreline
            along over half its length is the network's own deck (landcover.decks) and is skipped, and so is one within the
            nearest centreline's half width plus BRIDGE_SIDE_M along over half its length with the upper tenth of its top less
            that road's height there within OWN_LEVEL_M: a sidewalk mapped beside a ridden bridge, left to the bridge (the
            audit's reach for the game's bridge is the same; only the heritage bridges' models draw sidewalks). A sample is
            lifted where DSM - DTM is in LIFT_M, and not inside a building (whose DSM is its roof); the deck is kept only if
            LIFTED_FRAC of its samples are, not counting unlifted runs at both ends whose DSM stays within JUMP_M of the lifted
            sample it meets, given 3 or more lifted (a bridge landing level on its banks over a cutting; a canopy's edge falls
            further). top: the lifted DSM median-filtered over MEDIAN_N samples, then opened (a running min, then max) over
            OPEN_N, which cuts any rise shorter than that back to the deck either side (a canopy or roof over the deck stands
            above it; a ramp or an arch keeps its shape); within OPEN_N of either end, the samples past a step up of over
            JUMP_M toward that end take the deck's level inside the step (a canopy or building the deck runs into: the opening
            keeps a rise at an end); linearly interpolated across the rest. A bridge=yes footway beside a ridden centreline on a
            bridge (Roads.bridge_profile: bearing within PARALLEL_DEG, within PARALLEL_M) takes that road's height at its nearest
            points instead (R30: a sidewalk whose line strays off the deck's edge sees the river in the DSM). Where a sample lies
            within LANE_M of a ridden centreline, or the slab reaches the nearest road's carriageway (closer than half its width
            plus half the deck's), top - DECK_DEPTH_M - the road's height (graph.json's own, else the DTM at the centreline) must
            be CLEARANCE_M or more, else the deck is dropped and logged. A candidate shorter than SHORT_M is skipped (counted in a log
            line).
            parapet: glass where material=glass; stone where historic or heritage is tagged; glass in GLASS_BOX (Canary Wharf and
            the City); steel otherwise.
            Road decks (1.4): a flyover nobody rides (the M4 over Chiswick Roundabout, the Hammersmith Flyover): a ROAD_DECK_WAYS way
            with bridge != no, by the same lift, own-deck, beside and clearance rules (its slab ROAD_DECK_DEPTH_M deep), not over
            water (a river bridge is left to the bridge models). Its entry adds kind: "road" and lanes (OSM's lanes, else 2), its width
            lanes * ROAD_LANE_M plus ROAD_EDGE_M a side unless OSM tags one, parapet "concrete". The game draws it as a motorway deck
            on concrete piers and leaves out the chunks' ground ribbon of the same way.
  stairs[]  {id, line: [[e, n, h], ...], width}: highway=steps (not a kept deck, not mostly inside a building), h the DTM at each
            end or the top of a kept deck within STAIR_MEET_M of it, linear between them, the line running uphill. A way with both
            ends on the DTM whose DTM dips DIP_M or more below both, open to the sky there (DSM - DTM under LIFT_M's floor), is a
            subway's steps going down and up again: two flights, ids osm-<way>.1 and .2, each rising from the low point. A
            flight within LANE_M plus its half width of a ridden centreline is dropped and logged (the lane rule), and so is one
            rising under STAIR_RISE_M end to end (the DTM sees no flight: under a cover, or a step or two), and one rising more
            than its run (steeper than 45 degrees: a stair tower mapped as one line), each counted in one log line.
  sunken[]  {id, ring: [[e, n], ...], floor, street, edge: wall|balustrade}: a closed highway=pedestrian, place=square or walkway
            area=yes (not indoors, in a tunnel or covered, not a building, not on layer >= 1) with layer <= -1, or with the low
            quarter (25th percentile) of the DTM 3-6 m outside the outline SUNKEN_M or more over floor (on a slope the ring's
            median stands over the floor, its low quarter does not); either way with its low tenth OPEN_M or more over it (a side
            open to ground as low as the floor is a slope or a quay, not a pit), no run of its ring over OPEN_RUN_M long whose
            outside ground (the median DTM 1, 2 and 3 m out) stands under OPEN_M over the floor (a ramp's open foot, a square
            level with the street along one side; each such drop logged), and depth (street - floor) in DEPTH_M: a layer -1 area the
            DTM sees under a metre's drop in lies under a cover or is a tagging habit (South Molton Street; a balustrade would
            ring flat paving), and a deeper pit is a shaft or a building site in the LiDAR (the Tideway shaft at Falconbrook), not
            a square. floor: the 10th percentile of the DTM inside (1 m grid); street: the plain median of the DTM 3-6 m outside
            the outline. edge: wall when deeper than WALL_M. One dropped within ROAD_GAP_M of a ridden centreline is logged (the
            lane rule: its walls and balustrade stay clear of the road). Of overlapping areas (a square and its pedestrian area)
            the larger is kept. sunken_pads() turns the same entries into terrain pads (pads.area_pads).
Anything within EXCLUDE_M of an exclude region (Canary Wharf's Blender heroes, tools/assets/wharf_levels.json, whose solid cover
bands reach 2.9 m either side of each outline) is skipped, the sunken pads too. run() keeps the ways
with a point in the area's chunks (LiDAR is only cached round the network). (c) OpenStreetMap contributors, ODbL; Environment Agency
LiDAR, OGL v3."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import shapely
from numpy.lib.stride_tricks import sliding_window_view
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

from . import osm as osmmod

ROOT = Path(__file__).resolve().parents[1]
WHARF = ROOT.parent / "assets" / "wharf_levels.json"
ATTRIBUTION = ["Decks, stairs and sunken areas (c) OpenStreetMap contributors, ODbL",
               "Deck and floor heights: Environment Agency LiDAR DSM/DTM, OGL v3"]
DECK_WAYS = {"footway", "path", "pedestrian", "cycleway", "steps"}
STEP_M = 2.0
OWN_DECK_M = 2.0
LIFT_M = (2.5, 15.0)
LIFTED_FRAC = 0.6
MEDIAN_N = 5
OPEN_N = 9            # 18 m: a canopy or roof over the deck shorter than this is not its top
JUMP_M = 1.0          # and nor is one standing this far over the deck at its end
DECK_DEPTH_M = 0.6
CLEARANCE_M = 3.0
SHORT_M = 2.0         # a deck shorter than this is a mapping stub, not a walkway
LANE_M = 1.9          # the lane rule's reach from a ridden centreline
STAIR_MEET_M = 3.0
SUNKEN_M = 1.5
OPEN_M = 0.5
OPEN_RUN_M = 10.0     # an edge open to the floor's level along this much of the ring is no retaining wall
EDGE_OUT_M = (1.0, 2.0, 3.0)   # where that edge's outside ground is read
STAIR_RISE_M = 0.3
PARALLEL_DEG, PARALLEL_M = 15.0, 20.0   # R30: a bridge footway this parallel to and near a ridden bridge takes its heights
WALL_M = 3.0
STREET_RING_M = (3.0, 6.0)
ROAD_GAP_M = 4.0      # LANE_M plus the coping and balustrade
DEPTH_M = (1.0, 10.0)
BRIDGE_SIDE_M, OWN_LEVEL_M = 8.0, 1.5   # a ridden bridge's reach past its carriageway's half width (audit_route shares it)
ROAD_W = 6.0          # a centreline's width where none is given (the game's default)
DIP_M = 2.5           # a flight dipping this far below both its ends (the audit's sunken drop) is two flights from its low point
EXCLUDE_M = 3.0       # the Wharf heroes' cover band (2.9 m outside the outline) and a margin
GLASS_BOX = (531000, 180000, 538500, 181500)
DECK_W, STAIR_W = 3.0, 2.0
ROAD_DECK_WAYS = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}
ROAD_DECK_DEPTH_M = 1.5   # the game's road slab with its edge beams (OpenBike.Core.World.Levels.RoadDeckDepthM)
ROAD_LANE_M, ROAD_EDGE_M = 3.65, 1.0
# 1.6.2 bridges: the heritage bridge models that draw their footways (their OSM bridge=yes footways are skipped), each with its half
# width off its middle (m across bridges.SPANS' axis at station 0, and per metre along it), over the stations
# road_structures.model_stations gives it. London Bridge's east footway is mapped as its own ways, 16-20.5 m off the axis.
MODEL_WALKS = {"london-bridge": (21.0, 0.0, 0.0),
               "waterloo-bridge": (13.5, -4.2, -.0215),   # the west footway and cycle track, the deck skewed
               "blackfriars-bridge": (17.5, 8.55, 0.0),
               "kew-bridge": (9.5, .65, 0.0)}


def _r(v):
    return round(float(v), 2)


def _layer(tags):
    try:
        return int(str(tags.get("layer", "0")).split(";")[0])
    except ValueError:
        return 0


def _level(tags):
    """The lowest storey in level (0;1 -> 0), or None."""
    try:
        return min(int(p) for p in str(tags["level"]).replace(",", ";").split(";"))
    except (KeyError, ValueError):
        return None


def _hidden(tags, *keys):
    return any(tags.get(k, "no") != "no" for k in ("tunnel", "indoor") + keys)


def _width(tags, default):
    try:
        return float(str(tags.get("width", "")).split()[0])
    except (ValueError, IndexError):
        return default


def _ways(osm):
    """(tags, [(e, n)], id, closed) of every way with a line."""
    for el in osm["elements"]:
        g = el.get("geometry") or []
        if el["type"] == "way" and len(g) >= 2:
            yield el.get("tags", {}), osmmod._bng(g), el["id"], len(g) >= 4 and g[0] == g[-1]


def _samples(line):
    d = np.append(np.arange(0.0, line.length, STEP_M), line.length)
    return d, shapely.get_coordinates(shapely.line_interpolate_point(line, d))


class _Roads:
    """The ridden centrelines: [(e, n[, h])] each; h is the network's own road height where given."""

    def __init__(self, net_lines, widths=None):
        self.lines, self.h, self.w = [], [], []
        for k, pts in enumerate(net_lines):
            if len(pts) >= 2:
                self.lines.append(LineString([p[:2] for p in pts]))
                self.h.append(np.array([p[2] for p in pts], float) if len(pts[0]) > 2 else None)
                self.w.append(float(widths[k]) if widths is not None and widths[k] else ROAD_W)
        self.tree = STRtree(self.lines) if self.lines else None
        self.reach = max(self.w, default=ROAD_W) / 2 + BRIDGE_SIDE_M

    def near(self, geom, reach):
        return [] if self.tree is None else [int(i) for i in self.tree.query(geom.buffer(reach))]

    def gap(self, geom, reach=ROAD_GAP_M):
        """The distance from geom to the nearest centreline within reach (inf beyond)."""
        return min((self.lines[i].distance(geom) for i in self.near(geom, reach)), default=np.inf)

    def at(self, pts, reach, sample_dtm):
        """(distance to the nearest centreline within reach, else inf; the road's height at its nearest point; its width)."""
        p = shapely.points(pts)
        dist, h, w = np.full(len(pts), np.inf), np.full(len(pts), np.nan), np.full(len(pts), np.nan)
        for i in self.near(shapely.multipoints(pts), reach):
            line, d = self.lines[i], shapely.distance(self.lines[i], p)
            take = d < dist
            if not take.any():
                continue
            dist[take], w[take] = d[take], self.w[i]
            h[take] = self._h(i, shapely.line_locate_point(line, p[take]), sample_dtm)
        return dist, h, w

    def _h(self, i, along, sample_dtm):
        """Road i's height at these distances along it: graph.json's own, else the DTM."""
        line = self.lines[i]
        if self.h[i] is None:
            return sample_dtm(shapely.get_coordinates(shapely.line_interpolate_point(line, along)))
        return np.interp(along, np.r_[0, np.cumsum(np.hypot(*np.diff(shapely.get_coordinates(line), axis=0).T))], self.h[i])

    def bridge_profile(self, line, pts, bridges, sample_dtm):
        """R30: the heights at pts' nearest points on the ridden centreline that line runs beside (bearing within PARALLEL_DEG, over
        half of pts within PARALLEL_M) where that centreline is on a bridge (over half those nearest points within its half width
        plus OWN_DECK_M of a bridge road way in bridges, an STRtree: a dual carriageway's ways lie either side of the graph's
        centreline); the nearest such centreline by median distance. None if there is none."""
        (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
        p, best = shapely.points(pts), None
        for i in self.near(line, PARALLEL_M):
            road = self.lines[i]
            d = shapely.distance(road, p)
            a, b = road.interpolate(road.project(Point(x0, y0))), road.interpolate(road.project(Point(x1, y1)))
            turn = abs(np.degrees(np.arctan2(y1 - y0, x1 - x0) - np.arctan2(b.y - a.y, b.x - a.x))) % 180
            if (d <= PARALLEL_M).mean() <= 0.5 or a.distance(b) < STEP_M or min(turn, 180 - turn) > PARALLEL_DEG:
                continue
            along = shapely.line_locate_point(road, p)
            foot = shapely.line_interpolate_point(road, along)
            on = bridges.query_nearest(foot, max_distance=self.w[i] / 2 + OWN_DECK_M)[0] if bridges is not None else []
            if len(np.unique(on)) <= len(pts) / 2:
                continue
            if best is None or np.median(d) < best[0]:
                best = (np.median(d), i, along)
        return None if best is None else np.asarray(self._h(best[1], best[2], sample_dtm), float)


def _inside(buildings, pts):
    """Which points lie inside a building (buildings: an STRtree of footprints, or None)."""
    out = np.zeros(len(pts), bool)
    if buildings is not None and len(pts):
        out[np.unique(buildings.query(shapely.points(pts), predicate="within")[0])] = True
    return out


def _median(h, n=MEDIAN_N):
    k = n // 2
    return np.array([np.median(h[max(0, i - k):i + k + 1]) for i in range(len(h))])


def _opening(h, n=OPEN_N):
    """A running min then max over n samples: every rise narrower than n is cut to the level either side of it."""
    for op in (np.min, np.max):
        h = op(sliding_window_view(np.pad(h, n // 2, mode="edge"), n), axis=1)
    return h


def _ends(h, n=OPEN_N):
    """Within n samples of each end, the samples past the innermost step up of over JUMP_M toward that end take the level inside it."""
    h = h.copy()
    for _ in range(2):   # the start, then the end (reversed)
        up = np.flatnonzero(np.diff(h[:n]) < -JUMP_M)
        if len(up):
            h[:up[-1] + 1] = h[up[-1] + 1]
        h = h[::-1]
    return h


def _span(dsm, idx, n):
    """The samples a deck's lifted fraction counts: all n, less the unlifted runs at both ends where the deck lands level on its
    banks: 3 or more lifted samples, and every DSM sample of both end runs within JUMP_M of the lifted sample it meets (a bridge
    over a cutting; a canopy's edge, even one tapering over a sample or two, falls further)."""
    if len(idx) < 3 or idx[0] == 0 or idx[-1] == n - 1:
        return n
    a, b = idx[0], idx[-1]
    level = np.all(np.abs(dsm[:a] - dsm[a]) < JUMP_M) and np.all(np.abs(dsm[b + 1:] - dsm[b]) < JUMP_M)   # NaN is never level
    return b - a + 1 if level else n


def parapet(tags, at):
    if tags.get("material") == "glass":
        return "glass"
    if "historic" in tags or "heritage" in tags:
        return "stone"
    return "glass" if box(*GLASS_BOX).contains(at) else "steel"


def _lanes(tags):
    try:
        return max(1, int(str(tags.get("lanes", "")).split(";")[0]))
    except ValueError:
        return 2


def _road_deck(tags):
    return tags.get("highway") in ROAD_DECK_WAYS and tags.get("bridge", "no") != "no"


def _deck_line(tags, pts, closed):
    """(centreline, width) of a deck candidate, or None."""
    if _hidden(tags):
        return None
    if _road_deck(tags):
        return LineString(pts), _width(tags, _lanes(tags) * ROAD_LANE_M + 2 * ROAD_EDGE_M)
    if tags.get("man_made") == "bridge":
        if not closed:
            return None
        c = list(Polygon(pts).minimum_rotated_rectangle.exterior.coords)
        a, b, cc = np.array(c[0]), np.array(c[1]), np.array(c[2])
        if np.hypot(*(b - a)) < np.hypot(*(cc - b)):
            a, b, cc = b, cc, np.array(c[3])
        off = (cc - b) / 2   # the long side a-b moved to the middle
        return LineString([a + off, b + off]), _r(np.hypot(*(cc - b)))
    if tags.get("highway") in DECK_WAYS and (tags.get("bridge", "no") != "no" or _layer(tags) >= 1 or (_level(tags) or 0) >= 1):
        return LineString(pts), _width(tags, DECK_W)
    return None


def _on_model(s):
    """Which samples lie on a MODEL_WALKS bridge model."""
    from .bridges import SPANS
    from .road_structures import model_stations
    s, out = np.asarray(s, float).reshape(-1, 2), np.zeros(len(s), bool)
    for k, (half, mid, skew) in MODEL_WALKS.items():
        e, n, bearing, knots = SPANS[k]
        b, (lo, hi) = math.radians(bearing), model_stations(k, knots)
        dx, dy = s[:, 0] - e, s[:, 1] - n
        along, side = dx * math.sin(b) + dy * math.cos(b), dx * math.cos(b) - dy * math.sin(b)
        out |= (np.abs(side - mid - skew * along) < half) & (along >= lo) & (along <= hi)
    return out


def _decks(ways, sample_dtm, sample_dsm, roads, excluded, buildings, water=None):
    out, lines, beside, short, wet, modelled = [], [], 0, 0, 0, 0
    bridge_roads = [LineString(pts) for tags, pts, _, _ in ways
                    if tags.get("bridge", "no") != "no" and tags.get("highway") and tags["highway"] not in DECK_WAYS]
    bridges = STRtree(bridge_roads) if bridge_roads else None
    order = sorted(ways, key=lambda w: w[0].get("man_made") == "bridge")   # a bridge area after the ways it carries
    for tags, pts, wid, closed in order:
        got = _deck_line(tags, pts, closed)
        if got is None or excluded(got[0]):
            continue
        line, width = got
        road_deck = _road_deck(tags)
        if line.length < SHORT_M:
            short += 1
            continue
        if road_deck and water is not None and len(water.query(line, predicate="intersects")):
            wet += 1
            continue
        if tags.get("man_made") == "bridge" and any(Polygon(pts).contains(l.interpolate(.5, normalized=True)) for l in lines):
            continue   # its footway is the deck already
        d, s = _samples(line)
        if not road_deck and _on_model(s).mean() > 0.5:
            modelled += 1   # 1.6.2 bridges: the model draws it
            continue
        own = roads.at(s, OWN_DECK_M, sample_dtm)[0]
        if (own <= OWN_DECK_M).mean() > 0.5:
            continue
        dsm = np.asarray(sample_dsm(s), float)
        lift = dsm - np.asarray(sample_dtm(s), float)
        idx = np.flatnonzero((lift >= LIFT_M[0]) & (lift <= LIFT_M[1]) & ~_inside(buildings, s))   # NaN is never lifted
        if len(idx) < LIFTED_FRAC * _span(dsm, idx, len(s)):
            continue
        top = np.interp(d, d[idx], _ends(_opening(_median(dsm[idx]))))
        dist, road, rw = roads.at(s, roads.reach + width / 2, sample_dtm)   # the side reach, and a wide slab's
        side = dist <= rw / 2 + BRIDGE_SIDE_M   # NaN width (no road): never
        # the upper tenth of top - road, sample by sample (an arched bridge's road rises and falls with its sidewalk): where a
        # sidewalk's line strays off the deck's edge the DSM sags, which pulls a median down
        if side.mean() > 0.5 and abs(np.nanpercentile(top[side] - road[side], 90)) <= OWN_LEVEL_M:
            continue
        # R30: a bridge's own footway beside its ridden road sits at that road, not on a DSM straying off the deck's edge
        prof = (roads.bridge_profile(line, s, bridges, sample_dtm)
                if tags.get("highway") == "footway" and tags.get("bridge", "no") != "no" else None)
        if prof is not None and np.isfinite(prof).all():
            top = prof
        near = (dist <= LANE_M) | (dist < rw / 2 + width / 2)   # in a lane, or the slab over the nearest road's carriageway
        if near.any():
            clear = float(np.nanmin(top[near] - (ROAD_DECK_DEPTH_M if road_deck else DECK_DEPTH_M) - road[near]))
            if not clear >= CLEARANCE_M:
                print(f"dropped deck osm-{wid}: clearance {clear:.1f} m")
                continue
        beside += top is prof
        lines.append(line)
        deck = {"id": f"osm-{wid}", "line": [[_r(e), _r(n)] for e, n in s], "top": [_r(v) for v in top], "width": _r(width),
                "parapet": "concrete" if road_deck else parapet(tags, line.centroid)}
        if road_deck:
            deck |= {"kind": "road", "lanes": _lanes(tags)}
        out.append(deck)
    print(f"{beside} bridge footways take their ridden road's heights (R30)")
    print(f"{sum(d.get('kind') == 'road' for d in out)} road decks (flyovers); skipped {wet} road bridges over water")
    print(f"skipped {short} deck candidates shorter than {SHORT_M} m and {modelled} on a bridge model that draws its footways")
    return out, lines


def _stairs(ways, sample_dtm, sample_dsm, decks, deck_lines, roads, excluded, buildings):
    kept = {x["id"] for x in decks}
    out, flat, steep, split = [], 0, 0, 0
    for tags, pts, wid, _ in ways:
        if tags.get("highway") != "steps" or f"osm-{wid}" in kept or _hidden(tags) or excluded(line := LineString(pts)):
            continue
        if _inside(buildings, _samples(line)[1]).mean() > 0.5:
            continue
        width = _width(tags, STAIR_W)
        if (gap := roads.gap(line, LANE_M + width / 2)) < LANE_M + width / 2:
            print(f"dropped stairs osm-{wid}: {gap:.1f} m from the road")
            continue
        ends = np.array([pts[0], pts[-1]], float)
        h = np.asarray(sample_dtm(ends), float)
        on_deck = False
        for k, end in enumerate(ends):
            best = STAIR_MEET_M
            for deck, dl in zip(decks, deck_lines):
                if (off := dl.distance(Point(end))) <= best:
                    best, on_deck = off, True
                    h[k] = np.interp(dl.project(Point(end)), _samples(dl)[0], deck["top"])
        if np.isnan(h).any():
            continue
        flights = [(pts, h, f"osm-{wid}")]
        d, s = _samples(line)
        inner = np.asarray(sample_dtm(s), float)[1:-1]
        k = int(np.nanargmin(inner)) + 1 if np.isfinite(inner).any() else 0
        # down and up again between two ends on the ground, open to the sky at the bottom (not the ground under a deck it crosses)
        if k and not on_deck and inner[k - 1] <= min(h) - DIP_M and sample_dsm(s[k:k + 1])[0] - inner[k - 1] < LIFT_M[0]:
            low = inner[k - 1]
            flights = [(list(map(tuple, shapely.get_coordinates(substring(line, *cut)))), np.array(fh), f"osm-{wid}.{j}")
                       for j, (cut, fh) in enumerate((((0, d[k]), (h[0], low)), ((d[k], line.length), (low, h[1]))), 1)]
            split += 1
        for fp, fh, fid in flights:
            if abs(fh[1] - fh[0]) < STAIR_RISE_M:
                flat += 1
                continue
            if LineString(fp).length < abs(fh[1] - fh[0]):
                steep += 1
                continue
            if fh[0] > fh[1]:
                fp, fh = fp[::-1], fh[::-1]
            along = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(fp), axis=0).T))]
            z = np.interp(along, [0, along[-1]], fh)
            out.append({"id": fid, "line": [[_r(e), _r(n), _r(v)] for (e, n), v in zip(fp, z)], "width": _r(width)})
    print(f"split {split} stairs dipping {DIP_M} m or more below both ends at their low point")
    print(f"dropped {flat} stairs rising under {STAIR_RISE_M} m")
    print(f"dropped {steep} stairs rising more than their run")
    return out


def _grid(poly, step=1.0):
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
    xs, ys = xs.ravel(), ys.ravel()
    m = shapely.contains_xy(poly, xs, ys)
    return np.column_stack([xs[m], ys[m]])


def _sunken_candidate(tags, closed):
    return closed and not _hidden(tags, "covered") and "building" not in tags and _layer(tags) < 1 and (
        tags.get("highway") == "pedestrian" or tags.get("place") == "square"
        or tags.get("area") == "yes" and tags.get("highway") in DECK_WAYS - {"steps"})


def _open_run(poly, floor, sample_dtm, step=1.0):
    """The longest run (m) of poly's ring where the outside ground (the median DTM 1, 2 and 3 m out) stands under OPEN_M over
    floor: a side open to the floor's level (a ramp's foot, a square level with the street on one side)."""
    ring = poly.exterior
    d = np.arange(0.0, ring.length, step)
    at = shapely.line_interpolate_point(ring, d)
    outs = [shapely.get_coordinates(shapely.line_interpolate_point(poly.buffer(k).exterior,
                                                                    shapely.line_locate_point(poly.buffer(k).exterior, at)))
            for k in EDGE_OUT_M]
    g = np.nanmedian(np.column_stack([np.asarray(sample_dtm(o), float) for o in outs]), axis=1)
    open_ = np.r_[g - floor < OPEN_M, g - floor < OPEN_M]   # NaN is never open; twice round for a run across the ring's start
    best = run = 0
    for o in open_:
        run = run + 1 if o else 0
        best = max(best, run)
    return min(best, len(d)) * step


def sunken(osm, sample_dtm, exclude, net_lines):
    """The sunken[] entries (module docstring): one rule for levels.json and the terrain pads."""
    excluded = _excluder(exclude)
    roads = _Roads(net_lines)
    cands = []
    for tags, pts, wid, closed in _ways(osm):
        if _sunken_candidate(tags, closed):
            poly = shapely.make_valid(Polygon(pts))
            if poly.geom_type == "Polygon" and poly.area > 0 and not excluded(poly):
                cands.append((tags, poly, wid))
    out, taken = [], []
    for tags, poly, wid in sorted(cands, key=lambda c: -c[1].area):
        if any(poly.intersection(t).area > 0.5 * poly.area for t in taken):
            continue
        inside = _grid(poly)
        if not len(inside):
            continue
        ring = _grid(poly.buffer(STREET_RING_M[1]).difference(poly.buffer(STREET_RING_M[0])))
        lo, hi = np.asarray(sample_dtm(inside), float), np.asarray(sample_dtm(ring), float)
        if np.isnan(lo).all() or np.isnan(hi).all():
            continue
        floor, street = float(np.nanpercentile(lo, 10)), float(np.nanmedian(hi))
        low = np.nanpercentile(hi, [10, 25]) - floor
        if not ((_layer(tags) <= -1 or low[1] >= SUNKEN_M) and low[0] >= OPEN_M) or not DEPTH_M[0] <= street - floor <= DEPTH_M[1]:
            continue
        if (run := _open_run(poly, floor, sample_dtm)) > OPEN_RUN_M:
            print(f"dropped sunken osm-{wid}: {run:.0f} m of its edge open at its floor's level")
            continue
        if (gap := roads.gap(poly)) < ROAD_GAP_M:
            print(f"dropped sunken osm-{wid}: {gap:.1f} m from the road")
            continue
        taken.append(poly)
        out.append({"id": f"osm-{wid}", "ring": [[_r(e), _r(n)] for e, n in poly.exterior.coords[:-1]], "floor": _r(floor),
                    "street": _r(street), "edge": "wall" if street - floor > WALL_M else "balustrade"})
    return out


def sunken_pads(osm, sample_dtm, exclude, net_lines):
    """[(ring polygon, level(e, n) -> floor, blend 0)] for elevation.level_array: the terrain dropped to each sunken floor, a hard
    edge (the retaining wall hides the grid's step), as pads.wharf_pads does for the Wharf."""
    return [(Polygon(s["ring"]), (lambda f: lambda e, n: np.full(len(e), f))(s["floor"]), 0.0)
            for s in sunken(osm, sample_dtm, exclude, net_lines)]


def _excluder(exclude):
    ex = unary_union(list(exclude)).buffer(EXCLUDE_M) if exclude else None
    return lambda g: ex is not None and g.intersects(ex)


def build(osm, sample_dtm, sample_dsm, net_lines, exclude, buildings=(), widths=None, water=()):
    """levels.json's dict. sample_dtm/sample_dsm(points) -> heights; net_lines: the ridden centrelines [(e, n[, h])]; exclude:
    polygons to leave alone; buildings: footprints (a sample inside one is not lifted, a stair mostly inside one is indoors);
    widths: each centreline's width (None: ROAD_W), for the bridge-side reach; water: polygons no road deck crosses."""
    ways = list(_ways(osm))
    excluded = _excluder(exclude)
    bt = STRtree(list(buildings)) if len(buildings) else None
    roads = _Roads(net_lines, widths)
    decks, deck_lines = _decks(ways, sample_dtm, sample_dsm, roads, excluded, bt, STRtree(list(water)) if len(water) else None)
    stairs = _stairs(ways, sample_dtm, sample_dsm, decks, deck_lines, roads, excluded, bt)
    return {"attribution": ATTRIBUTION, "decks": decks, "stairs": stairs,
            "sunken": sunken(osm, sample_dtm, exclude, net_lines)}


def wharf_outlines():
    """Canary Wharf's hero outlines (Task 2's Blender pieces): the generic extraction leaves them alone."""
    return [Polygon(s["outline"]) for s in json.loads(WHARF.read_text(encoding="utf-8"))["sites"].values()]


def lidar_sampler(raw, kind):
    """sample(points) -> heights, bilinear as elevation.sample, from the cached 1 m EA tiles one at a time (a whole-area mosaic is
    gigabytes); NaN outside them. Within half a metre of a tile's edge it reads the edge cell (elevation.sample reads across)."""
    from affine import Affine

    from . import elevation, lidar
    from .audit_route import _lidar_tile

    def sample(pts):
        p = np.asarray(pts, dtype=float).reshape(-1, 2)
        out = np.full(len(p), np.nan)
        te, tn = (p[:, 0] // lidar.TILE_M * lidar.TILE_M).astype(int), (p[:, 1] // lidar.TILE_M * lidar.TILE_M).astype(int)
        for e, n in set(zip(te.tolist(), tn.tolist())):
            if (a := _lidar_tile(Path(raw) / "lidar" / kind / f"{e}_{n}.tif")) is not None:
                m = (te == e) & (tn == n)
                out[m] = elevation._bilinear(a, Affine(1, 0, e, 0, -1, n + lidar.TILE_M), p[m, 0], p[m, 1])
        return out
    return sample


def run(area, out_dir, raw=None):
    from .parkkit import buildings_of
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    bbox = tuple(osmmod.config(area)["bbox_bng"])
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    chunks = {(c["e0"] // 500, c["n0"] // 500) for c in ix["chunks"]}

    def in_chunks(el):
        return any((int(e // 500), int(n // 500)) in chunks for e, n in osmmod._bng(el.get("geometry") or []))
    base = osmmod.fetch_area(area, bbox, raw)
    feats = osmmod.fetch_area(area, bbox, raw, "_features", osmmod.FEATURE_QUERY)
    ways = {"elements": [el for el in base["elements"] if el["type"] == "way" and in_chunks(el)]}
    blds = [g for _, g in buildings_of({"elements": [el for el in feats["elements"] if el["type"] != "way" or in_chunks(el)]})]
    edges = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))["edges"]
    net = [[(q["e"], q["n"], q["h"]) for q in e["points"]] for e in edges]
    water = [g for t, g, _ in osmmod.polygons(base) if t.get("natural") == "water" or t.get("waterway") == "riverbank"]
    d = build(ways, lidar_sampler(raw, "dtm"), lidar_sampler(raw, "dsm"), net, wharf_outlines(), blds,
              [e.get("widthM") for e in edges], water)
    p = out_dir / "levels.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['decks'])} decks ({sum(x.get('kind') == 'road' for x in d['decks'])} road), {len(d['stairs'])} stairs, {len(d['sunken'])} sunken")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write levels.json beside an area's graph.json (needs the cached OSM and LiDAR)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM and LiDAR cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
