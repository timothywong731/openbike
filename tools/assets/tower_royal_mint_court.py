"""The Royal Mint, Royal Mint Court, Tower Hill (James Johnson and Robert Smirke, 1807-12; OSM way 386041136). Historic England
list entry 1357516, grade II*.

python tools/assets/build_assets.py tower_royal_mint_court

Survey (lm163_tower_survey.json "royal-mint-court", bearing 300.7: +y faces the palace-limehouse ride on Tower Hill). The OSM
outline is a 66 by 20 m range square to an axis 44.9 degrees from the frame, so the model is built in that axis frame (u along
the range, v out of its west front, towards the Tower) and turned back. The west front is near straight; the court side steps
back between end wings and a centre. EA LiDAR DSM (2 m, m OD; the ground 12-13 at the front, the DTM 10-12 under the range):
- the parapet and the flat roofs at 30-32 all over, 13 around;
- stacks at 33-34 in a row a few metres behind the front, the DSM top 33.9;
- no pediment stands above the roofs: its apex is kept under 33.4.
The list entry gives the composition: three storeys of stone with a rusticated ground floor, a centre of five bays with a Doric
order through the first and second floors under a pediment with the Royal Arms in the tympanum, end pavilions of three bays with
flat pilasters, a Doric entablature and a balustraded parapet, stone stacks and a slate roof. The links' three bays, the window
shapes, the column count (six, one each side of the five bays), the arms' relief and the stacks are stylised; the court side's
windows are plain. No lettering.

Lane rule: the front's columns, pilasters, cornice and balustrade stand inside the outline: the walls are set back behind it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _tower import feat, grow, loft, plinth, rect, run, to_uv, turn, window, door   # noqa: E402
from _borough_kit import column   # noqa: E402
from city_landmarks import box, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-mint-court"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"rm-stone": "d6cbb3", "rm-shade": "c2b59c", "rm-slate": "897f80"}
STONE, SHADE, SLATE = FINISH
TH = math.radians(44.9)
F0 = 12.5                                   # the ground floor (the forecourt at 12-13)
C = -.2                                     # the centre line of the front
FRONT = []                                  # the set-back front's three runs, west to east along u: set by build


def walls(ring):
    """The outline with its west front set back: 1.0 m at the centre, 0.5 m elsewhere."""
    return [(u, v - (1.0 if v > 8.8 else .5)) if v > 7 else (u, v) for u, v in ring]


def at(u):
    """The front's face at u: the point and its outward normal's angle."""
    for (a, b) in FRONT:
        if a[0] - .01 <= u <= b[0] + .01:
            s = (b[1] - a[1]) / (b[0] - a[0])
            return (u, a[1] + s * (u - a[0])), math.atan2(1, -s)
    raise ValueError(u)


def bay(m, u, centre=False):
    """A bay of the front: a round-headed ground-floor window (the door at the centre), a first-floor window under a cornice
    hood, a square second-floor window."""
    o, ang = at(u)
    if centre:
        door(m, o, ang, 2.2, F0, 16.6, "round", SHADE)
    else:
        window(m, o, ang, 1.3, 13.6, 16.4, "round", SHADE, fw=.2, proud=.14, depth=.12, n=2, sill=False)
    window(m, o, ang, 1.4, 19.0, 22.2, "square", SHADE, fw=.18, proud=.12, depth=.1)
    feat(m, o, ang, rect(-1.0, 1.0, 22.5, 22.75), -.05, .26, SHADE)
    window(m, o, ang, 1.4, 24.0, 26.4, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)


def front(m):
    for k in range(5):                                                   # the centre: five bays between six Doric columns
        bay(m, C + (k - 2) * 3.6, centre=k == 2)
    for k in range(6):
        column(m, C + (k - 2.5) * 3.6, 8.15, 17.8, 28.3, .42, STONE, ionic=False, sides=10)
    for s in (-1, 1):
        for d in (12.0, 15.9, 19.8, 24.2, 27.4, 30.6):                   # the links' bays and the pavilions'
            bay(m, C + s * d)
        for d in (22.6, 25.8, 29.0, 32.2):                               # the pavilions' flat pilasters
            o, ang = at(C + s * d)
            feat(m, o, ang, rect(-.4, .4, 17.8, 28.3), -.1, .18, SHADE)
    # the balustrade on the cornice, either side of the pediment, and its rail
    for (a, b) in (FRONT[0], FRONT[2]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ang = math.atan2(b[0] - a[0], -(b[1] - a[1]))
        feat(m, mid, ang, rect(-L / 2 + .05, L / 2 - .05, 30.9, 31.08), -.05, .3, SHADE)
        n = int((L - .6) / .6)
        for k in range(n + 1):
            u = a[0] + .3 + k * (b[0] - a[0] - .6) / n
            if abs(u - C) > 10.5:
                o, ang2 = at(u)
                feat(m, o, ang2, rect(-.09, .09, 29.98, 30.92), -.05, .24, SHADE)
    # the pediment, its raking cornice and the Royal Arms (a shield, two supporters and a crown in relief)
    slab_y(m, [(C - 10.2, 30.0), (C + 10.2, 30.0), (C, 33.1)], 7.5, 8.3, STONE)
    for s in (-1, 1):
        m.beam((C + s * 10.35, 8.38, 29.98), (C, 8.38, 33.22), .14, SHADE, 4)
    box(m, C - .6, C + .6, 8.25, 8.45, 30.4, 31.8, SHADE)
    for s in (-1, 1):
        box(m, C + s * 1.05, C + s * 1.75, 8.25, 8.42, 30.25, 31.4, SHADE)
    box(m, C - .35, C + .35, 8.25, 8.4, 31.8, 32.2, SHADE)


def court(m, ring):
    """Plain windows on the ends and the court side: every wall run but the front, in bays of about 3.9 m."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = (b[0] - a[0], b[1] - a[1])
        L = math.hypot(*d)
        if L < 3.0 or d[0] < -.5 * L and a[1] > 7:                       # short returns, and the front (run towards -u)
            continue
        d = (d[0] / L, d[1] / L)
        ang = math.atan2(-d[0], d[1])
        nb = max(1, round((L - 1.2) / 3.9))
        for j in range(nb):
            k = .6 + (j + .5) * (L - 1.2) / nb
            o = (a[0] + d[0] * k, a[1] + d[1] * k)
            window(m, o, ang, 1.2, 13.6, 16.0, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
            window(m, o, ang, 1.3, 19.0, 21.8, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
            window(m, o, ang, 1.3, 24.0, 26.2, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    out = to_uv(p["outline"], TH)
    w = walls(out)
    FRONT[:] = sorted((b, a) for a, b in zip(w, w[1:] + w[:1]) if a[1] > 7 and b[1] > 7 and abs(b[0] - a[0]) > 1)
    assert len(FRONT) == 3 and all(a[0] < b[0] for a, b in FRONT), FRONT
    plinth(m, out, G - .3, F0, SHADE)                                    # the base and the area in front
    plinth(m, w, F0 - .1, 31.1, STONE)
    plinth(m, grow(w, .08), F0 - .05, F0 + .55, SHADE)                   # the base course
    plinth(m, grow(w, .04), 13.3, 13.42, SHADE)                          # the rusticated ground floor's bands
    plinth(m, grow(w, .04), 16.9, 17.02, SHADE)
    plinth(m, grow(w, .15), 17.4, 17.8, SHADE)                           # the string course under the order
    plinth(m, grow(w, .06), 28.3, 28.9, SHADE)                           # the architrave
    plinth(m, grow(w, .4), 29.55, 30.0, SHADE)                           # the cornice
    plinth(m, grow(w, .06), 31.05, 31.25, SHADE)                         # the coping
    front(m)
    court(m, w)
    r0 = [(-32.3, -4.3), (32.3, -4.3), (32.3, 7.2), (-32.3, 7.2)]          # the slate roof over the main range
    loft(m, [[(x, y, 31.2) for x, y in r0], [(x, y, 32.8) for x, y in grow(r0, -3.0)]], SLATE)
    for u in (-20.0, -9.0, 9.0, 21.0):                                   # the stone stacks
        box(m, u - .45, u + .45, 5.3, 6.7, 31.15, 33.7, STONE)
        box(m, u - .55, u + .55, 5.2, 6.8, 33.65, 33.95, SHADE)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
