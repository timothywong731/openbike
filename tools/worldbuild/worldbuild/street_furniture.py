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
"""
import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from . import osm as osmmod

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


def build(street, roads_osm, extent=None):
    roads = [(el["tags"], osmmod._bng(el["geometry"]), el["id"], el.get("nodes", []))
             for el in roads_osm.get("elements", []) if el["type"] == "way" and "highway" in el.get("tags", {}) and el.get("geometry")]
    mapped, dropped = mapped_items(street, roads)
    items = mapped + derived_signs(roads)
    if extent:
        e0, n0, e1, n1 = extent
        items = [i for i in items if e0 <= i["e"] < e1 and n0 <= i["n"] < n1]
    out, seen = [], set()
    for i in items:   # one item of a kind per metre
        key = (i["k"], i.get("sign"), round(i["e"]), round(i["n"]))
        if key in seen:
            continue
        seen.add(key)
        r = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in i.items() if v not in (0, None)}
        r["e"], r["n"] = round(i["e"], 2), round(i["n"], 2)
        out.append(r)
    counts = defaultdict(int)
    for i in out:
        counts[i["k"] + (":" + i["sign"] if "sign" in i else "")] += 1
    return {"attribution": ATTRIBUTION, "items": out, "counts": dict(sorted(counts.items())), "dropped_on_centreline": dropped}


def run(area, out_dir, raw=None):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    roads = json.loads((raw / f"osm_{area}.json").read_text(encoding="utf-8"))
    street = osmmod.fetch(extent, raw / f"osm_{area}_street.json", SELECTORS)
    d = build(street, roads, extent)
    p = out_dir / "street_furniture.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['items'])} items {d['counts']}, left out on a centreline {d['dropped_on_centreline']}")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write street_furniture.json beside an area's graph.json (needs the cached OSM)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
