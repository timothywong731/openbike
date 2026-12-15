"""Street furniture for the game: street_furniture.json beside graph.json (D P1, read by OpenBike.Core.World.StreetFurnitureData).

OSM's own points, never invented: post boxes (amenity=post_box), bus stops (highway=bus_stop, shelter=yes), cycle parking and hire
docking stations (amenity=bicycle_parking / bicycle_rental, their capacity; areas by their centre) and the mapped traffic signs of the six
the kit has (traffic_sign=GB:670[20]/[30] or maxspeed, GB:616 no entry, GB:652/810 one way, GB:955 cycle route, GB:801 parking). And the
signs the road ways imply: a one-way street's entry (one way, on the left of the traffic entering) and exit (no entry, a pair, facing
traffic that would enter there), at the street's real ends (through its short same-name pieces) and only where another carriageway can
bring traffic in, a change of maxspeed between two ways (the new limit's roundel on the left of the traffic entering it),
a cycle track's end at a carriageway (cycle route, facing cyclists entering) and a parking lane's first metres (parking).
A point mapped on a way's centreline (a sign or stop node of the way) is moved to the left of the traffic it serves (UK: drive on the
left), half the carriageway plus a metre out, when its direction is known; else it is left out. The game snaps each item to the kerb.
Schema (BNG metres, 2 dp): {attribution, items: [{k, e, n, cap?, shelter?, sign?, face?}], counts}; face: the bearing (radians clockwise
from north) the sign's face looks along.

v2 (release 1.4; docs/superpowers/specs/2026-12-14-street-furniture-layers.md, read by the same Core record): `version: 2`, every item
also `b` (borough code, boroughs.py) and `rc` (class of the nearest carriageway within 25 m) where known, `dropped_in_lane`, the
`street_context` stretches (street_context.py) and these kinds, each with `osm` ("node/1", "way/2", "relation/3") where it has one:
  signal          role primary (nearside at the stop line), secondary (far side of the junction, offside), cycle (a cycle track's),
                  ped (each kerb of a signal crossing); brg: the controlled traffic's bearing; face: back at it
  signal_cabinet  a mapped street_cabinet=traffic_signals, else one per signalised junction behind its first primary
  ads             advance direction sign ADS_M before a trunk / primary road's primary signal: txt its way's OSM destination, else (a
                  major crossroads) rows 'arrow|words|route' (arrow ^ < >) from the arms' OSM refs and generic words (ads_rows)
                  signal primaries also carry ln, the approach's lanes in its direction (lanes_toward) where OSM counts them
  crossing        (flat) each kerb mouth of a highway=crossing node on a carriageway, v its kind, brg across the road from it
  island          a traffic or crossing island, only off every carriageway's centreline (so only between separate carriageways)
  give_way, stop  602 / 601.1 by the left kerb of the traffic heading for the junction, facing it
  calming         (flat) each traffic_calming feature, v table | hump | cushion | bump | choker ...
  hump            557.1 warning HUMP_SIGN_M before a way's first hump each way, v the hump's type
  restriction     606-614 on the from way, 8 m short of the via: sign no_right_turn | no_left_turn | no_u_turn | no_straight_on |
                  only_left | only_right | only_straight
  bus_lane        sign start, at each bus lane's start by its kerb, every REPEAT_M; cycle_lane: sign lane | track | shared
  red_route       every RED_ROUTE_M by the nearside kerb of each TfL road (highway=trunk, operator Transport for London)
  school          545, SCHOOL_SIGN_M before the nearest road's point by a school within SCHOOL_M, each approach
  zone20          674 pair, INSET_M into a 20 mph way entered from a faster one (or a mapped GB:zone20)
  name_plate      each corner of each named arm at a junction on the network: txt its name, v wall | posts, face out of the arm
  lamp, waste_basket, recycling (v glass | paper), telephone_hub, phone_kiosk (v booth; K2/K6 stay park_kit's), parcel_locker,
  charging, cctv (v pole | wall), cabinet (v its street_cabinet), hydrant, advert / billboard (v digital), bollard (`bollard` its
  subtype; a mapped line one every BOLLARD_STEP_M), rising_bollard, block, planter_block, jersey, lift_gate, cycle_barrier,
  grit_bin, market, newsstand (station entrances): OSM's points; a bin or cabinet mapped on a road's centreline is left out
  supermarket     its centroid, `parking` the centroid of the surface car park within PARKING_M
  construction    a works site within NEAR_NET_M of the network, its centroid (its hoarding: boundaries.json)
Points beside a road stand at its kerb (the ridden edge's half width where they are on one, else the way's drawn width) plus POLE_M
or SIGN_M; any standing item within the lane rule's LANE_M + LANE_MARGIN_M of a ridden centreline, and any item over REACH_M from every one,
is left out (dropped_in_lane).
"""
import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

from . import osm as osmmod
from .roads import highway_width

ROOT = Path(__file__).resolve().parents[1]
SELECTORS = ['node["amenity"~"^(post_box|bicycle_parking|bicycle_rental)$"]', 'way["amenity"~"^(bicycle_parking|bicycle_rental)$"]',
             'node["highway"="bus_stop"]', 'node["traffic_sign"]']
CARRIAGEWAY = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
               "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
INSET_M = 5.0     # a derived sign stands this far along the way from the node it marks (clear of the junction's mouth)
MIN_WAY_M = 20.0  # shorter ways (slip pieces, junction stubs) imply no signs
PARKING = {"lane", "street_side", "on_street", "half_on_kerb", "on_kerb", "parallel", "diagonal", "perpendicular"}
ATTRIBUTION = ["Street furniture placed at OpenStreetMap's post boxes, bus stops, cycle parking, docking stations and traffic signs: "
               "(c) OpenStreetMap contributors, ODbL",
               "Traffic signs after the Traffic Signs Regulations and General Directions 2016 (diagrams 670, 616, 652, 955, 801): Crown "
               "copyright, used under the Open Government Licence v3.0"]


def _num(v):
    m = re.match(r"\s*(\d+)", v or "")
    return int(m.group(1)) if m else 0


def _mph(tags):
    """A way's maxspeed in mph when it is one the kit signs (20 or 30), else None."""
    v = tags.get("maxspeed", "")
    if not re.fullmatch(r"\s*\d+\s*mph\s*", v):
        return None
    n = _num(v)
    return n if n in (20, 30) else None


def sign_code(tags):
    """The kit's sign for a traffic_sign node, or None: GB codes or OSM's words."""
    t = tags.get("traffic_sign", "").lower()
    if re.search(r"670|maxspeed", t):
        n = _num(re.search(r"\[(\d+)", t).group(1)) if re.search(r"\[(\d+)", t) else _num(tags.get("maxspeed"))
        return str(n) if n in (20, 30) else None
    for pattern, code in ((r"616|no_entry", "no_entry"), (r"652|810|one_way|oneway", "one_way"), (r"955|cycle", "cycle_route"),
                          (r"801|parking", "parking")):
        if re.search(pattern, t):
            return code
    return None


def _bearing(a, b):
    return math.atan2(b[0] - a[0], b[1] - a[1]) % math.tau


def _along(pts, d):
    """The point d m along a polyline from its start and the travel bearing there."""
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg >= d and seg > 0:
            t = d / seg
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), _bearing(a, b)
        d -= seg
    return pts[-1], _bearing(pts[-2], pts[-1])


def _length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _half(tags):
    lanes = _num(tags.get("lanes")) or (1 if tags.get("oneway") in ("yes", "1", "-1") else 2)
    return max(3.0, lanes * 3.0 / 2)


def _left(p, bearing, off):
    """The point off m to the left of travel along bearing (UK: the nearside)."""
    return p[0] - math.cos(bearing) * off, p[1] + math.sin(bearing) * off


def _flow(tags, pts):
    """The way's points in its one-way flow order, or None when two-way (or a roundabout: no entry or exit signs round one)."""
    if tags.get("junction") in ("roundabout", "circular"):
        return None
    o = tags.get("oneway")
    return pts if o in ("yes", "1") else pts[::-1] if o == "-1" else None


