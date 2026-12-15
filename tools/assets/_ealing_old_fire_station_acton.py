"""Acton's former fire station, 216 High Street, Acton, on the north side at the foot of Acton Hill (OSM osm-108646380).

Not on the National Heritage List; locally listed by the London Borough of Ealing (Acton Town Centre Conservation Area appraisal:
No 216, the locally listed social club and ex fire station "with its picturesque half-timbered gable", built 1899 and converted
to a social centre in the early 1990s). British History Online (VCH Middlesex 7, Acton: public services, node 15699): built 1899
on the north side of the High Street at the bottom of Acton hill, with a watch tower and a mortuary at the rear; replaced by
Gunnersbury Lane in 1939. Form and details from the look-only Geograph photograph 2766910 (Alan Murray-Rust, 2012, CC BY-SA 2.0;
not traced or measured): red brick with cream stone bands and dressings on a black plinth; a square hose tower at the west front
corner, plain brick to a jettied black-and-white close-studded timber top stage on brackets under a steep red-tile pyramid with
pale hips and an iron vane, a tall stack beside it; a stepped and shouldered stone-coped gable over a stone oriel on a corbel,
two round-arched glazed former engine doorways between stone pilasters; a corner door with a stone hood; a single-storey bay to
the east. The west wing and the yard wall in the photograph stand outside this footprint and are left out (the controller's ruling).

Heights from the EA 1 m LiDAR (ealing_survey.json and the DSM across the plan, over the ground at 20.95 m OD): the front range's
roof rises from the front eaves (DSM about 9.5 m over the ground 2 m in) to a ridge parallel to the street about 7 m back at
12.0 m; the tower is the DSM's peak (15.96 m over the ground, 3.5 m behind the west front corner); the rear west range is flat at
about 10.5 m, the rear middle range 7-8 m and the east strip 4.8 m. A 1 m DSM cell under-reads a pyramid's apex and misses the
vane, hence TOP. No inscription: none is cited. Built by ealing_landmarks.py.
"""
import math

NAME = "old-fire-station-acton"
INSCRIPTIONS = []   # neither the appraisal nor the photograph cites a carved or cast inscription
TOP = (38.85, "the iron finial and vane over the tower's pyramid (apex 37.85 m OD); the EA DSM's 1 m cells catch neither the vane "
              "nor the steep pyramid's apex (its peak cell reads 36.91 m), and the stage is set to clear the roof as in Geograph 2766910")
PALETTE = {"ofs-tile": "9c4a36", "ofs-brick": "a3442f"}

D = 11.0                 # the front range's depth behind the front wall
EAVES, RIDGE, REAR = 7.85, 12.0, 10.45   # over the ground: front wall top, ridge 7 m back, the rear eaves
GX = 3.95                # the gable bay's half width (the arches and the oriel); the east bay beyond it
TX0, TX1, TY0, TY1 = -8.15, -3.97, -.15, 4.05   # the tower's shaft: the whole west bay, from the street (front-wall coordinates;
                                                # proud of the front and west walls)
