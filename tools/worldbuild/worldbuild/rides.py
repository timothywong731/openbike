"""Rides: routes given as control points (the owner's pins, lat/lon) and routed on bicycle-legal OSM ways, so a long route needs no
hand-written roads. Each ride is routed in turn on the ways' graph (A*, metres weighted by COST); the network's roads and the ways
earlier rides took cost less (NETWORK) and are ridden either way, as the game rides every centreline both ways, so rides share one
centreline where they share a street.

Oneway (unless a contraflow or `oneway:bicycle=no` opens it to cycles): a ride comes back on the centreline it went out on, so every
street it takes is ridden both ways whatever its signs say; oneway picks the carriageway and the way round a gyratory, so a leg against
its way costs CONTRA times as much and the router keeps to the legal way unless that is over CONTRA times as long (Richmond Hill is
one-way up: the ride goes down it rather than through the back streets).

A ride that ends away from its start comes back the way it went (lap): a loop at either end (Canary Wharf, Richmond Park) is ridden
once a lap, and the U-turns at the far end and at the start become `uTurn` nodes; where the network closes the ride sooner it closes
it as a loop (Wellington Arch to Buckingham Palace, back by Constitution Hill).

The legs no configured road rides are cut into new roads ("chains") wherever rides part, meet, end or touch a configured road; each
becomes a road for network.graph (`routed`: it joins the configured roads without moving them, and only at the OSM vertices it shares
with them, so a ride passing over or under a road never meets it). A chain shorter than network.MERGE_M end to end is dropped: its
ends are one node. Bridges along a chain are its decks: use measured Thames crowns or interpolate between the abutments (the DTM drops to the water).
"""
import heapq
import math
import re
import unicodedata
from collections import Counter, defaultdict

import numpy as np
from shapely.geometry import LineString, Point

from . import road_structures
from .bridges import fit_decks
from .geo import wgs84_to_bng
from .network import MAX_GRADE, BIKES_IN, MERGE_M, _key
from .roads import highway_width, underground

# Metres are weighted by highway class: cycle tracks first, then the main roads (London's trunk roads are its high streets and
# embankments, with cycle lanes), side streets only where they save a good way; service roads and shared paths where they must.
COST = {"cycleway": 0.8, "trunk": 1.0, "primary": 1.0, "secondary": 1.0, "tertiary": 1.05, "trunk_link": 1.1, "primary_link": 1.1,
        "secondary_link": 1.1, "tertiary_link": 1.1, "unclassified": 1.2, "residential": 1.3, "living_street": 1.5,
        "service": 1.8, "pedestrian": 1.6, "footway": 1.6, "path": 1.6, "bridleway": 1.8, "track": 2.0}
SHARED = {"pedestrian", "footway", "path", "bridleway", "track"}   # only where cycles are let in (bicycle=yes/designated/permissive)
UNPAVED = {"unpaved", "gravel", "fine_gravel", "compacted", "dirt", "earth", "ground", "grass", "mud", "sand", "woodchips"}
NETWORK = 0.5      # a leg the network already rides (configured road or earlier ride) costs this much, either way
AWAY = 10.0        # on a ride's way back, a leg it did not ride out costs this many times its weight
CONTRA = 2.0       # a leg against its way's oneway costs this many times its weight
ALT_M = 25.0       # a pin may take any snap vertex this much further than the nearest (on another way): the one the ride comes to
                   # first, so a pin on a dual carriageway takes the carriageway the ride is going along
SNAP_M = 150.0     # a pin snaps to the nearest street vertex this close (a hint names the street: then up to HINT_M)
HINT_M = 450.0
MIN_RUN_M = 30.0   # a chain's stretch of one street shorter than this stays with the stretch before it (no road for a junction's mouth)
MIN_W, MAX_W = 5.0, 12.0   # a chain's ribbon width: its main way's (OSM width, else its class's default) within these (at 4 m a
                           # sign at the kerb of a narrow street, Procter Street's, overhung the 1.9 m lane)


