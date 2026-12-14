"""Leicester Square station building, the north-east corner of Charing Cross Road and Cranbourn Street (OSM way 139810507; not
listed). One building on the footprint (route walk, look-only): Leslie Green's ox-blood glazed faience station of 1906 for the
Great Northern, Piccadilly and Brompton Railway as its ground storey, and the office block built over it, four storeys of
orange-red brick between white stone pavilions and giant pilasters with Ionic capitals, a modillion cornice, a slate mansard
with dormers, semicircular pedimented gables over the pavilions and a steep slate pyramid over the acute corner.
Station (look-only Commons/Geograph photographs, content/landmarks/SOURCES.md): faience piers and black shopfronts under a cream
band; over them the big semicircular windows of small white-barred panes under archivolts and keyblocks, three on Charing Cross
Road and five on Cranbourn Street; window bays of three lights at the ends, the entrance bays under triangular pediments, a
round oculus on the corner; a deep faience modillion cornice. Offices: Charing Cross Road in five bays (stone pavilions with
gables at the north end and the fourth bay), Cranbourn Street in seven (pavilions with gables in the second bay and at the
east end; as on Charing Cross Road, a brick bay between the stone corner and the first pavilion), two sashes a bay;
the lowest floor's windows in stone surrounds, keystones over the next two; a narrow stone bay of single windows on the corner.
Heights from the EA LiDAR DSM over the outline (sampled at 1 m in the survey frame; the survey's eaves, 42.9 m OD, is its 60th
percentile, i.e. the roofs, not the cornice): the mansard's kerb 43.4 m OD 2-3 m behind the Cranbourn Street front, the flat behind
it 42.4 m, the front's edge pixels 41-42 m (the cornice taken at 41.7 m); the taller rear block of the Charing Cross Road wing 45.1 m
(3 m behind its front back to the party walls), its chimney stack on the north party wall 46.0-46.3 m (the DSM top); a raised
block behind the Cranbourn Street end pavilion 45.0-45.3 m (x -15 to -10.8); the outline's north-east tip (x < -17.6) a steady
31-35 m (built as a party-brick prism to 34 m). The corner's pyramid and the gables do not show in the 1 m DSM; their
heights (44.9 and 45.4 m) are estimated from the photographs. Storeys, bays and mouldings likewise (7 levels: the two-storey station
front, four office storeys, the mansard).
Lettering: none. The station's name, the roundels and the shop signs are signs, not cast or carved lettering, and the
faience panel at the Cranbourn Street end carries a firm's name: none of them is modelled.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import ccw, clip, obox, scaled, solid
from urban import KitMesh

FINISH = {"lsq-faience": "802420", "lsq-faience-dark": "641b18", "lsq-cream": "e4dccb", "lsq-brick": "c76440",
          "lsq-stone": "d9ceb9", "lsq-party": "7a4a3a", "lsq-slate": "897f80", "lsq-frame": "e9e6de", "lsq-glass": "3f4b55",
          "lsq-shop": "2b2624", "lsq-void": "1f1c1d"}
GLASS = {"leicester-square-station"}
INSCRIPTIONS = {}

FAI, FAID, CREAM, BRICK, STONE = "lsq-faience", "lsq-faience-dark", "lsq-cream", "lsq-brick", "lsq-stone"
PARTY, SLATE, FRAME, GLAZE, SHOP, VOID = "lsq-party", "lsq-slate", "lsq-frame", "lsq-glass", "lsq-shop", "lsq-void"

# heights: h over the survey ground, else m OD (EA LiDAR DSM, see above)
LSQ_FAI = 8.95                         # the station's faience cornice top
LSQ_FLOORS = (9.65, 12.6, 15.55, 18.5)  # the four office floors (h)
LSQ_OD = {"cornice": 41.7, "kerb": 43.4, "flat": 42.4, "rear": 45.1, "tower": 45.2, "gable": 44.9, "pyramid": 45.4, "tip": 34.0}
# LSQ_OD["gable"] is a check value only: the gables are built from the cornice and the bay width, and an assert holds them to it
LSQ_TIP_X = -17.62    # the outline's north-east tip past here reads a steady 31-35 m OD in the DSM: a low party-brick prism
LSQ_PIER = .7                          # faience piers / stone pilasters at the bay lines
# Bays from each front's start (Charing Cross Road from its north party wall, Cranbourn Street from the corner):
# upper storeys S pavilion (stone, gable over it) / B brick; ground storey A arch, E entrance under a pediment, W window bay
LSQ_CCR = ("SBBSB", "EAAAW")
LSQ_CRAN = ("BSBBBBS", "WAAAAAE")
LSQ_CCR_W, LSQ_CRAN_W = 25.77 / 5, 34.08 / 7     # the bays' widths (the OSM fronts' lengths over their bays)
# (v, h) sections run along the fronts, each part's back face at its own depth (no two hidden faces share a plane)
LSQ_FAI_CORNICE = [(-.04, 8.0), (.3, 8.0), (.3, 8.35), (.42, 8.35), (.42, 8.52), (.7, 8.62), (.78, 8.8), (.78, LSQ_FAI),
                   (-.04, LSQ_FAI)]
LSQ_BAND = [(-.05, LSQ_FAI - .05), (.26, LSQ_FAI - .05), (.26, LSQ_FAI + .55), (-.05, LSQ_FAI + .55)]


def _lsq_skin(C):
    """The stone face of a pavilion or the corner bay, from the band to the cornice."""
    return [(-.06, LSQ_FAI + .5), (.12, LSQ_FAI + .5), (.12, C - .98), (-.06, C - .98)]


def _lsq_cornice(C):
    """The main cornice: a plain frieze, the bed moulding over the modillions, the corona; its top is the eaves."""
    return [(-.04, C - 1.0), (.3, C - 1.0), (.3, C - .62), (.45, C - .55), (.8, C - .32), (.85, C - .3), (.85, C - .08), (-.04, C - .08)]


class _LsqFront:
    """A street front's frame: u along the wall, v out of it, h over the ground; t0/t1 the miter slopes at its ends."""

    def __init__(self, m, a, b, g, t0=0.0, t1=0.0):
        self.m, self.a, self.g, self.t0, self.t1 = m, a, g, t0, t1
        self.L = math.dist(a, b)
        self.tx, self.ty = (b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L
        self.nx, self.ny = self.ty, -self.tx          # outward: right of a counter-clockwise edge

    def at(self, u, v, h):
        return (self.a[0] + self.tx * u + self.nx * v, self.a[1] + self.ty * u + self.ny * v, self.g + h)

    def box(self, u0, u1, v0, v1, h0, h1, color, sheen=False):
        solid(self.m, [[self.at(u, v, h) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))] for h in (h0, h1)], color, sheen)

    def shape(self, uh, v0, v1, color, sheen=False):
        """A (u, h) polygon run out from v0 to v1."""
        solid(self.m, [[self.at(u, v, h) for u, h in uh] for v in (v0, v1)], color, sheen)

    def run(self, vh, color, u0=0.0, u1=None, pad=0.0):
        """A (v, h) section along the wall from u0 to u1, mitred where it reaches a corner of the street fronts (its start 3 mm
        past the miter, so two runs meeting at a corner share no face); pad runs it on past both ends, so runs stacked one on
        another end in different planes."""
        u1 = self.L if u1 is None else u1
        u0, u1 = u0 - pad, u1 + pad
        s0 = self.t0 if u0 <= 0 else 0.0
        s1 = self.t1 if u1 >= self.L - 1e-6 else 0.0
        if u0 <= 0 and not s0:                  # a party-wall end: a centimetre in, off the party wall's plane
            u0 += .01
        if u1 >= self.L - 1e-6 and not s1:
            u1 -= .01
        solid(self.m, [[self.at(u0 - v * s0 - (.003 if s0 else 0), v, h) for v, h in vh],
                       [self.at(u1 + v * s1, v, h) for v, h in vh]], color)

    def arch(self, c, r, h0, spring, v0, v1, color, sheen=False, n=12):
        self.shape([(c - r, h0), (c + r, h0)] + [(c + r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n))
                                                for i in range(n + 1)], v0, v1, color, sheen)

    def ring(self, c, spring, r0, r1, v0, v1, color, n=10):
        """An archivolt of n voussoirs from radius r0 to r1 (a hair apart, so no two share a face)."""
        for k in range(n):
            a0, a1 = math.pi * k / n + .004, math.pi * (k + 1) / n - .004
            self.shape([(c + r * math.cos(a), spring + r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))],
                       v0, v1, color)


