"""Road-marking data for the game: markings.json beside graph.json (B4/B5, read by OpenBike.Core.World.MarkingsData).

What the game's RoadMarkings needs from OSM, per carriageway way (keyed "osm-<way id>", as world.json's side streets): its class, lanes,
oneway or roundabout, bus and cycle lanes by side, the kerbside (double/single yellow, red route, parking bay) by side, turn lanes,
surface (setts, flags, gravel) and red surfacing; the ends where it gives way to a busier road; the OSM way under each stretch of every
graph edge; and the crossings (zebra, signals, cycle, plain). Optional extras from a node query (traffic signals at junctions, yellow
boxes) when its cache exists or Overpass answers. Sides are the way's own: left/right of its node order.
"""
import argparse
import json
import tomllib
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree

from . import osm as osmmod
from .roads import NON_ROAD, highway_width, measured_widths, underground

ROOT = Path(__file__).resolve().parents[1]
# The Royal Parks' ceremonial red: The Mall's red asphalt runs round the Queen Victoria Memorial (Queen's Gardens, "Queens Gardens" in
# OSM), up Constitution Hill and along Spur Road. OSM tags almost none of it (surface:colour is on a handful of footways), so by name.
RED_NAMES = {"The Mall", "Constitution Hill", "Queen's Gardens", "Queens Gardens", "Spur Road"}
RANK = {"motorway": 9, "trunk": 8, "primary": 7, "secondary": 6, "tertiary": 5, "busway": 5, "unclassified": 4, "residential": 4,
        "living_street": 3, "service": 2}
SETT = {"sett", "cobblestone", "unhewn_cobblestone", "granite"}
GRAVEL = {"gravel", "fine_gravel", "compacted", "pebblestone"}
# A controlled crossing's clearance (its "clear"): how far its street runs on, each way, before another road's carriageway, so the game's
# RoadMarkings decides its zig-zags (a junction's signal crossing has none; a run ends short of a road's mouth) from the whole road set,
# the same in every chunk the street passes through. Roads: motor carriageways, less private accesses (zig-zags run across a
# driveway); a cycle track or footway is never a junction. Looked for this far: past the longest zig-zag area.
CLEAR_LOOK_M = 25.0
MEET_M = 0.05        # a crossing piece this near a road crosses it (OSM splits crossings at the road's node)
CLEAR_STEP_M = 0.05
PRIVATE = {"driveway", "parking_aisle", "drive-through"}
NODE_SELECTORS = ['node["highway"="traffic_signals"]', 'node["junction"="yellow_box"]', 'way["junction"="yellow_box"]']
ATTRIBUTION = ["Road markings after the Traffic Signs Regulations and General Directions 2016: Crown copyright, "
               "used under the Open Government Licence v3.0",
               "Road tags (c) OpenStreetMap contributors, ODbL"]


def rank(tags):
    hw = tags.get("highway", "")
    r = RANK.get(hw.removesuffix("_link"), -1)
    return r - 0.5 if hw.endswith("_link") and r >= 0 else r


def _int(v):
    try:
        return int(str(v).split(";")[0])
    except ValueError:
        return None


def kerbside(tags, side):
    """'dy' double yellow, 'sy' single yellow, 'dr' red route, 'bay' parking bay, or None, for side 'left'/'right'."""
    def get(key):
        return tags.get(f"parking:{side}:{key}" if key else f"parking:{side}") or tags.get(f"parking:both:{key}" if key else "parking:both")
    restriction = get("restriction")
    if restriction == "no_stopping":
        return "dr"
    if restriction == "no_parking":
        return "sy" if get("restriction:conditional") else "dy"
    parking = get("")
    if parking in ("lane", "street_side", "on_street", "half_on_kerb"):
        return "bay"
    if parking == "no":
        return "dy"
    old = tags.get(f"parking:lane:{side}") or tags.get("parking:lane:both")   # the older parking:lane scheme
    if old in ("no_stopping", "fire_lane"):
        return "dr"
    if old == "no_parking":
        return "dy"
    if old in ("parallel", "diagonal", "perpendicular", "marked"):
        return "bay"
    return None


def lane_side(tags, key, oneway, value="lane"):
    """'left', 'right', 'both' or None for bus lanes (key 'busway') or cycle lanes (key 'cycleway'), in the way's own direction."""
    # A specific side overrides a general tag, including "no" and tracks drawn as separate ways.
    default = tags.get(key)
    left = tags.get(f"{key}:left", tags.get(f"{key}:both", default)) == value
    right = tags.get(f"{key}:right", tags.get(f"{key}:both", default if not oneway else None)) == value
    if oneway == -1:
        left, right = right, left
    return "both" if left and right else "left" if left else "right" if right else None


