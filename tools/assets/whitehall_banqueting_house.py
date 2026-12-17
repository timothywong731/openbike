"""The Banqueting House, Whitehall: Inigo Jones, 1619-22, refaced in Portland stone by Soane (1829-30); Grade I, NHLE 1357353.

A bespoke builder for district_landmarks.py (its `bespoke` dict). Seven bays on Whitehall over a rusticated basement, an Ionic
storey with alternating triangular and segmental window pediments, a Corinthian storey with swags hung between the capitals,
engaged columns at the centre three bays (the entablature breaking forward over them), pilasters elsewhere, coupled at the
corners, and a balustraded flat roof. Wyatt's lower north annex (1809) holds the entrance on Whitehall.

The plot's outline (districts.json, OSM way 140470549) and its site and origin are kept, so placement does not change. Heights
are metres OD: the plot's ground and eaves. Every window is a recessed pane (the `Heritage Window` glazing material, so the rich
materials read it as glass and the night shader lights it) in a stone skin that stands proud of the core. Sources:
content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import lathe, prism, slab_y, solid
from civic import wall
from urban import COLORS, linear

# Art bible section 2: Portland stone #ebddc4 scaled in linear light, as on Admiralty Arch and Horse Guards (a face square to
# the golden-hour sun clips at the full value); lead #b0aeb7. The glass is the district kit's dark pane.
SWATCHES = {
    "bh-portland": ("ebddc4", .8), "bh-ashlar": ("ebddc4", .72), "bh-shade": ("ebddc4", .6), "bh-carved": ("ebddc4", .68),
    "bh-lead": ("b0aeb7", 1), "bh-glass": ("324b60", 1), "bh-bar": ("f2ede2", .8), "bh-door": ("4a3a30", 1),
}

BACK, SKIN, GLASS = .08, -.30, -.05   # wall-local depths: negative is out towards the street


def _register():
    for name, (hexcode, k) in SWATCHES.items():
        COLORS[name] = tuple(linear(int(hexcode[i:i + 2], 16) / 255) * k for i in (0, 2, 4))


def _normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    return dy / n, -dx / n   # outward for a counterclockwise ring


def offset(ring, d):
    """The ring grown outward by d with mitred corners."""
    out = []
    for i, p in enumerate(ring):
        n1, n2 = _normal(ring[i - 1], p), _normal(p, ring[(i + 1) % len(ring)])
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    return out


def mitres(ring):
    """Per vertex, tan(turn / 2): how far a skin d proud runs past the corner, per metre of d, to meet its neighbour's."""
    ks = []
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        u, v = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
        ks.append(math.tan(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]) / 2))
    return ks


def band(m, ring, d, z0, z1, color="bh-portland"):
    prism(m, offset(ring, d), z0, z1, color)


def piece(m, xa, xb, y0, y1, z0, z1, color, ka=0, kb=0):
    """A wall-local block from depth y0 (back) to y1 (front), its ends mitred by ka, kb. Each end stops a millimetre short, so
    neighbours meeting on a mitre or a joint share no vertex (the QA welds coincident vertices)."""
    xa, xb = xa + .001, xb - .001
    prism(m, [(xa + ka * y0, y0), (xb - kb * y0, y0), (xb - kb * y1, y1), (xa + ka * y1, y1)], z0, z1, color)


def frame(m, xa, xb, z0, z1, hole=None, color="bh-ashlar", ka=0, kb=0, front=SKIN, back=BACK, pane="bh-glass"):
    """Stone skin from xa to xb, z0 to z1, with a recessed pane (cx, width, bottom, top) set back to GLASS."""
    if not hole:
        piece(m, xa, xb, back, front, z0, z1, color, ka, kb)
        return

    def rect(a, b, lo, hi, y):
        return [(a, y, lo), (b, y, lo), (b, y, hi), (a, y, hi)]

    cx, w, lo, hi = hole
    xa, xb = xa + .001, xb - .001   # as piece()
    solid(m, [rect(xa + ka * back, xb - kb * back, z0, z1, back), rect(xa + ka * front, xb - kb * front, z0, z1, front),
              rect(cx - w / 2, cx + w / 2, lo, hi, front), rect(cx - w / 2, cx + w / 2, lo, hi, GLASS)], color)
    m.finishes[-1] = (pane, pane == "bh-glass")