def _lsq_sash(f, c, w, h0, h1, vb, surround=False, key=False):
    """A white sash window on the wall face vb: stone surround or keystone, sill, frame, glass, meeting rail, glazing bar."""
    if surround:
        f.box(c - w / 2 - .2, c + w / 2 + .2, vb - .03, vb + .08, h0 - .22, h1 + .24, STONE)
        vb += .08
    if key:
        f.box(c - .2, c + .2, vb - .02, vb + .15, h1 + .09, h1 + .5, STONE)
    f.box(c - w / 2 - .15, c + w / 2 + .15, vb - .02, vb + .16, h0 - .21, h0 - .06, STONE)
    f.box(c - w / 2 - .07, c + w / 2 + .07, vb - .04, vb + .05, h0 - .07, h1 + .07, FRAME)
    f.box(c - w / 2, c + w / 2, vb - .03, vb + .07, h0, h1, GLAZE, sheen=True)
    hm = h0 + (h1 - h0) * .5
    f.box(c - w / 2 + .01, c + w / 2 - .01, vb, vb + .1, hm - .04, hm + .04, FRAME)
    f.box(c - .025, c + .025, vb + .01, vb + .095, hm + .03, h1 - .02, FRAME)


def _lsq_arch_window(f, c, r):
    """A Leslie Green semicircular window: archivolt and keyblock, white frame, dark glass and white bars of small panes."""
    sill, spring = 4.55, 5.95
    f.arch(c, r + .22, 4.5, spring, .095, .19, FAI)
    f.box(c - .22, c + .22, .115, .34, spring + r + .02, 8.1, FAI)
    f.arch(c, r, sill - .02, spring, .125, .205, FRAME)
    g = r - .09
    f.arch(c, g, sill + .06, spring, .14, .225, GLAZE, sheen=True)
    for k in range(1, 6):
        du = g * (k / 3 - 1)
        f.box(c + du - .03, c + du + .03, .19, .24, sill + .08, spring + math.sqrt(g * g - du * du) - .05, FRAME)
    for hh in ((sill + spring) / 2, spring, spring + .55 * g):
        w = g if hh <= spring else math.sqrt(g * g - (hh - spring) ** 2)
        f.box(c - w + .04, c + w - .04, .2, .245, hh - .03, hh + .03, FRAME)


