from worldbuild.buildings import building_height, style_for


def test_height_priority():  # OSM height > building:levels*3.2 > DSM-DTM p90 > 10.0
    assert building_height({"height": "21"}, dsm_dtm_p=30) == 21.0
    assert building_height({"building:levels": "5"}, dsm_dtm_p=30) == 16.0
    assert building_height({}, dsm_dtm_p=12.4) == 12.4 and building_height({}, None) == 10.0


def test_style_override_by_name():
    ov = [{"osm_name": "Cumberland Terrace", "style": "nash_stucco"}]
    assert style_for({"name": "Cumberland Terrace", "building": "yes"}, ov) == "nash_stucco"
    assert style_for({"building": "office"}, []) == "modern" and style_for({"building": "yes"}, []) == "brick"
    assert style_for({"building": "church"}, []) == "civic"


def test_height_clamped_and_osm_trusted():
    assert building_height({}, dsm_dtm_p=124.0) == 60.0
    assert building_height({"height": "189"}, dsm_dtm_p=10) == 189.0
    assert building_height({}, dsm_dtm_p=1.0) == 10.0
    assert building_height({}, dsm_dtm_p=2.6) == 2.6   # Park Crescent Gardens' Bakerloo air shaft, not a 10 m block


def test_nash_zone_rule():
    assert style_for({"building": "apartments"}, [], nash_zone=True) == "nash_stucco"
    assert style_for({"building": "office"}, [], nash_zone=True) == "modern"
    assert style_for({"building": "hospital"}, [], nash_zone=True) == "brick"
    assert style_for({"building": "yes", "name": "X", "addr:street": "Chester Terrace"}, [], nash_zone=False) == "brick"
    assert style_for({"building": "yes", "name": "A"}, [{"osm_name": "A", "style": "civic"}], nash_zone=True) == "civic"


def test_match_addr_opt_in():
    ov = [{"osm_name": "Park Crescent", "style": "nash_stucco", "match_addr": True}, {"osm_name": "Sussex Place", "style": "nash_stucco"}]
    assert style_for({"building": "yes", "addr:street": "Park Crescent"}, ov) == "nash_stucco"
    assert style_for({"building": "yes", "addr:street": "Sussex Place"}, ov) == "brick"


import math

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, Polygon

from worldbuild import buildings, chunks
from worldbuild.geo import bng_to_wgs84

X0, Y0 = 528000.0, 183000.0


def _tif(path, z):   # a flat 200 m square from (X0, Y0), 1 m cells
    with rasterio.open(path, "w", driver="GTiff", height=200, width=200, count=1, dtype="float32", crs="EPSG:27700",
                       transform=from_origin(X0, Y0 + 200, 1, 1), nodata=-3.4028e38) as d:
        d.write(np.full((200, 200), z, dtype="float32"), 1)
    return [str(path)]


def _building(i, pts, **tags):   # an Overpass `out geom` building way
    ring = pts + pts[:1]
    lat, lon = bng_to_wgs84(np.array([X0 + x for x, _ in ring]), np.array([Y0 + y for _, y in ring]))
    return {"type": "way", "id": i, "tags": {"building": "yes", **tags}, "geometry": [{"lat": a, "lon": o} for a, o in zip(lat, lon)]}


def _box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def test_city_block_keeps_both_wings_clear_of_a_bending_cycle_tunnel(tmp_path):
    dtm, dsm = _tif(tmp_path / "dtm.tif", 5), _tif(tmp_path / "dsm.tif", 27)
    osm = {"elements": [_building(1, _box(70, 70, 130, 130))]}
    west = LineString([(X0 + 50, Y0 + 100), (X0 + 100, Y0 + 100)])
    east = LineString([(X0 + 100, Y0 + 100), (X0 + 150, Y0 + 120)])
    a, = buildings.arches(osm, [], dtm, dsm, [(west, 6), (east, 6)])
    assert len(a["piers"]) == 2 and a["height_m"] == 22
    for wing in a["piers"]:
        assert all(Polygon(wing).distance(line) > 4.5 for line in (west, east))