def bus_lanes(tags, oneway):
    """'left', 'right', 'both' or None for bus lanes in the lanes scheme, in the way's own sides: psv:lanes / bus:lanes (and their
    :forward/:backward) with 'designated' in a direction's first (leftmost, nearside) lane; lanes:psv / lanes:bus (and :forward/:backward)
    above 0, a nearside lane in that direction. A plain tag on a one-way is its direction; on a two-way road psv:lanes lists every lane left
    to right along the way (its first is the forward nearside, its last the backward one) and lanes:psv counts both directions."""
    fwd = bwd = False
    for mode in ("psv", "bus"):
        for suffix, direction in ((":forward", 1), (":backward", -1), ("", oneway)):
            lanes = [v.strip() for v in tags.get(f"{mode}:lanes{suffix}", "").split("|")]
            count = _int(tags.get(f"lanes:{mode}{suffix}", "")) or 0
            if suffix == "" and oneway == 0:   # both directions in one tag
                fwd |= lanes[0] == "designated" or count >= 2
                bwd |= len(lanes) > 1 and lanes[-1] == "designated" or count >= 2
                continue
            hit = lanes[0] == "designated" or count > 0
            fwd |= hit and direction == 1
            bwd |= hit and direction == -1
    # UK: the forward direction's nearside is the way's left, the backward direction's its right
    return "both" if fwd and bwd else "left" if fwd else "right" if bwd else None


def _merge(a, b):
    sides = {x for v in (a, b) if v for x in (("left", "right") if v == "both" else (v,))}
    return "both" if len(sides) == 2 else sides.pop() if sides else None


def way_record(tags):
    rec = {"hw": tags["highway"]}
    roundabout = tags.get("junction") in ("roundabout", "circular")
    ow = tags.get("oneway", "")
    oneway = 1 if ow in ("yes", "1", "true") or roundabout else -1 if ow == "-1" else 0
    if oneway:
        rec["oneway"] = oneway
    if roundabout:
        rec["round"] = 1
    for k, out in (("lanes", "lanes"), ("lanes:forward", "fwd"), ("lanes:backward", "bwd")):
        if (v := _int(tags.get(k, ""))) is not None:
            rec[out] = v
    if tags.get("lane_markings") == "no":
        rec["nolines"] = 1
    if s := _merge(lane_side(tags, "busway", oneway), bus_lanes(tags, oneway)):
        rec["bus"] = s
    if s := lane_side(tags, "cycleway", oneway):
        rec["cycle"] = s
    if s := lane_side(tags, "cycleway", oneway, "track"):
        rec["track"] = s
    for side, out in (("left", "kerb_l"), ("right", "kerb_r")):
        if k := kerbside(tags, side):
            rec[out] = k
    f = tags.get("turn:lanes:forward") or (tags.get("turn:lanes") if oneway else None)
    b = tags.get("turn:lanes:backward")
    if f:
        rec["turn_f"] = f
    if b:
        rec["turn_b"] = b
    s = tags.get("surface", "")
    surf = "sett" if s in SETT else "flags" if s == "paving_stones" else "gravel" if s in GRAVEL else None
    if tags["highway"] in ("path", "footway"):
        # The clipped walking paths carry the geometry. Only retain surface and width here.
        shared = tags.get("bicycle") == "designated"
        width = highway_width(tags) if "width" in tags else 3 if shared else 1.8
        rec["path_m"] = round(max(0.9, min(width, 4.5)), 2)
        if shared and tags.get("segregated") == "yes":
            rec["split"] = 1
        if not s:
            surf = "gravel" if tags["highway"] == "path" else "flags"
    if not s and tags.get("service") == "alley":
        surf = "sett"
    if surf:
        rec["surf"] = surf
    if tags.get("surface:colour") == "red" or (tags.get("name") in RED_NAMES and tags.get("ref") != "A4020"):  # Ealing also has The Mall
        rec["red"] = 1
    return rec