def cost(tags, allow=(), avoid=()):
    """Metre weight of a way for a cycle, or None where cycles may not ride. `allow`: names opened by the ride's config whatever
    their access tags (a commented exception: the owner named them); `avoid`: names the rides keep off."""
    hw = tags.get("highway", "")
    # Only this signed cycle tunnel has a model and a checked below-ground profile.
    if underground(tags) and not (tags.get("name") == "Castle Baynard Street" and tags.get("bicycle") == "designated"):
        return None
    if hw not in COST or tags.get("area") == "yes" or tags.get("indoor") == "yes" or tags.get("name") in avoid:
        return None
    if tags.get("name") in allow:
        return COST[hw]
    bike = tags.get("bicycle")
    if bike in ("no", "use_sidepath", "dismount", "private"):
        return None
    if tags.get("service") in ("driveway", "parking_aisle", "drive-through"):
        return None
    if bike not in BIKES_IN and (tags.get("access") in ("no", "private", "customers", "delivery", "permit")
                                 or tags.get("vehicle") in ("no", "private")):
        return None
    if hw in SHARED and bike not in BIKES_IN:
        return None
    return COST[hw] * (2.0 if tags.get("surface") in UNPAVED else 1.0)


def directions(tags, allow=()):
    """(forward, backward): which ways a cycle may ride the way, as drawn."""
    if tags.get("name") in allow:
        return True, True
    bike = tags.get("oneway:bicycle")
    if bike == "no":
        return True, True
    contra = any(v.startswith("opposite") for k, v in tags.items() if k == "cycleway" or re.fullmatch(r"cycleway:(left|right|both)", k)) \
        or any(v in ("no", "-1") for k, v in tags.items() if re.fullmatch(r"cycleway(:(left|right|both))?:oneway", k))
    ow = tags.get("oneway", "yes" if tags.get("junction") in ("roundabout", "circular") else "no")
    if bike in ("yes", "true", "1"):
        ow = "yes"
    if ow in ("yes", "true", "1"):
        return True, contra
    if ow == "-1":
        return contra, True
    return True, True


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "road"


