import numpy as np
from shapely.geometry import Polygon

from worldbuild import scatter, vegetation
from worldbuild.geo import bng_to_wgs84


def _ll(e, n):
    lat, lon = bng_to_wgs84(np.array([float(e)]), np.array([float(n)]))
    return {"lat": float(lat[0]), "lon": float(lon[0])}


def _tree(e, n, **tags):
    return {"type": "node", **_ll(e, n), "tags": {"natural": "tree", **tags}}


def _way(i, pts, **tags):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts]}


def test_genus_from_any_tag():
    assert vegetation.genus({"genus": "Platanus"}) == "platanus"
    assert vegetation.genus({"species": "Platanus x hispanica"}) == "platanus"
    assert vegetation.genus({"taxon": "Aesculus hippocastanum"}) == "aesculus"
    assert vegetation.genus({"species": "� acerifolia", "genus": "Platanus"}) == "platanus"   # a mangled species falls through
    assert vegetation.genus({"leaf_type": "needleleaved"}) == "needleleaved"
    assert vegetation.genus({"leaf_type": "broadleaved"}) is None   # every species we draw is broadleaved: the place decides
    assert vegetation.genus({}) is None


def test_trees_keep_world_json_coordinates():
    """A tagged tree's (e, n) is exactly what scatter writes into world.json, so the game matches them by value."""
    osm = {"elements": [_tree(528000.123, 183000.456, genus="Tilia"), _tree(528010, 183010), _tree(528020.5, 183020.5, species="Quercus robur")]}
    out = vegetation.trees(osm, (527000, 182000, 529000, 184000))
    world = [[round(e, 2), round(n, 2)] for e, n in scatter._node_bng(osm)]
    assert out == {"tilia": [world[0]], "quercus": [world[2]]}
    assert vegetation.trees(osm, (528005, 183005, 529000, 184000)) == {"quercus": [world[2]]}   # clipped to the area


def test_hedges_and_beds_clipped_to_the_box():
    osm = {"elements": [
        _way(1, [(528000, 183000), (528050, 183000), (528100, 183000)], barrier="hedge"),
        _way(2, [(528000, 183100), (528050, 183100)], barrier="fence"),
        _way(3, [(528000, 183200), (528010, 183200), (528010, 183210), (528000, 183210), (528000, 183200)], landuse="flowerbed"),
    ]}
    out = vegetation.build_layers(osm, {"elements": []}, (527990, 182990, 528060, 183300))
    (hedge,) = out["hedges"]
    assert abs(hedge[0][0] - 528000) < 0.2 and abs(hedge[-1][0] - 528060) < 0.2   # cut at the box's east edge
    (bed,) = out["flowerbeds"]
    assert abs(Polygon(bed).area - 100) < 1


def test_gardens_drop_back_gardens_and_specks():
    square = [(528000, 183000), (528060, 183000), (528060, 183040), (528000, 183040), (528000, 183000)]
    speck = [(528100, 183000), (528108, 183000), (528108, 183008), (528100, 183008), (528100, 183000)]
    back = [(528200, 183000), (528260, 183000), (528260, 183040), (528200, 183040), (528200, 183000)]
    # a palace's private grounds are not a garden square: Buckingham Palace Garden is leisure=garden, tourism=park and 18 ha
    palace = [(528400, 183000), (528440, 183000), (528440, 183040), (528400, 183040), (528400, 183000)]
    estate = [(527000, 182000), (527400, 182000), (527400, 182300), (527000, 182300), (527000, 182000)]   # 12 ha, untagged otherwise
    base = {"elements": [_way(10, square, leisure="garden", name="Some Square"), _way(11, speck, leisure="garden"),
                         _way(12, back, leisure="garden", **{"garden:type": "residential"}),
                         _way(13, palace, leisure="garden", tourism="park", access="private"), _way(14, estate, leisure="garden")]}
    out = vegetation.build_layers({"elements": []}, base, (526900, 181900, 529000, 184000))
    (garden,) = out["gardens"]
    assert abs(Polygon(garden).area - 2400) < 2
