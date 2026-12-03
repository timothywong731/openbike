import math

import numpy as np
import pytest
from shapely.geometry import LineString, MultiLineString, Point, box
from shapely.ops import unary_union

from worldbuild import chunks, lidar

X0, Y0 = 528000.0, 183000.0


def test_chunk_tiles_cover_the_corridor_and_nothing_else():
    roads = MultiLineString([[(X0 + 10, Y0 + 10), (X0 + 1700, Y0 + 30)], [(X0 + 1700, Y0 + 30), (X0 + 1750, Y0 - 1400)]])
    corridor = roads.buffer(200)
    ids = chunks.tiles(corridor)
    boxes = [box(*chunks.bounds(cid)) for cid in ids]
    assert unary_union(boxes).contains(corridor)
    assert all(b.intersects(corridor) for b in boxes)
    assert len(set(ids)) == len(ids) and all(b.area == lidar.TILE_M ** 2 for b in boxes)
    cid = ids[0]
    e0, n0, e1, n1 = chunks.bounds(cid)
    assert cid == f"{int(e0 // 500)}_{int(n0 // 500)}" and e1 - e0 == 500 == n1 - n0


def side(i, pts, name="", hw="residential"):
    return ({"highway": hw, "name": name}, [(X0 + x, Y0 + y) for x, y in pts], i)


def test_barriers_sit_on_side_streets_12m_in_from_the_network():
    net = LineString([(X0, Y0), (X0 + 400, Y0)])
    lines = [side(1, [(100, 0), (100, -100)], "Tee Mews"),               # T junction
             side(2, [(300, -100), (300, 100)], "Cross Street"),          # crosses the network: one barrier each side
             side(3, [(50, 4), (350, 4)], "Parallel Path"),               # runs alongside: never a junction
             side(4, [(100, 200), (300, 200)], "Far Street"),             # never meets the network
             side(5, [(390, 0), (395, -6)], "Stub")]                      # too short to set a barrier back 12 m
    z = lambda xy: np.full(len(xy), 20.0)
    bs = chunks.barriers(lines, net, z)
    got = sorted((round(b["e"] - X0), round(b["n"] - Y0), b["road"]) for b in bs)
    assert got == [(100, -12, "Tee Mews"), (300, -12, "Cross Street"), (300, 12, "Cross Street")]
    for b in bs:
        assert net.distance(Point(b["e"], b["n"])) == pytest.approx(12, abs=0.5)
        assert b["z"] == 20.0 and b["width_m"] == 6.0 and b["gate"] is False
    tee = next(b for b in bs if b["road"] == "Tee Mews")
    assert tee["heading_rad"] == pytest.approx(math.pi, abs=1e-6)   # bearing along the side street, away from the junction (south)


def test_runs_split_a_polyline_by_chunk_with_one_point_of_overlap():
    pts = [[X0 + 490 + i, Y0 + 100, 1.0] for i in range(21)]          # 490..510 crosses the chunk edge at 500
    a = chunks.runs(pts, (X0, Y0, X0 + 500, Y0 + 500))
    b = chunks.runs(pts, (X0 + 500, Y0, X0 + 1000, Y0 + 500))
    assert len(a) == len(b) == 1
    assert a[0][0][0] == X0 + 490 and a[0][-1][0] == X0 + 500       # one point past the edge, so pieces meet
    assert b[0][0][0] == X0 + 499 and b[0][-1][0] == X0 + 510
    assert chunks.runs(pts, (X0 + 2000, Y0, X0 + 2500, Y0 + 500)) == []
