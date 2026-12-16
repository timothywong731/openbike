"""The Young Vic, 66 The Cut, Waterloo (Bill Howell, 1970; rebuilt round the kept auditorium by Haworth Tompkins, 2006; not listed
as far as found): a plain block auditorium box wrapped in silvery aluminium mesh over a black base, beside the old butcher's shop (the
entrance) and the glazed foyer and bar.

python tools/assets/build_assets.py southbank2_young_vic

Survey (lm164_southbank2_survey.json, OSM ways 109866484 and 109866481). The OSM-named way 109866484 is only the auditorium box; the
shop, the foyer and the back-of-house range along Cons Street are way 109866481 (tagged retail), which shares the box's west wall and
whose front is the theatre's front on The Cut, so both are surveyed. The plan is built in a frame turned 29 degrees from east (u along
The Cut, v towards Cons Street), the bearing of the box's and the front's long sides. EA LiDAR DSM on a 1.5 m grid in that frame
(heights m OD; the ground 2.4-3.0):
- the auditorium (u 3.7..30.6, v -11.7..11.5, chamfered corners) flat at 13.7, a plant box on it (u 8..16, v -1..3.5) at 15.4, the
  DSM top 15.5;
- the butcher's shop, a three-storey stock-brick house with a mansard (u -5..0.8, v -8.3..3), 14.1-15.1;
- the foyer (u -29.5..-5, v -8.5..0.5) flat at 10.1, in front of it and the shop a single-storey glazed front to the street line
  under a first-floor terrace at 6.0;
- the back range along Cons Street (v 1..13, the brick-clad studio and back of house) at 12.3-13.7, and the dark link between the
  shop and the box at 13-14.
The mesh is panels in three pale tones (the real mesh lies over hand-painted monochrome panels); panel sizes, storey heights, window
counts and colours are stylised (content/landmarks/SOURCES.md). No lettering: the shop's old fascia is a plain weathered panel; the
theatre's name, its signs and the posters are left out.

Lane rule: everything stands on or inside the OSM outline; the street front, the mesh and the base stand on it, nothing projects.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import at, offset, run, stack, turn

NAME = "young-vic"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"yv-mesh": "cdcac4", "yv-mesh-warm": "cdb3a4", "yv-mesh-cool": "bcbec0", "yv-base": "58544f", "yv-core": "6f6b67",
           "yv-roof": "8f8a84", "yv-plant": "a9a49d", "yv-stock": "b39468", "yv-stock-dark": "9e8159", "yv-slate": "7d7577",
           "yv-coping": "cfc6b6", "yv-fascia": "7f938f", "yv-sign": "5a5654", "yv-frame": "5f7a86", "yv-brick": "8c6c55",
           "yv-link": "5c5955", "yv-rail": "5e5b58", "yv-glass": "33414e"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
F = lambda k: ("yv-" + k, False)
GLASS = ("yv-glass", True)
ANGLE = 29.0
XY = turn(ANGLE)
CUT = ((3.73, -9.15), (4.24, 9.30))   # the box's wall shared with the foyer range, (u, v)
TERRACE = 6.4                          # the first-floor terrace over the street front (DSM 6.0)
FOYER = 10.15                          # the foyer's roof (DSM 10.1)
BOX = 13.75                            # the auditorium's roof (DSM 13.7)
MESH = (6.05, 14.05)                   # the mesh skin's foot and top
BACK = 13.45                           # the Cons Street range (DSM 12.3-13.7)
SHOP = (-5.0, .8, -8.3, 3.0)           # the butcher's shop house, u0 u1 v0 v1
PARAPET, MANSARD = 12.3, 14.55         # its parapet and mansard top (DSM 14.1-15.1)


def uv_of(x, y):
    c, s = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
    return (x * c + y * s, -x * s + y * c)


def cut_side(q, shift=0.0):
    """Metres west of the shared wall CUT (moved shift east): >= 0 on the foyer range's side."""
    (a, b), (c, d) = CUT
    n = math.hypot(c - a, d - b)
    return ((c - a) * (q[1] - b) - (d - b) * (q[0] - a)) / n + shift


