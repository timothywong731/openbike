"""Australia House, Strand and Aldwych (A. Marshall Mackenzie and A. G. R. Mackenzie, 1913-18; Historic England 1357166, grade II;
OSM way 5987602).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/holborn_australia_house.py

The Edwardian Beaux-Arts wedge between the Strand and the Aldwych crescent, in Portland stone: a rusticated ground storey of arched
openings, a giant order of coupled columns through the three storeys above, a deep entablature and cornice, and a tall slate mansard
with copper-capped dormers and green copper cresting. Its east end, where the Strand meets the Aldwych, is the entrance front: the
doorway and a tall arched window between sculpture groups, under an attic carrying the bronze group (all plain masses here).

Built in the building's axis frame (u along the Strand, bearing 65.8 deg; v across it towards the Aldwych, bearing 335.8 deg; z metres
OD), then turned into the survey frame (lm163_holborn_survey.json, --route canary-wharf). Measured from OSM and the EA 1 m LiDAR (DSM
probes in this frame): the Strand front is the way's 58.5 m south face, the Aldwych side its curved north-east faces, the entrance
front the 12.3 m east face; the street 14.7-15.9 m OD; the cornice's edge at 38-41 and the mansard's top at 46-47, about 4 m in from
the front; a raised roof over the middle to 51; the east end's attic to about 43. The storey heights, the column pairs' rhythm, the
dormers and the entrance are estimated from look-only Wikimedia Commons photographs ("Australia House, London.jpg", "View of the
Australian High Commission from the Strand - geograph.org.uk - 5495374.jpg"). The light wells are roofed over. No lettering, crests
or flags.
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
from city_landmarks import box, clip, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "australia-house"
INSCRIPTIONS = {}
FINISH = {"ah-stone": "d9cfba", "ah-shade": "c5b9a1", "ah-trim": "e3d9c4", "ah-slate": "7f7878", "ah-copper": "79a593",
          "ah-bronze": "59504e", "ah-roof": "8e8a88"}
STONE, SHADE, TRIM, SLATE, COPPER, BRONZE, ROOF = FINISH
TH = math.radians(44.18)
STREET = 14.7
ZB, ZC, ZE, ZK = 21.6, 35.4, 37.9, 38.85      # the ground storey's top, the columns' tops, the entablature's, the cornice's


def build(p):
    m = KitMesh()
    fp = to_uv(p["outline"], TH)
    lo = p["ground_min"] - .3
    edges = list(zip(fp, fp[1:] + fp[:1]))
    east = [e for e in edges if min(e[0][0], e[1][0]) > 27]
    plain = [e for e in edges if max(e[0][0], e[1][0]) < -5]                       # the west end and Melbourne Place's side
    fronts = [e for e in edges if math.dist(*e) > 10 and e not in east and e not in plain]                 # the Strand, the Aldwych
    # the body, the ground storey's cornice, the entablature, the cornice, the mansard and its cresting
    plinth(m, fp, lo, ZE + .02, STONE)
    plinth(m, offset(fp, -1.1), ZB - .4, ZB + .1, TRIM)
    plinth(m, offset(fp, -1.0), ZC, ZE - .5, STONE)
    plinth(m, offset(fp, -1.15), ZE - .52, ZE + .04, SHADE)
    plinth(m, offset(fp, -1.55), ZE, ZK, TRIM)
    foot, top = offset(fp, .3), offset(fp, 4.3)
    assert simple(top)
    solid(m, [[(x, y, ZK - .05) for x, y in foot], [(x, y, 46.4) for x, y in top]], SLATE)
    mass(m, [(46.3, 46.75, [offset(fp, 4.2)])], COPPER, ROOF)
    box(m, -17.0, .5, -1.0, 9.0, 46.2, 50.6, SLATE)                                        # the raised roof over the middle
    box(m, -17.3, .8, -1.3, 9.3, 50.55, 50.85, COPPER)
    # the Strand and the Aldwych: coupled columns, three storeys of windows between them, arches below, dormers above
    for p0, p1 in fronts:
        ang, L = normal(p0, p1), math.dist(p0, p1)
        t = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        c, s = math.cos(ang), math.sin(ang)
        pairs = spots(p0, p1, 7.5, 2.6)
        for o in pairs:
            for k in (-.85, .85):
                column(m, o[0] + t[0] * k + .2 * c, o[1] + t[1] * k + .2 * s, ZB + .05, ZC + .02, .62, STONE, ang=math.atan2(t[1], t[0]))
            dormer(m, (o[0] - .6 * c, o[1] - .6 * s), ang)
        mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pairs, pairs[1:])]
        for o in mids:
            for z0, z1 in ((22.4, 25.3), (26.5, 29.6), (30.8, 34.2)):
                window(m, o, ang, 1.7, z0, z1, "square", TRIM, fw=.16, proud=.08, depth=.12, sill=False)
        for o in pairs + mids:
            window(m, o, ang, 2.3, 15.4, 20.4, "round", SHADE, fw=.26, proud=.015, depth=.18, sill=False)
    for p0, p1 in plain:
        ang = normal(p0, p1)
        for o in spots(p0, p1, 3.8, 2.4):
            for z0, z1 in ((16.0, 19.6), (22.4, 25.3), (26.5, 29.6), (30.8, 34.2)):
                window(m, o, ang, 1.5, z0, z1, "square", TRIM, fw=.14, proud=.015, depth=.12, sill=False)
        for o in spots(p0, p1, 7.6, 5.0):
            dormer(m, (o[0] - .6 * math.cos(ang), o[1] - .6 * math.sin(ang)), ang, .03)
    # the entrance front: the doorway and its arched window between the sculpture groups, the attic and the bronze group on it
    (p0, p1), = [e for e in east if math.dist(*e) > 10]
    ang, o = normal(p0, p1), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    window(m, o, ang, 3.2, 14.97, 20.6, "round", TRIM, fw=.32, proud=.015, depth=.3, pane="bk-door", sill=False)   # the doorway
    window(m, o, ang, 3.6, 22.6, 33.6, "round", TRIM, fw=.3, proud=.1, depth=.2, lights=3, sill=False)
    for a in (-3.9, 3.9):
        feat(m, o, ang, rect(a - 1.2, a + 1.2, 17.6, 18.2), -.05, .55, TRIM)                       # the groups' ledges
        feat(m, o, ang, [(a - 1.0, 18.18), (a + 1.0, 18.18), (a + .7, 20.6), (a - .2, 21.6), (a - .8, 20.4)], -.04, .5, SHADE)
        feat(m, o, ang, rect(a - .35, a + .35, 21.6, 35.4), -.05, .35, STONE)                     # the pilasters
    attic = clip(offset(fp, .3), lambda q: q[0] - 24.0)
    plinth(m, attic, ZK - .13, 42.6, STONE)
    plinth(m, clip(offset(fp, .05), lambda q: q[0] - 23.75), 42.55, 43.05, TRIM)
    c, s = math.cos(ang), math.sin(ang)
    gx, gy = o[0] - 4.0 * c, o[1] - 4.0 * s
    box(m, gx - 1.6, gx + 1.6, gy - 1.6, gy + 1.6, 43.0, 44.2, STONE)
    feat(m, (gx, gy), ang, [(-1.4, 44.15), (1.4, 44.15), (1.1, 46.2), (.2, 47.6), (-.6, 46.6), (-1.3, 45.6)], -1.2, 1.2, BRONZE)
    turn(m, TH)
    guard(m, p, STREET)
    return m


def dormer(m, o, ang, dz=0.0):
    """A stone dormer on the mansard, its front at o facing ang, its window, and its copper-capped pediment (dz: raised, so dormers
    meeting at a corner never share a plane)."""
    feat(m, o, ang, rect(-1.0, 1.0, ZK - .1 + dz, 42.4 + dz), -2.4, 0, STONE)
    window(m, o, ang, 1.1, 39.8 + dz, 41.8 + dz, "square", TRIM, fw=.12, proud=.06, depth=.1, sill=False)
    feat(m, o, ang, [(-1.2, 42.35 + dz), (1.2, 42.35 + dz), (0, 43.2 + dz)], -2.4, .08, COPPER)


if __name__ == "__main__":
    run(NAME, build, FINISH)
