"""HM Treasury: Government Offices Great George Street (GOGGS), J. M. Brydon 1898-1901, finished by Sir Henry Tanner to 1917.

Historic England list entry 1066103 (Grade II*): Portland stone, leaded and slate roofs; four storeys, a rusticated ground floor with
its mezzanine and two upper storeys under engaged Corinthian columns; angle pavilions with belvedere storeys or three-tier Baroque
cupolas; the Whitehall (Parliament Street) front 17 windows with a five-bay centre and a tetrastyle pedimented portico over an arched
portal; the Great George Street front 33 windows, its nine-window centre with a tetrastyle portico over a triple archway between two
cupola pavilions with Venetian windows; the park front like Whitehall's, with quadrant corners and an engaged colonnade; the great
circular court.

Built on the plot's surveyed outline (districts.json, OSM way 78284), in civic.wall's frame: x along the edge, -y out to the pavement,
z metres OD. Heights from the EA 1 m DSM over the site: roofs 29-32 m OD, the belvederes 38-39, the Great George Street cupolas 46-48,
the court's centre about (17, 0) from the site with a radius near 22 m. Nothing below 8 m stands more than 0.45 m off the outline.
"""
import math

from city_landmarks import lathe, prism, slab_y
from civic import edges, opening, wall
from urban import COLORS, linear

# Art bible section 2: Portland #ebddc4, scaled 0.8 in linear light for the sunlit body (landmark Portland clips at the table's
# value); slate and lead at the bible's albedo, so the rich materials read them as slate and lead roofs.
PALETTE = {"portland": "d6c8b0", "portland-lit": "ebddc4", "portland-shade": "c4b49a", "roof-slate": "897f80",
           "roof-lead": "b0aeb7", "void": "2e2b2d", "court": "4a4541", "gilt": "d9a52a"}

# Per surveyed edge: sections (x0, x1, window bays, face y of the upper storeys, kind). 0 Parliament Street (Whitehall front),
# 1 King Charles Street, 2 the park front's north-west quadrant, 3 Horse Guards Road (park front), 4 Great George Street.
EDGES = {
    0: (96.3, [(-47.75, -36.55, 2, -.45, "pav"), (-36.55, -14, 4, 0, "main"), (-14, 14, 5, -.25, "centre"),
               (14, 36.55, 4, 0, "main"), (36.55, 47.75, 2, -.45, "pav")]),
    1: (205.2, [(-102.2, 102.2, 33, 0, "back")]),
    2: (36.7, [(-17.95, 17.95, 6, -.3, "centre")]),
    3: (50.0, [(-24.6, -13.6, 2, -.45, "pav"), (-13.6, 13.6, 5, -.25, "centre"), (13.6, 24.6, 2, -.45, "pav")]),
    4: (208.1, [(-103.65, -92.2, 2, -.45, "pav"), (-92.2, -23.5, 11, 0, "main"), (-23.5, -13.5, 1, -.6, "cupola"),
                (-13.5, 33.5, 9, 0, "centre"), (33.5, 43.5, 1, -.6, "cupola"), (43.5, 92.3, 8, 0, "main"),
                (92.3, 103.65, 2, -.45, "pav")]),
}
PORTICOES = {0: (0.0, 5.6, 1), 4: (10.0, 47 / 9, 3)}   # centre, bay pitch, arches below
CUPOLAS = (-18.5, 38.5)                                 # Great George Street, from the DSM's two peaks
BELVEDERES = ((103.5, 35.5), (97, -49.5), (-75, 44.5), (-80, -31))   # site metres, the angle pavilions' DSM peaks kept inside
COURT = (17, 0, 23.5)


def glazed(m, x, y, z, w, h, arch=0, reveal=.22):
    """A sash in a stone surround with its reveal; the pane is Heritage Window, which the game's glass and lit windows pick out."""
    opening(m, x, y, z, w, h, "glass", arch, "portland-lit", reveal)
    m.finishes[-1] = ("glass", True)


