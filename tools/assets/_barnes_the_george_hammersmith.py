"""The George, No. 28 Hammersmith Broadway (Grade II, Historic England list entry 1358573; OSM way 972442641).

The list entry: 1911 by Parr and Kates; white faience and stucco; four storeys plus a roof storey; a symmetrical three-bay front; the
ground floor modernised; on the first floor an arched centre bay between three-light mullioned windows; shallow bow windows to the
outer bays of the second and third floors; Ionic pilasters between the bays; a modillion cornice and balustrade; a clock in the
central pediment. Proportions from the list entry and look-only photographs (Wikimedia Commons "The George, Hammersmith Broadway
W6.jpg" and "George, Hammersmith Broadway, London W6.jpg", not traced or measured); heights from barnes_survey.json (EA 1 m LiDAR).
The DSM over the plan: the front row at 24.5-25 m OD (the balustrade), the roof storey 25-27 behind it, 28-28.7 at the middle
(the pediment's apex and finial), 29.5 on the west party wall (a chimney stack: the survey's top), the rear third (frame y < -3.5)
a lower wing at 10-14 m OD. The survey's "eaves" (23.96, its 60th percentile) lands on the roof storey, so the cornice is set from
the front row: its top at ground + 17.6 under a 1.2 m balustrade. No pub or hostel name: the fascia board is blank. Built by
barnes_landmarks.py.
"""
import math

NAME = "the-george-hammersmith"
INSCRIPTIONS = []   # the list entry cites no inscription; the clock face needs none; a pub or hostel name is never lettered
PALETTE = {"george-faience": "ece7dc", "george-trim": "f8f5ed", "george-render": "cdc4b4"}

G = 5.5              # the façade's datum: the pavement's DTM at the front corners (5.48-5.59); the survey's ground is the plan median
BACK = -3.5          # the full-height block's back (frame y); behind it the lower rear wing
WING = 13.6          # the rear wing's flat roof, m OD (the DSM: 10-14)
ROOF = 26.6          # the roof storey's flat top, m OD (the DSM: 25-27)
BAYS = 5.1           # the outer bays' centres either side of the middle
PILASTERS = (-7.55, -2.65, 2.65, 7.55)


def offset(ring, ds):
    """A convex counter-clockwise ring with edge i (ring[i] to ring[i + 1]) moved ds[i] metres inward (negative: outward)."""
    lines = []
    for (x1, y1), (x2, y2), d in zip(ring, ring[1:] + ring[:1], ds):
        length = math.hypot(x2 - x1, y2 - y1)
        tx, ty = (x2 - x1) / length, (y2 - y1) / length
        lines.append(((x1 - ty * d, y1 + tx * d), (tx, ty)))
    out = []
    for ((px, py), (rx, ry)), ((qx, qy), (sx, sy)) in zip(lines[-1:] + lines[:-1], lines):
        u = ((qx - px) * sy - (qy - py) * sx) / (rx * sy - ry * sx)
        out.append((px + rx * u, py + ry * u))
    return out


