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
    region, z, blend = pads.front_pad(fp, [[(0, 0), (20, 0)]], ground=29.8, sample=dtm)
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
    region, z, _ = got[0]
    assert region.contains(box(105, 196, 115, 199)) and np.isclose(z(np.array([110.0]), np.array([197.0]))[0], 29.0)
    assert pads.regents_pads(survey, lambda pts: np.zeros(len(pts)), bbox=(0, 0, 50, 50)) == []   # outside the area: none