def surround(m, cx, w, lo, hi, rim=.25, front=-.43):
    """A projecting architrave round an opening, its lip just inside the reveal."""
    def rect(a, b, z0, z1, y):
        return [(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)]
    i = w / 2 - .03
    solid(m, [rect(cx - w / 2 - rim, cx + w / 2 + rim, lo - rim + .03, hi + rim, GLASS + .04),
              rect(cx - w / 2 - rim, cx + w / 2 + rim, lo - rim + .03, hi + rim, front),
              rect(cx - i, cx + i, lo + .03, hi - .03, front), rect(cx - i, cx + i, lo + .03, hi - .03, GLASS + .03)],
          "bh-portland")   # a cup, not a ring: both its ends stay behind the pane


def bars(m, cx, w, lo, hi):
    """Painted sash bars: a muntin and the meeting rail."""
    m.box(cx, -.075, lo - .05, .07, .07, hi - lo + .1, "bh-bar")
    m.box(cx, -.07, lo + (hi - lo) * .52, w + .1, .06, .07, "bh-bar")


def garland(m, xa, xb, top, sag, n=3):
    """A carved swag of fruit and leaves hung between two points, fattest where it sags."""
    rings = []
    for i in range(n + 1):
        t = i / n
        s = math.sin(math.pi * t)
        x, z, r = xa + (xb - xa) * t, top - sag * s, .07 + .1 * s
        y = -.36
        rings.append([(x, y - r, z), (x, y, z + r), (x, y + r, z), (x, y, z - r)])
    solid(m, rings, "bh-carved")


def pediment(m, cx, w, z, segmental):
    width, rise = w + 1.05, .62
    if segmental:
        r = (width * width / 4 + rise * rise) / (2 * rise)
        a = math.asin(width / 2 / r)
        arc = [(cx + r * math.sin(a - 2 * a * i / 8), z + rise - r + r * math.cos(a - 2 * a * i / 8)) for i in range(9)]
        section = [(cx - width / 2, z - .05), (cx + width / 2, z - .05), (cx + width / 2, z)] + arc[1:-1] + [(cx - width / 2, z)]
    else:
        section = [(cx - width / 2, z - .05), (cx + width / 2, z - .05), (cx + width / 2, z), (cx, z + rise), (cx - width / 2, z)]
    slab_y(m, section, -.64, -.27, "bh-portland")


def bays(xa, xb, n):
    pitch = (xb - xa - 1.5) / n
    return [xa + .75 + b * pitch for b in range(n + 1)]


def centres(xs, coupled):
    out = [(xs[k] + xs[k + 1]) / 2 for k in range(len(xs) - 1)]
    if coupled:
        out[0] += .6
        out[-1] -= .6
    return out


# ---- the storeys, in wall-local coordinates, heights above the plot's ground -----------------------------------------------

def basement(m, g, xa, xb, ka, kb, wins, door=None, keys=True):
    """Channelled rustication over the plinth, with small square windows (and Wyatt's door)."""
    holes = [(x, 1.3, g + 1.5, g + 2.9) for x in wins]
    if door is not None:
        holes.append((door, 1.6, g + .6, g + 3.7))
    cuts = sorted(holes) or [None]
    # One skin per opening, abutting midway between openings.
    edges_ = [xa] + [(cuts[i][0] + cuts[i + 1][0]) / 2 for i in range(len(cuts) - 1)] + [xb]
    for i, h in enumerate(cuts):
        door_hole = h is not None and door is not None and h[0] == door
        frame(m, edges_[i], edges_[i + 1], g + .25, g + 4.55, h, "bh-ashlar", ka if i == 0 else 0,
              kb if i == len(cuts) - 1 else 0, pane="bh-door" if door_hole else "bh-glass")
    for j in range(7 if keys else 0):   # the yard sides: plain ashlar
        z0 = g + .58 + j * .53
        z1 = z0 + .46
        gaps = sorted((x - w / 2 - .06, x + w / 2 + .06) for x, w, lo, hi in holes if lo < z1 and hi > z0)
        runs, start = [], xa
        for a, b in gaps:
            runs.append((start, a))
            start = b
        runs.append((start, xb))
        for a, b in runs:
            if b - a > .2:
                # A centimetre short of the mitre, so a course's end never lies in the skin's mitre face.
                piece(m, a + (.01 if a == xa else 0), b - (.01 if b == xb else 0), -.2, -.36, z0, z1, "bh-portland",
                      ka if a == xa else 0, kb if b == xb else 0)
    for x, w, lo, hi in holes:
        if door is not None and x == door:
            m.box(x, -.64, g, w + 1.2, .54, .555, "bh-shade")                    # the step
            surround(m, x, w, lo, hi, .3, -.46)
            m.box(x, -.48, hi + .33, w + 1.3, .42, .3, "bh-portland")              # the door's cornice
        else:
            m.box(x, -.33, hi + .02, .42, .22, .5, "bh-portland") if keys else None   # keystone


