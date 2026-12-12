"""Road network for [network] areas: each configured road is a chain of its OSM ways, the roads are joined where they meet,
and the result is a graph of nodes (junctions, road ends) and edges (road between two nodes) with heights and lat/lon.
Turns are only possible at nodes, so a road is split only where another configured road meets it."""
import heapq
import math

import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union

from .geo import bng_to_wgs84
from .roads import chain_loop, orient_clockwise, resample, signed_area, smooth_loop, start_near  # noqa: F401 (test_network reads network.signed_area)

SNAP_M = 25.0     # an open road's end this close to another road joins it there
MERGE_M = 8.0     # junction points this close are one node
GAP_M = 8.0       # an OSM way ending this close to another way is joined to it (crossings and cycle tracks often leave gaps)
STEP_M = 2.0
RAMP_M = 30.0     # height steps between roads at a node are ramped in over this distance
EASE_PTS = 5      # open edges are eased by a moving average of +-5 points (10 m), twice, ends pinned: no kinks in the camera
MAX_ENDS = 4      # the junction prompt offers left/straight/right/back: a crossroads at most
BIKES_IN = {"yes", "designated", "permissive"}   # bicycle=* values that open an access=no way to riders


def _key(p):
    return round(p[0], 2), round(p[1], 2)


def _path(ways, a, b):
    """Shortest chain of OSM ways (ridden either way, so oneway is ignored) from the vertex nearest a to the one nearest b."""
    adj = {}

    def link(u, v, w):
        adj.setdefault(u, []).append((v, w))
        adj.setdefault(v, []).append((u, w))

    for p in ways:
        for u, v in zip(p, p[1:]):
            link(_key(u), _key(v), math.dist(u, v))
    verts = list(adj)
    xy = np.array(verts)
    for p in ways:
        for u in (_key(p[0]), _key(p[-1])):
            d = np.hypot(*(xy - u).T)
            for j in np.flatnonzero((d > 0) & (d <= GAP_M)):
                link(u, verts[j], float(d[j]))
    src = verts[int(np.argmin(np.hypot(*(xy - a).T)))]
    dst = verts[int(np.argmin(np.hypot(*(xy - b).T)))]
    dist, prev, heap = {src: 0.0}, {}, [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == dst:
            break
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist.get(v, math.inf):
                dist[v], prev[v] = d + w, u
                heapq.heappush(heap, (d + w, v))
    if dst not in dist:
        raise ValueError("ways are not connected")
    out = [dst]
    while out[-1] != src:
        out.append(prev[out[-1]])
    return out[::-1]


def centrelines(lines, roads):
    """lines: (tags, [(e, n)], way_id) highways. -> one dict per configured road with its centreline `line` and the `ways` used.
    Closed roads are the largest face of their ways, smoothed and clockwise (M1's loop); open roads are the shortest
    chain of their ways between the `from` and `to` points. Ways closed to all traffic (access=no, bicycles not let in) are
    never ridden."""
    out = []
    for rc in roads:
        names = set(rc["osm_names"])
        hw = set(rc.get("highways", []))
        ways = [(p, i) for t, p, i in lines if t.get("name", "") in names and (not hw or t["highway"] in hw) and len(p) >= 2
                and (t.get("access") != "no" or t.get("bicycle") in BIKES_IN)]
        if not ways:
            raise ValueError(f"road {rc['id']}: no OSM ways named {sorted(names)}")
        try:
            if rc.get("closed"):
                line = orient_clockwise(smooth_loop(chain_loop([p for p, _ in ways])))
                a = np.asarray(line + line[:1])
                perim = float(np.hypot(*np.diff(a, axis=0).T).sum())
                lo, hi = rc.get("length_m", [0, 1e9])
                if not lo <= perim <= hi:
                    raise ValueError(f"loop perimeter {perim:.0f} m outside {lo}-{hi} m; wrong OSM face chosen")
            else:
                line = _path([p for p, _ in ways], rc["from"], rc["to"])
        except ValueError as e:
            raise ValueError(f"road {rc['id']}: {e}") from None
        legs = {frozenset(uv) for uv in zip(line, line[1:])}
        used = {i for p, i in ways if rc.get("closed") or any(frozenset((_key(u), _key(v))) in legs for u, v in zip(p, p[1:]))}
        r = {**rc, "line": [tuple(map(float, p)) for p in line], "ways": used}
        if rc.get("start_near_osm_name"):   # M1's loop start, so a route can start exactly where M1's did
            r["start_pt"] = start_near(resample(line, STEP_M, closed=True),
                                       [q for t, p, _ in lines if t.get("name") == rc["start_near_osm_name"] for q in p])[0]
        out.append(r)
    return out


def side_streets(lines, roads, duplicate_m):
    """The ways no road rides, less each road's own other carriageway or slip pieces: a way named like a road and lying
    wholly within duplicate_m of it. A road with `side_carriageways` (a cycle track named like the car road beside it, as
    on Constitution Hill) lets same-name ways of other highway classes stay side streets, so the car road is drawn."""
    used = set().union(*(r["ways"] for r in roads))
    zones = {}
    def own(t, p):
        rs = frozenset(r["id"] for r in roads if t.get("name", "") in r["osm_names"]
                       and not (r.get("side_carriageways") and t["highway"] not in r.get("highways", [])))
        if not rs:
            return False
        if rs not in zones:
            zones[rs] = unary_union([LineString(r["line"]) for r in roads if r["id"] in rs]).buffer(duplicate_m)
        return zones[rs].contains(LineString(p))
    return [(t, p, i) for t, p, i in lines if i not in used and not (t.get("name") and own(t, p))]


def alongside(lines, roads):
    """The car road a `side_carriageways` track is named after (its same-name ways of other highway classes), beside the
    track or carrying on round from it (Queen's Gardens round the Victoria Memorial): an open road, never a closed side
    street, so no junction barrier closes it where its ways split or leave the track.
    ponytail: matches by exact OSM name anywhere in the area, with no distance check; fine while the only such names
    (Constitution Hill, Queens Gardens) are unique in london_p1. Add a distance cap if a repeated name ever appears."""
    car = [(set(r["osm_names"]), set(r.get("highways", []))) for r in roads if r.get("side_carriageways")]
    return {i for t, _, i in lines if any(t.get("name", "") in n and t["highway"] not in h for n, h in car)}


def _ease(pts, h, radius=EASE_PTS):
    """Moving average (twice) of an open polyline, mirrored through each end so the ends stay pinned yet the metres next
    to them are eased too; resampled back to 2 m."""
    a = np.asarray(pts, dtype=float)
    k = min(radius, len(a) - 1)
    for _ in range(2):
        m = np.vstack([2 * a[0] - a[k:0:-1], a, 2 * a[-1] - a[-2:-k - 2:-1]])
        c = np.vstack([[0.0, 0.0], np.cumsum(m, axis=0)])
        a = (c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    out = resample([tuple(p) for p in a], STEP_M, closed=False)
    t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.asarray(out), axis=0).T))])
    return out, np.interp(t * s[-1] / t[-1], s, h)


