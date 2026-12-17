"""Chiswick Park Underground station, Bollo Lane at Acton Lane (Grade II, Historic England list entry 1358798: the station,
including two platforms with canopies and shelters and shops to either side of the ticket hall; OSM osm-285295097).

The list entry: 1931-33 by Charles Holden for the London Underground, brick and exposed concrete. A tall semicircular ticket hall with
lower single-storey shops to left and right; three broad square-headed entrances in the centre; the hall lit by broad glazed
panels between narrow brick piers; a concrete frieze with the words "Chiswick Park Station" in the original sans serif capitals under
a projecting concrete cornice; a tower to the left; two platforms with cantilevered concrete canopies. Built here: the red-brick
drum on the street (a dark ground storey of brick piers, entrances and two shopfronts under a blue enamel band and a thin concrete
ledge; five tall windows of small panes in green-painted frames between brick piers; the concrete frieze, lettered, and the
projecting flat cornice slab), the flat-roofed brick body behind it, the tall square brick tower with its set-back upper shaft and
stone band, the low shop wings either side (the east one in front of the tower, the west one facing Acton Lane), and up on the
embankment four tracks between the two platforms, each under a concrete canopy cantilevered on curved ribs from a rendered back
wall (bare platforms with a parapet beyond the canopies). The OSM outline includes both platforms and the embankment: they are kept
at their real height (ballast at 13.0 m OD, platforms at 14.1, canopies to 17.8), the embankment's faces walled down to the lowest
ground. Left off: the roundel and the station-name boards on the tower and the blue fascia lettering (operator signs, a trademark),
the shops' signs (brands).

Heights from the EA 1 m LiDAR (albert_hall_survey.json and the DSM/DTM across the plan): the street at the hall 8.4-8.9 m OD (8.6
taken); the drum's cornice and the hall's body at 18.0, the shop wings at 11.7, the tower's top 27.79 (the survey's top: a 3 by 4 m
block of 27-28 m cells, the tower, not a tree), so no TOP; the ballast and the embankment's top at 13.0, the platforms 14-15, the
canopies 17.8-18; the ground falls to 6.2 at the embankment's north foot and the bridge abutment by Acton Lane. The drum's centre
and radius (about 10.5 m) and the tower's plan from the DSM; the platform edges and the curve of the tracks fitted to the DSM's
platform and canopy cells (the track bed is 15.6 m between the platform edges at the east end, narrowing west where the line
curves). Proportions (storeys, window bays and panes, the tower's step and band) from look-only Wikimedia Commons photographs:
Chiswick_Park_stn_building.JPG, Chiswick_Park_station.jpg, Chiswick_Park_station_2025-08-15.jpg, Chiswick_Park_Tube_Station_
(Southwest_View_-_01).jpg, Chiswick_Park_tower_2024-05-08.jpg, Chiswick_Park_tube_station_2008-05-21.jpg,
Chiswick_Park_station_platforms_2025-08-15.jpg, Chiswick_Park_stn_westbound_look_east.JPG, Chiswick_Park_stn_eastbound_look_west.JPG,
View_of_Chiswick_Park_tube_station_from_Bollo_Lane_-_geograph.org.uk_-_5771334.jpg and Chiswick_Park_Station_-_geograph.org.uk_-_7436369.jpg
(not traced or measured). Built by albert_hall_landmarks.py.
"""
import math

NAME = "chiswick-park-station"
INSCRIPTIONS = [("CHISWICK PARK STATION",
                 "Historic England list entry 1358798: a concrete frieze with the words 'Chiswick Park Station' in original sans serif "
                 "capital letters; cast on the drum's frieze in the Commons photographs Chiswick_Park_stn_building.JPG and "
                 "Chiswick_Park_station.jpg")]
PALETTE = {"cps-brick": "b25a3c", "cps-wall": "8d5a45", "cps-concrete": "cfc6b4", "cps-concrete-dark": "5f584e", "cps-bank": "6d6b3f",
           "cps-canopy": "b3ab9e", "cps-render": "bcb5a8", "cps-frame": "3d7a68", "cps-glass": "9eaaa8", "cps-blue": "2d3f8f",
           "cps-dark": "2b2826", "cps-stone": "d3ccbb", "cps-fascia": "3b4a44", "cps-paving": "b9b1a6", "cps-platform": "8c8682",
           "cps-white": "e3ded4", "cps-yellow": "d9b13a", "cps-ballast": "8a7f78", "cps-sleeper": "4d4440", "cps-rail": "6a625e"}