def derived_signs(roads):
    """Signs the carriageways imply. roads: [(tags, [(e, n)], way id, [node ids])]."""
    items = []
    cars = [(t, p, i, nd) for t, p, i, nd in roads if t.get("highway") in CARRIAGEWAY and len(p) >= 2 and _length(p) >= MIN_WAY_M]
    # One-way streets, every piece whatever its length: a street goes on through its same-name pieces, and its entry and exit signs
    # stand at its real ends, only where another carriageway can bring traffic in (a two-way way there, a way passing through, a
    # one-way ending there), so none faces traffic that cannot exist.
    feeds = defaultdict(int)   # node -> the carriageways that bring traffic into it
    ones, starts, ends = [], defaultdict(list), defaultdict(list)
    for t, p, _, nd in roads:
        if t.get("highway") not in CARRIAGEWAY or len(p) < 2 or len(nd) != len(p):
            continue
        flow = _flow(t, p)
        order = nd[::-1] if flow is not None and t.get("oneway") == "-1" else nd
        for x in set(order if flow is None else order[1:]):
            feeds[x] += 1
        if flow is not None:
            w = (t, flow, order[0], order[-1])
            ones.append(w)
            starts[w[2]].append(w)
            ends[w[3]].append(w)

    def street(w, forward):
        """w's flow points and its same-name pieces on from its end (forward) or back from its start, until MIN_WAY_M long."""
        pts, seen = list(w[1]), {id(w)}
        while _length(pts) < MIN_WAY_M:
            nxt = [v for v in (starts[w[3]] if forward else ends[w[2]]) if v[0].get("name") == w[0].get("name") and id(v) not in seen]
            if not nxt:
                break
            w = nxt[0]
            seen.add(id(w))
            pts = pts + list(w[1][1:]) if forward else list(w[1][:-1]) + pts
        return pts

    for w in ones:
        t, _, a, b = w
        half = _half(t)
        name = t.get("name")
        if feeds[a] > 0 and not any(v[0].get("name") == name for v in ends[a]):   # the entry: one sign, on the left of the traffic entering
            pts = street(w, True)
            if _length(pts) >= MIN_WAY_M:
                q, brg = _along(pts, INSET_M)
                e, n = _left(q, brg, half + 1)
                items.append({"k": "sign", "e": e, "n": n, "sign": "one_way", "face": (brg + math.pi) % math.tau})
        if feeds[b] > 1 and not any(v[0].get("name") == name for v in starts[b]):   # the exit: a pair facing the wrong way in
            pts = street(w, False)
            if _length(pts) >= MIN_WAY_M:
                q, brg = _along(pts[::-1], INSET_M)   # brg runs against the flow here
                for side in (1, -1):
                    e, n = _left(q, brg, side * (half + 1))
                    items.append({"k": "sign", "e": e, "n": n, "sign": "no_entry", "face": (brg + math.pi) % math.tau})
    # maxspeed changes: at a node shared by ways of different limits, the new limit on the left of the traffic entering each way
    at = defaultdict(list)
    for t, p, _, nd in cars:
        if _mph(t):
            at[nd[0]].append((t, p, False))
            at[nd[-1]].append((t, p, True))
    for node, ways in at.items():
        if len({_mph(t) for t, _, _ in ways}) < 2:
            continue
        for t, p, at_end in ways:
            flow = _flow(t, p)
            into = p[::-1] if at_end else p   # travelling away from the node into this way
            if flow is not None and into[0] != flow[0]:
                continue   # a one-way that runs toward the node: no traffic enters it here
            q, brg = _along(into, INSET_M)
            e, n = _left(q, brg, _half(t) + 1)
            items.append({"k": "sign", "e": e, "n": n, "sign": str(_mph(t)), "face": (brg + math.pi) % math.tau})
    # cycle tracks: where one ends on a carriageway, a cycle route sign for the cyclists entering it
    road_nodes = {x for _, _, _, nd in cars for x in nd}
    for t, p, _, nd in roads:
        if t.get("highway") != "cycleway" or len(p) < 2 or _length(p) < 30:
            continue
        flow = _flow(t, p)
        for node, into in ((nd[0], p), (nd[-1], p[::-1])):
            if node in road_nodes and (flow is None or into[0] == flow[0]):
                q, brg = _along(into, 3.0)
                e, n = _left(q, brg, 1.5)
                items.append({"k": "sign", "e": e, "n": n, "sign": "cycle_route", "face": (brg + math.pi) % math.tau})
    # parking lanes: a P at the start of each side's stretch, facing the traffic on that side
    for t, p, _, nd in cars:
        if _length(p) < 40:
            continue
        for side in ("left", "right"):
            kind = t.get(f"parking:{side}") or t.get("parking:both") or t.get(f"parking:lane:{side}") or t.get("parking:lane:both")
            if kind not in PARKING:
                continue
            into = p if side == "left" else p[::-1]   # UK: the left kerb's traffic runs with the way, the right's against it
            q, brg = _along(into, INSET_M)
            e, n = _left(q, brg, _half(t) + 1)
            items.append({"k": "sign", "e": e, "n": n, "sign": "parking", "face": (brg + math.pi) % math.tau})
    return items


def mapped_items(street, roads):
    """OSM's own street items. street: Overpass elements (nodes with lat/lon, ways with geometry); roads as derived_signs."""
    on_way = {}   # node id -> (tags, points, index) of a carriageway through it
    for t, p, _, nd in roads:
        if t.get("highway") in CARRIAGEWAY:
            for k, x in enumerate(nd):
                on_way.setdefault(x, (t, p, k))
    items, dropped = [], defaultdict(int)
    for el in street.get("elements", []):
        t = el.get("tags", {})
        if el["type"] == "node":
            (e, n), = osmmod._bng([el])
        elif el["type"] == "way" and el.get("geometry"):
            pts = osmmod._bng(el["geometry"])
            e, n = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        else:
            continue
        amenity = t.get("amenity")
        item = None
        if amenity == "post_box":
            item = {"k": "post_box"}
        elif amenity == "bicycle_parking" and t.get("bicycle_parking", "stands") in ("stands", "rack", "wide_stands", "bollard"):
            item = {"k": "bicycle_parking", "cap": _num(t.get("capacity"))}
        elif amenity == "bicycle_rental" and t.get("bicycle_rental", "docking_station") == "docking_station":
            item = {"k": "bicycle_rental", "cap": _num(t.get("capacity"))}
        elif t.get("highway") == "bus_stop":
            item = {"k": "bus_stop", "shelter": 1 if t.get("shelter") == "yes" else 0}
        elif "traffic_sign" in t and (code := sign_code(t)):
            item = {"k": "sign", "sign": code}
            if re.fullmatch(r"\d+(\.\d+)?", t.get("direction", "")):
                # OSM's numeric direction: the way the traffic the sign is for travels; its face looks back at that traffic
                item["face"] = (math.radians(float(t["direction"])) + math.pi) % math.tau
        if item is None:
            continue
        if el["type"] == "node" and el["id"] in on_way:   # mapped on a carriageway's centreline: to the nearside, or not at all
            wt, wp, k = on_way[el["id"]]
            d = t.get("direction", t.get("traffic_sign:direction", ""))
            if d not in ("forward", "backward"):
                dropped[item["k"]] += 1
                continue
            a, b = (wp[max(k - 1, 0)], wp[min(k + 1, len(wp) - 1)])
            brg = _bearing(a, b) if d == "forward" else _bearing(b, a)
            e, n = _left((e, n), brg, _half(wt) + 1)
            if item["k"] == "sign":
                item["face"] = (brg + math.pi) % math.tau
        item["e"], item["n"] = e, n
        items.append(item)
    return items, dict(dropped)




# ---------------------------------------------------------------------------------------------------------------------------------
# v2 (release 1.4, street-furniture expansion): the kinds below, read from one more OSM layer (FURNITURE_SELECTORS, cached as
# data/raw/osm_<area><region>_furniture.json), the ridden edges (graph.json) and the borough polygons (boroughs.py).

