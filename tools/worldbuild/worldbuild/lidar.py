"""Fetch EA 1 m LiDAR composites as 500 m GeoTIFF tiles via WCS 2.0.1 GetCoverage (EPSG:27700, float32)."""
import math
import time
from pathlib import Path

import requests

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
    for attempt in range(6):
        try:
            r = requests.get(url, params=params, headers={"User-Agent": "OpenBike-worldbuild/0.1"}, timeout=120)
            r.raise_for_status()
            if r.content[:4] not in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
                raise RuntimeError(f"not a TIFF: {r.text[:300]}")
            dest.write_bytes(r.content)
            return
        except (requests.RequestException, RuntimeError):
            if attempt == 5:
                raise
            time.sleep(10 * (attempt + 1))  # EA WCS answers 429 when hammered


def ensure(bbox, out_dir, kind):
    """Download any missing tiles covering bbox (e0, n0, e1, n1); cached tiles are skipped."""
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    e0, n0, e1, n1 = bbox
    for e in range(math.floor(e0 / TILE_M) * TILE_M, math.ceil(e1 / TILE_M) * TILE_M, TILE_M):
        for n in range(math.floor(n0 / TILE_M) * TILE_M, math.ceil(n1 / TILE_M) * TILE_M, TILE_M):
            f = d / f"{e}_{n}.tif"
            if not f.exists():
                _get_tile(kind, e, n, f)
                time.sleep(1)
