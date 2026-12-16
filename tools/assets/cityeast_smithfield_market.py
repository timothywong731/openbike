"""Smithfield Market, the Central Markets' East and West Market buildings, West Smithfield (Horace Jones, 1866-68; Historic England
1285241, grade II*; OSM way 145477213).

python tools/assets/build_assets.py cityeast_smithfield_market

The City's meat market: two long red-brick halls with Portland stone dressings, the Grand Avenue between them under its long
elliptical arched roof, a tall stone entrance screen with a great arch at each end of the Avenue, a domed octagonal tower at each of
the four outer corners, and slate ridge-and-furrow roofs with louvred lanterns over the halls.

Built in the building's frame: u along its length (28.37 degrees anticlockwise of the survey's x, so +u runs east-north-east towards
the East Market), v across (+v north-north-west, to Charterhouse Street; -v to West Smithfield), z metres OD, then turned into the
survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_cityeast_survey.json and DSM probes in this frame): the ground 15.7-16.1 m
OD; the outline u -101.8..99.5 by v -42..42; a street range about 4 m deep (6 m at the east end) whose flat top is at 21.7 m OD; the
halls' walls behind it, set back to v +-37.8, to their eaves at about 25.4 m OD; ridge-and-furrow roofs along u, ridges at 27.6-29 m
OD over valleys at about 25.3, on bays about 9 m wide (narrower either side of the middle); the Grand Avenue crossing at u -5.9..3.3
(the notches in the outline at both ends) under an arched roof whose crown is at 31.3 m OD; the south entrance screen's top at 32.3 and
the north one's at 29-30; the four corner towers, about 8 m across, set about 4-6 m in from the corners, their domes' tops at 41 m OD.
The window rhythm, the storey and arch heights, the pilasters, the screens' arches and the domes' profile are guessed from the
published descriptions (octagonal corner pavilions with domes, the Grand Avenue's elliptical arched roof). No lettering, statues,
griffins or dragons.

Lane rule: no road in the network passes through or beside the market; still, below 2.3 m over the street everything stands inside the
outline (the walls 0.15 m in, the frames and pilasters within that).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import GLASS, feat, guard, plinth, rect, run, to_uv, turn, window   # noqa: E402
from _tower import grow, section   # noqa: E402
from city_landmarks import box, clip, lathe, slab_x, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "smithfield-market"
INSCRIPTIONS = {}
FINISH = {"sm-brick": "c4643f", "sm-stone": "e3d5bc", "sm-slate": "897f80", "sm-lead": "b0aeb7", "sm-gran": "a8a397"}
BRICK, STONE, SLATE, LEAD, GRAN = FINISH
TH = math.radians(28.37)
STREET = 15.74
AV0, AV1 = -5.9, 3.3              # the Grand Avenue between the halls
AVC = (AV0 + AV1) / 2
TOP_A, EAVES = 21.6, 25.4         # the street range's flat and the halls' eaves
V_HALL = 37.8
HALLS = [(-98.45, AV0 - .05, -89.0, -7.0), (AV1 + .05, 92.5, 4.5, 85.0)]   # (u0, u1, first and last window) of each hall
TOWERS = [(-94.4, 34.7), (-94.4, -34.7), (90.0, 34.0), (90.0, -34.0)]
# the ridge-and-furrow bays across each hall (v edges) and their ridges
BAYS = [-V_HALL, -27.7, -18.5, -9.5, -4.3, 4.3, 9.5, 18.5, 27.7, V_HALL]
RIDGE = [28.7, 28.7, 28.7, 27.6, 29.0, 27.6, 28.7, 28.7, 28.7]


def clean(ring):
    """Drop repeated and collinear points (ear clipping and the mitred offset want neither)."""
    out = []
    for p in ring:
        if not out or math.dist(out[-1], p) > .01:
            out.append(p)
    if math.dist(out[0], out[-1]) < .01:
        out.pop()
    keep = []
    for i, p in enumerate(out):
        a, b = out[i - 1], out[(i + 1) % len(out)]
        if abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) > 1e-3 * math.dist(a, b):
            keep.append(p)
    return keep


def edges(ring, lo):
    """Each wall edge of a CCW ring at least lo long: (a, b, length, outward normal angle)."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        if L >= lo:
            yield a, b, L, math.atan2(-(b[0] - a[0]), b[1] - a[1])