class Router:
    """The ways' graph: vertices are OSM points (network._key), legs carry their weight and way id."""

    def __init__(self, lines, roads, allow=(), avoid=()):
        self.adj = defaultdict(dict)   # u -> v -> (weight, way id)
        self.xy, self.tags, self.way_of = {}, {}, {}
        self.legal = set()             # directed legs a cycle may ride as signed
        self.ways_at = defaultdict(set)
        self.street = set()            # vertices on a way that is not a footway, path or cycle crossing: where a bare pin snaps
        self.names = defaultdict(set)  # vertex -> names of its ways
        for t, p, i in lines:
            k = cost(t, allow, avoid)
            if k is None or len(p) < 2:
                continue
            fwd, bwd = directions(t, allow)
            self.tags[i] = t
            keys = [_key(q) for q in p]
            for q, u in zip(p, keys):
                self.xy[u] = tuple(map(float, q))
                self.ways_at[u].add(i)
                if t["highway"] not in SHARED and t.get("footway") != "crossing" and t.get("cycleway") != "crossing":
                    self.street.add(u)
                if t.get("name"):
                    self.names[u].add(t["name"])
            for u, v in zip(keys, keys[1:]):
                if u == v:
                    continue
                w = k * math.dist(self.xy[u], self.xy[v])
                self.way_of.setdefault(frozenset((u, v)), i)
                for a, b, ok in ((u, v, fwd), (v, u, bwd)):
                    if ok:
                        self.legal.add((a, b))
                    wa = w if ok else CONTRA * w
                    if wa < self.adj[a].get(b, (math.inf,))[0]:
                        self.adj[a][b] = (wa, i)
        self.net = {}   # directed leg (u, v) -> [(road id, dir)]
        for r in roads:
            self.add_road(r)

    def add_road(self, r):
        """A configured road's legs: ridden either way at NETWORK weight. Open roads: its chain of vertices; closed (smoothed) ones:
        the legs of its ways, dir +1 clockwise (the loop's way round)."""
        if r.get("closed"):
            loop = LineString(list(r["line"]) + [r["line"][0]])
            legs = []
            for (u, v), i in self.way_of.items():
                if i in r["ways"]:
                    u, v = tuple(sorted((u, v)))
                    tu, tv = loop.project(Point(self.xy[u])), loop.project(Point(self.xy[v]))
                    legs.append((u, v, 1 if (tv - tu) % loop.length < loop.length / 2 else -1))
        else:
            keys = [_key(q) for q in r["line"]]
            for q, u in zip(r["line"], keys):
                self.xy.setdefault(u, tuple(map(float, q)))
            legs = [(u, v, 1) for u, v in zip(keys, keys[1:]) if u != v]
        for u, v, d in legs:
            self._open(u, v)
            self.legal |= {(u, v), (v, u)}
            self.net.setdefault((u, v), []).append((r["id"], d))
            self.net.setdefault((v, u), []).append((r["id"], -d))

    def _open(self, u, v):
        w = NETWORK * math.dist(self.xy[u], self.xy[v])
        i = self.way_of.get(frozenset((u, v)))
        for a, b in ((u, v), (v, u)):
            if w < self.adj[a].get(b, (math.inf,))[0]:
                self.adj[a][b] = (w, i)

    def adopt(self, path):
        """Legs a ride took: later rides take them at network weight, either way."""
        for u, v in zip(path, path[1:]):
            self._open(u, v)

    def core(self):
        """The largest set of vertices each reachable from every other (Kosaraju): a pin never snaps to a fragment, such as a
        pavement cycle track whose links to the road are untagged footways."""
        order, seen = [], set()
        for s in self.adj:
            if s in seen:
                continue
            seen.add(s)
            stack = [(s, iter(self.adj[s]))]
            while stack:
                u, it = stack[-1]
                v = next(it, None)
                if v is None:
                    stack.pop()
                    order.append(u)
                elif v not in seen:
                    seen.add(v)
                    stack.append((v, iter(self.adj.get(v, ()))))
        back = defaultdict(list)
        for u, vs in self.adj.items():
            for v in vs:
                back[v].append(u)
        best, done = set(), set()
        for s in reversed(order):
            if s in done:
                continue
            comp, stack = {s}, [s]
            done.add(s)
            while stack:
                for v in back[stack.pop()]:
                    if v not in done:
                        done.add(v)
                        comp.add(v)
                        stack.append(v)
            best = max(best, comp, key=len)
        return best

    def snap(self, lat, lon, hint=None):
        """The vertices a pin may take: the nearest street vertex (on a way of the hint's name), then the nearest on each other way
        within ALT_M further."""
        p = np.array(wgs84_to_bng(lat, lon), float)
        if not hasattr(self, "_keys"):
            self._keys = sorted(self.core())
            self._pts = np.array([self.xy[u] for u in self._keys])
        d = np.hypot(*(self._pts - p).T)
        out, ways = [], set()
        limit = HINT_M if hint else SNAP_M
        for i in np.argsort(d):
            if d[i] > limit:
                break
            u = self._keys[i]
            if ((hint in self.names[u]) if hint else u in self.street) and not self.ways_at[u] <= ways:
                if not out:
                    limit = min(limit, d[i] + ALT_M)
                out.append(u)
                ways |= self.ways_at[u]
        if not out:
            raise ValueError(f"pin {lat}, {lon}: no {'way named ' + repr(hint) if hint else 'street'} within "
                             f"{HINT_M if hint else SNAP_M:.0f} m")
        return out

    def path(self, a, b, own=None):
        """Cheapest vertex path a -> b (A*: straight-line metres at the lowest weight never overestimate). With `own` (undirected
        legs), those cost their metres either way and every other leg AWAY times its weight: the way back of a ride."""
        goal = np.array(self.xy[b])
        low = 1.0 if own is not None else NETWORK
        h = lambda u: low * math.dist(self.xy[u], goal)
        dist, prev, heap = {a: 0.0}, {}, [(h(a), 0.0, a)]
        if own is not None:
            mine = defaultdict(dict)
            for u, v in own:
                m = math.dist(self.xy[u], self.xy[v])
                mine[u][v] = m
                mine[v][u] = m if (v, u) in self.legal else CONTRA * m
            step = lambda u: {**{v: AWAY * w for v, (w, _) in self.adj[u].items()}, **mine.get(u, {})}.items()
        else:
            step = lambda u: ((v, w) for v, (w, _) in self.adj[u].items())
        while heap:
            _, d, u = heapq.heappop(heap)
            if u == b:
                out = [b]
                while out[-1] != a:
                    out.append(prev[out[-1]])
                return out[::-1]
            if d > dist[u]:
                continue
            for v, w in step(u):
                if d + w < dist.get(v, math.inf):
                    dist[v], prev[v] = d + w, u
                    heapq.heappush(heap, (d + w + h(v), d + w, v))
        raise ValueError(f"no way from {self.xy[a]} to {self.xy[b]}")

    def cost(self, path):
        return sum(self.adj[u][v][0] for u, v in zip(path, path[1:]))

    def route(self, pins):
        """The vertex path through the pins ([lat, lon] or [lat, lon, street name]), each taking the snap vertex the ride reaches
        cheapest, a step straight back cut out (a pin off the line is passed at the nearest point the path comes to it)."""
        out = self.snap(*pins[0][:2], pins[0][2] if len(pins[0]) > 2 else None)[:1]
        for p in pins[1:]:
            a = out[-1]
            legs = [self.path(a, b) if a != b else [a] for b in self.snap(*p[:2], p[2] if len(p) > 2 else None)]
            for v in min(legs, key=self.cost)[1:]:
                if len(out) > 1 and v == out[-2]:
                    out.pop()
                else:
                    out.append(v)
        return out