def clip(ring, side):
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        a, b = side(p), side(q)
        if a >= 0:
            out.append(p)
        if a * b < 0:
            out.append((p[0] + a / (a - b) * (q[0] - p[0]), p[1] + a / (a - b) * (q[1] - p[1])))
    return [p for i, p in enumerate(out) if math.dist(p, out[i - 1]) > .05]


def part(ring, u0=-99, u1=99, v0=-99, v1=99, west=None, inset=0.0):
    """The outline cut to u0..u1, v0..v1 (and to the foyer range's side of CUT moved west east, if given), set inset in."""
    for side in (lambda q: q[0] - u0, lambda q: u1 - q[0], lambda q: q[1] - v0, lambda q: v1 - q[1]):
        ring = clip(ring, side)
    if west is not None:
        ring = clip(ring, lambda q: cut_side(q, west))
    return offset(ring, inset) if inset else ring


def put(m, ring, zs, finishes, bottom=None, top=None):
    """A stack over a (u, v) ring."""
    xy = [XY(u, v) for u, v in ring]
    stack(m, [at(xy, z) for z in zs], finishes, bottom or finishes[0], top or finishes[-1])


def box(m, u0, u1, v0, v1, z0, z1, finish, top=None):
    put(m, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (z0, z1), [finish], finish, top or finish)


def facade(m, u0, u1, v0, v1, z0, z1, cols, rows, finish):
    """A wall u0..u1, v0..v1 (its face at v0) from z0 to z1 with windows at each of cols (a0, a1) in u and rows (b0, b1) in z: full
    width bands between the rows, piers 0.02 behind them between the columns, and a pane 0.18 back from the face in each opening."""
    edges = [z0] + [b for r in rows for b in r] + [z1]
    for b0, b1 in zip(edges[::2], edges[1::2]):
        box(m, u0 - .01, u1 + .01, v0, v1, b0, b1, finish)
    edges = [u0 + .01] + [a for c in cols for a in c] + [u1 - .01]
    for a0, a1 in zip(edges[::2], edges[1::2]):
        box(m, a0, a1, v0 + .02, v1 + .02, z0 + .011, z1 - .013, finish)
    for a0, a1 in cols:
        for b0, b1 in rows:
            box(m, a0 - .03, a1 + .03, v0 + .18, v1 + .03, b0 - .03, b1 + .03, GLASS)


def edge_frame(a, b):
    length = math.dist(a, b)
    d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return length, lambda s, w: (a[0] + d[0] * s - d[1] * w, a[1] + d[1] * s + d[0] * w)


def mesh(m, ring, foot):
    """The auditorium: a dark core, a black base, and the expanded-metal skin as panels on the outline (none on the shared wall)."""
    put(m, offset(ring, .45), (foot + .006, BOX), [F("core")], F("core"), F("roof"))
    put(m, offset(ring, .2), (foot - .02, MESH[0] + .02), [F("base")], F("base"), F("base"))
    tones = (F("mesh"), F("mesh-warm"), F("mesh"), F("mesh-cool"), F("mesh-warm"))
    rows = 4
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        if abs(cut_side(a)) < .1 and abs(cut_side(b)) < .1:
            continue
        length, p = edge_frame(a, b)
        n = max(1, round((length - .12) / 2.3))
        w = (length - .12) / n
        for k in range(n):
            s0, s1 = .06 + k * w + .025, .06 + (k + 1) * w - .025
            for r in range(rows):
                z0 = MESH[0] + r * (MESH[1] - MESH[0]) / rows + (.02 if r else 0)
                z1 = MESH[0] + (r + 1) * (MESH[1] - MESH[0]) / rows - (.02 if r < rows - 1 else 0)
                put(m, [p(s0, .02), p(s1, .02), p(s1, .46), p(s0, .46)], (z0, z1), [tones[(i * 7 + k * 3 + r * 2 + k * r) % 5]])


