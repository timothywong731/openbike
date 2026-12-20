"""python -m worldbuild.road_structures london_p1 --out ../../game/world_data/london_p1 [--survey <md>]  (run from tools/worldbuild)

Road structures (1.4): what carries, crosses and lines every rideable edge in graph.json, from OSM and the EA 1 m LiDAR.

Per edge, every 2 m point is read against:
  - its own OSM way (the nearest highway way within half the edge's width plus WAY_M, one of the edge's own street name first):
    bridge, tunnel, covered, layer, embankment, cutting;
  - the DTM (bare earth: a bridge's deck is filtered out, so the ground under it shows as a pit) and the DSM (first return) across
    the carriageway: `surf`, the lowest of SURF_N returns across it, sees the deck the road runs on, or the structure over it, without
    most vehicles;
  - the DTM beside it, either side, out to SIDE_M past the kerb: the embankment's fall or the cutting's rise;
  - OSM's railways and other roads' bridges crossing over it (osm_<area>_structures.json, from the area's Geofabrik extract).
Sites (`sites`): bridge (the road on a deck: OSM-tagged, or a DTM pit the DSM spans level), underpass (a structure over the road),
tunnel, embankment and cutting (a side falling or rising SLOPE_M or more), grade (over GRADE over GRADE_M) and bump (a dip or spike
over BUMP_M shorter than BUMP_LEN_M).

(c) OpenStreetMap contributors, ODbL; Environment Agency LiDAR, OGL v3.
"""
import argparse
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import rasterio
import shapely
from shapely.geometry import LineString
from shapely.strtree import STRtree

from . import lidar, osm as osmmod

ROOT = Path(__file__).resolve().parents[1]
STEP_M = 2.0
WAY_M = 3.0            # an edge point's own way lies within its half width plus this
SURF_N = 5             # DSM returns across the carriageway (the lowest is the surface: a bus covers one lane)
LIFT_M = 1.5           # the DSM surface this far over the DTM is a deck or something over the road
DECK_TOL_M = 2.0       # a deck's surface stays this close to the chord between the road either side of it
STEP_JUMP_M = 1.2      # and never steps more than this between two 2 m samples (a structure over the road jumps more)
MIN_RUN_M = 6.0
MAX_DECK_M = 400.0
SIDE_M = (1.0, 3.0, 6.0, 10.0)   # past the kerb, where the side ground is read
SLOPE_M = 2.0          # a side ground this far under (over) the road within SIDE_M[-1] is an embankment (a cutting)
GRADE, GRADE_M = 0.08, 10.0
BUMP_M, BUMP_LEN_M, BUMP_WIN_M = 0.3, 30.0, 80.0
HEADROOM_M = 2.4       # the lane rule's overhead reach
STRUCT_QUERY = ['way["railway"]', 'way["barrier"~"^(guard_rail|jersey_barrier|retaining_wall|wall)$"]',
                'way["man_made"~"^(embankment|bridge)$"]', 'way["embankment"]', 'way["cutting"]',
                'way["highway"]["bridge"]', 'way["highway"]["tunnel"]']
NOT_ROAD = {"footway", "path", "steps", "pedestrian", "bridleway", "corridor", "elevator", "platform", "proposed", "construction"}


# ---------------------------------------------------------------- LiDAR

@lru_cache(maxsize=256)
def _tile(path):
    p = Path(path)
    if not p.exists():
        return None
    with rasterio.open(p) as src:
        a = src.read(1).astype(np.float32)
    a[a < -1e30] = np.nan
    return a


