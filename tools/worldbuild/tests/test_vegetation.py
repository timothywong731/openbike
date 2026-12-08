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


def test_multipolygon_holes_kept_beside_their_rings():
    """A garden square or bed mapped as a multipolygon keeps its inner rings (a lawn's pond, a bed round a fountain): *_holes lines up
    with the rings, one list of holes each, so nothing is planted in a hole."""
    def rel(i, outer, inners, **tags):
        member = lambda role, pts: {"type": "way", "role": role, "geometry": [_ll(e, n) for e, n in pts]}
        return {"type": "relation", "id": i, "tags": {"type": "multipolygon", **tags},
                "members": [member("outer", outer), *(member("inner", r) for r in inners)]}
    sq = lambda e, n, s: [(e, n), (e + s, n), (e + s, n + s), (e, n + s), (e, n)]
    base = {"elements": [rel(20, sq(528000, 183000, 60), [sq(528020, 183020, 10)], leisure="garden"),
                         _way(21, sq(528200, 183000, 40), leisure="garden")]}
    veg = {"elements": [rel(30, sq(528400, 183000, 20), [sq(528405, 183005, 4), sq(528412, 183012, 0.5)], landuse="flowerbed")]}
    out = vegetation.build_layers(veg, base, (527900, 182900, 529000, 184000))
    assert len(out["gardens"]) == 2 and len(out["garden_holes"]) == 2
    holed = [i for i, g in enumerate(out["gardens"]) if abs(Polygon(g).area - 3600) < 2]
    assert len(holed) == 1
    (hole,) = out["garden_holes"][holed[0]]
    assert abs(Polygon(hole).area - 100) < 1
    assert out["garden_holes"][1 - holed[0]] == []
    (bed,) = out["flowerbeds"]
    (bed_hole,) = out["flowerbed_holes"][0]   # the 0.25 m² speck is no hole worth keeping
    assert abs(Polygon(bed).area - 400) < 1 and abs(Polygon(bed_hole).area - 16) < 0.5


def test_genera_follow_a_tree_that_stepped_off_a_road():
    """scatter steps an OSM tree up to 1.3 m off a drawn road or wall: its genus moves onto it; an exact one or a dropped one stays."""
    planted = [[0.0, 0.0, 5.0, 9.0], [10.8, 10.5, 5.0, 9.0], [30.0, 30.0, 5.0, 9.0]]
    got = vegetation.snap({"tilia": [[0.0, 0.0], [10.0, 10.0], [50.0, 50.0]], "quercus": [[29.0, 29.9]]}, planted)
    assert got == {"tilia": [[0.0, 0.0], [10.8, 10.5], [50.0, 50.0]], "quercus": [[30.0, 30.0]]}


def test_genera_follow_a_tree_stepped_out_of_a_wide_road_one_to_one():
    """A real tree steps out of a road at any depth (scatter.STEP_REACH_M at most): its genus follows it, nearest pairs first, and a
    planted tree takes one genus only: an exact match keeps its own, so a stepped neighbour takes the next nearest."""
    planted = [[0.0, 4.8, 5.0, 9.0], [0.0, 9.0, 5.0, 9.0], [20.0, 4.8, 5.0, 9.0]]
    got = vegetation.snap({"platanus": [[0.0, 0.0], [0.0, 9.0]], "tilia": [[20.0, 0.5]]}, planted)
    assert got == {"platanus": [[0.0, 4.8], [0.0, 9.0]], "tilia": [[20.0, 4.8]]}


def test_paved_parks_are_the_paved_highway_areas_inside_a_park():
    """Canada Gate's apron (a paved pedestrian area in Green Park) is where a park lantern may stand on paving: the paved highway areas'
    parts inside a park, never a square's paving outside one, nor an unpaved area."""
    sq = lambda e, n, s: [(e, n), (e + s, n), (e + s, n + s), (e, n + s), (e, n)]
    base = {"elements": [_way(1, sq(528000, 183000, 100), leisure="park"),
                         _way(2, [(528080, 183040), (528130, 183040), (528130, 183060), (528080, 183060), (528080, 183040)],
                              highway="pedestrian", area="yes"),                                   # half in the park
                         _way(3, sq(528300, 183000, 20), highway="pedestrian", area="yes"),        # a square, no park
                         _way(4, sq(528010, 183010, 10), highway="footway", area="yes", surface="gravel")]}
    out = vegetation.build_layers({"elements": []}, base, (527900, 182900, 529000, 184000))
    (apron,) = out["paved_parks"]
    assert abs(Polygon(apron).area - 400) < 2 and max(e for e, _ in apron) <= 528100.1
