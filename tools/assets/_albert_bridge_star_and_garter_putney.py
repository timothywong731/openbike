"""The Star & Garter, Lower Richmond Road at the Embankment, Putney (1900; not listed): the big Victorian pub-hotel on the river
corner. A black-painted ground storey of piers, big windows and a fascia; above it three storeys of red brick between cream
stucco pilasters and dressings: pedimented first-floor windows with an oculus over each, a cast-iron balcony along both long
fronts, a cornice and parapet; a curved gable at the centre of the Lower Richmond Road front; at the ends, pavilions rising an
attic storey: a low hipped roof and domed corner turrets to the east, a tall pavilion roof with turrets and an iron crest to
the west. A pub: no name lettered, only the generic word HOTEL on the gable's fascia (owner direction 2026-12-14). Built by
albert_bridge_landmarks.py.

Survey frame (albert_bridge_survey.json, OSM way 1011414093): x across (+x upstream, west), +y towards Lower Richmond Road
(centreline y 12.6, 6.4 m OD), -y to the Embankment (4.7 m OD). The OSM outline is four points, 31 m by 9-12 m. Heights
from the DSM over it: the flat main roof at 20.5 m OD, the east pavilion's roof at 23.5-24.7, the west pavilion's ridge running
across the block at 28-29.1 (x 12-16): a building, not trees (the plane trees stand off the Embankment side), so no TOPS.
Storeys, bays and dressings from the photographs (look-only): Commons "Star and Garter, Putney, SW15.jpg", "The Star and Garter
Pub, Putney - geograph.org.uk - 1961090", "Putney, The 'Star and Garter' - geograph.org.uk - 3334357", "Star and Garter, Putney
Embankment - geograph.org.uk - 2106004".
"""
import math

from city_landmarks import clip, solid
from _lettering import inscription
from urban import KitMesh

GLASS = {"star-and-garter-putney"}
FINISH = {"sgp-brick": "a04a35", "sgp-cream": "e8dcc2", "sgp-cream-shade": "d4c6aa", "sgp-black": "2b2a2e",
          "sgp-slate": "897f80"}
INSCRIPTIONS = {"star-and-garter-putney": [("HOTEL", "generic trade word (owner direction 2026-12-14); the gable is lettered "
                                                     "as a hotel in Commons 'Star and Garter, Putney, SW15.jpg'")]}

BRICK, CREAM, SHADE, BLACK, SLATE = "sgp-brick", "sgp-cream", "sgp-cream-shade", "sgp-black", "sgp-slate"
DARK, LEAD, IRON = "window-dark", "lead", "iron"

BASE = 4.55                    # under ground_min 4.73 (the Embankment side)
GROUND_TOP, CORNICE, PARAPET = 10.55, 19.95, 20.75
EAST_X, WEST_X = -10.2, 10.8   # the pavilions: east of EAST_X, west of WEST_X
ATTIC = 23.5                   # the pavilions' cornice
FLOORS = {"first": (11.2, 13.5), "second": (16.1, 17.75), "third": (18.25, 19.5), "attic": (21.3, 22.9)}
OCULUS = 14.78
BALCONY = 15.45

_BACK = [0]


def back(t0):
    """Every box's back sits inside the wall (or the ground storey): step each a little deeper so no two hidden backs are
    coplanar."""
    # 1.5 mm steps keep consecutive backs over QA's 1 mm z-fight distance; a 211-box cycle (at most 0.32 m deep) means two backs
    # share a plane only 211 boxes apart, by then on another bay or face
    _BACK[0] = (_BACK[0] + 1) % 211
    return t0 - .0015 * (_BACK[0] + 1)


