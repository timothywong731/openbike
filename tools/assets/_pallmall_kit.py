"""Shared helpers for the 1.6.3 Pall Mall landmarks (tools/assets/pallmall_<name>.py, one standalone builder each): Clarence House,
Lancaster House, Carlton House Terrace, the Institute of Directors (116 Pall Mall) and Wellington Barracks.

Each builder reads its entry of lm163_pallmall_survey.json (_landmark_survey.py, no --route: the survey frame is x east, y north,
metres from the site, so the builders share the St James's kit's axis-frame helpers; the EA LiDAR heights, metres OD), builds a
KitMesh in the building's own axis frame (u along its main front, v across, z metres OD), turns it back into the survey frame and
calls run(). Two materials: London Finish, and Heritage Window for every pane. The window, door, column and plinth helpers are the
borough group's, the wall-run helpers the St James's group's; this kit adds the classical trim the Nash-era stucco and stone fronts
share: courses, cornices, balustrades, giant columns, pilasters and pediments.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _stjames_kit   # noqa: E402
from _stjames_kit import (GLASS, box, column, door, feat, lathe, normal, obox, plinth, prism, rect, spots, to_uv,   # noqa: E402,F401
                          turn, window, windows)

# ponytail: _stjames_kit.run reads its module SURVEY dict, so this group's entries join it rather than copying run().
_stjames_kit.SURVEY.update(json.loads((HERE / "lm163_pallmall_survey.json").read_text(encoding="utf-8")))
run = _stjames_kit.run


def ring(u0, u1, v0, v1):
    """A rectangle's corners, counter-clockwise (so each wall's outward normal is on its right)."""
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def edges(r):
    return list(zip(r, r[1:] + r[:1]))


def wall(p0, p1):
    """(midpoint, outward normal angle, length) of the wall p0 -> p1 of a counter-clockwise ring."""
    return ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), normal(p0, p1), math.dist(p0, p1)


def band(m, p0, p1, z0, z1, n0, n1, color, ext=0.0):
    """A course along the wall p0 -> p1 from z0 to z1, n0 to n1 off its face, running ext past each end."""
    o, ang, L = wall(p0, p1)
    feat(m, o, ang, rect(-L / 2 - ext, L / 2 + ext, z0, z1), n0, n1, color)


def cornice(m, r, top, trim, shade, k=0, deep=.45, skip=()):
    """A frieze band and a deep corona round the ring r, capping its walls at top. Alternate sides step a centimetre in height and
    depth, and k steps whole cornices, so no two faces share a plane where they cross at the corners."""
    for i, (p0, p1) in enumerate(edges(r)):
        if i in skip:
            continue
        j = i % 2
        band(m, p0, p1, top - .8 - .01 * k - .01 * j, top - .45 - .01 * j, -.2, .14 + .01 * j, trim, .12 + .01 * j)
        band(m, p0, p1, top - .47 - .01 * j, top + .03 + .01 * j + .005 * k, -.2, deep + .01 * j, shade, deep + .01 * j - .02)


def balustrade(m, p0, p1, z, color, k=0, pitch=.5, h=1.0, back=.06):
    """Plinth, balusters and rail along the wall p0 -> p1 (counter-clockwise), set back from its face; a die every ninth baluster."""
    o, ang, L = wall(p0, p1)
    feat(m, o, ang, rect(-L / 2, L / 2, z - .02 - .01 * k, z + .2 + .01 * k), -back - .3 - .01 * k, -back, color)
    feat(m, o, ang, rect(-L / 2, L / 2, z + h - .2 + .01 * k, z + h + .01 * k), -back - .31 - .01 * k, -back + .01, color)
    c, s = math.cos(ang), math.sin(ang)
    n = max(1, int(L / pitch))
    for j in range(n):
        a = -L / 2 + (j + .5) * L / n
        if j % 9 == 4:
            feat(m, o, ang, rect(a - .2, a + .2, z + .18 + .01 * k, z + h - .18 + .01 * k), -back - .28, -back + .015, color)
            continue
        x, y = o[0] - (back + .15) * c - a * s, o[1] - (back + .15) * s + a * c
        obox(m, x, y, .07, .07, z + .18 + .01 * k, z + h - .18 + .01 * k, ang, color)


def pediment(m, o, ang, w, z, h, n0, n1, color):
    """A triangular pediment w wide whose base is at z and apex h above it, on the wall through o (outward normal ang)."""
    feat(m, o, ang, [(-w / 2, z), (w / 2, z), (0, z + h)], n0, n1, color)


def at(o, ang, a, n):
    """The point a along and n out from the wall through o whose outward normal is ang."""
    c, s = math.cos(ang), math.sin(ang)
    return o[0] + n * c - a * s, o[1] + n * s + a * c


def order(m, x, y, z0, z1, r, color, kind="corinthian", sides=8):
    """A column: a square plinth, the base, a tapering shaft and a capital (Doric: a flared echinus; Corinthian: a tall bell),
    under a square abacus. Leaner than _borough_kit.column, for colonnades of many columns."""
    q = r * 1.35
    box(m, x - q, x + q, y - q, y + q, z0, z0 + .35, color)
    shaft = [(z0 + .33, r * 1.2), (z0 + .6, r * 1.05), (z1 - .35 - (1.6 * r if kind == "corinthian" else .5 * r), r * .86)]
    cap = [(z1 - .3, r * 1.28)] if kind == "corinthian" else [(z1 - .25, r * 1.2)]
    lathe(m, x, y, shaft + cap, color, sides)
    q = r * 1.4
    box(m, x - q, x + q, y - q, y + q, z1 - .32, z1, color)


def colonnade(m, p0, p1, n, z0, z1, r, off, color, kind="corinthian", margin=None, sides=8):
    """n columns evenly along the wall p0 -> p1 (counter-clockwise), their axes off metres out from its face."""
    o, ang, L = wall(p0, p1)
    mg = r * 1.5 if margin is None else margin
    for i in range(n):
        a = -L / 2 + mg + (L - 2 * mg) * (i / (n - 1) if n > 1 else .5)
        order(m, *at(o, ang, a, off), z0, z1, r, color, kind, sides)


def pilasters(m, p0, p1, n, z0, z1, w, proud, color, margin=None, n0=-.13):
    """n flat pilasters evenly along the wall p0 -> p1, w wide, proud of its face, their feet and heads sunk in what they meet."""
    o, ang, L = wall(p0, p1)
    mg = w if margin is None else margin
    for i in range(n):
        a = -L / 2 + mg + (L - 2 * mg) * (i / (n - 1) if n > 1 else .5)
        feat(m, o, ang, rect(a - w / 2, a + w / 2, z0, z1), n0, proud, color)
