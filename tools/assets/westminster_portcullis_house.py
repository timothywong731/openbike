"""Portcullis House, Bridge Street and Victoria Embankment (Michael Hopkins and Partners, 2001), for district_landmarks.

Four office ranges round a glass-roofed courtyard: sandstone piers, stacked a floor at a time and slimmer as they rise, between
bronze window bays with sloping heads; the first floor carried over a colonnade along Bridge Street; a steep bronze roof with a
row of tall bronze ventilation chimneys along its ridge. Footprint, site and origin are districts.json's; heights (m OD) are the
EA LiDAR DSM's: the stone face tops out at 31.6, the ridge at 37.2, the fourteen chimneys at about 40.8 (five along Bridge Street
and along the north range, two more on each end range, spaced as the DSM's peaks), and the courtyard roof sits low between the
ranges. Built in site-local metres (x east, y north); each elevation in civic.wall's frame (x along it, -y to the pavement).
"""
import math

from city_landmarks import lathe, rod, slab_x, solid
from civic import edges, wall
from urban import COLORS, linear

# Weathered architectural bronze: olive enough (hue 84, saturation .23) that rich materials read it as metal (rich_class), where
# the palette's warm "bronze" would take the brick or ashlar tile.
PATINA = "565e4a"
GROUND_INSET = (4.2, .3, .3, .3)   # the ground storey behind the face: the Bridge Street colonnade, a shadow line elsewhere
FLOOR = 3.8                        # five office floors over the colonnade
BAY = 4.2                          # pier spacing


def inset(ring, d):
    """A counterclockwise ring with edge i moved d[i] inward."""
    lines = []
    for (x, y), (u, v), di in zip(ring, ring[1:] + ring[:1], d):
        w = math.hypot(u - x, v - y)
        c, s = (u - x) / w, (v - y) / w
        lines.append((x - s * di, y + c * di, c, s))
    out = []
    for (px, py, pc, ps), (qx, qy, qc, qs) in zip(lines[-1:] + lines[:-1], lines):
        t = ((qx - px) * qs - (qy - py) * qc) / (pc * qs - ps * qc)
        out.append((px + t * pc, py + t * ps))
    return out


def rect(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def pane(m, x0, x1, y, z0, z1):
    """A pane of glass facing the pavement (-y), its edges let into the bronze and stone round it: the glazing class, lit at night."""
    m.add([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], "glass", sheen=True)


def portcullis(m, p):
    del m.verts[:], m.faces[:], m.finishes[:]   # district_landmarks' plain prism: this body has a colonnade cut under its face
    COLORS["patina"] = tuple(linear(int(PATINA[i:i + 2], 16) / 255) for i in (0, 2, 4))
    ring, g = p["outline"], p["ground"]
    base, first = g - 1.8, g + 8
    crest, ridge, court = g + 27.6, g + 33.2, g + 8.6
    heads = [first + FLOOR * k for k in range(6)]   # sill of each floor; the last is the top floor's head

    # The body in one closed sweep: the ground storey, the soffit, the stone face, the gutter, the roof's outer slope, the ridge,
    # the inner slope, down the courtyard walls to the courtyard roof.
    levels = [(base, GROUND_INSET), (first, GROUND_INSET), (first, 0), (crest, 0), (crest, .8), (ridge, 5.2), (ridge, 9.4),
              (crest - .6, 13.5), (court, 13.5)]
    rings = [[(x, y, z) for x, y in inset(ring, d if isinstance(d, tuple) else (d,) * 4)] for z, d in levels]
    bands = ["sand", "sand", "sand", "patina", "patina", "patina", "patina", "sand"]
    m.profile(rings, ["sand"] + [c for c in bands for _ in ring] + ["sand"])

    # The courtyard's glass roof, a low hipped lantern with a bronze lattice.
    lo, hi = inset(ring, (13.6,) * 4), inset(ring, (17,) * 4)
    m.profile([[(x, y, court - .1) for x, y in lo], [(x, y, court + 2.8) for x, y in hi]], "glass", sheen=True)
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, court + 2.8)
    for t in (.2, .4, .6, .8):
        rod(m, lerp(hi[0], hi[1], t), lerp(hi[3], hi[2], t), .12, "patina")
    rod(m, lerp(hi[0], hi[3], .5), lerp(hi[1], hi[2], .5), .12, "patina")

    # The chimneys' plan positions (the DSM's peaks): along Bridge Street and the north range by x, on the end ranges by y.
    stacks = ([-33, -18, -3, 12, 27], [-7.5, 7], [-33, -18, -3, 12, 27], [-6, 7.5])
    for i, (a, b) in edges(ring):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        with wall(m, a, b) as w:
            c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
            along = [((x - mid[0]) * c if i % 2 == 0 else (x - mid[1]) * s) for x in stacks[i]]
            elevation(m, w, i == 0, base, first, crest, heads)
            roof(m, w, crest, ridge, along)


