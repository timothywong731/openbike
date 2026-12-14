"""7-44 Royal Crescent, Holland Park, W11: the west quadrant of the crescent (Grade II*, Historic England list entry 1265914; OSM
osm-790740428, with its two round-ended corner houses osm-790740430 and osm-790740427). Also the shared builder of the east quadrant,
_ealing_royal_crescent_east.py (1-6 Royal Crescent, II*, 1226300).

Royal Crescent, laid out by Robert Cantwell in 1839 and built in 1846: two stucco quadrants facing each other across the crescent
garden, north of Holland Park Avenue. The list entries: three storeys, attic and basement, stucco, houses each two windows wide; a
rusticated ground floor; porches of fluted Doric columns with a triglyph frieze, steps up; iron railings over the porches, carried
along a stone-based first-floor balcony; dentilled cornices; round towers at the ends of the crescent, with inset round towers above
the attic. Proportions and colours from look-only Wikimedia Commons photographs (not traced or measured):
7-44_Royal_Crescent,_Notting_Hill,_October_2021.jpg (the curved front, porches, balcony, cornice, stacks) and
Royal_Crescent_-_51365480919.jpg (a corner house: the full-height bow, the balcony carried round it, the balustrade and the inset drum).

Heights from the EA 1 m LiDAR across the plan (ealing_survey.json): the street before the houses at 7.3-7.4 m OD, the basement areas
1.8 m under it (the survey's ground, 5.55); the front edge of the roof at 21.7-22.0 m OD (the cornice and blocking course, about
street + 14.6), the roof rising behind it to 22.5-23.8 (a low slated attic slope with dormers, then flat); the closet wings behind at
15-18; the corner houses' attics at 24-25 and their drums at 25.3 (west) and 26.2 (east); the survey's top (26.02, 26.41) is the
chimney pots. The survey's eaves (22.15, 23.45) is the 60th percentile of the roof, not the cornice.

The model: the main body swept along the OSM front (the concave curve facing the garden), the closet wings behind as one lower block
on the OSM rear; the corner houses on their own OSM footprints with the bow fitted to OSM's arc. The front's mouldings (the rusticated
courses, the balcony and its railing, the sill band, the cornice and blocking course, the area kerb and railings) are swept along the
whole front and carried round the bows. Each house (the front divided into houses about 6 m wide): a porch with two columns, an
entablature and railings on top, steps over the area; a ground-floor window; French windows to the balcony under cornice heads; second
and third floor windows; a dormer; a stack with pots on each party wall. No lettering. Built by ealing_landmarks.py.
"""
import math

NAME = "royal-crescent"
INSCRIPTIONS = []   # the list entries cite no inscription

# The quadrant's site facts beyond the survey (frame coordinates; heights metres OD, read from the DSM and DTM as the docstring says)
WEST = {
    "front": 12,          # the outline's first 12 points are the front (south end to north end)
    "street": 7.3,        # the pavement before the houses
    "roof": 23.1,         # the flat roof behind the attic slope
    "drum": 25.3,         # the corner drums' tops
    "depth": 8.6,         # the main body behind the front (the outline's rear is never nearer than 9.1)
    "pavilions": [
        # osm-790740430, the south corner house toward Holland Park Avenue: its footprint, the indices of its bow's arc, and the
        # front's line before the terrace (its flank over the lower neighbour on the avenue, its bow, its straight front)
        {"foot": [(23.01, 51.81), (28.45, 51.44), (28.33, 63.23), (26.93, 64.27), (26.0, 64.66), (24.52, 64.64), (23.32, 63.74),
                  (22.69, 62.33), (22.6, 60.93), (23.13, 59.9), (24.03, 59.37)], "arc": (2, 10), "side": "before", "extra": [(28.45, 51.44)]},
        # osm-790740427, the north corner house at the gap between the quadrants: its bow, then its side wall
        {"foot": [(-48.32, -28.29), (-49.32, -27.59), (-50.61, -27.41), (-51.98, -27.61), (-53.03, -28.72), (-53.35, -30.23),
                  (-52.42, -31.74), (-53.22, -31.98), (-51.76, -42.44), (-47.38, -41.71), (-47.07, -43.01), (-45.06, -42.52)],
         "arc": (1, 6), "side": "after", "extra": [(-51.76, -42.44)]},
    ],
}

