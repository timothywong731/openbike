"""python -m worldbuild.vegetation london_p1 --out ../../game/world_data/london_p1  (run from tools/worldbuild)

vegetation.json beside world.json / chunks/: what OSM says about the plants, for the game's tree species and understorey.
  genera:     {genus: [[e, n], ...]}  OSM trees tagged genus/species/taxon (or leaf_type=needleleaved), at exactly the (e, n)
              scatter writes into world.json (where it stepped one off a road or a wall, there), so the game matches a tree
              by value (Core's TreeSpecies maps the genus). Run after build_area.
  hedges:     [[[e, n], ...]]         barrier=hedge lines
  flowerbeds: [[[e, n], ...]]         landuse=flowerbed outer rings
  gardens:    [[[e, n], ...]]         leisure=garden outer rings: garden squares, without residential/private back gardens, specks,
                                      and landscaped grounds (tourism=park or over 10 ha, such as Buckingham Palace Garden)
  flowerbed_holes, garden_holes: [[[[e, n], ...], ...]]  each ring's inner rings (a multipolygon's, 1 m² or more), in the rings' order
  paved_parks: [[[e, n], ...]]        the paved highway areas' parts inside a park or garden (landcover paints them paving, not
                                      grass): a park lantern may stand there (Canada Gate's apron, the Serpentine's paved shore)
  woods, scrubs, heaths: [[[e, n], ...]]  the woods (natural=wood, landuse=forest), scrub and open ground (heath, grassland, meadow)
                                      as one union per kind, cut to the chunks (a network area) or the box: the game's understorey
                                      (shrubs under the trees, thickets, a heath's scattered bushes and its ground) and woodland species
  wood_holes, scrub_holes, heath_holes: as garden_holes
Hedges and flowerbeds come from one extra Overpass query, cached as data/raw/osm_<area>_vegetation.json; the trees and gardens from
build_area's caches, a network area's forests, heaths and tree rows from its greenery layer (build_area.network_greenery). The file is optional: without it the game picks species by place alone and plants no OSM hedges or beds."""
import argparse
import json
import tomllib
from pathlib import Path

import numpy as np

from shapely.geometry import LineString, MultiLineString, Polygon, box

from shapely.ops import unary_union

from . import landcover, osm as osmmod, scatter, street_trees, woodland

ROOT = Path(__file__).resolve().parents[1]
QUERY = ['way["barrier"="hedge"]', 'way["landuse"="flowerbed"]', 'relation["landuse"="flowerbed"]']
BACK_GARDENS = {"residential", "private"}
MIN_GARDEN_M2, MAX_GARDEN_M2 = 150, 100_000   # Queen Mary's Gardens (5.8 ha) and Belgrave Square stay; the Palace's 18 ha goes
MIN_HOLE_M2 = 1
MIN_WILD_M2 = 50   # a wood, scrub or heath smaller than this is a verge's clump: no understorey
WILD = {"woods": "wood", "scrubs": "scrub", "heaths": "heath"}   # vegetation.json key: woodland.kind


def genus(tags):
    """The lower-case genus from genus, species or taxon (their first word), else "needleleaved" from leaf_type, else None."""
    for key in ("genus", "species", "taxon"):
        word = (tags.get(key) or "").strip().split(" ")[0].lower()
        if word.isalpha() and word.isascii():
            return word
    return "needleleaved" if tags.get("leaf_type") == "needleleaved" else None


def trees(osm, bbox):
    """{genus: [[e, n], ...]} for the tagged trees inside bbox, (e, n) as scatter.trees writes them."""
    nodes = [el for el in osm["elements"] if el["type"] == "node" and el.get("tags", {}).get("natural") == "tree"]
    out = {}
    for el, (e, n) in zip(nodes, scatter._node_bng(osm)):   # the same nodes in the same order, converted as world.json's
        g = genus(el["tags"])
        if g and bbox[0] <= e <= bbox[2] and bbox[1] <= n <= bbox[3]:
            out.setdefault(g, []).append([round(e, 2), round(n, 2)])
    return out


def snap(genera, planted):
    """genera with each point not at a planted tree ([e, n, ...], world.json's) moved onto a planted tree within scatter's reach (an OSM
    tree stepped off a road or a wall, at any depth for a real tree), one genus to a planted tree: exact matches first, then the nearest
    pairs. One with none that near (a dropped tree) stays, matching nothing."""
    xy = np.array([t[:2] for t in planted]).reshape(-1, 2)
    index = {tuple(p): i for i, p in enumerate(xy.tolist())}
    pts = [(g, k, p) for g, ps in genera.items() for k, p in enumerate(ps)]
    out = {g: list(ps) for g, ps in genera.items()}
    taken = {index[tuple(p)] for _, _, p in pts if tuple(p) in index}
    pairs = []
    for j, (_, _, p) in enumerate(pts):
        if tuple(p) not in index and len(xy):
            d = np.hypot(*(xy - p).T)
            pairs += [(float(d[i]), j, int(i)) for i in np.flatnonzero(d <= scatter.STEP_REACH_M)]
    pairs.sort()
    moved = set()
    for d, j, i in pairs:   # ponytail: greedy nearest-first, not an optimal assignment; trees a few metres apart rarely compete
        if j not in moved and i not in taken:
            g, k, _ = pts[j]
            out[g][k] = xy[i].tolist()
            moved.add(j)
            taken.add(i)
    return out


