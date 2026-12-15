import math

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon, box

from worldbuild import car_parks
from worldbuild.geo import bng_to_wgs84

E0, N0 = 519000.0, 178000.0   # near London: OSM's lat/lon round trip drifts far from it


def _ll(e, n):
    lat, lon = bng_to_wgs84(np.array([float(e) + E0]), np.array([float(n) + N0]))
    return {"lat": float(lat[0]), "lon": float(lon[0])}


def way(i, pts, **tags):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts]}


def ring(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def shift(g):
    from shapely import affinity
    return affinity.translate(g, E0, N0)


def build(parking, base=(), buildings=(), net=()):
    return car_parks.build({"elements": list(parking)}, {"elements": list(base)}, [shift(b) for b in buildings],
                           [([(e + E0, n + N0) for e, n in p], w) for p, w in net])


def rects(cp):
    return [car_parks._rect(e, n, y) for e, n, y in cp["bays"] + cp["trees"] + cp["lamps"]]


def test_only_big_surface_car_parks_are_kept():
    d = build([way(1, ring(0, 0, 60, 40), amenity="parking"),
               way(2, ring(100, 0, 160, 40), amenity="parking", parking="multi-storey"),
               way(3, ring(200, 0, 215, 15), amenity="parking"),
               way(4, ring(300, 0, 360, 40), amenity="parking", parking="surface", covered="yes")])
    assert [c["id"] for c in d["car_parks"]] == ["osm-1"]


def test_a_grid_fills_an_open_car_park_with_bays_inside_it_and_apart():
    cp = build([way(1, ring(0, 0, 60, 40), amenity="parking")])["car_parks"][0]
    outline = shift(Polygon(ring(0, 0, 60, 40)))
    rs = rects(cp)
    assert len(rs) >= 80   # 60 x 40 m: two double rows of 23 bays and a part row
    assert all(outline.buffer(0.01).contains(r) for r in rs)
    assert all(a.intersection(b).area < 0.1 for i, a in enumerate(rs) for b in rs[i + 1:])


def test_islands_break_long_rows_alternating_trees_and_lamps():
    cp = build([way(1, ring(0, 0, 60, 40), amenity="parking")])["car_parks"][0]
    assert cp["trees"] and cp["lamps"] and abs(len(cp["trees"]) - len(cp["lamps"])) <= len(cp["trees"])


def test_bays_keep_off_buildings_streets_and_the_network():
    shed = box(0, 0, 20, 40)
    street = [(30, -10), (30, 50)]
    net = [([(-10, 45), (70, 45)], 8.0)]   # a ridden road along the car park's north edge
    cp = build([way(1, ring(0, 0, 60, 45), amenity="parking")], base=[way(9, street, highway="service")],
               buildings=[shed], net=net)["car_parks"][0]
    for r in rects(cp):
        assert not r.intersects(shift(shed))
        assert r.distance(shift(LineString(street))) >= car_parks.highway_width({"highway": "service"}) / 2 - 1e-3   # the lat/lon round trip
        assert r.distance(shift(LineString(net[0][0]))) >= 4.0 + car_parks.ROAD_GAP_M - 1e-3   # the lane rule's 1.9 m and more
    surface = Polygon(cp["surface"][0][0])
    assert not surface.intersects(shift(shed).buffer(car_parks.BUILDING_GAP_M - 0.05))


def test_rows_follow_a_mapped_parking_aisle():
    aisle = way(9, [(5, 20), (55, 20)], highway="service", service="parking_aisle")
    cp = build([way(1, ring(0, 8, 60, 32), amenity="parking")], base=[aisle])["car_parks"][0]
    # bays either side of the aisle, their centres AISLE_HALF_M + BAY_D / 2 off its centreline, facing away from it
    for e, n, y in cp["bays"]:
        off = n - N0 - 20
        assert abs(abs(off) - (car_parks.AISLE_HALF_M + car_parks.BAY_D / 2)) < 0.01
        assert math.copysign(1, math.sin(y)) == math.copysign(1, off)