def shop(m, foot):
    """The butcher's shop: stock brick, two windows a floor over the terrace, a slate mansard with a dormer, party walls and stacks."""
    u0, u1, v0, v1 = SHOP
    box(m, u0, u1, v0 + .25, v1, foot + .045, PARAPET - .02, F("stock"), F("roof"))
    facade(m, u0, u1, v0, v0 + .3, TERRACE - .05, PARAPET, [(c - .62, c + .62) for c in (-3.45, -.75)], ((6.6, 8.9), (9.6, 11.3)),
           F("stock"))
    box(m, u0 - .05, u1 + .05, v0 - .1, v0 + .4, PARAPET - .05, PARAPET + .15, F("coping"))
    quad = lambda a, b: [(u0 + .01, a), (u1 - .01, a), (u1 - .01, b), (u0 + .01, b)]
    stack(m, [at([XY(*q) for q in quad(v0 + .2, v1 - .15)], PARAPET + .1), at([XY(*q) for q in quad(v0 + 1.35, v1 - 1.2)], MANSARD)],
          [F("slate")], F("slate"), F("roof"))
    # the dormer: slate cheeks and a front with one window
    box(m, -3.3, -.9, v0 + .45, v0 + 2.4, PARAPET + .13, 14.25, F("slate"))
    facade(m, -3.3, -.9, v0 + .25, v0 + .5, PARAPET + .11, 14.24, [(-3.0, -1.2)], [(12.75, 13.95)], F("slate"))
    for a, b in ((u0 - .06, u0 + .4), (u1 - .4, u1 + .06)):                      # party walls
        box(m, a, b, v0 - .02, v1 + .03, PARAPET - .12, MANSARD + .2, F("stock-dark"), F("coping"))
    for a, b in ((u0 - .04, u0 + .8), (u1 - .8, u1 + .04)):                      # their chimney stacks
        box(m, a, b, v0 + .5, v0 + 1.6, MANSARD + .1, 15.3, F("stock-dark"), F("coping"))