def column(m, x, y, g, r, sides=8, lift=0):
    """An engaged column of the giant order, from the first-floor band to the architrave."""
    z = g + lift
    lathe(m, x, y, [(z + 8.7, r * 1.15), (z + 9.3, r), (z + 19.75, r * .87), (z + 20.62, r * 1.3)], "portland-lit", sides)


def bay(m, x, y, g, k, kind, ground=True):
    if ground:
        glazed(m, x, 0, g + 1.25, 2.0, 3.1, reveal=.2)
        m.box(x, -.17, g + 4.02, .62, .34, .66, "portland-lit")   # keystone
        if kind != "back":
            glazed(m, x, 0, g + 5.35, 1.9, 1.7, reveal=.18)     # mezzanine
    glazed(m, x, y, g + 9.7, 2.1, 3.7, reveal=.24)
    glazed(m, x, y, g + 15.4, 2.0, 2.9, reveal=.2)
    if kind == "back":
        return
    m.box(x, y - .2, g + 9.36, 2.9, .5, .3, "portland-lit")
    if k % 2:   # alternate pediments and straight hoods over the first floor
        slab_y(m, [(x - 1.62, g + 13.62), (x + 1.62, g + 13.62), (x, g + 14.42)], y - .44, y + .3, "portland-lit")
    else:
        m.box(x, y - .13, g + 13.62, 3.0, .6, .34, "portland-lit")
    m.box(x, y - .16, g + 15.08, 2.6, .4, .28, "portland")


def venetian(m, c, y, g):
    """A cupola pavilion's bay: arched ground window, Venetian window with a festoon panel, square window over it."""
    glazed(m, c, 0, g + 1.25, 2.4, 4.3, 6, .24)
    m.box(c, -.2, g + 5.3, .7, .4, .75, "portland-lit")
    glazed(m, c, 0, g + 6.3, 1.9, 1.4, reveal=.18)
    glazed(m, c, y, g + 9.6, 2.1, 4.5, 6, .26)
    for s in (-1, 1):
        glazed(m, c + s * 1.9, y, g + 9.6, .95, 3.2, reveal=.2)
        column(m, c + s * 3.55, y - .3, g, .5, lift=.05)
    m.box(c, y - .2, g + 9.26, 5.0, .5, .32, "portland-lit")
    m.box(c, y - .16, g + 14.25, 3.6, .34, .85, "portland-lit")
    glazed(m, c, y, g + 15.6, 2.0, 2.8, reveal=.2)
    m.box(c, y - .16, g + 15.28, 2.6, .4, .28, "portland")


def section(m, x0, x1, n, y, kind, g, t, dz, balusters, skip):
    p = (x1 - x0) / n
    if y:   # the pavilion or centre steps forward over the rusticated base
        m.box((x0 + x1) / 2, (y + .2) / 2, g + 8.73, x1 - x0 - .02, .2 - y, t - g - 9.78, "portland")
    for xp in [x0 + .45] + [x0 + k * p for k in range(1, n)] + [x1 - .45]:
        if kind == "back" or any(abs(xp - s) < 1 for s in skip):
            continue
        if kind in ("centre", "cupola"):
            column(m, xp, y - .3, g, .46, lift=.02 if kind == "cupola" else 0)
        else:
            m.box(xp, y - .14, g + 8.7, .8, .4, 11.91, "portland")
            m.box(xp, y - .2, g + 19.95, 1.0, .56, .7, "portland-lit")
        m.box(xp, .3, t + .3 + dz, .62, .82, 1.0, "portland")    # balustrade die
    for k in range(n):
        x = x0 + (k + .5) * p
        if kind == "cupola":
            venetian(m, x, y, g)
            continue
        bay(m, x, y, g, k, kind, not any(abs(x - s) < .5 for s in skip[4:]))
        if balusters:
            for u in (-.25, .25):
                m.box(x + u * p, .3, t + .32 + dz, .2, .2, .76, "portland-lit")