def _lsq_station(f, foot, bays, kinds):
    """The faience ground storey: piers, shopfronts or the entrance, the cream band, the arch or window bays over them."""
    for (a, b), kind in zip(bays, kinds):
        f.box(a + .06, b - .06, .04, .16, foot + .02, 4.0, VOID if kind == "E" else SHOP)
        if kind != "E":
            f.box(a + .5, b - .5, .05, .19, .45, 3.3, GLAZE, sheen=True)
        f.box(a + .3, b - .3, .085, .2, 4.02, 4.46, CREAM)
        c = (a + b) / 2
        if kind == "A":
            _lsq_arch_window(f, c, (b - a - LSQ_PIER - .5) / 2)
            continue
        for j in (-1, 0, 1):                                     # three lights
            cc = c + j * (b - a - 1.2) / 3
            hw = (b - a - 1.6) / 6 - .05
            f.box(cc - hw - .07, cc + hw + .07, .055, .15, 4.68, 7.07, FRAME)
            f.box(cc - hw, cc + hw, .07, .17, 4.75, 7.0, GLAZE, sheen=True)
            f.box(cc - hw + .01, cc + hw - .01, .08, .19, 5.86, 5.92, FRAME)
        f.box(a + .35, b - .35, .092, .32, 4.5, 4.66, FAI)        # the sill
        hw = (b - a) / 2 - .3
        f.box(c - hw, c + hw, .098, .42, 7.15, 7.38, FAI)          # the hood
        if kind == "E":                                          # the entrance's pediment
            f.shape([(c - hw, 7.36), (c + hw, 7.36), (c, 7.98)], .105, .4, FAI)
    edges = sorted({u for ab in bays for u in ab})
    for u in edges:                                              # piers: base, shaft, capital
        u0, u1 = max(u - LSQ_PIER / 2, .03), min(u + LSQ_PIER / 2, f.L - .03)
        f.box(u0, u1, .07, .36, foot + .03, 4.02, FAI)
        f.box(u0 - .04, u1 + .04, .06, .43, 3.95, 4.5, FAI)
    # the frieze and the deep modillion cornice, mitred round the corner
    f.run(LSQ_FAI_CORNICE, FAI, pad=.004)
    n = int(f.L / .6)
    for k in range(n):
        u = (k + .5) * f.L / n
        f.box(u - .08, u + .08, .28, .68, 8.36, 8.56, FAID)


