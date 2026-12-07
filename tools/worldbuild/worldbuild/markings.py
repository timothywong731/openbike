"""Road-marking data for the game: markings.json beside graph.json (B4/B5, read by OpenBike.Core.World.MarkingsData).

What the game's RoadMarkings needs from OSM, per carriageway way (keyed "osm-<way id>", as world.json's side streets): its class, lanes,
oneway or roundabout, bus and cycle lanes by side, the kerbside (double/single yellow, red route, parking bay) by side, turn lanes,
surface (setts, flags, gravel) and red surfacing; the ends where it gives way to a busier road; the OSM way under each stretch of every
graph edge; and the crossings (zebra, signals, cycle, plain). Optional extras from a node query (traffic signals at junctions, yellow
boxes) when its cache exists or Overpass answers. Sides are the way's own: left/right of its node order.
"""
import argparse
import json
from pathlib import Path

from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

from . import osm as osmmod
from .roads import NON_ROAD

ROOT = Path(__file__).resolve().parents[1]
# The Royal Parks' ceremonial red: The Mall's red asphalt runs round the Queen Victoria Memorial (Queen's Gardens, "Queens Gardens" in
# OSM), up Constitution Hill and along Spur Road. OSM tags almost none of it (surface:colour is on a handful of footways), so by name.
RED_NAMES = {"The Mall", "Constitution Hill", "Queen's Gardens", "Queens Gardens", "Spur Road"}
RANK = {"motorway": 9, "trunk": 8, "primary": 7, "secondary": 6, "tertiary": 5, "busway": 5, "unclassified": 4, "residential": 4,
        "living_street": 3, "service": 2}
SETT = {"sett", "cobblestone", "unhewn_cobblestone", "granite"}
GRAVEL = {"gravel", "fine_gravel", "compacted", "pebblestone"}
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


def lane_side(tags, key, oneway):
    """'left', 'right', 'both' or None for bus lanes (key 'busway') or cycle lanes (key 'cycleway'), in the way's own direction."""
    lane = {"busway": ("lane",), "cycleway": ("lane",)}[key]
    left = tags.get(f"{key}:left") in lane or tags.get(f"{key}:both") in lane
    right = tags.get(f"{key}:right") in lane or tags.get(f"{key}:both") in lane
    if tags.get(key) in lane:   # untagged side: the nearside of each direction (UK, left-hand traffic)
        left, right = True, right or oneway == 0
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
    if surf:
        rec["surf"] = surf
    if tags.get("surface:colour") == "red" or tags.get("name") in RED_NAMES:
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


def build(osm, graph, extent=None, nodes=None):
    """osm: the area's cached Overpass JSON; graph: graph.json; extent: (e0, n0, e1, n1) to keep; nodes: optional node query JSON."""
    clip = box(*extent) if extent else None
    ways, geoms, by_node = {}, {}, {}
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
        if t["highway"] in NON_ROAD:
            continue
        key = f"osm-{el['id']}"
        ways[key] = (t, way_record(t))
        geoms[key] = line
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
    out_ways = {}
    for key, (t, rec) in ways.items():
        if rank(t) < 0 and not rec.get("red") and not rec.get("surf"):
            continue   # cycleways, pedestrian streets and tracks: only their surface or colour matters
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
    osm = json.loads((raw / f"osm_{area}.json").read_text(encoding="utf-8"))
    nodes = None
    try:   # optional: junction signals and yellow boxes (Overpass is often at capacity; the markings stand without them)
        nodes = osmmod.fetch(extent, raw / f"osm_{area}_nodes.json", NODE_SELECTORS)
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