def lap(outbound, router):
    """The ride's closed vertex sequence (first == last): the outbound, then the way back to its start over its own legs (either
    way), any other leg costing AWAY times as much: so it retraces its way and turns at its end, unless a short link closes a loop at
    its end (a roundabout) or the network closes it outright (Constitution Hill from Buckingham Palace to Wellington Arch)."""
    if outbound[0] == outbound[-1]:
        return outbound
    back = router.path(outbound[-1], outbound[0], own=set(zip(outbound, outbound[1:])))
    return outbound + back[1:]


def uturns(seq):
    """Vertices of a closed sequence where it turns straight back."""
    s = seq[:-1]
    return [s[i] for i in range(len(s)) if s[i - 1] == s[(i + 1) % len(s)]]


class Plan:
    """roads: the new chains as network.graph roads; laps: per ride (cfg, [(road id, dir, from xy, to xy)]); uturns: [(e, n)];
    tracks: per ride its lap's points and, per leg, whether it is a bridge (heights() profiles them)."""

    def __init__(self, roads, laps, uturns, paths, tracks=()):
        self.roads, self.laps, self.uturns, self.paths, self.tracks = roads, laps, uturns, paths, list(tracks)


def plan(rides, lines, roads, allow=()):
    """rides: [{id, name, pins: [[lat, lon(, street)]], allow, avoid}]; lines: (tags, [(e, n)], way id) highways; roads: network.centrelines.
    -> Plan."""
    router = Router(lines, roads, set(allow) | {n for rc in rides for n in rc.get("allow", [])}, {n for rc in rides for n in rc.get("avoid", [])})
    laps, paths = [], {}
    for rc in rides:
        out = router.route(rc["pins"])
        router.adopt(out)
        seq = lap(out, router)
        router.adopt(seq)
        laps.append((rc, seq))
        paths[rc["id"]] = out
    return _decompose(router, laps, roads, paths)


def by_street(router, c):
    """Chain c cut where its street's name changes, so each road is one street (the junction prompt and the map name it): an
    unnamed leg takes its neighbours' name, and a run shorter than MIN_RUN_M joins the run before it."""
    xy = router.xy
    names = [router.tags[router.way_of[frozenset(ab)]].get("name") for ab in zip(c, c[1:])]
    for order in (range(len(names)), range(len(names) - 1, -1, -1)):   # fill the gaps forwards, then the leading ones backwards
        last = None
        for j in order:
            names[j] = names[j] or last
            last = names[j]
    runs = []   # [first leg, last leg, name]
    for j, n in enumerate(names):
        if runs and runs[-1][2] == n:
            runs[-1][1] = j
        else:
            runs.append([j, j, n])
    merged = []   # [first leg, last leg, metres]
    for a, b, _ in runs:
        m = sum(math.dist(xy[c[j]], xy[c[j + 1]]) for j in range(a, b + 1))
        if merged and (m < MIN_RUN_M or merged[-1][2] < MIN_RUN_M):
            merged[-1][1:] = [b, merged[-1][2] + m]
        else:
            merged.append([a, b, m])
    return [c[a:b + 2] for a, b, _ in merged]