C = (-17.5, 16.0)            # the drum's centre (DSM)
G = 8.6                      # the street at the hall, m OD (DTM 8.4-8.9)
TRACK, PLAT, CANOPY = 13.0, 14.1, 17.8
TOWER = (-4.5, 17.0)         # the tower's centre (DSM: 27-28 m cells over -6..-3, 15..19)
REAR = [(-28.0, -1.0), (-7.0, 6.0), (-7.0, 16.2), (-28.0, 16.2)]   # the hall's body behind the drum, its back along the platform


def axis(x):
    """The middle of the four tracks (y at x), fitted to the DSM's platform edges and canopies; it curves north to the west."""
    return -2.629 + .2943 * x - .00096 * x * x


def half_gap(x):
    """Half the track bed between the platform edges: 7.8 m in the east, narrowing to 6.6 m west of the hall."""
    return 7.8 - 1.2 * min(1.0, max(0.0, (-10.0 - x) / 20.0))


def polar(r, t):
    return C[0] + r * math.cos(math.radians(t)), C[1] + r * math.sin(math.radians(t))


def ray_hit(o, d, poly):
    """The distance along the ray o + t d to the first crossing of poly's boundary (None if none)."""
    best = None
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        ex, ey = x2 - x1, y2 - y1
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = ((x1 - o[0]) * ey - (y1 - o[1]) * ex) / den
        s = ((x1 - o[0]) * d[1] - (y1 - o[1]) * d[0]) / den
        if t > 1e-6 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return best


def track_frame(x):
    """The axis point at x, the unit tangent along the tracks and the unit normal toward the street (+y)."""
    k = .2943 - .00192 * x
    n = math.hypot(1, k)
    t = (1 / n, k / n)
    return (x, axis(x)), t, (-t[1], t[0])


def railway(v):
    """The outline without the hall and its shop wings: the embankment, the platforms and the tracks."""
    w = v[1][0] + (v[0][0] - v[1][0]) * (-1.0 - v[1][1]) / (v[0][1] - v[1][1])    # the west edge at y = -1
    return v[1:15] + [(-7.0, v[14][1]), REAR[1], REAR[0], (w, -1.0)]


