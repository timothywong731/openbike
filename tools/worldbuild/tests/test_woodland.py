"""1.4 trees and woodland: tree rows, the LiDAR-gated crowns in the greens and behind the frontage, the park grid's open ground, the
landcover of the new greens and vegetation.json's woods, scrubs and heaths."""
import numpy as np
import pytest
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box

from worldbuild import landcover, scatter, street_trees as st, vegetation, woodland
from worldbuild.geo import bng_to_wgs84, wgs84_to_bng


def _ll(e, n):
    lat, lon = bng_to_wgs84(np.array([float(e)]), np.array([float(n)]))
    return {"lat": float(lat[0]), "lon": float(lon[0])}


def _way(i, pts, **tags):
    return {"type": "way", "id": i, "tags": tags, "geometry": [_ll(e, n) for e, n in pts]}


E0, N0 = 521000, 178000   # chunk 1042_356, near Barnes Common: the tests' local metres are offsets from its south-west corner


def _at(pts):
    return [(E0 + e, N0 + n) for e, n in pts]


def _bng(nodes):
    e, n = wgs84_to_bng(np.array([x["lat"] for x in nodes]), np.array([x["lon"] for x in nodes]))
    return np.column_stack([e, n])


@pytest.mark.parametrize("tags, kind", [
    ({"natural": "wood"}, "wood"), ({"landuse": "forest"}, "wood"), ({"natural": "scrub"}, "scrub"),
    ({"natural": "heath"}, "heath"), ({"natural": "grassland"}, "heath"), ({"landuse": "meadow"}, "heath"),
    ({"leisure": "pitch", "sport": "cricket"}, "pitch"), ({"leisure": "park"}, "park"), ({"leisure": "garden"}, "park"),
    ({"landuse": "grass"}, "park"), ({"leisure": "common"}, "green"), ({"landuse": "village_green"}, "green"),
    ({"leisure": "nature_reserve"}, "reserve"), ({"natural": "wood", "leisure": "nature_reserve"}, "wood"),
    ({"natural": "water"}, None), ({"building": "yes"}, None)])
def test_kind(tags, kind):
    assert woodland.kind(tags) == kind


def test_tree_rows_become_trees_every_eight_metres_off_the_mapped_trees():
    row = _way(1, [(521000, 178500), (521096, 178500)], natural="tree_row", genus="Tilia")
    again = _way(2, [(521000, 178501), (521096, 178501)], natural="tree_row")     # the same row drawn twice
    short = _way(3, [(521300, 178500), (521305, 178500)], natural="tree_row")     # shorter than a step: one at its middle
    got = woodland.row_nodes({"elements": [row, again, short]}, [(521020.5, 178500)])   # an OSM tree on the row's third
    xy = _bng(got)
    on_row = sorted(round(e) for e, n in xy if e < 521200)
    assert on_row == [521004, 521012, 521028, 521036, 521044, 521052, 521060, 521068, 521076, 521084, 521092]
    assert [round(e, 1) for e, n in xy if e > 521200] == [521302.5]
    assert all(g["tags"]["natural"] == "tree" and g["id"] <= -20_000_000 for g in got)
    assert all(g["tags"].get("genus") == "Tilia" for g, (e, _) in zip(got, xy) if e < 521200)
    assert woodland.polygons_only({"elements": [row]}) == {"elements": []}


def _tif(path, grid, e0, n1):
    import rasterio
    from rasterio.transform import from_origin
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=grid.shape[0], width=grid.shape[1], count=1, dtype="float32",
                       transform=from_origin(e0, n1, 1, 1)) as f:
        f.write(grid.astype("float32"), 1)


def _crown(chm, e, n, h, e0=0, n1=500):
    yy, xx = np.mgrid[:chm.shape[0], :chm.shape[1]]
    np.maximum(chm, np.clip(h - 0.8 * np.hypot(yy - (n1 - n), xx - (e - e0)), 0, None), out=chm)