FURNITURE_SELECTORS = [
    'node["highway"~"^(traffic_signals|crossing|give_way|stop|street_lamp)$"]', 'nwr["traffic_calming"]', 'node["barrier"]',
    'way["barrier"]', 'node["amenity"~"^(waste_basket|recycling|telephone|parcel_locker|charging_station|grit_bin|vending_machine)$"]',
    'node["man_made"~"^(surveillance|street_cabinet)$"]', 'node["emergency"="fire_hydrant"]', 'nwr["advertising"]',
    'nwr["shop"="supermarket"]', 'nwr["amenity"~"^(parking|school|marketplace)$"]', 'nwr["landuse"="construction"]',
    'relation["type"="restriction"]', 'node["railway"~"^(subway_entrance|train_station_entrance)$"]']
ROADS = CARRIAGEWAY | {"service", "busway"}                 # a junction's arms and a signal's approaches
LANE_M = 1.9            # the lane rule: nothing static 0.15-2.3 m up within this of a ridden centreline
LANE_MARGIN_M = 0.3     # a post's radius and LaneGuard's margin: a standing item closer than LANE_M + this to a ridden centreline is left out
POLE_M = 0.6            # a signal pole's or bollard's centre behind the kerb face
SIGN_M = 1.0            # a sign post's centre behind the kerb face (as the v1 derived signs)
JUNCTION_LOOK_M = 40.0  # a stop-line signal or give-way node looks this far along its road for the junction it serves
CLUSTER_M = 50.0        # signal primaries this close are one junction's (one controller cabinet)
REPEAT_M = 200.0        # bus and cycle lane signs repeat this far apart along a long way
RED_ROUTE_M = 125.0     # red route signs every this far along each kerb of a TfL road
SCHOOL_M, SCHOOL_SIGN_M = 150.0, 60.0   # a school within this of a road gets a warning sign this far before it on each approach
HUMP_SIGN_M, HUMP_MIN_M = 20.0, 15.0    # a hump warning this far before a way's first hump (none for a hump at the way's mouth)
PARKING_M = 80.0        # a supermarket's car park: a surface amenity=parking this close
BOLLARD_STEP_M = 1.4    # a mapped bollard line's bollards
NEAR_NET_M = 30.0       # works sites, markets and station entrances this close to a ridden edge
CCTV_WALL_M = 1.0       # an unmounted camera this close to a building is on its wall
NAME_WALL_M = 4.0       # a name plate goes on a building this close, else on posts
ADS_M = 60.0            # an advance direction sign this far before the stop line
REACH_M = 60.0          # v2 items further than this from every ridden centreline are left out: never seen from the network
RESTRICTION = {"only_left_turn": "only_left", "only_right_turn": "only_right", "only_straight_on": "only_straight"}
FLAT = {"calming", "crossing"}          # ground-level kinds: never left out for the lane rule
ON_ROAD = {"bollard", "rising_bollard", "block", "planter_block", "jersey", "lift_gate", "cycle_barrier"}   # mapped across a road
HUMPS = {"hump", "table", "cushion", "bump", "yes"}
RC = {"motorway": "trunk", "trunk": "trunk", "primary": "primary", "secondary": "secondary", "tertiary": "tertiary",
      "unclassified": "residential", "residential": "residential", "living_street": "residential", "service": "service",
      "busway": "service"}
BOOTHS = {"k2", "k6", "k8"}             # park_kit.json's heritage kiosks
ATTRIBUTION_V2 = ["Signals, crossings, traffic calming, barriers, bins, cabinets, CCTV, hydrants, chargers, lockers, adverts, "
                  "supermarkets, car parks, schools, works sites and turn restrictions: (c) OpenStreetMap contributors, ODbL",
                  "Traffic signs after the Traffic Signs Regulations and General Directions 2016 (diagrams 545, 557.1, 601.1, 602, "
                  "606-614, 674, 956-959.1 and the red route signs): Crown copyright, used under the Open Government Licence v3.0"]


def _unit(brg):
    return math.sin(brg), math.cos(brg)


def _ahead(p, brg, d):
    s, c = _unit(brg)
    return p[0] + s * d, p[1] + c * d


def _dirs(tags):
    """The directions traffic runs along a way's node order: (1,), (-1,) or (1, -1)."""
    o = tags.get("oneway")
    if o in ("yes", "1", "true") or (tags.get("junction") in ("roundabout", "circular") and o != "no"):
        return (1,)
    return (-1,) if o == "-1" else (1, -1)


def _seq(pts, k, dirn, back):
    """The way's points from index k onward in travel direction dirn, or (back) behind k, against travel."""
    fwd = pts[k:] if dirn == 1 else pts[k::-1]
    bwd = pts[k::-1] if dirn == 1 else pts[k:]
    return bwd if back else fwd


def _travel(pts, dirn):
    return pts if dirn == 1 else pts[::-1]


def _turn(a, b):
    return abs((a - b + math.pi) % math.tau - math.pi)


class Net:
    """The highway ways as a node graph plus the ridden edges (graph.json) and the boroughs, for placing points beside carriageways."""

    def __init__(self, roads, graph=None, boroughs=None):
        self.roads, self.boroughs = roads, boroughs
        self.at, self.loc = defaultdict(list), {}
        for i, (t, p, _, nd) in enumerate(roads):
            if len(nd) == len(p) and t.get("highway") in ROADS | {"cycleway"}:
                for k, x in enumerate(nd):
                    self.at[x].append((i, k))
                    self.loc[x] = p[k]
        self.ridden = [(LineString([(q["e"], q["n"]) for q in e["points"]]), e.get("widthM", 6.0) / 2)
                       for e in (graph or {}).get("edges", []) if len(e["points"]) > 1]
        self.rtree = STRtree([g for g, _ in self.ridden]) if self.ridden else None
        self.cars = [i for i, (t, p, _, _) in enumerate(roads) if t.get("highway") in ROADS and len(p) >= 2]
        self.ctree = STRtree([LineString(roads[i][1]) for i in self.cars]) if self.cars else None
        self._arms = {}
        self.by_id = {wid: i for i, (_, _, wid, _) in enumerate(roads)}

    def arms(self, x):
        """How many road arms meet at node x (a way through it counts twice)."""
        if x not in self._arms:
            self._arms[x] = sum((k > 0) + (k < len(self.roads[i][1]) - 1) for i, k in self.at.get(x, ())
                                if self.roads[i][0].get("highway") in ROADS)
        return self._arms[x]

    def ridden_near(self, p, reach):
        """(distance, half width) of the nearest ridden centreline within reach of p, or None."""
        if not self.rtree:
            return None
        pt = Point(p)
        hits = [(self.ridden[j][0].distance(pt), self.ridden[j][1]) for j in self.rtree.query(pt.buffer(reach))]
        hits = [h for h in hits if h[0] <= reach]
        return min(hits) if hits else None

    def half(self, tags, p):
        """A carriageway's half width at p, as the game draws it: a ridden edge's own where p is on one, else the way's."""
        h = highway_width(tags) / 2 if tags.get("highway") != "cycleway" else 1.5
        r = self.ridden_near(p, 3.0)
        return max(h, r[1]) if r else h

    def jhalf(self, x, but=None):
        """The widest half width of the carriageways at node x, less way `but`."""
        hs = [self.half(self.roads[i][0], self.loc[x]) for i, _ in self.at.get(x, ()) if i != but
              and self.roads[i][0].get("highway") in ROADS]
        return max(hs) if hs else 3.0

    def walk(self, i, k, dirn, limit):
        """(node, metres) ahead of index k of way i in travel direction dirn, on through two-arm joints, up to limit metres."""
        d, seen = 0.0, {i}
        while True:
            pts, nd = self.roads[i][1], self.roads[i][3]
            j = k + dirn
            while 0 <= j < len(pts):
                d += math.hypot(pts[j][0] - pts[j - dirn][0], pts[j][1] - pts[j - dirn][1])
                if d > limit:
                    return
                yield nd[j], d
                if self.arms(nd[j]) > 2:
                    return
                j += dirn
            end = nd[j - dirn]
            nxt = [(i2, k2) for i2, k2 in self.at.get(end, ()) if i2 not in seen]
            if len(nxt) != 1 or nxt[0][1] not in (0, len(self.roads[nxt[0][0]][1]) - 1):
                return
            i, k = nxt[0]
            seen.add(i)
            dirn = 1 if k == 0 else -1

    def rc(self, p):
        """The road class of the nearest carriageway within 25 m of p, or None."""
        if not self.ctree:
            return None
        pt = Point(p)
        best = None
        for j in self.ctree.query(pt.buffer(25.0)):
            d = self.ctree.geometries[j].distance(pt)
            if d <= 25.0 and (best is None or d < best[0]):
                best = (d, self.roads[self.cars[j]][0].get("highway", "").removesuffix("_link"))
        return RC.get(best[1]) if best else None

    def on_carriageway(self, p):
        """Is p on a carriageway, within its half width of its centreline?"""
        pt = Point(p)
        return self.ctree is not None and any(self.ctree.geometries[j].distance(pt) < self.half(self.roads[self.cars[j]][0], p)
                                              for j in self.ctree.query(pt.buffer(12.0)))

    def borough(self, p):
        return self.boroughs.at(*p) if self.boroughs else None


