"""The George and Dragon public house and No. 185, High Street, Acton (Grade II, Historic England list entry 1358766; OSM osm-1066503791).

The list entry: two builds under one listing. The pub (left from the street, the east part): later C18, three storeys, three
windows wide, sashes, a brick front with an Edwardian pub front across the ground floor. No. 185 (right, the west part): a C17
timber-framed house refronted in stucco, two storeys and two bays under a slate roof, a carriage entrance and a modern shop on the
ground floor; jettying and C18 sashes at the rear. The NHLE point (TQ 20030 80122) falls on the party wall, 5.9 m west of the
outline's middle, 0.9 m inside No. 185. Look-only photographs (Wikimedia Commons, CC BY-SA 4.0, not traced or measured): "The George and Dragon and
Number 185, Acton High Street (01).jpg" and "(02).jpg" (Doyle of London, 2025), "George & Dragon - Acton.jpg" (MattB-503, 2017),
"George and Dragon, Acton 2025-08-29.jpg" (Ewan Munro). They show the pub's yellow-brown stock brick, two sash windows a floor
either side of a blind middle bay under plain flat brick heads, a black downpipe at the east end, a parapet with the slate
roof just showing behind it, a tall four-pot stack about 2.4 m in from the pub's west end and a slimmer one on the east wall, a near-black pub front of five bays (three doors, a square and
an arched window) under a fascia and cornice; and No. 185 white-rendered with its first floor jettied over the ground floor, one
wide flat-topped oriel over a panelled apron, the slate roof pitched to the street, the carriage doors under the oriel and a shop
to the west.

Heights from ealing_survey.json and the EA 1 m DSM across the plan (the survey's eaves, 29.49, is its 60th percentile and falls on
the low rear): the pub's parapet at 32.7-33.0 m OD (DSM 9.2-9.6 over the ground at the front), its hipped roof to about 33.7;
No. 185's front eaves at about 31.3 (DSM 8.1-8.3 on the front row), its ridge at about 33.5 some 4 m back; a single-storey back
range behind both (DSM 2.5-5.7) and a two-storey rear wing along the east boundary, its ridge at about 30.5 (DSM 7.0-7.5 on a line
5-6 m in from the boundary). The pub's front is about as wide as it is tall in photographs (02) and 2017 (0.94-1.02),
so the party wall is set 10.1 m from the east end (SPLIT); the DSM's 34.5 spike at frame (-5.5, 11), which would put the big
stack 1 m further west than the photographs show it, is left unexplained and the stack follows the photographs. Its pots stand
about 0.5 m over the survey's top. No pub or brewery name: the hanging sign and the fascias are blank. Built by ealing_landmarks.py.
"""
NAME = "george-and-dragon-acton"
INSCRIPTIONS = []   # the list entry cites no inscription; the pub and brewery names on the fascia and sign are trade names
PALETTE = {"gd-stock": "8f6a45", "gd-stock-dark": "6e5038", "gd-pub-line": "a89c74", "gd-render": "ece6d8", "gd-slate": "6a6a70", "gd-pub": "26302a",
           "gd-joinery": "3c4236", "gd-door": "2f3a2f", "gd-flat": "5a5656", "gd-sign": "e9dfc4"}