def portico(m, xc, p, arches, g, t):
    """Tetrastyle portico on a first-floor podium, pedimented; the arched portal or triple archway below."""
    span = 3 * p
    for u in (-1.5, -.5, .5, 1.5):
        column(m, xc + u * p, -1.05, g, .62, 10)
    for j in range(arches):
        x = xc + (j - (arches - 1) / 2) * p
        opening(m, x, 0, g + .02, 3.6 if arches == 1 else 3.4, 6.4, "void", 6, "portland-lit", .45)
        m.box(x, -.3, g + 6.1, .8, .6, .9, "portland-lit")
    m.box(xc, -.95, g + 8.02, span + 1.6, 1.9, .78, "portland-lit")
    m.box(xc, -.9, g + 20.55, span + 1.4, 1.9, .78, "portland-lit")
    m.box(xc, -.85, g + 21.3, span + 1.2, 1.8, t - g - 22.3, "portland")
    m.box(xc, -1.0, t - 1.03, span + 2.0, 2.2, .86, "portland-lit")
    slab_y(m, [(xc - span / 2 - 1.1, t - .22), (xc + span / 2 + 1.1, t - .22), (xc, t + 2.9)], -2.0, .65, "portland-lit")
    slab_y(m, [(xc - span / 2 + .3, t + .12), (xc + span / 2 - .3, t + .12), (xc, t + 2.25)], -2.08, -1.9, "portland-shade")


def strips(m, w, g, t, dz, back):
    """Plinth, rusticated courses, first-floor band, architrave, cornice and balustrade along the whole edge."""
    m.box(0, -.1, g - .55 + dz, w - .1, .5, 1.25, "portland-shade")
    for k in range(8):
        m.box(0, .035, g + .78 + k * .92 + dz, w - .3, .13, .8, "portland")
    m.box(0, -.12, g + 8.18 + dz, w - .16, .62, .56, "portland-lit")
    m.box(0, -.1, g + 20.58 + dz, w - .2, .5, .72, "portland-lit")
    m.box(0, -.2, t - 1.05 + dz, w - .06, .7, .3, "portland-shade")
    m.box(0, -.36, t - .76 + dz, w - .02, 1.0, .56, "portland-lit")
    m.box(0, -.3, t - .21 + dz, w - .04, .9, .25, "portland")
    m.box(0, .3, t + .03 + dz, w - 1.0, .8, .3, "portland")
    m.box(0, .45 if not back else .3, t + .335 + dz, w - 1.1, .3, .74, "portland-shade" if not back else "portland")
    m.box(0, .3, t + 1.06 + dz, w - 1.0, .86, .22, "portland-lit")


def cupola(m, c, t):
    """Attic and three-tier cupola: colonnaded octagonal drum, second drum, lead dome, lantern and gilt finial."""
    m.box(c, 3.6, t - .5, 9.6, 8.4, 3.9, "portland")
    for u in (-2.6, 0, 2.6):
        glazed(m, c + u, -.6, t + .9, 1.2, 1.4, reveal=.16)
    m.box(c, 3.6, t + 3.3, 10.2, 9.0, .45, "portland-lit")
    x, y = c, 3.8
    lathe(m, x, y, [(t + 3.7, 3.6), (t + 8.1, 3.6)], "portland", 8)
    for i in range(8):
        a = (i + .5) * math.pi / 4
        lathe(m, x + 3.75 * math.cos(a), y + 3.75 * math.sin(a), [(t + 3.72, .34), (t + 8.0, .3)], "portland-lit", 6)
    lathe(m, x, y, [(t + 7.95, 4.25), (t + 8.7, 4.25)], "portland-lit", 8)
    lathe(m, x, y, [(t + 8.65, 2.8), (t + 11.5, 2.8)], "portland", 8)
    lathe(m, x, y, [(t + 11.45, 3.2), (t + 11.95, 3.2)], "portland-lit", 8)
    lathe(m, x, y, [(t + 11.9, 2.9), (t + 13.2, 2.65), (t + 14.5, 1.9), (t + 15.4, .8)], "roof-lead", 8)
    lathe(m, x, y, [(t + 15.3, .75), (t + 16.9, .75)], "portland", 6)
    lathe(m, x, y, [(t + 16.85, .95), (t + 17.5, .6), (t + 18.3, .1)], "roof-lead", 6)
    lathe(m, x, y, [(t + 18.2, .13), (t + 20.0, .04)], "gilt", 4)


