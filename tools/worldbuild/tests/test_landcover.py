from worldbuild.geo import bng_to_wgs84
from worldbuild.landcover import rasterize

E0, N0 = 528000.0, 183000.0  # real London BNG (the datum shift is only accurate inside the OSTN grid)


def _way(tags, pts):
    return {"type": "way", "id": 1, "tags": tags,
            "geometry": [dict(zip(("lat", "lon"), bng_to_wgs84(E0 + e, N0 + n))) for e, n in pts]}


def test_rasterize_classes():
    info = dict(e0=E0, n0=N0, cell_m=2.0, cols=51, rows=51)
    sq = lambda e, n, s: [(e, n), (e + s, n), (e + s, n + s), (e, n + s), (e, n)]
    osm = {"elements": [
        _way({"leisure": "park"}, sq(0, 0, 100)),
        _way({"natural": "water"}, sq(10, 10, 20)),
        _way({"natural": "wood"}, sq(60, 60, 30)),
        _way({"highway": "residential"}, [(0, 90), (100, 90)]),
    ]}
    lc = rasterize(osm, info)
    assert lc.shape == (51, 51) and lc.dtype.name == "uint8"
    at = lambda e, n: lc[int(n / 2), int(e / 2)]
    assert at(50, 30) == 1 and at(20, 20) == 2 and at(75, 75) == 3 and at(50, 90) == 4
    assert at(50, 50) == 1 and lc.max() == 4