def _item(k, p, osm=None, **kw):
    it = {"k": k, "e": p[0], "n": p[1]}
    if osm is not None:
        it["osm"] = osm
    it.update({a: v for a, v in kw.items() if v is not None and v != ""})
    return it


def _direction(tags):
    """A node's direction: 'forward', 'backward', a compass bearing in radians, or None."""
    d = tags.get("traffic_signals:direction") or tags.get("direction") or tags.get("traffic_sign:direction") or ""
    if d in ("forward", "backward"):
        return d
    if re.fullmatch(r"\d+(\.\d+)?", d):
        return math.radians(float(d))
    return None


def approaches(net, x, tags):
    """The traffic approaching node x: [(way index, k, dirn, bearing)], cut to the node's direction tag."""
    out = []
    for i, k in net.at.get(x, ()):
        t, pts = net.roads[i][0], net.roads[i][1]
        for dirn in _dirs(t):
            if 0 <= k - dirn < len(pts):
                out.append((i, k, dirn, _bearing(pts[k - dirn], pts[k])))
    d = _direction(tags)
    if d in ("forward", "backward"):
        out = [a for a in out if a[2] == (1 if d == "forward" else -1)]
    elif d is not None and out:
        best = min(_turn(a[3], d) for a in out)
        out = [a for a in out if _turn(a[3], d) <= best + 1e-6]
    return out


def _toward_junction(net, apps):
    """A mid-road node's two-way approaches cut to the one(s) heading for the nearest junction within JUNCTION_LOOK_M (all, if none)."""
    dist = []
    for a in apps:
        ahead = [d for x, d in net.walk(a[0], a[1], a[2], JUNCTION_LOOK_M) if net.arms(x) > 2]
        dist.append(ahead[0] if ahead else None)
    if all(d is None for d in dist):
        return apps
    best = min(d for d in dist if d is not None)
    return [a for a, d in zip(apps, dist) if d is not None and d <= best + 1.0]


def signals(nodes, net):
    """Signal poles from highway=traffic_signals nodes. For each approach a `primary` on the nearside at the stop line (a junction
    node's: the crossing road's half width + 2 m back) and a `secondary` on the far side of the junction, offside; on a cycle track one
    `cycle` pole; a `ped` pole at each kerb of a signal crossing; and one `signal_cabinet` per junction (primaries within CLUSTER_M).
    brg: the bearing the controlled traffic travels; face: the way the heads look (at that traffic). -> (items, nodes off any road,
    [(primary item, (way index, k, dirn))] for the direction signs)."""
    items, dropped, firsts, primaries = [], 0, [], []
    for el in nodes:
        t, x = el.get("tags", {}), el["id"]
        if t.get("highway") != "traffic_signals":
            continue
        if x not in net.loc:
            dropped += 1
            continue
        p = net.loc[x]
        apps = approaches(net, x, t)
        junction = net.arms(x) > 2
        if not junction and _direction(t) is None and len(apps) > 1:
            apps = _toward_junction(net, apps)
        for i, k, dirn, brg in apps:
            wt, pts = net.roads[i][0], net.roads[i][1]
            cyc = wt.get("highway") == "cycleway"
            half = net.half(wt, p)
            if junction:
                cross = net.jhalf(x, but=i)
                stop, _ = _along(_seq(pts, k, dirn, True), cross + 2.0)
                far = _ahead(p, brg, cross + 2.0)
            else:
                stop = p
                ahead = [y for y, d in net.walk(i, k, dirn, JUNCTION_LOOK_M) if net.arms(y) > 2]
                # past the junction ahead, else (a stand-alone signal crossing) just past the stop line, across the road
                far = _ahead(net.loc[ahead[0]], brg, net.jhalf(ahead[0]) + 2.0) if ahead else _ahead(p, brg, 3.0)
            face = (brg + math.pi) % math.tau
            prim = _item("signal", _left(stop, brg, half + POLE_M), f"node/{x}", role="cycle" if cyc else "primary", brg=brg, face=face,
                         ln=None if cyc else lanes_toward(wt, dirn))
            items.append(prim)
            firsts.append((x, prim, brg))
            if not cyc:
                primaries.append((prim, (i, k, dirn)))
                items.append(_item("signal", _left(far, brg, -(half + POLE_M)), f"node/{x}", role="secondary", brg=brg, face=face))
        if t.get("crossing") == "traffic_signals":
            items += _ped_pair(net, x, p)
    seen = []   # one controller per junction: beside its first primary, at the back of the footway, 4 m back from the stop line
    for x, prim, brg in sorted(firsts, key=lambda f: f[0]):
        q = (prim["e"], prim["n"])
        if any(math.hypot(q[0] - s[0], q[1] - s[1]) < CLUSTER_M for s in seen):
            continue
        seen.append(q)
        items.append(_item("signal_cabinet", _left(_ahead(q, brg, -4.0), brg, 1.5), f"node/{x}", brg=brg))
    return items, dropped, primaries


def _across(net, x):
    """(way index, the carriageway's bearing at node x, its half width) of a carriageway through x, or None."""
    for i, k in net.at.get(x, ()):
        t, pts = net.roads[i][0], net.roads[i][1]
        if t.get("highway") in ROADS:
            a, b = pts[max(k - 1, 0)], pts[min(k + 1, len(pts) - 1)]
            return i, _bearing(a, b), net.half(t, pts[k])
    return None


def _ped_pair(net, x, p):
    """A pedestrian signal pole at each kerb of a signal crossing at node x, 2 m along the kerb from it, staggered. brg: across the
    road from that kerb; face: back at the pedestrian waiting there."""
    a = _across(net, x)
    if a is None:
        return []
    _, g, half = a
    return [_item("signal", _left(_ahead(p, g, s * 2.0), g, s * (half + POLE_M)), f"node/{x}", role="ped", brg=(g - s * math.pi / 2) % math.tau,
                  face=(g + s * math.pi / 2) % math.tau) for s in (1, -1)]


def crossings(nodes, net):
    """highway=crossing nodes on a carriageway: a flat `crossing` item at each kerb (its mouth, for the tactile paving; v the kind:
    signals, zebra, cycle, plain, else OSM's crossing value; brg across the road from that kerb), a signal crossing's `ped` poles and
    an `island` where crossing:island=yes (in the road: the lane rule leaves out one on a ridden road)."""
    from .markings import crossing_kind
    items = []
    for el in nodes:
        t, x = el.get("tags", {}), el["id"]
        if t.get("highway") != "crossing" or x not in net.loc:
            continue
        a = _across(net, x)
        if a is None:
            continue
        _, g, half = a
        p = net.loc[x]
        kind = crossing_kind(t) or t.get("crossing", "unmarked")
        for s in (1, -1):
            items.append(_item("crossing", _left(p, g, s * (half + 0.4)), f"node/{x}", v=kind, brg=(g - s * math.pi / 2) % math.tau))
        if t.get("crossing") == "traffic_signals":
            items += _ped_pair(net, x, p)
        if t.get("crossing:island") == "yes":
            items.append(_item("island", p, f"node/{x}", brg=g))
    return items