def belvedere(m, cx, cy, t, ang):
    """An angle pavilion's belvedere storey: arched loggia openings between pilasters, cornice, low lead cupola."""
    h, c, s = 4.3, math.cos(ang), math.sin(ang)
    pts = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-h, -h), (h, -h), (h, h), (-h, h))]
    prism(m, pts, t - .6, t + 5.4, "portland")
    for a, b in zip(pts, pts[1:] + pts[:1]):
        with wall(m, a, b):
            opening(m, 0, 0, t + .9, 2.6, 3.9, "void", 4, "portland-lit", .3)
            for u in (-2.6, 2.6):
                m.box(u, -.14, t + .2, .7, .4, 4.9, "portland-lit")
    with wall(m, pts[0], pts[1]):
        m.box(0, h, t + 5.3, 2 * h + .7, 2 * h + .7, .55, "portland-lit")
    lathe(m, cx, cy, [(t + 5.8, 4.0), (t + 7.0, 3.7), (t + 8.6, 2.6), (t + 9.6, 1.2), (t + 10.2, .3)], "roof-lead", 8)
    lathe(m, cx, cy, [(t + 10.1, .22), (t + 11.2, .04)], "gilt", 4)


def treasury(m, p):
    for key, value in PALETTE.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    # The plot's massing (district_landmarks.build) is the only mesh so far: Portland walls under a lead flat.
    m.finishes = [("portland", False)] * (len(m.finishes) - 1) + [("roof-lead", False)]
    g, t = p["ground"], p["eaves"]
    ring = p["outline"]
    for i, (a, b) in edges(ring):
        expect, parts = EDGES[i]
        with wall(m, a, b) as w:
            assert abs(w - expect) < .5, (i, w)
            dz = .004 * i
            strips(m, w, g, t, dz, i == 1)
            skip = ()
            if i in PORTICOES:
                xc, pitch, arches = PORTICOES[i]
                portico(m, xc, pitch, arches, g, t)
                skip = tuple(xc + u * pitch for u in (-1.5, -.5, .5, 1.5)) + tuple(
                    xc + (j - (arches - 1) / 2) * pitch for j in range(arches))
            for x0, x1, n, y, kind in parts:
                section(m, x0, x1, n, y, kind, g, t, dz, i in (0, 4) and kind != "cupola", skip)
            # Slate mansards behind the balustrade, hipped at the ends, ridges about 32 m OD.
            m.rectangular(0, 6.4, [(t - .3 - .011 * i, w - 1.0, 11.0), (t + 3.6 + .013 * i, w - 13, 1.4)], "roof-slate")
            if i == 4:
                for c in CUPOLAS:
                    cupola(m, c, t)
    a, b = ring[4], ring[0]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for cx, cy in BELVEDERES:
        belvedere(m, cx, cy, t, ang)
    # The circular court's drum above the roofs, the court itself in shadow.
    x, y, r = COURT
    lathe(m, x, y, [(t - .4, r), (t + 1.6, r)], "portland", 24)
    lathe(m, x, y, [(t + 1.2, r + .6), (t + 1.75, r + .6)], "portland-lit", 24)
    lathe(m, x, y, [(t + 1.7, r - 1.7), (t + 1.82, r - 1.7)], "court", 24)