def _decompose(router, laps, roads, paths):
    net, xy = router.net, router.xy
    on_net = {u for (u, v) in net for u in (u, v)}
    turn = {u for _, seq in laps for u in uturns(seq)}
    new = defaultdict(set)
    for _, seq in laps:
        for u, v in zip(seq, seq[1:]):
            if (u, v) not in net:
                new[u].add(v)
                new[v].add(u)
    split = {u for u in new if len(new[u]) != 2 or u in on_net or u in turn} | {seq[0] for _, seq in laps}
    raw, seen = [], set()
    def walk(a, b):
        c = [a, b]
        while c[-1] not in split:
            c.append(next(w for w in new[c[-1]] if w != c[-2]))
        return c
    for u in sorted(split & set(new)):
        for v in sorted(new[u]):
            if frozenset((u, v)) not in seen:
                c = walk(u, v)
                seen.update(frozenset(ab) for ab in zip(c, c[1:]))
                m = len(c) // 2
                raw += [c[:m + 1], c[m:]] if c[0] == c[-1] else [c]   # a ring from one junction: two roads, so each has two ends
    if any(frozenset((u, v)) not in seen for u in new for v in new[u]):
        raise ValueError("a ride's new legs form a ring touching nothing: give it a pin on the network")
    chains, of = [], {}   # chain vertex lists, each one street; undirected leg -> (chain index, position)
    for c in raw:
        for part in by_street(router, c):
            for j, (a, b) in enumerate(zip(part, part[1:])):
                of[frozenset((a, b))] = (len(chains), j)
            chains.append(part)

    # each lap as pieces: (road or chain, dir, from vertex, to vertex)
    pieces = []
    for rc, seq in laps:
        ps, i = [], 0
        while i < len(seq) - 1:
            u, v = seq[i], seq[i + 1]
            if (u, v) in net:
                cands = net[(u, v)]
                prev = ps[-1] if ps and not isinstance(ps[-1][0], int) else None
                rid, d = next((c for c in cands if prev and c == prev[:2]), cands[0])
                if prev and (rid, d) == prev[:2] and prev[3] == u:
                    ps[-1] = (rid, d, prev[2], v)
                else:
                    ps.append((rid, d, u, v))
                i += 1
            else:
                k, j = of[frozenset((u, v))]
                c = chains[k]
                d = 1 if c[j] == u else -1
                end = c[-1] if d == 1 else c[0]
                n = len(c) - 1
                if seq[i:i + n + 1] != (c if d == 1 else c[::-1]):
                    raise ValueError(f"ride {rc['id']}: leaves a chain mid-way at {xy[u]}")
                ps.append((k, d, u, end))
                i += n
        pieces.append((rc, ps))

    # chains -> roads
    taken = {r["id"] for r in roads}
    named = {}
    for k, c in enumerate(chains):
        ways = [router.way_of[frozenset((a, b))] for a, b in zip(c, c[1:])]
        lens = [math.dist(xy[a], xy[b]) for a, b in zip(c, c[1:])]
        by_name = Counter()
        for w, l in zip(ways, lens):
            if router.tags[w].get("name"):
                by_name[router.tags[w]["name"]] += l
        named[k] = by_name.most_common(1)[0][0] if by_name else None
    for _, ps in pieces:   # an unnamed chain (a crossing, a link) takes the name of the street it leads on from
        for j, (k, d, a, b) in enumerate(ps):
            if isinstance(k, int) and named.get(k) is None:
                for other in (ps[j - 1], ps[(j + 1) % len(ps)]):
                    o = other[0]
                    name = named.get(o) if isinstance(o, int) else next((r["name"] for r in roads if r["id"] == o), None)
                    if name:
                        named[k] = name
                        break
    new_roads, ids = [], {}
    for k, c in enumerate(chains):
        if math.dist(xy[c[0]], xy[c[-1]]) <= MERGE_M and c[0] != c[-1]:
            continue   # its ends are one node
        legs = [(router.way_of[frozenset((a, b))], math.dist(xy[a], xy[b])) for a, b in zip(c, c[1:])]
        tags = [router.tags[w] for w, _ in legs]
        main = Counter()
        for (w, l), t in zip(legs, tags):
            main[w] += l
        lead = router.tags[main.most_common(1)[0][0]]
        name = named[k] or "Cycle track"
        rid = base = slug(name)
        for s in "bcdefghijklmnopqrstuvwxyz":
            if rid not in taken:
                break
            rid = f"{base}-{s}"
        taken.add(rid)
        ids[k] = rid
        decks = [LineString([xy[a], xy[b]]) for (a, b), t in zip(zip(c, c[1:]), tags)
                 if t.get("bridge", "no") not in ("no", "building_passage")]
        new_roads.append({
            "id": rid, "name": name, "osm_names": sorted({t["name"] for t in tags if t.get("name")}) or [""],
            "line": [xy[u] for u in c], "ways": {w for w, _ in legs}, "routed": True,
            "highways": sorted({t["highway"] for t in tags}),
            "width_m": float(min(MAX_W, max(MIN_W, highway_width(lead)))),
            "cars": any(t["highway"] not in SHARED | {"cycleway"} and t.get("motor_vehicle") != "no" for t in tags),
            "parking": "tagged", "decks": decks,
        })
    laps_out = []
    for rc, ps in pieces:
        laps_out.append((rc, [(ids[k] if isinstance(k, int) else k, d, xy[a], xy[b]) for k, d, a, b in ps
                              if not isinstance(k, int) or k in ids]))
    bridge = lambda u, v: router.tags.get(router.way_of.get(frozenset((u, v))), {}).get("bridge", "no") not in ("no", "building_passage")
    tracks = [([xy[u] for u in seq], [bridge(u, v) for u, v in zip(seq, seq[1:])]) for _, seq in laps]
    return Plan(new_roads, laps_out, [xy[u] for u in sorted(turn)], {k: [xy[u] for u in p] for k, p in paths.items()}, tracks)