def _lsq_offices(f, bays, kinds, corner_start):
    """The office storeys over the station: stone pavilions and pilasters, brick bays, two sashes a bay."""
    for (a, b), kind in zip(bays, kinds):
        if kind == "S":
            f.run(_lsq_skin(f.cornice), STONE,
                  a + .2 if a > 0 else 0.0, b - .2 if b < f.L - 1e-6 else f.L)
        vb = .12 if kind == "S" else 0.0
        for j in (.27, .73):
            c = a + (b - a) * j
            for s, fl in enumerate(LSQ_FLOORS):
                top = 1.85 if s == 3 else 2.35
                _lsq_sash(f, c, 1.15, fl + .55, fl + top, vb, surround=s == 0 or (kind == "S" and s == 1),
                          key=kind == "B" and s in (1, 2))
    lines = sorted({u for ab in bays for u in ab})
    for u in lines:                                              # giant pilasters with Ionic capitals at the bay lines
        if (u <= 0 and corner_start) or (u >= f.L and not corner_start):
            continue
        u0, u1 = max(u - LSQ_PIER / 2, .03), min(u + LSQ_PIER / 2, f.L - .03)
        f.box(u0, u1, -.07, .22, LSQ_FAI + .45, f.cornice - 1.4, STONE)
        f.box(u0 - .13, u1 + .13, -.08, .33, f.cornice - 1.45, f.cornice - .97, STONE)
    # the stone band over the station, the modillion cornice
    f.run(LSQ_BAND, STONE, pad=.008)
    C = f.cornice
    f.run(_lsq_cornice(C), STONE, pad=.004)
    n = int(f.L / .9)
    for k in range(n):
        u = (k + .5) * f.L / n
        f.box(u - .09, u + .09, .27, .74, C - .68, C - .47, STONE)


def _lsq_gable(f, c, r):
    """A semicircular pedimented gable over a pavilion: the stone plate, its archivolt, imposts, keystone, the window in the
    tympanum between scrolls under a cartouche."""
    C, s0 = f.cornice, f.cornice + .75
    f.arch(c, r, C - .25, s0, -.6, .14, STONE)
    f.ring(c, s0, r - .08, r + .28, .08, .36, STONE)
    for side in (-1, 1):
        f.box(c + side * r - .3, c + side * r + .3, .07, .4, C - .1, s0 + .01, STONE)
    f.box(c - .22, c + .22, .075, .45, s0 + r - .15, s0 + r + .4, STONE)
    f.box(c - .5, c + .5, .1, .2, s0 + .25, s0 + 1.25, FRAME)
    f.box(c - .42, c + .42, .11, .22, s0 + .33, s0 + 1.17, GLAZE, sheen=True)
    for side in (-1, 1):
        f.box(c + side * .75 - .18, c + side * .75 + .18, .095, .3, s0 + .2, s0 + 1.15, STONE)
    f.box(c - .35, c + .35, .1, .32, s0 + 1.3, s0 + 1.72, STONE)


def _lsq_mansard(f, u0, u1, kerb, k=0):
    """The mansard's slate slope along a front, from the cornice up to its kerb, and the kerb's flat back to the roof behind."""
    C = f.cornice
    d = .02 * k                                 # the two fronts' slopes cross in the corner: their faces a little apart
    f.run([(-.3, C - .12 - d), (-2.8 - d, C - .12 - d), (-2.8 - d, kerb - d), (-1.5, kerb - d)], SLATE, u0, u1)


def _lsq_dormer(f, c):
    C = f.cornice
    f.box(c - .75, c + .75, -1.9, -.55, C + .05, C + 1.45, SLATE)
    f.box(c - .52, c + .52, -.6, -.5, C + .25, C + 1.25, FRAME)
    f.box(c - .44, c + .44, -.59, -.48, C + .32, C + 1.18, GLAZE, sheen=True)


def _lsq_turn(d0, d1):
    """tan of half the turn from direction d0 to d1 (the miter slope at a convex corner)."""
    return math.tan(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1]) / 2)


