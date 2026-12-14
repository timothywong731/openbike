import json
from pathlib import Path

import numpy as np
import pytest

from worldbuild import facades as fc
from worldbuild.geo import bng_to_wgs84

OUT = Path(__file__).resolve().parents[3] / "game/world_data/london_p1/facades.json"
E0, N0 = 528000.0, 181500.0


def _geom(pts):
    return [dict(zip(("lat", "lon"), bng_to_wgs84(e, n))) for e, n in pts]


def _way(i, tags, pts):
    return {"type": "way", "id": i, "tags": tags, "geometry": _geom(pts)}


def _node(i, e, n, tags):
    lat, lon = bng_to_wgs84(e, n)
    return {"type": "node", "id": i, "lat": lat, "lon": lon, "tags": tags}


def _square(e, n, w, d):
    return [(e, n), (e + w, n), (e + w, n + d), (e, n + d), (e, n)]


def test_material_and_colour_families():
    assert fc.material({"building:material": "brick"}) == "brick"
    assert fc.material({"building:material": "plaster"}) == "stucco"
    assert fc.material({"building:material": "stone;brick"}) == "stone"
    assert fc.material({"building:material": "unobtainium"}) is None
    assert fc.colour({"building:colour": "brown"}) == "stock", "London's weathered stock brick is mapped brown"
    assert fc.colour({"building:colour": "#B52222"}) == "red"
    assert fc.colour({"building:colour": "#e0c78d"}) == "stock"
    assert fc.colour({"building:colour": "#F2F0EA"}) == "white"
    assert fc.colour({"building:colour": "lightgrey"}) == "grey"
    assert fc.colour({"building:colour": "#59422D"}) == "dark"
    assert fc.colour({}) is None


def test_roof_from_osm_then_from_the_lidar_step_behind_the_front():
    assert fc.roof({"roof:shape": "gambrel"}, None, None) == "mansard"
    assert fc.roof({"roof:shape": "dome"}, 12, 12.5) == "dome", "a mapped shape wins over the LiDAR"
    assert fc.roof({}, 12.0, 14.6) == "mansard", "the roof steps up 2.6 m behind the front's eaves"
    assert fc.roof({}, 18.0, 18.6) == "flat"
    assert fc.roof({}, 18.0, 17.5) == "flat"
    assert fc.roof({}, 12.0, 13.3) is None, "between the thresholds the LiDAR does not say"
    assert fc.roof({}, 12.0, None) is None


def test_a_gabled_or_hipped_roof_is_behind_a_parapet_unless_the_lidar_sees_its_ridge():
    """M12: London's Georgian and Victorian roofs sit behind parapets (valley or M roofs), so OSM's gabled or hipped roof is a parapet
    from the street unless the LiDAR ridge stands STEP_RISE_M (1.8 m) or more above the street front's eaves."""
    for shape in ("gabled", "hipped", "half-hipped", "pyramidal", "skillion"):
        assert fc.roof({"roof:shape": shape}, 12.0, 12.6, 13.5) == "flat", shape
        assert fc.roof({"roof:shape": shape}, 12.0, 12.6, 13.8) == "pitched", shape
        assert fc.roof({"roof:shape": shape}, None, None, 15.0) == "flat", "no eaves line: no step to see"
        assert fc.roof({"roof:shape": shape}, 12.0, None, None) == "flat"
    assert fc.roof({"roof:shape": "mansard"}, 12.0, 12.2, 12.4) == "mansard", "only pitched shapes need the step"