LOOK_M = 120.0   # a bridge's end on lower ground (an approach viaduct the DTM removes too) takes the highest ground this far on,
RISE_M = 1.0     # if it is this much higher


def limit(h, ds, grade=MAX_GRADE):
    """h with no slope over grade: the mean of the highest profile under h and the lowest over it, each sloped at most grade."""
    lo, hi, step = np.array(h, float), np.array(h, float), grade * ds
    for i in range(1, len(h)):
        lo[i], hi[i] = min(lo[i], lo[i - 1] + step), max(hi[i], hi[i - 1] - step)
    for i in range(len(h) - 2, -1, -1):
        lo[i], hi[i] = min(lo[i], lo[i + 1] + step), max(hi[i], hi[i + 1] - step)
    return (lo + hi) / 2


def profile(track, legs, dtm_sample, dsm_sample=None):
    """A ride's heights along its lap (track: points; legs: bridge flags per leg): the DTM, except along bridges, which use DSM profiles or run straight
    from abutment to abutment (an abutment lower than the ground within LOOK_M beyond it is on an untagged approach viaduct: the
    deck runs on to that ground). -> (cumulative metres at each track point, sample metres, heights)."""
    from .elevation import smooth
    xy = np.asarray(track, float)
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
    s = np.arange(0.0, cum[-1] + 1e-9, 2.0)
    pts = np.column_stack([np.interp(s, cum, xy[:, 0]), np.interp(s, cum, xy[:, 1])])
    leg = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(legs) - 1)
    deck = np.asarray(legs, bool)[leg]
    h = np.asarray(dtm_sample(pts), float)
    look = int(LOOK_M / 2.0)
    d = np.diff(np.concatenate([[0], deck.astype(int), [0]]))
    for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):   # deck runs [a, b)
        before, after = h[max(0, a - 1 - look):a][::-1], h[b:b + look + 1]
        if a > 0 and np.isfinite(before).any() and np.nanmax(before) - before[0] > RISE_M:
            deck[a - 1 - int(np.nanargmax(before)) + 1:a] = True
        if b < len(h) and np.isfinite(after).any() and np.nanmax(after) - after[0] > RISE_M:
            deck[b:b + int(np.nanargmax(after))] = True
    raw = h.copy()
    h[deck] = np.nan
    bad = np.isnan(h)
    if bad.all():
        raise ValueError("no DTM along a ride")
    h[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), h[~bad])
    h = np.where(deck & (raw > h), raw, h)   # where the DTM keeps an approach span as ground (Kew Bridge's south end), the deck rides on it
    fit_decks(pts, deck, h)
    h = smooth(h, 2.0, 15.0, closed=False)
    if dsm_sample is not None:   # 1.4: LiDAR decks the DTM filtered out, and draping noise (road_structures.refine)
        h, _ = road_structures.refine(h, raw, road_structures.across(dsm_sample, pts), road_structures.fitted(pts))
    return cum, s, limit(h, 2.0)