def bays(m, ring, pitch, margin, lo, opening, pier=None, span=None):
    """Openings along a ring's walls, pitch apart and margin clear of the corners, with a pier between each pair."""
    for a, b, L, ang in edges(ring, lo):
        t0, t1 = margin, L - margin
        if span:
            t0, t1 = span(a, b, L)
        n = int((t1 - t0) // pitch)
        if n < 1:
            continue
        at = lambda t: (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
        for k in range(n):
            opening(m, at(t0 + (t1 - t0) * (k + .5) / n), ang)
        if pier:
            for k in range(n + 1):
                pier(m, at(t0 + (t1 - t0) * k / n), ang)


def arcade_bay(m, o, ang):
    window(m, o, ang, 2.6, 16.9, 20.5, "round", STONE, fw=.2, proud=.1, depth=.12, n=3, sill=False)


def arcade_pier(m, o, ang):
    feat(m, o, ang, rect(-.3, .3, 16.12, 21.3), -.05, .09, STONE)


def upper_bay(m, o, ang):
    window(m, o, ang, 1.3, 22.75, 24.7, "round", STONE, fw=.15, proud=.1, depth=.1, n=2, sill=False)


def street_range(m, outline):
    """The two blocks of the street range either side of the Grand Avenue: brick walls 0.15 m inside the outline with the
    ground storey's arched openings and stone piers, a stone cornice and a blocking course whose top is the range's flat."""
    for side in (lambda p: AV0 - p[0], lambda p: p[0] - AV1):
        raw = clean(clip(outline, side))
        wall = clean(grow(raw, -.15))
        plinth(m, wall, 16.1, TOP_A - .1, BRICK)
        on_avenue = lambda a, b, L: (L, L) if abs(a[0] - b[0]) < 1e-3 and min(abs(a[0] - AV0), abs(a[0] - AV1)) < .5 else (1.6, L - 1.6)
        bays(m, wall, 6.0, 1.6, 6.0, arcade_bay, arcade_pier, span=on_avenue)   # the Avenue's own walls stay plain
        plinth(m, clean(grow(raw, .12)), TOP_A - .35, TOP_A + .05, STONE)          # the cornice
        plinth(m, clean(grow(raw, -.03)), TOP_A, TOP_A + .45, STONE)               # the blocking course
        plinth(m, clean(grow(raw, -.4)), TOP_A + .37, TOP_A + .72, SLATE)           # the range's roof behind it


def halls(m):
    """The halls' upper storey behind the range, its arched windows and stone eaves, and the ridge-and-furrow slate roofs with
    their louvred lanterns."""
    for u0, u1, w0, w1 in HALLS:
        ring = [(u0, -V_HALL), (u1, -V_HALL), (u1, V_HALL), (u0, V_HALL)]
        plinth(m, ring, TOP_A + .5, EAVES, BRICK)
        outer = u1 if u0 > 0 else u0                                              # the hall's end wall (not the Avenue's side)
        span = lambda a, b, L: (((w0 - a[0], w1 - a[0]) if a[0] < b[0] else (a[0] - w1, a[0] - w0)) if abs(a[1] - b[1]) < 1e-6
                                else (8.3, L - 8.3) if abs(a[0] - outer) < 1e-6 else (L, L))
        bays(m, ring, 5.5, 0, 6.0, upper_bay, span=span)
        plinth(m, [(u0 - .12, -V_HALL - .12), (u1 + .12, -V_HALL - .12), (u1 + .12, V_HALL + .12), (u0 - .12, V_HALL + .12)],
               EAVES - .3, EAVES + .06, STONE)
        r0, r1 = (u0 + .3, AVC - 7.6) if u0 < 0 else (AVC + 7.6, u1 - .3)      # the roofs stop under the Avenue's arch
        for k, (v0, v1, ridge) in enumerate(zip(BAYS, BAYS[1:], RIDGE)):
            e = .02 * (k % 2)
            vm = (v0 + v1) / 2
            slab_x(m, [(v0 - .01, EAVES - .1 + e), (v1 + .01, EAVES - .1 + e), (vm, ridge)], r0 + e, r1 - e, SLATE)
            g = (r0 - .25, r0 + .05) if u0 < 0 else (r1 - .05, r1 + .25)         # the brick gable at the hall's outer end
            slab_x(m, [(v0 - .01, EAVES - .18 + e), (v1 + .01, EAVES - .18 + e), (vm, ridge - .08)], g[0] + e, g[1] - e, BRICK)
            if ridge > 28:
                box(m, r0 + 2.5, r1 - 2.5, vm - .55, vm + .55, ridge - .4, ridge + .38, LEAD)
                slab_x(m, [(vm - .8, ridge + .36), (vm + .8, ridge + .36), (vm, ridge + .7)], r0 + 2.3, r1 - 2.3, SLATE)


def avenue(m):
    """The Grand Avenue's elliptical arched roof with its glazed crown, and the stone screens at its ends, each with its great arch
    and a pediment."""
    def ellipse(a, b, z0, t0=0.0, t1=math.pi, n=12):
        return [(AVC + a * math.cos(t0 + (t1 - t0) * i / n), z0 + b * math.sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]
    to = lambda a, z, n: (a, n, z)
    shell = ellipse(7.3, 6.0, EAVES - .1) + ellipse(6.95, 5.65, EAVES - .1)[::-1]
    section(m, shell, -36.95, 36.3, to, SLATE)
    t0, t1 = math.radians(62), math.radians(118)
    glazed = ellipse(7.36, 6.06, EAVES - .1, t0, t1, 4) + ellipse(7.5, 6.2, EAVES - .1, t0, t1, 4)[::-1]
    section(m, glazed, -36.6, 36.1, to, GLASS, sheen=True)
    for v0, v1, top, apex, out in ((-37.4, -36.5, 30.6, 32.3, -1), (35.95, 36.65, 28.9, 30.2, 1)):
        u0, u1 = AV0 - 2.9, AV1 + 2.0
        a, b = AVC - 3.3, AVC + 3.3
        pts = [(u0, 16.12), (a, 16.12), (a, 21.0)]
        pts += [(AVC - 3.3 * math.cos(math.pi * i / 8), 21.0 + 3.3 * math.sin(math.pi * i / 8)) for i in range(1, 8)]
        pts += [(b, 21.0), (b, 16.12), (u1, 16.12), (u1, top), (u0, top)]
        section(m, pts, v0, v1, to, STONE)
        vf = v0 if out < 0 else v1                                                 # the street face
        d = .25 * out
        for x in (a - 1.0, b + 1.0):                                              # the arch's flanking pilasters
            box(m, x - .45, x + .45, min(vf, vf + d), max(vf, vf + d), 16.12, top - .4, STONE)
        box(m, u0 - .1, u1 + .1, min(v0, v1) - .15, max(v0, v1) + .15, top - .6, top + .02, STONE)   # the cornice
        slab_y(m, [(u0 + .2, top - .05), (u1 - .2, top - .05), (AVC, apex)], v0 + .1, v1 - .1, STONE)  # the pediment
        box(m, AVC - .6, AVC + .6, v0 + .25, v1 - .25, apex - .5, apex + .45, STONE)                    # its acroterion


def tower(m, cx, cy):
    """A corner pavilion: a square brick body with stone quoins and an arched window to each street, then the octagonal drum with
    its windows, a stone cornice, the lead dome and its lantern."""
    h = 4.2
    box(m, cx - h, cx + h, cy - h, cy + h, TOP_A + .4, 27.75, BRICK)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (h - .3), cy + sy * (h - .3)
            box(m, x - .4, x + .4, y - .4, y + .4, TOP_A + .52, 27.7, STONE)
    box(m, cx - h - .25, cx + h + .25, cy - h - .25, cy + h + .25, 27.65, 28.05, STONE)
    out_u, out_v = (0 if cx > 0 else math.pi), (math.pi / 2 if cy > 0 else -math.pi / 2)
    for ang in (out_u, out_v):
        window(m, (cx + h * math.cos(ang), cy + h * math.sin(ang)), ang, 1.6, 22.8, 26.4, "round", STONE, fw=.2, n=3)
    r = 3.9
    lathe(m, cx, cy, [(28.0, r), (31.45, r)], BRICK)
    ap = r * math.cos(math.pi / 8)
    for k in range(4):
        ang = k * math.pi / 2
        window(m, (cx + ap * math.cos(ang), cy + ap * math.sin(ang)), ang, 1.1, 28.7, 30.7, "round", STONE, fw=.15, n=2, sill=False)
    lathe(m, cx, cy, [(31.3, r + .35), (31.7, r + .35)], STONE)
    dome = [(31.65 + 5.6 * math.sin(math.radians(t)), (r + .05) * math.cos(math.radians(t))) for t in (0, 22, 42, 60, 75, 86)]
    lathe(m, cx, cy, dome, LEAD)
    lathe(m, cx, cy, [(37.0, .8), (39.3, .8)], STONE)
    lathe(m, cx, cy, [(39.25, 1.0), (39.6, 1.0), (40.3, .45), (40.95, .06)], LEAD)


def build(p):
    m = KitMesh()
    outline = clean(to_uv([tuple(q) for q in p["outline"]], TH))
    plinth(m, outline, p["ground_min"] - .3, 16.15, GRAN)
    street_range(m, outline)
    halls(m)
    avenue(m)
    for cx, cy in TOWERS:
        tower(m, cx, cy)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