HOUSE = 6.0           # a house's width along the front, about (two windows)
N_ARC = 7             # facets of a fitted bow


def _unit(x, y):
    d = math.hypot(x, y)
    return x / d, y / d


def _fit_arc(pts):
    """Centre, radius and the unwrapped angles of the points of an arc (a least-squares circle)."""
    n = len(pts)
    sx, sy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    # the circle through the points about their centroid (Kasa's fit, solved by hand for 3 unknowns)
    u = [(x - sx, y - sy) for x, y in pts]
    suu = sum(a * a for a, _ in u); svv = sum(b * b for _, b in u); suv = sum(a * b for a, b in u)
    suuu = sum(a ** 3 for a, _ in u); svvv = sum(b ** 3 for _, b in u)
    suvv = sum(a * b * b for a, b in u); svuu = sum(b * a * a for a, b in u)
    det = suu * svv - suv * suv
    uc = ((suuu + suvv) / 2 * svv - (svvv + svuu) / 2 * suv) / det
    vc = ((svvv + svuu) / 2 * suu - (suuu + suvv) / 2 * suv) / det
    c = (sx + uc, sy + vc)
    r = math.sqrt(uc * uc + vc * vc + (suu + svv) / n)
    angles = [math.atan2(y - c[1], x - c[0]) for x, y in pts]
    for i in range(1, n):
        while angles[i] - angles[i - 1] > math.pi:
            angles[i] -= math.tau
        while angles[i] - angles[i - 1] < -math.pi:
            angles[i] += math.tau
    return c, r, angles


def _miter(pts, ends=None):
    """Outward offset vectors at a counter-clockwise outline's open run of points (outward: right of the run), scaled so a point
    moved u along one stands u off each neighbouring edge. ends: unit directions the run's first and last offsets keep to (an end
    wall's line), else square to the end edge."""
    normals = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        tx, ty = _unit(x2 - x1, y2 - y1)
        normals.append((ty, -tx))
    out = []
    for i in range(len(pts)):
        if 0 < i < len(pts) - 1:
            a, b = normals[i - 1], normals[i]
            bx, by = _unit(a[0] + b[0], a[1] + b[1])
            k = min(3.0, 1 / max(.33, bx * b[0] + by * b[1]))
            out.append((bx * k, by * k))
        else:
            n = normals[0] if i == 0 else normals[-1]
            e = ends[0 if i == 0 else 1] if ends else None
            if e is None:
                out.append(n)
            else:
                k = 1 / (e[0] * n[0] + e[1] * n[1])
                out.append((e[0] * k, e[1] * k))
    return out