def heights(plan, dtm_sample, dsm_sample=None):
    """{routed road id: heights(points along its line) -> its heights}, from the rides' lap profiles (its first ride's)."""
    at = {}   # leg -> (track index, position)
    profiles = []
    for t, (track, legs) in enumerate(plan.tracks):
        profiles.append(profile(track, legs, dtm_sample, dsm_sample))
        for i, (u, v) in enumerate(zip(track, track[1:])):
            at.setdefault((tuple(u), tuple(v)), (t, i))
    out = {}
    for r in plan.roads:
        line = [tuple(p) for p in r["line"]]
        if (line[0], line[1]) in at:
            t, i = at[(line[0], line[1])]
            vs = i + np.arange(len(line))
        else:
            t, i = at[(line[1], line[0])]
            vs = i + 1 - np.arange(len(line))
        cum, s, h = profiles[t]
        own = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.asarray(line), axis=0).T))])
        def f(pts, own=own, ts=cum[vs], s=s, h=h):
            p = np.asarray(pts, float)
            q = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]) * own[-1] / max(1e-9, np.hypot(*np.diff(p, axis=0).T).sum())
            return np.interp(np.interp(q, own, ts), s, h)
        out[r["id"]] = f
    return out


def routes(plan, nodes, edges):
    """The rides' routes.json entries from the built graph: each piece follows its road's edges from the node nearest where it
    starts to the node nearest where it ends (once round, for a piece that ends where it starts)."""
    from .network import check_route
    pos = {n["id"]: (n["e"], n["n"]) for n in nodes}
    by_road = defaultdict(list)
    for e in edges:
        by_road[e["_road"]].append(e)
    near = lambda road, p: min({x for e in by_road[road] for x in (e["from"], e["to"])}, key=lambda k: math.dist(pos[k], p))
    by = {e["id"]: e for e in edges}
    out = []
    for rc, ps in plan.laps:
        ps = [x for x in ps if by_road[x[0]]]   # a road whose ends took one node has no edge: the ride passes that node
        cur, segs = near(ps[0][0], ps[0][2]), []
        for road, d, a, b in ps:
            if near(road, a) != cur:
                raise ValueError(f"ride {rc['id']}: {road} does not start at node {cur} {pos[cur]}")
            goal = near(road, b)
            if goal == cur and a != b:
                continue   # a piece within one node
            for _ in range(len(by_road[road])):
                e = next((e for e in by_road[road] if (e["from"] if d == 1 else e["to"]) == cur), None)
                if e is None:
                    raise ValueError(f"ride {rc['id']}: {road} does not leave node {cur} {pos[cur]} in dir {d}")
                segs.append({"edge": e["id"], "dir": d})
                cur = e["to"] if d == 1 else e["from"]
                if cur == goal:
                    break
            else:
                raise ValueError(f"ride {rc['id']}: {road} never reaches node {goal} {pos[goal]}")
        r = {"id": rc["id"], "name": rc["name"], "segments": segs,
             "lengthM": round(sum(by[s["edge"]]["lengthM"] for s in segs), 2), "loop": True}
        check_route(r, nodes, edges)
        out.append(r)
    return out
