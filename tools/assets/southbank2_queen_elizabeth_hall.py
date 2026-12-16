"""The Queen Elizabeth Hall and Purcell Room, South Bank (LCC/GLC Architects' Department: Hubert Bennett with Jack Whittle, F. G. West
and Geoffrey Horsefall, Ove Arup & Partners engineers; opened 1967; Grade II, NHLE 1492622, listed 4 February 2026 with the Hayward Gallery
and the terraced walkways after a 2020-25 Certificate of Immunity lapsed): low, heavy concrete halls over a walkway and an undercroft.

python tools/assets/build_assets.py southbank2_queen_elizabeth_hall

Survey (lm164_southbank2_survey.json, OSM way 25913652). Built in the survey frame (x east, y north): the complex has no single grid
(its plan answers the angle between Waterloo Bridge and the Royal Festival Hall), so every mass is a polygon read from the EA LiDAR DSM
on a 0.5-2 m grid (heights m OD; the ground under it is 3.8-4.6):
- the podium over the whole outline: an undercroft on octagonal columns, the walkway slab and its heavy precast balustrade at 9;
- the foyer, a vee of two arms (along the river and along the south side towards the Hayward) at 14.5, with its deep glazed sweep under
  a board-marked fascia; the west entrance under its steep mono-pitch roof, 16 at the eaves to 19.8 (DSM);
- the main auditorium block (x -13..27, y -9..31) at 23.2, its fascia cantilevered over a splayed soffit;
- the south-east block by Waterloo Bridge at 25.4 with the plant room over it at 28.2 (DSM top 28.5) and a second plant box;
- the two cast concrete tubes that join the foyer's arms to the auditorium (17.3), and the low block on the east side (15.3).
Stylised (content/landmarks/SOURCES.md): the board marking is two-tone bands, the granite-aggregate precast panels one tone, the slot of
open ground between the foyer and the auditorium is decked over at walkway level, the 12 m roof terraces at the corners are left at the
walkway's level and the rooftop plant is boxed. No lettering: the halls' and the centre's names on the fascias are left out.

Lane rule: everything stands on or inside the OSM outline; only the balustrade band, from 8 m OD (4 m over the ground), stands 0.15 m
proud. The only mapped road near it is Waterloo Bridge, 20 m and more east of the outline.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack

NAME = "queen-elizabeth-hall"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"qeh-board": "a8a092", "qeh-board2": "9d9488", "qeh-panel": "958f86", "qeh-joint": "aca598",
           "qeh-soffit": "877f75", "qeh-under": "7f786f", "qeh-rail": "b0a89b", "qeh-roof": "9c958b", "qeh-slate": "8a837c",
           "qeh-glass": "33414e"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
BOARD, BOARD2, PANEL, SOFFIT = ("qeh-board", False), ("qeh-board2", False), ("qeh-panel", False), ("qeh-soffit", False)
JOINT = ("qeh-joint", False)
UNDER, RAIL, ROOF, SLATE, GLASS = ("qeh-under", False), ("qeh-rail", False), ("qeh-roof", False), ("qeh-slate", False), ("qeh-glass", True)

SLAB, DECK = 7.3, 9.25     # the walkway slab's soffit and the deck (balustrade top), m OD
UNDERCROFT = 1.6           # the undercroft wall's setback from the outline
# The foyer's vee (roof 14.6), the auditorium (23.2) and the south-east block (25.4), CCW in the survey frame.
FOYER = [(-41.0, -15.5), (-35.2, -15.0), (-25.7, -21.4), (-23.4, -25.5), (-20.9, -27.5), (-10.0, -34.9), (-3.3, -33.1),
         (-3.7, -30.0), (12.5, -22.6), (12.2, -17.6), (12.3, -14.3), (4.2, -11.8), (-4.0, -11.8), (-19.0, 5.5),
         (-17.5, 21.5), (-20.7, 25.9), (-45.0, -3.7), (-43.0, -7.2)]
AUD = [(0.5, -9.3), (4.5, -8.6), (20.8, 5.2), (26.8, 10.6), (27.3, 13.0), (25.0, 25.5), (21.0, 31.4), (-0.6, 28.0), (-8.2, 23.3),
       (-12.4, 19.5), (-12.6, 14.0), (-10.3, 6.5), (-6.2, 0.2)]
SE = [(3.8, -11.2), (12.0, -13.8), (12.6, -17.2), (17.3, -14.7), (20.8, -21.0), (24.9, -18.7), (26.6, -20.8), (31.4, -19.5), (38.2, -16.0),
      (41.2, -12.5), (40.9, -11.2), (42.6, -10.0), (37.8, -2.7), (39.1, -1.7), (33.0, 9.0), (26.5, 11.0), (20.5, 5.6), (4.2, -8.2)]
# (polygon, bottom, top m OD): the plant rooms, the tubes, the low east block
PLANT = [[(5.0, -10.6), (13.5, -11.0), (16.0, -13.6), (23.5, -7.2), (23.6, 1.0), (20.2, 3.7), (5.4, -8.4)],
         [(24.5, 0.5), (29.6, 0.5), (30.6, 6.4), (26.0, 6.8)]]
TUBES = [([(-7.5, -12.2), (4.5, -12.2), (4.5, -6.0), (0.8, -6.0)], 13.9, 17.4),
         ([(-21.0, 15.0), (-9.5, 15.0), (-9.5, 18.2), (-21.0, 18.2)], 13.95, 17.35)]
EAST = [(25.0, 14.0), (29.8, 16.4), (34.6, 21.8), (29.0, 31.1), (21.0, 28.5)]


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours (the OSM ring's jogs and stubs)."""
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def prism(m, poly, z0, z1, side, cap=None):
    stack(m, [at(poly, z0), at(poly, z1)], [side], cap or side, cap or side)