def test_an_eaves_sample_off_a_podium_is_unknown(monkeypatch):
    """Carlton House Terrace (osm-369241364): the band inside its Mall front samples the 4.4 m colonnade podium of a 28.6 m
    terrace. Below EAVES_SHARE of the ridge the eaves are unknown, so the LiDAR says no roof; a real eaves line still counts."""
    from shapely.geometry import LineString, Polygon
    poly = Polygon(_square(E0, N0, 40, 20)[:-1])
    front = LineString([(E0, N0), (E0 + 40, N0)])

    def lidar(podium):
        def sample(paths, pts):
            pts = np.asarray(pts, dtype=float).reshape(-1, 2)
            if paths == "dtm":
                return np.zeros(len(pts))
            return np.where(pts[:, 1] < N0 + 2.2, podium, 28.6)   # the front band, then the roof behind
        return sample

    monkeypatch.setattr(fc.elevation, "sample", lidar(4.4))
    eaves, top, ridge = fc.heights(poly, front, "dtm", "dsm")
    assert (eaves, top, ridge) == (None, None, 28.6)
    assert fc.roof({}, eaves, top) is None, "no LiDAR roof from a podium sample"
    monkeypatch.setattr(fc.elevation, "sample", lidar(24.0))
    eaves, top, ridge = fc.heights(poly, front, "dtm", "dsm")
    assert (eaves, top, ridge) == (24.0, 28.6, 28.6)
    assert fc.roof({}, eaves, top) == "mansard"


def test_front_edge_faces_the_street():
    from shapely.geometry import LineString, Polygon
    poly = Polygon(_square(E0, N0, 20, 12)[:-1])
    edge = fc.front_edge(poly, LineString([(E0 - 8, N0 - 50), (E0 - 8, N0 + 50)]))
    assert {round(x) for x, _ in edge.coords} == {round(E0)}, "the west wall faces a street to the west"


def test_trades_and_grades():
    assert fc.trade({"amenity": "cafe"}) == "food"
    assert fc.trade({"shop": "clothes"}) == "fashion"
    assert fc.trade({"shop": "books"}) == "books"
    assert fc.trade({"shop": "florist"}) == "florist"
    assert fc.trade({"shop": "convenience"}) == "grocer"
    assert fc.trade({"amenity": "pub"}) == "pub"
    # 0.17: only OSM's pubs get a pub front: a bar (a hotel's, say) is a cafe-bar, an off-licence a shop
    assert fc.trade({"amenity": "bar"}) == "food"
    assert fc.trade({"shop": "wine"}) == "shop"
    assert fc.trade({"shop": "alcohol"}) == "shop"
    # a building's trade is its most common; a tie goes against the pub (0.17: Thistle Marble Arch's one pub, the City of Quebec, made
    # every unit of its Oxford Street front a tavern beside a perfumery and TK Maxx)
    assert fc.main_trade(["pub", "fashion", "shop"]) == "fashion"
    assert fc.main_trade(["pub"]) == "pub"
    assert fc.main_trade(["food", "pub", "pub"]) == "pub"
    assert fc.trade({"shop": "mobile_phone"}) == "shop"
    assert fc.trade({"shop": "vacant"}) is None
    assert fc.trade({"office": "company"}) is None
    assert fc.grade({"listed_status": "Grade II*"}) == "II*"
    assert fc.grade({"heritage": "2"}) == "II"
    assert fc.grade({}) is None


