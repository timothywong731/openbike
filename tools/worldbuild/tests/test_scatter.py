import math

import pytest
import numpy as np
from shapely.geometry import LineString, Point, Polygon

from worldbuild import scatter
from worldbuild.geo import bng_to_wgs84


def test_trees_stay_off_road_and_inside_parks(monkeypatch):
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 100.0 if paths == "dtm" else 115.0))
    road = [(0.0, float(y)) for y in range(0, 401, 2)]
    park = Polygon([(-100, 0), (100, 0), (100, 400), (-100, 400)])
    lat, lon = bng_to_wgs84(np.array([528000.0]), np.array([183000.0]))  # far from the park: dropped by nothing, kept only if inside bbox=None
    osm = {"elements": [{"type": "node", "lat": float(lat[0]), "lon": float(lon[0]), "tags": {"natural": "tree"}}]}
    t = scatter.trees(osm, road, [park], "dtm", "dsm", spacing_m=12, setback_m=8, jitter_m=3, bbox=(-1e6, -1e6, 1e6, 1e6))
    line = LineString(road)
    scattered = [p for p in t if abs(p[0]) < 1000]
    assert len(scattered) > 50
    for e, n, h, ht in scattered:
        assert line.distance(Point(e, n)) >= 5 and park.contains(Point(e, n))
        assert h == 100.0 and ht == 15.0


def test_the_tree_grid_leaves_bare_ground_to_osm(monkeypatch):
    """bare (the ways in a tunnel) is no-grid ground only: the Hyde Park Corner island's lawn over the Piccadilly Underpass had 11 invented
    trees, one hiding Wellington Arch's quadriga from the island approach (0.18)."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 100.0 if paths == "dtm" else 115.0))
    road = [(0.0, float(y)) for y in range(0, 401, 2)]
    park = Polygon([(-100, 0), (100, 0), (100, 400), (-100, 400)])
    tunnel = LineString([(40, -10), (40, 410)]).buffer(10)
    t = scatter.trees({"elements": []}, road, [park], "dtm", "dsm", bbox=(-1e6, -1e6, 1e6, 1e6), bare=tunnel)
    assert len(t) > 40 and not any(tunnel.contains(Point(e, n)) for e, n, _, _ in t)
    assert any(tunnel.contains(Point(e, n)) for e, n, _, _ in scatter.trees({"elements": []}, road, [park], "dtm", "dsm", bbox=(-1e6, -1e6, 1e6, 1e6)))


def test_railings_near_road_only(monkeypatch):
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 7.0))
    lat, lon = bng_to_wgs84(np.array([528000.0, 528000.0, 528000.0, 528000.0]), np.array([183000.0, 183100.0, 183500.0, 183600.0]))
    way = lambda i, a, b: {"type": "way", "id": i, "tags": {"barrier": "fence"}, "geometry": [{"lat": float(lat[a]), "lon": float(lon[a])}, {"lat": float(lat[b]), "lon": float(lon[b])}]}
    osm = {"elements": [way(1, 0, 1), way(2, 2, 3)]}
    road = [(527990.0, 183000.0 + y) for y in range(0, 101, 2)]
    r = scatter.railings(osm, road, max_dist_m=30, dtm="dtm")
    assert len(r) == 1 and all(p[2] == 7.0 for p in r[0])


def test_default_tree_height_deterministic_and_varied():
    e = np.linspace(528000, 528500, 200)
    h = scatter.default_height(e, e * 0.5)
    assert (h >= 8).all() and (h <= 14).all() and h.std() > 1.0
    assert (h == scatter.default_height(e, e * 0.5)).all()


def test_osm_trees_step_off_drawn_roads_and_walls(monkeypatch):
    """An OSM tree on a drawn side street's edge or by a wall steps straight out to 0.3 m past it; one deep in the road or in a
    building is dropped; one in a footway pit beside the road stays put; the park scatter never stands on either."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0))
    E0, N0 = 528000.0, 183000.0
    ribbon = LineString([(E0 - 50, N0), (E0 + 150, N0)]).buffer(3.0)                  # a 6 m side street along n = N0
    house = Polygon([(E0 + 100, N0 + 20), (E0 + 120, N0 + 20), (E0 + 120, N0 + 40), (E0 + 100, N0 + 40)])
    avoid = ribbon.union(house.buffer(0.6))
    at = {"edge": (10, 2.4), "deep": (20, 0.5), "pit": (30, 4.0), "wall": (110, 19.6), "inside": (110, 30)}
    lat, lon = bng_to_wgs84(np.array([E0 + x for x, _ in at.values()]), np.array([N0 + y for _, y in at.values()]))
    osm = {"elements": [{"type": "node", "lat": float(a), "lon": float(o), "tags": {"natural": "tree"}} for a, o in zip(lat, lon)]}
    park = Polygon([(E0 - 50, N0 - 60), (E0 + 150, N0 - 60), (E0 + 150, N0 + 60), (E0 - 50, N0 + 60)])
    net = [(E0 - 50, N0 - 55), (E0 + 150, N0 - 55)]                                    # the network, its scatter band reaching the street
    got = scatter.trees(osm, net, [park], "dtm", "dsm", bbox=None, avoid=avoid)
    real = {k: next((t for t in got if abs(t[0] - E0 - x) < 1.5 and abs(t[1] - N0 - y) < 1.5), None) for k, (x, y) in at.items()}
    assert real["deep"] is None and real["inside"] is None
    assert real["edge"][1] - N0 == pytest.approx(3.3, abs=0.02) and real["edge"][0] - E0 == pytest.approx(10, abs=0.02)
    assert real["wall"][1] - N0 == pytest.approx(20 - 0.9, abs=0.02)
    assert real["pit"][:2] == [E0 + 30, N0 + 4.0] or math.dist(real["pit"][:2], (E0 + 30, N0 + 4)) < 0.01
    assert len(got) > 50 and not any(avoid.contains(Point(t[0], t[1])) for t in got)