STAGE0, STAGE1 = 11.6, 14.0                     # the timber stage over the ground
APEX = 37.85                                    # the pyramid's apex, m OD
JET = .4                 # the stage's jetty


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, rod, slab_x, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    v0, v1, v2, v3, v4 = [tuple(q) for q in p["outline"]]
    L = math.dist(v2, v3)
    H = L / 2
    d = ((v3[0] - v2[0]) / L, (v3[1] - v2[1]) / L)
    n_in = (-d[1], d[0])                                                 # inward from the front

    def coping(xa, za, xb, zb, y0, y1, t=.2):
        """A stone coping along a gable slope from (xa, za) to (xb, zb), y0 to y1 deep."""
        k = math.hypot(xb - xa, zb - za)
        nx, nz = -(zb - za) / k, (xb - xa) / k
        if nz < 0:
            nx, nz = -nx, -nz
        sec = [(xa - nx * .05, za - nz * .05), (xb - nx * .05, zb - nz * .05), (xb + nx * t, zb + nz * t), (xa + nx * t, za + nz * t)]
        slab_y(m, sec, y0, y1, "portland")

    def lights(x, y, z, w, h, n, color="glass", trim="portland"):
        """A stone-mullioned window of n lights."""
        opening(m, x, y, z, w, h, color, trim=trim)
        for k in range(1, n):
            u = x - w / 2 + w * k / n
            box(m, u - .06, u + .06, y - .17, y - .03, z + .05, z + h - .05, trim)

    # ================= the front range, in the front wall's coordinates (x west to east, y inward) =================
    with wall(m, v2, v3):
        # walls to a gabled section under the roof, the roof's two slopes, its ridge
        slab_x(m, [(0, base), (D, base), (D, g + REAR - .05), (7.0, g + RIDGE - .15), (0, g + EAVES)], -H, 4.0, "ofs-brick")
        # (the front slope starts behind the tower's and the gable bay's fronts, its west verge inside the tower's west face)
        slab_x(m, [(-.1, g + 7.695), (7.05, g + 11.81), (7.05, g + RIDGE + .03), (-.1, g + 7.915)], -H - .12, 4.15, "ofs-tile")
        slab_x(m, [(6.95, g + 11.8), (D + .25, g + REAR - .22), (D + .25, g + REAR), (6.95, g + RIDGE + .02)], -H - .12, 4.15, "ofs-tile")
        box(m, -H - .14, 4.17, 6.88, 7.12, g + 11.9, g + RIDGE + .13, "granite")

        # ---- the gable bay: proud brick, a black plinth under stone pilasters, two arched engine doorways, entablature ----
        box(m, -GX, GX - .05, -.12, .55, base + .01, g + 8.6, "ofs-brick")
        for x0, x1 in ((-GX, -GX + .62), (-.38, .38), (GX - .67, GX - .05)):
            box(m, x0 - .03, x1 + .03, -.3, -.08, base + .02, g + .75, "black")
            box(m, x0, x1, -.27, -.1, g + .73, g + 4.37, "portland")
            box(m, x0 - .06, x1 + .06, -.34, -.09, g + 4.35, g + 4.62, "portland")
        for x in (-1.855, 1.855):
            r = 1.42
            spring = g + 4.42 - r
            opening(m, x, -.12, g - .03, 2 * r, 4.45, "glass", arch=10, trim="portland")
            box(m, x - r + .1, x + r - .1, -.22, -.15, spring - .07, spring + .07, "black")
            box(m, x - .05, x + .05, -.22, -.15, g, spring + r - .12, "black")
            for u in (-.72, .72):
                box(m, x + u - .04, x + u + .04, -.21, -.15, g, spring, "black")
            for a in (math.pi / 3, 2 * math.pi / 3):
                c = math.cos(a)
                rod(m, (x + .1 * c, -.185, spring + .1), (x + (r - .18) * c, -.185, spring + (r - .18) * math.sin(a)), .035, "black")
            box(m, x - .25, x + .25, -.4, -.1, g + 4.15, g + 4.62, "portland")              # the keystone
        box(m, -GX - .1, GX + .05, -.36, -.08, g + 4.6, g + 5.2, "portland")
        box(m, -GX - .14, GX + .09, -.44, -.06, g + 5.12, g + 5.3, "portland")
        # the oriel on its corbel: three lights in two tiers, a light each side, a stone cap
        box(m, -.4, .4, -.62, -.25, g + 5.0, g + 5.45, "portland")
        box(m, -.95, .95, -.58, -.11, g + 5.28, g + 5.5, "portland")
        box(m, -1.25, 1.25, -.72, -.09, g + 5.48, g + 5.68, "portland")
        box(m, -1.3, 1.3, -.75, -.1, g + 5.66, g + 9.3, "portland")
        for z in (g + 5.95, g + 7.65):
            for x in (-.8, 0, .8):
                opening(m, x, -.75, z, .58, 1.4, "glass", trim="portland")
        for a, b in (((1.3, -.75), (1.3, -.1)), ((-1.3, -.1), (-1.3, -.75))):
            with wall(m, a, b):
                for z in (g + 5.95, g + 7.65):
                    opening(m, 0, 0, z, .34, 1.4, "glass", trim="portland")
        box(m, -1.42, 1.42, -.88, -.08, g + 9.28, g + 9.5, "portland")
        # pilaster strips up the gable either side of the oriel; brick bands
        for s in (-1, 1):
            box(m, min(s * 1.45, s * 1.75), max(s * 1.45, s * 1.75), -.26, -.08, g + 5.28, g + 10.92, "portland")
            for z in (6.4, 7.6):
                box(m, min(s * 1.8, s * (GX - .02)), max(s * 1.8, s * (GX - .02)), -.17, -.08, g + z, g + z + .18, "portland")
        # the Dutch gable over the roof's front: curved brick shoulders under stone copings, a top stage, a pediment and ball finial
        slab_y(m, [(-1.8, g + 8.58), (1.8, g + 8.58), (1.8, g + 9.92), (-1.8, g + 9.92)], -.1, .55, "ofs-brick")
        box(m, -1.78, 1.78, -.12, .55, g + 9.9, g + 10.9, "ofs-brick")
        for s in (-1, 1):
            arc = [(s * (1.78 + 1.52 * math.cos(t)), g + 8.58 + 1.34 * math.sin(t)) for t in (k * math.pi / 10 for k in range(6))]
            slab_y(m, [(s * 1.78, g + 8.58)] + arc, -.1, .55, "ofs-brick")
            box(m, min(s * 3.2, s * (GX + .08)), max(s * 3.2, s * (GX + .08)), -.23, .64, g + 8.58, g + 8.8, "portland")
            for k, ((xa, za), (xb, zb)) in enumerate(zip(arc[:-1], arc[1:])):
                q = .012 * (k % 2)       # neighbouring coping stones' faces stand apart
                coping(xa, za + .02, xb, zb + .02, -.2 - q, .62 + q)
        opening(m, 0, -.12, g + 9.95, .62, .8, "glass", arch=6, trim="portland")
        box(m, -1.92, 1.92, -.24, .64, g + 10.88, g + 11.08, "portland")
        slab_y(m, [(-1.85, g + 11.06), (1.85, g + 11.06), (0, g + 11.55)], -.2, .6, "portland")
        box(m, -.22, .22, .0, .4, g + 11.4, g + 11.78, "portland")
        lathe(m, 0, .2, [(g + 11.76, .12), (g + 11.84, .22), (g + 12.0, .26), (g + 12.16, .22), (g + 12.24, .08)], "portland", 8)

        # ---- the tower bay: plinth, a corner door under a stone hood, stone-dressed windows, bands, quoins ----
        # (on the tower's street face, TY0)
        f = TY0
        for x0, x1 in ((TX0 - .04, -7.53), (-6.27, TX1 - .02)):           # the plinth and its stone cap, broken by the door
            box(m, x0, x1, f - .06, f + .02, base + .03, g + .7, "black")
            box(m, x0 - .02, x1, f - .1, f + .02, g + .68, g + .85, "portland")
        opening(m, -6.9, f, g - .15, 1.15, 2.65, "black", trim="portland")
        box(m, -7.75, -6.05, f - .32, f + .02, g + 2.55, g + 2.8, "portland")
        lights(-6.9, f, g + 3.3, 1.5, 1.0, 3)
        lights(-6.9, f, g + 5.2, 1.3, 1.65, 2)
        opening(m, -5.0, f, g + .95, .75, 2.0, "glass", trim="portland")
        opening(m, -5.0, f, g + 5.3, .75, 1.5, "glass", trim="portland")
        lights((TX0 + TX1) / 2, f, g + 8.3, 1.3, 1.5, 2)
        for k in range(7):
            z = g + 1.0 + k * .55
            if not (2.6 < z - g < 3.1):
                box(m, TX0 - .04, TX0 + (.55 if k % 2 else .32), f - .04, f + .02, z, z + .3, "portland")

        # ---- the east bay's front (the single-storey strip, 0.1 m back): plinth, door, window, band, coping ----
        y = .1
        for x0, x1 in ((GX - .12, 4.4), (5.6, H - .02)):
            box(m, x0, x1, y - .06, y + .02, base + .03, g + .7, "black")
        opening(m, 5.0, y, g - .05, 1.1, 2.5, "black", trim="portland")
        lights(6.9, y, g + 1.0, 1.4, 1.7, 2)
        box(m, GX - .12, H - .02, y - .06, y + .02, g + 2.95, g + 3.1, "portland")

        # ---- the hose tower: a brick shaft, bands, brackets, the timber stage, the tiled pyramid, the vane ----
        box(m, TX0, TX1, TY0, TY1, base + .02, g + STAGE0 + .05, "ofs-brick")
        for z0, z1 in ((4.75, 4.95), (7.5, 7.68)):
            box(m, TX0 - .05, TX1 + .05, TY0 - .05, TY1 + .05, g + z0, g + z1, "portland")
        box(m, TX0 - .1, TX1 + .1, TY0 - .1, TY1 + .1, g + 10.75, g + 10.93, "portland")
        sx0, sx1, sy0, sy1 = TX0 - JET, TX1 + JET, TY0 - JET, TY1 + JET
        box(m, sx0, sx1, sy0, sy1, g + STAGE0, g + STAGE1, "black")
        for x in (TX0 + .5, (TX0 + TX1) / 2, TX1 - .5):
            for y0, y1 in ((TY0 + .05, sy0 + .08), (TY1 - .05, sy1 - .08)):
                rod(m, (x, y0, g + 10.95), (x, y1, g + STAGE0 + .05), .07, "black")
        for xx, x1 in ((TX0 + .05, sx0 + .08), (TX1 - .05, sx1 - .08)):
            for yy in (TY0 + .6, (TY0 + TY1) / 2, TY1 - .6):
                rod(m, (xx, yy, g + 10.95), (x1, yy, g + STAGE0 + .05), .07, "black")
        ring = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
        z0, z1 = g + STAGE0, g + STAGE1
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            q = .015 * (1 + i % 2)       # rails stand 1.5 or 3 cm past the stage box, alternately, so no two share a plane
            with wall(m, a, b) as w:
                half = w / 2
                box(m, -half + .1, half - .1, -.03, .015, z0 + .35, z1 - .3, "white")
                box(m, -half - .02, half + .02, -.09, .01, z0 - q, z0 + .35 + q, "black")
                box(m, -half - .02, half + .02, -.09, .01, z1 - .3 - q, z1 + q, "black")
                box(m, -half + .02, half - .02, -.075, .01, z0 + 1.06 - q, z0 + 1.16 + q, "black")
                box(m, -.68, .68, -.05, .005, z0 + 1.17, z1 - .5, "glass")         # the backs differ: no shared planes
                box(m, -.05, .05, -.07, .012, z0 + 1.15, z1 - .48, "black")
                box(m, -.72, .72, -.075, .025, z1 - .52, z1 - .4, "black")
                n = int((w - .3) / .42)
                for k in range(n + 1):
                    u = -half + .15 + (w - .3) * k / n
                    if abs(u) < .8:
                        box(m, u - .06, u + .06, -.065, .008, z0 + .33, z0 + 1.07, "black")
                    else:
                        box(m, u - .06, u + .06, -.065, .008, z0 + .33, z1 - .28, "black")
        cx, cy = (TX0 + TX1) / 2, (TY0 + TY1) / 2
        apex, top = APEX, TOP[0]
        e = [(sx0 - .22, sy0 - .22), (sx1 + .22, sy0 - .22), (sx1 + .22, sy1 + .22), (sx0 - .22, sy1 + .22)]
        solid(m, [[(x, y, z1 - .2) for x, y in e], [(x, y, z1 - .02) for x, y in e],
                  [(cx + (x - cx) * .03, cy + (y - cy) * .03, apex - .05) for x, y in e]], "ofs-tile")
        for x, y in e:
            rod(m, (x, y, z1 - .02), (x + (cx - x) * .9, y + (cy - y) * .9, z1 - .02 + (apex - z1) * .9), .06, "granite")
        lathe(m, cx, cy, [(apex - .3, .2), (apex + .05, .17), (apex + .12, .07), (top, .05)], "iron", 4)
        lathe(m, cx, cy, [(apex + .22, .03), (apex + .28, .15), (apex + .48, .15), (apex + .54, .03)], "iron", 4)
        box(m, cx - .45, cx + .45, cy - .03, cy + .03, apex + .58, apex + .64, "iron")
        box(m, cx - .03, cx + .03, cy - .45, cy + .45, apex + .66, apex + .72, "iron")
        box(m, cx - .62, cx + .55, cy - .025, cy + .025, top - .2, top - .12, "iron")
        box(m, cx + .3, cx + .6, cy - .035, cy + .035, top - .34, top - .02, "iron")

        # ---- chimneys: the tall stack behind the tower on the west wall, one east of the gable ----
        for x0, x1, y0, y1, top in ((-H + .05, -H + 1.0, 6.3, 7.3, 14.4), (2.55, 3.45, 5.2, 6.1, 14.45)):
            box(m, x0, x1, y0, y1, g + 9.0, g + top, "ofs-brick")
            box(m, x0 - .1, x1 + .1, y0 - .1, y1 + .1, g + top - .55, g + top - .4, "portland")
            box(m, x0 - .08, x1 + .08, y0 - .08, y1 + .08, g + top - .02, g + top + .12, "portland")
            for u in (.3, .7):
                lathe(m, x0 + (x1 - x0) * u, (y0 + y1) / 2, [(g + top + .1, .14), (g + top + .55, .12)], "clay", 8)

        # ---- the west face (toward the yard): windows in the range and the tower, the tower's bands carried round ----
        with wall(m, (-H, D), (-H, 0)):
            for ly in (7.9, 9.9):
                for z, h in ((1.2, 1.7), (4.9, 1.8)):
                    opening(m, 5.5 - ly, 0, g + z, .95, h, "glass", trim="portland")
            box(m, -5.5, 5.5 - .02, -.07, .01, base + .03, g + .7, "black")
            yt = TX0 + H
            for z, h in ((1.0, 1.8), (5.3, 1.6), (8.3, 1.4)):
                opening(m, 5.5 - (TY0 + TY1) / 2, yt, g + z, .8, h, "glass", trim="portland")
        # the east gable end over the strip
        with wall(m, (4.0, 0), (4.0, D)):
            for x in (-2.5, 2.0):
                opening(m, x, 0, g + 5.6, .9, 1.5, "glass", trim="portland")

    # ================= the ranges behind and the east strip, in the survey frame =================
    def on_front(x, k):
        """The point at frame x on the front line moved k metres in."""
        px, py = v3[0] + n_in[0] * k, v3[1] + n_in[1] * k
        t = (x - px) / d[0]
        return (x, py + d[1] * t)

    def on_edge(a, b, x=None, y=None):
        t = (x - a[0]) / (b[0] - a[0]) if x is not None else (y - a[1]) / (b[1] - a[1])
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))

    v3i = (v3[0] + n_in[0] * .1, v3[1] + n_in[1] * .1)
    strip = [v3i, v4, (on_edge(v4, v0, x=-3.4)[0], on_edge(v4, v0, x=-3.4)[1] + .08), on_front(-3.4, .1)]
    west = [v0, v1, (on_edge(v1, v2, y=-.6)[0] - .08, -.6), (4.5, -.6)]
    middle = [on_edge(v4, v0, x=-4.0), on_edge(v0, v1, x=4.3), (4.8, -.8), (-4.0, -.9)]
    for i, (ring, top) in enumerate(((strip, 4.8), (west, 10.4), (middle, 7.6))):
        prism(m, ring, base + .01 * (i + 1), g + top, "ofs-brick")
        prism(m, offset(ring, [-.06] * 4), g + top - .15, g + top + .08, "slate")       # flat roofs behind a dark coping
        if ring is not strip:          # the strip's front carries its own plinth, broken by its door
            prism(m, offset(ring, [-.08] * 4), base + .005 * (i + 1), g + .65, "black")

    with wall(m, west[1], west[2]):                  # the rear west range toward the yard
        for x in (-1.3, 1.2):
            for z, h in ((1.2, 1.7), (4.6, 1.7), (7.9, 1.6)):
                opening(m, x, 0, g + z, .95, h, "glass", trim="portland")
    with wall(m, west[0], west[1]):
        for z, h in ((1.2, 1.7), (4.6, 1.7), (7.9, 1.6)):
            opening(m, 0, 0, g + z, .95, h, "glass", trim="portland")
    with wall(m, strip[0], strip[1]):                # the strip's east side, toward the neighbour's yard
        for x in (-6.5, -1.5, 3.5):
            opening(m, x, 0, g + 1.3, 1.0, 1.6, "glass", trim="portland")
    return m