def crossing_kind(tags):
    """'zebra', 'signals', 'cycle' (a marked cycle crossing: squares), 'plain' (dropped kerbs and tactile only) or None."""
    c, m = tags.get("crossing", ""), tags.get("crossing:markings", "")
    cycle = tags.get("highway") == "cycleway" or tags.get("cycleway") == "crossing"
    if c == "traffic_signals":
        return "signals"
    if c == "zebra" or "zebra" in m:
        return "zebra"
    if cycle and (c in ("marked", "uncontrolled") or m in ("dots", "dashes", "yes", "lines")):
        return "cycle"
    if c in ("unmarked", "uncontrolled", "marked") or m in ("yes", "lines", "dashes", "dots", "surface"):
        return "plain"
    return None


def _r(v):
    return round(v, 2)


def _leaving(line, at_start, reach=6.0):
    """The unit heading out of a line at one end, from about reach metres in."""
    end = np.asarray(line.coords[0 if at_start else -1][:2])
    q = line.interpolate(min(reach, line.length) if at_start else max(line.length - reach, 0))
    d = end - (q.x, q.y)
    return d / max(np.hypot(*d), 1e-9)


def _street(key, geoms, ends, by_node, reach=CLEAR_LOOK_M + 10):
    """The way with the ways that carry it straight on at either end (an end node shared with an end of theirs, heading on within 40
    degrees), grown about reach metres each way: (one line, its ways)."""
    keys, coords = [key], list(geoms[key].coords)
    for at_start in (True, False):
        cur, first, grown = key, at_start, 0.0
        while grown < reach and ends[cur][0] != ends[cur][1]:
            out, nid = _leaving(geoms[cur], first), ends[cur][0 if first else 1]
            nxt = max(((k, i == 0) for k, i, n in by_node.get(nid, []) if k not in keys and i in (0, n - 1) and ends[k][0] != ends[k][1]),
                      key=lambda x: -float(out @ _leaving(geoms[x[0]], x[1])), default=None)
            if nxt is None or -float(out @ _leaving(geoms[nxt[0]], nxt[1])) < 0.766:
                break
            k, entered_first = nxt
            pts = list(geoms[k].coords)[:: 1 if entered_first else -1]   # from the shared node on
            coords = pts[:0:-1] + coords if at_start else coords + pts[1:]
            keys.append(k)
            grown += geoms[k].length
            cur, first = k, not entered_first
    return LineString(coords), keys


def _clear(street, s0, half, roads, sign):
    """Metres from s0 along the street (sign: which way) its centre and both kerb lines stay off the roads (a polygon): the last clear
    step before one; CLEAR_LOOK_M when none comes, or the street ends first."""
    q = np.arange(0, CLEAR_LOOK_M + CLEAR_STEP_M / 2, CLEAR_STEP_M)
    s = s0 + sign * q
    keep = (s >= 0) & (s <= street.length)
    q, s = q[keep], s[keep]
    p = shapely.get_coordinates(shapely.line_interpolate_point(street, s))
    t = shapely.get_coordinates(shapely.line_interpolate_point(street, np.minimum(s + 0.5, street.length))) - \
        shapely.get_coordinates(shapely.line_interpolate_point(street, np.maximum(s - 0.5, 0)))
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], axis=1) * (half + 0.1)
    hit = np.zeros(len(q), bool)
    for o in (0, 1, -1):
        hit |= shapely.contains_xy(roads, p[:, 0] + o * n[:, 0], p[:, 1] + o * n[:, 1])
    if not hit.any():
        return CLEAR_LOOK_M
    i = int(np.argmax(hit))
    return float(q[i - 1]) if i > 0 else 0.0