def leicester_square_station(p):
    assert p["ways"] == [139810507], p["ways"]
    m = KitMesh()
    g = p["ground"]
    foot = p["ground_min"] - .3 - g
    C = LSQ_OD["cornice"] - g
    assert abs(C + .75 + max(LSQ_CCR_W, LSQ_CRAN_W) / 2 - .4 + .28 - (LSQ_OD["gable"] - g)) < .3   # the gables' tops (photos)
    P = ccw([tuple(v) for v in p["outline"]])
    n = len(P)
    edges = [(P[i], P[(i + 1) % n]) for i in range(n)]
    out = [((b[1] - a[1]) / math.dist(a, b), (a[0] - b[0]) / math.dist(a, b)) for a, b in edges]
    cran = max((i for i in range(n) if out[i][1] > .9), key=lambda i: math.dist(*edges[i]))       # Cranbourn Street: +y
    ccr = max((i for i in range(n) if out[i][0] > .7), key=lambda i: math.dist(*edges[i]))   # Charing Cross Road: west, +x
    chain = list(range(ccr, cran + 1))                       # the street fronts: CCR, the corner's two faces, Cranbourn
    assert len(chain) == 4 and 25 < math.dist(*edges[ccr]) < 27 and 33 < math.dist(*edges[cran]) < 35, (ccr, cran, P)
    dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in edges]
    fronts = {}
    for k, i in enumerate(chain):
        t0 = _lsq_turn(dirs[i - 1], dirs[i]) if k > 0 else 0.0
        t1 = _lsq_turn(dirs[i], dirs[i + 1]) if k < len(chain) - 1 else 0.0
        f = _LsqFront(m, *edges[i], g, t0, t1)
        f.cornice = C
        fronts[i] = f

    # the body: street fronts in brick, party walls in dark brick, up to under the cornice; west of the low north-east tip
    def street(a, b):                                       # an edge of a clipped outline lying on a street front
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        return any(abs((mx - edges[i][0][0]) * out[i][0] + (my - edges[i][0][1]) * out[i][1]) < .01 and math.dist(a, b) > .05
                   and abs((b[0] - a[0]) * out[i][0] + (b[1] - a[1]) * out[i][1]) < .01 * math.dist(a, b) for i in chain)
    body = clip(P, lambda q: q[0] - LSQ_TIP_X)
    m.profile([[(x, y, g + foot) for x, y in body], [(x, y, g + C - .1) for x, y in body]],
              [SLATE] + [BRICK if street(body[i], body[(i + 1) % len(body)]) else PARTY for i in range(len(body))] + [SLATE])
    tip_block = scaled(clip(P, lambda q: LSQ_TIP_X + .02 - q[0]), .995)   # 2 cm into the body; scaled: no face shared with it
    m.profile([[(x, y, g + foot - .01) for x, y in tip_block], [(x, y, LSQ_OD["tip"]) for x, y in tip_block]],
              [SLATE] + [PARTY] * len(tip_block) + [SLATE])

    # the faience station, round all four fronts
    for i in chain:
        f = fronts[i]
        f.run([(-.05, foot + .01), (.1, foot + .01), (.1, 8.05), (-.05, 8.05)], FAI)
    layouts = {ccr: LSQ_CCR, cran: LSQ_CRAN}
    for i, (upper, ground) in layouts.items():
        f = fronts[i]
        w = f.L / len(upper)
        bays = [(k * w, (k + 1) * w) for k in range(len(upper))]
        _lsq_station(f, foot, bays, ground)
        _lsq_offices(f, bays, upper, corner_start=i == cran)
        for (a, b), kind in zip(bays, upper):
            c = (a + b) / 2
            if kind == "S":
                _lsq_gable(f, c, w / 2 - .4)
            elif (i == ccr and c < f.L - 4.5) or (i == cran and c > 4.5):     # none in the corner's pyramid
                _lsq_dormer(f, c)
    # the corner: faience with the oculus, a stone bay of single windows over it
    for i in chain[1:3]:
        f = fronts[i]
        f.box(.08, f.L - .08, .04, .16, foot + .02, 4.0, SHOP)
        f.run(LSQ_BAND, STONE, pad=.008)
        f.run(_lsq_skin(C), STONE)
        f.run(LSQ_FAI_CORNICE, FAI, pad=.004)
        f.run(_lsq_cornice(C), STONE, pad=.004)
    f = fronts[max(chain[1:3], key=lambda i: fronts[i].L)]
    disc = lambda r, k: [(f.L / 2 + r * math.cos(t * math.tau / k), 6.2 + r * math.sin(t * math.tau / k)) for t in range(k)]
    f.shape(disc(.5, 12), .08, .22, FAI)
    f.shape(disc(.4, 12), .09, .24, FRAME)
    f.shape(disc(.32, 10), .11, .26, GLAZE, sheen=True)
    for fl in LSQ_FLOORS:
        _lsq_sash(f, f.L / 2, .6, fl + .55, fl + 2.1, .12)

    # the mansard: slopes along the two long fronts, the flat behind, the corner's attic under its slate pyramid
    nc, nk = out[ccr], out[cran]
    inset = lambda i, d: (lambda q: -((q[0] - edges[i][0][0]) * out[i][0] + (q[1] - edges[i][0][1]) * out[i][1]) - d)
    flat = scaled(clip(clip(body, inset(ccr, 2.5)), inset(cran, 2.5)), .995)
    m.profile([[(x, y, g + C - .4) for x, y in flat], [(x, y, LSQ_OD["flat"]) for x, y in flat]], SLATE)
    kerb = LSQ_OD["kerb"] - g
    _lsq_mansard(fronts[ccr], .05, fronts[ccr].L - 2.4, kerb)
    _lsq_mansard(fronts[cran], 2.4, fronts[cran].L - .05, kerb, k=1)
    # the Charing Cross Road wing's taller rear block (3 m behind its front, north of the Cranbourn Street range) and the raised
    # block behind the Cranbourn Street end pavilion, both in the dark party-wall brick under flat roofs
    rear = scaled(clip(clip(clip(P, inset(ccr, 3.0)), inset(cran, 8.5)), inset(ccr - 2, 0.0)), .996)   # to the light well's wall
    m.profile([[(x, y, g + C - .45) for x, y in rear], [(x, y, LSQ_OD["rear"]) for x, y in rear]],
              [SLATE] + [PARTY] * len(rear) + [SLATE])
    tower = scaled(clip(clip(clip(P, lambda q: -10.8 - q[0]), lambda q: q[0] + 15.0), lambda q: 2.8 - q[1]), .99)
    m.profile([[(x, y, g + C - .47) for x, y in tower], [(x, y, LSQ_OD["tower"]) for x, y in tower]],
              [SLATE] + [PARTY] * len(tower) + [SLATE])
    # the corner's tip (where the two fronts' lines meet) and the bisector pointing into the block
    (a1, b1), (a2, b2) = edges[ccr], edges[cran]
    d1, d2 = dirs[ccr], dirs[cran]
    den = d1[0] * d2[1] - d1[1] * d2[0]
    t = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / den
    tip = (a1[0] + d1[0] * t, a1[1] + d1[1] * t)
    bx, by = -(nc[0] + nk[0]), -(nc[1] + nk[1])
    bl = math.hypot(bx, by)
    corner = lambda d: clip(P, lambda q: d - ((q[0] - tip[0]) * bx + (q[1] - tip[1]) * by) / bl)
    attic = scaled(corner(4.6), .985)                       # covers where the two slopes meet
    m.profile([[(x, y, g + C - .42) for x, y in attic], [(x, y, g + C + .75) for x, y in attic]],
              [SLATE] + [STONE] * len(attic) + [SLATE])
    turret = corner(3.4)
    solid(m, [[(x, y, g + C + .7) for x, y in scaled(turret, 1.02)], [(x, y, LSQ_OD["pyramid"]) for x, y in scaled(turret, .03)]],
          SLATE)

    # the brick stack on the north party wall behind the Charing Cross Road gable, with its pots
    a, b = edges[ccr - 1]
    cx, cy = a[0] + (b[0] - a[0]) * .72, a[1] + (b[1] - a[1]) * .72
    ix, iy = -out[ccr - 1][0], -out[ccr - 1][1]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    cx, cy = cx + ix * 1.6, cy + iy * 1.6
    obox(m, cx, cy, 1.5, .5, LSQ_OD["rear"] - .3, p["top"] - .35, ang, PARTY)
    obox(m, cx, cy, 1.6, .6, p["top"] - .5, p["top"] - .32, ang, STONE)
    for k in (-1, 0, 1):
        obox(m, cx + math.cos(ang) * k * .9, cy + math.sin(ang) * k * .9, .12, .12, p["top"] - .34, p["top"] - .04, ang, FAID)
    return m


MODELS = {"leicester-square-station": leicester_square_station}