def test_park_scatter_stays_off_paved_highway_areas(monkeypatch):
    """landcover paints an area=yes paved footway as asphalt or paving: the park's grid scatter plants nothing in it, while an OSM
    tree mapped there (Canada Gate's apron) stays where it is."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0))
    E0, N0 = 528000.0, 183000.0
    ring = [(E0 + 20, N0 + 20), (E0 + 80, N0 + 20), (E0 + 80, N0 + 80), (E0 + 20, N0 + 80), (E0 + 20, N0 + 20)]
    lat, lon = bng_to_wgs84(np.array([e for e, _ in ring] + [E0 + 50]), np.array([n for _, n in ring] + [N0 + 50]))
    geom = [{"lat": float(a), "lon": float(o)} for a, o in zip(lat[:-1], lon[:-1])]
    osm = {"elements": [{"type": "way", "id": 1, "geometry": geom,
                         "tags": {"highway": "footway", "area": "yes", "surface": "asphalt"}},
                        {"type": "node", "lat": float(lat[-1]), "lon": float(lon[-1]), "tags": {"natural": "tree"}}]}
    park = Polygon([(E0 - 50, N0 - 50), (E0 + 150, N0 - 50), (E0 + 150, N0 + 150), (E0 - 50, N0 + 150)])
    net = [(E0 - 50, N0 + 10), (E0 + 150, N0 + 10)]                                    # its scatter band covers the apron
    got = scatter.trees(osm, net, [park], "dtm", "dsm", bbox=None, avoid=Point(E0 - 40, N0 + 140).buffer(1))
    apron = Polygon(ring).buffer(-0.5)
    inside = [t for t in got if apron.contains(Point(t[0], t[1]))]
    assert len(got) > 50 and len(inside) == 1 and math.dist(inside[0][:2], (E0 + 50, N0 + 50)) < 0.01


def _osm_trees(pts):
    lat, lon = bng_to_wgs84(np.array([e for e, _ in pts]), np.array([n for _, n in pts]))
    return {"elements": [{"type": "node", "lat": float(a), "lon": float(o), "tags": {"natural": "tree"}} for a, o in zip(lat, lon)]}


def _canopy(m):
    """elevation.sample with the ground at 10 m and the DSM m above it everywhere."""
    return lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 10.0 + (m if paths == "dsm" else 0.0))


def test_a_real_tree_deep_in_a_drawn_road_steps_out_at_any_depth_and_keeps_its_canopy(monkeypatch):
    """An OSM tree with LiDAR canopy over 3 m stands where it is mapped, so it is never dropped: from the middle of a 9 m ribbon (the
    Trafalgar Square road over Canada House's tree row) it steps straight out to STEP_OUT_M past the nearer kerb, at the mapped tree's
    canopy height; one in a drawn building deeper than STEP_M (a courtyard the game roofs over) still goes."""
    monkeypatch.setattr(scatter.elevation, "sample", _canopy(14.0))
    E0, N0 = 528000.0, 183000.0
    ribbon = LineString([(E0 - 50, N0), (E0 + 150, N0)]).buffer(4.5)
    house = Polygon([(E0 + 100, N0 + 20), (E0 + 120, N0 + 20), (E0 + 120, N0 + 40), (E0 + 100, N0 + 40)])
    avoid, walls = ribbon.union(house.buffer(scatter.WALL_M)), house.buffer(scatter.WALL_M)
    got = scatter.trees(_osm_trees([(E0 + 10, N0 + 1.0), (E0 + 110, N0 + 30)]), [(E0 - 50, N0 - 80), (E0 + 150, N0 - 80)], [], "dtm", "dsm",
                        avoid=avoid, walls=walls)
    assert len(got) == 1
    e, n, h, ch = got[0]
    assert (e - E0, n - N0) == (pytest.approx(10, abs=0.02), pytest.approx(4.5 + scatter.STEP_OUT_M, abs=0.02)) and ch == 14.0


def test_a_low_tree_keeps_the_one_metre_step(monkeypatch):
    """Without LiDAR canopy over 3 m a mapped tree may be gone or a sapling: deep in a road it is dropped, as before."""
    monkeypatch.setattr(scatter.elevation, "sample", _canopy(2.0))
    E0, N0 = 528000.0, 183000.0
    avoid = LineString([(E0 - 50, N0), (E0 + 150, N0)]).buffer(4.5)
    got = scatter.trees(_osm_trees([(E0 + 10, N0 + 1.0), (E0 + 20, N0 + 3.8)]), [(E0 - 50, N0 - 80), (E0 + 150, N0 - 80)], [], "dtm", "dsm",
                        avoid=avoid)
    assert [(round(t[0] - E0, 2), round(t[1] - N0, 2)) for t in got] == [(20.0, 4.8)]


def test_a_tree_mapped_at_its_crowns_edge_is_a_real_tree(monkeypatch):
    """OSM maps a trunk to a metre or so: a tree whose crown rises over 3 m within CROWN_M of its mapped point is a real tree (Northumberland
    Avenue's by South Africa House reads 2.2 m at the point and 6.7 m a metre east), so it steps out at any depth; its height stays the
    point's reading (seeded where that is low)."""
    E0, N0 = 528000.0, 183000.0
    def sample(paths, pts):
        pts = np.asarray(pts).reshape(-1, 2)
        return 10.0 + (np.where(pts[:, 0] - E0 >= 10.9, 14.0, 2.0) if paths == "dsm" else np.zeros(len(pts)))
    monkeypatch.setattr(scatter.elevation, "sample", sample)
    avoid = LineString([(E0 - 50, N0), (E0 + 150, N0)]).buffer(4.5)
    got = scatter.trees(_osm_trees([(E0 + 10, N0 + 1.0), (E0 + 30, N0 + 1.0)]), [(E0 - 50, N0 - 80), (E0 + 150, N0 - 80)], [], "dtm", "dsm",
                        avoid=avoid)
    assert [(round(t[0] - E0, 2), round(t[1] - N0, 2)) for t in got] == [(10.0, 4.8), (30.0, 4.8)]
    assert 8.0 <= got[0][3] < 14.0 and got[1][3] == 14.0   # seeded, LiDAR


def test_no_trunk_keeps_trees_off_the_rideable_corridor_and_the_extracted_buildings():
    """The ridden roads are clear to RIDE_M of their centreline (a 3 m track too), the drawn side streets between their kerbs, and the
    walls are the buildings and arches the game extrudes (footprint rings), not raw OSM: a building=no outline is no wall."""
    track = LineString([(0, 0), (100, 0)])
    side_street = LineString([(0, 50), (100, 50)])
    house = [[40, 20], [60, 20], [60, 30], [40, 30]]
    avoid, walls = scatter.no_trunk([(side_street, 6.0)], [house], ride=[(track, 3.0)])
    assert avoid.contains(Point(50, scatter.RIDE_M - 0.1)) and not avoid.contains(Point(50, scatter.RIDE_M + 0.1))
    assert avoid.contains(Point(50, 52.9)) and not avoid.contains(Point(50, 53.1))
    assert walls.contains(Point(50, 19.5)) and avoid.contains(Point(50, 19.5)) and not walls.contains(Point(50, 19.3))


def test_a_stepped_tree_belongs_to_the_chunk_it_steps_into(monkeypatch):
    """Chunks list the OSM trees round their edge too and keep the ones whose stepped point lies inside (half-open, as the game's
    chunk test): a tree mapped in a road ribbon just west of a seam that steps east over it is the east chunk's, never lost."""
    monkeypatch.setattr(scatter.elevation, "sample", _canopy(12.0))
    E0, N0 = 528000.0, 183000.0
    ribbon = LineString([(E0 - 3, N0 - 50), (E0 - 3, N0 + 50)]).buffer(3.0)   # x in [E0 - 6, E0]
    osm = _osm_trees([(E0 - 1.0, N0)])
    road = [(E0 - 100, N0 - 80), (E0 + 100, N0 - 80)]
    west = scatter.trees(osm, road, [], "dtm", "dsm", bbox=(E0 - 500, N0 - 250, E0, N0 + 250), avoid=ribbon)
    east = scatter.trees(osm, road, [], "dtm", "dsm", bbox=(E0, N0 - 250, E0 + 500, N0 + 250), avoid=ribbon)
    assert west == [] and len(east) == 1 and east[0][0] - E0 == pytest.approx(scatter.STEP_OUT_M, abs=0.02)


def test_a_garden_squares_railings_seen_from_a_route_are_drawn_further_out(monkeypatch):
    """Park Crescent Gardens' railings (OSM 1301727865) stand about 150 m from the Outer Circle across open ground: a park's or garden's
    railings are drawn to GARDEN_RAIL_M when their middle sees the route past every drawn building. A plain fence that far is not, nor a
    garden's railings behind a building, nor a barrier ring that is itself a building (the Bakerloo air shafts' walls)."""
    monkeypatch.setattr(scatter.elevation, "sample", lambda paths, pts: np.full(len(np.asarray(pts).reshape(-1, 2)), 7.0))
    E0, N0 = 528000.0, 183000.0
    def way(i, pts, **tags):
        lat, lon = bng_to_wgs84(np.array([E0 + x for x, _ in pts]), np.array([N0 + y for _, y in pts]))
        return {"type": "way", "id": i, "tags": {"barrier": "fence", **tags}, "geometry": [{"lat": float(a), "lon": float(o)} for a, o in zip(lat, lon)]}
    square = Polygon([(0, 100), (100, 100), (100, 160), (0, 160)])
    hidden = Polygon([(200, 100), (300, 100), (300, 160), (200, 160)])
    block = [[190, 60], [310, 60], [310, 90], [190, 90]]                                      # a terrace between the road and the second
    osm = {"elements": [way(1, [(0, 102), (100, 102)]),                                       # the square's railing, 102 m off: drawn
                        way(2, [(-200, 120), (-100, 120)]),                                   # a plain fence 120 m off: not
                        way(3, [(200, 102), (300, 102)]),                                     # the hidden square's: behind the terrace
                        way(4, [(40, 140), (44, 140), (44, 144), (40, 144), (40, 140)], building="air_shaft", **{"barrier": "wall"})]}
    road = [(E0 - 300, N0), (E0 + 400, N0)]
    gardens = [Polygon([(E0 + x, N0 + y) for x, y in p.exterior.coords]) for p in (square, hidden)]
    r = scatter.railings(osm, road, dtm="dtm", gardens=gardens, blockers=[[[E0 + x, N0 + y] for x, y in block]])
    assert len(r) == 1 and {round(p[1] - N0) for p in r[0]} == {102} and min(p[0] for p in r[0]) - E0 == pytest.approx(0, abs=0.01)


def test_no_crown_reaches_a_raised_roads_lane():
    """A tree standing below a raised road (a bridge's approach) whose crown is at the lane's height goes; the same tree at the
    road's level, or one far enough off, stays: the lane is judged at the road's height over the tree's base."""
    road = [[(0.0, 0.0, 10.0), (0.0, 100.0, 10.0)]]   # 10 m up
    below = [8.0, 50.0, 5.0, 10.0]                       # 8 m off, 5 m down: its crown's widest is at the deck
    level = [8.0, 60.0, 10.0, 10.0]                      # 8 m off at the road's level: the lane sees its trunk only
    far = [30.0, 40.0, 5.0, 10.0]                        # below, but past any crown's reach
    assert scatter.crown_envelope().max() > 0.5          # the kit's trees are read (a spreading crown reaches over half its height)
    assert scatter.lane_clear([below, level, far], road) == [level, far]
    assert scatter.lane_clear([below], [[(0.0, 0.0, 5.0), (0.0, 100.0, 5.0)]]) == [below]   # the same tree beside a road at its level