def clearances(crossings, ways, geoms, ends, by_node):
    """Sets each zebra and signal crossing's "clear" (absent: clear both ways): [left, right], metres along the street it crosses to
    another road's carriageway on the side left and right of the crossing as drawn (its first point to its last), up to CLEAR_LOOK_M.
    The street: the road ways the crossing crosses, each carried on straight; another road: a road way not of the street (nor named
    like it: a dual carriageway's other half) as wide as OSM says (roads.highway_width). A crossing of no road (a cycle track's) has
    none."""
    keys = list(geoms)
    tree = STRtree([geoms[k] for k in keys])
    road = {k for k, (t, _) in ways.items() if rank(t) >= 0 and t.get("service") not in PRIVATE}
    for c in crossings:
        if c["kind"] not in ("zebra", "signals"):
            continue
        line = LineString(c["points"])
        # dwithin: OSM splits a crossing at the road's node, and a piece may end a few millimetres short of it once projected
        crossed = [k for k in (keys[i] for i in tree.query(line, predicate="dwithin", distance=MEET_M)) if k in road]
        d = np.subtract(c["points"][-1], c["points"][0])
        clear = [CLEAR_LOOK_M, CLEAR_LOOK_M]
        for k in crossed:
            street, own = _street(k, geoms, ends, by_node)
            x = street.intersection(line)
            if x.is_empty and street.distance(line) > MEET_M:
                continue
            s0 = street.project(nearest_points(street, line)[0] if x.is_empty
                                else shapely.get_geometry(x, 0) if x.geom_type.startswith("Multi") else x.representative_point())
            name = ways[k][0].get("name")
            near = [keys[i] for i in tree.query(Point(street.interpolate(s0)).buffer(CLEAR_LOOK_M + 30))]
            others = [geoms[o].buffer(highway_width(ways[o][0]) / 2 + 0.05) for o in near
                      if o in road and o not in own and not (name and ways[o][0].get("name") == name)]
            if not others:
                continue
            roads = unary_union(others)
            shapely.prepare(roads)
            ahead = street.interpolate(min(s0 + 0.5, street.length)).coords[0]
            back = street.interpolate(max(s0 - 0.5, 0)).coords[0]
            left = float(d[0] * (ahead[1] - back[1]) - d[1] * (ahead[0] - back[0])) > 0   # ahead along the street lies left of the line
            half = highway_width(ways[k][0]) / 2
            fwd, bwd = _clear(street, s0, half, roads, 1), _clear(street, s0, half, roads, -1)
            clear = [min(clear[0], fwd if left else bwd), min(clear[1], bwd if left else fwd)]
        if min(clear) < CLEAR_LOOK_M:   # absent: clear both ways
            c["clear"] = [_r(v) for v in clear]


