"""Westminster Cathedral (J. F. Bentley, 1895-1903; HE 1066500, Grade I), full detail for district_landmarks' bespoke table.

Red brick banded with Portland stone: St Edward's campanile with its balcony, belfry, corner turrets and cupola; the three saucer
domes of the nave and the sanctuary's on drums of small windows; the apse; the west front's great arched recess with the porch,
balcony, west window and flanking cupola turrets; lead and copper roofs. Built in the west front's wall frame (outline edge 0):
x along the front, +y up the nave towards the apse, z metres OD. Heights from the EA LiDAR DSM; see content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import lathe, prism, rod, slab_y
from civic import edges, opening, wall
from urban import COLORS, linear

# Art-bible swatches (Portland stone, lead domes) beside the district palette's red brick, copper and glass.
COLORS.update({k: tuple(linear(int(v[i:i+2], 16) / 255) for i in (0, 2, 4))
               for k, v in {"portland": "ebddc4", "domelead": "b0aeb7"}.items()})

X = 1.5                            # the nave's axis along the front (the DSM's dome crowns)
TX, TY, TS = -17.0, 13.3, 9.4      # St Edward's Tower: centre and side, on the DSM's 82-85 m cells
DOMES = (18.0, 37.0, 56.0, 77.0)   # three nave domes and the sanctuary's, on the DSM's 40-41 m crowns
APSE = 91.0


def window(m, x, y, z, w, h, arch=6):
    """A recessed arched pane in a projecting Portland surround, on the glazing material."""
    opening(m, x, y, z, w, h, "glass", arch, "portland")
    m.finishes[-1] = ("glass", True)


def band(m, x0, x1, z, gaps=(), y=0.0, h=.36):
    """A Portland band along a wall face from x0 to x1, broken at the gaps (a, b)."""
    x = x0
    for a, b in sorted(gaps) + [(x1, x1)]:
        a = min(a, x1)
        if a - x > .25:
            m.box((x + a) / 2, y - .06, z, a - x, .22, h, "portland")
        x = max(x, b)


def radial(m, cx, cy, r, theta, build):
    """Run build(m) in a wall frame on the flat of a lathe at angle theta, facing out."""
    c = (cx + r * math.cos(theta), cy + r * math.sin(theta))
    d = (-math.sin(theta), math.cos(theta))
    with wall(m, (c[0] - d[0], c[1] - d[1]), (c[0] + d[0], c[1] + d[1])):
        build(m)


def side(m, w, g, t):
    """A side or apse-end wall: chapel windows below, gallery windows above, stone bands between."""
    n = max(1, round(w / 7.4))
    unit = (w - 1.6) / n
    xs = [(j + .5 - n / 2) * unit for j in range(n)]
    rows = [(g + 3.2, 2.1, 5.0, 6), (g + 12.4, min(3.2, unit * .5), 7.2, 8)]
    for z in (g + .9, g + 2.7, g + 9.4, g + 11.5, g + 20.8):
        band(m, -w / 2 + .4, w / 2 - .4, z)   # clear of the corners, where the next wall's bands meet
    for z, ww, h, arch in rows:
        band(m, -w / 2 + .4, w / 2 - .4, z + h * .45, [(x - ww / 2 - .2, x + ww / 2 + .2) for x in xs])
        for x in xs:
            window(m, x, 0, z, ww, h, arch)
    m.box(0, -.22, t - .75, w - .9, .6, .62, "portland")


def front(m, g):
    W, R, top = 21.0, 6.0, 38.5
    zs = g + 22.0                  # the great arch springs here; its crown is at g + 28
    L, Rr = X - W / 2, X + W / 2
    # One brick mass round the great arch (piers and spandrels), the recess 3.1 m deep, and its back wall.
    arc = [(X - R * math.cos(math.pi * i / 10), zs + R * math.sin(math.pi * i / 10)) for i in range(11)]
    slab_y(m, [(L, g - .5), (X - R, g - .5)] + arc + [(X + R, g - .5), (Rr, g - .5), (Rr, top), (L, top)], -.6, 7, "brick")
    r2 = R + .3
    back = [(X - r2, g - .45), (X + r2, g - .45)] + [(X + r2 * math.cos(math.pi * i / 10), zs + r2 * math.sin(math.pi * i / 10))
                                                  for i in range(11)]
    slab_y(m, back, 2.5, 6.9, "brick")
    for z in [g + .9 + 1.9 * k for k in range(19)]:
        if z > 33.6:   # under the blind arcade
            break
        hw = R if z < zs else math.sqrt(max(0, R * R - (z - zs) ** 2))
        band(m, L - .06, Rr + .06, z, [(X - hw + .05, X + hw - .05)] if hw > .3 else [], -.6)   # ends clear of the mass's faces
        if z < zs:
            band(m, X - R, X + R, z + .45, [(X - 4.3, X + 4.3)], 2.5, .3)
    # West window over the porch, the door and its balcony on two columns.
    window(m, X, 2.5, g + 11.5, 8, 12, 8)
    for s in (-1, 1):
        m.box(X + s * 1.35, 2.32, g + 11.6, .2, .22, 9.4, "portland")
    opening(m, X, 2.5, g - .1, 4.4, 7.4, "navy", 8, "portland")
    m.box(X, .85, g + 8.3, 2 * R + .4, 3.5, .5, "portland")
    m.box(X, -.8, g + 8.75, 2 * R, .16, .95, "portland")
    for s in (-1, 1):
        lathe(m, X + s * (R - .9), -.35, [(g - .3, .42), (g + .5, .42), (g + .7, .32), (g + 7.8, .3), (g + 8.35, .5)],
              "limestone", 8)
    # Crest: a blind arcade under the cornice, then the flanking octagonal turrets with copper cupolas.
    for k in range(-3, 4):
        opening(m, X + k * 2.6, -.6, 34.3, 1.3, 2.6, "iron", 4, "portland")
    m.box(X, 3.2, top - .6, W + .6, 8.2, .7, "portland")
    for x, r, hi in ((L, 1.7, top + 2), (Rr, 1.7, top + 2), (-22.4, 1.3, 31.5), (22.4, 1.3, 31.5)):
        lathe(m, x, 1.0, [(g - .6, r), (hi, r)], "brick", 8)
        z = g + 1.0
        while z < hi - .8:
            lathe(m, x, 1.0, [(z, r + .14), (z + .36, r + .14)], "portland", 8)
            z += 3.2
        lathe(m, x, 1.0, [(hi - .1, r + .25), (hi + .4, r + .25)], "portland", 8)
        lathe(m, x, 1.0, [(hi + .3, r * .8), (hi + 2.2, r * .8)], "portland", 8)
        lathe(m, x, 1.0, [(hi + 2.1, r + .05), (hi + 2.8, r * .92), (hi + 3.7, r * .6), (hi + 4.4, r * .2), (hi + 4.8, .05)],
              "copper", 8)
    # The aisle bays either side of the centre: a door and a gallery window each.
    gaps = [(L - .2, Rr + .2)]
    for x in (-16.5, 18.0):
        opening(m, x, 0, g - .1, 2.6, 4.6, "navy", 6, "portland")
        window(m, x, 0, g + 12.4, 3.0, 7.2, 8)
        gaps += [(x - 1.7, x + 1.7)]
    for z in (g + .9, g + 9.4, g + 11.5, g + 20.8):
        band(m, -23.6, 23.6, z, gaps)
    m.box(0, -.22, 27.25, 47.1, .6, .62, "portland")


def nave(m):
    """The clerestory over the aisles, a thermal window under each dome, and the domes on their drums."""
    m.box(X, 47.0, 27.0, 20, 81, 8.5, "brick")
    m.box(X, 47.25, 35.3, 19.2, 80, .5, "domelead")
    for a, b, sign in (((X + 10, 6.5), (X + 10, 87.5), 1), ((X - 10, 87.5), (X - 10, 6.5), -1)):
        with wall(m, a, b) as w:
            xs = [sign * (y - 47.0) for y in DOMES]
            band(m, -w / 2 + .4, w / 2 - .4, 28.45)
            band(m, -w / 2 + .4, w / 2 - .4, 31.2, [(x - 3.7, x + 3.7) for x in xs])
            for x in xs:
                window(m, x, 0, 29.2, 7, 4.3, 8)
            m.box(0, -.2, 34.9, w - .9, .6, .7, "portland")
    for y in DOMES:
        lathe(m, X, y, [(35.0, 9.4), (38.0, 9.4)], "brick", 16)
        lathe(m, X, y, [(37.85, 9.45), (38.2, 9.45)], "portland", 16)   # clear of the next drum's
        for theta in (0, math.pi / 4, 3 * math.pi / 4, math.pi, 5 * math.pi / 4, 7 * math.pi / 4):   # not facing the next drum
            radial(m, X, y, 9.4 * math.cos(math.pi / 16), theta,
                   lambda m: window(m, 0, 0, 35.95, 1.0, 1.6, 4))
        lathe(m, X, y, [(37.95, 9.2), (38.8, 8.6), (39.6, 7.3), (40.3, 5.4), (40.9, 3.1), (41.2, 1.0), (41.3, .3)],
              "domelead", 16)
    lathe(m, X, APSE, [(26.9, 8.5), (33.6, 8.5)], "brick", 16)
    for z in (28.45, 32.4):
        lathe(m, X, APSE, [(z, 8.65), (z + .34, 8.65)], "portland", 16)
    lathe(m, X, APSE, [(33.4, 8.85), (34.0, 8.85)], "portland", 16)
    lathe(m, X, APSE, [(33.9, 8.4), (34.8, 7.7), (35.6, 6.0), (36.1, 3.6), (36.3, .5)], "domelead", 16)
    for k in range(2, 7):
        radial(m, X, APSE, 8.5 * math.cos(math.pi / 16), k * math.pi / 8,
               lambda m: window(m, 0, 0, 28.6, 1.8, 3.6, 6))


def tower(m):
    """St Edward's Tower: banded shaft, slit windows, balcony, belfry, corner turrets, cupola and cross."""
    h = TS / 2
    m.box(TX, TY, 20.0, TS, TS, 46.0, "brick")
    slits = (33.0, 43.5, 54.0)
    z = 28.6
    while z < 63.5:
        if not any(s - .6 < z < s + 4.6 for s in slits):
            m.box(TX, TY, z, TS + .3, TS + .3, .4, "portland")
        z += 2.1
    m.box(TX, TY, 63.7, TS + .7, TS + .7, .7, "portland")
    corners = [(TX - h, TY - h), (TX + h, TY - h), (TX + h, TY + h), (TX - h, TY + h)]
    for _, (a, b) in edges(corners):
        with wall(m, a, b):
            for s in slits:
                for x in (-1.6, 1.6):
                    window(m, x, 0, s, .9, 4.2, 4)
    m.box(TX, TY, 65.9, TS + 1.6, TS + 1.6, .5, "portland")
    for u, v, w, d in ((0, -1, TS + 1.5, .14), (0, 1, TS + 1.5, .14), (-1, 0, .14, TS + 1.1), (1, 0, .14, TS + 1.1)):
        m.box(TX + u * (h + .72), TY + v * (h + .72), 66.3, w, d, .95, "portland")
    s = TS - .6
    m.box(TX, TY, 66.2, s, s, 10.3, "brick")
    for _, (a, b) in edges([(TX - s / 2, TY - s / 2), (TX + s / 2, TY - s / 2), (TX + s / 2, TY + s / 2), (TX - s / 2, TY + s / 2)]):
        with wall(m, a, b):
            for x in (-2.6, 0, 2.6):
                opening(m, x, 0, 68.0, 1.6, 6.5, "iron", 6, "portland")
            band(m, -s / 2 + .4, s / 2 - .4, 67.3, [(x - 1, x + 1) for x in (-2.6, 0, 2.6)])
    m.box(TX, TY, 76.2, s + .8, s + .8, .6, "portland")
    for u in (-1, 1):
        for v in (-1, 1):
            x, y = TX + u * (s / 2 - .2), TY + v * (s / 2 - .2)
            lathe(m, x, y, [(66.4, .85), (78.6, .85)], "brick", 8)
            lathe(m, x, y, [(78.5, 1.0), (79.2, .8), (80.0, .45), (80.6, .06)], "copper", 8)
    lathe(m, TX, TY, [(76.5, 3.9), (79.6, 3.9)], "brick", 8)
    lathe(m, TX, TY, [(79.5, 4.35), (80.0, 4.35)], "portland", 8)
    lathe(m, TX, TY, [(79.9, 4.1), (81.3, 3.9), (83.0, 3.2), (84.4, 2.1), (85.4, 1.0), (86.0, .4)], "domelead", 8)
    lathe(m, TX, TY, [(85.9, .55), (86.6, .5), (87.1, .2)], "gold", 8)
    rod(m, (TX, TY, 86.9), (TX, TY, 90.2), .13, "gold")
    m.box(TX, TY, 88.55, 1.3, .22, .22, "gold")


def cathedral(m, p):
    g, t = p["ground"], p["eaves"]
    ring = p["outline"]
    # Lead over the aisles and chapels, inside the brick parapet.
    cx, cy = sum(x for x, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring)
    prism(m, [(cx + (x - cx) * .99, cy + (y - cy) * .99) for x, y in ring], t - .3, t + .35, "domelead")
    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            if i == 0:
                front(m, g)
                nave(m)
                tower(m)
            else:
                side(m, w, g, t)