def elevation(m, w, colonnade, base, first, crest, heads):
    n = max(3, round(w / BAY))
    xs = [-w / 2 + j * w / n for j in range(1, n)]
    bays = [(-w / 2 + 1 if j == 0 else xs[j - 1] + .3, w / 2 - 1 if j == n - 1 else xs[j] - .3) for j in range(n)]

    # Stone piers, a block a floor, stepping in as they rise; the steps sit above the bronze sills.
    for x in xs:
        piers = []
        for k in range(5):
            half, front = .6 - .05 * k, -.66 + .045 * k
            z0 = first - .1 if k == 0 else heads[k] + .3
            z1 = crest - .3 if k == 4 else heads[k + 1] + .3
            back = .12 + .03 * k   # a step on every side, so no face folds flat
            piers += [rect(x - half, x + half, front, back, z0), rect(x - half, x + half, front, back, z1)]
        solid(m, piers, "sand")

    # Bronze: the first-floor sill band, then over each floor's windows a sloping head that is the next floor's sill.
    slab_x(m, [(.1, first - .25), (-.36, first - .25), (-.36, first + .22), (.1, first + .22)], -w / 2 + .25, w / 2 - .25, "patina")
    for z in heads[1:]:
        slab_x(m, [(.1, z - .7), (-.36, z - .12), (-.36, z + .22), (.1, z + .22)], -w / 2 + .25, w / 2 - .25, "patina")
    m.box(0, -.02, crest - .25, w - .6, .3, .4, "sand")   # coping

    for x0, x1 in bays:
        for k in range(5):
            pane(m, x0, x1, -.04, heads[k] + .15, heads[k + 1] - .45)
        for t in (1 / 3, 2 / 3):   # bronze mullions, three lights a bay
            m.box(x0 + (x1 - x0) * t, -.04, first + .05, .14, .2, crest - .5 - first, "patina")

    if colonnade:
        # Bridge Street: round stone columns carry the face; shopfronts and the station's way in behind, under a bronze transom.
        for x in [-w / 2 + 1.4] + xs + [w / 2 - 1.4]:
            lathe(m, x, .9, [(base + .1, .5), (first - 1, .44), (first - .55, .62), (first + .05, .62)], "sand", 12)
        back = GROUND_INSET[0]
        m.box(0, back - .05, first - 2.4, w - 1.2, .36, .5, "patina")
        for x in xs:
            m.box(x, back - .05, base + .1, .25, .3, first - .05 - base - .1, "patina")
        for x0, x1 in [(-w / 2 + .8 if j == 0 else xs[j - 1], w / 2 - .8 if j == n - 1 else xs[j]) for j in range(n)]:
            pane(m, x0, x1, back - .04, first - 6.4, first - .2)
    else:
        # The other fronts: the piers run down to the pavement, with tall ground-floor windows between them.
        back = GROUND_INSET[1]
        for x in xs:
            m.box(x, .165, base + .1, 1.1, .57, first + .05 - base - .1, "sand")
        for x0, x1 in bays:
            pane(m, x0, x1, back - .04, first - 4.4, first - .6)


def roof(m, w, crest, ridge, along):
    """The outer slope (gutter at .8 in, ridge at 5.2): bronze ribs on the pier lines with roof lights between, and the chimneys."""
    n = max(3, round(w / BAY))
    rise = (ridge - crest) / 4.4
    zs = lambda y: crest + (y - .8) * rise
    ribs = [x for x in (-w / 2 + j * w / n for j in range(1, n)) if abs(x) < w / 2 - 5.6]
    for x in ribs:
        rod(m, (x, .8, crest), (x, 5.2, ridge), .16, "patina")
    off = .05 / math.hypot(1, rise)   # roof lights 5 cm proud of the bronze, square to the slope
    for x0, x1 in zip(ribs, ribs[1:]):
        p = lambda x, y: (x, y - off * rise, zs(y) + off)
        a, b, c, d = p(x0 + .05, 1.7), p(x1 - .05, 1.7), p(x1 - .05, 4.0), p(x0 + .05, 4.0)
        m.add([a, b, c, d], [(0, 1, 2, 3)], "glass", sheen=True)

    for x in along:
        y = 6.0
        # A tall bronze stack, slimmer at the top, louvred below a hipped cap, fed by a duct up the roof from the gutter.
        m.rectangular(x, y, [(crest + 1.5, 3.0, 2.6), (crest + 8, 2.5, 2.1)], "patina")
        for z in (crest + 6.4, crest + 6.9, crest + 7.4):
            f = (z - crest - 1.5) / 6.5
            m.box(x, y, z, 3.2 - .5 * f, 2.8 - .5 * f, .18, "patina")
        m.rectangular(x, y, [(crest + 7.85, 2.9, 2.5), (crest + 8.2, 2.9, 2.5), (crest + 9.2, 1.0, .6)], "patina")
        slab_x(m, [(1.2, zs(1.2) - .3), (5.0, zs(5.0) - .3), (5.0, zs(5.0) + .7), (1.2, zs(1.2) + .7)], x - .7, x + .7, "patina")
