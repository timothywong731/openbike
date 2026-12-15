import numpy as np
import shapely
from rasterio.features import rasterize as _rasterize, sieve
from rasterio.transform import from_origin
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import osm as osmmod, woodland
from .roads import NON_ROAD, highway_width, underground

URBAN, GRASS, WATER, WOOD, ROAD = 0, 1, 2, 3, 4
ALONG_M = 3.0   # a bridge way lying wholly this close to a ridden centreline carries that road (its deck)
ISLAND_CELLS = 4   # grass or wood this small ringed by road (16 m2) is a junction's island or corner, not a lawn
TREE_GRASS_M = 3.0   # a park tree on road ground off every drawn ribbon stands in grass this far round its trunk
DECK_M = 3.0    # a deck reaches this far past its way's half width: over elevation.burn_road's 2 m, with the centreline's wander
CLASSES = {"0": "urban", "1": "grass", "2": "water", "3": "wood", "4": "road"}


def _tf(info):
    # grid nodes are cell centres; rasterio rows run north->south, so callers flip the result
    c, rows = info["cell_m"], info["rows"]
    return from_origin(info["e0"] - c / 2, info["n0"] + (rows - 1) * c + c / 2, c, c)


def _mask(geoms, info):
    m = _rasterize([(g, 1) for g in geoms], out_shape=(info["rows"], info["cols"]), transform=_tf(info), dtype="uint8")
    return m[::-1] == 1


def park_side_to_grass(lc, info, centre, reach=25.0):
    """Urban cells within `reach` m of the loop centreline, on the inside of the loop, become grass (road/water kept)."""
    band = Polygon(centre).intersection(LineString(list(centre) + [centre[0]]).buffer(reach))
    lc[_mask([band], info) & (lc == URBAN)] = GRASS


def grass_under_trees(lc, info, trees, parks, ribbons):
    """Road cells within TREE_GRASS_M of a tree (trees: [(e, n)]) in a park (parks: polygons), off every drawn ribbon (ribbons: their
    union), made grass. An OSM tree is kept where it is mapped, or stepped just past a kerb (scatter.trees), and the road paint
    (wider than a network edge's drawn ribbon) and islands_to_road left it on bare asphalt-coloured ground in the park: West Carriage
    Drive's verge, Alexandra Gate's junction (0.18)."""
    discs = [Point(e, n).buffer(TREE_GRASS_M) for e, n in trees if any(p.contains(Point(e, n)) for p in parks)]
    if discs:
        lc[_mask([unary_union(discs).difference(ribbons)], info) & (lc == ROAD)] = GRASS


def decks(osm, net):
    """The bridge decks the network rides: each bridge highway way lying wholly within ALONG_M of a centreline in net (not a
    footway beside it, nor a footbridge across it), buffered flat-capped over the burn's reach, so the burn stops at its ends."""
    out = []
    for tags, pts, _ in osmmod.lines(osm):
        if tags.get("bridge", "no") == "no" or len(pts) < 2:
            continue
        way = LineString(pts)
        if shapely.distance(net, shapely.points(shapely.get_coordinates(way.segmentize(2.0)))).max() <= ALONG_M:
            out.append(way.buffer(highway_width(tags) / 2 + DECK_M, cap_style="flat"))
    return unary_union(out) if out else None


def under_decks(lc, info, deck):
    """Land under a deck is paving (the path under a footway arch), its water kept: no lamp, bench or bush stands there."""
    if deck is not None and not deck.is_empty:
        lc[_mask([deck], info) & (lc != WATER)] = URBAN


def lower_under_water(heights, info, bodies, drop=0.5):
    """Push terrain below each water polygon's level so the flat water surface never meets the DEM."""
    for poly, h in bodies:
        m = _mask([poly], info)
        heights[m] = np.minimum(heights[m], h - drop)


UNPAVED = {"unpaved", "grass", "dirt", "earth", "ground", "mud", "sand", "gravel", "fine_gravel", "compacted", "pebblestone", "woodchips",
           "grass_paver"}


def _paved_areas(osm):
    """(asphalt?, polygon) for each paved highway area (area=yes footway, pedestrian, path, cycleway, service; no surface tag reads
    paved). side_streets draws none of them: their outline is no street."""
    for el in osm["elements"]:
        t, g = el.get("tags", {}), el.get("geometry", [])
        if (el["type"] == "way" and t.get("area") == "yes" and t.get("highway") in ("footway", "pedestrian", "path", "cycleway", "service", "services")
                and t.get("surface") not in UNPAVED and len(g) >= 4 and g[0] == g[-1]):
            yield t.get("surface") == "asphalt", Polygon(osmmod._bng(g)).buffer(0)


def rasterize(osm, info, water_under_bridges=True) -> np.ndarray:
    """uint8 [rows, cols] on the terrain grid (row 0 = south). Paint order: grass, wood, water, road (never a tunnel). A paved highway area is
    never grass or wood: asphalt ones are road, the rest paving (Canada Gate's apron in Green Park)."""
    rows, cols = info["rows"], info["cols"]
    tf = _tf(info)
    shapes = {GRASS: [], WOOD: [], WATER: [], ROAD: []}
    bridges = []   # a bridge's road is painted over land only: the river runs on under it
    for tags, poly, _ in osmmod.polygons(osm):
        if tags.get("natural") == "water":
            shapes[WATER].append(poly)
        elif woodland.kind(tags) in ("wood", "scrub"):   # a forest too
            shapes[WOOD].append(poly)
        elif woodland.kind(tags) in (woodland.PARK, "green", "heath"):   # commons, village greens, heaths, grassland and meadows too
            shapes[GRASS].append(poly)
    for tags, pts, _ in osmmod.lines(osm):
        if tags["highway"] not in NON_ROAD and tags.get("area") != "yes" and not underground(tags):   # an area's outline is no street (_paved_areas); a tunnel's ground is what lies over it
            (bridges if water_under_bridges and tags.get("bridge", "no") != "no" else shapes[ROAD]).append(LineString(pts).buffer(highway_width(tags) / 2))
    out = np.zeros((rows, cols), dtype=np.uint8)
    paint = lambda geoms: _rasterize([(g, 1) for g in geoms], out_shape=(rows, cols), transform=tf, dtype="uint8") == 1
    for cls in (GRASS, WOOD, WATER):
        if shapes[cls]:
            out[paint(shapes[cls])] = cls
    for cls in (URBAN, ROAD):   # paved highway areas, over the park's grass and wood only
        geoms = [g for asphalt, g in _paved_areas(osm) if asphalt == (cls == ROAD)]
        if geoms:
            out[paint(geoms) & np.isin(out, (GRASS, WOOD))] = cls
    if shapes[ROAD]:
        out[paint(shapes[ROAD])] = ROAD
    if bridges:
        out[paint(bridges) & (out != WATER)] = ROAD
    return islands_to_road(out[::-1])


def islands_to_road(lc):
    """lc with each patch of grass or wood of ISLAND_CELLS or fewer cells ringed by road (4-connected) made road: between two
    ribbons parting at a junction the 2 m cells left a green wedge the shader blurred over both. Not a patch on the grid's edge (it
    may run on in the next chunk), nor water."""
    road = np.pad(lc == ROAD, 1).astype(np.uint8)   # a ring of non-road round the grid: an edge patch joins it, never small
    filled = sieve(road, ISLAND_CELLS + 1, connectivity=4)[1:-1, 1:-1] == 1
    out = lc.copy()
    out[filled & np.isin(lc, (GRASS, WOOD))] = ROAD
    return out