def test_a_building_takes_its_street_tags_and_the_shops_inside_it():
    features = {"elements": [
        _way(1, {"building": "terrace", "building:levels": "4", "building:material": "brick", "building:colour": "brown",
                 "listed_status": "Grade II", "ref:GB:nhle": "1066000", "roof:shape": "mansard", "shop": "books"},
             _square(E0, N0, 20, 12)),
        _way(2, {"building": "yes"}, _square(E0, N0 + 60, 20, 12)),
        _way(3, {"building": "yes", "addr:street": "Side Row"}, _square(E0, N0 + 200, 20, 12))]}
    roads = {"elements": [
        _way(10, {"highway": "primary", "name": "Baker Street"}, [(E0 - 8, N0 - 50), (E0 - 8, N0 + 250)]),
        _way(11, {"highway": "residential", "name": "Side Row"}, [(E0 - 30, N0 + 220), (E0 + 40, N0 + 220)]),
        _way(12, {"highway": "footway", "name": "Shortcut"}, [(E0 + 10, N0 - 1), (E0 + 10, N0 + 13)])]}
    shops = {"elements": [_node(20, E0 + 5, N0 + 6, {"shop": "books"}), _node(21, E0 + 15, N0 + 6, {"amenity": "cafe"}),
                          _node(22, E0 + 5, N0 + 66, {"shop": "clothes"})]}
    chunk = [{"id": "osm-1", "footprint": _square(E0, N0, 20, 12)[:-1]},
             {"id": "osm-2-1", "footprint": _square(E0, N0 + 60, 20, 12)[:-1]},
             {"id": "osm-3", "footprint": _square(E0, N0 + 200, 20, 12)[:-1]},
             {"id": "osm-4", "footprint": _square(E0 + 500, N0, 5, 5)[:-1]}]
    d = fc.build(chunk, features, roads, shops, None, None)
    b = d["buildings"]
    assert b["osm-1"] == {"street": "Baker Street", "levels": 4, "use": "terrace", "material": "brick", "colour": "stock",
                          "grade": "II", "nhle": "1066000", "roof": "mansard", "shop": "books", "units": 3}
    assert b["osm-2-1"] == {"street": "Baker Street", "shop": "fashion", "units": 1}, "a multipolygon part keeps its way's tags"
    assert b["osm-3"]["street"] == "Side Row", "addr:street wins when that street is near"
    assert "osm-4" not in b, "nothing known: left out"
    assert d["streets"] == {"Baker Street": 2, "Side Row": 1}
    assert "OpenStreetMap" in d["attribution"][0] and "Open Government Licence v3.0" in d["attribution"][1]


@pytest.mark.skipif(not OUT.exists(), reason="facades.json not built (python -m worldbuild.facades london_p1 --out ...)")
def test_real_file():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    b = d["buildings"]
    for street in ("Baker Street", "Gloucester Place", "Marylebone Road", "Oxford Street", "Park Lane", "Portman Square",
                   "Knightsbridge", "Piccadilly", "Whitehall", "Strand", "Pall Mall",
                   "The Mall (Ealing)", "High Street", "Holland Park Avenue", "Notting Hill Gate"):
        assert d["streets"].get(street, 0) >= 5, street
    gloucester = [r for r in b.values() if r.get("street") == "Gloucester Place"]
    assert sum(r.get("levels") == 4 for r in gloucester) > len(gloucester) / 3, "Gloucester Place: four-storey terraces"
    assert sum("ridge" in r for r in b.values()) > len(b) * .9, "LiDAR heights for most buildings"
    assert sum("eaves" in r for r in b.values()) > len(b) * .7, "and a credible eaves line for most"
    assert all(r["eaves"] >= fc.EAVES_SHARE * r["ridge"] and r["ridge"] >= r["eaves"] for r in b.values() if "eaves" in r)
    oxford = [r for r in b.values() if r.get("street") == "Oxford Street"]
    assert sum("shop" in r for r in oxford) >= 10, "Oxford Street's shops from OSM"
    assert {r.get("roof") for r in b.values()} >= {"mansard", "pitched", "flat"}


def test_os_plots_are_terraces_or_semis_off_the_high_street():
    from shapely.geometry import box
    from worldbuild.facades import os_use
    assert os_use("os-A-2", box(0, 0, 6, 10), 9.0, 5, False) == "terrace"            # a plot of a long block
    assert os_use("os-B-0", box(0, 0, 14, 10), 8.5, 1, False) == "semidetached_house"  # a pair OS draws as one
    assert os_use("os-C-0", box(0, 0, 30, 20), 9.0, 1, False) is None                  # 600 m2 on its own: not a house
    assert os_use("os-A-2", box(0, 0, 6, 10), 9.0, 5, True) is None                    # a high street's parade: the shop rules
    assert os_use("os-A-2", box(0, 0, 6, 10), 18.0, 5, False) is None                  # flats
    assert os_use("osm-1", box(0, 0, 6, 10), 9.0, 1, False) is None                    # OSM's own tags stand
