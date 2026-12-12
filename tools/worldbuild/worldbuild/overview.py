"""Overview map context for the route picker: Thames, parks, major roads and labels around the network."""
import argparse
import json
from pathlib import Path

from shapely.geometry import LineString, Polygon, box
from shapely.ops import split

from . import osm as osmmod

ROOT = Path(__file__).resolve().parents[1]
MARGIN_M = 1500
MIN_ASPECT = 1.8     # width / height: the route picker's map pane is ~830x492 px, so a box this wide fills it at 1x (no bare sides)
TOL_M = 8.0          # Douglas-Peucker tolerance (the brief asks for 5-10 m)
MIN_PARK_M2 = 10_000
MIN_WATER_M2 = 1_000
MIN_HOLE_M2 = 1_000     # islands and lakes smaller than this are filled (about 30 m across: a few px at the map's closest zoom)
BIG_PARK_M2 = 200_000   # parks this big get a label
ROADS = ("primary", "secondary", "tertiary")
SELECTORS = ['way["highway"~"^(primary|secondary|tertiary)$"]'] + [
    f'{k}{s}' for k in ("way", "relation")
    for s in ('["leisure"~"^(park|garden)$"]', '["landuse"="grass"]', '["natural"="water"]', '["waterway"="riverbank"]')]
# Curated labels in BNG (landmarks and the Thames are not worth deriving from OSM).
CURATED = [("Buckingham Palace", 529120, 179720, "landmark"), ("Trafalgar Square", 530040, 180410, "landmark"),
           ("Marble Arch", 527900, 180960, "landmark"), ("Hyde Park Corner", 528310, 179900, "landmark"),
           ("Baker Street", 527960, 181800, "place"), ("The Mall", 529600, 180000, "place"),
           ("Ealing Broadway", 517771, 180739, "place"), ("Acton", 520035, 180167, "place"),
           ("Shepherd’s Bush", 523497, 179883, "place"), ("Notting Hill Gate", 525280, 180441, "place"),
           ("River Thames", 530430, 178950, "place")]


def network_bbox(graph):
    pts = [(n["e"], n["n"]) for n in graph["nodes"]] + [(p["e"], p["n"]) for e in graph["edges"] for p in e["points"]]
    es, ns = zip(*pts)
    return [min(es), min(ns), max(es), max(ns)]


def overview_bbox(graph):
    """The network bbox plus MARGIN_M each side, then widened east and west evenly until width / height >= MIN_ASPECT."""
    nb = network_bbox(graph)
    bb = [nb[0] - MARGIN_M, nb[1] - MARGIN_M, nb[2] + MARGIN_M, nb[3] + MARGIN_M]
    pad = max(0.0, (MIN_ASPECT * (bb[3] - bb[1]) - (bb[2] - bb[0])) / 2)
    return [bb[0] - pad, bb[1], bb[2] + pad, bb[3]]


def simplify(pts, tol=TOL_M):
    return [(float(x), float(y)) for x, y in LineString(pts).simplify(tol, preserve_topology=False).coords]


def _r(pts):
    return [[round(x), round(y)] for x, y in pts]


def _rings(g):
    return [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]


HOLELESS_DEPTH = 64   # cuts deep at most: a piece a cut cannot free of its hole (a degenerate split) is drawn without its holes


def holeless(poly, depth=0):
    """The polygon as hole-free pieces that tile it: each hole is cut through by a north-south line across its middle. The route map's
    triangulator takes simple rings only, so islands (holes in water) and lakes (holes in parks) stay open this way, and overview.json
    keeps its schema of plain rings. Past HOLELESS_DEPTH cuts a piece is its exterior (its holes filled), never endless recursion."""
    if not poly.interiors:
        return [poly]
    if depth >= HOLELESS_DEPTH:
        return [Polygon(poly.exterior)]
    x0, _, x1, _ = poly.interiors[0].bounds
    _, y0, _, y1 = poly.bounds
    cut = LineString([((x0 + x1) / 2, y0 - 1), ((x0 + x1) / 2, y1 + 1)])
    return [q for p in split(poly, cut).geoms if p.geom_type == "Polygon" and p.area > 0 for q in holeless(p, depth + 1)]


def build(osm, graph):
    bb = overview_bbox(graph)
    clip = box(*bb)
    out = {"bbox": bb, "water": [], "parks": [], "roads": [], "labels": []}
    for tags, pts, _ in osmmod.lines(osm):
        if tags["highway"] in ROADS:
            g = LineString(pts).intersection(clip)
            for ln in ([g] if g.geom_type == "LineString" else list(getattr(g, "geoms", []))):
                if ln.geom_type == "LineString" and ln.length > 0:
                    out["roads"].append({"cls": tags["highway"], "pts": _r(simplify(ln.coords))})
    for tags, geom, _ in osmmod.polygons(osm):
        park = tags.get("leisure") in ("park", "garden") or tags.get("landuse") == "grass"
        water = tags.get("natural") == "water" or tags.get("waterway") == "riverbank"
        if not (park or water):
            continue
        for poly in _rings(geom.buffer(0).intersection(clip)):
            if poly.area < (MIN_PARK_M2 if park else MIN_WATER_M2):
                continue
            kept = Polygon(poly.exterior, [h for h in poly.interiors if Polygon(h).area >= MIN_HOLE_M2])
            for piece in holeless(kept.simplify(TOL_M, preserve_topology=True)):
                ring = _r(piece.exterior.coords)
                ring = [p for i, p in enumerate(ring) if i == 0 or p != ring[i - 1]]   # rounding can repeat a point; the triangulator wants each once
                if len(ring) >= 4:
                    out["parks" if park else "water"].append(ring)
            if park and tags.get("name") and poly.area >= BIG_PARK_M2:
                c = poly.representative_point()
                out["labels"].append({"text": tags["name"], "e": round(c.x), "n": round(c.y), "kind": "park"})
    out["labels"] += [{"text": t, "e": e, "n": n, "kind": k} for t, e, n, k in CURATED
                      if bb[0] <= e <= bb[2] and bb[1] <= n <= bb[3]]
    return out


def run(area, out_dir):
    graph = json.loads((Path(out_dir) / "graph.json").read_text(encoding="utf-8"))
    bb = overview_bbox(graph)
    # The cache is named by its box: a changed margin or aspect fetches afresh instead of reusing a smaller area.
    osm = osmmod.fetch(bb, ROOT / "data" / "raw" / f"osm_{area}_overview_{'_'.join(str(round(v)) for v in bb)}.json", SELECTORS,
                       osmmod.pbf_path(area))
    d = build(osm, graph)
    p = Path(out_dir) / "overview.json"
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {p}: {p.stat().st_size} bytes, {len(d['water'])} water, {len(d['parks'])} parks, "
          f"{len(d['roads'])} roads, {len(d['labels'])} labels")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write overview.json beside an area's graph.json (needs OSM only)")
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    run(a.area, a.out)