class Line:
    """A run of points along walls with their outward offsets: sweeps along it, and local frames at arc lengths along it."""

    def __init__(self, pts, offsets):
        self.pts, self.off = pts, offsets
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.dist(a, b))
        self.length = self.cum[-1]

    def sweep(self, m, section, colors, s0=None, s1=None):
        """A section [(u outward, z)] swept along the line (or along s0..s1 of it, square ends); colors: one or one per edge."""
        if s0 is None:
            run = list(zip(self.pts, self.off))
        else:
            run = [self.frame(s0, True)]
            run += [(p, o) for p, o, s in zip(self.pts, self.off, self.cum) if s0 + .01 < s < s1 - .01]
            run.append(self.frame(s1, True))
        rings = [[(p[0] + u * o[0], p[1] + u * o[1], z) for u, z in section] for p, o in run]
        n = len(section)
        nx = ny = nz = 0.0
        ring = rings[0]
        for (x1, y1, z1), (x2, y2, z2) in zip(ring, ring[1:] + ring[:1]):
            nx += (y1 - y2) * (z1 + z2); ny += (z1 - z2) * (x1 + x2); nz += (x1 - x2) * (y1 + y2)
        d = (run[1][0][0] - run[0][0][0], run[1][0][1] - run[0][0][1])
        if nx * d[0] + ny * d[1] < 0:
            rings = rings[::-1]
        edges = [colors] * n if isinstance(colors, str) else list(colors)
        m.profile(rings, [edges[0]] + edges * (len(rings) - 1) + [edges[0]])

    def frame(self, s, offset=False):
        """The point at arc length s and the outward normal of its edge; offset: as (point, normal) for a sweep's end."""
        j = 0
        while j < len(self.pts) - 2 and self.cum[j + 1] <= s:
            j += 1
        (x1, y1), (x2, y2) = self.pts[j], self.pts[j + 1]
        t = (s - self.cum[j]) / (self.cum[j + 1] - self.cum[j])
        tx, ty = _unit(x2 - x1, y2 - y1)
        p = (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
        return (p, (ty, -tx)) if offset else (p, (tx, ty))


class _At:
    """Model in a local frame (x along the wall, -y outward, z up) at a point with the wall's tangent, as civic.wall."""

    def __init__(self, m, p, t):
        self.m, self.p, self.t = m, p, t

    def __enter__(self):
        self.start = len(self.m.verts)

    def __exit__(self, *exc):
        (px, py), (tx, ty) = self.p, self.t
        nx, ny = ty, -tx
        self.m.verts[self.start:] = [(px + tx * x - nx * y, py + ty * x - ny * y, z) for x, y, z in self.m.verts[self.start:]]


def crescent(p, spec):
    from city_landmarks import box, lathe, prism, scaled
    from civic import opening
    from urban import KitMesh

    m = KitMesh()
    S, R, D, top = spec["street"], spec["roof"], spec["depth"], p["top"]
    base = p["ground_min"] - .25
    ring = [tuple(q) for q in p["outline"]]
    nf = spec["front"]
    front = ring[:nf]
    cx = sum(x for x, _ in ring) / len(ring); cy = sum(y for _, y in ring) / len(ring)

    # ---- the main body along the front, its offsets along the end walls; the closet wings behind ----
    e0 = _unit(ring[-1][0] - front[0][0], ring[-1][1] - front[0][1])
    e1 = _unit(ring[nf][0] - front[-1][0], ring[nf][1] - front[-1][1])
    body = Line(front, _miter(front, ((-e0[0], -e0[1]), (-e1[0], -e1[1]))))
    body.sweep(m, [(-D, base), (0, base), (0, S + 14.4), (-.5, S + 14.4), (-2.6, R), (-D, R)],
               ["cream", "cream", "slate", "slate", "slate", "cream"])
    back = [(q[0] - D * o[0], q[1] - D * o[1]) for q, o in zip(front, body.off)]
    prism(m, back + ring[nf:], base + .02, S + 9.3, "cream")

    # ---- the corner houses: their footprints with the bow fitted to OSM's arc; the line of the whole front ----
    def near_terrace(q):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            ax, ay = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((q[0] - a[0]) * ax + (q[1] - a[1]) * ay) / (ax * ax + ay * ay)))
            if math.dist(q, (a[0] + ax * t, a[1] + ay * t)) < .05:
                return True
        return False

    before, after, bows, arcs = [], [], [], []
    for pav in spec["pavilions"]:
        foot, (i0, i1) = pav["foot"], pav["arc"]
        c, r, ang = _fit_arc(foot[i0:i1 + 1])
        arc = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a))
               for a in (ang[0] + (ang[-1] - ang[0]) * k / N_ARC for k in range(N_ARC + 1))]
        plan = []
        for x, y in foot[:i0] + arc + foot[i1 + 1:]:
            if near_terrace((x, y)):                     # into the terrace a little: no shared wall
                ux, uy = _unit(cx - x, cy - y)
                x, y = x + .12 * ux, y + .12 * uy
            plan.append((x, y))
        bows.append((c, r, (ang[0] + ang[-1]) / 2, plan))
        if pav["side"] == "before":
            arcs.append(len(pav["extra"]))
            before = pav["extra"] + arc
        else:
            after = arc + pav["extra"]
    if after:
        arcs.append(len(before) + nf)
    arcs = [range(i, i + N_ARC) for i in arcs]                  # the line's segments on a bow
    line_pts = before + front + after
    for i, j in ((0, 1), (-1, -2)):                             # the line's ends a little short of the corners: no cap on a wall
        (x, y), (x2, y2) = line_pts[i], line_pts[j]
        ux, uy = _unit(x2 - x, y2 - y)
        line_pts[i] = (x + .05 * ux, y + .05 * uy)
    deco = Line(line_pts, _miter(line_pts))
    s_front = deco.cum[len(before)]

    # ---- the corner houses' bodies, attics and drums ----
    for c, r, mid, plan in bows:
        prism(m, plan, base - .05, S + 14.6, "cream")
        prism(m, scaled(plan, .8), S + 14.45, R + .8, "slate")
        rd = r - 1.0
        lathe(m, c[0], c[1], [(S + 14.5, rd), (spec["drum"] - .5, rd)], "cream", 12)
        lathe(m, c[0], c[1], [(spec["drum"] - .55, rd + .2), (spec["drum"] - .32, rd + .2)], "white", 12)
        lathe(m, c[0], c[1], [(spec["drum"] - .36, rd * .95), (spec["drum"], rd * .4)], "slate", 12)
        ap = rd * math.cos(math.pi / 12)
        k0 = round(mid / (math.pi / 6))
        for k in (k0 - 2, k0, k0 + 2):
            a = k * math.pi / 6
            with _At(m, (c[0] + ap * math.cos(a), c[1] + ap * math.sin(a)), (-math.sin(a), math.cos(a))):
                opening(m, 0, 0, S + 15.4, .6, 1.0, "glass", trim="white")

    # ---- the front's mouldings along the whole line, round the bows ----
    for k in range(4):                                                     # the rusticated ground floor's courses
        z = S + .62 + k * .87
        deco.sweep(m, [(-.1, z), (.05, z), (.05, z + .75), (-.1, z + .75)], "cream")
    deco.sweep(m, [(-.1, S + 4.12), (.95, S + 4.12), (.95, S + 4.38), (-.1, S + 4.38)], "white")
    deco.sweep(m, [(-.1, S + 8.0), (.07, S + 8.0), (.07, S + 8.14), (-.1, S + 8.14)], "white")
    deco.sweep(m, [(-.2, S + 13.45), (.1, S + 13.45), (.22, S + 13.65), (.6, S + 13.8), (.6, S + 14.08), (.1, S + 14.08),
                   (.1, S + 14.55), (-.2, S + 14.55)], "white")
    deco.sweep(m, [(2.3, base + .05), (2.55, base + .05), (2.55, S + .35), (2.3, S + .35)], "stone")
    for seg in arcs:                                                       # the balustrades on the bows
        a, b = deco.cum[seg[0]], deco.cum[seg[-1] + 1]
        deco.sweep(m, [(-.3, S + 14.5), (0, S + 14.5), (0, S + 15.35), (-.3, S + 15.35)], "white", a + .1, b - .1)

    # ---- the houses along the terrace ----
    n = max(1, round(body.length / HOUSE))       # 19 houses a quadrant: the front's length over a two-window house's ~6 m
    w = body.length / n
    doors = [s_front + (k + .5) * w - w / 4 for k in range(n)]
    gaps_balcony = [(d - 1.14, d + 1.14) for d in doors]
    gaps_area = [(d - .85, d + .85) for d in doors]

    def at(s):
        q, t = deco.frame(s)
        return _At(m, q, t)

    def windows(s, upper_only=False, arched=False):
        with at(s):
            if not upper_only:
                opening(m, 0, -.05, S + 1.3, 1.05, 2.1, "glass", arch=4 if arched else 0, trim="white")
            opening(m, 0, 0, S + 4.42, 1.1, 2.75, "glass", trim="white")
            box(m, -.78, .78, -.3, .05, S + 7.25, S + 7.48, "white")
            opening(m, 0, 0, S + 8.35, 1.05, 2.0, "glass", trim="white")
            opening(m, 0, 0, S + 11.3, 1.0, 1.6, "glass", trim="white")

    for k in range(n):
        mid = s_front + (k + .5) * w
        d = doors[k]
        windows(mid + w / 4)
        windows(d, upper_only=True)
        with at(d):                                                        # the porch, its steps and its railings
            box(m, -1.25, 1.25, -2.35, .3, base + .1, S + .55, "stone")
            box(m, -.75, .75, -3.25, -2.28, S - .15, S + .18, "stone")
            box(m, -.72, .72, -2.9, -2.25, S - .12, S + .37, "stone")
            opening(m, 0, -.05, S + .57, 1.05, 2.55, "black", trim="white")
            for x in (-.8, .8):
                lathe(m, x, -1.95, [(S + .5, .17), (S + 3.35, .15), (S + 3.6, .24)], "white", 5)
            box(m, -1.1, 1.1, -2.25, .3, S + 3.55, S + 4.25, "white")
            for x in (-.8, .8):                                            # the frieze's triglyphs over the columns
                box(m, x - .13, x + .13, -2.3, -2.2, S + 3.7, S + 4.12, "limestone")
            box(m, -1.22, 1.22, -2.37, .35, S + 4.2, S + 4.44, "white")
            box(m, -1.15, 1.15, -2.25, -2.19, S + 4.41, S + 4.56, "iron")            # the porch top's rails, open as the balcony's
            box(m, -1.15, 1.15, -2.26, -2.18, S + 5.24, S + 5.34, "iron")
            for x in (-1.14, 1.14):
                box(m, x - .03, x + .03, -2.22, -.84, S + 5.22, S + 5.31, "iron")
        with at(mid):                                                      # the dormer in the attic slope
            box(m, -.7, .7, .7, 2.5, S + 14.3, R - .15, "cream")
            box(m, -.8, .8, .6, 2.6, R - .2, R - .08, "slate")
            opening(m, 0, .7, S + 14.68, .75, min(.8, R - S - 15.05), "glass", trim="white")
        if k:                                                              # the stack on the party wall
            with at(s_front + k * w):
                box(m, -.4, .4, D - 3.0, D - .6, R - .4, top - .48, "sand")
                for y in (D - 2.3, D - 1.3):
                    lathe(m, 0, y, [(top - .52, .13), (top, .11)], "clay", 4)

    # ---- the railings, broken at the porches and their steps ----
    def runs(gaps):
        s = .1
        for a, b in gaps + [(deco.length - .1, deco.length)]:
            if a - s > .3:
                yield s, a
            s = b

    for a, b in runs(gaps_balcony):                                       # rails and thin bars: the balcony reads open
        deco.sweep(m, [(.86, S + 4.36), (.9, S + 4.36), (.9, S + 4.5), (.86, S + 4.5)], "iron", a, b)
        deco.sweep(m, [(.85, S + 5.2), (.91, S + 5.2), (.91, S + 5.3), (.85, S + 5.3)], "iron", a, b)
        bars = int((b - a) / 1.3)
        for i in range(bars):
            s = a + (b - a) * (i + .5) / bars
            if any(abs(s - c) < .15 + .9 * math.sqrt(max(0, o[0] ** 2 + o[1] ** 2 - 1)) for c, o in zip(deco.cum, deco.off)):
                continue                                                   # clear of the rails' mitred corners (wider at sharper turns)
            with at(s):
                lathe(m, 0, -.88, [(S + 4.45, .03), (S + 5.25, .03)], "iron", 3)
    for a, b in runs(gaps_area):
        deco.sweep(m, [(2.4, S + .3), (2.44, S + .3), (2.44, S + 1.2), (2.4, S + 1.2)], "iron", a, b)

    # ---- the corner houses' windows: on the bows' facets and along their straight walls ----
    for j in range(len(deco.pts) - 1):
        a, b = deco.cum[j], deco.cum[j + 1]
        if len(before) <= j < len(before) + nf - 1:
            continue                                                       # the terrace's own
        bow = [seg for seg in arcs if j in seg]
        if bow:
            if (j - bow[0][0]) % 2 == 1:
                windows((a + b) / 2, arched=True)
        elif b - a >= 3:
            k = int((b - a - 1) / 3)
            for i in range(k):
                windows(a + (b - a) * (i + .5) / k)
    return m


def build(p):
    return crescent(p, WEST)