def give_way(nodes, net):
    """highway=give_way / stop nodes (602 / 601.1): the sign on the left of the traffic it is for (its direction tag, else heading
    for the nearest junction), at the node, facing that traffic. A node that is the junction itself signs its lowest-ranked arm, the
    crossing road's half width + 1 m back."""
    from .markings import rank
    items = []
    for el in nodes:
        t, x = el.get("tags", {}), el["id"]
        if t.get("highway") not in ("give_way", "stop") or x not in net.loc:
            continue
        p = net.loc[x]
        apps = approaches(net, x, t)
        if net.arms(x) > 2:
            low = min((rank(net.roads[a[0]][0]) for a in apps), default=None)
            apps = [a for a in apps if rank(net.roads[a[0]][0]) == low][:1]
            at = [_along(_seq(net.roads[i][1], k, d, True), net.jhalf(x, but=i) + 1.0)[0] for i, k, d, _ in apps]
        else:
            if _direction(t) is None and len(apps) > 1:
                apps = _toward_junction(net, apps)
            at = [p] * len(apps)
        for (i, k, d, brg), q in zip(apps, at):
            items.append(_item(t["highway"], _left(q, brg, net.half(net.roads[i][0], p) + SIGN_M), f"node/{x}", brg=brg,
                               face=(brg + math.pi) % math.tau))
    return items


def calming(elements, net):
    """traffic_calming nodes and ways: a flat `calming` item (v: table, hump, cushion, bump, choker ...; brg: the road's bearing),
    drawn as markings; traffic_calming=island is an `island`. -> (items, {way index: [(metres along it, kind)]}) for the hump signs."""
    items, on = [], defaultdict(list)
    for el in elements:
        t = el.get("tags", {})
        v = t.get("traffic_calming")
        if not v or v == "no":
            continue
        k = "island" if v == "island" else "calming"
        if el["type"] == "node":
            x = el["id"]
            p = net.loc.get(x) or osmmod._bng([el])[0]
            a = _across(net, x) if x in net.loc else None
            for i, j in net.at.get(x, ()):
                on[i].append((_length(net.roads[i][1][:j + 1]), v))
            items.append(_item(k, p, f"node/{x}", v=None if k == "island" else v, brg=a[1] if a else None))
        elif el["type"] == "way" and el.get("geometry") and "highway" not in t:
            pts = osmmod._bng(el["geometry"])
            c = LineString(pts).centroid if len(pts) > 1 else Point(pts[0])
            items.append(_item(k, (c.x, c.y), f"way/{el['id']}", v=None if k == "island" else v,
                               brg=_bearing(pts[0], pts[-1]) if len(pts) > 1 else None))
    for i, (t, pts, _, _) in enumerate(net.roads):   # a road way tagged traffic_calming: humps along all of it
        if t.get("traffic_calming") in HUMPS and len(pts) >= 2:
            on[i].append((min(HUMP_MIN_M, _length(pts) / 2), t["traffic_calming"]))
    return items, on


def _chained(net, i, dirn, has):
    """Does traffic entering way i (travel dirn) come off a same-name way for which has(way index) holds? (no new sign at a join)"""
    t, pts, _, nd = net.roads[i]
    if len(nd) != len(pts) or not nd:
        return False
    entry = nd[0] if dirn == 1 else nd[-1]
    return any(i2 != i and net.roads[i2][0].get("name") == t.get("name") and has(i2) for i2, _ in net.at.get(entry, ()))


def _kerb_sign(k, net, i, travel, s, side=1, osm=None, **kw):
    """A sign s m along travel (a way's points in travel order), by its left (side 1) or right (-1) kerb, facing the traffic."""
    q, brg = _along(travel, max(0.0, min(s, _length(travel))))
    return _item(k, _left(q, brg, side * (net.half(net.roads[i][0], q) + SIGN_M)), osm, brg=brg, face=(brg + math.pi) % math.tau, **kw)


def hump_signs(net, on):
    """557.1 road hump warnings: HUMP_SIGN_M before each way's first hump in each direction of travel, unless it lies within
    HUMP_MIN_M of the way's start (a side road's entry table) or the way carries on a same-name way's humps."""
    items = []
    for i, feats in on.items():
        t, pts = net.roads[i][0], net.roads[i][1]
        if t.get("highway") not in CARRIAGEWAY or not any(v in HUMPS for _, v in feats):
            continue
        L = _length(pts)
        for dirn in _dirs(t):
            s, v = min(((x if dirn == 1 else L - x), w) for x, w in feats if w in HUMPS)
            if s < HUMP_MIN_M or _chained(net, i, dirn, lambda j: j in on):
                continue
            items.append(_kerb_sign("hump", net, i, _travel(pts, dirn), s - HUMP_SIGN_M, osm=f"way/{net.roads[i][2]}", v=v))
    return items


def restrictions(relations, net):
    """Turn restriction signs (606-614): on the `from` way, by the left kerb of the traffic heading for the `via`, 8 m short of it,
    facing that traffic. v: OSM's restriction (no_right_turn, no_left_turn, no_u_turn, no_straight_on, only_left_turn ...)."""
    items, seen = [], set()
    for el in relations:
        t = el.get("tags", {})
        v = t.get("restriction")
        if el["type"] != "relation" or t.get("type") != "restriction" or not v:
            continue
        frm = [m for m in el.get("members", []) if m.get("role") == "from" and m.get("type") == "way" and m.get("geometry")]
        via = [m for m in el.get("members", []) if m.get("role") == "via"]
        if len(frm) != 1 or not via or len(frm[0]["geometry"]) < 2:
            continue
        pts = osmmod._bng(frm[0]["geometry"])
        if via[0].get("type") == "node" and "lat" in via[0]:
            vp = osmmod._bng([via[0]])[0]
        elif via[0].get("geometry"):
            vg = osmmod._bng(via[0]["geometry"])
            vp = min((vg[0], vg[-1]), key=lambda q: min(math.dist(q, pts[0]), math.dist(q, pts[-1])))
        else:
            continue
        key = (v, frm[0]["ref"], round(vp[0]), round(vp[1]))
        if key in seen:
            continue
        seen.add(key)
        back = pts[::-1] if math.dist(pts[-1], vp) <= math.dist(pts[0], vp) else pts   # from the via, against the traffic
        q, b = _along(back, min(8.0, _length(back)))
        brg = (b + math.pi) % math.tau
        ft = net.roads[net.by_id[frm[0]["ref"]]][0] if frm[0]["ref"] in net.by_id else {"highway": "residential"}
        items.append(_item("restriction", _left(q, brg, net.half(ft, q) + SIGN_M), f"relation/{el['id']}", sign=RESTRICTION.get(v, v), brg=brg,
                           face=(brg + math.pi) % math.tau))
    return items


def _oneway(t):
    d = _dirs(t)
    return d[0] if len(d) == 1 else 0


