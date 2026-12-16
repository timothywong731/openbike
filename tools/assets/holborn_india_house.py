"""India House, Aldwych (Sir Herbert Baker, 1928-30; OSM way 25904243).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/holborn_india_house.py

The west end of the Aldwych island, beside Bush House: a Portland stone office palace over a dark granite ground storey of fan-lit
arches, seven storeys of windows (the third and fifth rows arched) up to a carved frieze and cornice, a slate mansard with dormers, and
the tall arched entrance on the Aldwych between columns on pedestals. Its back is on Montreal Place; its east end joins Bush House.

Built in the building's axis frame (u along the Aldwych front, v outwards from it; z metres OD), then turned into the survey frame
(lm163_holborn_survey.json, --route canary-wharf). Measured from OSM and the EA 1 m LiDAR (DSM probes in this frame): the plan, the
Aldwych front's 38.7 m and its west end's 31 m are the way's; the Aldwych at 15.2-18.1 m OD, Montreal Place at 14-15; the cornice's
edge about 45-47 and the mansard's top 49-50 m OD. The storey heights, the window rhythm, the entrance's place and the dormers are
estimated from the look-only Wikimedia Commons photographs "India House, Aldwych, London 01.jpg" and "India House in Aldwych (geograph
1643437).jpg". The carved roundels, arms and the frieze's reliefs are left plain. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import feat, plinth, rect, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from _fleet_kit import guard   # noqa: E402
from _holborn_kit import column, mass, run   # noqa: E402
from _stjames_kit import normal, spots   # noqa: E402
from city_landmarks import solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "india-house"
INSCRIPTIONS = {}
FINISH = {"ih-stone": "dcd3c0", "ih-granite": "6e6a68", "ih-trim": "e6dece", "ih-slate": "7c7778", "ih-roof": "8e8a88"}
STONE, GRANITE, TRIM, SLATE, ROOF = FINISH
TH = math.radians(-2.0)
STREET = 17.2                 # the Aldwych at the entrance
ZB, ZK = 21.6, 45.4           # the granite storey's top, the cornice's top
ROWS = [(22.6, 24.8, "square"), (25.9, 28.4, "square"), (29.5, 32.4, "round"), (33.5, 35.7, "square"), (36.8, 39.6, "round"),
        (40.7, 42.7, "square")]


def build(p):
    m = KitMesh()
    fp = to_uv(p["outline"], TH)
    lo = p["ground_min"] - .3
    edges = [e for e in zip(fp, fp[1:] + fp[:1]) if math.dist(*e) > 10]
    front = max(edges, key=lambda e: (e[0][1] + e[1][1]) / 2)               # the Aldwych front, along +v
    # the granite storey, the stone body over it (2 cm back), the frieze, the cornice, the mansard and its ridge
    plinth(m, fp, lo, ZB, GRANITE)
    plinth(m, offset(fp, .02), ZB, ZK - .01, STONE)
    plinth(m, offset(fp, -.22), 43.3, 44.3, TRIM)
    plinth(m, offset(fp, -.6), 44.28, ZK, TRIM)
    foot, top = offset(fp, .2), offset(fp, 3.6)
    assert simple(top)
    solid(m, [[(x, y, ZK - .02) for x, y in foot], [(x, y, 49.6) for x, y in top]], SLATE)
    mass(m, [(49.55, 49.85, [offset(fp, 3.5)])], TRIM, ROOF)
    for p0, p1 in edges:
        if min(p0[0], p1[0]) > 19:
            continue                                                        # the party wall with Bush House
        ang, L = normal(p0, p1), math.dist(p0, p1)
        c, s = math.cos(ang), math.sin(ang)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        door = (p0, p1) == front
        for o in spots(p0, p1, 3.4, 2.2):
            if door and math.dist(o, mid) < 4.2:
                continue                                                    # the entrance bay
            arch = math.dist(o, mid) < 9 and door
            window(m, o, ang, 2.6 if arch else 1.6, 17.9 if arch else 18.4, 21.2, "round" if arch else "square", GRANITE,
                   fw=.2, proud=.018, depth=.16, sill=False)                # the lane rule: 2 cm proud at most
            for z0, z1, kind in ROWS:
                window(m, (o[0] - .02 * c, o[1] - .02 * s), ang, 1.4, z0, z1, kind, TRIM, fw=.13, proud=.08, depth=.1, sill=False)
        for o in spots(p0, p1, 6.8, 3.4):
            dormer(m, (o[0] - .8 * c, o[1] - .8 * s), ang, .02 * (edges.index((p0, p1)) % 2))
        if door:
            # the entrance: the tall arch with its doors, the columns on their pedestals either side, the balcony over it
            window(m, mid, ang, 3.4, 17.25, 23.0, "square", GRANITE, fw=.34, proud=.018, depth=.3, pane="bk-door", sill=False)
            window(m, (mid[0] - .02 * c, mid[1] - .02 * s), ang, 3.4, 23.4, 32.0, "round", TRIM, fw=.3, proud=.14, depth=.2, lights=3,
                   sill=False)
            t = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
            for k in (-2.9, 2.9):
                q = (mid[0] + t[0] * k + .57 * c, mid[1] + t[1] * k + .57 * s)
                feat(m, (mid[0] + t[0] * k, mid[1] + t[1] * k), ang, rect(-.7, .7, ZB - .02, 23.6), -.05, 1.25, TRIM)   # pedestal
                column(m, q[0], q[1], 23.58, 31.6, .5, TRIM, ang=math.atan2(t[1], t[0]))
            feat(m, mid, ang, rect(-3.9, 3.9, 31.55, 32.5), -.05, 1.3, TRIM)                                  # entablature
            feat(m, mid, ang, rect(-1.6, 1.6, 32.45, 32.75), -.04, .9, TRIM)                                  # the balcony
    turn(m, TH)
    guard(m, p, STREET)
    return m


def dormer(m, o, ang, dz=0.0):
    """A stone dormer on the mansard, its front at o facing ang, with its window and a small pediment (dz: raised, so dormers meeting
    at a corner never share a plane)."""
    feat(m, o, ang, rect(-.95, .95, ZK - .05 + dz, 48.0 + dz), -2.2, 0, STONE)
    window(m, o, ang, 1.1, 45.9 + dz, 47.6 + dz, "square", TRIM, fw=.12, proud=.06, depth=.1, sill=False)
    feat(m, o, ang, [(-1.1, 47.95 + dz), (1.1, 47.95 + dz), (0, 48.6 + dz)], -2.2, .08, TRIM)


if __name__ == "__main__":
    run(NAME, build, FINISH)
