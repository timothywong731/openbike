from pyproj import Transformer

_to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
_to_bng = Transformer.from_crs(4326, 27700, always_xy=True)


def bng_to_wgs84(e, n):
    lon, lat = _to_wgs.transform(e, n)
    return lat, lon


def wgs84_to_bng(lat, lon):
    return _to_bng.transform(lon, lat)
