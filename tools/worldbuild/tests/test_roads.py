import math
from worldbuild.roads import chain_loop, orient_clockwise, resample, rotate_to_nearest, signed_area


def test_chain_loop_joins_reversed_ways():
    ways = [[(0, 0), (10, 0)], [(10, 10), (10, 0)], [(10, 10), (0, 10)], [(0, 10), (0, 0)]]
    loop = chain_loop(ways)
    assert len(loop) == 4 and set(loop) == {(0, 0), (10, 0), (10, 10), (0, 10)}


def test_chain_loop_open_raises():
    try:
        chain_loop([[(0, 0), (10, 0)], [(10, 0), (10, 10)]])
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_orient_clockwise():
    assert signed_area(orient_clockwise([(0, 0), (10, 0), (10, 10), (0, 10)])) < 0
    assert signed_area(orient_clockwise([(0, 0), (0, 10), (10, 10), (10, 0)])) < 0


def test_resample_closed_spacing():
    pts = resample([(0, 0), (100, 0), (100, 100), (0, 100)], 2.0, closed=True)
    assert len(pts) == 200
    d = [math.dist(pts[i], pts[(i + 1) % 200]) for i in range(200)]
    assert max(d) <= 2.0 + 1e-6 and min(d) > 1.9


def test_resample_open():
    pts = resample([(0, 0), (10, 0)], 2.0, closed=False)
    assert pts[0] == (0, 0) and pts[-1] == (10, 0) and len(pts) == 6


def test_rotate_to_nearest():
    pts = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert rotate_to_nearest(pts, (9, 11))[0] == (10, 10)