def _coords(geom):
    return [[round(x, 1), round(y, 1)] for x, y in geom.coords]


def build_layers(veg, base, bbox, greenery=None, extent=None):
    """Hedges and flowerbeds from the vegetation query, gardens from the area's OSM, clipped to bbox; the woods, scrubs and heaths
    from the area's OSM and its greenery layer, cut to extent (a shapely area: a network's chunks; default bbox)."""
    clip = box(*bbox)
    hedges = []
    for el in veg["elements"]:
        if el["type"] == "way" and el.get("tags", {}).get("barrier") == "hedge" and len(el.get("geometry", [])) > 1:
            cut = LineString(osmmod._bng(el["geometry"])).intersection(clip)
            hedges += [_coords(g) for g in getattr(cut, "geoms", [cut]) if g.geom_type == "LineString" and g.length >= 1]

    def rings(osm, keep, min_m2, max_m2=float("inf")):
        out, holes = [], []
        for tags, geom, _ in osmmod.polygons(osm):
            if keep(tags) and geom.area <= max_m2:   # the whole shape's area, before the clip
                cut = geom.intersection(clip)
                for p in getattr(cut, "geoms", [cut]):
                    if p.geom_type == "Polygon" and p.area >= min_m2:
                        out.append(_coords(p.exterior))
                        holes.append([_coords(r) for r in p.interiors if Polygon(r).area >= MIN_HOLE_M2])
        return out, holes

    beds, bed_holes = rings(veg, lambda t: t.get("landuse") == "flowerbed", 1)
    gardens, garden_holes = rings(base, lambda t: t.get("leisure") == "garden" and t.get("garden:type") not in BACK_GARDENS
                                  and t.get("tourism") != "park", MIN_GARDEN_M2, MAX_GARDEN_M2)
    parks = unary_union([g for t, g, _ in osmmod.polygons(base) if t.get("leisure") in ("park", "garden")])
    paved = unary_union([g for _, g in landcover._paved_areas(base)]).intersection(parks).intersection(clip)
    paved_parks = [_coords(p.exterior) for p in getattr(paved, "geoms", [paved]) if p.geom_type == "Polygon" and p.area >= 1]
    out = {"hedges": hedges, "flowerbeds": beds, "gardens": gardens, "flowerbed_holes": bed_holes, "garden_holes": garden_holes,
           "paved_parks": paved_parks}
    wild = {"elements": base["elements"] + (greenery or {"elements": []})["elements"]}
    cut = clip if extent is None else extent.intersection(clip)
    for key, kind in WILD.items():
        u = unary_union([g.buffer(0) for t, g, _ in osmmod.polygons(wild) if woodland.kind(t) == kind]).intersection(cut)
        ps = [p for p in getattr(u, "geoms", [u]) if p.geom_type == "Polygon" and p.area >= MIN_WILD_M2]
        out[key] = [_coords(p.exterior) for p in ps]
        out[key[:-1] + "_holes"] = [[_coords(r) for r in p.interiors if Polygon(r).area >= MIN_HOLE_M2] for p in ps]
    return out

def build(area, out_dir):
    bbox = tuple(tomllib.loads((ROOT / "areas" / f"{area}.toml").read_text(encoding="utf-8"))["bbox_bng"])
    raw = ROOT / "data" / "raw"
    base = osmmod.fetch_area(area, bbox, raw)
    feats = osmmod.fetch_area(area, bbox, raw, "_features", osmmod.FEATURE_QUERY)
    veg = osmmod.fetch_area(area, bbox, raw, "_vegetation", QUERY)
    out = Path(out_dir)
    world = [out / "world.json"] if (out / "world.json").exists() else sorted(out.glob("chunks/*/world.json"))
    planted = [t for f in world for t in json.loads(f.read_text(encoding="utf-8"))["trees"]]
    greenery = extent = None
    if (out / "graph.json").exists():   # a network area's chunks plant the borough street trees and the tree rows too (build_area)
        from .build_area import network_greenery
        g = json.loads((out / "graph.json").read_text(encoding="utf-8"))
        net = MultiLineString([[(q["e"], q["n"]) for q in e["points"]] for e in g["edges"]])
        feats = {"elements": feats["elements"] + street_trees.nodes(feats, net)}
        greenery = network_greenery(area, bbox, feats)
        feats = {"elements": feats["elements"] + [el for el in greenery["elements"] if el["type"] == "node"]}
        index = json.loads((out / "chunks" / "index.json").read_text(encoding="utf-8"))
        extent = unary_union([box(c["e0"], c["n0"], c["e1"], c["n1"]) for c in index["chunks"]])
    data = {"genera": snap(trees(feats, bbox), planted), **build_layers(veg, base, bbox, greenery, extent)}
    (out / "vegetation.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out / 'vegetation.json'}: {sum(map(len, data['genera'].values()))} tagged trees in {len(data['genera'])} genera, "
          f"{len(data['hedges'])} hedges, {len(data['flowerbeds'])} flowerbeds, {len(data['gardens'])} gardens, "
          f"{len(data['paved_parks'])} paved park areas, {len(data['woods'])} woods, {len(data['scrubs'])} scrubs, {len(data['heaths'])} heaths")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("area")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    build(a.area, a.out)