def graph(roads, heights):
    """roads: centrelines(); heights(pts, closed, fill_m) -> smoothed heights along pts. -> (nodes, edges) as graph.json
    writes them."""
    roads = [dict(r) for r in roads]   # ends are trimmed/extended below; the caller's centrelines stay as they were
    nodes, cuts = [], {r["id"]: [] for r in roads}

    def node_at(p):
        for k, q in enumerate(nodes):
            if math.dist(p, q) <= MERGE_M:
                return k
        nodes.append(tuple(p))
        return len(nodes) - 1

    # 1. open road ends join the nearest other road within SNAP_M (at its end, if that is near), else are dead ends
    for r in roads:
        if r.get("closed"):
            continue
        for at_start in (True, False):
            p = r["line"][0] if at_start else r["line"][-1]
            best = None
            for s in roads:
                if s is r:
                    continue
                g = LineString(s["line"] + ([s["line"][0]] if s.get("closed") else []))
                d = g.distance(Point(p))
                if d <= SNAP_M and (best is None or d < best[0]):
                    q = g.interpolate(g.project(Point(p))).coords[0]
                    if not s.get("closed"):   # near the other road's end: join at the end, never leave a stub beyond it
                        end = min((s["line"][0], s["line"][-1]), key=lambda c: math.dist(c, q))
                        q = end if math.dist(end, q) <= SNAP_M else q
                    best = (d, q, s)
            k = node_at(best[1] if best else p)
            q, g = nodes[k], LineString(r["line"])
            t = g.project(Point(q))   # trim an overshoot past the junction, then end exactly on the node
            r["line"] = [q] + list(substring(g, t, g.length).coords)[1:] if at_start else list(substring(g, 0, t).coords)[:-1] + [q]
            if len(r["line"]) < 2:
                raise ValueError(f"road {r['id']}: nothing left after joining at {tuple(round(c) for c in q)}")
            cuts[r["id"]].append(k)
            if best:
                cuts[best[2]["id"]].append(k)
    # 2. roads crossing one another
    for i, r in enumerate(roads):
        for s in roads[i + 1:]:
            x = LineString(r["line"]).intersection(LineString(s["line"]))
            pts = [g.coords[0] for g in getattr(x, "geoms", [x]) if g.geom_type == "Point"]
            for p in pts:
                k = node_at(p)
                cuts[r["id"]].append(k)
                cuts[s["id"]].append(k)
    # A branch on a continuous drive must not change the existing lap's sampling, bends or gradients.
    # Smooth the whole drive first, then join the branch to the nearest sample at the drive's height.
    through, pinned = {}, {}
    for r in roads:
        if not r.get("smooth_through"):
            continue
        base = resample(r["line"], STEP_M, closed=False)
        pts, h = _ease(base, heights(base, False, r.get("fill_m", 0.0)))
        pts[0], pts[-1] = base[0], base[-1]
        xy = np.asarray(pts)
        hits = sorted((int(np.argmin(np.hypot(*(xy - nodes[k]).T))), k) for k in set(cuts[r["id"]]))
        if (r.get("closed") or len(hits) < 2 or hits[0][0] != 0 or hits[-1][0] != len(pts) - 1
                or len({i for i, _ in hits}) != len(hits)):
            raise ValueError(f"road {r['id']}: smooth_through needs an open road with distinct endpoints")
        for i, k in hits[1:-1]:
            nodes[k], pinned[k] = pts[i], float(h[i])
        through[r["id"]] = (pts, h, hits)

    # An added branch should not resample an existing lap. Split its original
    # pieces at the nearest 2 m samples instead. Run the closed roads first so
    # the branch ends inherit the pinned positions before they are resampled.
    fixed = {k for r in roads if not r.get("branch") and not r.get("closed") for k in cuts[r["id"]]}
    branches = {k for r in roads if r.get("branch") for k in cuts[r["id"]]} - fixed
    # 3. split each road at its nodes
    raw = []
    for r in sorted(roads, key=lambda r: bool(r.get("branch"))):
        if r["id"] in through:
            pts, h, hits = through[r["id"]]
            for j, ((a, ka), (b, kb)) in enumerate(zip(hits, hits[1:])):
                eid = r["id"] if len(hits) == 2 else f"{r['id']}-{j + 1}"
                raw.append({"id": eid, "road": r, "from": ka, "to": kb, "xy": pts[a:b + 1], "h": h[a:b + 1]})
            continue
        closed = bool(r.get("closed"))
        first = None
        if closed and (r.get("start_pt") or not cuts[r["id"]]):   # a pass-through node at M1's start, or anywhere if unjoined
            first = node_at(r.get("start_pt") or r["line"][0])
            cuts[r["id"]].append(first)
        line = LineString(r["line"] + ([r["line"][0]] if closed else []))
        extra = set(cuts[r["id"]]) & branches if closed else set()
        at = sorted({(round(line.project(Point(nodes[k])), 3), k) for k in set(cuts[r["id"]]) - extra})
        if closed:   # restart the ring at its start node (else its first), so every piece runs node to node
            t0, k0 = next((t, k) for t, k in at if first is None or k == first)
            line = LineString(list(substring(line, t0, line.length).coords) + list(substring(line, 0, t0).coords)[1:])
            at = sorted((round((t - t0) % line.length, 3), k) for t, k in at) + [(round(line.length, 3), k0)]
        base = resample(list(line.coords), STEP_M, closed=False)
        hb = np.asarray(heights(base[:-1] if closed else base, closed, r.get("fill_m", 0.0)), dtype=float)
        hb = np.append(hb, hb[0]) if closed else hb
        cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.asarray(base), axis=0).T))])
        pieces = [(a, b) for a, b in zip(at, at[1:]) if b[0] - a[0] > 0.5]
        index = 0
        for (ta, ka), (tb, kb) in pieces:
            pts = resample(list(substring(line, ta, tb).coords), STEP_M, closed=False)
            pts[0], pts[-1] = nodes[ka], nodes[kb]
            d = ta + np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.asarray(pts), axis=0).T))])
            h = np.interp(d, cum, hb)
            if not closed:   # closed roads are already M1's smoothed loop
                pts, h = _ease(pts, h, r.get("ease_points", EASE_PTS))
                pts[0], pts[-1] = nodes[ka], nodes[kb]
            hits = [(0, ka), (len(pts)-1, kb)]
            for k in extra:
                if ta < line.project(Point(nodes[k])) < tb:
                    i = int(np.argmin(np.hypot(*(np.asarray(pts) - nodes[k]).T)))
                    nodes[k], pinned[k] = pts[i], float(h[i])
                    hits.append((i, k))
            hits.sort()
            for (a, start), (b, end) in zip(hits, hits[1:]):
                index += 1
                eid = r["id"] if len(pieces) + len(extra) == 1 else f"{r['id']}-{index}"
                raw.append({"id": eid, "road": r, "from": start, "to": end, "xy": pts[a:b+1], "h": h[a:b+1]})
    # 4. node heights: mean of the road ends meeting there, ramped into each edge
    ends = {}
    for e in raw:
        ends.setdefault(e["from"], []).append(e["h"][0])
        ends.setdefault(e["to"], []).append(e["h"][-1])
    over = [k for k, v in ends.items() if len(v) > MAX_ENDS]
    if over:
        raise ValueError(f"nodes at {[tuple(round(c) for c in nodes[k]) for k in over]} join more than {MAX_ENDS} road ends; "
                         f"a junction takes at most 4 (split it or drop a road)")
    nh = {k: float(np.mean(v)) for k, v in ends.items()}
    for k in fixed:
        if any(e["road"].get("branch") and k in (e["from"], e["to"]) for e in raw):
            nh[k] = float(np.mean([e["h"][i] for e in raw if not e["road"].get("branch")
                                   for i, node in [(0, e["from"]), (-1, e["to"])] if node == k]))
    nh.update(pinned)
    order = sorted(nh, key=lambda k: min(i for i, e in enumerate(raw) if k in (e["from"], e["to"])))
    nid = {k: f"n{i + 1}" for i, k in enumerate(order)}
    out_nodes = []
    for k in order:
        lat, lon = bng_to_wgs84(*nodes[k])
        out_nodes.append({"id": nid[k], "e": round(nodes[k][0], 2), "n": round(nodes[k][1], 2), "h": round(nh[k], 3),
                          "lat": round(float(lat), 7), "lon": round(float(lon), 7)})
    edges = []
    for e in raw:
        a = np.asarray(e["xy"])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
        ramp = min(e["road"].get("ramp_m", RAMP_M), s[-1] / 2)
        h = e["h"] + (nh[e["from"]] - e["h"][0]) * np.clip(1 - s / ramp, 0, 1) + (nh[e["to"]] - e["h"][-1]) * np.clip(1 - (s[-1] - s) / ramp, 0, 1)
        lat, lon = bng_to_wgs84(a[:, 0], a[:, 1])
        pts = [{"e": round(float(x), 2), "n": round(float(y), 2), "h": round(float(z), 3), "lat": round(float(la), 7), "lon": round(float(lo), 7)}
               for (x, y), z, la, lo in zip(a, h, lat, lon)]
        length = sum(math.hypot(q["e"] - p["e"], q["n"] - p["n"]) for p, q in zip(pts, pts[1:]))
        edges.append({"id": e["id"], "roadName": e["road"]["name"], "from": nid[e["from"]], "to": nid[e["to"]],
                      "points": pts, "lengthM": round(length, 2), "widthM": e["road"]["width_m"],
                      "cars": e["road"].get("cars", set(e["road"].get("highways", [])) != {"cycleway"}), "_road": e["road"]["id"]})
    return out_nodes, edges


