import json
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import LineString, Polygon

from worldbuild import parkkit
from worldbuild.geo import bng_to_wgs84

OUT = Path(__file__).resolve().parents[3] / "game/world_data/london_p1/park_kit.json"
CHUNKS = {(1056, 366)}                      # 528000-528500, 183000-183500
PARK = Polygon([(528000, 183000), (528400, 183000), (528400, 183400), (528000, 183400)])


def _ll(e, n):
    lat, lon = bng_to_wgs84(np.array([float(e)]), np.array([float(n)]))
    return {"lat": float(lat[0]), "lon": float(lon[0])}


def node(i, e, n, **tags):
    return {"type": "node", "id": i, **_ll(e, n), "tags": tags}


def way(i, ring, **tags):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in ring]}


def square(e, n, w, d=None):
    d = d or w
    return [(e - w / 2, n - d / 2), (e + w / 2, n - d / 2), (e + w / 2, n + d / 2), (e - w / 2, n + d / 2), (e - w / 2, n - d / 2)]


def run(*elements, buildings=(), paths=(), chunks=CHUNKS, parks=(PARK,), water=()):
    return parkkit.build({"elements": list(elements)}, list(parks), list(buildings), list(paths), chunks, list(water))["items"]


def test_kinds_by_tag():
    items = run(node(1, 528100, 183100, amenity="cafe"), node(2, 528110, 183100, amenity="drinking_water"),
                node(3, 528120, 183100, amenity="telephone", booth="K2"), node(4, 528130, 183100, amenity="telephone", booth="K6"),
                node(5, 528140, 183100, amenity="fountain"), node(6, 528150, 183100, shop="ice_cream"),
                way(7, square(528200, 183200, 9), leisure="bandstand", building="yes"),
                way(8, square(528300, 183300, 3), building="shed"))
    assert [i["kind"] for i in items] == ["kiosk", "drinking", "k2", "k6", "fountain", "kiosk", "bandstand", "hut"]


def test_park_kit_needs_a_park_but_street_kit_does_not():
    out = run(node(1, 528450, 183100, amenity="cafe"), node(2, 528450, 183110, amenity="telephone", booth="K6"),
              way(3, square(528450, 183200, 3), building="hut"), node(4, 528450, 183120, amenity="drinking_water"))
    assert [i["kind"] for i in out] == ["k6", "drinking"]   # the cafe and the hut are outside the park


def test_modern_booths_and_trafalgar_fountains_left_out():
    chunks = CHUNKS | {(1059, 360), (1060, 360), (1060, 361)}   # the square's chunks: the box, not the chunks, leaves its fountains out
    out = run(node(1, 528100, 183100, amenity="telephone", booth="KXPlus"), node(2, 528100, 183110, amenity="telephone"),
              node(3, 530000, 180500, amenity="fountain"), node(4, 529900, 180400, amenity="fountain"),
              node(5, 530024, 180457, amenity="fountain"), chunks=chunks)   # 5: one of the two by the column
    assert [(i["kind"], i["e"]) for i in out] == [("fountain", 529900.0)]


def test_size_decides_kiosk_pavilion_or_nothing():
    out = run(way(1, square(528100, 183100, 6, 4), amenity="cafe", building="yes"),          # 24 m2: a kiosk
              way(2, square(528200, 183100, 12, 9), amenity="cafe", building="yes"),         # 108 m2: a pavilion
              way(3, square(528300, 183100, 20, 15), amenity="cafe", building="yes"),        # 300 m2: keeps its own building
              way(4, square(528100, 183300, 40, 5), amenity="cafe", building="yes"),         # long and thin: no pavilion stretches that far
              way(5, square(528200, 183300, 12, 9), building="hut"))                         # a big hut keeps its building
    assert [(i["kind"], i["replaces"]) for i in out] == [("kiosk", "osm-1"), ("pavilion", "osm-2")]
    assert out[1]["w"] == pytest.approx(12, abs=0.05) and out[1]["d"] == pytest.approx(9, abs=0.05)


def test_a_cafe_node_takes_its_small_building_and_one_model_per_building():
    hut = Polygon(square(528100, 183100, 5, 4))
    out = run(node(1, 528101.5, 183100, amenity="cafe"), way(9, square(528100, 183100, 5, 4), building="kiosk"),
              buildings=[("osm-9", hut)])
    assert [(i["kind"], i.get("replaces"), i["osm"]) for i in out] == [("kiosk", "osm-9", "node/1")]
    assert (out[0]["e"], out[0]["n"]) == (528100, 183100)   # the node is 1.5 m off: the model stands on the building it replaces


def test_an_off_centre_cafe_node_or_terrace_stands_on_its_buildings_centre():
    hall = Polygon(square(528200, 183200, 12, 9))
    out = run(node(1, 528202.4, 183201.8, amenity="cafe"), way(2, square(528302, 183200, 6), amenity="cafe"),   # 3 m off; a terrace 2 m off
              buildings=[("osm-50", hall), ("osm-51", Polygon(square(528300, 183200, 12, 9)))])
    assert [(i["kind"], i["replaces"], i["e"], i["n"]) for i in out] == [("pavilion", "osm-50", 528200, 183200),
                                                                         ("pavilion", "osm-51", 528300, 183200)]