def build(osm, graph, extent=None, nodes=None):
    """osm: the area's cached Overpass JSON; graph: graph.json; extent: (e0, n0, e1, n1) to keep; nodes: optional node query JSON."""
    clip = box(*extent) if extent else None
    ways, geoms, by_node, ends, out_ways = {}, {}, {}, {}, {}
    crossings = []
    for el in osm["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or "highway" not in t or len(el.get("geometry", [])) < 2:
            continue
        pts = osmmod._bng(el["geometry"])
        line = LineString(pts)
        if clip is not None and not line.intersects(clip):
            continue
        if t.get("footway") == "crossing" or t.get("cycleway") == "crossing" or (t["highway"] in ("footway", "cycleway", "path") and "crossing" in t):
            if kind := crossing_kind(t):
                c = {"kind": kind, "points": [[_r(e), _r(n)] for e, n in pts]}
                if t.get("crossing:island") == "yes":
                    c["island"] = 1
                if t.get("tactile_paving") == "no":
                    c["tactile"] = 0
                crossings.append(c)
            continue
        if t["highway"] in ("footway", "path") and not underground(t) and t.get("bridge", "no") == "no" and t.get("area") != "yes":
            out_ways[f"osm-{el['id']}"] = way_record(t)
        if t["highway"] in NON_ROAD or underground(t):   # a tunnel is neither drawn (chunks.side_streets) nor marked
            continue
        key = f"osm-{el['id']}"
        ways[key] = (t, way_record(t))
        geoms[key] = line
        nids = el.get("nodes") or [None]
        ends[key] = nids[0], nids[-1]
        for i, nid in enumerate(el.get("nodes", [])):
            by_node.setdefault(nid, []).append((key, i, len(el["nodes"])))
    # Give-way ends: a way ends on a busier road (or on the middle of an equal one, a T junction's stem), never at a roundabout's own
    # joints. The point is the way's end node; the game sets the line back to the busier road's kerb.
    giveway = {}
    for nid, at in by_node.items():
        for key, i, n in at:
            if i not in (0, n - 1):
                continue
            t, rec = ways[key]
            r = rank(t)
            if r < 2 or rec.get("round"):
                continue
            others = [(k, j, m) for k, j, m in at if k != key]
            if any(ways[k][1].get("round") or rank(ways[k][0]) > r or (rank(ways[k][0]) == r and 0 < j < m - 1) for k, j, m in others):
                e, nn = geoms[key].coords[0 if i == 0 else -1]
                giveway.setdefault(key, []).append([_r(e), _r(nn)])
    for key, (t, rec) in ways.items():
        if rank(t) < 0 and t["highway"] != "cycleway" and not rec.get("red") and not rec.get("surf"):
            continue   # other paths only need their surface or colour
        if key in giveway:
            rec["giveway"] = giveway[key]
        out_ways[key] = rec
    # Each graph edge's stretches: the nearest carriageway way under its points (same name first), merged into runs.
    keys = list(geoms)
    tree = STRtree([geoms[k] for k in keys])
    edges = {}
    for e in graph["edges"]:
        pts = [(p["e"], p["n"]) for p in e["points"]]
        cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            cum.append(cum[-1] + ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
        reach = max(6.0, e.get("widthM", 7) / 2 + 2)
        runs = []
        for k, p in enumerate(pts):
            near = [keys[i] for i in tree.query(Point(p).buffer(reach))]
            near = [w for w in near if geoms[w].distance(Point(p)) <= reach and ways[w][0]["highway"] not in ("footway", "steps")]
            if not near:
                continue
            # Parallel cycle tracks may share the road name. Do not copy their lane count onto a motor road.
            if e.get("cars"):
                near = [w for w in near if rank(ways[w][0]) >= 0] or near
            best = min(near, key=lambda w: (ways[w][0].get("name", "") != e.get("roadName", ""), geoms[w].distance(Point(p))))
            if runs and runs[-1]["way"] == best:
                runs[-1]["to"] = _r(cum[k])
            else:
                q = pts[min(k + 1, len(pts) - 1)] if k + 1 < len(pts) else p
                prev = pts[max(k - 1, 0)]
                g = geoms[best]
                s0, s1 = g.project(Point(prev)), g.project(Point(q))
                runs.append({"from": _r(cum[k]), "to": _r(cum[k]), "way": best, **({"rev": 1} if s1 < s0 else {})})
        edges[e["id"]] = [r for r in runs if r["to"] - r["from"] >= 4 or len(runs) == 1]
    clearances(crossings, ways, geoms, ends, by_node)
    out = {"attribution": ATTRIBUTION, "ways": out_ways, "edges": edges, "crossings": crossings}
    if nodes:
        signals, boxes = [], []
        for el in nodes.get("elements", []):
            t = el.get("tags", {})
            if el["type"] == "node":
                e, n = osmmod._bng([el])[0]
                if clip is not None and not clip.contains(Point(e, n)):
                    continue
                if t.get("highway") == "traffic_signals":
                    signals.append([_r(e), _r(n)])
                if t.get("junction") == "yellow_box":
                    boxes.append([_r(e), _r(n)])
            elif el["type"] == "way" and len(el.get("geometry", [])) >= 3:
                c = LineString(osmmod._bng(el["geometry"])).centroid
                boxes.append([_r(c.x), _r(c.y)])
        out["signals"], out["boxes"] = signals, boxes
    return out


def run(area, out_dir, raw=None):
    raw = Path(raw) if raw else ROOT / "data" / "raw"
    out_dir = Path(out_dir)
    graph = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))
    ix = json.loads((out_dir / "chunks" / "index.json").read_text(encoding="utf-8"))
    extent = (min(c["e0"] for c in ix["chunks"]), min(c["n0"] for c in ix["chunks"]),
              max(c["e1"] for c in ix["chunks"]), max(c["n1"] for c in ix["chunks"]))
    toml = ROOT / "areas" / f"{area}.toml"
    widths = tomllib.loads(toml.read_text(encoding="utf-8")).get("widths", []) if toml.exists() else []
    osm = measured_widths(osmmod.fetch_area(area, extent, raw), widths)   # as build_area draws them
    nodes = None
    try:   # optional: junction signals and yellow boxes (Overpass is often at capacity; the markings stand without them)
        nodes = osmmod.fetch_area(area, extent, raw, "_nodes", NODE_SELECTORS)
    except Exception as ex:   # noqa: BLE001 - any network failure leaves the optional extras out
        print(f"node query skipped ({ex}): no junction signals or yellow boxes")
    d = build(osm, graph, extent, nodes)
    p = out_dir / "markings.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    kinds = {}
    for c in d["crossings"]:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['ways'])} ways, {sum(len(w.get('giveway', [])) for w in d['ways'].values())} "
          f"give-way ends, crossings {kinds}, {len(d['edges'])} edges, signals {len(d.get('signals', []))}, boxes {len(d.get('boxes', []))}")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write markings.json beside an area's graph.json (needs the cached OSM)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw", help="the OSM cache folder (default tools/worldbuild/data/raw)")
    a = ap.parse_args()
    run(a.area, a.out, a.raw)
