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


def test_park_side_to_grass_and_lower_under_water():
    import numpy as np
    from shapely.geometry import Polygon
    from worldbuild.landcover import park_side_to_grass, lower_under_water
    info = dict(e0=0.0, n0=0.0, cell_m=2.0, cols=101, rows=101)
    lc = np.zeros((101, 101), dtype=np.uint8)  # all urban
    lc[50, 30] = 4  # a road cell inside the band stays road
    lc[50, 10] = 2
    ring = [(20, 20), (180, 20), (180, 180), (20, 180)]
    park_side_to_grass(lc, info, ring)
    assert lc[50, 30] == 4 and lc[50, 10] == 2           # road/water kept (e=60 and e=20 on the ring's edge)
    assert lc[50, 20] == 1                                # e=40: 20 m inside the ring -> grass
    assert lc[50, 5] == 0                                 # e=10: outside the loop, untouched
    assert lc[50, 50] == 0                                # e=100: inside but >25 m from the ring
    h = np.full((101, 101), 10.0, dtype=np.float32)
    lower_under_water(h, info, [(Polygon([(100, 100), (140, 100), (140, 140), (100, 140)]), 9.0)])
    assert h[60, 60] == 8.5 and h[10, 10] == 10.0


def test_paved_highway_areas_are_never_grass():
    """A paved footway or pedestrian area in a park (Canada Gate's apron, OSM 288609760: footway, area=yes, asphalt) is paved:
    asphalt ones road, the rest paving; an unpaved one stays grass, and one off the park keeps its ground."""
    info = dict(e0=E0, n0=N0, cell_m=2.0, cols=51, rows=51)
    sq = lambda e, n, s: [(e, n), (e + s, n), (e + s, n + s), (e, n + s), (e, n)]
    osm = {"elements": [
        _way({"leisure": "park"}, sq(0, 0, 70)),
        _way({"highway": "footway", "area": "yes", "surface": "asphalt"}, sq(10, 10, 10)),
        _way({"highway": "pedestrian", "area": "yes"}, sq(30, 10, 10)),
        _way({"highway": "footway", "area": "yes", "surface": "gravel"}, sq(50, 10, 10)),
        _way({"highway": "footway", "surface": "asphalt"}, sq(10, 40, 10)),         # a closed footpath loop, not an area
        _way({"highway": "pedestrian", "area": "yes", "surface": "asphalt"}, sq(80, 80, 10)),
    ]}
    lc = rasterize(osm, info)
    at = lambda e, n: lc[int(n / 2), int(e / 2)]
    assert at(15, 15) == 4 and at(35, 15) == 0 and at(55, 15) == 1 and at(15, 45) == 1 and at(85, 85) == 0


def test_a_tunnel_paints_no_road():
    """The Piccadilly Underpass lies under Hyde Park Corner's lawn: the ground above it stays grass."""
    info = dict(e0=E0, n0=N0, cell_m=2.0, cols=51, rows=51)
    osm = {"elements": [_way({"leisure": "park"}, [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]),
                        _way({"highway": "primary", "tunnel": "yes", "layer": "-2"}, [(0, 50), (100, 50)])]}
    assert (rasterize(osm, info)[20:30, 5:45] == 1).all()
