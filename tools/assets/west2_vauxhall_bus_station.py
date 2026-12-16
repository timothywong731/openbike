"""The canopy of Vauxhall bus station, Vauxhall Cross (Arup Associates, 2004; not listed; OSM way 991324195, building=roof over
the bus station, amenity=bus_station way 286733046), from open data.

python tools/assets/build_assets.py west2_vauxhall_bus_station

The canopy is not a building of the world chunks (no ride passes within 500 m of Vauxhall Cross, so the chunks keep none of its
buildings), so nothing generic is drawn there and nothing is replaced: like the Cenotaph it is sited by heritage.json alone, with no
NearbySite arm. Its survey (lm164_west2_survey.json "vauxhall-bus-station", bearing 0: x east, y north) was run on the OSM way read
from the Geofabrik Greater London extract (ODbL), the EA LiDAR as for every landmark.

The OSM roof is a ribbon 202 m long and 12 m wide running 20 degrees east of north across the island, its last 31 m split by a 2 m
slot into two arms. From the EA LiDAR DSM on a 1 m grid: the island at 4.3-5.2 m OD; the ribbon's top at 12.5-13 m OD over most of its
length; the two arms rising from 13 m where they part to 23 m OD at their tips over the north end, the long cantilevered "ski jump".
Built here: the stainless-steel ribbon on a line of slender flared columns down its middle, the two upswept arms cantilevered off its
end, their tops carrying photovoltaic panels, and the small glazed station building under the ribbon by the arms. The column pitch
and form, the arms' curve between the DSM's points, the panels and the station building's size are guessed (the building's OSM way
286733047 runs on under the slot; here it stops short of it). No lettering, no operator's roundel or name.

Lane rule: no rideable road passes the island (the nearest, Millbank, is 456 m off); everything below 2.3 m over the island stands inside
the roof's OSM outline (guard()), the columns 6 m in from its edges.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, solid   # noqa: E402
from _west2_kit import glass, guard, run   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "vauxhall-bus-station"
INSCRIPTIONS = {}
FINISH = {"vx-steel": "cfd1d0", "vx-soffit": "a6abad", "vx-column": "b4b8b9", "vx-pv": "5b6873", "vx-frame": "8d9294"}
STEEL, SOFFIT, COLUMN, PV, FRAME = FINISH
FOOT = 4.0                                   # the columns' feet, under the island's lowest ground (4.31 m OD)
TOP, UNDER = 12.65, 12.1                     # the ribbon's top and underside, m OD
SPLIT, TIP_Z = 171.8, 22.9                   # where the arms part (along the ribbon) and their tips' top
ARMS = ((.02, 4.91), (7.06, 11.94))          # the arms' extent across the ribbon, either side of the slot


def frame(p):
    """The ribbon's own frame from its OSM outline: (s along it from the south end, t across it to the east) -> survey x, y."""
    q = [tuple(v) for v in p["outline"]]
    o, end, east = q[7], q[6], q[0]
    L, W = math.dist(o, end), math.dist(o, east)
    ax = ((end[0] - o[0]) / L, (end[1] - o[1]) / L)
    cr = ((east[0] - o[0]) / W, (east[1] - o[1]) / W)
    return (lambda s, t, z: (o[0] + s * ax[0] + t * cr[0], o[1] + s * ax[1] + t * cr[1], z)), L, W


def rise(s, L):
    """The arms' top at s: level to the split, then curving up to the tip."""
    u = max(0.0, (s - SPLIT) / (L - SPLIT))
    return TOP + .02 + (TIP_Z - TOP) * u ** 1.6


def slab(m, P, s0, s1, t0, t1, z0, z1, color):
    solid(m, [[P(s, t0, z0), P(s, t1, z0), P(s, t1, z1), P(s, t0, z1)] for s in (s0, s1)], color)


def build(p):
    m = KitMesh()
    P, L, W = frame(p)
    # the ribbon, its soffit, and the columns down its middle with flared heads
    slab(m, P, 0, SPLIT, 0, W, UNDER, TOP, STEEL)
    slab(m, P, .25, SPLIT - .25, .25, W - .25, UNDER - .15, UNDER + .05, SOFFIT)
    s = 8.0
    while s < 157:
        x, y, _ = P(s, W / 2, 0)
        lathe(m, x, y, [(FOOT, .3), (9.6, .26), (11.2, .7), (UNDER - .1, 1.1)], COLUMN, 8)
        s += 12.0
    # the ski jump: the two arms cantilevered off the end, rising to the tips, photovoltaic panels on their tops
    stations = [SPLIT - .5] + [SPLIT + (L - SPLIT) * k / 12 for k in range(1, 13)]
    for t0, t1 in ARMS:
        rings = []
        for s in stations:
            zt = rise(s, L)
            th = .55 - .25 * max(0.0, (s - SPLIT) / (L - SPLIT))
            rings.append([P(s, t0, zt - th), P(s, t1, zt - th), P(s, t1, zt), P(s, t0, zt)])
        solid(m, rings, STEEL)
        solid(m, [[P(s, t0 + .3, rise(s, L) - .05), P(s, t1 - .3, rise(s, L) - .05), P(s, t1 - .3, rise(s, L) + .06),
                   P(s, t0 + .3, rise(s, L) + .06)] for s in stations[2:-1]], PV)
    # the station building under the ribbon by the arms: glass walls on a steel frame, a flat roof
    ring = [P(159.0, 3.2, 0)[:2], P(171.0, 3.2, 0)[:2], P(171.0, 8.8, 0)[:2], P(159.0, 8.8, 0)[:2]]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    glass(m, ring, FOOT + .05, 7.9)
    slab(m, P, 158.8, 171.2, 3.0, 9.0, 7.85, 8.35, FRAME)
    for s in (159.0, 165.0, 171.0):
        for t in (3.2, 8.8):
            x, y, _ = P(s, t, 0)
            lathe(m, x, y, [(FOOT + .02, .12), (7.88, .12)], FRAME, 6)
    guard(m, p, p["ground"])
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