def lower(m, g, xs, xa, xb, ka, kb, order, front, fine=True):
    """The Ionic storey: tall windows with alternating pediments on consoles (the annex: plain heads)."""
    cs = centres(xs, order) if xs else []
    w, lo, hi = 1.75, g + 5.75, g + 9.15
    if order:
        cuts = [xa] + xs[1:-1] + [xb]
    else:
        cuts = [xa] + [(cs[i] + cs[i + 1]) / 2 for i in range(len(cs) - 1)] + [xb]
    for i, x in enumerate(cs):
        frame(m, cuts[i] + (.02 if i else 0), cuts[i + 1] - (.02 if i < len(cs) - 1 else 0), g + 4.62, g + 11.3,
              (x, w, lo, hi), ka=ka if i == 0 else 0, kb=kb if i == len(cs) - 1 else 0)
        surround(m, x, w, lo, hi)
        if fine:
            bars(m, x, w, lo, hi)
        m.box(x, -.42, lo - .28, w + .7, .32, .25, "bh-portland")                   # sill
        if order:
            m.box(x, -.38, hi + .24, w + .5, .2, .37, "bh-portland")               # frieze
            m.box(x, -.44, hi + .6, w + 1.0, .36, .18, "bh-portland")              # cornice
            for s in (-1, 1):
                m.box(x + s * (w / 2 + .38), -.41, hi - .5, .22, .28, 1.12, "bh-portland")   # consoles
            pediment(m, x, w, hi + .78, i % 2 == 0)
        else:
            m.box(x, -.46, hi + .27, w + .8, .38, .2, "bh-portland")
    if not cs:
        frame(m, xa, xb, g + 4.62, g + 11.3, ka=ka, kb=kb)
    if order:
        pilasters(m, g, xs, front, True, fine)


def upper(m, g, xs, xa, xb, ka, kb, front, fine=True):
    """The Corinthian storey: plainer windows under swags hung from the capitals."""
    cs = centres(xs, True)
    w, lo, hi = 1.75, g + 13.75, g + 16.85
    cuts = [xa] + xs[1:-1] + [xb]
    for i, x in enumerate(cs):
        frame(m, cuts[i] + (.02 if i else 0), cuts[i + 1] - (.02 if i < len(cs) - 1 else 0), g + 12.75, g + 19.6,
              (x, w, lo, hi), ka=ka if i == 0 else 0, kb=kb if i == len(cs) - 1 else 0)
        surround(m, x, w, lo, hi, .22, -.4)
        if fine:
            bars(m, x, w, lo, hi)
        m.box(x, -.4, lo - .25, w + .55, .26, .22, "bh-portland")
        m.box(x, -.45, hi + .21, w + .75, .34, .27, "bh-portland")                 # straight head
        # Swags from the capitals to a mask over the window.
        left = xs[i] + (.55 if i else 1.8)
        right = xs[i + 1] - (.55 if i < len(cs) - 1 else 1.8)
        top = g + 19.0
        m.box(x, -.42, top - .3, .44, .26, .58, "bh-carved")                      # mask
        if fine:
            garland(m, left, x - .24, top, .5)
            garland(m, x + .24, right, top, .5)
    pilasters(m, g, xs, front, False, fine)


