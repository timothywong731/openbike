"""Borough street trees: OSM wins, borough trees fill only where OSM maps none, near the network, highway trees only."""
from shapely.geometry import LineString

from worldbuild import street_trees as st
from worldbuild.geo import bng_to_wgs84, wgs84_to_bng


def _ll(e, n):
    lat, lon = bng_to_wgs84(e, n)
    return float(lat), float(lon)


def test_borough_trees_only_where_osm_has_none(tmp_path):
    road = LineString([(521000, 178500), (521400, 178500)])
    rows = [("Highways", 521100, 178510, "Platanus"),   # 1 m from OSM's tree: OSM's
            ("Highways", 521200, 178510, "Tilia"),      # added, with its genus
            ("Parks", 521300, 178510, "Quercus"),       # a park tree: scatter's grid plants parks
            ("Highways", 521300, 178700, "Acer")]       # 200 m off the network
    csv = tmp_path / "trees.csv"
    csv.write_text("borough,lat,lon,uniqueid,taxon_genus,location\n" + "".join(
        f"Hounslow,{_ll(e, n)[0]},{_ll(e, n)[1]},{k},{g},{loc}\n" for k, (loc, e, n, g) in enumerate(rows)), encoding="utf-8")
    lat, lon = _ll(521101, 178510)
    osm = {"elements": [{"type": "node", "id": 7, "lat": lat, "lon": lon, "tags": {"natural": "tree"}}]}
    got = st.nodes(osm, road, csv)
    assert len(got) == 1 and got[0]["id"] < 0 and got[0]["tags"] == {"natural": "tree", "source": "London Datastore", "genus": "Tilia"}
    e, n = wgs84_to_bng(got[0]["lat"], got[0]["lon"])
    assert abs(e - 521200) < .1 and abs(n - 178510) < .1