SPLIT = -5.0          # the party wall between the pub (east) and No. 185 (west), across the survey frame (photographs)
BACK = 5.0            # the front ranges' rear wall (DSM: No. 185's rear slope ends about here; the pub's block is as deep)
PARAPET = 9.5         # the pub's parapet over the ground (DSM front row 9.2-9.6)
PUB_RIDGE = 9.95      # its low hipped roof, a sliver over the parapet from the street
N_EAVES = 8.0         # No. 185's front eaves (DSM front row 8.1-8.3)
N_RIDGE = 10.3        # its ridge, about 4 m behind the front (DSM 9.8-10.3)
N_RIDGE_Y = 11.0
JETTY = 3.8           # No. 185's jettied first floor, over its recessed ground floor
WING = (1.8, 9.6)     # the rear wing between these distances in from the east boundary (DSM)


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, clip, lathe, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    v = [tuple(q) for q in p["outline"]]

    def front_y(x):
        (x0, y0), (x1, y1) = v[0], v[1]
        return y0 + (x - x0) * (y1 - y0) / (x1 - x0)

    def at_y(a, b, y):
        t = (y - a[1]) / (b[1] - a[1])
        return a[0] + t * (b[0] - a[0]), y

    # ---- the plan: the pub's block, No. 185's range, the back range behind both, the rear wing and the low back buildings ----
    pub = [v[0], (SPLIT, front_y(SPLIT)), (SPLIT, BACK), at_y(v[5], v[0], BACK)]
    n185 = [(SPLIT + .05, front_y(SPLIT + .05)), v[1], at_y(v[1], v[2], BACK), (SPLIT + .05, BACK)]
    back = offset([at_y(v[1], v[2], BACK + .05), v[2], v[5], at_y(v[5], v[0], BACK + .05)], [.03, 0, .03, 0])
    rear = offset([v[2], v[3], v[4], v[5]], [.03, 0, .03, -.05])
    (ax, ay), (bx, by) = v[4], v[5]
    ln = ((bx - ax) ** 2 + (by - ay) ** 2) ** .5

    def inward(q):   # distance in from the east boundary (v4 to v5)
        return ((bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax)) / ln

    wing = clip(clip(rear, lambda q: WING[1] - inward(q)), lambda q: inward(q) - WING[0])
    yard_w = clip(rear, lambda q: inward(q) - (WING[1] - .05))
    yard_e = clip(rear, lambda q: WING[0] + .05 - inward(q))

    # ---- the pub: stock brick to a stone-coped parapet on the street, a low hipped slate roof behind it ----
    prism(m, pub, base, g + PARAPET - .5, "gd-stock")   # the parapet and coping are on the street front below
    solid(m, [[(x, y, g + PARAPET - .54) for x, y in offset(pub, [.28, -.15, -.15, -.15])],
              [(x, y, g + PUB_RIDGE) for x, y in offset(pub, [4.55, 2.8, 4.55, 2.8])]], "gd-slate")

    def sash(x, z, w, h, head="gd-stock-dark", sill="portland"):
        """A white six-over-six sash nearly flush in the wall, under a flat brick head (none in render), on a sill."""
        opening(m, x, .03, z, w, h, "glass", trim="white")
        a = w / 2 - .12
        for k in (-1, 1):
            box(m, x + k * a / 3 - .02, x + k * a / 3 + .02, -.05, -.02, z + .1, z + h - .1, "white")
        for k in (1, 2, 3):
            box(m, x - a, x + a, -.055, -.025, z + h * k / 4 - .02, z + h * k / 4 + .02, "white")
        if head:
            box(m, x - w / 2 - .12, x + w / 2 + .12, -.03, .05, z + h + .01, z + h + .32, head)
        box(m, x - w / 2 - .08, x + w / 2 + .08, -.15, .06, z - .1, z - .005, sill)

    with wall(m, pub[0], pub[1]) as w:
        half = w / 2
        k = half / 5.28   # the bay layout below is set out for a 10.56 m front and scaled to this one
        box(m, -half + .03, half - .03, -.02, .3, g + PARAPET - .52, g + PARAPET + .02, "gd-stock-dark")   # the sooted parapet
        box(m, -half + .01, half - .01, -.06, .34, g + PARAPET, g + PARAPET + .12, "portland")              # its coping
        for z0, z1 in ((4.05, 4.2), (6.95, 7.05)):                                 # darker brick bands at the floors
            box(m, -half + .03, half - .03, -.04, .02, g + z0, g + z1, "gd-stock-dark")
        for x in (-2.8 * k, 3.0 * k):
            sash(x, g + 4.75, 1.15, 1.95)                                     # first floor
            sash(x, g + 7.35, 1.1, 1.45)                                      # second floor
        rod(m, (-half + .14, -.05, g + 3.96), (-half + .14, -.05, g + PARAPET - .5), .05, "iron")   # the downpipe at the east end
        # the Edwardian pub front: a dark body, five bays between pilasters with light capitals, a fascia and cornice (blank)
        box(m, -half + .03, half - .03, -.16, .04, base + .02, g + 3.25, "gd-pub")
        for x0, x1 in ((-half, -4.9 * k), (-3.8 * k, -3.5 * k), (-.9 * k, -.6 * k), (.5 * k, .8 * k), (3.4 * k, 3.7 * k),
                       (4.9 * k, half)):
            box(m, x0, x1, -.32, -.1, base + .03, g + 3.3, "gd-pub")
            box(m, x0 - .03, x1 + .03, -.35, -.11, g + 2.98, g + 3.12, "gd-pub-line")
            box(m, x0 - .03, x1 + .03, -.35, -.11, g + .05, g + .2, "gd-pub-line")
        for x in (-4.35 * k, -.05 * k, 4.25 * k):                             # three doors
            opening(m, x, -.16, g + .05, .9, 2.65, "gd-door", trim="gd-pub")
            box(m, x - .3, x + .3, -.33, -.1, g + 2.75, g + 2.95, "glass")    # fanlights
        opening(m, -2.2 * k, -.16, g + .95, 2.4 * k, 2.1, "glass", trim="gd-pub")       # the square window
        opening(m, 2.1 * k, -.16, g + .95, 2.4 * k, 2.15, "glass", arch=8, trim="gd-pub")  # the arched window
        for x in (-2.2 * k, 2.1 * k):                                         # panelled stall risers
            box(m, x - 1.05 * k, x + 1.05 * k, -.21, -.12, g + .3, g + .8, "gd-pub")
        box(m, -half - .02, half + .02, -.36, .05, g + 3.22, g + 3.8, "gd-pub")
        box(m, -half - .04, half + .04, -.39, -.34, g + 3.24, g + 3.3, "gd-pub-line")    # a light bead under the fascia
        box(m, -half - .05, half + .05, -.5, .06, g + 3.77, g + 3.98, "gd-pub")
        box(m, -half - .04, half + .04, -.53, -.47, g + 3.86, g + 3.93, "gd-pub-line")   # and along the cornice
        # the hanging sign on an iron bracket in the blind middle bay (its board left blank)
        sx, bz = .4 * k, g + 6.6
        rod(m, (sx, .02, bz), (sx, -1.5, bz), .045, "iron")
        rod(m, (sx, .02, g + 5.75), (sx, -1.1, bz - .02), .033, "iron")
        for y in (-1.25, -.6):
            rod(m, (sx, y, bz - .02), (sx, y, g + 6.3), .02, "iron")
        box(m, sx - .08, sx + .08, -1.36, -.48, g + 5.0, g + 6.37, "gd-pub")
        box(m, sx - .1, sx + .1, -1.27, -.57, g + 5.12, g + 6.25, "gd-sign")
    with wall(m, pub[3], pub[0]) as w:                                        # the east flank over the neighbour's roof
        for x in (-1.2, 2.0):
            opening(m, x, .03, g + 7.35, 1.0, 1.4, "gd-joinery", trim="white")   # blind sashes
        rod(m, (-w / 2 + .3, -.05, base + .1), (-w / 2 + .3, -.05, g + PARAPET - .5), .05, "iron")

    # the stacks: four pots in a row about 2.4 m in from the pub's west end, two on the east wall
    for cx, cy, hx, hy, top, pots in ((SPLIT + 2.4, 11.4, .7, .4, g + 11.25, 4), (4.75, 11.0, .38, .55, g + 10.9, 2)):
        box(m, cx - hx, cx + hx, cy - hy, cy + hy, g + 8.6, top, "gd-stock")
        box(m, cx - hx - .08, cx + hx + .08, cy - hy - .08, cy + hy + .08, top - .02, top + .14, "gd-stock-dark")
        for i in range(pots):
            t = (i + .5) / pots * 2 - 1
            px, py = (cx + t * hx, cy) if hx > hy else (cx, cy + t * hy)
            lathe(m, px, py, [(top + .1, .13), (top + .55, .1)], "clay", 8)

    # ---- No. 185: a recessed ground floor, the rendered first floor jettied over it, a slate roof pitched to the street ----
    upper = offset(n185, [-.12, 0, 0, 0])
    prism(m, offset(n185, [.45, .02, .03, .02]), base + .01, g + JETTY + .05, "gd-render")
    prism(m, upper, g + JETTY, g + N_EAVES + .02, "gd-render")
    depth = front_y(-9.0) + .12 - BACK
    solid(m, [[(x, y, g + N_EAVES - .05) for x, y in offset(upper, [-.25, .02, -.2, .02])],
              [(x, y, g + N_RIDGE) for x, y in offset(upper, [depth - (N_RIDGE_Y - BACK) - .05, .02,
                                                              N_RIDGE_Y - BACK - .05, .02])]], "gd-slate")
    with wall(m, upper[0], upper[1]) as w:
        half = w / 2
        # the oriel over a panelled apron, a cornice and lead cap
        cx = -half + 2.2
        box(m, cx - 1.12, cx + 1.12, -.5, .03, g + JETTY + .5, g + 5.32, "white")
        box(m, cx - 1.0, cx + 1.0, -.53, -.48, g + JETTY + .62, g + 5.2, "gd-render")
        box(m, cx - 1.15, cx + 1.15, -.52, .04, g + 5.3, g + 7.45, "gd-joinery")
        opening(m, cx, -.52, g + 5.45, 2.05, 1.85, "glass", trim="gd-joinery")
        for k in (-1, 0, 1):
            box(m, cx + .5 * k - .025, cx + .5 * k + .025, -.61, -.57, g + 5.5, g + 7.25, "gd-joinery")
        for k in (1, 2):
            box(m, cx - .95, cx + .95, -.615, -.575, g + 5.45 + 1.85 * k / 3 - .025, g + 5.45 + 1.85 * k / 3 + .025, "gd-joinery")
        for x0, x1 in ((cx - 1.17, cx - 1.15), (cx + 1.15, cx + 1.17)):           # the oriel's side lights
            box(m, x0, x1, -.42, -.12, g + 5.55, g + 7.2, "glass")
        sash(half - 1.6, g + 5.5, 1.1, 1.6, head=None, sill="white")           # the west bay's sash
        box(m, cx - 1.28, cx + 1.28, -.66, .05, g + 7.42, g + 7.62, "gd-joinery")
        box(m, cx - 1.2, cx + 1.2, -.58, .06, g + 7.6, g + 7.72, "lead")
        # the ground floor, 0.57 m back: the carriage doors under the oriel, the shop to the west (its fascia blank)
        dx = -half + 2.0
        box(m, dx - 1.42, dx + 1.42, .53, .61, base + .04, g + 3.5, "gd-joinery")
        box(m, dx - 1.3, dx + 1.3, .49, .63, base + .05, g + 3.35, "gd-door")
        box(m, dx - .025, dx + .025, .46, .55, g + .05, g + 3.3, "iron")
        for k in (-1, 1):
            for z in (1.0, 2.2):
                box(m, dx + k * .65 - .5, dx + k * .65 + .5, .46, .55, g + z, g + z + .9, "gd-joinery")
        x0, x1 = -half + 3.55, half - .05
        box(m, x0, x1, .42, .64, base + .06, g + 3.0, "gd-pub")
        box(m, x0 + .25, x1 - .25, .39, .5, g + .65, g + 2.8, "glass")
        box(m, x0 + .3, x1 - .3, .36, .45, g + 1.6, g + 1.65, "gd-pub")
        box(m, x0 - .02, x1, .32, .65, g + 2.97, g + 3.62, "black")
    # ---- behind: the back range (flat roof), the rear wing (gabled, rendered), the low back buildings ----
    prism(m, back, base + .02, g + 4.6, "gd-stock")
    prism(m, offset(back, [.12] * 4), g + 4.58, g + 4.66, "gd-flat")
    for ring, d in ((yard_w, .04), (yard_e, .05)):
        prism(m, ring, base + d, g + 2.8, "gd-stock")
        prism(m, offset(ring, [.12] * len(ring)), g + 2.78, g + 2.86, "gd-flat")
    prism(m, wing, base + .03, g + 4.3, "gd-render")
    eave = offset(wing, [-.2 if abs(inward(a) - inward(b)) < 1 else .02 for a, b in zip(wing, wing[1:] + wing[:1])])
    mid = sum(WING) / 2
    ridge = []
    for i, q in enumerate(eave):
        r = next(o for o in (eave[i - 1], eave[(i + 1) % len(eave)]) if (inward(o) - mid) * (inward(q) - mid) < 0)
        target = mid - .05 if inward(q) < mid else mid + .05
        t = (target - inward(q)) / (inward(r) - inward(q))
        ridge.append((q[0] + t * (r[0] - q[0]), q[1] + t * (r[1] - q[1])))
    solid(m, [[(x, y, g + 4.25) for x, y in eave], [(x, y, g + 7.3) for x, y in ridge]], "gd-slate")
    for a, b in zip(wing, wing[1:] + wing[:1]):                                 # sashes along the wing's long sides
        if abs(inward(a) - inward(b)) < 1:
            with wall(m, a, b) as w:
                for k in range(-1, 2):
                    for z in (3.0,):   # over the low back buildings either side
                        opening(m, k * w / 3.4, .03, g + z, .9, 1.1, "glass", trim="white")
    return m