def octagon(x, y, r):
    return [(x + r * math.cos((k + .5) * math.pi / 4), y + r * math.sin((k + .5) * math.pi / 4)) for k in range(8)]


def along(ring, pitch, end, depth, closed=True):
    """Points every ~pitch along each edge of a CCW ring, none within end of a corner, set depth inside the ring."""
    out = []
    for i in range(len(ring) if closed else len(ring) - 1):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        if length < 2 * end:
            continue
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        n = int((length - 2 * end) // pitch) + 1
        for k in range(n):
            s = length / 2 + (k - (n - 1) / 2) * pitch
            out.append((a[0] + d[0] * s - d[1] * depth, a[1] + d[1] * s + d[0] * depth, d))
    return out


def hall(m, poly, z0, body, splay, top, setback):
    """A concrete hall: precast-panelled walls set back, a splayed soffit out to the board-marked fascia on poly, a parapet."""
    inner, lip = offset(poly, setback), offset(poly, .35)
    stack(m, [at(inner, z0), at(inner, body), at(poly, splay), at(poly, splay + .8), at(poly, top), at(lip, top), at(lip, top - .3)],
          [PANEL, SOFFIT, BOARD2, BOARD, ROOF, BOARD], PANEL, ROOF)
    for x, y, d in along(inner, 2.4, .8, 0):   # the precast panels' joints: shallow ribs 2.4 m apart
        q = lambda s, w: (x + d[0] * s - d[1] * w, y + d[1] * s + d[0] * w)
        prism(m, [q(-.07, -.05), q(.07, -.05), q(.07, .1), q(-.07, .1)], z0 + .021, body - .02, JOINT)


def tower(m, poly, z0, z1):
    """A board-marked box: courses 1.2 m tall in two tones under a coping 0.15 m proud."""
    zs = [z0]
    while zs[-1] + 1.2 < z1 - .7:
        zs.append(zs[-1] + 1.2)
    zs.append(z1 - .6)
    stack(m, [at(poly, z) for z in zs], [BOARD if k % 2 else BOARD2 for k in range(len(zs) - 1)], SOFFIT, ROOF)
    cap = offset(poly, -.15)
    stack(m, [at(cap, z1 - .7), at(cap, z1)], [BOARD], SOFFIT, ROOF)


def entrance(m, outline_edge):
    """The west entrance: glazing under a deep board-marked fascia, then the steep mono-pitch roof rising away from the front."""
    (ax, ay), (bx, by) = outline_edge
    length = math.hypot(bx - ax, by - ay)
    d = ((bx - ax) / length, (by - ay) / length)
    n = (-d[1], d[0])
    p = lambda s, w: (ax + d[0] * s + n[0] * w, ay + d[1] * s + n[1] * w)
    front = [p(.6, .35), p(length - .6, .35), p(length - .6, 5.2), p(.6, 5.2)]
    stack(m, [at(offset(front, .9), DECK - .04), at(offset(front, .9), 12.25)], [GLASS], GLASS, GLASS)
    prism(m, front, 12.2, 15.9, BOARD, SOFFIT)
    roof = offset(front, -.18)
    depth = lambda q: (q[0] - ax) * n[0] + (q[1] - ay) * n[1]
    w0, w1 = depth(roof[0]), depth(roof[2])
    stack(m, [at(roof, 15.85), [(x, y, 16.2 + 3.7 * (depth((x, y)) - w0) / (w1 - w0)) for x, y in roof]], [BOARD], SOFFIT, SLATE)


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    ring = simplify([tuple(q) for q in p["outline"]], .6)
    assert area(ring) > 0
    # The podium: the undercroft wall set back on octagonal columns, the walkway slab, the balustrade with a chamfered top.
    stack(m, [at(offset(ring, UNDERCROFT), foot), at(offset(ring, UNDERCROFT), SLAB + .02)], [UNDER], UNDER, UNDER)
    proud = offset(ring, -.15)
    stack(m, [at(offset(ring, UNDERCROFT - .2), SLAB), at(ring, SLAB), at(ring, 8.0), at(proud, 8.0), at(proud, DECK - .2),
              at(offset(ring, .1), DECK)], [SOFFIT, BOARD2, SOFFIT, RAIL, RAIL], SOFFIT, ROOF)
    for x, y, _ in along(ring, 5.5, 1.4, .8):
        prism(m, octagon(x, y, .38), foot + .011, SLAB + .05, BOARD2)
    # The foyer: the deeply inset glazing between slim mullions, under its fascia.
    glass = offset(FOYER, 1.8)
    stack(m, [at(glass, DECK - .05), at(glass, 12.35)], [GLASS], GLASS, GLASS)
    for x, y, d in along(glass, 3.0, .8, -.01):
        q = lambda s, w: (x + d[0] * s - d[1] * w, y + d[1] * s + d[0] * w)
        prism(m, [q(-.11, -.25), q(.11, -.25), q(.11, .05), q(-.11, .05)], DECK - .03, 12.33, BOARD2)
    stack(m, [at(FOYER, 12.3), at(FOYER, 12.9), at(FOYER, 14.6), at(offset(FOYER, .3), 14.6), at(offset(FOYER, .3), 14.35)],
          [BOARD2, BOARD, ROOF, BOARD], SOFFIT, ROOF)
    entrance(m, ((-35.58, -15.67), (-26.13, -22.06)))
    # The halls: the auditorium block, the south-east block and its plant, the tubes, the low east block.
    hall(m, AUD, DECK - .06, 17.6, 19.4, 23.2, 1.6)
    hall(m, SE, DECK - .07, 21.0, 22.4, 25.4, 1.3)
    tower(m, PLANT[0], 22.7, 28.2)
    tower(m, PLANT[1], 24.95, 27.9)
    for poly, z0, z1 in TUBES:
        prism(m, poly, z0, z1, BOARD, SOFFIT)
    stack(m, [at(EAST, DECK - .08), at(EAST, 14.5), at(EAST, 15.3)], [PANEL, BOARD], PANEL, ROOF)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