def grow(pts, d):
    """A counter-clockwise polygon offset d outward (mitred)."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n = []
        for u, v in ((a, p), (p, b)):
            length = math.dist(u, v)
            n.append(((v[1] - u[1]) / length, (u[0] - v[0]) / length))
        k = d / (1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
        out.append((p[0] + (n[0][0] + n[1][0]) * k, p[1] + (n[0][1] + n[1][1]) * k))
    return out


def prism(m, pts, z0, z1, color, sheen=False):
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


class Face:
    """A wall a->b of the counter-clockwise outline: s along it from a, t out of it, z up (a proper rotation)."""

    def __init__(self, a, b, i):
        self.a, self.L, self.i = a, math.dist(a, b), i
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])

    def at(self, s, t, z):
        return (self.a[0] + self.d[0] * s + self.n[0] * t, self.a[1] + self.d[1] * s + self.n[1] * t, z)

    def s_at_x(self, x):
        return (x - self.a[0]) / self.d[0]

    def box(self, m, s0, s1, t0, t1, z0, z1, color, sheen=False, deep=True):
        # at a corner a box's end would lie in the next wall's plane: start it just clear of the corner and carry its other end
        # on past the corner, inside the next face's matching piece
        if s0 < .001:
            s0 = .012
        if s1 > self.L - .001:
            s1 = self.L + (t1 - .015 if t1 > .03 else -.012)
        t0 = back(t0) if deep else t0
        solid(m, [[self.at(s, t, z) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))] for z in (z0, z1)], color, sheen)

    def slab(self, m, section, t0, t1, color, sheen=False):
        """A section in (s, z) from t0 to t1 out of the wall."""
        t0 = back(t0)
        solid(m, [[self.at(s, t, z) for s, z in section] for t in (t0, t1)], color, sheen)


def window(m, f, s, z0, z1, w, pediment=False):
    """Dark glazing in a cream surround: sill, jambs, a lintel; pediment: a triangular one over it."""
    h = w / 2
    f.box(m, s - h, s + h, -.05, .06, z0, z1, DARK, True)
    f.box(m, s - h - .2, s + h + .2, -.05, .16, z0 - .2, z0 - .03, SHADE)                 # sill
    for a, b in ((s - h - .16, s - h + .01), (s + h - .01, s + h + .16)):
        f.box(m, a, b, -.05, .1, z0 - .05, z1 + .1, CREAM)                                # jambs
    f.box(m, s - h - .22, s + h + .22, -.05, .13, z1 + .04, z1 + .22, SHADE)              # lintel
    if pediment:
        f.slab(m, [(s - h - .32, z1 + .2), (s + h + .32, z1 + .2), (s, z1 + .72)], -.05, .15, CREAM)


def oculus(m, f, s, z, r=.5):
    """A round window in a cream ring over a little cartouche (octagons in the wall's plane)."""
    ring = lambda rr: [(s + rr * math.cos(math.pi / 8 + k * math.tau / 8), z + rr * math.sin(math.pi / 8 + k * math.tau / 8))
                       for k in range(8)]
    f.slab(m, ring(r), -.05, .09, CREAM)
    f.slab(m, ring(r * .68), -.05, .13, DARK, True)
    f.slab(m, [(s - .32, z - r - .12), (s + .32, z - r - .12), (s + .2, z - r + .14), (s - .2, z - r + .14)], -.05, .11, CREAM)


def segments(f):
    """The face cut into (s0, s1, kind) by the pavilions, each cut into bays: [(s0, s1, kind, [bay centres])]."""
    if abs(f.d[0]) < .5:                                       # an end wall: three bays, all pavilion
        kind = "west" if f.a[0] > 0 else "east"
        return [(0, f.L, kind, [f.L * (k + .5) / 3 for k in range(3)])]
    cuts = sorted([(f.s_at_x(EAST_X), "e"), (f.s_at_x(WEST_X), "w")])
    stops = [0, cuts[0][0], cuts[1][0], f.L]
    out = []
    for s0, s1 in zip(stops, stops[1:]):
        mid = f.at((s0 + s1) / 2, 0, 0)[0]
        kind = "east" if mid < EAST_X else "west" if mid > WEST_X else "main"
        n = {"east": 2, "west": 1, "main": 6}[kind]
        out.append((s0, s1, kind, [s0 + (s1 - s0) * (k + .5) / n for k in range(n)]))
    return out


def facade(m, f, river, plain=False):
    eps = .004 * f.i                                           # corner pieces of neighbouring faces never share a plane
    segs = segments(f)
    lines = sorted({round(s0 + (s1 - s0) * k / len(cs), 4) for s0, s1, _, cs in segs for k in range(len(cs) + 1)})
    ends = {round(s, 4) for s0, s1, kind, _ in segs for s in (s0, s1)}
    centres = [c for *_, cs in segs for c in cs]
    pitch = min(b - a for a, b in zip(lines, lines[1:]))

    # ground storey: black piers between big windows, a fascia; brick basement panels on the river side
    for b in lines:
        f.box(m, max(0, b - .35), min(f.L, b + .35), .1, .32, BASE + eps, GROUND_TOP - .4 + eps, BLACK)
    f.box(m, .3, f.L - .3, .1, .3, GROUND_TOP - .5, GROUND_TOP - .04, BLACK)                    # fascia
    for c in [] if plain else centres:
        w = min(2.0, pitch - 1.0)
        f.box(m, c - w / 2, c + w / 2, .1, .2, 7.0, 9.6, DARK, True)
        f.box(m, c - .04, c + .04, .15, .24, 7.02, 9.58, BLACK)                               # mullion
        f.box(m, c - w / 2 + .01, c + w / 2 - .01, .15, .23, 8.9, 8.98, BLACK)                 # transom
        f.box(m, c - w / 2 - .1, c + w / 2 + .1, .1, .27, 6.82, 7.0, BLACK)                    # sill
        if river:
            f.box(m, c - w / 2, c + w / 2, .1, .19, 5.2, 6.55, BRICK)

    # upper storeys: cream pilasters at every bay line (broader quoins at the corners and the pavilions), dressed windows, oculi
    for b in sorted(ends) if plain else lines:
        w = .9 if b in ends else .6
        a0, a1 = max(0, b - w / 2), min(f.L, b + w / 2)
        a0, a1 = (0, w) if a0 == 0 else (f.L - w, f.L) if a1 == f.L else (a0, a1)
        f.box(m, a0, a1, -.05, .14 if w < .9 else .2, 10.8 + eps, CORNICE + .05 + eps, CREAM)
    for s0, s1, kind, cs in [] if plain else segs:
        for c in cs:
            w = 1.5 if kind == "west" and abs(f.d[0]) > .5 else 1.3
            window(m, f, c, *FLOORS["first"], w, pediment=True)
            oculus(m, f, c, OCULUS)
            window(m, f, c, *FLOORS["second"], w)
            window(m, f, c, *FLOORS["third"], w - .15)
            if kind != "main":
                window(m, f, c, *FLOORS["attic"], w - .15)
    f.box(m, .9, f.L - .9, -.05, .18, 15.22, 15.4, SHADE)                                      # sill band


def balcony(m, f):
    """The cast-iron balcony along a long front: a stone shelf on the sill band, bars and a top rail."""
    s0, s1 = .95, f.L - .95
    f.box(m, s0, s1, -.05, .55, BALCONY, BALCONY + .18, SHADE)
    n = int((s1 - s0) / .5)
    for k in range(n + 1):
        s = s0 + .05 + (s1 - s0 - .1) * k / n
        f.box(m, s - .025, s + .025, .45, .5, BALCONY + .16, BALCONY + 1.0, IRON, deep=False)
    f.box(m, s0 + .02, s1 - .02, .43, .52, BALCONY + .96, BALCONY + 1.04, IRON, deep=False)
    f.box(m, s0 + .02, s1 - .02, .44, .51, BALCONY + .45, BALCONY + .49, IRON, deep=False)


def corner_balustrade(m, f, s0, s1):
    """The stone balustrade on the ground storey's cornice over the east corner and its steps: a plinth, dies at the ends,
    square balusters, a rail."""
    lo = GROUND_TOP + .23 + .006 * f.i     # the two faces' runs overlap at the corner: never at one height
    f.box(m, s0, s1, .12, .38, lo, lo + .12, SHADE)
    f.box(m, s0, s1, .1, .4, lo + .82, lo + .94, CREAM)
    for a, b in ((s0 - .02, s0 + .2), (s1 - .2, s1 + .02)):                # the dies stand just past the runs' ends
        f.box(m, a, b, .08, .42, lo + .03, lo + 1.0, CREAM)
    a, b = s0 + .25, s1 - .25
    n = int((b - a) / .3)
    for k in range(n):
        q = a + (b - a) * (k + .5) / n
        f.box(m, q - .06, q + .06, .2, .3, lo + .1, lo + .84, CREAM, deep=False)


def gable(m, f, c):
    """The curved gable over the middle of the Lower Richmond Road front: a segmental top, a moulded edge, ball-topped piers,
    a fascia lettered HOTEL, an oculus."""
    h, z0, zs, apex = 3.2, 20.2, 22.7, 24.5
    r = (h * h + (apex - zs) ** 2) / (2 * (apex - zs))
    zc = apex - r
    t0 = math.atan2(zs - zc, h)
    arc = lambda rr, n=10: [(c + rr * math.cos(t0 + (math.pi - 2 * t0) * k / n), zc + rr * math.sin(t0 + (math.pi - 2 * t0) * k / n))
                            for k in range(n + 1)]
    f.slab(m, [(c - h, z0), (c + h, z0)] + arc(r), -.4, .18, CREAM)
    f.slab(m, arc(r + .16) + arc(r - .1)[::-1], -.38, .3, SHADE)
    for side in (-1, 1):
        s = c + side * (h + .05)
        f.box(m, s - .3, s + .3, -.4, .34, z0 - .03, zs + .45, SHADE)
        x, y, _ = f.at(s, -.03, 0)
        m.lathe(x, y, [(zs + .43, .12), (zs + .55, .26), (zs + .85, .26), (zs + 1.0, .1)], CREAM, sides=8)
    f.box(m, c - 1.7, c + 1.7, -.3, .25, 21.1, 21.9, SHADE)                                 # fascia
    k = KitMesh()
    inscription(k, "HOTEL", 3.0, 0, 21.5, BLACK, cap=.55)                # faces -y: turn -y out of the wall
    deepest = max(v[1] for v in k.verts)                                    # the letters' backs, 5 mm into the fascia
    base = len(m.verts)
    m.verts += [f.at(c + x, .245 + deepest - y, z) for x, y, z in k.verts]
    m.faces += [tuple(base + i for i in face) for face in k.faces]
    m.finishes += k.finishes
    oculus(m, f, c, 23.25, .45)


def turret(m, x, y, z0):
    """A little octagonal cream turret with a lead dome and a finial."""
    m.lathe(x, y, [(z0, .55), (z0 + 1.2, .55)], CREAM, sides=8)
    m.lathe(x, y, [(z0 + 1.18, .68), (z0 + 1.36, .68)], SHADE, sides=8)
    m.lathe(x, y, [(z0 + 1.34, .5), (z0 + 1.6, .47), (z0 + 1.9, .34), (z0 + 2.1, .16), (z0 + 2.2, .04)], LEAD, sides=8)
    m.lathe(x, y, [(z0 + 2.18, .035), (z0 + 2.6, .035)], IRON, sides=4)


def pavilion(m, pts, west):
    """A pavilion's attic storey over the main cornice, its cornice and roof, turrets at its corners."""
    prism(m, pts, CORNICE + .2, ATTIC, BRICK)
    prism(m, grow(pts, .42), ATTIC, ATTIC + .18, SHADE)
    prism(m, grow(pts, .3), ATTIC + .17, ATTIC + .36, CREAM)
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    eave = grow(pts, .2)
    if west:
        # the tall pavilion roof, its ridge across the block at 28.9 m (DSM 28-29.1), an iron crest and finials
        ridge = [(cx + (x - cx) * .06, cy + (y - cy) * .55) for x, y in eave]
        solid(m, [[(x, y, ATTIC + .35) for x, y in eave], [(x, y, 28.9) for x, y in ridge]], SLATE)
        ys = sorted(p[1] for p in ridge)
        y0, y1 = (ys[0] + ys[1]) / 2, (ys[2] + ys[3]) / 2
        m.beam((cx, y0, 28.88), (cx, y1, 28.88), .05, IRON, 4)
        for k in range(1, 8):
            y = y0 + (y1 - y0) * k / 8
            m.beam((cx, y, 28.86), (cx, y, 29.12), .025, IRON, 4)
        for y in (y0, y1):
            m.lathe(cx, y, [(28.86, .06), (29.15, .06), (29.15, .12), (29.3, .1), (29.45, .02)], IRON, sides=6)
    else:
        top = [(cx + (x - cx) * .45, cy + (y - cy) * .55) for x, y in eave]
        solid(m, [[(x, y, ATTIC + .35) for x, y in eave], [(x, y, 24.75) for x, y in top]], SLATE)
    for x, y in grow(pts, -.15):
        turret(m, x, y, ATTIC - .3)


def chimneys(m):
    for x, y in ((-7.0, .3), (-2.6, -.6), (3.6, -.4), (8.0, .4)):
        m.box(x, y, PARAPET - .1, .9, 2.1, 22.55 - PARAPET, BRICK)
        m.box(x, y, 22.5, 1.1, 2.3, .22, CREAM)
        for k in (-.55, 0, .55):
            m.lathe(x, y + k, [(22.7, .12), (23.1, .1)], BRICK, sides=6)


def star_and_garter(p):
    _BACK[0] = 0
    m = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    faces = [Face(out[i], out[(i + 1) % len(out)], i) for i in range(len(out))]

    # the body: brick over a black ground storey, the ground storey's cornice, the main cornice, parapet and lead roof
    prism(m, out, BASE, CORNICE + .27, BRICK)
    prism(m, grow(out, .1), BASE - .03, GROUND_TOP, BLACK)
    prism(m, grow(out, .28), GROUND_TOP - .04, GROUND_TOP + .12, BLACK)
    prism(m, grow(out, .4), GROUND_TOP + .11, GROUND_TOP + .27, BLACK)
    prism(m, grow(out, .5), CORNICE, CORNICE + .3, SHADE)
    prism(m, grow(out, .32), CORNICE + .29, CORNICE + .45, CREAM)
    prism(m, grow(out, .05), CORNICE + .44, PARAPET, CREAM)
    prism(m, grow(out, -.3), PARAPET - .05, PARAPET + .06, LEAD)
    front = next(f for f in faces if f.n[1] > .5)
    main = next((s0, s1) for s0, s1, k, _ in segments(front) if k == "main")
    c = (main[0] + main[1]) / 2
    for f in faces:
        z = PARAPET + .3 + .01 * f.i
        # the parapet: solid, but balustraded either side of the gable on the Lower Richmond Road front
        runs = [(main[0] + .45, c - 3.75), (c + 3.75, main[1] - .45)] if f is front else []
        stops = [0] + [e for r in runs for e in r] + [f.L]
        for a, b in zip(stops[::2], stops[1::2]):
            f.box(m, a, b, -.32, .05, PARAPET - .02, z, CREAM)
        for a, b in runs:
            n = int((b - a) / .32)
            for k in range(n):
                q = a + (b - a) * (k + .5) / n
                f.box(m, q - .07, q + .07, -.2, -.06, PARAPET - .02, z + .005, CREAM, deep=False)
        f.box(m, 0, f.L, -.36, .1, z - .01, z + .08, SHADE)

    for f in faces:
        river = f.n[1] < -.5
        facade(m, f, river, plain=f.n[0] > .5)   # the west end: a plain return wall, as the building runs on past the outline
        if abs(f.d[0]) > .5:
            balcony(m, f)
    gable(m, front, c)
    east = next(f for f in faces if f.n[0] < -.5)
    river = next(f for f in faces if f.n[1] < -.5)
    corner_balustrade(m, east, .05, east.L)          # over the steps, wrapping onto the river front's first bay
    corner_balustrade(m, river, .05, 3.15)

    pavilion(m, clip(out, lambda q: EAST_X - q[0]), west=False)
    pavilion(m, clip(out, lambda q: q[0] - WEST_X), west=True)
    chimneys(m)
    return m


MODELS = {"star-and-garter-putney": star_and_garter}
