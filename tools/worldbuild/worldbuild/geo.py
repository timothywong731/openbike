import numpy as np
from pyproj import Transformer

_to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
_to_bng = Transformer.from_crs(4326, 27700, always_xy=True)


def bng_to_wgs84(e, n):
    lon, lat = _to_wgs.transform(e, n)
    return lat, lon


def road_points(pts, h):
    """[[e, n, h, lat, lon], ...] rounded as world.json stores road points."""
    a = np.asarray(pts)
    lat, lon = bng_to_wgs84(a[:, 0], a[:, 1])
    return [[round(float(e), 2), round(float(n), 2), round(float(z), 3), round(float(la), 7), round(float(lo), 7)]
            for (e, n), z, la, lo in zip(a, h, lat, lon)]


def wgs84_to_bng(lat, lon):
    return _to_bng.transform(lon, lat)