def lanes_toward(t, dirn):
    """The lanes a way carries in travel direction dirn (OSM lanes:forward / lanes:backward, a one-way's lanes, half a two-way's), or
    None where OSM gives no count."""
    own = _num(t.get("lanes:forward" if dirn == 1 else "lanes:backward"))
    if own:
        return own
    n = _num(t.get("lanes"))
    if not n:
        return None
    ow = _oneway(t)
    return n if ow == dirn else None if ow else max(1, n // 2)


CENTRE = (530050.0, 180450.0)   # Charing Cross, where London's road distances are measured from
CITY = (532300.0, 181300.0)
CENTRAL_M = 1500.0              # within this of Charing Cross a sign never points to Central London
ADS_TURN = math.radians(40)     # an arm within this of the approach's bearing is ahead; out to 150 degrees, a left or right turn


def _words(x, brg):
    """Generic destination words for an arm leaving junction point x on bearing brg (no single site, borough or brand): Central London
    toward Charing Cross from further than CENTRAL_M, the City toward it from the west, else the compass's The North / East / South /
    West."""
    def toward(p, within=math.radians(45)):
        return _turn(_bearing(x, p), brg) < within
    if math.dist(x, CENTRE) > CENTRAL_M and toward(CENTRE):
        return "Central London"
    if x[0] < CITY[0] - 800 and math.dist(x, CITY) > 800 and toward(CITY):
        return "The City"
    return ("The North", "The East", "The South", "The West")[int(((brg + math.pi / 4) % math.tau) // (math.pi / 2))]


def _road_no(t):
    """A way's road number (OSM ref, its first where several), or ''."""
    return (t.get("ref") or "").split(";")[0].strip()


def ads_rows(net, x, brg):
    """The rows of an advance direction sign before junction node x for traffic arriving on bearing brg: 'arrow|words|route' for the
    arm ahead (^), the left turn (<) and the right (>), from each arm's OSM ref and generic words (_words); None unless the junction
    has all three, some road number among them, and a turn onto a numbered or classified road (a major junction, not every crossroads)."""
    p, arms = net.loc[x], {}
    for i, k in net.at.get(x, ()):
        t, pts = net.roads[i][0], net.roads[i][1]
        if t.get("highway") not in CARRIAGEWAY or t.get("highway") in ("residential", "living_street", "unclassified"):
            continue
        for dirn in _dirs(t):   # arms traffic may leave x along
            if not 0 <= k + dirn < len(pts):
                continue
            q, b = _along(_seq(pts, k, dirn, False), 25.0)
            turn = (b - brg + math.pi) % math.tau - math.pi   # + clockwise: a right turn
            side = "^" if abs(turn) < ADS_TURN else "<" if -math.radians(150) < turn < 0 else ">" if 0 < turn < math.radians(150) else None
            if side and (side not in arms or abs(turn) < abs(arms[side][2])):
                arms[side] = (t, b, turn)
    if set(arms) != {"^", "<", ">"} or not any(_road_no(t) for t, _, _ in arms.values()):
        return None
    if not any(_road_no(arms[s][0]) or arms[s][0].get("highway", "").removesuffix("_link") in ("trunk", "primary", "secondary") for s in "<>"):
        return None
    return [f"{s}|{_words(p, arms[s][1])}|{_road_no(arms[s][0])}" for s in "^<>"]


def _lane(t, k):
    """'left', 'right', 'both' or None: a way's bus lanes (k bus_lane) or cycle lanes and tracks (cycle_lane), its own sides."""
    from .markings import _merge, bus_lanes, lane_side
    ow = _oneway(t)
    if k == "bus_lane":
        return _merge(lane_side(t, "busway", ow), bus_lanes(t, ow))
    kinds = ("track", "shared_lane", "share_busway")
    track = [s for s in ("left", "right") if t.get(f"cycleway:{s}") in kinds or t.get("cycleway:both") in kinds]
    if t.get("cycleway") in kinds:
        track = ["left"] if ow else ["left", "right"]
    return _merge(lane_side(t, "cycleway", ow), "both" if len(track) == 2 else track[0] if track else None)


def lane_signs(net):
    """Bus lane (958/959: sign start) and cycle lane (957/959.1/956: sign lane | track | shared) signs at the start of each lane, in
    its traffic's direction (none where a same-name way before carries it on), repeated every REPEAT_M, by the lane's kerb."""
    items = []
    for i, (t, pts, wid, _) in enumerate(net.roads):
        if t.get("highway") not in CARRIAGEWAY or len(pts) < 2:
            continue
        ow = _oneway(t)
        track = any(t.get(x) == "track" for x in ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both"))
        shared = any(t.get(x) in ("shared_lane", "share_busway") for x in ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both"))
        for k in ("bus_lane", "cycle_lane"):
            side = _lane(t, k)
            if not side:
                continue
            for s in ("left", "right") if side == "both" else (side,):
                # UK: on a two-way road the left lane's traffic runs with the way, the right's against it; a one-way's both with it
                dirn, kerb = (ow, 1 if s == "left" else -1) if ow else (1 if s == "left" else -1, 1)
                if _chained(net, i, dirn, lambda j, k=k: bool(_lane(net.roads[j][0], k))):
                    continue
                travel = _travel(pts, dirn)
                v = (("track" if track else "shared" if shared else "lane") if k == "cycle_lane" else "start")
                d, L = INSET_M, _length(travel)
                while d < L:
                    items.append(_kerb_sign(k, net, i, travel, d, kerb, osm=f"way/{wid}", sign=v))
                    d += REPEAT_M
    return items


def tlrn(t):
    """A TfL road (the red routes): highway=trunk, or operated by Transport for London."""
    return t.get("highway", "").removesuffix("_link") in ("trunk", "motorway") or "Transport for London" in t.get("operator", "")


def red_routes(net):
    """Red route signs every RED_ROUTE_M by each kerb of a TfL road, and of any no-stopping kerb: the nearside of each direction; a
    one-way's nearside only (its offside is mostly a central reserve)."""
    from .markings import kerbside
    items = []
    for i, (t, pts, wid, _) in enumerate(net.roads):
        if t.get("highway") not in CARRIAGEWAY or len(pts) < 2:
            continue
        red = tlrn(t)
        ow = _oneway(t)
        for s in ("left", "right"):
            if not (red or kerbside(t, s) == "dr"):
                continue
            if ow and s != ("left" if ow == 1 else "right"):
                continue
            travel = _travel(pts, ow or (1 if s == "left" else -1))
            d, L = INSET_M, _length(travel)
            while d < L:
                items.append(_kerb_sign("red_route", net, i, travel, d, osm=f"way/{wid}"))
                d += RED_ROUTE_M
    return items


def _shape(el):
    """A node's point, a closed way's polygon, an open way's line, a relation's outer polygons (else their hull), or None."""
    if el["type"] == "node":
        return Point(osmmod._bng([el])[0])
    if el["type"] == "way" and el.get("geometry"):
        pts = osmmod._bng(el["geometry"])
        return Polygon(pts) if len(pts) >= 4 and pts[0] == pts[-1] else LineString(pts) if len(pts) > 1 else Point(pts[0])
    if el["type"] == "relation":
        outer = [osmmod._bng(m["geometry"]) for m in el.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        polys = [Polygon(q) for q in outer if len(q) >= 4 and q[0] == q[-1]]
        if polys:
            return unary_union([p if p.is_valid else p.buffer(0) for p in polys])
        lines = [LineString(q) for q in outer if len(q) > 1]
        return unary_union(lines).convex_hull if lines else None
    return None


def schools(elements, net):
    """School warning signs (545): for each amenity=school within SCHOOL_M of a carriageway, on the nearest one, SCHOOL_SIGN_M before
    the point nearest the school on each approach, by the left kerb, facing the traffic. One school per way."""
    items, seen = [], set()
    for el in elements:
        if el.get("tags", {}).get("amenity") != "school" or not net.ctree:
            continue
        g = _shape(el)
        if g is None or g.is_empty:
            continue
        hits = [j for j in net.ctree.query(g.buffer(SCHOOL_M)) if net.roads[net.cars[j]][0].get("highway") in CARRIAGEWAY]
        if not hits:
            continue
        j = min(hits, key=lambda j: net.ctree.geometries[j].distance(g))
        line = net.ctree.geometries[j]
        i = net.cars[j]
        if line.distance(g) > SCHOOL_M or i in seen:
            continue
        seen.add(i)
        s0 = line.project(g.centroid)
        pts = net.roads[i][1]
        for dirn in _dirs(net.roads[i][0]):
            s = s0 if dirn == 1 else line.length - s0
            items.append(_kerb_sign("school", net, i, _travel(pts, dirn), max(INSET_M, s - SCHOOL_SIGN_M), osm=_ref(el)))
    return items


def _limit(t):
    m = re.fullmatch(r"\s*(\d+)\s*mph\s*", t.get("maxspeed", ""))
    return int(m.group(1)) if m else None


def _zone(t):
    return any("zone20" in t.get(k, "").lower().replace(":", "") for k in ("zone:maxspeed", "maxspeed:type", "source:maxspeed"))


def zone20(net):
    """20 mph zone entries (674): a pair, INSET_M into a 20 mph way, facing the traffic entering it from a faster way (or into a
    mapped GB:zone20 from outside one)."""
    items = []
    for i, (t, pts, wid, nd) in enumerate(net.roads):
        if t.get("highway") not in CARRIAGEWAY or _limit(t) != 20 or len(nd) != len(pts) or _length(pts) < MIN_WAY_M:
            continue
        for dirn in _dirs(t):
            entry = nd[0] if dirn == 1 else nd[-1]
            others = [net.roads[i2][0] for i2, _ in net.at.get(entry, ()) if i2 != i and net.roads[i2][0].get("highway") in CARRIAGEWAY]
            if not any((_limit(o) or 0) > 20 or (_zone(t) and not _zone(o)) for o in others):
                continue
            for side in (1, -1):
                items.append(_kerb_sign("zone20", net, i, _travel(pts, dirn), INSET_M, side, osm=f"way/{wid}"))
    return items


def _mapped_kind(t):
    """(kind, v) for a furniture element's tags, or None."""
    hw, bar, am, mm = t.get("highway"), t.get("barrier"), t.get("amenity"), t.get("man_made")
    if hw == "street_lamp":
        return "lamp", t.get("lamp_mount") or t.get("support")
    if bar == "bollard":
        return ("rising_bollard" if t.get("bollard") == "rising" else "bollard"), None
    if bar in ("block", "planter", "jersey_barrier", "lift_gate", "cycle_barrier"):
        return {"block": "block", "planter": "planter_block", "jersey_barrier": "jersey"}.get(bar, bar), None
    if am == "waste_basket":
        return "waste_basket", t.get("colour")
    if am == "recycling" and t.get("recycling_type", "container") == "container":
        glass = any(t.get(k) == "yes" for k in ("recycling:glass", "recycling:glass_bottles"))
        paper = any(t.get(k) == "yes" for k in ("recycling:paper", "recycling:cardboard", "recycling:newspaper"))
        return "recycling", "glass" if glass else "paper" if paper else None
    if am == "telephone":
        b = (t.get("booth") or "").lower()
        if b in BOOTHS:
            return None   # park_kit.json's K2 / K6
        return ("phone_kiosk", "booth") if (b and b != "no") or t.get("covered") == "booth" else ("telephone_hub", None)
    if am == "parcel_locker" or (am == "vending_machine" and "parcel" in t.get("vending", "")):
        return "parcel_locker", None
    if am == "charging_station":
        return "charging", None
    if am == "grit_bin":
        return "grit_bin", None
    if mm == "surveillance" and t.get("surveillance") != "indoor":
        m = t.get("surveillance:mount", "")
        return "cctv", "pole" if m in ("pole", "street_lamp", "lamp", "mast") else "wall" if m else None
    if mm == "street_cabinet":
        if t.get("street_cabinet") == "traffic_signals" or t.get("utility") == "traffic_signals":
            return "signal_cabinet", None
        return "cabinet", t.get("street_cabinet") or t.get("utility")
    if t.get("emergency") == "fire_hydrant":
        return "hydrant", t.get("fire_hydrant:type")
    if t.get("advertising"):
        a = t["advertising"]
        if a in ("billboard", "screen"):
            return "billboard", "digital" if a == "screen" or t.get("animated") == "yes" else None
        return "advert", "digital" if t.get("animated") == "yes" or t.get("lit") == "digital" else a
    if t.get("railway") in ("subway_entrance", "train_station_entrance"):
        return "newsstand", None
    if am == "marketplace":
        return "market", None
    return None


def _ref(el):
    return f"{el['type']}/{el['id']}"


def mapped_v2(elements, net, walls=None):
    """The v2 kinds OSM maps as points (an area's: its centroid), and the bollard lines (a `bollard` every BOLLARD_STEP_M along each,
    `osm` its way). A point mapped on a road's node is left out unless it is a barrier across that road. walls: a buildings STRtree, for
    a CCTV camera without a mount: on a pole when over CCTV_WALL_M from every building, else on the wall. -> (items, dropped)."""
    items, dropped = [], defaultdict(int)
    for el in elements:
        t = el.get("tags", {})
        if el["type"] == "way" and t.get("barrier") == "bollard" and len(el.get("geometry", [])) > 1:
            pts = osmmod._bng(el["geometry"])
            for j in range(int(_length(pts) // BOLLARD_STEP_M) + 1):
                q, brg = _along(pts, j * BOLLARD_STEP_M)
                items.append(_item("bollard", q, _ref(el), bollard=t.get("bollard"), brg=brg))
            continue
        kv = _mapped_kind(t)
        if kv is None or (el["type"] != "node" and kv[0] not in ("advert", "billboard", "market")):
            continue
        k, v = kv
        if el["type"] == "node":
            p = osmmod._bng([el])[0]
            on_road = any(net.roads[i][0].get("highway") in ROADS for i, _ in net.at.get(el["id"], ()))
            if on_road and k not in ON_ROAD:
                dropped[k] += 1   # a bin or a cabinet on a road's centreline: which side it stands is not known
                continue
            a = _across(net, el["id"]) if on_road else None
            brg = a[1] if a else None
        else:
            g = _shape(el)
            if g is None or g.is_empty:
                continue
            p, brg = (g.centroid.x, g.centroid.y), None
        if k == "cctv" and v is None and walls is not None:
            pt = Point(p)
            v = "wall" if any(walls.geometries[j].distance(pt) <= CCTV_WALL_M for j in walls.query(pt.buffer(CCTV_WALL_M))) else "pole"
        items.append(_item(k, p, _ref(el), v=v, brg=brg, bollard=t.get("bollard") if t.get("barrier") == "bollard" else None))
    return items, dict(dropped)


def supermarkets(elements, net):
    """shop=supermarket at its centroid (a node as mapped), with `parking`: the centroid of the nearest surface car park within
    PARKING_M, for the trolley bays."""
    parks = []
    for el in elements:
        t = el.get("tags", {})
        if t.get("amenity") == "parking" and el["type"] != "node" and t.get("parking", "surface") in ("surface", "lane", "street_side"):
            g = _shape(el)
            if g is not None and g.geom_type in ("Polygon", "MultiPolygon") and g.area > 50:
                parks.append(g if g.is_valid else g.buffer(0))
    tree = STRtree(parks) if parks else None
    items = []
    for el in elements:
        if el.get("tags", {}).get("shop") != "supermarket":
            continue
        g = _shape(el)
        if g is None or g.is_empty:
            continue
        it = _item("supermarket", (g.centroid.x, g.centroid.y), _ref(el))
        if tree is not None:
            cand = [parks[j] for j in tree.query(g.buffer(PARKING_M)) if parks[j].distance(g) <= PARKING_M]
            if cand:
                c = min(cand, key=lambda c: c.distance(g)).centroid
                it["parking"] = [round(c.x, 2), round(c.y, 2)]
        items.append(it)
    return items


def construction(elements, net, reach=NEAR_NET_M):
    """landuse=construction sites within reach of a ridden edge, at their centroid (the hoarding along their road-facing edges is
    boundaries.json's `heras-panel` runs)."""
    items = []
    for el in elements:
        if el.get("tags", {}).get("landuse") != "construction" or el["type"] == "node":
            continue
        g = _shape(el)
        if g is None or g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        if net.rtree is not None and not any(net.ridden[j][0].distance(g) <= reach for j in net.rtree.query(g.buffer(reach))):
            continue
        items.append(_item("construction", (g.centroid.x, g.centroid.y), _ref(el)))
    return items


def name_plates(net, walls=None):
    """Street name plates at each junction on the network: for every named carriageway arm, one plate on each corner of its mouth (the
    crossing road's half width + 2 m in, the arm's half width + 1.5 m out), facing out of the arm. txt: the arm's name; v: `wall` where
    a building stands within NAME_WALL_M (the plate goes on it), else `posts`."""
    items = []
    for x in [x for x in net.loc if net.arms(x) > 2 and net.ridden_near(net.loc[x], 12.0)]:
        p = net.loc[x]
        named = {}
        for i, k in net.at[x]:
            t, pts = net.roads[i][0], net.roads[i][1]
            if t.get("highway") not in CARRIAGEWAY or not t.get("name"):
                continue
            for dirn in (1, -1):   # each arm leaving x
                if 0 <= k + dirn < len(pts):
                    named.setdefault((t["name"], round(_bearing(p, pts[k + dirn]), 1)), (i, k, dirn))
        if len({n for n, _ in named}) < 2:
            continue   # one street through a bend: no corner to name
        for (name, _), (i, k, dirn) in named.items():
            t, pts = net.roads[i][0], net.roads[i][1]
            q, brg = _along(_seq(pts, k, dirn, False), net.jhalf(x, but=i) + 2.0)
            for s in (1, -1):
                c = _left(q, brg, s * (net.half(t, q) + 1.5))
                v = "posts"
                if walls is not None:
                    pt = Point(c)
                    v = "wall" if any(walls.geometries[j].distance(pt) <= NAME_WALL_M for j in walls.query(pt.buffer(NAME_WALL_M))) else "posts"
                items.append(_item("name_plate", c, f"way/{net.roads[i][2]}", txt=name, v=v, face=(brg + math.pi) % math.tau))
    return items


def direction_signs(net, primaries):
    """Advance direction signs: ADS_M before each primary signal on a trunk or primary road, by the left kerb, facing the traffic. txt:
    the way's OSM destination tags (in its direction) joined with ';'; where it has none (almost all of London), the junction's rows
    from its arms' road numbers and generic words (ads_rows, 'arrow|words|route' joined with ';'), at a major crossroads only."""
    items, seen = [], set()
    for it, (i, k, dirn) in primaries:
        t, pts = net.roads[i][0], net.roads[i][1]
        if t.get("highway", "").removesuffix("_link") not in ("trunk", "primary", "motorway"):
            continue
        dest = t.get("destination:" + ("forward" if dirn == 1 else "backward")) or (t.get("destination") if _oneway(t) == dirn or
                                                                                    _oneway(t) == 0 and dirn == 1 else None)
        if not dest:
            x = net.roads[i][3][k]
            junction = x if net.arms(x) > 2 else next((y for y, _ in net.walk(i, k, dirn, JUNCTION_LOOK_M) if net.arms(y) > 2), None)
            brg0 = _bearing(pts[k - dirn], pts[k]) if 0 <= k - dirn < len(pts) else None
            if junction is None or brg0 is None or (junction, round(brg0, 1)) in seen:
                continue
            seen.add((junction, round(brg0, 1)))
            rows = ads_rows(net, junction, brg0)
            if not rows:
                continue
            dest = ";".join(rows)
        back = _seq(pts, k, dirn, True)
        if _length(back) < ADS_M * 0.5:
            continue
        q, b = _along(back, min(ADS_M, _length(back)))
        brg = (b + math.pi) % math.tau
        items.append(_item("ads", _left(q, brg, net.half(t, q) + SIGN_M + 0.5), it["osm"],
                           txt=";".join(d.strip() for d in dest.split(";") if d.strip()), brg=brg, face=(brg + math.pi) % math.tau))
    return items


def v2_items(furniture, net, walls=None):
    """Every v2 item from the furniture layer (Overpass-shaped JSON). walls: a buildings STRtree (CCTV mounts, name plates).
    -> (items, {kind: left out})."""
    els = furniture.get("elements", [])
    nodes = [el for el in els if el["type"] == "node"]
    sig, lost, primaries = signals(nodes, net)
    cal, on = calming(els, net)
    mapped, dropped = mapped_v2(els, net, walls)
    mapped_cab = [(m["e"], m["n"]) for m in mapped if m["k"] == "signal_cabinet"]
    sig = [s for s in sig if s["k"] != "signal_cabinet" or not any(math.dist((s["e"], s["n"]), c) < CLUSTER_M for c in mapped_cab)]
    items = (sig + direction_signs(net, primaries) + crossings(nodes, net) + give_way(nodes, net) + cal + hump_signs(net, on)
             + restrictions([el for el in els if el["type"] == "relation"], net) + lane_signs(net) + red_routes(net)
             + schools(els, net) + zone20(net) + mapped + supermarkets(els, net) + construction(els, net) + name_plates(net, walls))
    if lost:
        dropped["signal_off_road"] = lost
    return items, dropped


def lane_clear(items, net):
    """Leaves out each standing v2 item within LANE_M + LANE_MARGIN_M of a ridden centreline (the lane rule; flat kinds and the sites,
    supermarket and construction, stay); an island on a carriageway's centreline (only one between two separately mapped
    carriageways stands); a market or station newsstand further than NEAR_NET_M from the network; anything further than REACH_M
    (out of sight: the furniture layer covers every chunk, far wider than the street the rider sees). -> (kept, {kind: left out})."""
    kept, out = [], defaultdict(int)
    for it in items:
        p = (it["e"], it["n"])
        if net.rtree is not None and not net.ridden_near(p, REACH_M):
            out["out_of_sight"] += 1
        elif it["k"] not in FLAT | {"supermarket", "construction"} and net.ridden_near(p, LANE_M + LANE_MARGIN_M):
            out[it["k"]] += 1
        elif it["k"] == "island" and net.on_carriageway(p):
            out["island_on_road"] += 1
        elif it["k"] in ("market", "newsstand") and not net.ridden_near(p, NEAR_NET_M):
            out[it["k"] + "_far"] += 1
        else:
            kept.append(it)
    return kept, dict(out)


def build(street, roads_osm, extent=None, furniture=None, graph=None, boroughs=None, context=None, buildings=None):
    """street_furniture.json: the v1 items (street) and, given the furniture layer, the v2 kinds. graph: graph.json (the ridden edges:
    their widths and the lane rule); boroughs: a boroughs.Boroughs (each item's `b`); context: street_context.build's stretches;
    buildings: [Polygon] as built (CCTV mounts, name plates on walls)."""
    roads = [(el["tags"], osmmod._bng(el["geometry"]), el["id"], el.get("nodes", []))
             for el in roads_osm.get("elements", []) if el["type"] == "way" and "highway" in el.get("tags", {}) and el.get("geometry")]
    mapped, dropped = mapped_items(street, roads)
    items = mapped + derived_signs(roads)
    net = Net(roads, graph, boroughs) if furniture is not None or boroughs is not None else None
    lane_out = {}
    if furniture is not None:
        v2, lost = v2_items(furniture, net, STRtree(buildings) if buildings else None)
        v2, lane_out = lane_clear(v2, net)
        items += v2
        for k, c in lost.items():
            dropped[k] = dropped.get(k, 0) + c
    if extent:
        e0, n0, e1, n1 = extent
        items = [i for i in items if e0 <= i["e"] < e1 and n0 <= i["n"] < n1]
    out, seen = [], set()
    for i in items:   # one item of a kind (sign, role, variant) per metre
        key = (i["k"], i.get("sign"), i.get("role"), i.get("v"), i.get("txt"), round(i["e"]), round(i["n"]))
        if key in seen:
            continue
        seen.add(key)
        r = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in i.items() if v not in (0, None) or k in ("brg", "face")}
        r["e"], r["n"] = round(i["e"], 2), round(i["n"], 2)
        if net is not None:
            if (b := net.borough((i["e"], i["n"]))):
                r["b"] = b
            if rc := net.rc((i["e"], i["n"])):
                r["rc"] = rc
        out.append(r)
    counts = defaultdict(int)
    for i in out:
        counts[i["k"] + (":" + i["sign"] if "sign" in i else "") + (":" + i["role"] if "role" in i else "")] += 1
    d = {"attribution": ATTRIBUTION + (ATTRIBUTION_V2 if furniture is not None else []) + ([boroughs.attribution] if boroughs else []),
         "items": out, "counts": dict(sorted(counts.items())), "dropped_on_centreline": dropped}
    if furniture is not None:
        d["version"] = 2
        d["dropped_in_lane"] = lane_out
    if context is not None:
        d["street_context"] = context
    return d


def run(area, out_dir, raw=None):
    from . import boroughs as boroughsmod, street_context
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    graph = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))
    roads = osmmod.fetch_area(area, extent, raw)
    street = osmmod.fetch_area(area, extent, raw, "_street", SELECTORS)
    furniture = osmmod.fetch_area(area, extent, raw, "_furniture", FURNITURE_SELECTORS)
    royal = [g for t, g, _ in osmmod.polygons(roads) if t.get("leisure") == "park" and "Royal Parks" in t.get("operator", "")]
    bor = boroughsmod.load(raw, royal)
    built = street_context.built_buildings(out_dir)
    context = street_context.run(area, out_dir, raw, graph, roads, bor, built)
    d = build(street, roads, extent, furniture, graph, bor, context, [g for _, g, _ in built])
    p = out_dir / "street_furniture.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['items'])} items {d['counts']}, left out on a centreline "
          f"{d['dropped_on_centreline']}, in a lane {d.get('dropped_in_lane')}")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write street_furniture.json beside an area's graph.json (needs the cached OSM)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