def test_buildings_an_edge_runs_through_are_arches_not_blocks(tmp_path):
    """Wellington Arch: the track runs through its footprint, so it is exported as an arch over the road, never a block."""
    dtm, dsm = _tif(tmp_path / "dtm.tif", 20.0), _tif(tmp_path / "dsm.tif", 31.0)
    track = (LineString([(X0 + 10, Y0 + 100), (X0 + 190, Y0 + 100)]), 4.0)   # due east along n = 100
    osm = {"elements": [_building(1, _box(90, 88, 108, 111), name="Wellington Arch", height="16"),
                        _building(2, _box(140, 120, 160, 140), name="Lodge")]}
    assert [b["name"] for b in buildings.extract(osm, dtm, dsm, [], exclude=chunks.corridor([track]))] == ["Lodge"]
    (a,) = buildings.arches(osm, [track], dtm, dsm)
    assert set(a) == {"id", "name", "footprint", "base_h", "height_m", "e", "n", "heading_rad", "clear_opening_width_m"}
    assert (a["id"], a["name"], a["height_m"], a["base_h"]) == ("osm-1", "Wellington Arch", 16.0, 20.0)
    assert (a["e"], a["n"]) == pytest.approx((X0 + 99, Y0 + 100), abs=0.01)         # mid-passage, on the road
    assert a["heading_rad"] == pytest.approx(math.pi / 2)                            # bearing along the road (east)
    assert a["clear_opening_width_m"] == buildings.ARCH_OPENING_M >= 4.0
    assert Polygon(a["footprint"]).area == pytest.approx(18 * 23, rel=0.01)
    wide = (LineString([(X0 + 10, Y0 + 100), (X0 + 190, Y0 + 100)]), 12.0)
    assert buildings.arches(osm, [wide], dtm, dsm)[0]["clear_opening_width_m"] == 12.0   # never narrower than the road
    assert buildings.arches(osm, [(LineString([(X0 + 10, Y0 + 60), (X0 + 190, Y0 + 60)]), 4.0)], dtm, dsm) == []


def test_no_building_is_extruded_inside_an_edge_corridor(tmp_path):
    """The corridor is the edge's half width, but at least 3.5 m: a building 3 m off a 4 m track's centreline is not extruded."""
    dtm, dsm = _tif(tmp_path / "dtm.tif", 20.0), _tif(tmp_path / "dsm.tif", 31.0)
    track = (LineString([(X0 + 10, Y0 + 100), (X0 + 190, Y0 + 100)]), 4.0)
    road = (LineString([(X0 + 100, Y0 + 10), (X0 + 100, Y0 + 90)]), 10.0)
    osm = {"elements": [_building(1, _box(20, 103, 40, 120), name="Near track"),     # 3 m off the track: inside 3.5 m
                        _building(2, _box(50, 104, 70, 120), name="Clear of track"), # 4 m off
                        _building(3, _box(104, 30, 120, 50), name="Near road"),      # 4 m off a 10 m road: inside its 5 m half width
                        _building(4, _box(106, 60, 120, 80), name="Clear of road")]}
    near = chunks.corridor([track, road])
    assert sorted(b["name"] for b in buildings.extract(osm, dtm, dsm, [], exclude=near)) == ["Clear of road", "Clear of track"]


def test_an_opted_in_building_is_clipped_clear_of_the_corridor_not_dropped(tmp_path):
    """Cable Street's faces sit inside the 3.5 m corridor: ids in CLIPPED_KEEP are clipped and kept, others dropped."""
    dtm, dsm = _tif(tmp_path / "dtm.tif", 20.0), _tif(tmp_path / "dsm.tif", 31.0)
    track = (LineString([(X0 + 10, Y0 + 100), (X0 + 190, Y0 + 100)]), 4.0)
    near = chunks.corridor([track])
    kept = next(iter(buildings.CLIPPED_KEEP))
    osm = {"elements": [_building(kept, _box(20, 102, 40, 120), name="Kept"),      # 2 m off: overlaps the 3.5 m corridor
                        _building(999, _box(60, 102, 80, 120), name="Dropped")]}
    (b,) = buildings.extract(osm, dtm, dsm, [], exclude=near)
    assert b["name"] == "Kept"
    assert not Polygon(b["footprint"]).intersects(near)
    assert Polygon(b["footprint"]).area > 200


def test_a_building_no_outline_is_never_extruded(tmp_path):
    """building=no maps an outline that is no building (the Royal Academy of Music's campus, osm-80888189, was a 16 m block)."""
    dtm, dsm = _tif(tmp_path / "dtm.tif", 20.0), _tif(tmp_path / "dsm.tif", 31.0)
    osm = {"elements": [_building(1, _box(20, 20, 80, 80), name="Campus"), _building(2, _box(100, 100, 120, 120), name="Hall")]}
    osm["elements"][0]["tags"]["building"] = "no"
    assert [b["name"] for b in buildings.extract(osm, dtm, dsm, [])] == ["Hall"]
    assert buildings.arches(osm, [(LineString([(X0, Y0 + 50), (X0 + 200, Y0 + 50)]), 4.0)], dtm, dsm) == []