def test_crowns_fill_the_greens_and_show_over_the_roofs(tmp_path):
    """A crown is a tree in a wood near the route, in a park past the grid's band, in a back garden near the route or a tall one
    further back; never in the grid's band of a park, on the road, in a building, on a mapped tree or over CROWN_MAX_M."""
    chm = np.zeros((500, 500))
    keep = {(30, 450): "wood", (150, 450): "park", (30, 300): "garden", (130, 300): "tall garden"}
    for (e, n), h in [((30, 450), 12), ((150, 450), 15), ((30, 300), 7), ((130, 300), 12),   # kept
                      ((30, 400), 15),      # a park within the grid's band: scatter plants it
                      ((130, 200), 8),      # a back garden 130 m off, under TALL_M
                      ((250, 200), 20),     # past REACH_M
                      ((3, 100), 15),       # over the road
                      ((60, 100), 15),      # in a building
                      ((90, 100), 15),      # a mapped tree
                      ((30, 200), 60)]:     # a bridge tower, not a tree (over CROWN_MAX_M)
        _crown(chm, e, n, h)
    _tif(tmp_path / "dsm" / f"{E0}_{N0}.tif", 10 + chm, E0, N0 + 500)
    _tif(tmp_path / "dtm" / f"{E0}_{N0}.tif", np.full((500, 500), 10.0), E0, N0 + 500)
    els = [_way(1, _at([(10, 430), (60, 430), (60, 480), (10, 480), (10, 430)]), natural="wood"),
           _way(2, _at([(10, 380), (200, 380), (200, 470), (70, 470), (70, 420), (10, 420), (10, 380)]), leisure="park")]
    c = {"built": {"1042_356": ([{"footprint": _at([(50, 90), (70, 90), (70, 110), (50, 110)])}], [])},
         "index": [(el, None) for el in els], "water": [], "side": [], "net": MultiLineString([_at([(0, 0), (0, 500)])])}
    counts = {}
    got = _bng(st.canopy_nodes(c, tmp_path, _at([(90.5, 99.5)]), counts))
    assert sorted((round(e - E0 - .5), round(n - N0 + .5)) for e, n in got) == sorted(keep)   # a crown is its 1 m cell's centre
    assert counts == {"wood": 1, "park": 1, "garden": 1, "tall garden": 1}


def test_the_park_grid_keeps_off_open_ground_without_canopy(monkeypatch):
    """Barnes Common's clearings and cricket ground: the grid plants a park's heath or pitch only where the LiDAR has canopy."""
    def sample(paths, pts):
        pts = np.asarray(pts).reshape(-1, 2)
        return np.full(len(pts), 100.0) if paths == "dtm" else np.where(pts[:, 1] > 200, 115.0, 100.5)   # canopy north of 200
    monkeypatch.setattr(scatter.elevation, "sample", sample)
    road = [(0.0, float(y)) for y in range(0, 401, 2)]
    park = Polygon([(-100, 0), (100, 0), (100, 400), (-100, 400)])
    heath = box(-100, 100, 100, 300)
    t = scatter.trees({"elements": []}, road, [park], "dtm", "dsm", bbox=(-1e6, -1e6, 1e6, 1e6), open_ground=heath)
    assert not any(heath.contains(Point(e, n)) and n < 200 for e, n, _, _ in t)
    assert any(heath.contains(Point(e, n)) and n > 200 for e, n, _, _ in t)
    assert any(n < 100 for e, n, _, _ in t)   # the park's lawn off the heath keeps its grid


def test_the_new_greens_are_painted():
    info = {"e0": E0, "n0": N0, "cell_m": 2.0, "cols": 50, "rows": 50}
    osm = {"elements": [_way(1, _at([(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]), landuse="forest"),
                        _way(2, _at([(60, 60), (98, 60), (98, 98), (60, 98), (60, 60)]), natural="heath")]}
    lc = landcover.rasterize(osm, info)
    assert lc[5, 5] == landcover.WOOD and lc[40, 40] == landcover.GRASS and lc[25, 5] == landcover.URBAN


def test_woods_scrubs_and_heaths_are_unions_cut_to_the_chunks():
    base = {"elements": [_way(1, _at([(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]), natural="wood"),
                         _way(2, _at([(5, 5), (8, 5), (8, 8), (5, 8), (5, 5)]), natural="scrub")]}           # 9 m2: a verge's clump
    greenery = {"elements": [_way(3, _at([(50, 0), (150, 0), (150, 100), (50, 100), (50, 0)]), landuse="forest"),
                             _way(4, _at([(300, 0), (400, 0), (400, 100), (300, 100), (300, 0)]), natural="heath")]}
    got = vegetation.build_layers({"elements": []}, base, (E0 - 1000, N0 - 1000, E0 + 1000, N0 + 1000), greenery,
                                  box(E0 - 10, N0 - 10, E0 + 350, N0 + 200))
    assert len(got["woods"]) == 1 and abs(Polygon(got["woods"][0]).area - 15000) < 1 and got["wood_holes"] == [[]]
    assert got["scrubs"] == [] and len(got["heaths"]) == 1 and abs(Polygon(got["heaths"][0]).area - 5000) < 1