def build(p):
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, rod, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = G, p["ground_min"] - .25
    ring = [tuple(q) for q in p["outline"]]               # front (0), west party wall (1), rear (2), east (3)
    main = clip(ring, lambda q: q[1] - BACK)              # front, west, the cut at BACK, east
    a, b, c, d = ring

    def across(p0, p1, y):
        t = (y - p0[1]) / (p1[1] - p0[1])
        return p0[0] + (p1[0] - p0[0]) * t

    # The body: the faience block to the cornice, the lower rear wing, the slated roof storey set back behind the balustrade
    solid(m, [[(x, y, z) for x, y in main] for z in (base, g + 17.5)], "george-faience")
    y0 = BACK + .3                                        # the wing runs 0.3 m into the block, its sides 5 cm inside the block's
    wing = [(across(b, c, y0) + .05, y0), (c[0] + .05, c[1]), (d[0] - .05, d[1]), (across(d, a, y0) - .05, y0)]
    solid(m, [[(x, y, z) for x, y in wing] for z in (base, WING)], "george-render")
    roof = [offset(main, [.9, .15, .15, .15]), offset(main, [2.4, 1.2, 1.2, 1.2])]
    solid(m, [[(x, y, z) for x, y in r] for r, z in zip(roof, (g + 17.45, ROOF))], "slate")

    def mullioned(x, z, w, h, lights, transom=None):
        opening(m, x, 0, z, w, h, "glass", trim="george-trim")
        for k in range(1, lights):
            u = x - w / 2 + w * k / lights
            box(m, u - .06, u + .06, -.12, -.03, z + .12, z + h - .12, "george-trim")
        if transom:
            box(m, x - w / 2 + .14, x + w / 2 - .14, -.13, -.04, transom - .05, transom + .05, "george-trim")

    def bow(x, z0, z1):
        """A shallow bow over two floors: faience bands at the sills and the floor between, glass between, a cornice on top."""
        s = (-1, -.5, 0, .5, 1)

        def plan(half, depth, back=.1):
            return [(x + half * t, -depth * (1 - t * t)) for t in s] + [(x + half, back), (x - half, back)]

        mid = (z0 + z1) / 2
        for lo, hi in ((z0 - .1, z0 + .45), (mid - .4, mid + .4), (z1 - .5, z1 - .05)):
            solid(m, [[(u, v, z) for u, v in plan(1.8, .55)] for z in (lo, hi)], "george-faience")
        for lo, hi in ((z0 + .4, mid - .35), (mid + .35, z1 - .45)):
            solid(m, [[(u, v, z) for u, v in plan(1.74, .49, .08)] for z in (lo, hi)], "glass")
        solid(m, [[(u, v, z) for u, v in plan(1.98, .72, .13)] for z in (z1 - .1, z1 + .18)], "george-trim")
        for t in (-.5, .5):
            u, v = x + 1.8 * t, -.55 * (1 - t * t)
            box(m, u - .07, u + .07, v - .02, v + .12, z0 + .3, z1 - .3, "george-trim")

    with wall(m, a, b) as w:
        half = w / 2
        # Ground floor: the modern pub front between faience piers, under a blank fascia
        box(m, -7.25, 7.25, -.1, .12, base + .02, g + 3.4, "wine")
        for x in PILASTERS:
            box(m, x - .35, x + .35, -.28, .06, base + .03, g + 4.6, "george-trim")
            box(m, x - .42, x + .42, -.4, .07, g + 3.95, g + 4.65, "george-trim")                 # the consoles under the string
        for x in (-BAYS + .55, BAYS - .55):
            opening(m, x, -.1, g + .6, 2.9, 2.55, "glass", trim="wine")
        for x in (-BAYS - 1.5, BAYS + 1.5):
            opening(m, x, -.1, g + .05, 1.0, 2.85, "black", trim="wine")
        for x in (-1.1, 1.1):
            opening(m, x, -.1, g + .6, 1.85, 2.55, "glass", trim="wine")
        box(m, -7.2, 7.2, -.38, 0, g + 3.3, g + 4.3, "gold")                                     # the fascia: a blank board
        box(m, -7.1, 7.1, -.44, -.3, g + 3.4, g + 4.2, "wine")
        for x in (-2.65, 2.65):                                                                   # bracket lamps on the middle piers
            box(m, x - .05, x + .05, -.75, -.25, g + 3.05, g + 3.15, "iron")
            lathe(m, x, -.75, [(g + 2.75, .1), (g + 2.95, .2), (g + 3.2, .16), (g + 3.3, .05)], "light", 6)
        box(m, -half - .02, half + .02, -.32, .08, g + 4.55, g + 5.0, "george-trim")             # string courses
        box(m, -half - .02, half + .02, -.3, .09, g + 9.0, g + 9.4, "george-trim")

        # Ionic pilasters between and at the ends of the bays, floors 1-3
        for x in PILASTERS:
            box(m, x - .38, x + .38, -.28, .10, g + 4.95, g + 5.35, "george-trim")
            box(m, x - .28, x + .28, -.22, .11, g + 5.3, g + 16.0, "george-faience")
            box(m, x - .42, x + .42, -.32, .12, g + 15.95, g + 16.3, "george-trim")
            for k in (-1, 1):                                                                    # the volutes
                box(m, x + k * .36 - .1, x + k * .36 + .1, -.36, -.2, g + 15.8, g + 16.05, "george-trim")

        # First floor: the arched centre between three-light mullioned windows
        opening(m, 0, 0, g + 5.4, 3.4, 3.45, "glass", arch=10, trim="george-trim")
        for u in (-.57, .57):
            box(m, u - .06, u + .06, -.12, -.03, g + 5.55, g + 7.1, "george-trim")
        box(m, -1.55, 1.55, -.13, -.04, g + 7.05, g + 7.15, "george-trim")
        box(m, -.06, .06, -.12, -.03, g + 7.1, g + 8.55, "george-trim")
        box(m, -.28, .28, -.4, .13, g + 8.55, g + 9.45, "george-trim")                         # the keystone
        for x in (-BAYS, BAYS):
            mullioned(x, g + 5.65, 3.4, 2.75, 3, g + 7.55)
            box(m, x - 1.95, x + 1.95, -.4, .13, g + 8.55, g + 8.75, "george-trim")             # the hood

        # Second and third floors: the bows outside, a three-light window and a pedimented window in the middle
        for x in (-BAYS, BAYS):
            bow(x, g + 9.4, g + 15.6)
        mullioned(0, g + 9.95, 2.4, 2.2, 3)
        box(m, -1.5, 1.5, -.45, .14, g + 12.25, g + 12.5, "george-trim")
        opening(m, 0, 0, g + 13.0, 1.6, 2.2, "glass", trim="george-trim")
        slab_y(m, [(-1.15, g + 15.3), (1.15, g + 15.3), (0, g + 15.95)], -.4, .15, "george-trim")
        box(m, -1.15, 1.15, -.38, .16, g + 15.2, g + 15.35, "george-trim")

        # The entablature: architrave, frieze, the modillion cornice
        box(m, -half - .02, half + .02, -.3, .17, g + 16.2, g + 16.45, "george-trim")
        box(m, -half - .1, half + .1, -.8, .4, g + 16.9, g + 17.6, "george-trim")
        n = 31
        for k in range(n):
            u = -half + .25 + (2 * half - .5) * k / (n - 1)
            box(m, u - .08, u + .08, -.62, .18, g + 16.68, g + 16.95, "george-trim")

        # The balustrade over the outer bays, the pedimented attic over the middle with its clock
        for s in (-1, 1):
            lo, hi = 3.55, half - .05
            box(m, s * lo, s * hi, -.3, .15, g + 17.55, g + 17.75, "george-trim")
            box(m, s * lo, s * hi, -.33, .18, g + 18.6, g + 18.8, "george-trim")
            for k in range(12):
                u = s * (lo + .25 + (hi - lo - .5) * k / 11)
                box(m, u - .07, u + .07, -.2, .05, g + 17.7, g + 18.65, "george-faience")
            for u in (5.75, half - .25):
                box(m, s * u - .22, s * u + .22, -.36, .2, g + 17.52, g + 18.95, "george-trim")
            x = s * 3.25                                                                         # the pedestals and their balls
            box(m, x - .35, x + .35, -.5, .2, g + 17.5, g + 19.9, "george-trim")
            box(m, x - .43, x + .43, -.58, .28, g + 19.85, g + 20.1, "george-trim")
            lathe(m, x, -.15, [(g + 20.05, .14), (g + 20.25, .3), (g + 20.5, .3), (g + 20.75, .12)], "george-trim", 8)
        apex = g + 22.4
        box(m, -2.95, 2.95, -.45, 1.3, g + 17.3, g + 19.4, "george-faience")
        slab_y(m, [(-2.95, g + 19.35), (2.95, g + 19.35), (0, apex)], -.35, 1.25, "george-faience")
        box(m, -3.2, 3.2, -.62, .22, g + 19.3, g + 19.55, "george-trim")
        for s in (-1, 1):
            rod(m, (s * 3.2, -.42, g + 19.35), (s * .02, -.42, apex + .22), .17, "george-trim")
        box(m, -.32, .32, -.55, .25, apex - .2, apex + .55, "george-trim")
        lathe(m, 0, -.15, [(apex + .5, .12), (apex + .7, .25), (apex + .95, .22), (apex + 1.2, .06)], "george-trim", 8)
        zc, r = g + 20.5, .7                                                                    # the clock
        rod(m, (0, -.25, zc), (0, -.46, zc), r * 1.22, "george-trim", 16)
        rod(m, (0, -.4, zc), (0, -.52, zc), r, "white", 16)
        for k in range(12):
            t = k * math.pi / 6
            box(m, r * .82 * math.sin(t) - .035, r * .82 * math.sin(t) + .035, -.55, -.5,
                zc + r * .82 * math.cos(t) - .06, zc + r * .82 * math.cos(t) + .06, "black")
        rod(m, (0, -.55, zc), (-.3, -.55, zc + .18), .035, "black")
        rod(m, (0, -.56, zc), (.06, -.56, zc + .5), .03, "black")

        # The roof storey's dormers over the outer bays
        for x in (-BAYS, BAYS):
            box(m, x - .8, x + .8, .95, 2.7, g + 17.4, g + 20.1, "george-trim")
            opening(m, x, .95, g + 18.15, 1.0, 1.6, "glass", trim="george-trim")
            box(m, x - .92, x + .92, .82, 2.75, g + 20.05, g + 20.3, "slate")

    with wall(m, main[2], main[3]) as w:                                                      # the block's back over the wing
        for x in (-4.5, -1.5, 1.5, 4.5):
            for z in (WING + 1.2, WING + 4.6):
                opening(m, x, 0, z, 1.1, 1.9, "glass", trim="george-render")

    # Chimney stacks on the party walls: the west one is the DSM's 29.5 m top
    for cx, cy, top in ((across(b, c, 3.0) + .75, 3.0, p["top"] - .05), (d[0] - .7, 4.5, p["top"] - 1.1)):
        box(m, cx - .55, cx + .55, cy - 1.0, cy + 1.0, G + 17.4, top - .25, "george-render")
        box(m, cx - .65, cx + .65, cy - 1.1, cy + 1.1, top - .3, top - .1, "george-render")
        for dy in (-.5, 0, .5):
            lathe(m, cx, cy + dy, [(top - .15, .13), (top + .05, .11)], "clay", 6)
    return m
