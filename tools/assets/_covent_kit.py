"""Shared helpers for the 1.6.3 Covent Garden and Embankment landmarks (tools/assets/covent_<name>.py, one standalone builder each):
Whitehall Court with the National Liberal Club, Shell Mex House, St Paul's Covent Garden, the Royal Opera House, the Covent Garden
Market building and the Theatre Royal, Drury Lane.

Each builder reads its entry of lm163_covent_survey.json (_landmark_survey.py: the OSM outline in the survey frame, +y facing the
nearest ride, metres from the site; the EA LiDAR heights, metres OD), builds a KitMesh in the building's own axis frame (u along its
main front, v across, z metres OD), turns it back into the survey frame, checks the lane-rule guard and calls run(). Two materials:
London Finish, and Heritage Window for every pane. The window, column and plinth helpers are the borough group's (_borough_kit.py),
the ring helpers the tower group's (_tower.py) and the guard the fleet group's (_fleet_kit.py).

The big facades here would cost too many triangles window by window, so a run of windows is one glass strip per bay, 1.2 cm proud
of the wall, crossed by the stone floor bands (ringband) that stand further out: the bands cut the strips into windows.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _borough_kit as kit   # noqa: E402
from _borough_kit import GLASS, PANE, column, door, feat, plinth, rect, to_uv, triangulate, turn, window   # noqa: E402,F401
from _fleet_kit import guard   # noqa: E402,F401
from _tower import ccw, grow, loft, section   # noqa: E402,F401
from city_landmarks import box, lathe, obox, pointed, prism, solid   # noqa: E402,F401

kit.SURVEY = HERE / "lm163_covent_survey.json"
run = kit.run
survey = kit.survey


def normal(p0, p1):
    """The outward normal's angle of a wall running p0 -> p1 along a counter-clockwise ring (the right-hand side)."""
    return math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])


def spots(p0, p1, pitch, margin=1.5):
    """Points evenly spaced along p0 -> p1, about pitch apart, margin clear of each end."""
    d = math.dist(p0, p1) - 2 * margin
    if d <= 0:
        return []
    n = max(1, round(d / pitch) + 1)
    ts = [.5] if n == 1 else [k / (n - 1) for k in range(n)]
    f = lambda t: (margin + t * d) / math.dist(p0, p1)
    return [(p0[0] + f(t) * (p1[0] - p0[0]), p0[1] + f(t) * (p1[1] - p0[1])) for t in ts]


def strips(m, p0, p1, pitch, w, z0, z1, margin=1.5, skip=lambda o: False, pane=GLASS):
    """Glass strips w wide from z0 to z1, about pitch apart along the wall p0 -> p1 (counter-clockwise: they face out), standing
    PANE proud of it; skip(o) leaves a position blank. The floor bands in front of them cut them into windows."""
    ang = normal(p0, p1)
    for o in spots(p0, p1, pitch, margin):
        if not skip(o):
            feat(m, o, ang, rect(-w / 2, w / 2, z0, z1), -.06, PANE, pane, pane == GLASS)


def ring_strips(m, ring, pitch, w, z0, z1, margin=1.5, min_len=4.0, skip=lambda o: False):
    """strips() along every wall of a counter-clockwise ring at least min_len long."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if math.dist(a, b) >= min_len:
            strips(m, a, b, pitch, w, z0, z1, margin, skip)


def ringband(m, ring, d, z0, z1, color):
    """A band (floor band, cornice, plinth course) round a ring: the ring grown by d, as a prism from z0 to z1. Its caps lie inside the
    building, so every band needs its own z0 and z1 (no other horizontal face at those heights over the same plan)."""
    plinth(m, grow(ring, d), z0, z1, color)


def rect_ring(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def hip(m, u0, u1, v0, v1, z0, z1, color, ridge=None):
    """A hipped roof over the rectangle: its ridge runs along the longer side at z1 (a pyramid when square); ridge = the ridge's
    half-length (default: so the hips run at the pitch of the sides)."""
    cu, cv, hu, hv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
    e = .04
    if hu >= hv:
        r = max(e, hu - hv) if ridge is None else ridge
        top = rect_ring(cu - r, cu + r, cv - e, cv + e)
    else:
        r = max(e, hv - hu) if ridge is None else ridge
        top = rect_ring(cu - e, cu + e, cv - r, cv + r)
    loft(m, [[(x, y, z0) for x, y in rect_ring(u0, u1, v0, v1)], [(x, y, z1) for x, y in top]], color)


def mansard(m, ring, z0, z1, inset, color):
    """A mansard over a counter-clockwise ring: its slopes rise from the ring at z0 to the ring grown inward by inset at z1, with a flat
    top."""
    loft(m, [[(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in grow(ring, -inset)]], color)


def dormer(m, o, ang, w, z0, z1, n0, n1, stone, slate, gable=True, pane=GLASS):
    """A dormer on the wall line through o facing ang: cheeks from z0 to z1 run from n0 (in the roof) to n1, a stone gable (or a hipped
    slate cap) over them, and a pane on its face."""
    h = .55 * w if gable else .35 * w
    if gable:
        feat(m, o, ang, [(-w / 2, z0), (w / 2, z0), (w / 2, z1), (0, z1 + h), (-w / 2, z1)], n0, n1, stone)
    else:
        feat(m, o, ang, rect(-w / 2, w / 2, z0, z1), n0, n1, stone)
        feat(m, o, ang, [(-w / 2 - .1, z1 - .02), (w / 2 + .1, z1 - .02), (0, z1 + h)], n0, n1 + .1, slate)
    feat(m, o, ang, rect(-w / 2 + .25, w / 2 - .25, z0 + .3, z1 - .25), n1 - .1, n1 + PANE, pane, pane == GLASS)


def turret(m, x, y, r, z0, z1, tip, stone, roof, sides=8, finial=None, band=None):
    """A round turret: a drum of radius r from z0 to z1, a moulded cap, a conical roof to tip and a finial rod."""
    lathe(m, x, y, [(z0, r), (z1, r)], stone, sides)
    lathe(m, x, y, [(z1 - .05, r * 1.12), (z1 + .45, r * 1.12)], band or stone, sides)
    lathe(m, x, y, [(z1 + .4, r * 1.05), (tip, .03)], roof, sides)
    if finial:
        m.beam((x, y, tip - .3), (x, y, tip + 1.2), .05, finial, 4)


def chimney(m, x, y, a, b, z0, z1, color, cap):
    """A stack 2a by 2b from z0 (in the roof) to z1, with a projecting cap course."""
    box(m, x - a, x + a, y - b, y + b, z0, z1, color)
    box(m, x - a - .12, x + a + .12, y - b - .12, y + b + .12, z1 - .02, z1 + .3, cap)