def pilasters(m, g, xs, front, ionic, fine=True):
    """Pilasters (coupled at the corners) and, on the Whitehall front, engaged columns at the centre three bays."""
    z0, z1 = (g + 4.78, g + 11.17) if ionic else (g + 12.93, g + 19.44)
    spots = [xs[0], xs[0] + 1.2, xs[-1] - 1.2, xs[-1]] + xs[1:-1]
    for x in spots:
        column = front and 2 <= xs.index(x) <= len(xs) - 3 if x in xs else False
        if column:
            m.box(x, -.42, z0, 1.15, .98, .22, "bh-portland")                       # plinth
            if ionic:
                lathe(m, x, -.42, [(z0 + .1, .55), (z0 + .27, .55), (z0 + .34, .43), (z0 + .52, .4), (z1 - .57, .35),
                                   (z1 - .45, .42), (z1 - .29, .42)], "bh-portland", 12)
                m.box(x, -.42, z1 - .31, 1.0, .98, .31, "bh-portland")              # abacus
                for s in (-1, 1):
                    _volute(m, x + s * .47, z1 - .36, -.04, -.9)
            else:
                lathe(m, x, -.42, [(z0 + .1, .5), (z0 + .27, .5), (z0 + .34, .38), (z1 - .84, .33), (z1 - .82, .36),
                                   (z1 - .29, .5)], "bh-portland", 12)
                m.box(x, -.42, z1 - .32, 1.1, 1.1, .32, "bh-portland")
            continue
        m.box(x, -.41, z0 + .01, .85, .42, z1 - z0 - .02, "bh-portland")            # shaft
        if not fine:   # the yard sides: plain pilasters under a capital block
            m.box(x, -.495, z1 - .42, 1.1, .49, .42, "bh-portland")
            continue
        m.box(x, -.485, z0, 1.05, .47, .32, "bh-portland")                          # base
        if ionic:
            m.box(x, -.495, z1 - .42, 1.1, .49, .42, "bh-portland")
            for s in (-1, 1):
                _volute(m, x + s * .45, z1 - .25, -.3, -.76)
        else:
            m.box(x, -.465, z1 - .69, .95, .43, .36, "bh-carved")
            m.box(x, -.51, z1 - .34, 1.15, .52, .34, "bh-portland")


def _volute(m, x, z, y0, y1, r=.14):
    slab_y(m, [(x + r, z), (x, z + r), (x - r, z), (x, z - r)], y1, y0, "bh-carved")


def balustrade(m, z, xa, xb, ka, kb, posts, step=.42):
    """Balusters between pedestals, on the blocking course (top z), under a mitred coping (step None: a solid parapet)."""
    piece(m, xa, xb, .06, -.3, z + .87, z + 1.07, "bh-portland", ka, kb)
    if step is None:
        piece(m, xa, xb, .04, -.2, z - .02, z + .86, "bh-ashlar", ka, kb)
        return
    ends = [xa + .4, xb - .4]
    stops = sorted(set(ends + [p for p in posts if xa + .8 < p < xb - .8]))
    for p in stops:
        m.box(p, -.12, z - .02, .6, .3, .91, "bh-portland")
    for a, b in zip(stops, stops[1:]):
        n = max(1, round((b - a - .6) / step))
        for i in range(n):
            x = a + .3 + (b - a - .6) * (i + .5) / n
            m.box(x, -.12, z - .02, .17, .17, .9, "bh-ashlar")


