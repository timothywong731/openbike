"""Fetch EA 1 m LiDAR composites as 500 m GeoTIFF tiles via WCS 2.0.1 GetCoverage (EPSG:27700, float32)."""
import math
import time
from pathlib import Path

from shapely.geometry import box

from . import net

TILE_M = 500
SOURCES = {
    "dtm": ("https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wcs",
            "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"),
    "dsm": ("https://environment.data.gov.uk/spatialdata/lidar-composite-digital-surface-model-first-return-dsm-1m/wcs",
            "df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb__Lidar_Composite_Elevation_FZ_DSM_1m"),
}


def _get_tile(kind, e, n, dest: Path):
    url, cid = SOURCES[kind]
    params = [("service", "WCS"), ("version", "2.0.1"), ("request", "GetCoverage"), ("CoverageId", cid),
              ("subset", f"E({e},{e + TILE_M})"), ("subset", f"N({n},{n + TILE_M})"), ("format", "image/tiff")]
    r = net.request("GET", url, params=params, timeout=120)
    if r.content[:4] not in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
        raise RuntimeError(f"not a TIFF: {r.text[:300]}")
    tmp = dest.with_suffix(".part")  # atomic: an interrupted download is never mistaken for a cached tile
    tmp.write_bytes(r.content)
    tmp.replace(dest)


def tiles(bbox, geom=None):
    """(e, n) south-west corners of the tiles covering bbox (e0, n0, e1, n1), or only those meeting geom (a road corridor)."""
    e0, n0, e1, n1 = bbox
    for e in range(math.floor(e0 / TILE_M) * TILE_M, math.ceil(e1 / TILE_M) * TILE_M, TILE_M):
        for n in range(math.floor(n0 / TILE_M) * TILE_M, math.ceil(n1 / TILE_M) * TILE_M, TILE_M):
            if geom is None or geom.intersects(box(e, n, e + TILE_M, n + TILE_M)):
                yield e, n


def ensure(bbox, out_dir, kind, geom=None):
    """Download any missing tiles covering bbox (or only those meeting geom); cached tiles are skipped. -> tiles fetched."""
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    got = 0
    for e, n in tiles(bbox, geom):
        f = d / f"{e}_{n}.tif"
        if not f.exists():
            _get_tile(kind, e, n, f)
            got += 1
            time.sleep(1)
    return got