def sampler(raw, kind):
    """sample(points) -> bilinear heights from the cached 1 m EA tiles (NaN outside them)."""
    from affine import Affine

    from . import elevation
    d = Path(raw) / "lidar" / kind

    def sample(pts):
        p = np.asarray(pts, dtype=float).reshape(-1, 2)
        out = np.full(len(p), np.nan)
        te = (p[:, 0] // lidar.TILE_M * lidar.TILE_M).astype(int)
        tn = (p[:, 1] // lidar.TILE_M * lidar.TILE_M).astype(int)
        for e, n in set(zip(te.tolist(), tn.tolist())):
            if (a := _tile(str(d / f"{e}_{n}.tif"))) is not None:
                m = (te == e) & (tn == n)
                out[m] = elevation._bilinear(a, Affine(1, 0, e, 0, -1, n + lidar.TILE_M), p[m, 0], p[m, 1])
        return out
    return sample


# ---------------------------------------------------------------- tags

def _layer(t):
    try:
        return int(str(t.get("layer", "0")).split(";")[0])
    except ValueError:
        return 0


def is_bridge(t):
    return t.get("bridge", "no") not in ("no", "building_passage") or (_layer(t) >= 1 and t.get("tunnel", "no") == "no"
                                                                       and t.get("bridge", "no") != "building_passage")


def is_tunnel(t):
    return t.get("tunnel", "no") not in ("no", "building_passage") or t.get("covered", "no") not in ("no",) or _layer(t) <= -1


class Ways:
    """Highway ways (tags, line) in an STRtree."""

    def __init__(self, items):
        self.tags = [t for t, _, _ in items]
        self.lines = [LineString(p) for _, p, _ in items]
        self.ids = [i for _, _, i in items]
        self.tree = STRtree(self.lines)

    def own(self, pts, half, name):
        """Per point: the index of its own way (same name first, then nearest within half + WAY_M), or -1."""
        P = shapely.points(pts)
        out = np.full(len(pts), -1)
        best = np.full(len(pts), np.inf)
        pi, wi = self.tree.query(P, predicate="dwithin", distance=half + WAY_M)
        if not len(pi):
            return out
        d = shapely.distance(P[pi], np.asarray(self.lines, dtype=object)[wi])
        same = np.array([self.tags[w].get("name") == name for w in wi])
        score = d - 50.0 * same
        for p, w, s in zip(pi, wi, score):
            if s < best[p]:
                best[p], out[p] = s, w
        return out


# ---------------------------------------------------------------- per edge

def _frame(xy):
    """Unit tangents and left normals at each point."""
    d = np.gradient(xy, axis=0)
    t = d / np.maximum(np.hypot(d[:, 0], d[:, 1])[:, None], 1e-9)
    return t, np.column_stack([-t[:, 1], t[:, 0]])


def _runs(mask, min_n=1, gap=0):
    """[(a, b)] half-open runs of True, gaps of up to `gap` False samples closed, at least min_n long."""
    m = np.asarray(mask, bool).copy()
    if gap:
        idx = np.flatnonzero(m)
        for i, j in zip(idx, idx[1:]):
            if 1 < j - i <= gap + 1:
                m[i:j] = True
    d = np.diff(np.concatenate([[0], m.astype(int), [0]]))
    return [(a, b) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a >= min_n]


def read_edge(edge, ways, dtm, dsm):
    """Arrays along one graph edge: xy, s, h, dtm, surf, side (n, 2 sides, len(SIDE_M)) and own way index."""
    P = np.array([[q["e"], q["n"], q["h"]] for q in edge["points"]], float)
    xy, h = P[:, :2], P[:, 2]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
    w = float(edge.get("widthM") or 6.0)
    _, nrm = _frame(xy)
    q = max(0.0, w / 2 - 0.75)
    across = np.linspace(-q, q, SURF_N) if q > 0 else np.zeros(1)
    stack = np.stack([dsm(xy + nrm * o) for o in across]) if len(xy) else np.zeros((1, 0))
    with np.errstate(all="ignore"):
        surf = np.nanmin(stack, axis=0)
        med = np.nanmedian(stack, axis=0)
    side = np.stack([np.stack([dtm(xy + sgn * nrm * (w / 2 + d)) for d in SIDE_M], axis=1) for sgn in (1, -1)], axis=1)
    return {"xy": xy, "s": s, "h": h, "w": w, "nrm": nrm, "dtm": dtm(xy), "surf": surf, "med": med, "side": side,
            "own": ways.own(xy, w / 2, edge["roadName"])}


def _median(a, k):
    k = max(1, k | 1)
    p = np.pad(a, k // 2, mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)


def deck_surface(surf):
    """The deck's own surface from the DSM across it: median over 5 samples, then opened over 9 (a bus, a lamp or a sign gantry over
    the deck is cut back to the deck either side)."""
    from .levels import _opening
    v = np.where(np.isfinite(surf), surf, np.nan)
    if np.isnan(v).all():
        return v
    ok = np.isfinite(v)
    v = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
    return _opening(_median(v, 5), 9)


def classify(edge, r, ways, over):
    """Sites along one edge: [{kind, a, b (sample indices), ...}]. over: STRtree of the lines crossing over roads (railways and
    other roads' bridges) with their tags."""
    xy, h, s, dtm, surf = r["xy"], r["h"], r["s"], r["dtm"], r["surf"]
    n = len(xy)
    tags = [ways.tags[i] if i >= 0 else {} for i in r["own"]]
    sites = []
    # OSM: the road's own way on a bridge, in a tunnel, on an embankment or in a cutting
    for kind, f in (("bridge", is_bridge), ("tunnel", is_tunnel),
                    ("embankment", lambda t: t.get("embankment", "no") != "no"), ("cutting", lambda t: t.get("cutting", "no") != "no")):
        for a, b in _runs([f(t) for t in tags], 2, 1):
            sites.append({"kind": kind, "a": int(a), "b": int(b), "src": "osm"})
    # LiDAR: where the DSM surface stands over the DTM
    lift = surf - dtm
    for a, b in _runs(np.nan_to_num(lift, nan=0) > LIFT_M, int(MIN_RUN_M / STEP_M), 2):
        a0, b0 = max(0, a - 1), min(n - 1, b)
        chord = np.interp(np.arange(a, b), [a0, b0], [surf[a0] if np.isfinite(surf[a0]) else h[a0], surf[b0] if np.isfinite(surf[b0]) else h[b0]])
        seg = surf[a:b]
        jumps = np.abs(np.diff(surf[a0:b0 + 1]))
        level = np.nanmax(np.abs(seg - chord)) <= DECK_TOL_M and np.nanmax(jumps) <= STEP_JUMP_M and (s[b0] - s[a0]) <= MAX_DECK_M
        pit = np.nanmax(chord - dtm[a:b]) > LIFT_M
        if level and pit:
            sites.append({"kind": "bridge", "a": int(a), "b": int(b), "src": "lidar"})
        elif np.nanmedian(seg - h[a:b]) > HEADROOM_M and np.nanmax(jumps) > STEP_JUMP_M:
            sites.append({"kind": "underpass", "a": int(a), "b": int(b), "src": "lidar"})
    # OSM: railways and other roads' bridges crossing over the edge
    line = LineString(xy)
    for i in over["tree"].query(line, predicate="intersects"):
        t = over["tags"][i]
        x = line.intersection(over["lines"][i])
        for p in getattr(x, "geoms", [x]):
            if p.geom_type != "Point":
                continue
            k = int(np.argmin(np.hypot(*(xy - (p.x, p.y)).T)))
            if is_tunnel(t):
                continue
            above = t.get("railway") or is_bridge(t)
            if above and not is_bridge(tags[k]) and np.isfinite(surf[k]) and surf[k] - h[k] > HEADROOM_M:
                sites.append({"kind": "underpass", "a": max(0, k - 2), "b": min(n, k + 3), "src": "osm",
                              "over": t.get("railway") and "railway" or t.get("highway", "")})
    # LiDAR: the ground beside the road falls (an embankment) or rises (a cutting)
    side = r["side"] - h[:, None, None]
    for sgn, label in ((0, "left"), (1, "right")):
        g = side[:, sgn, :]
        fall = np.nanmin(g, axis=1)
        rise = np.nanmax(g, axis=1)
        for kind, m in (("embankment", fall < -SLOPE_M), ("cutting", rise > SLOPE_M)):
            for a, b in _runs(np.nan_to_num(m), int(MIN_RUN_M / STEP_M), 2):
                if any(x["kind"] == "bridge" and x["a"] <= a and b <= x["b"] for x in sites):
                    continue
                sites.append({"kind": kind, "a": int(a), "b": int(b), "src": "lidar", "side": label,
                              "drop": round(float(np.nanmedian(fall[a:b] if kind == "embankment" else rise[a:b])), 1)})
    # grade and bumps on the game's own profile
    k = max(1, int(GRADE_M / STEP_M))
    if n > k:
        g = np.abs(h[k:] - h[:-k]) / np.maximum(s[k:] - s[:-k], 1e-6)
        for a, b in _runs(g > GRADE, 1, 1):
            sites.append({"kind": "grade", "a": int(a), "b": int(min(n, b + k)), "src": "profile", "grade": round(float(g[a:b].max()), 3)})
    base = _median(h, int(BUMP_WIN_M / STEP_M))
    res = h - base
    for a, b in _runs(np.abs(res) > BUMP_M, 1, 1):
        if (b - a) * STEP_M <= BUMP_LEN_M and 0 < a and b < n:
            sites.append({"kind": "bump", "a": int(a), "b": int(b), "src": "profile", "size": round(float(res[a:b][np.argmax(np.abs(res[a:b]))]), 2)})
    return sites


def site_error(site, r):
    """The game road's height error over the site, m: against the deck's surface on a bridge, the DTM elsewhere."""
    a, b = site["a"], site["b"]
    h = r["h"][a:b]
    if site["kind"] == "bridge":   # the deck's own surface: the DSM's median across it, through-views (water, rails) dropped
        med = r["med"]
        lo, hi = max(a - 1, 0), min(b, len(med) - 1)
        ends = [med[lo] if np.isfinite(med[lo]) else r["h"][lo], med[hi] if np.isfinite(med[hi]) else r["h"][hi]]
        ref = med[a:b].copy()
        ref[ref < np.interp(np.arange(a, b), [lo, hi], ends) - VOID_M] = np.nan
        d = h - ref
        return float(np.nanmedian(d)) if np.isfinite(d).any() else float("nan")
    elif site["kind"] in ("underpass", "embankment", "cutting"):
        ref = r["dtm"][a:b]
    elif site["kind"] == "bump":   # the profile's own residual there, against its running median
        res = (r["h"] - _median(r["h"], int(BUMP_WIN_M / STEP_M)))[a:b]
        return float(res[np.argmax(np.abs(res))]) if len(res) else 0.0
    else:   # a grade site: the steepest 10 m there now
        k = max(1, int(GRADE_M / STEP_M))
        hh, ss = r["h"][a:b + k], r["s"][a:b + k]
        return round(float(np.max(np.abs(hh[k:] - hh[:-k]) / np.maximum(ss[k:] - ss[:-k], 1e-6))), 3) if len(hh) > k else 0.0
    d = h - ref
    return float(d[np.nanargmax(np.abs(d))]) if np.isfinite(d).any() else float("nan")


# ---------------------------------------------------------------- the ridden profile (rides.profile and the configured roads use it)

DECK_ROUGH_M = 0.25    # a deck's DSM across the carriageway varies less than this (median absolute deviation); a canopy more
DECK_MIN_M = 10.0      # a LiDAR deck shorter than this is a culvert or a kerb: the profile's smoothing has it already
AT_GRADE_M = 0.6       # a sample whose DSM stands within this of the DTM is the road at grade
CHANGE_M = 0.3         # a deck run is re-profiled only where it moves the road this far
VOID_M = 1.0           # a deck sample this far under the line between its run's ends sees through the deck (water, rails)
ACROSS_M = 2.0         # the DSM is read this far either side of a profiled centreline (SURF_N samples)


def across(sample, xy, half=ACROSS_M, k=SURF_N):
    """(n, k) DSM samples across the road at each point of xy (bearing from the points' own order)."""
    xy = np.asarray(xy, float)
    if len(xy) < 2:
        return np.full((len(xy), k), np.nan)
    _, nrm = _frame(xy)
    return np.stack([np.asarray(sample(xy + nrm * o), float) for o in np.linspace(-half, half, k)], axis=1)


# The Serpentine Bridge (route_landmarks' frame, as UrbanDressing's): its road rides West Carriage Drive's fill and its masonry is a model
SERPENTINE = (526919.5, 180172.8, 90 - 64.9, [(-69, 0), (63, 0)])
MODELLED = {"tower-bridge", "westminster-bridge", "hammersmith-bridge", "albert-bridge",   # SPANS the game draws as heritage models
            "chelsea-bridge", "london-bridge",   # 1.6.2 bridges
            "waterloo-bridge", "blackfriars-bridge", "kew-bridge"}   # 1.6.4 bridges-ridden
# 1.6.2 bridges: the stations a model covers where it stops short of its knots' 40 m margins. London Bridge's model starts at the Duke
# Street Hill junction: Borough High Street and Duke Street Hill keep their own decks up to it.
MODEL_STATIONS = {"london-bridge": (-209, 216), "blackfriars-bridge": (-157, 140), "kew-bridge": (-179, 128)}


def model_stations(k, knots):
    """The stations along a SPANS axis that its heritage model covers: MODEL_STATIONS, else its knots and 40 m either side."""
    return MODEL_STATIONS.get(k, (knots[0][0] - 40, knots[-1][0] + 40))


def fitted(pts, modelled=False):
    """Which points lie on a Thames bridge whose deck bridges.SPANS fits by hand (its own DSM sections), or on the Serpentine Bridge:
    refine leaves them. modelled: only those the game draws as a heritage model (no generic deck structure goes there)."""
    from .bridges import SPANS
    p = np.asarray(pts, float).reshape(-1, 2)
    out = np.zeros(len(p), bool)
    spans = [(k, v) for k, v in SPANS.items() if not modelled or k in MODELLED] + [("serpentine", SERPENTINE)]
    for k, (e, n, bearing, knots) in spans:
        lo, hi = model_stations(k, knots) if modelled else (knots[0][0] - 40, knots[-1][0] + 40)
        b = math.radians(bearing)
        dx, dy = p[:, 0] - e, p[:, 1] - n
        along, side = dx * math.sin(b) + dy * math.cos(b), dx * math.cos(b) - dy * math.sin(b)
        out |= (np.abs(side) < 14) & (along >= lo) & (along <= hi)
    return out


def _fill(v):
    ok = np.isfinite(v)
    if not ok.any():
        return v
    return np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])


def lidar_decks(dtm, dsm_across, keep=None):
    """[(a, b, surface)]: runs [a, b) of a profile where the road is on a deck the DTM filtered out (an untagged viaduct, a podium,
    a bridge approach): the DSM across the carriageway stands LIFT_M or more over the DTM, is level across it (a canopy is not), steps
    nowhere by more than STEP_JUMP_M along it, and joins the road at grade at one end or both without a step (a structure over the
    road steps up from it). surface: the deck's own surface there (through-views filled, vehicles and lamps opened away). keep:
    samples never taken (a heritage bridge fitted by hand)."""
    dtm = np.asarray(dtm, float)
    med = np.nanmedian(dsm_across, axis=1)
    rough = np.nanmedian(np.abs(dsm_across - med[:, None]), axis=1)
    lift = med - dtm
    n, out = len(dtm), []
    lifted = np.nan_to_num(lift, nan=0) > LIFT_M
    if keep is not None:
        lifted &= ~np.asarray(keep, bool)
    free = np.ones(n, bool) if keep is None else ~np.asarray(keep, bool)
    last = 0
    for a0, b0 in _runs(lifted, 1, 0):
        if a0 < last:
            continue   # the run before grew over it
        # grown while it stands over the ground without a step (an approach eases down to grade), then split at steps: each
        # piece is a deck or something over the road
        while a0 > 0 and free[a0 - 1] and np.nan_to_num(lift[a0 - 1]) > AT_GRADE_M and abs(med[a0 - 1] - med[a0]) <= STEP_JUMP_M:
            a0 -= 1
        while b0 < n and free[b0] and np.nan_to_num(lift[b0]) > AT_GRADE_M and abs(med[b0] - med[b0 - 1]) <= STEP_JUMP_M:
            b0 += 1
        last = b0
        cut = [a0] + [i + 1 for i in range(a0, b0 - 1) if abs(med[i + 1] - med[i]) > STEP_JUMP_M] + [b0]
        for a, b in zip(cut, cut[1:]):
            if (b - a) * STEP_M < DECK_MIN_M or np.nanmedian(rough[a:b]) > DECK_ROUGH_M:
                continue
            def joins(i, j):   # sample i (outside the run) at grade, and no step from it to j (inside)
                return 0 <= i < n and np.isfinite(med[i]) and abs(med[i] - dtm[i]) < AT_GRADE_M and abs(med[j] - med[i]) <= STEP_JUMP_M
            if not (joins(a - 1, a) or joins(b, b - 1)):
                continue
            seg = med[a:b].copy()
            ends = [med[a - 1] if a > 0 else seg[0], med[b] if b < n else seg[-1]]
            chord = np.interp(np.arange(a, b), [a - 1, b], ends)
            seg[seg < chord - VOID_M] = np.nan   # seeing through to the water or the tracks below
            if np.isfinite(seg).mean() < 0.6:
                continue
            out.append((a, b, deck_surface(_fill(seg))))
    return out


def _bumps(h, keep=None):
    """[(a, b)]: dips and spikes over BUMP_M shorter than BUMP_LEN_M against the profile's running median: draping noise a real
    road doesn't have (a sag under a bridge or a hump over one is longer)."""
    base = _median(h, int(BUMP_WIN_M / STEP_M))
    res = h - base
    out = []
    for a, b in _runs(np.abs(res) > BUMP_M, 1, 1):
        if (b - a) * STEP_M <= BUMP_LEN_M and (keep is None or not np.asarray(keep, bool)[a:b].any()):
            out.append((a, b))
    return out, base


BUMP_EASE = 5


def _feather(h, target_runs, ramp_m=20.0, grade=0.05):   # the smoothstep peaks at 1.5x: 7.5 %, under the configured roads' 8 %
    """h moved to each run's target, and blended toward the run's end height either side over ramp_m, or longer so the blend never
    climbs faster than grade (a smoothstep weight: no kink in the grade). Where two blends overlap the stronger wins."""
    n = len(h)
    out, weight = h.copy(), np.zeros(n)
    for a, b, t in target_runs:
        t = np.asarray(t, float)
        out[a:b], weight[a:b] = t, 1.0
        for end, v in ((a - 1, t[0]), (b, t[-1])):
            step = -1 if end < a else 1
            gap = abs(v - h[min(max(end, 0), n - 1)])
            r = max(1, int(max(ramp_m, 1.5 * gap / grade) / STEP_M))
            for k in range(r):
                i = end + step * k
                if not 0 <= i < n:
                    break
                u = (k + 1) / r
                w = 1 - u * u * (3 - 2 * u)
                if w > weight[i]:
                    out[i], weight[i] = h[i] + w * (v - h[i]), w
    return out


def _unbump(h, bumps):
    """Each bump (widened BUMP_EASE samples either side) replaced by the line between the samples either side of it."""
    h = h.copy()
    for a, b in bumps:
        a, b = max(0, a - BUMP_EASE), min(len(h), b + BUMP_EASE)
        lo, hi = max(a - 1, 0), min(b, len(h) - 1)
        h[a:b] = np.interp(np.arange(a, b), [lo, hi], [h[lo], h[hi]])
    return h


def refine(h, dtm, dsm_across, keep=None):
    """A road's profile (2 m samples, already smoothed) with its LiDAR decks raised to their own surface and its short dips and
    spikes eased out. -> (heights, [(a, b)] the deck runs)."""
    h = np.asarray(h, float).copy()
    runs = []
    for a, b, t in lidar_decks(dtm, dsm_across, keep):
        if np.nanmax(np.abs(t - h[a:b])) >= CHANGE_M:
            runs.append((a, b, t))
    h = _feather(h, runs)
    decks = np.zeros(len(h), bool)
    for a, b, _ in runs:
        decks[a:b] = True
    bumps, base = _bumps(h, decks if keep is None else decks | np.asarray(keep, bool))
    return _unbump(h, bumps), [(a, b) for a, b, _ in runs]


ELEVATED_M = 1.0      # a ridden road standing this far over the DTM at its centreline is on a deck: the chunks' burn keeps off it


def elevated(edges, dtm_at, lift=ELEVATED_M):
    """{edge id: [(a, b)]}: the runs (2 m samples, at least MIN_RUN_M) of each graph edge standing lift or more over the DTM at its
    centreline and a metre past both kerbs (a pit or a valley under the road; a ramp cut beside it is not one)."""
    out = {}
    for e in edges:
        runs = elevated_runs_one(e, dtm_at, lift)
        if runs:
            out[e["id"]] = runs
    return out


def keep_out(decks, edges, dtm_at):
    """The chunks' burn keep-out (landcover.decks: the OSM bridges the network rides) with every elevated run of the graph added
    (a LiDAR deck the DTM filtered out), flat-capped over the burn's reach, so the ground under a deck keeps its own level."""
    from shapely.ops import unary_union
    by = {e["id"]: e for e in edges}
    polys = []
    for eid, runs in elevated(edges, dtm_at).items():
        xy = [(q["e"], q["n"]) for q in by[eid]["points"]]
        lift = np.array([q["h"] for q in by[eid]["points"]]) - np.asarray(dtm_at(np.array(xy)), float)
        for a, b in runs:   # only what the layer draws as a deck (FILL_M up somewhere): the road on lower fill keeps its burn
            if b - a >= 2 and np.nanmax(lift[a:b]) >= FILL_M:
                polys.append(LineString(xy[a:b]).buffer(by[eid]["widthM"] / 2 + 3.0, cap_style="flat"))
    if not polys:
        return decks
    return unary_union(([decks] if decks is not None else []) + polys)


# ---------------------------------------------------------------- road_structures.json (the game's RoadStructures)

LANE_M = 1.9            # the lane rule: nothing static 0.15-2.3 m over the road within this of a rideable centreline
LANE_MARGIN_M = 0.15
NODE_GAP_M = 10.0       # barriers, walls and parapets stop this far (plus the widest half width) short of a junction
MOUTH_GAP_M = 5.0       # and this far either side of a side street's kerb, a crossing or an access
VERGE_M = 0.6           # a barrier's traffic face stands this far past the kerb
DECK_EDGE_M = 1.5       # a deck reaches this far past the ribbon's kerb (a footway or a hard strip) to its parapets
DECK_DEPTH_M = (1.2, 1.6)   # a bridge's deck (girders and slab); a viaduct's or podium's
PIER_M = 18.0           # piers under a deck at most this far apart, never on a railway, a carriageway or water
PIER_CLEAR_M = 3.0
SPAN_DEPTH_M = {"railway": 1.4, "road": 1.1}
SPAN_CLEAR_M = 3.0      # a structure over the road is drawn only with this much headroom (the DSM's top less its depth)
WALL_M = (2.0, 3.0)     # a cutting side rising this far within this of the kerb is a retaining wall, not a bank
TRUNK = {"motorway", "motorway_link", "trunk", "trunk_link"}
MODERN = TRUNK | {"primary", "primary_link"}
SLIGHT = {"cycleway", "footway", "path", "pedestrian", "track", "bridleway"}
VEHICLE = TRUNK | {"primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link"}   # W-beam only on these
BUILDING_M = 8.0        # a side's fall or rise this near a building is its basement area or its wall, not a bank
FILL_M = 2.5           # a deck the LiDAR alone finds stands this far over the ground somewhere (else it is fill)
GRASS_M = (1.5, 12.0)   # an embankment's or a gentle cutting's bank is painted grass from this far past the kerb out to its toe
ATTRIBUTION_LAYER = ["Road structures (c) OpenStreetMap contributors, ODbL",
                     "Deck, ground and structure heights: Environment Agency LiDAR DSM/DTM, OGL v3"]


def _r(v):
    return round(float(v), 2)


class _Net:
    """The ridden centrelines and their nodes: the lane rule's reach and the junction gaps."""

    def __init__(self, graph):
        self.lines = [LineString([(q["e"], q["n"]) for q in e["points"]]) for e in graph["edges"]]
        self.tree = STRtree(self.lines)
        deg = {}
        for e in graph["edges"]:
            for k in (e["from"], e["to"]):
                deg[k] = deg.get(k, 0) + 1
        half = {}
        for e in graph["edges"]:
            for k in (e["from"], e["to"]):
                half[k] = max(half.get(k, 0.0), e["widthM"] / 2)
        self.nodes = [(nd["e"], nd["n"], half.get(nd["id"], 3.0)) for nd in graph["nodes"] if deg.get(nd["id"], 0) != 2]

    def clear(self, pts, reach):
        """Per point: no rideable centreline within reach."""
        P = shapely.points(np.asarray(pts, float).reshape(-1, 2))
        ok = np.ones(len(P), bool)
        pi, li = self.tree.query(P, predicate="dwithin", distance=reach)
        ok[pi] = False
        return ok

    def off_nodes(self, pts):
        p = np.asarray(pts, float).reshape(-1, 2)
        ok = np.ones(len(p), bool)
        for e, n, half in self.nodes:
            ok &= np.hypot(p[:, 0] - e, p[:, 1] - n) > half + NODE_GAP_M
        return ok


def _offset(xy, nrm, d):
    return xy + nrm * np.asarray(d, float).reshape(-1, 1)


def _polyline(xy, h, a, b):
    return [[_r(x), _r(y), _r(z)] for (x, y), z in zip(xy[a:b], h[a:b])]


def _mouths(ways, own_ids, xy, half):
    """Per point of an edge: a side street, access or path meets its kerb within MOUTH_GAP_M (its carriageway plus the gap)."""
    P = shapely.points(xy)
    hit = np.zeros(len(xy), bool)
    pi, wi = ways.tree.query(P, predicate="dwithin", distance=half + 3.0)
    for p, w in zip(pi, wi):
        if w in own_ids:
            continue
        hit[p] = True
    out = hit.copy()
    k = int(MOUTH_GAP_M / STEP_M) + 1
    for i in np.flatnonzero(hit):
        out[max(0, i - k):i + k + 1] = True
    return out


def _cross(xy, crossings):
    if crossings is None or not len(xy):
        return np.zeros(len(xy), bool)
    P = shapely.points(xy)
    out = np.zeros(len(xy), bool)
    pi, _ = crossings.query(P, predicate="dwithin", distance=MOUTH_GAP_M)
    out[pi] = True
    return out


def _gaps_closed(mask, min_n):
    return [(a, b) for a, b in _runs(mask, min_n, 0)]


def build_layer(area, wd, raw, log=print):
    """road_structures.json's dict, and the grass the banks take: {chunk id: [(e, n)]} cells (painted by paint_banks)."""
    wd, raw = Path(wd), Path(raw)
    graph, ways, over, struct = load(area, wd, raw)
    dtm, dsm = sampler(raw, "dtm"), sampler(raw, "dsm")
    net = _Net(graph)
    bbox = tuple(osmmod.config(area)["bbox_bng"])
    base = osmmod.fetch_area(area, bbox, raw)
    water = [g for t, g, _ in osmmod.polygons(base) if t.get("natural") == "water" or t.get("waterway") == "riverbank"]
    wet = STRtree(water) if water else None
    rails = [LineString(p) for t, p, _ in over_items(struct) if t.get("railway") and not is_tunnel(t)]
    rail_tree = STRtree(rails) if rails else None
    guard = [LineString(osmmod._bng(el["geometry"])) for el in struct["elements"] if el["type"] == "way"
             and el.get("tags", {}).get("barrier") == "guard_rail" and len(el.get("geometry") or []) >= 2]
    guard_tree = STRtree(guard) if guard else None
    mk = wd / "markings.json"
    crossings = None
    if mk.exists():
        cr = [LineString(c["points"]) for c in json.loads(mk.read_text(encoding="utf-8")).get("crossings", []) if len(c.get("points", [])) >= 2]
        crossings = STRtree(cr) if cr else None
    carriage = ways.tree
    from .parkkit import buildings_of
    feats = osmmod.fetch_area(area, bbox, raw, "_features", osmmod.FEATURE_QUERY)
    blds = [g for _, g in buildings_of(feats)]
    bld_tree = STRtree(blds) if blds else None
    lv = wd / "levels.json"
    drawn = {d["id"] for d in json.loads(lv.read_text(encoding="utf-8")).get("decks", [])} if lv.exists() else set()
    # The surface scan above a covered street is the roof of the building, not a railway deck.
    passages = [shapely.Polygon(a["footprint"]) for f in (wd / "chunks").glob("*/world.json")
                for a in json.loads(f.read_bytes()).get("arches", []) if "piers" in a]
    out = {"attribution": ATTRIBUTION_LAYER, "decks": [], "spans": [], "barriers": [], "walls": [], "banks": []}
    grass = []
    elev = {e["id"]: elevated_runs_one(e, dtm) for e in graph["edges"]}
    # an edge end on a deck: does the node carry the deck on into another edge?
    at_node = {}
    for e in graph["edges"]:
        n = len(e["points"])
        for k, idx in ((e["from"], 0), (e["to"], n - 1)):
            on = any(a <= idx < b or (idx == n - 1 and b == n) for a, b in elev[e["id"]])
            at_node.setdefault(k, []).append(on)
    for e in graph["edges"]:
        r = read_edge(e, ways, dtm, dsm)
        xy, h, w, nrm, n = r["xy"], r["h"], r["w"], r["nrm"], len(r["xy"])
        if n < 3:
            continue
        tags = [ways.tags[i] if i >= 0 else {} for i in r["own"]]
        own_ids = set(int(i) for i in r["own"] if i >= 0)
        own_osm = {ways.ids[i] for i in own_ids}
        hw = {t.get("highway") for t in tags if t}
        slight = not hw or hw <= SLIGHT   # no carriageway of its own: a park path or a cycle track
        modelled = fitted(xy, modelled=True)
        mouths = _mouths(ways, own_ids, xy, w / 2) | _cross(xy, crossings) | ~net.off_nodes(xy) | modelled
        vehicle = bool(hw & VEHICLE) and e.get("cars", True)
        # --- decks: the road stands over the DTM, or rides an OSM bridge
        osm_bridge = np.array([is_bridge(t) for t in tags])
        on_deck = np.zeros(n, bool)
        for a, b in elev[e["id"]]:
            on_deck[a:b] = True
        for a, b in _runs(osm_bridge, 2, 1):
            if np.nanmax(h[a:b] - r["dtm"][a:b]) > 0.5:
                on_deck[a:b] = True
        on_deck &= ~modelled
        for a, b in _runs(on_deck, 4, 2):
            if not osm_bridge[a:b].any() and ((b - a) * STEP_M < 10.0 or np.nanmax(h[a:b] - r["dtm"][a:b]) < FILL_M):
                continue   # a LiDAR-only rise this low is the road on fill (a causeway, a ramp), not a structure
            seg_tags = [t for t in tags[a:b] if t]
            mid = LineString(xy[a:b])
            over_kind = ("water" if wet is not None and len(wet.query(mid, predicate="intersects")) else
                         "railway" if rail_tree is not None and len(rail_tree.query(mid, predicate="intersects")) else
                         "road" if any(i not in own_ids for i in carriage.query(mid, predicate="crosses")) else "ground")
            cls = {t.get("highway") for t in seg_tags}
            lidar_only = not osm_bridge[a:b].any()
            parapet = ("steel" if slight or (over_kind == "water" and w < 8 and not cls & MODERN) else
                       "concrete" if cls & MODERN or lidar_only else
                       "brick" if over_kind == "railway" else "concrete")
            half = w / 2 + (0.6 if slight else DECK_EDGE_M)
            depth = DECK_DEPTH_M[1 if lidar_only else 0]
            ends = []
            for idx, node, inside in ((a, e["from"], a > 0), (b - 1, e["to"], b < n)):
                if inside:
                    ends.append(True)
                else:   # at the node: an abutment unless another edge carries the deck on
                    ends.append(sum(at_node.get(node, [])) <= 1)
            # piers: every PIER_M at most, clear of railways, other carriageways and water, where the deck stands over 2 m up
            piers = []
            last = a
            cand = np.arange(a + 3, b - 3)
            for i in cand:
                if (i - last) * STEP_M < PIER_M:
                    continue
                pt = shapely.points(xy[i])
                if h[i] - depth - r["dtm"][i] < 2.0:
                    continue
                if rail_tree is not None and len(rail_tree.query(pt, predicate="dwithin", distance=PIER_CLEAR_M)):
                    continue
                if wet is not None and len(wet.query(pt, predicate="intersects")):
                    continue
                near = [j for j in carriage.query(pt, predicate="dwithin", distance=PIER_CLEAR_M + 3) if j not in own_ids]
                if near:
                    continue
                piers.append(int(i - a))
                last = i
            keep_parapet = (net.clear(_offset(xy[a:b], nrm[a:b], half), LANE_M + LANE_MARGIN_M)
                            & net.clear(_offset(xy[a:b], nrm[a:b], -half), LANE_M + LANE_MARGIN_M)
                            & net.off_nodes(xy[a:b]))
            out["decks"].append({"id": f"{e['id']}:{a}", "edge": e["id"], "line": _polyline(xy, h, a, b), "half": _r(half),
                                 "ground": [_r(v) if np.isfinite(v) else None for v in r["dtm"][a:b]],
                                 "depth": depth, "parapet": parapet, "over": over_kind, "ends": ends, "piers": piers,
                                 "rails": [bool(v) for v in keep_parapet]})
        # --- structures over the road (a railway or another road's bridge), and the road's own covered runs
        line = LineString(xy)
        hits = []
        for i in over["tree"].query(line, predicate="intersects"):
            t = over["tags"][i]
            if is_tunnel(t) or over["ids"][i] in own_osm or f"osm-{over['ids'][i]}" in drawn:
                continue
            x = line.intersection(over["lines"][i])
            for pnt in getattr(x, "geoms", [x]):
                if pnt.geom_type == "Point":
                    hits.append((int(np.argmin(np.hypot(*(xy - (pnt.x, pnt.y)).T))), "railway" if t.get("railway") else "road",
                                 over["lines"][i]))
        taken = np.zeros(n, bool)
        for a, b in _runs([is_tunnel(t) for t in tags], 2, 1):
            if e["roadName"] == "Castle Baynard Street":
                # The DSM sees the buildings above this tunnel. Use both mapped portals and a level roof above the highest point.
                soffit = float(h[a:b].max()) + 4.2
                out["spans"].append({"id": f"{e['id']}:t{a}", "edge": e["id"], "line": _polyline(xy, h, a, b),
                                     "top": _r(soffit + 1), "soffit": _r(soffit), "walls": w / 2 + 1.5, "reach": w / 2 + 4,
                                     "over": "tunnel", "parapet": "concrete"})
                taken[a:b] = True
            else:
                hits.append(((a + b) // 2, "railway", None))
        for k, kind, way in hits:
            # Both north spans are already part of the Blackfriars bridge and station models.
            if taken[k] or on_deck[k] or modelled[k] or e["roadName"] == "Blackfriars Underpass":
                continue   # (modelled: the structure over the road is a heritage bridge model, whose arch spans it: 1.6.4 bridges-ridden)
            if any(p.covers(shapely.Point(xy[k])) for p in passages):
                continue
            gap = r["surf"] - h
            if not np.isfinite(gap[k]) or gap[k] < SPAN_CLEAR_M:
                continue
            a = k
            while a > 0 and np.nan_to_num(gap[a - 1]) > SPAN_CLEAR_M - 0.4 and k - a < 40:
                a -= 1
            b = k + 1
            while b < n and np.nan_to_num(gap[b]) > SPAN_CLEAR_M - 0.4 and b - k < 40:
                b += 1
            # A crossing near the edge can expand back over the surveyed bridge deck.
            if modelled[(a + b) // 2]:
                continue
            taken[a:b] = True
            top = float(np.nanmedian(r["surf"][a:b]))
            depth = SPAN_DEPTH_M[kind]
            soffit = top - depth
            clear = soffit - float(np.nanmax(h[a:b]))
            if clear < SPAN_CLEAR_M:
                log(f"skipped the structure over {e['id']} at {xy[k].round(0).tolist()}: {clear:.1f} m headroom")
                continue
            if (b - a) * STEP_M < 4:
                a, b = max(0, k - 1), min(n, k + 2)
            walls = w / 2 + 1.0
            if walls < LANE_M + LANE_MARGIN_M:
                walls = LANE_M + LANE_MARGIN_M
            out["spans"].append({"id": f"{e['id']}:s{k}", "edge": e["id"], "line": _polyline(xy, h, a, b), "top": _r(top),
                                 "soffit": _r(soffit), "walls": _r(walls), "reach": _r(walls + 4.0), "over": kind,
                                 "parapet": "brick" if kind == "railway" else "concrete"})
        # --- the sides: banks, walls and barriers
        side = r["side"] - h[:, None, None]
        is_trunk = bool(hw & TRUNK)
        for sgn, label in ((1, "left"), (-1, "right")):
            g = side[:, 0 if sgn == 1 else 1, :]
            if bld_tree is not None:   # a basement area or a building's wall beside the road is no bank
                probe = shapely.points(_offset(xy, nrm, sgn * (w / 2 + SIDE_M[2])))
                pi, _ = bld_tree.query(probe, predicate="dwithin", distance=BUILDING_M)
                g = g.copy()
                g[np.unique(pi)] = np.nan
            with np.errstate(all="ignore"):
                fall = np.fmax(g[:, 1], g[:, 2])   # past the kerb at 3 and 6 m both under the road: a bank, not a lightwell
            near_rise = np.nan_to_num(g[:, 1], nan=0)   # SIDE_M[1] past the kerb
            far_rise = np.fmax.reduce(g, axis=1)
            free = ~on_deck & ~mouths
            emb = free & (np.nan_to_num(fall, nan=0) < -SLOPE_M)
            wall = free & (near_rise > WALL_M[0])
            bank = free & ~wall & (np.nan_to_num(far_rise, nan=0) > SLOPE_M)
            # grass on the banks: from GRASS_M[0] past the kerb to the toe (or the top)
            for m in (emb, bank):
                for a, b in _runs(m, int(MIN_RUN_M / STEP_M), 1):
                    for i in range(a, b):
                        for d in np.arange(GRASS_M[0], GRASS_M[1], 1.0):
                            grass.append(tuple(xy[i] + sgn * nrm[i] * (w / 2 + d)))
            for a, b in _runs(emb, int(MIN_RUN_M / STEP_M), 1):
                toe = []
                for i in range(a, b):
                    gi = g[i]
                    j = int(np.nanargmin(gi)) if np.isfinite(gi).any() else len(SIDE_M) - 1
                    toe.append(xy[i] + sgn * nrm[i] * (w / 2 + SIDE_M[j]))
                toe = np.array(toe)
                out["banks"].append({"id": f"{e['id']}:{label}{a}", "edge": e["id"], "side": label,
                                     "toe": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(toe, dtm(toe))]})
            for a, b in _runs(wall, int(MIN_RUN_M / STEP_M), 1):
                foot = _offset(xy[a:b], nrm[a:b], sgn * (w / 2 + 1.0))
                behind = np.stack([dtm(_offset(xy[a:b], nrm[a:b], sgn * (w / 2 + d))) for d in (1.5, 2.5, 3.5)], axis=1)
                top = np.nanmax(behind, axis=1)
                ok = net.clear(foot, LANE_M + LANE_MARGIN_M)
                for c0, c1 in _runs(ok & np.isfinite(top), int(MIN_RUN_M / STEP_M), 0):
                    out["walls"].append({"id": f"{e['id']}:w{label}{a + c0}", "edge": e["id"], "side": label,
                                         "line": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(foot[c0:c1], h[a + c0:a + c1])],
                                         "top": [_r(v + 0.3) for v in top[c0:c1]], "kind": "brick" if not is_trunk else "concrete"})
            # W-beam: embankment edges, OSM guard rails beside the road, and a trunk road's approaches to a deck
            want = emb.copy() if vehicle else np.zeros(n, bool)
            if guard_tree is not None:
                face = _offset(xy, nrm, sgn * (w / 2 + VERGE_M))
                pi, _ = guard_tree.query(shapely.points(face), predicate="dwithin", distance=3.0)
                gm = np.zeros(n, bool)
                gm[pi] = True
                want |= gm & free
            if is_trunk:
                approach = np.zeros(n, bool)
                for a, b in _runs(on_deck, 3, 2):
                    approach[max(0, a - 30):a] = True
                    approach[b:b + 30] = True
                want |= approach & free
            off = sgn * (w / 2 + VERGE_M)
            face = _offset(xy, nrm, off)
            want &= net.clear(face, LANE_M + LANE_MARGIN_M)
            for a, b in _runs(want, int(8.0 / STEP_M), 2):
                out["barriers"].append({"id": f"{e['id']}:b{label}{a}", "edge": e["id"], "kind": "wbeam", "side": label,
                                        "line": _polyline(face, h, a, b), "road": "left" if sgn < 0 else "right"})
        # --- a trunk dual carriageway's central reservation: a step barrier midway to the other carriageway
        if is_trunk:
            name = next((t.get("name") for t in tags if t.get("name")), None)
            for sgn, label in ((1, "left"), (-1, "right")):
                probe = _offset(xy, nrm, sgn * (w / 2 + 6.0))
                mid = np.full(n, np.nan)
                pi, wi = ways.tree.query(shapely.points(probe), predicate="dwithin", distance=6.0)
                for p_, w_ in zip(pi, wi):
                    t = ways.tags[w_]
                    if w_ in own_ids or t.get("highway") not in TRUNK or (name and t.get("name") != name):
                        continue
                    d = shapely.distance(shapely.points(xy[p_]), ways.lines[w_])
                    kerb = d - float(highway_width_tag(t)) / 2
                    if w / 2 + 0.8 <= kerb <= w / 2 + 12.0:
                        m = (w / 2 + kerb) / 2
                        if not np.isfinite(mid[p_]) or m < mid[p_]:
                            mid[p_] = m
                ok = np.isfinite(mid) & ~mouths & ~on_deck
                ok &= net.clear(_offset(xy, nrm, sgn * np.nan_to_num(mid, nan=0)), LANE_M + LANE_MARGIN_M + 0.3)
                for a, b in _runs(ok, int(10.0 / STEP_M), 1):
                    m = _fill(mid[a:b])
                    line = _offset(xy[a:b], nrm[a:b], sgn * m)
                    out["barriers"].append({"id": f"{e['id']}:c{label}{a}", "edge": e["id"], "kind": "step", "side": label,
                                            "line": [[_r(x), _r(y), _r(z)] for (x, y), z in zip(line, h[a:b])], "road": "both"})
    counts = {k: len(v) for k, v in out.items() if isinstance(v, list) and k != "attribution"}
    counts["barrier_m"] = {k: round(sum(STEP_M * (len(x["line"]) - 1) for x in out["barriers"] if x["kind"] == k))
                           for k in ("wbeam", "step")}
    out["counts"] = counts
    return out, grass


def highway_width_tag(t):
    from .roads import highway_width
    return highway_width(t)


def elevated_runs_one(edge, dtm, lift=ELEVATED_M):
    p = np.array([[q["e"], q["n"], q["h"]] for q in edge["points"]], float)
    if len(p) < 2:
        return []
    _, nrm = _frame(p[:, :2])
    up = np.ones(len(p), bool)
    for d in (0.0, edge["widthM"] / 2 + 1.0, -(edge["widthM"] / 2 + 1.0)):
        up &= np.nan_to_num(p[:, 2] - np.asarray(dtm(p[:, :2] + nrm * d), float), nan=0) >= lift
    return _runs(up, int(MIN_RUN_M / STEP_M), 1)


def over_items(struct):
    for el in struct["elements"]:
        if el["type"] == "way" and len(el.get("geometry") or []) >= 2:
            yield el.get("tags", {}), osmmod._bng(el["geometry"]), el["id"]


def paint_banks(wd, cells):
    """Paints the banks' cells grass in each chunk's landcover.u8 where they are bare ground (urban), never a road or water."""
    from .landcover import GRASS, URBAN
    by = {}
    for e, n in cells:
        by.setdefault((int(e // 500), int(n // 500)), []).append((e, n))
    painted = 0
    for (cx, cz), pts in by.items():
        f = Path(wd) / "chunks" / f"{cx}_{cz}" / "landcover.u8"
        if not f.exists():
            continue
        lc = np.frombuffer(f.read_bytes(), np.uint8).copy().reshape(251, 251)
        p = np.asarray(pts)
        col = np.clip(np.round((p[:, 0] - cx * 500) / 2.0).astype(int), 0, 250)
        row = np.clip(np.round((p[:, 1] - cz * 500) / 2.0).astype(int), 0, 250)
        take = lc[row, col] == URBAN
        painted += int(take.sum())
        lc[row[take], col[take]] = GRASS
        f.write_bytes(lc.tobytes())
    return painted


# ---------------------------------------------------------------- inputs

def load(area, wd, raw, graph=None):
    wd, raw = Path(wd), Path(raw)
    graph = graph or json.loads((wd / "graph.json").read_text(encoding="utf-8"))
    bbox = tuple(osmmod.config(area)["bbox_bng"])
    base = osmmod.fetch_area(area, bbox, raw)
    hw = [(t, p, i) for t, p, i in osmmod.lines(base) if t.get("highway") not in NOT_ROAD and t.get("area") != "yes"]
    struct = structures_osm(area, graph, raw)
    over = [(t, p, i) for t, p, i in over_items(struct) if "railway" in t or ("highway" in t and is_bridge(t))]
    return graph, Ways(hw), {"tags": [t for t, _, _ in over], "lines": [LineString(p) for _, p, _ in over],
                             "ids": [i for _, _, i in over], "tree": STRtree([LineString(p) for _, p, _ in over])}, struct


def structures_osm(area, graph, raw):
    """The structures layer (railways, guard rails, walls, embankments, cuttings, bridges and tunnels), from the area's extract,
    within 300 m of the graph."""
    pts = np.array([[q["e"], q["n"]] for e in graph["edges"] for q in e["points"]])
    bbox = (pts[:, 0].min() - 300, pts[:, 1].min() - 300, pts[:, 0].max() + 300, pts[:, 1].max() + 300)
    cache = Path(raw) / f"osm_{area}_structures.json"
    return osmmod.fetch(bbox, cache, STRUCT_QUERY, osmmod.pbf_path(area))


def survey(area, wd, raw, graph=None):
    """[(edge, read arrays, sites)] for every graph edge."""
    graph, ways, over, _ = load(area, wd, raw, graph)
    dtm, dsm = sampler(raw, "dtm"), sampler(raw, "dsm")
    out = []
    for e in graph["edges"]:
        r = read_edge(e, ways, dtm, dsm)
        sites = classify(e, r, ways, over)
        for x in sites:
            x["error"] = round(site_error(x, r), 2)
        out.append((e, r, sites))
    return out


def climbs(graph, routes):
    """{route id: (length km, climb m, descent m)} along each route's edges in their directions."""
    by = {e["id"]: e for e in graph["edges"]}
    out = {}
    for rt in routes:
        up = down = 0.0
        for sg in rt["segments"]:
            h = np.array([q["h"] for q in by[sg["edge"]]["points"]])[::sg["dir"]]
            d = np.diff(h)
            up += d[d > 0].sum()
            down -= d[d < 0].sum()
        out[rt["id"]] = (round(rt["lengthM"] / 1000, 1), round(float(up)), round(float(down)))
    return out


def _drawn(layer):
    """Per layer kind, an STRtree of its pieces' lines (BNG) and the pieces."""
    out = {}
    for k, key in (("decks", "line"), ("spans", "line"), ("walls", "line"), ("banks", "toe"), ("barriers", "line")):
        items = [x for x in layer[k] if len(x[key]) >= 2]
        out[k] = (STRtree([LineString([p[:2] for p in x[key]]) for x in items]) if items else None, items)
    return out


def _fix(kind, r, a, b, err_after, drawn, err_before):
    """What 1.4 did at a survey site: the layer's pieces within 12 m of it, the profile change."""
    geom = LineString(r["xy"][a:max(b, a + 2)]) if b - a >= 2 else shapely.points(r["xy"][a]).buffer(1)
    def near(k):
        tree, items = drawn[k]
        return [items[i] for i in tree.query(geom, predicate="dwithin", distance=12.0)] if tree is not None else []
    num = isinstance(err_after, float) and isinstance(err_before, float)
    moved = f"; road moved {err_before:+.2f} -> {err_after:+.2f} m" if num and abs(err_after - err_before) >= 0.1 else ""
    if kind == "bridge":
        if fitted(r["xy"][a:b], modelled=True).any():
            return "heritage bridge model (hand-fitted deck): unchanged"
        d = near("decks")
        if d:
            x = d[0]
            return (f"deck drawn ({x['over']}): slab, soffit, {x['parapet']} parapets, " + ("abutments, " if any(x["ends"]) else "")
                    + f"{len(x['piers'])} piers" + moved)
        return "no deck drawn (under 2.5 m over the ground, or a heritage model: the road on fill)" + moved
    if kind in ("underpass", "tunnel"):
        sp = near("spans")
        if sp:
            return f"bridge over drawn ({sp[0]['over']}): deck, soffit {sp[0]['soffit'] - float(np.nanmax(r['h'][a:b])):.1f} m up, abutment walls, parapets"
        return "nothing drawn: no railway or bridge way over it in OSM with 3 m headroom (trees, a canopy or a footbridge the kit already has)"
    if kind == "embankment":
        bits = [k for k in ("banks", "barriers") if near(k)]
        return ("shrub fringe at the toe" if "banks" in bits else "") + (" and W-beam" if "barriers" in bits else "") or \
            "none (a basement area, a building or a junction beside it, or shorter than 6 m)"
    if kind == "cutting":
        return "retaining wall" if near("walls") else "none (a bank kept as ground, or a building's wall beside the road)"
    if kind == "grade":
        return "kept: a real hill, within the network's 12 % limit" + moved
    if kind == "bump":
        return ("eased out" if num and abs(err_after) < abs(err_before) - 0.1 else "kept (a sag or crest longer than draping noise)")
    return ""


def write_survey(path, before, after, routes_before, routes_after, layer):
    """survey.md: every flagged site on the rideable edges (before: the survey of the graph as it was; after: as rebuilt)."""
    from collections import Counter

    from .geo import bng_to_wgs84
    after_by = {e["id"]: (e, r, s) for e, r, s in after}
    drawn = _drawn(layer)
    rows = []
    for e, r, sites in before:
        a_e = after_by.get(e["id"])
        for x in sites:
            a, b = x["a"], x["b"]
            m = min((a + b) // 2, len(r["xy"]) - 1)
            lat, lon = bng_to_wgs84(*r["xy"][m])
            err_after = ""
            if a_e is not None and len(a_e[1]["h"]) == len(r["h"]):
                err_after = round(site_error(dict(x), a_e[1]), 2)
            err_before = x["error"]
            if x["kind"] == "bridge" and fitted(r["xy"][a:b], modelled=True).any():
                err_before = err_after = "n/a"   # hand-fitted (bridges.SPANS): the DSM there sees towers, arches and lamps
            rows.append((abs(x["error"]) if isinstance(err_before, float) and x["error"] == x["error"] else 0, x["kind"], e["roadName"],
                         e["id"], round(r["s"][a]), round((b - a) * STEP_M), f"{lat:.5f},{lon:.5f}", x["src"], err_before, err_after,
                         _fix(x["kind"], r, a, b, err_after, drawn, err_before),
                         ", ".join(f"{k} {v}" for k, v in x.items() if k in ("side", "drop", "grade", "size", "over"))))
    rows.sort(key=lambda t: (t[1], -t[0]))
    count = Counter(t[1] for t in rows)
    lines = ["# Road structures survey, release 1.4", "",
             "Every rideable edge of `london_p1/graph.json` (all routes and the roam network) read against OSM and the EA 1 m LiDAR",
             "(`tools/worldbuild/worldbuild/road_structures.py`). Error: the game road's height less the reference (the deck's own DSM",
             "surface on a bridge, the DTM elsewhere; for a bump its size), metres, before and after the 1.4 fix. Location: WGS84 at the",
             "site's middle. Google views were used look-only to confirm what a structure is; nothing was traced or stored.", "",
             "## Counts by type", "", "| type | sites |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in sorted(count.items())]
    lines += ["", "## Structures written (road_structures.json)", "", "| layer | count |", "| --- | --- |"]
    for k, v in layer["counts"].items():
        lines += [f"| {kk} barrier metres | {vv} |" for kk, vv in v.items()] if isinstance(v, dict) else [f"| {k} | {v} |"]
    lines += ["", "## Climb and descent per route (m)", "", "| route | km | climb before | climb after | descent before | descent after |",
              "| --- | --- | --- | --- | --- | --- |"]
    cb, ca = climbs(*routes_before), climbs(*routes_after)
    for k in cb:
        if k in ca:
            lines.append(f"| {k} | {cb[k][0]} | {cb[k][1]} | {ca[k][1]} | {cb[k][2]} | {ca[k][2]} |")
    lines += ["", "## Sites", "", "| type | road | edge | at m | length m | location | source | error before | error after | fix | detail |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for t in rows:
        lines.append("| " + " | ".join(str(v) for v in t[1:]) + " |")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(area, out_dir, raw=None, survey_md=None, before=None):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    layer, grass = build_layer(area, out_dir, raw)
    p = out_dir / "road_structures.json"
    p.write_text(json.dumps(layer, separators=(",", ":")), encoding="utf-8")
    painted = paint_banks(out_dir, grass)
    print(f"wrote {p}: {p.stat().st_size} bytes, {layer['counts']}; {painted} bank cells painted grass")
    if survey_md:
        g_after = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))
        r_after = json.loads((out_dir / "routes.json").read_text(encoding="utf-8"))
        if before:
            g_before = json.loads((Path(before) / "before-graph.json").read_text(encoding="utf-8"))
            r_before = json.loads((Path(before) / "before-routes.json").read_text(encoding="utf-8"))
        else:
            g_before, r_before = g_after, r_after
        write_survey(survey_md, survey(area, out_dir, raw, g_before), survey(area, out_dir, raw, g_after),
                     (g_before, r_before), (g_after, r_after), layer)
        print(f"wrote {survey_md}")
    return layer


def main():
    ap = argparse.ArgumentParser(description="Write road_structures.json beside an area's graph.json (needs the cached OSM and LiDAR)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM and LiDAR cache folder (default tools/worldbuild/data/raw)")
    ap.add_argument("--survey", help="also write the survey (markdown) here")
    ap.add_argument("--before", help="a folder holding before-graph.json and before-routes.json for the survey's before columns")
    a = ap.parse_args()
    run(a.area, a.out, a.raw, a.survey, a.before)


if __name__ == "__main__":
    main()
