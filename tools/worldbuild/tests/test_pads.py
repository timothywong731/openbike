"""Terrain pads (M12 m12-ground): the DTM levelled under a landmark's apron, so its plinth meets level ground."""
import numpy as np
from rasterio.transform import from_origin
from shapely.geometry import LineString, Polygon, box

from worldbuild import pads
from worldbuild.elevation import level_array


def _dtm(h=20.0):
    """A 40 x 40 m DTM at 1 m cells, top-left (0, 40), flat at h."""
    return np.full((40, 40), h, dtype="float32"), from_origin(0, 40, 1, 1)


def _at(arr, tf, e, n):
    return arr[int((tf.f - n) / -tf.e), int((e - tf.c) / tf.a)]


def test_level_sets_the_region_blends_out_and_keeps_off_the_road():
    arr, tf = _dtm()
    arr[:, 10:14] = 17.0                                           # a trench along e 10..14 (a basement area)
    level_array(arr, tf, [(box(8, 8, 16, 32), lambda e, n: np.full(len(e), 19.5), 4.0)], keep_out=box(0, 0, 40, 4))
    assert _at(arr, tf, 11.5, 20.5) == 19.5 and _at(arr, tf, 8.5, 20.5) == 19.5         # inside: the level, trench filled
    assert 19.5 < _at(arr, tf, 17.5, 20.5) < 20.0                                     # 1.5 m out: easing back to the DTM
    assert _at(arr, tf, 21.5, 20.5) == 20.0                                           # past the blend: untouched
    assert _at(arr, tf, 11.5, 36.5) == 17.0                                          # the trench beyond the blend stays
    assert _at(arr, tf, 11.5, 2.5) == 17.0                                            # the road's reach is never touched


def test_level_fills_nodata_inside_and_follows_a_level_function():
    arr, tf = _dtm()
    arr[20, 20] = np.nan
    level_array(arr, tf, [(box(15, 15, 25, 25), lambda e, n: 10 + 0.1 * e, 0.0)])
    assert np.isclose(_at(arr, tf, 20.5, 19.5), 12.05) and np.isclose(_at(arr, tf, 15.5, 19.5), 11.55)
    assert _at(arr, tf, 26.5, 19.5) == 20.0                                           # no blend: a hard edge


def test_front_pad_levels_the_area_to_the_pavement_never_above_ground():
    # A 20 x 12 m block, its front the south edge (y = 0, outward -y); the DTM: the area 2.5 m deep up to 5 m out, the pavement
    # beyond falling east 29.9 -> 29.5, the back yard (north) 2 m lower.
    fp = Polygon([(0, 0), (20, 0), (20, 12), (0, 12)])
    def dtm(pts):
        p = np.asarray(pts, float)
        area = (p[:, 1] > -5) | ((p[:, 1] > -8.5) & (p[:, 0] > 9) & (p[:, 0] < 17))   # 8.5 m wide by the steps at e 9-17
        return np.where(p[:, 1] > 12, 27.5, np.where(area, 27.4, 29.9 - 0.02 * p[:, 0]))
    region, z, blend, wide = pads.front_pad(fp, [[(0, 0), (20, 0)]], ground=29.8, sample=dtm)
    at = lambda x, y: float(z(np.array([x]), np.array([y]))[0])
    assert np.isclose(at(10, -2), 29.7, atol=.05)                   # the pavement straight out (29.7), not the area floor
    assert np.isclose(at(1, -1), 29.8, atol=.01)                    # capped at the survey's ground where the pavement is higher
    assert at(18, -3) < at(2, -3) - .2                              # the street's fall kept along the front
    assert np.isclose(at(13, -2), 29.9 - .02 * 13, atol=.05)      # where the area reaches past the apron, the pavement past it
    assert region.contains(LineString([(1, -.5), (19, -6.5)]))      # the area and the pavement out to the apron
    assert not region.intersects(box(0, 4, 20, 20))                 # nor the block's interior past the wall base, nor its back
    assert blend > 0


def test_front_edges_join_into_runs():
    edges = [[(0, 0), (5, 0)], [(5, 0), (9, 3)], [(20, 0), (25, 0)]]
    assert [list(r.coords) for r in pads.runs(edges)] == [[(0, 0), (5, 0), (9, 3)], [(20, 0), (25, 0)]]


def test_lido_pad_is_the_terrace_plane_over_the_slab():
    region, z, blend = pads.lido_pad()
    e, n = pads.lido_bng(45.0, -10.9)                               # the cafe front
    assert region.contains(box(e - .1, n - .1, e + .1, n + .1))
    assert np.isclose(z(np.array([e]), np.array([n]))[0], 15.6892 + .001926 * 45 + .027439 * 10.9, atol=1e-3)
    assert not region.contains(box(*pads.lido_bng(62.0, 0.0), *[v + .1 for v in pads.lido_bng(62.0, 0.0)]))
    assert blend > 0


def test_regents_pads_cover_every_surveyed_terrace_part():
    survey = {"terraces": {"t": {"origin": [100.0, 200.0], "parts": [
        {"ground": 30.0, "footprint": [[0, 0], [20, 0], [20, 12], [0, 12]], "front": [[[0, 0], [20, 0]]]},
        {"ground": 31.0, "footprint": [[30, 0], [40, 0], [40, 12], [30, 12]], "front": []}]}}}
    got = pads.regents_pads(survey, lambda pts: np.full(len(pts), 29.0), bbox=(0, 0, 1000, 1000))
    assert len(got) == 1                                            # a part with no dressed front gets none
    region, z, *_ = got[0]
    assert region.contains(box(105, 196, 115, 199)) and np.isclose(z(np.array([110.0]), np.array([197.0]))[0], 29.0)
    assert pads.regents_pads(survey, lambda pts: np.zeros(len(pts)), bbox=(0, 0, 50, 50)) == []   # outside the area: none


