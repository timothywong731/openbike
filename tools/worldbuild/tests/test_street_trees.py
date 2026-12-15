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
            ("Highways", 521300, 178800, "Acer")]       # 300 m off the network (past REACH_M)
    csv = tmp_path / "trees.csv"
    csv.write_text("borough,lat,lon,uniqueid,taxon_genus,location\n" + "".join(
        f"Hounslow,{_ll(e, n)[0]},{_ll(e, n)[1]},{k},{g},{loc}\n" for k, (loc, e, n, g) in enumerate(rows)), encoding="utf-8")
    lat, lon = _ll(521101, 178510)
    osm = {"elements": [{"type": "node", "id": 7, "lat": lat, "lon": lon, "tags": {"natural": "tree"}}]}
    got = st.nodes(osm, road, csv)
    assert len(got) == 1 and got[0]["id"] < 0 and got[0]["tags"] == {"natural": "tree", "source": "London Datastore", "genus": "Tilia"}
    e, n = wgs84_to_bng(got[0]["lat"], got[0]["lon"])
    assert abs(e - 521200) < .1 and abs(n - 178510) < .1


def test_crowns_are_trees_not_posts():
    import numpy as np
    chm = np.zeros((60, 60))
    yy, xx = np.mgrid[:60, :60]
    chm += np.clip(9 - 0.8 * np.hypot(yy - 20, xx - 20), 0, None)       # a 9 m crown about 11 m across at row 20, col 20
    chm[45, 45] = 8.0                                                     # a lamp post: one cell
    chm[50:53, 10:22] = 4.4                                               # a parked bus: under CROWN_TOP_M
    got = st.crowns(chm, 1000, 2060)
    assert got == [(1020.5, 2039.5)]