def build(p):
    from _barnes_sun_inn_barnes import offset
    from _lettering import inscription
    from civic import opening, wall
    from city_landmarks import box, inside, newell, obox, prism, solid
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .2
    v = [tuple(q) for q in p["outline"]]
    rail = railway(v)
    west = [rail[-1], REAR[0], (-28.0, 16.0), v[0]]                      # the west shop wing, facing Acton Lane
    yf = lambda x: v[15][1] + (x - v[15][0]) * (v[16][1] - v[15][1]) / (v[16][0] - v[15][0])
    east = [v[14], v[15], (-11.5, yf(-11.5)), (-11.5, v[14][1])]         # the east shop wing, in front of the tower

    def sweep(sections, color, sheen=False):
        """A solid through cross-sections along a path, turned outward by its first step."""
        mid = lambda r: [sum(q[i] for q in r) / len(r) for i in range(3)]
        a, b, n = mid(sections[0]), mid(sections[1]), newell(sections[0])
        if sum(n[i] * (b[i] - a[i]) for i in range(3)) < 0:
            sections = [s[::-1] for s in sections]
        m.profile(sections, color, sheen)

    def band(t0, t1, r0, r1, z0, z1, color, sheen=False):
        """A curved band round the drum from angle t0 to t1 (degrees: 0 is +x, 90 the street), radii r0 to r1."""
        n = max(1, math.ceil((t1 - t0) / 5 - 1e-9))
        sweep([[(*polar(r, t0 + (t1 - t0) * i / n), z) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))] for i in range(n + 1)],
              color, sheen)

    def drum(r, z0, z1, color, back):
        """The drum's plan at radius r: the semicircle closed back into the hall's body, back metres behind its diameter."""
        prism(m, [polar(r, 5 * i) for i in range(37)] + [(C[0] - r, C[1] - back), (C[0] + r, C[1] - back)], z0, z1, color)

    # ---- the embankment, walled down to the lowest ground, the ballast on top ----
    n = len(rail)
    sides = ["cps-wall"] + ["cps-bank"] * 8 + ["cps-wall"] * (n - 9)   # the abutment by Acton Lane and the hall in brick
    m.profile([[(x, y, base) for x, y in rail], [(x, y, TRACK) for x, y in rail]], ["cps-wall"] + sides + ["cps-ballast"])

    # ---- the hall: the dark ground storey of piers, entrances and shopfronts; the blue band and the ledge ----
    drum(10.2, base + .01, G + 3.0, "cps-dark", .4)
    openings = [(22, 42, "shop"), (52, 74, "door"), (80, 100, "door"), (106, 128, "door"), (138, 158, "shop")]
    edges_ = [0.4] + [a for o in openings for a in o[:2]] + [179.6]
    for t0, t1 in zip(edges_[::2], edges_[1::2]):
        band(t0, t1, 10.1, 10.62, base + .015, G + 2.68, "cps-brick")
    for t0, t1, kind in openings:
        if kind == "shop":
            band(t0 + .3, t1 - .3, 10.1, 10.42, base + .025, G + .55, "cps-brick")
            band(t0 + .6, t1 - .6, 10.1, 10.32, G + .5, G + 2.5, "cps-glass", sheen=True)
            for t in (t0 + 7, t1 - 7):
                obox(m, *polar(10.33, t), .04, .06, G + .45, G + 2.55, math.radians(t + 90), "cps-fascia")
        else:
            band(t0 + .6, t1 - .6, 9.9, 10.26, base + .035, G + .06, "cps-paving")    # the entrance's threshold
    band(0, 180, 10.15, 10.68, G + 2.62, G + 3.1, "cps-blue")
    band(.8, 179.2, 10.3, 11.05, G + 3.06, G + 3.38, "cps-concrete")
    # the pavement round the drum to the outline (its corners down to the DTM: 8.85, 8.91, 8.83, 8.67 m OD)
    pave = [(v[16], 8.85), (v[17], 8.91), (v[18], 8.83), (v[0], 8.67)]
    secs = []
    for (x, y), z in pave:
        t = math.degrees(math.atan2(y - C[1], x - C[0]))
        secs.append([(*polar(10.15, t), base + .045), (x, y, base + .045), (x, y, z + .03), (*polar(10.15, t), z + .03)])
    sweep(secs, "cps-paving")

    # ---- the drum: brick with five tall windows of small panes, the lettered frieze, the cornice slab ----
    drum(10.45, G + 2.95, G + 8.1, "cps-brick", .8)
    wz0, wz1 = G + 3.75, G + 7.9
    for (t0, t1), cols in (((24, 40), 3), ((49.5, 72.5), 5), ((77.5, 102.5), 5), ((107.5, 130.5), 5), ((140, 156), 3)):
        band(t0, t1, 10.3, 10.5, wz0, wz1 + .04, "cps-glass", sheen=True)
        band(t0 - .5, t1 + .5, 10.3, 10.72, wz0 - .17, wz0 + .01, "cps-concrete")      # the sill
        for k in range(cols + 1):
            t = t0 + (t1 - t0) * k / cols
            obox(m, *polar(10.49, t), .045, .07, wz0 - .05, wz1, math.radians(t + 90), "cps-frame")
        for k in range(11):
            z = wz0 + .05 + (wz1 - wz0 - .1) * k / 10
            band(t0 + .12, t1 - .12, 10.4, 10.555, z - .045, z + .045, "cps-frame")
    drum(10.55, G + 7.95, G + 9.05, "cps-concrete", .25)
    drum(11.3, G + 9.0, G + 9.4, "cps-concrete", .5)
    letters = KitMesh()
    inscription(letters, INSCRIPTIONS[0][0], 9.0, 0, G + 8.5, "cps-concrete-dark", font="sans", cap=.46)
    wrapped = []
    for x, y, z in letters.verts:                    # turned to face the street, then wrapped round the frieze
        t = math.pi / 2 + x / 10.55
        wrapped.append((C[0] + (10.55 - y) * math.cos(t), C[1] + (10.55 - y) * math.sin(t), z))
    m.add(wrapped, letters.faces, [c for c, _ in letters.finishes])

    # ---- the hall's body behind the drum ----
    prism(m, REAR, base + .005, G + 8.95, "cps-brick")
    prism(m, offset(REAR, [-.06] * 4), G + 8.9, G + 9.15, "cps-concrete")
    for y in (5.5, 9.5, 13.0):                                     # tall windows over the west wing's roof
        box(m, -28.08, -27.9, y - .55, y + .55, G + 4.2, G + 7.6, "cps-glass", sheen=True)
        box(m, -28.12, -27.9, y - .65, y + .65, G + 4.05, G + 4.2, "cps-concrete")

    # ---- the tower: a wide lower shaft, the set-back upper shaft, a stone band, a concrete coping ----
    tx, ty = TOWER
    top = p["top"]
    box(m, tx - 2.05, tx + 2.05, ty - 2.05, ty + 2.05, base, top - 2.7, "cps-brick")
    box(m, tx - 1.9, tx + 1.9, ty - 1.9, ty + 1.9, top - 2.85, top - .15, "cps-brick")
    box(m, tx - 1.98, tx + 1.98, ty - 1.98, ty + 1.98, top - 2.6, top - 1.3, "cps-stone")    # sits on the step
    box(m, tx - 1.97, tx + 1.97, ty - 1.97, ty + 1.97, top - .2, top, "cps-concrete")
    box(m, tx - 2.1, tx + 2.1, ty - 2.1, ty + 2.1, top - 2.8, top - 2.65, "cps-concrete")     # the step's weathering

    # ---- the shop wings: brick, a concrete coping, shopfronts; the blue band carried along the east wing ----
    for ring, d in ((east, .02), (west, .03)):
        prism(m, ring, base + d, G + 3.12, "cps-brick")
        prism(m, offset(ring, [-.08] * 4), G + 3.08, G + 3.4, "cps-concrete")
    with wall(m, east[1], east[2]) as w:
        box(m, -w / 2 - .02, w / 2 - .3, -.06, .05, G + 2.62, G + 3.1, "cps-blue")
        for x, width in ((-2.6, 3.4), (1.2, 2.6), (3.6, 1.3)):
            z = 8.25 + (.45 if width > 2 else .02)
            opening(m, x, 0, z, width, G + 2.45 - z, "cps-glass" if width > 2 else "cps-dark", trim="cps-fascia")
    with wall(m, west[3], west[0]) as w:
        for k, x in enumerate((-7.6, -2.9, 1.8, 6.5)):
            g = 8.67 - .67 * (x + w / 2) / w                         # the DTM along Acton Lane: 8.67 falling to 8.0
            box(m, x - 2.1, x + 2.1, -.07, .05, G + 2.3, G + 2.95, "cps-fascia")
            opening(m, x - .3, 0, g + .45, 3.0, G + 2.2 - g - .45, "cps-glass", trim="cps-fascia")
            opening(m, x + 1.6, 0, g + .02, 1.0, G + 2.2 - g - .02, "cps-dark", trim="cps-fascia")

    # ---- the platforms, their canopies and parapets, the four tracks ----
    def span(fn, lo=-60.0, hi=70.0):
        """The longest run of x (along the tracks) over which fn(x) is inside the railway's outline, its ends bisected."""
        xs = [lo + .5 * i for i in range(int((hi - lo) / .5) + 1)]
        ok = [inside(fn(x), rail) for x in xs]
        runs, start, prev = [], None, None
        for x, good in zip(xs + [None], ok + [False]):
            if good and start is None:
                start = x
            elif not good and start is not None:
                runs.append((start, prev))
                start = None
            prev = x
        a, b = max(runs, key=lambda r: r[1] - r[0])
        out = []
        for good, bad in ((a, a - .5), (b, b + .5)):
            for _ in range(24):
                mid = (good + bad) / 2
                good, bad = (mid, bad) if inside(fn(mid), rail) else (good, mid)
            out.append(good)
        return out[0] + .05, out[1] - .05                             # clear of the outline's end walls

    def stations(x0, x1, step):
        k0, k1 = math.floor(x0 / step) + 1, math.ceil(x1 / step) - 1
        return [x0] + [k * step for k in range(k0, k1 + 1) if x0 + .6 < k * step < x1 - .6] + [x1]

    def platform(side, canopy):
        """side +1: the street (south) platform, -1 the north one. Edge F, back B (on the outline) and u (edge to back) at x."""
        def at(x):
            a, t, s = track_frame(x)
            u = (side * s[0], side * s[1])
            hg = half_gap(x)
            d = ray_hit(a, u, rail)
            w = min(max((d or 99) - hg, 2.0), 8.0)
            f = (a[0] + hg * u[0], a[1] + hg * u[1])
            return f, (f[0] + w * u[0], f[1] + w * u[1]), u, t
        x0, x1 = span(lambda x: at(x)[0])
        xs = stations(x0, x1, 3.0)
        pts = [at(x) for x in xs]
        mv = lambda q, u, d, z: (q[0] + d * u[0], q[1] + d * u[1], z)
        trim = lambda run: [at(run[0] + .03)] + [at(x) for x in run[1:-1]] + [at(run[-1] - .03)]   # end caps off the slab's
        sweep([[mv(f, u, 0, TRACK - .1), mv(b, u, -.05, TRACK - .1), mv(b, u, -.05, PLAT), mv(f, u, 0, PLAT)] for f, b, u, t in pts],
              "cps-platform")
        for d0, d1, color in ((-.02, .3, "cps-white"), (.45, .6, "cps-yellow")):
            sweep([[mv(f, u, d0, PLAT - .06), mv(f, u, d1, PLAT - .06), mv(f, u, d1, PLAT + .012), mv(f, u, d0, PLAT + .012)]
                   for f, b, u, t in trim(xs)], color)
        c0, c1 = max(canopy[0], x0), min(canopy[1], x1)
        inner = [x for x in xs if c0 < x < c1]
        roofed = [at(x) for x in [c0] + inner + [c1]]
        sweep([[mv(b, u, -.03, TRACK - .05), mv(b, u, -.36, TRACK - .05), mv(b, u, -.36, CANOPY - .3), mv(b, u, -.03, CANOPY - .3)]
               for f, b, u, t in trim([c0] + inner + [c1])], "cps-render")
        sweep([[mv(b, u, 0, CANOPY - .45), mv(f, u, .9, CANOPY - .22), mv(f, u, .9, CANOPY), mv(b, u, 0, CANOPY)]
               for f, b, u, t in roofed], "cps-canopy")
        rib = [(-.05, PLAT - .05), (.4, PLAT - .05), (.4, PLAT + 1.9), (.9, PLAT + 2.75), (1.7, CANOPY - .32), (2.4, CANOPY - .28),
               (-.05, CANOPY - .25)]
        for x in inner:
            f, b, u, t = at(x)
            k = min(1.0, max(.25, (math.dist(f, b) - 1.46) / 2.4))        # a narrow platform's ribs reach less far
            solid(m, [[(b[0] - (.36 + d * k) * u[0] + o * t[0], b[1] - (.36 + d * k) * u[1] + o * t[1], z) for d, z in rib]
                      for o in (-.15, .15)], "cps-canopy")
            solid(m, [[(b[0] + d * u[0] + o * t[0], b[1] + d * u[1] + o * t[1], z) for d, o in ((-.1, -.2), (.06, -.2), (.06, .2), (-.1, .2))]
                      for z in (TRACK - .5, CANOPY - .4)], "cps-canopy")       # a pilaster on the wall's outer face
        for lo, hi in ((x0, c0), (c1, x1)):                          # a parapet along the bare platform's back
            if hi - lo > 1.0:
                bare = trim([lo] + [x for x in xs if lo < x < hi] + [hi])
                sweep([[mv(b, u, -.03, TRACK - .05), mv(b, u, -.28, TRACK - .05), mv(b, u, -.28, PLAT + 1.05),
                        mv(b, u, -.03, PLAT + 1.05)] for f, b, u, t in bare], "cps-render")

    platform(1, (-24.0, 52.5))
    platform(-1, (-14.0, 70.0))

    for c in (-6.1, -2.15, 2.15, 6.1):                                # track centres from the axis
        for o0, o1, z0, z1, color in ((-1.25, 1.25, TRACK - .04, TRACK + .07, "cps-sleeper"),
                                      (-.755, -.685, TRACK + .05, TRACK + .2, "cps-rail"),
                                      (.685, .755, TRACK + .05, TRACK + .2, "cps-rail")):
            def pt(x, o, z):
                a, t, s = track_frame(x)
                o += c * (half_gap(x) / 7.8 - 1)                        # the tracks close up with the bed
                return a[0] + o * s[0], a[1] + o * s[1], z
            x0, x1 = span(lambda x: pt(x, c + o0, 0)[:2])
            x0b, x1b = span(lambda x: pt(x, c + o1, 0)[:2])
            x0, x1 = max(x0, x0b), min(x1, x1b)
            sweep([[pt(x, c + o0, z0), pt(x, c + o1, z0), pt(x, c + o1, z1), pt(x, c + o0, z1)] for x in stations(x0, x1, 6.0)],
                  color)
    return m