def build(m, p):
    _register()
    g, _t = p["ground"], p["eaves"]
    del m.verts[:], m.faces[:], m.finishes[:]   # the plot's generic prism: rebuilt below as main block and annex
    o = [tuple(map(float, q)) for q in p["outline"]]
    # The main block's north wall meets the east wall where the annex begins.
    a, b = o[2], o[3]
    s = (15 - a[1]) / (b[1] - a[1])
    corner = (a[0] + (b[0] - a[0]) * s, 15.0)
    main = [o[0], o[1], o[2], corner, o[5]]
    low = [o[0], o[1], o[2], corner, o[3], o[4], o[5]]
    annex = [(corner[0] - .16, 14.6), o[3], o[4], (o[5][0], 14.6)]
    top = g + 21.7
    prism(m, main, g - 1.8, top - .1, "bh-ashlar")
    prism(m, annex, g - 1.7, g + 12.3, "bh-ashlar")

    # Horizontal bands, mitred round the block: plinth, basement string, the Ionic entablature, then the upper storey's.
    band(m, o, .36, g - .4, g + .55, "bh-shade")
    band(m, o, .52, g + 4.35, g + 4.8)
    band(m, o, .78, g + 11.15, g + 11.62)
    band(m, o, .7, g + 11.6, g + 12.02)
    band(m, o, 1.12, g + 12.0, g + 12.48)
    band(m, annex, .2, g + 12.46, g + 12.9)
    band(m, main, .5, g + 12.47, g + 12.95)
    band(m, main, .78, g + 19.42, g + 19.92)
    band(m, main, .7, g + 19.9, g + 20.47)
    band(m, main, 1.2, g + 20.45, g + 21.08)
    band(m, main, .3, g + 21.05, top)
    band(m, main, -1.1, top - .05, top + .32, "bh-lead")                           # lead flat behind the balustrade
    band(m, annex, -.8, g + 12.85, g + 13.1, "bh-lead")

    kl, km, _ka = mitres(low), mitres(main), mitres(annex)
    # Lower walls: 0 Whitehall, 1 south, 2 east (main), 3 east (annex), 4 north (annex), 5 west (annex, the door), 6 stub.
    for i in range(len(low)):
        u, v = low[i], low[(i + 1) % len(low)]
        k0, k1 = kl[i], kl[(i + 1) % len(low)]
        with wall(m, u, v) as w:
            xa, xb = -w / 2, w / 2
            if i <= 2:
                n = 7 if i != 1 else 4
                xs = bays(xa, xb, n)
                basement(m, g, xa, xb, k0, k1, centres(xs, True), keys=i < 2)
                lower(m, g, xs, xa, xb, k0, k1, True, i == 0, i < 2)
            elif i in (3, 4):
                n = max(1, round(w / 4.6))
                cs = centres(bays(xa, xb, n), False)
                basement(m, g, xa, xb, k0, k1, cs, keys=False)
                lower(m, g, bays(xa, xb, n), xa, xb, k0, k1, False, False, i == 4)
                balustrade(m, g + 12.9, xa, xb, k0 if i == 4 else 0, k1, [], .62)
            else:
                basement(m, g, xa, xb, k0, k1, [], door=0.0 if i == 5 else None)
                lower(m, g, [], xa, xb, k0, k1, False, False)
                if i == 5:
                    balustrade(m, g + 12.9, xa, xb, k0, 0, [], .62)
    # Upper walls: 0 Whitehall, 1 south, 2 east, 3 north (above the annex), 4 stub.
    for i in range(len(main)):
        u, v = main[i], main[(i + 1) % len(main)]
        k0, k1 = km[i], km[(i + 1) % len(main)]
        with wall(m, u, v) as w:
            xa, xb = -w / 2, w / 2
            n = {0: 7, 1: 4, 2: 7, 3: 3}.get(i)
            if n:
                xs = bays(xa, xb, n)
                upper(m, g, xs, xa, xb, k0, k1, i == 0, i < 2)
                posts = xs
            else:
                frame(m, xa, xb, g + 12.75, g + 19.6, ka=k0, kb=k1)
                posts = []
            balustrade(m, top, xa, xb, k0, k1, posts, .5 if i < 2 else None)
            if i == 0:
                # The entablatures break forward over the centre three bays; modillions carry the main cornice.
                a, b = xs[2] - .7, xs[5] + .7
                for z0, z1, d in ((11.17, 11.585, 1.0), (11.605, 11.995, .95), (12.015, 12.46, 1.42),
                                  (19.44, 19.9, 1.0), (19.925, 20.445, .95), (20.465, 21.06, 1.5)):
                    m.box((a + b) / 2, -(d + .25) / 2, g + z0, b - a, d - .25, z1 - z0, "bh-portland")
                for j in range(int((w - 1.4) / .8)):
                    x = xa + .7 + .4 + j * .8
                    if not a - .2 < x < b + .2:
                        m.box(x, -.96, g + 20.3, .2, .5, .2, "bh-portland")