def street_front(m, ring, foot):
    """The single storey on the street line under the terrace: the foyer's glazing with blue-grey mullions, the shop's doors under a
    dark band and its weathered fascia, a brick pier by the box, and the terrace's railing."""
    front = min(((a, ring[(i + 1) % len(ring)]) for i, a in enumerate(ring)),
                key=lambda e: (e[0][1] + e[1][1]) / 2 if e[1][0] - e[0][0] > 20 and e[0][0] < 0 else 99)
    along = lambda u: (u - front[0][0]) / (front[1][0] - front[0][0]) * length
    length, p = edge_frame(*front)
    foyer = part(ring, u1=-5.55, v1=-8.2)
    put(m, offset(foyer, .3), (foot, TERRACE - .5), [GLASS], F("frame"), GLASS)
    put(m, foyer, (TERRACE - .55, TERRACE), [F("frame")], F("frame"), F("coping"))
    s1 = along(-5.55)
    for k in range(1, int(s1 // 1.8) + 1):                                         # mullions every 1.8 m
        s = min(k * 1.8, s1 - .3)
        put(m, [p(s - .06, .03), p(s + .06, .03), p(s + .06, .33), p(s - .06, .33)], (foot + .01, TERRACE - .52), [F("frame")])
    shopfront = part(ring, u0=-5.65, u1=2.25, v1=-8.2)
    put(m, offset(shopfront, .3), (foot + .015, 5.0), [GLASS], F("sign"), GLASS)
    put(m, offset(shopfront, .05), (4.95, 5.6), [F("sign")])
    put(m, offset(shopfront, .04), (5.55, TERRACE - .05), [F("fascia")], F("fascia"), F("coping"))
    for a, b in ((-5.65, -5.25), (1.85, 2.25)):                                    # the shopfront's pilasters
        put(m, part(ring, u0=a, u1=b, v1=-8.2, inset=.02), (foot + .01, 4.97), [F("frame")])
    for u in (-3.75, -1.7, .35):                                                   # door frames
        put(m, [p(along(u) - .06, .12), p(along(u) + .06, .12), p(along(u) + .06, .32), p(along(u) - .06, .32)], (foot + .01, 4.96),
            [F("frame")])
    put(m, part(ring, u0=2.2, u1=3.65, v1=-7.9), (foot - .01, 7.0), [F("stock")], F("stock"), F("coping"))
    s2 = along(2.0)
    rail = lambda s0, s1, z0, z1: put(m, [p(s0, .12), p(s1, .12), p(s1, .18), p(s0, .18)], (z0, z1), [F("rail")])
    rail(.3, s2, TERRACE + .9, TERRACE + .96)
    rail(.3, s2, TERRACE + .12, TERRACE + .17)
    n = int((s2 - .3) // 1.5)
    for k in range(n + 1):
        s = .3 + k * (s2 - .3) / n
        put(m, [p(s - .025, .11), p(s + .025, .11), p(s + .025, .19), p(s - .025, .19)], (TERRACE - .1, TERRACE + .93), [F("rail")])


def foyer(m, ring, foot):
    """The foyer's glazed upper storey (the bar) behind the terrace, its dark top band, and the pitched glass rooflight by the shop."""
    upper = part(ring, u1=-4.9, v0=-8.6, v1=1.5)
    put(m, offset(upper, .12), (foot + .016, FOYER - .5), [GLASS], GLASS, GLASS)
    put(m, upper, (FOYER - .55, FOYER), [F("sign")], F("sign"), F("roof"))
    for u in [-28.0 + 1.8 * k for k in range(13)]:
        box(m, u - .06, u + .06, -8.66, -8.42, TERRACE - .05, FOYER - .52, F("frame"))
    section = [(-9.7, FOYER - .2), (-5.15, FOYER - .2), (-5.15, FOYER + .1), (-7.43, 11.6), (-9.7, FOYER + .1)]
    from city_landmarks import solid
    solid(m, [[(*XY(u, v), z) for u, z in section] for v in (-8.5, 1.4)], "yv-glass", sheen=True)


def back_range(m, ring, foot):
    """The back-of-house range along Cons Street: brown brick piers and bands round three rows of windows; the top row is the
    clerestory over the foyer's roof."""
    rng = part(ring, v0=1.2, west=.6)
    put(m, offset(rng, .35), (foot + .01, BACK - .15), [GLASS], GLASS, GLASS)
    for z0, z1 in ((foot, 3.7), (5.5, 7.1), (8.9, 10.5), (12.2, BACK)):
        put(m, rng, (z0, z1), [F("brick")], F("brick"), F("roof"))
    for i, a in enumerate(rng):
        b = rng[(i + 1) % len(rng)]
        length, p = edge_frame(a, b)
        usable = length - 2.8
        if usable < 1.5:
            continue
        n = int(usable // 3.4) + 1
        for k in range(n):
            c = 1.4 + (usable - (n - 1) * 3.4) / 2 + k * 3.4
            put(m, [p(c - 1.0, .05), p(c + 1.0, .05), p(c + 1.0, .6), p(c - 1.0, .6)], (foot + .03, BACK - .03), [F("brick")])
    face, inner = offset(rng, .07), offset(rng, 1.0)
    for i, q in enumerate(face):                                                    # corner blocks at the convex corners
        a, b = face[i - 1], face[(i + 1) % len(face)]
        da, db = math.dist(a, q), math.dist(q, b)
        turn_ = ((q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0])) / (da * db)
        if turn_ < .35 or min(da, db) < 2.6:
            continue
        back = (q[0] - (q[0] - a[0]) / da * 1.2, q[1] - (q[1] - a[1]) / da * 1.2)
        on = (q[0] + (b[0] - q[0]) / db * 1.2, q[1] + (b[1] - q[1]) / db * 1.2)
        put(m, [back, q, on, inner[i]], (foot + .025, BACK - .02), [F("brick")])


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    ring = [uv_of(*q) for q in p["outline"]]
    mesh(m, clip(ring, lambda q: -cut_side(q)), foot)
    box(m, 8.0, 16.0, -1.0, 3.5, BOX - .2, 15.4, F("plant"))                                  # the plant box (DSM 15.4)
    put(m, part(ring, u0=.6, v0=-7.95, v1=1.4, west=.6), (foot + .02, 13.9), [F("link")], F("link"), F("roof"))   # the dark link
    shop(m, foot)
    street_front(m, ring, foot)
    foyer(m, ring, foot)
    back_range(m, ring, foot)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