def _nearest_node(nodes, p):
    return min(nodes, key=lambda n: math.dist((n["e"], n["n"]), p))["id"]


def mark_uturns(nodes, pts):
    """Marks the node at each point (within SNAP_M) `uTurn`: riders may turn back there, so an out-and-back route closes."""
    for p in pts:
        n = min(nodes, key=lambda n: math.dist((n["e"], n["n"]), p))
        if math.dist((n["e"], n["n"]), p) > SNAP_M:
            raise ValueError(f"uturn at {tuple(round(c) for c in p)}: no node within {SNAP_M:.0f} m")
        n["uTurn"] = True


def routes(cfg, nodes, edges):
    """cfg routes: {id, name, start: [e, n], segments: [{road, dir}]}. Each step follows its road's edges in `dir` from the
    current node until the next step's road leaves from there (the last step: until back at the start node)."""
    out = []
    for rc in cfg:
        start = cur = _nearest_node(nodes, rc["start"])
        segs, steps = [], rc["segments"]
        for i, st in enumerate(steps):
            last = i == len(steps) - 1
            nxt = steps[(i + 1) % len(steps)]
            for _ in range(len(edges) + 1):
                e = next((e for e in edges if e["_road"] == st["road"] and (e["from"] if st["dir"] == 1 else e["to"]) == cur), None)
                if e is None:
                    raise ValueError(f"route {rc['id']}: road {st['road']} does not leave node {cur} in dir {st['dir']}")
                segs.append({"edge": e["id"], "dir": st["dir"]})
                cur = e["to"] if st["dir"] == 1 else e["from"]
                if (cur == start) if last else any(f["_road"] == nxt["road"] and (f["from"] if nxt["dir"] == 1 else f["to"]) == cur for f in edges):
                    break
            else:
                raise ValueError(f"route {rc['id']}: road {st['road']} never reaches the next road")
        by = {e["id"]: e for e in edges}
        r = {"id": rc["id"], "name": rc["name"], "segments": segs,
             "lengthM": round(sum(by[s["edge"]]["lengthM"] for s in segs), 2), "loop": True}
        check_route(r, nodes, edges)
        out.append(r)
    return out


def check_route(route, nodes, edges):
    """As Core's RoadGraph: each step leaves the node the previous one reached, and never straight back except at a dead
    end or a node marked uTurn. Raises ValueError."""
    by = {e["id"]: e for e in edges}
    count = {}
    for e in edges:
        count[e["from"]] = count.get(e["from"], 0) + 1
        count[e["to"]] = count.get(e["to"], 0) + 1
    uturn = {n["id"] for n in nodes if n.get("uTurn")}
    segs = route["segments"]
    for i, s in enumerate(segs):
        t = segs[(i + 1) % len(segs)]
        a, b = by[s["edge"]], by[t["edge"]]
        node = a["to"] if s["dir"] == 1 else a["from"]
        if node != (b["from"] if t["dir"] == 1 else b["to"]):
            raise ValueError(f"route {route['id']}: {s['edge']} -> {t['edge']} do not meet at {node}")
        if a["id"] == b["id"] and s["dir"] == -t["dir"] and count[node] > 1 and node not in uturn:
            raise ValueError(f"route {route['id']}: U-turn on {a['id']} at junction {node}")
