import math

import numpy as np
from worldbuild.roads import smooth_loop, chain_loop, orient_clockwise, resample, rotate_to_nearest, signed_area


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


def test_smooth_loop_removes_spur():
    # r=200 circle (120 points) with a 2 m wide, 15 m spike on the bottom
    ang = np.linspace(0, 2 * np.pi, 120, endpoint=False)[::-1]
    ring = [(200 * math.cos(t), 200 * math.sin(t)) for t in ang]
    i = int(np.argmin([p[1] for p in ring]))
    ring[i:i + 1] = [(ring[i][0] - 1, ring[i][1]), (ring[i][0] - 1, ring[i][1] - 15), (ring[i][0] + 1, ring[i][1] - 15), (ring[i][0] + 1, ring[i][1])]
    assert min(p[1] for p in ring) < -210
    a = np.asarray(resample(smooth_loop(ring), 2.0, closed=True))
    assert a[:, 1].min() > -200.5  # spike gone
    h = np.arctan2(*np.diff(np.vstack([a, a[:1]]), axis=0).T[::-1])
    turn = np.abs(np.degrees(np.angle(np.exp(1j * (np.roll(h, -3) - h)))))
    assert turn.max() <= 45