def test_indoor_taps_and_fountains_left_out_and_small_kit_never_replaces():
    hall = Polygon(square(528100, 183100, 30))
    out = run(node(1, 528100, 183100, amenity="drinking_water"), node(2, 528105, 183100, amenity="fountain"),
              node(3, 528200, 183200, amenity="drinking_water"), way(4, square(528300, 183300, 4), amenity="fountain"),
              buildings=[("osm-50", hall)])
    assert [(i["kind"], i.get("replaces")) for i in out] == [("drinking", None), ("fountain", None)]
    assert out[1]["w"] == pytest.approx(4, abs=0.05)   # a mapped basin keeps its size
    big = run(way(5, square(528300, 183300, 20), amenity="fountain"))
    assert big == []   # a big ornamental water feature is not a small park fountain


def test_a_basin_stands_only_for_a_free_standing_fountain():
    # a free-standing fountain, a node or a round basin, gets the stone basin
    octagon = [(528200 + 2 * np.cos(a), 183200 + 2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)]
    assert [i["kind"] for i in run(node(1, 528100, 183100, amenity="fountain"), way(2, octagon, amenity="fountain"))] == ["fountain"] * 2
    # (a) a jet in a mapped pool (Marble Arch's), or a fountain that is itself mapped as water: the water is drawn already
    pool = Polygon(square(528100, 183100, 30))
    assert run(node(3, 528100, 183105, amenity="fountain"), water=[pool]) == []
    assert run(way(4, square(528300, 183300, 4), amenity="fountain", natural="water", water="basin")) == []
    # (b) a named, listed or memorial fountain is a statue fountain (the statues' track builds those), not a stock basin
    for tags in ({"name": "Matilda Fountain"}, {"wikidata": "Q26347917"}, {"historic": "memorial"}, {"memorial": "statue"}):
        assert run(node(5, 528100, 183100, amenity="fountain", **tags)) == [], tags
    # (c) a wall or channel (a thin crescent, the war memorial's water wall), not a basin: it fills little of its rectangle
    arc = [(528200 + 12 * np.cos(a), 183100 + 12 * np.sin(a)) for a in np.linspace(.3, 2.8, 9)]
    arc += [(528200 + 10.5 * np.cos(a), 183100 + 10.5 * np.sin(a)) for a in np.linspace(2.8, .3, 9)]
    assert run(way(6, arc + arc[:1], amenity="fountain")) == []


def test_front_faces_the_nearest_path_else_the_long_side():
    path = LineString([(528000, 183150), (528400, 183150)])   # an east-west path 50 m north of the kiosk... too far
    near = LineString([(528000, 183110), (528400, 183110)])   # ...and one 10 m north
    (item,) = run(node(1, 528100, 183100, amenity="cafe"), paths=[path, near])
    assert (item["fe"], item["fn"]) == pytest.approx((0, 1), abs=1e-3)
    (lone,) = run(way(2, square(528100, 183100, 6, 3), amenity="cafe", building="yes"))
    assert abs(lone["fe"]) == pytest.approx(0, abs=1e-3) and abs(lone["fn"]) == pytest.approx(1, abs=1e-3)   # the long side's normal
    east = LineString([(528108, 183000), (528108, 183400)])   # a path 8 m east of a 6 x 3 kiosk lying east-west
    (side,) = run(way(3, square(528100, 183100, 6, 3), amenity="cafe", building="yes"), paths=[east])
    assert (side["fe"], side["fn"]) == pytest.approx((1, 0), abs=1e-3)   # squared to its east end...
    assert (side["w"], side["d"]) == pytest.approx((3, 6), abs=0.05)     # ...which is 3 m across and 6 m deep


def test_only_inside_the_chunks_but_cabmens_shelters_everywhere():
    out = run(node(1, 527100, 183100, amenity="telephone", booth="K6"),
              way(2, square(527100, 183200, 4, 2), name="Cabmen's Shelter", building="yes", amenity="cafe"))
    assert [(i["kind"], i["replaces"]) for i in out] == [("cabmen", "osm-2")]


@pytest.mark.skipif(not OUT.exists(), reason="park_kit.json not built (python -m worldbuild.parkkit london_p1 --out ...)")
def test_real_file():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    kinds = {i["kind"] for i in d["items"]}
    assert {"bandstand", "kiosk", "pavilion", "fountain", "drinking", "k6", "k2"} <= kinds
    hyde = [i for i in d["items"] if i["kind"] == "bandstand" and abs(i["e"] - 528048) < 30 and abs(i["n"] - 180065) < 30]
    assert hyde and hyde[0]["replaces"] == "osm-559264585"   # Hyde Park's bandstand (Historic England 1231392)
    assert all(abs(i["fe"] ** 2 + i["fn"] ** 2 - 1) < 1e-3 for i in d["items"])
    assert not [i for i in d["items"] if i["kind"] == "fountain" and 529938 < i["e"] < 530065 and 180471 < i["n"] < 180546]
