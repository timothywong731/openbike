import numpy as np
from rasterio.features import rasterize as _rasterize
from rasterio.transform import from_origin
from shapely.geometry import LineString

from . import osm as osmmod
from .roads import NON_ROAD, highway_width

URBAN, GRASS, WATER, WOOD, ROAD = 0, 1, 2, 3, 4
CLASSES = {"0": "urban", "1": "grass", "2": "water", "3": "wood", "4": "road"}


def rasterize(osm, info) -> np.ndarray:
    """uint8 [rows, cols] on the terrain grid (row 0 = south). Paint order: grass, wood, water, road."""
    c, rows, cols = info["cell_m"], info["rows"], info["cols"]
    # grid nodes are cell centres; rasterio rows run north->south, so flip at the end
    tf = from_origin(info["e0"] - c / 2, info["n0"] + (rows - 1) * c + c / 2, c, c)
    shapes = {GRASS: [], WOOD: [], WATER: [], ROAD: []}
    for tags, poly, _ in osmmod.polygons(osm):
        if tags.get("natural") == "water":
            shapes[WATER].append(poly)
        elif tags.get("natural") in ("wood", "scrub"):
            shapes[WOOD].append(poly)
        elif tags.get("leisure") in ("park", "garden") or tags.get("landuse") == "grass":
            shapes[GRASS].append(poly)
    for tags, pts, _ in osmmod.lines(osm):
        if tags["highway"] not in NON_ROAD:
            shapes[ROAD].append(LineString(pts).buffer(highway_width(tags) / 2))
    out = np.zeros((rows, cols), dtype=np.uint8)
    for cls in (GRASS, WOOD, WATER, ROAD):
        if shapes[cls]:
            m = _rasterize([(g, 1) for g in shapes[cls]], out_shape=(rows, cols), transform=tf, dtype="uint8")
            out[m == 1] = cls
    return out[::-1].copy()
