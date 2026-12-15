"""OS OpenMap Local infill: OSM wins, OS fills only where OSM has no building."""
import struct

from shapely import STRtree, make_valid
from shapely.geometry import LineString, Polygon, box

from worldbuild import os_buildings as ob


def _write_shapefile(base, rings, fid="ABC-1"):
    """A one-record Polygon shapefile (.shp, .shx, .dbf) of `rings` (lists of (x, y), closed)."""
    pts = [p for r in rings for p in r]
    starts, k = [], 0
    for r in rings:
        starts.append(k)
        k += len(r)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    bb = (min(xs), min(ys), max(xs), max(ys))
    content = struct.pack("<i4d2i", 5, *bb, len(rings), len(pts)) + struct.pack(f"<{len(rings)}i", *starts) + \
        b"".join(struct.pack("<2d", *p) for p in pts)
    header = lambda words: struct.pack(">7i", 9994, 0, 0, 0, 0, 0, words) + struct.pack("<2i4d4d", 1000, 5, *bb, 0, 0, 0, 0)
    rec = struct.pack(">2i", 1, len(content) // 2) + content
    base.with_suffix(".shp").write_bytes(header((100 + len(rec)) // 2) + rec)
    base.with_suffix(".shx").write_bytes(header((100 + 8) // 2) + struct.pack(">2i", 50, len(content) // 2))
    field = b"ID".ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([38]) + b"\0" * 15
    dbf = struct.pack("<4BIHH", 3, 126, 12, 14, 1, 32 + 32 + 1, 1 + 38).ljust(32, b"\0") + field + b"\r" + b" " + fid.ljust(38).encode()
    base.with_suffix(".dbf").write_bytes(dbf + b"\x1a")


def test_read_takes_clockwise_outers_and_their_holes(tmp_path):
    outer = [(0, 0), (0, 20), (20, 20), (20, 0), (0, 0)]          # clockwise: an outer ring
    hole = [(5, 5), (15, 5), (15, 15), (5, 15), (5, 5)]           # anticlockwise: a courtyard
    _write_shapefile(tmp_path / "TQ_Building", [outer, hole])
    got = ob.read((-1, -1, 30, 30), tmp_path / "TQ_Building.shp")
    assert [k for k, _ in got] == ["os-ABC-1"]
    assert got[0][1].area == 400 - 100
    assert ob.read((100, 100, 200, 200), tmp_path / "TQ_Building.shp") == []
    assert ob.read((-1, -1, 30, 30), tmp_path / "TQ_Building.shp", tiles={"1_0"}) == []


def _trees(osm=(), roads=()):
    return STRtree(list(osm) or [Polygon()]), STRtree(list(roads) or [Polygon()])


def test_no_duplicate_where_osm_has_the_building():
    osm = box(0, 0, 10, 10)
    taken, blocked = _trees([osm])
    assert ob.fill(box(0.5, 0.5, 10.5, 10.5), taken, blocked) == []          # the same building, a metre off: OSM's
    assert ob.fill(box(0, 0, 10, 4), taken, blocked) == []                   # wholly inside OSM's


def test_os_polygon_added_where_osm_has_none():
    taken, blocked = _trees([box(100, 100, 110, 110)])
    got = ob.fill(box(0, 0, 10, 10), taken, blocked)
    assert len(got) == 1 and got[0].equals(box(0, 0, 10, 10))


def test_slight_overlap_is_trimmed_off_osms_wall():
    taken, blocked = _trees([box(9, 0, 30, 10)])                              # OSM's neighbour takes 1 m of a 10 m plot
    got = ob.fill(box(0, 0, 10, 10), taken, blocked)
    assert len(got) == 1 and got[0].bounds[2] <= 9 - ob.GAP_M + 1e-6 and got[0].area > 80
    assert not any(g.intersects(box(9, 0, 30, 10)) for g in got)


def test_never_on_a_road_or_side_street():
    road = LineString([(5, -50), (5, 50)]).buffer(3)
    taken, blocked = _trees(roads=[road])
    assert ob.fill(box(0, 0, 10, 10), taken, blocked) == []                   # both sides of the street are slivers
    got = ob.fill(box(0, 0, 30, 10), taken, blocked)                          # a parade an alley clips: its far side stays
    assert len(got) == 1 and not got[0].intersects(road) and got[0].bounds[0] >= 8 + ob.GAP_M - 1e-6 and got[0].area > 200


def test_a_parade_block_is_cut_into_plots():
    block = box(0, 0, 120, 30)                                                # 120 m of shops and their back ranges, 3 600 m2
    got = ob.plots(block)
    assert len(got) == 5 and all(p.length > 0 and p.area <= ob.BLOCK_M2 for p in got)
    assert abs(sum(p.area for p in got) - (block.area - 4 * ob.PARTY_M * 30)) < 1e-6   # all of it but the four party gaps
    assert max(p.bounds[2] - p.bounds[0] for p in got) <= ob.PLOT_M + 1e-6
    assert ob.plots(box(0, 0, 20, 15)) == [box(0, 0, 20, 15)]                 # a house stays whole


def test_infill_adds_only_what_osm_lacks(monkeypatch):
    os_polys = [("os-A", box(10, 10, 20, 20)),     # OSM maps it but the game doesn't extrude it (a landmark stands in): OSM's
                ("os-B", box(40, 10, 50, 20)),     # nothing in OSM: added
                ("os-C", box(70, 10, 80, 20)),     # nothing in OSM, but the LiDAR sees no structure: no building
                ("os-D", box(100, 10, 110, 20))]   # OSM's extruded building
    monkeypatch.setattr(ob, "read", lambda bbox, shp, tiles=None: os_polys)
    monkeypatch.setattr(ob, "osm_footprints", lambda index: [box(10, 10, 20, 20), box(100, 10, 110, 20)])
    monkeypatch.setattr(ob.buildings, "rise", lambda p, dtm, dsm: (5.0, 1.2 if p.bounds[0] >= 70 and p.bounds[0] < 90 else 9.4))
    osm_b = {"id": "osm-1", "footprint": [[100, 10], [110, 10], [110, 20], [100, 20]]}
    c = {"built": {"0_0": ([osm_b], [])}, "index": [], "water": [], "road_buf": LineString([(0, -50), (200, -50)]).buffer(4), "side": [],
         "net": LineString([(0, 0), (200, 0)]), "dtm": [], "dsm": []}
    assert ob.infill(c, shp="unused") == 1
    added = c["built"]["0_0"][0][1]
    assert added["id"] == "os-B-0" and added["height_m"] == 9.4 and added["base_h"] == 5.0 and added["style"] == "brick"


def test_a_covered_footbridge_is_no_block():
    from worldbuild.geo import bng_to_wgs84
    lat, lon = bng_to_wgs84([537570, 537570], [180345, 180440])
    bridge = {"type": "way", "id": 704503449, "tags": {"highway": "footway", "bridge": "yes", "covered": "yes", "width": "8"},
              "geometry": [{"lat": float(a), "lon": float(o)} for a, o in zip(lat, lon)]}
    dock = {"polygon": [[537500, 180360], [537650, 180360], [537650, 180420], [537500, 180420]]}
    got = ob.decks([(bridge, None)], [dock])
    assert len(got) == 2 and got[1].contains(box(537567, 180380, 537573, 180400))


def test_plots_of_a_block_never_overlap():
    block = Polygon([(0, 0), (130, 3), (128, 40), (60, 22), (2, 35)])     # sharp corners: an opening's mitre regrows past them
    got = ob.plots(block)
    assert all(p.within(block.buffer(1e-6)) for p in got)
    assert all(a.distance(b) >= ob.PARTY_M - 1e-6 for i, a in enumerate(got) for b in got[i + 1:])   # apart, not touching: rounding to the cm cannot make them overlap


def test_a_self_touching_block_still_gives_plots():
    # a bow-tie ring touching itself at (10, 10), as a cut by two road ribbons can leave: invalid until made valid
    bow = Polygon([(0, 0), (10, 10), (20, 0), (20, 20), (10, 10), (0, 20)])
    assert not bow.is_valid
    got = [q for p in ob.plots(bow) for q in ob.parts(p)]
    assert got and all(g.is_valid for g in got)
    assert all(g.within(make_valid(bow).buffer(1e-6)) for g in got)


def test_a_block_whose_opening_self_intersects_still_gives_plots():
    # OS block os-32E71B2C-D7E9-4154-8DD6-D3B00A346ED5 (1.4 build): one plot's mitre opening came back self-intersecting, so both the
    # clip and its 1 mm snap failed with a side location conflict and the block was skipped
    from shapely import from_wkt
    block = from_wkt(
        "POLYGON ((523360.5 178455.2, 523360.4 178461.9, 523373.60000000003 178462.5, 523377.60000000003 178469.6, 523377.3 178484.65, "
        "523372.8 178491.65, 523358.53 178491.32, 523352.60000000003 178498.80000000002, 523345.92 178503, 523344.81 178586.53, "
        "523356.75 178593.04, 523356.75 178596.74, 523358.5 178598.05000000002, 523359.15 178598.35, 523360.15 178598.5, "
        "523360.4 178598.5, 523361.35000000003 178598.30000000002, 523363.88 178597.13, 523372.57 178601.98, 523423.60000000003 178600.14, "
        "523422.96 178596.03, 523422.2 178575.80000000002, 523422.41000000003 178569.77, 523483.36 178474.95, 523491.65 178479.46, "
        "523467.69 178516.59, 523485.15 178527.89, 523496.16000000003 178511.36000000002, 523500.2 178508.75, 523501.23000000004 178507.58000000002, "
        "523501.94 178506.26, 523502.4 178504.75, 523502.77 178501.45, 523507.45 178494.43, 523507.61 178493.96, 523507.69 178493.34, "
        "523507.65 178492.72, 523507.60000000003 178492.48, 523507.48000000004 178492.12, 523507.23000000004 178491.62, 523505.72000000003 178489.17, "
        "523500.3 178485.92, 523511.19 178467.56, 523481.32 178447.42, 523361.10000000003 178444.05000000002, 523360.15 178444.15, "
        "523359.25 178444.45, 523358.4 178444.9, 523357.65 178445.45, 523357.35000000003 178445.75, 523356.75 178446.5, 523356.3 178447.35, "
        "523356 178448.25, 523355.85000000003 178449.15, 523355.85000000003 178450.15, 523356 178451.1, 523356.3 178452, "
        "523357.35000000003 178453.98, 523360.5 178455.2), "
        "(523459.98000000004 178463.47, 523461.31 178464.29, 523383.37 178582.01, 523379.2 178582.15, 523365.25 178574.1, 523365.60000000003 178518.6, "
        "523369.60000000003 178518.6, 523398.15 178474.15, 523398.34 178462.16, 523459.98000000004 178463.47), "
        "(523431.97000000003 178529.74, 523461.72000000003 178484.81, 523466.53 178487.9, 523436.88 178533.13, 523431.97000000003 178529.74), "
        "(523413.24 178569.99, 523408.35000000003 178566.79, 523419.51 178548.94, 523425.10000000003 178552.56, 523413.24 178569.99))")
    got = ob.plots(block)
    assert got and all(g.is_valid for g in got)
    assert sum(g.area for g in got) > 0.9 * block.area