def test_front_pad_levels_only_out_from_the_front():
    """A shallow block (4 m deep): the apron runs out from the front, never behind the block (the two-sided band levelled 3-13 m2
    slivers behind four fronts), and keeps the wall's base strip inside the footprint."""
    fp = Polygon([(0, 0), (20, 0), (20, 4), (0, 4)])
    region, _, _, wide = pads.front_pad(fp, [[(0, 0), (20, 0)]], ground=30.0, sample=lambda pts: np.full(len(pts), 29.5))
    assert not region.intersects(box(-5, 4.01, 25, 12))                # nothing behind the block
    assert region.contains(box(1, 0.2, 19, 1.4))                        # the wall's base strip
    assert region.contains(box(1, -6.9, 19, -0.1))                      # the apron out to APRON_M
    assert wide.contains(box(1, -20, 19, -0.1)) and not wide.intersects(box(-5, 0.01, 25, 12))   # its blend widens out front only
    assert not wide.intersects(box(21, -20, 30, -1))                    # not round the end along the street


def test_level_blend_widens_with_the_height_difference():
    """A pad 2.4 m over the DTM eases back at about 0.5 m per 2 m cell within its wide zone, not in the base 2 m blend; a small
    one keeps it, and so does one with no wide zone (the lido: the cafe backs into the bank, whose ground is the LiDAR's)."""
    up = lambda h: (lambda e, n: np.full(len(e), h))
    arr, tf = _dtm(20.0)
    level_array(arr, tf, [(box(0, 0, 10, 40), up(22.4), 2.0, box(10, 0, 40, 40))])
    row = arr[20, 10:40]                                               # e 10.5 .. 39.5, out from the pad's east edge
    assert np.abs(np.diff(row[::2])).max() <= 0.55 and row[0] > 22.3 and np.isclose(row[-1], 20.0)
    arr, tf = _dtm(20.0)
    level_array(arr, tf, [(box(0, 0, 10, 40), up(20.2), 2.0, box(10, 0, 40, 40))])
    assert _at(arr, tf, 12.5, 20.5) == 20.0                             # 0.2 m: the 2 m blend
    arr, tf = _dtm(20.0)
    level_array(arr, tf, [(box(0, 0, 10, 40), up(22.4), 2.0, box(10, 0, 40, 20))])
    assert _at(arr, tf, 12.5, 10.5) > 22.0 and _at(arr, tf, 12.5, 30.5) == 20.0   # widened only within wide
    arr, tf = _dtm(20.0)
    level_array(arr, tf, [(box(0, 0, 10, 40), up(22.4), 2.0)])
    assert _at(arr, tf, 10.5, 20.5) > 22.0 and _at(arr, tf, 12.5, 20.5) == 20.0  # no wide zone: the 2 m blend


def test_level_never_raises_the_ground_against_another_building():
    """Next to a pad, the ground against a building that is not the pad's own stays where it was (no hump up its wall)."""
    arr, tf = _dtm(20.0)
    level_array(arr, tf, [(box(0, 0, 10, 40), lambda e, n: np.full(len(e), 21.5), 2.0)], others=box(12, 10, 30, 30))
    assert _at(arr, tf, 12.5, 20.5) == 20.0 and _at(arr, tf, 11.5, 20.5) < 21.0  # at its wall untouched, easing in before
    assert _at(arr, tf, 11.5, 2.5) > _at(arr, tf, 11.5, 20.5)                    # away from it, the blend as usual


def test_others_are_the_buildings_that_are_not_a_pads_own():
    survey = {"terraces": {"t": {"origin": [0.0, 0.0], "parts": [
        {"ground": 30.0, "footprint": [[0, 0], [20, 0], [20, 12], [0, 12]], "front": [[[0, 0], [20, 0]]]}]}}}
    blds = [Polygon([(0.5, 0.5), (19.5, 0.5), (19.5, 11.5), (0.5, 11.5)]),                 # the terrace's own OSM outline
            Polygon([(21, 0), (30, 0), (30, 10), (21, 10)])]                               # its neighbour
    got = pads.others(blds, survey, [])
    assert got.equals(blds[1])


def test_wharf_pad_lowers_the_plaza_to_its_floor():
    arr, tf = _dtm(9.0)
    level_array(arr, tf, [(box(10, 10, 30, 30), lambda e, n: np.full(len(e), 4.0), 0.0)])
    assert _at(arr, tf, 20.5, 20.5) == 4.0 and _at(arr, tf, 9.5, 20.5) == 9.0    # hard edge: no bank outside


def test_wharf_pad_never_lowers_the_route():
    arr, tf = _dtm(9.0)
    level_array(arr, tf, [(box(10, 10, 30, 30), lambda e, n: np.full(len(e), 4.0), 0.0)], keep_out=box(0, 18, 40, 22))
    assert _at(arr, tf, 20.5, 20.5) == 9.0


def test_area_pads_include_the_wharf_sunken_sites():
    regions = [r for r, *_ in pads.wharf_pads()]
    assert len(regions) == 2 and all(r.area > 100 for r in regions)
    levels = [lvl(np.zeros(1), np.zeros(1))[0] for _, lvl, _ in pads.wharf_pads()]
    assert levels == [4.47, 6.03]
    out, _ = pads.area_pads((537000, 180000, 538000, 181000), lambda xy: np.zeros(len(xy)))
    assert [o[0].equals(r) for o, r in zip(out[-2:], regions)] == [True, True]
