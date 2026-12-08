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
        _way({"highway": "pedestrian", "area": "yes", "surface": "paving_stones"}, sq(61, 41, 10)),
    ]}
    lc = rasterize(osm, info)
    at = lambda e, n: lc[int(n / 2), int(e / 2)]
    assert at(15, 15) == 4 and at(35, 15) == 0 and at(55, 15) == 1 and at(15, 45) == 1 and at(85, 85) == 0
    assert at(60, 46) == 1 and at(66, 46) == 0                      # an area's outline is no road ring (Marble Arch's island)


def test_a_tunnel_paints_no_road():
    """The Piccadilly Underpass lies under Hyde Park Corner's lawn: the ground above it stays grass."""
    info = dict(e0=E0, n0=N0, cell_m=2.0, cols=51, rows=51)
    osm = {"elements": [_way({"leisure": "park"}, [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]),
                        _way({"highway": "primary", "tunnel": "yes", "layer": "-2"}, [(0, 50), (100, 50)])]}
    assert (rasterize(osm, info)[20:30, 5:45] == 1).all()


def test_the_decks_the_network_rides_are_paved_underneath():
    """landcover.decks: a bridge way the network runs along (not one beside it or across it) gives a flat-capped deck over the
    burn's reach; under_decks paves its land (the path under a footway arch), never its water."""
    import numpy as np
    from shapely.geometry import LineString, MultiLineString
    from worldbuild.landcover import decks, under_decks
    osm = {"elements": [
        _way({"highway": "unclassified", "bridge": "yes"}, [(40, 50), (60, 50)]),          # the ridden carriageway's deck
        _way({"highway": "footway", "bridge": "yes"}, [(40, 60), (60, 60)]),               # a footway on it, 10 m off
        _way({"highway": "footway", "bridge": "yes"}, [(80, 20), (80, 80)]),               # a footbridge across the road
    ]}
    net = MultiLineString([LineString([(E0, N0 + 50), (E0 + 100, N0 + 50)])])
    d = decks(osm, net)
    assert d.contains(LineString([(E0 + 41, N0 + 50), (E0 + 59, N0 + 50)]))
    assert not d.intersects(LineString([(E0 + 61, N0 + 50), (E0 + 100, N0 + 50)]))   # flat ends: the burn resumes past them
    assert d.distance(LineString([(E0, N0 + 50), (E0, N0 + 50.1)])) > 30
    info = dict(e0=E0, n0=N0, cell_m=2.0, cols=51, rows=51)
    lc = np.full((51, 51), 1, dtype=np.uint8)
    lc[25, 26] = 2
    under_decks(lc, info, d)
    assert lc[25, 24] == 0 and lc[25, 26] == 2 and lc[25, 35] == 1 and lc[10, 24] == 1



def test_a_sliver_of_grass_ringed_by_road_is_road():
    """Alexandra Gate: two side streets part from the junction a cell or two apart, and the 2 m cells between them stayed park
    grass, a green wedge in the junction the shader blurred over both ribbons. Grass or wood of ISLAND_CELLS or fewer ringed by
    road is road; a verge joined to the park, water, and a patch cut by the grid's edge (it may run on in the next chunk) keep
    their class."""
    import numpy as np
    from worldbuild.landcover import islands_to_road
    G, R, W = 1, 4, 2
    lc = np.full((9, 12), G, np.uint8)
    lc[1:8, 1:11] = R
    lc[2, 2:4] = G; lc[3, 2:4] = G                                    # a 4-cell island
    lc[5, 2:7] = G                                                    # a 5-cell one: a lawn
    lc[2, 6] = W                                                      # a 1-cell pond
    lc[3:6, 8] = G; lc[3:6, 9] = G; lc[6:9, 9] = G                    # a verge out to the park
    lc[0:9, 0] = G
    lc[8, 3] = R; lc[7, 2] = G                                        # a cell on the north edge's row, cut by the grid's edge
    want = lc.copy()
    want[2:4, 2:4] = R
    got = islands_to_road(lc)
    assert (got == want).all(), np.argwhere(got != want)


def test_a_park_tree_on_road_ground_off_the_ribbons_stands_in_grass():
    """West Carriage Drive: kept OSM trees stood on the asphalt-coloured strip that islands_to_road and the road paint left between the
    drawn carriageway and the lawn. Road cells within TREE_GRASS_M of a tree in a park, off every drawn ribbon, are grass; under a
    ribbon, outside a park and on paving they keep their class."""
    import numpy as np
    from shapely.geometry import LineString, box
    from worldbuild.landcover import grass_under_trees
    G, R, U = 1, 4, 0
    info = dict(e0=0.0, n0=0.0, cell_m=2.0, cols=41, rows=21)
    lc = np.full((21, 41), R, np.uint8)
    lc[:, 28:] = U                                                    # paving from e 55
    ribbon = LineString([(0, 10), (80, 10)]).buffer(3.5)               # the drawn carriageway, n 6.5-13.5
    park = box(0, 0, 40, 40)
    grass_under_trees(lc, info, [(10, 16), (50, 16), (58, 16)], [park, box(56, 0, 80, 40)], ribbon)
    assert lc[8, 5] == G and lc[9, 5] == G and lc[7, 5] == G          # round the park tree (n 14-18)...
    assert lc[6, 5] == R and lc[5, 5] == R                            # ...but not under the ribbon (n 12, 10)
    assert lc[8, 25] == R                                             # a tree outside the parks: no grass
    assert lc[8, 29] == U and lc[8, 30] == U                          # paving keeps its class
