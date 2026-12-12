"""West London roof runs from EA 1 m DSM minus DTM, for gaps in the OSM building layer.

Short local BNG coordinates (origin 510000,180000). Each run records its street-facing
eaves from west to east, depth (+ north, - south), and number of discrete roof masses.
Split at access gaps, not at party walls. Uses the same heights and chunk ownership as OSM.
"""
import math

from shapely import STRtree
from shapely.geometry import LineString, Polygon

from . import buildings, chunks

# Building character is an art direction hint, not a claim about the occupants.
RUNS = {
    "villa": [
        (8747, 516, 8820, 487, 12, 5), (8835, 481, 8874, 465, 13, 1),
        (8880, 462, 8921, 446, 10, 2),
        (9098, 368, 9137, 347, 10, 3), (9151, 336, 9186, 318, 12, 2),
        (9191, 316, 9243, 290, 12, 3),
        (9389, 222, 9430, 224, -13, 2), (9436, 225, 9487, 226, -13, 3),
        (9495, 226, 9510, 226, -12, 1), (9518, 226, 9551, 226, -12, 2),
        (9565, 222, 9611, 221, -10, 3),
        (9219, 248, 9252, 244, -19, 1),
        # Short returns on the side streets visible across the forecourts.
        (8999, 327, 9019, 230, -9, 6), (9046, 337, 9067, 248, 10, 5),
        (9091, 373, 9106, 400, 10, 2), (9161, 355, 9169, 412, 10, 4),
        (9182, 363, 9196, 421, 11, 3), (9254, 336, 9218, 460, -11, 7),
        (9283, 338, 9274, 453, -11, 6),
    ],
    "parade": [
        (9627, 221, 9645, 222, -10, 1), (10424, 66, 10454, 64, 20, 1),
        (10694, 44, 10729, 53, -11, 1), (10751, 52, 10763, 51, -13, 1),
        (11089, 52, 11146, 55, -11, 1), (11162, 57, 11215, 62, -10, 1),
        (11228, 64, 11316, 72, -11, 1), (11423, 74, 11498, 75, -11, 1),
        (11514, 75, 11555, 75, -11, 1), (11825, 116, 11874, 118, 10, 1),
    ],
    "block": [
        (10512, 68, 10542, 67, 11, 1), (10918, 56, 10938, 58, -23, 1),
        (10946, 61, 10957, 62, -28, 1), (11041, 67, 11069, 70, -16, 1),
        (11089, 83, 11104, 86, 45, 1), (11337, 72, 11409, 73, -11, 4),
        (11678, 73, 11694, 74, -10, 1), (11721, 85, 11737, 86, -10, 1),
        (11756, 87, 11789, 90, -10, 1),
    ],
}


def roofs():
    for kind, runs in RUNS.items():
        for x, y, end_x, end_y, depth, count in runs:
            dx, dy = end_x - x, end_y - y
            length = math.hypot(dx, dy)
            for i in range(count):
                def point(t, offset):
                    return (510000 + x + (dx * t - dy * offset) / length,
                            180000 + y + (dy * t + dx * offset) / length)
                a, b = length * i / count + .45, length * (i + 1) / count - .45
                yield f"ea-{kind}-{x}-{y}-{i}", Polygon([point(a, 0), point(b, 0), point(b, depth), point(a, depth)])


def infill(c):
    """New OSM surveys supersede the inferred roofs. Keep the network and side streets clear."""
    # The Ealing Common ticket hall stands over the tracks. The DTM minimum is
    # in the cutting. Use the road deck and retain the measured roof altitude.
    for blocks, _ in c["built"].values():
        for b in blocks:
            if b["id"] == "osm-686691593" and b["base_h"] < 29.35:
                b["height_m"] = round(max(6.8, b["height_m"] + b["base_h"] - 29.35), 2)
                b["base_h"] = 29.35
    occupied = STRtree([Polygon(b["footprint"]) for bs, arches in c["built"].values() for b in bs + arches])
    roads = STRtree([LineString(pts).buffer(chunks.highway_width(tags) / 2) for tags, pts, _ in c["side"] if len(pts) >= 2])
    for key, poly in roofs():
        cid = f"{int(poly.centroid.x // chunks.SIZE)}_{int(poly.centroid.y // chunks.SIZE)}"
        if cid not in c["built"] or poly.intersects(c["road_buf"]):
            continue
        if any(len(index.query(poly, predicate="intersects")) for index in (occupied, roads)):
            continue
        measured = buildings._measure({}, poly, c["dtm"], c["dsm"])
        if measured and measured[1] >= 4:
            base, height = measured
            if key == "ea-villa-8880-462-0":  # same cutting opposite the station
                base = max(base, 29.2)
            c["built"][cid][0].append({"id": key, "name": "", "footprint": buildings._footprint(poly),
                                      "base_h": round(base, 3), "height_m": round(height, 2), "style": "brick"})
