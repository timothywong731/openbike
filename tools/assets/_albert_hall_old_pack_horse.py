"""The Old Pack Horse, 434 Chiswick High Road, on the corner of Acton Lane (Grade II, Historic England list entry 1240781; OSM
osm-175629798).

The list entry: circa 1905 by Nowell Parr (the Fuller, Smith and Turner house architect); red brick with terracotta and coloured
tiling, tiled roofs; three storeys, five bays to the High Road and the return to Acton Lane; the unaltered pub front in tiled work
with Corinthian columns; mullion and transom windows above; a terracotta segmental pediment in the centre; two roof gables;
terracotta window dressings and balustrades; an important corner position.
Look-only photographs (Wikimedia Commons, not traced or measured): "Old Pack Horse, Chiswick, 2026-01-10.jpg", "Old Pack Horse,
Chiswick, W4 (2446507593).jpg", "The Old Pack Horse - geograph.org.uk - 2205583.jpg", "The Old Pack Horse - geograph.org.uk -
7209139.jpg" and "Old Pack Horse W4.jpg" (the Acton Lane front), with "Corner decoration of The Old Pack Horse, Chiswick.jpg" for the
cartouches and the pediment. What they show and the model builds: the brown faience ground storey with orange terracotta columns, round-arched
windows and a buff fascia and cornice; the entrance in the chamfered corner under a lantern, a carved cartouche either side of the
angle; a balustrade on the ground storey's cornice; the red-brick first floor with canted bays to Chiswick High Road and a bow
window to Acton Lane, all under a buff main cornice; two tall Flemish gables (one on each front, the High Road's against the
corner) with three-light windows, lunettes, buff copings, kneelers and finials and a carved panel at the apex; a steep tiled roof
along the High Road behind a balustrade with the segmental pediment and dormers; the lower north range on Acton Lane behind its own
balustrade with an arched dormer; three chimney stacks.

The OSM outline has no chamfer: the body is chamfered 1 m back from the corner up to the main cornice (a corbel carries the square
upper storey over it) and a doorstep fills the corner to the outline. Heights from albert_hall_survey.json (EA 1 m LiDAR): ground
6.89, eaves 17.63 (the gables' feet), top 20.64 (the gables' apexes and the tallest stack). The DSM sits about 3 m west of the OSM
outline here; read from it relative to the building, it gives the ridge at about 20.0 m OD running along the High Road front
some 6.5 m behind it, the Acton Lane gable at the ridge's west end, and the north range at about 17 m OD. The survey frame: +y is
Acton Lane (west), -x Chiswick High Road (south); the model works in an oblique (u, v) frame from the corner, u along the High Road
front and v along the Acton Lane front.
Lettering: "PUBLIC HOUSE" on the High Road fascia, a plain trade word where the photographs show the fascia carries the pub's name;
the pub's and the brewery's names are never lettered. The cartouches and the pediment's are blank: the gilt griffin in them is
the brewery's emblem, left off. Built by albert_hall_landmarks.py.
"""
import math

NAME = "old-pack-horse"
INSCRIPTIONS = [("PUBLIC HOUSE", "generic trade word, owner direction 2026-12-14 (W5 brief: a plain word on a pub fascia); the "
                                 "High Road fascia carries the pub's name in Commons 'Old Pack Horse, Chiswick, 2026-01-10.jpg'")]
PALETTE = {"oph-brick": "c25a3a", "oph-faience": "6e3426", "oph-faience-dark": "4f241c", "oph-terracotta": "c8743f",
           "oph-dressing": "e2d2b0", "oph-carving": "cdb994", "oph-tile": "4a403c", "oph-sash": "f2ede2", "oph-door": "5a3424"}

BRICK, FAI, FAID, TERRA = "oph-brick", "oph-faience", "oph-faience-dark", "oph-terracotta"
DRESS, CARVE, TILE, SASH, DOOR = "oph-dressing", "oph-carving", "oph-tile", "oph-sash", "oph-door"

# Heights over the ground (m)
GF, GC = 3.7, 4.05            # the faience ground storey's top; its cornice's top
MC0, MC1 = 7.2, 7.95          # the main cornice
EAVE, SH, APEX = 10.7, 11.4, 13.6   # the gabled block's eaves, the gables' shoulders and apexes (top 20.64 m OD with the finials)
RIDGE, PITCH = 13.1, .79      # the ridge (DSM 20.0 m OD) and the roofs' pitch (38 degrees)
CH = 1.0                      # the corner chamfer, back along each front
GU, GV = 5.3, 9.3             # the gabled corner block: 5.3 m along the High Road (its gable), 9.3 m along Acton Lane
RV = 6.5                      # the ridge's and the Acton Lane gable's line, metres back from the High Road front


def build(p):
    from civic import bars, opening, wall
    from city_landmarks import box, lathe, newell, obox, prism, rod, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset
    from _lettering import inscription

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    A, B, C, D, E, F = [tuple(q) for q in p["outline"]]
    lab, laf = math.dist(A, B), math.dist(A, F)
    U = ((B[0] - A[0]) / lab, (B[1] - A[1]) / lab)        # along the High Road front, from the corner
    V = ((F[0] - A[0]) / laf, (F[1] - A[1]) / laf)        # along the Acton Lane front, from the corner
    det = U[0] * V[1] - U[1] * V[0]

    def P(u, v):
        return A[0] + u * U[0] + v * V[0], A[1] + u * U[1] + v * V[1]

    def uv(q):
        dx, dy = q[0] - A[0], q[1] - A[1]
        return (dx * V[1] - dy * V[0]) / det, (U[0] * dy - U[1] * dx) / det

    (ub, vb), (uc, vc) = uv(B), uv(C)
    (ue_, ve_), (uf, vf) = uv(E), uv(F)
    east = lambda v: ub + (uc - ub) * (v - vb) / (vc - vb)       # the east side's u at v
    north = lambda u: vf + (ve_ - vf) * (u - uf) / (ue_ - uf)    # the north range's north face's v at u
    ang = math.atan2(U[1], U[0])

    def loft(r0, r1, quads, cap0, cap1):
        """A closed solid between two rings; quads[i] colours the side from point i to i + 1, caps the ends."""
        n = len(r0)
        mid = lambda r: [sum(q[i] for q in r) / n for i in range(3)]
        a, b, nn = mid(r0), mid(r1), newell(r1)
        if sum(nn[i] * (b[i] - a[i]) for i in range(3)) < 0:
            r0, r1, quads = r0[::-1], r1[::-1], [quads[(n - 2 - j) % n] for j in range(n)]
        m.profile([r0, r1], [cap0] + list(quads) + [cap1])

    def along_u(sec, u0, u1, quads, cap0, cap1):
        """A section (v, h) run along u from u0(v) to u1(v)."""
        loft([(*P(u0(v), v), g + h) for v, h in sec], [(*P(u1(v), v), g + h) for v, h in sec], quads, cap0, cap1)

    def along_v(sec, v0, v1, quads, cap0, cap1):
        """A section (u, h) run along v from v0(u) to v1(u)."""
        loft([(*P(u, v0(u)), g + h) for u, h in sec], [(*P(u, v1(u)), g + h) for u, h in sec], quads, cap0, cap1)

    # ---- the body ---------------------------------------------------------------------------------------------------------------
    A1, A2 = P(CH, 0), P(0, CH)
    body = [A1, B, C, D, E, F, A2]                    # High Road, east, north (3), Acton Lane, the chamfer
    square = [A, B, C, D, E, F]
    prism(m, body, base, g + MC0 + .02, BRICK)
    prism(m, offset(body, [-.48, -.2, -.06, -.06, -.06, -.48, -.48]), base - .02, g + .7, FAID)      # the stall plinth
    prism(m, offset(body, [-.4, -.15, -.03, -.03, -.03, -.4, -.4]), base - .01, g + GF, FAI)        # the faience skin
    prism(m, offset(body, [-.55, -.25, -.08, -.08, -.08, -.55, -.55]), g + GF - .05, g + GF + .15, DRESS)
    prism(m, offset(body, [-.75, -.35, -.12, -.12, -.12, -.75, -.75]), g + GF + .13, g + GC, DRESS)
    prism(m, [A1, A, A2], base - .04, g + .15, DRESS)                                            # the corner doorstep
    prism(m, [A1, A, A2], g + 6.55, g + MC0 + .03, DRESS)                                        # the corbel over the chamfer
    prism(m, offset(square, [-.15, -.1, -.08, -.08, -.08, -.15]), g + MC0, g + MC0 + .27, DRESS)  # the main cornice
    prism(m, offset(square, [-.38, -.25, -.12, -.12, -.12, -.38]), g + MC0 + .25, g + MC1, DRESS)
    prism(m, offset(square, [.25] * 6), g + MC1 - .02, g + MC1 + .04, TILE)     # the flat roofs behind the cornice's rim

    # The gabled corner block to the eaves, its buff eaves band
    corner = [P(0, 0), P(GU, 0), P(GU, GV), P(0, GV)]
    prism(m, corner, g + MC1 - .1, g + EAVE, BRICK)
    prism(m, offset(corner, [-.18] * 4), g + EAVE - .3, g + EAVE - .02, DRESS)
    for h in (8.15, 9.95):                                                                       # string courses
        prism(m, offset(corner, [-.1] * 4), g + h - .1, g + h + .05, DRESS)

    # ---- the roofs --------------------------------------------------------------------------------------------------------------
    T = lambda d: RIDGE - PITCH * abs(d)
    # The main range along the High Road: its front slope rises from behind the balustrade, the Acton Lane gable closes its west end,
    # the east end is a brick gable; the attic is solid down to the cornice, with a brick wall under the rear eaves
    vf_, vr = .55, GV + .25
    sec = [(vf_, MC1 - .05), (GV - .1, MC1 - .05), (GV - .1, T(vr - RV) - .29), (vr, T(vr - RV) - .22), (vr, T(vr - RV)),
           (RV, RIDGE), (vf_, T(vf_ - RV))]
    along_u(sec, lambda v: .15, lambda v: east(v) + .03, [TILE, BRICK, TILE, TILE, TILE, TILE, TILE], TILE, BRICK)
    # The High Road gable's roof, at right angles, meeting the main ridge
    hw = GU / 2
    sec = [(-.2, EAVE - .08), (GU + .2, EAVE - .08), (GU + .2, T(hw + .2)), (hw, RIDGE - .02), (-.2, T(hw + .2))]
    along_v(sec, lambda u: .1, lambda u: RV, [TILE] * 5, TILE, TILE)
    # The north range on Acton Lane: a ridge along v, its north end a brick gable
    nr = 2.6
    sec = [(.45, MC1 - .05), (2 * nr - .45, MC1 - .05), (2 * nr - .45, 8.4), (nr, 8.4 + PITCH * (nr - .45)), (.45, 8.4)]
    along_v(sec, lambda u: GV - .1, lambda u: north(u) + .03, [TILE] * 5, TILE, BRICK)

    def chimney(u, v, top, du=.5, dv=.38, z0=None, pots=2):
        cx, cy = P(u, v)
        z0 = g + (z0 if z0 is not None else EAVE)
        obox(m, cx, cy, du, dv, z0, top - .55, ang, BRICK)
        obox(m, cx, cy, du + .1, dv + .1, top - .55, top - .4, ang, DRESS)
        obox(m, cx, cy, du + .04, dv + .04, top - .42, top - .28, ang, BRICK)
        for k in range(pots):
            t = (k - (pots - 1) / 2) * .45
            qx, qy = cx + U[0] * t, cy + U[1] * t
            lathe(m, qx, qy, [(top - .3, .14), (top - .1, .12), (top - .05, .15), (top, .13)], "clay", 6)

    chimney(1.1, 5.0, p["top"], z0=EAVE - .2)                       # the tall stack behind the two gables: the survey's top
    chimney(east(RV) - .5, RV, p["top"] - .45, du=.42, dv=.5, z0=RIDGE - 1.5)
    chimney(nr, north(nr) - .45, g + 12.4, du=.45, dv=.32, z0=8.6, pots=1)

    # ---- elevation helpers (wall coordinates: x along, -y out to the street) ----------------------------------------------------
    def sash(x, z, w, h, y=0.0, arch=0, lights=2, trim=DRESS):
        opening(m, x, y, z, w, h, "glass", arch=arch, trim=trim)
        for k in range(1, lights):
            u = x - w / 2 + w * k / lights
            box(m, u - .045, u + .045, y - .1, y - .03, z + .12, z + h - (w / 2 if arch else .12), SASH)
        top = z + h - (w / 2 if arch else 0)
        box(m, x - w / 2 + .12, x + w / 2 - .12, y - .11, y - .04, top - .5, top - .42, SASH)

    def balustrade(x0, x1, y, z, h=.72):
        """Buff balusters between a plinth and a rail, piers at the ends; y is its back face."""
        box(m, x0, x1, y - .24, y, z - .03, z + .1, DRESS)
        box(m, x0 - .04, x1 + .04, y - .27, y + .01, z + h - .12, z + h, DRESS)
        n = max(2, round((x1 - x0) / .3))
        for k in range(n):
            u = x0 + .22 + (x1 - x0 - .44) * k / (n - 1)
            box(m, u - .055, u + .055, y - .18, y - .06, z + .08, z + h - .1, DRESS)
        for u in (x0, x1):
            box(m, u - .13, u + .13, y - .3, y + .03, z - .06, z + h + .08, DRESS)

    def column(x, y):
        """An orange terracotta column on a faience pier, its capital under the fascia."""
        lathe(m, x, y, [(base + .03, .24), (g + .72, .24), (g + .76, .16), (g + 2.6, .14), (g + 2.66, .2), (g + 2.98, .24)],
              TERRA, 8)

    def ground_storey(bays, cols, x0, x1, word=None, wx=0.0):
        """Round-arched windows and doors in dark faience frames, columns at the piers, the fascia above."""
        y = -.4
        for x, w, kind in bays:
            if kind == "door":
                opening(m, x, y, g + .02, w, 2.75, DOOR, arch=6, trim=FAID)
                box(m, x - .03, x + .03, y - .12, y - .02, g + .1, g + 2.0, "black")
            else:
                sash(x, g + .72, w, 2.15, y=y, arch=6, lights=3, trim=FAID)
        for x in cols:
            column(x, y - .16)
        box(m, x0, x1, y - .14, y + .05, g + 2.96, g + GF - .08, DRESS)                        # the buff fascia
        box(m, x0 - .03, x1 + .03, y - .2, y + .04, g + 2.9, g + 2.99, DRESS)
        if word:
            inscription(m, word, 4.0, y - .14, g + 3.3, FAID, x=wx, cap=.36)

    def flemish_gable(x0, hw):
        """A Flemish gable on the wall's plane: brick to its shoulders and apex, buff coping, kneelers and finials, a three-light
        window, a lunette, a pilaster strip and a carved panel under the apex."""
        hb = hw - .03                                                                    # clear of the block's corners
        slab_y(m, [(x0 - hb, g + EAVE - .35), (x0 + hb, g + EAVE - .35), (x0 + hb, g + SH), (x0, g + APEX), (x0 - hb, g + SH)],
               -.05, .4, BRICK)
        s = (APEX - SH) / hw
        xl, xr = x0 - hw - .12, x0 + hw + .12
        zs = g + SH - .12 * s
        slab_y(m, [(xl, zs), (x0, g + APEX), (xr, zs), (xr, zs + .24), (x0, g + APEX + .27), (xl, zs + .24)], -.17, .5, DRESS)
        for xk in (x0 - hw, x0 + hw):                                                    # kneelers and ball finials
            box(m, xk - .24, xk + .24, -.22, .45, g + SH - .55, g + SH + .3, DRESS)
            lathe(m, xk, .1, [(g + SH + .28, .1), (g + SH + .42, .17), (g + SH + .6, .15), (g + SH + .72, .04)], DRESS, 6)
        box(m, x0 - .22, x0 + .22, -.24, .45, g + APEX + .1, g + APEX + .55, DRESS)                # the apex finial
        lathe(m, x0, .1, [(g + APEX + .53, .14), (g + APEX + .75, .2), (g + APEX + .95, .12), (g + APEX + 1.2, .03)], DRESS, 6)
        slab_y(m, [(x0 - .7, g + 12.1), (x0 + .7, g + 12.1), (x0 + .7, g + 12.65), (x0, g + 13.25), (x0 - .7, g + 12.65)],
               -.16, 0, DRESS)                                                                     # the carved panel
        slab_y(m, [(x0 - .42, g + 12.22), (x0 + .42, g + 12.22), (x0 + .42, g + 12.6), (x0, g + 12.98), (x0 - .42, g + 12.6)],
               -.22, -.1, CARVE)
        box(m, x0 - .16, x0 + .16, -.14, 0, g + 11.02, g + 12.12, DRESS)                         # the pilaster strip
        opening(m, x0, -.05, g + 10.08, 1.7, .95, "glass", arch=8, trim=DRESS)                    # the lunette
        box(m, x0 - .16, x0 + .16, -.26, 0, g + 10.72, g + 11.05, DRESS)                         # its keystone
        sash(x0, g + 8.35, 2.3, 1.5, y=-.05, lights=3)                                            # the three-light window
        box(m, x0 - 1.35, x0 + 1.35, -.24, 0, g + 8.2, g + 8.35, DRESS)

    def cartouche(x, z):
        """A carved cartouche: a buff oval with a scrolled crest round a blank shield."""
        ring = lambda y, rx, rz: [(x + rx * math.cos(t * math.tau / 12), y, z + rz * math.sin(t * math.tau / 12)) for t in range(12)]
        solid(m, [ring(.05, .52, .7), ring(-.22, .52, .7), ring(-.3, .42, .6)], DRESS)
        solid(m, [ring(-.25, .3, .42), ring(-.38, .26, .38)], CARVE)
        slab_y(m, [(x - .35, z + .55), (x + .35, z + .55), (x + .18, z + .9), (x - .18, z + .9)], -.24, .02, DRESS)

    def canted_bay(x, hw, z0, z1, d=.46):
        """A canted brick bay with dressed bands and sashes on its three faces."""
        plan = [(x - hw, .1), (x + hw, .1), (x + hw - .42, -d), (x - hw + .42, -d)]
        prism(m, plan, z0, z1, BRICK)
        grow = [(x - hw - .1, .16), (x + hw + .1, .16), (x + hw - .37, -d - .1), (x - hw + .37, -d - .1)]
        prism(m, grow, z0 - .05, z0 + .25, DRESS)
        prism(m, grow, z1 - .25, z1 + .05, DRESS)
        for a, b, w in (((x - hw + .42, -d), (x + hw - .42, -d), 2 * hw - 1.2), ((x + hw - .42, -d), (x + hw, .1), .38),
                        ((x - hw, .1), (x - hw + .42, -d), .38)):
            with wall(m, a, b):
                sash(0, z0 + .45, w, z1 - z0 - .95, lights=3 if w > 1 else 1)

    # ---- Chiswick High Road (A to B): x = u - lab / 2 ---------------------------------------------------------------------------
    X = lambda u: u - lab / 2
    with wall(m, A, B):
        ground_storey([(X(2.85), 2.3, "w"), (X(6.2), 2.0, "w"), (X(8.25), 1.2, "door"), (X(10.15), 2.0, "w"),
                       (X(12.2), 1.4, "w")],
                      [X(u) for u in (1.45, 4.3, 5.0, 7.45, 9.05, 11.3, 12.95)], X(CH + .2), X(lab) + .1,
                      word="PUBLIC HOUSE", wx=X(9.6))
        cartouche(X(1.4), g + 4.9)
        canted_bay(X(3.15), 1.15, g + GC, g + MC0)
        canted_bay(X(7.8), 1.15, g + GC, g + MC0)
        canted_bay(X(11.3), 1.15, g + GC, g + MC0)
        for u in (5.65, 9.55, 12.75):                                       # pilaster strips between the bays
            box(m, X(u) - .2, X(u) + .2, -.1, 0, g + GC, g + MC0, DRESS)
        balustrade(X(2.1), X(lab) - .15, -.5, g + GC)
        n = 22                                                                  # modillions under the main cornice
        for k in range(n):
            u = X(.4) + (lab - .8) * k / (n - 1)
            box(m, u - .08, u + .08, -.3, 0, g + MC0 + .02, g + MC0 + .31, DRESS)
        flemish_gable(X(hw), hw)
        # The right part: the balustrade on the cornice, the segmental pediment's hood with a cartouche, dormers in the slope
        xp = X(7.8)
        balustrade(X(GU + .15), xp - 1.6, -.05, g + MC1)
        balustrade(xp + 1.6, X(lab) - .1, -.05, g + MC1)
        half, rise, spring = 1.45, 1.1, 8.6                           # wider than the bay below, a near-semicircular hood
        R = (half * half + rise * rise) / (2 * rise)
        zc, phi = g + spring + rise - R, math.asin(half / R)
        arc = [(xp + R * math.sin(phi - 2 * phi * k / 8), zc + R * math.cos(phi - 2 * phi * k / 8)) for k in range(9)]
        slab_y(m, [(xp - half, g + MC1 - .03), (xp + half, g + MC1 - .03)] + arc, -.22, 2.25, DRESS)
        oval = lambda y, rx, rz: [(xp + rx * math.cos(t * math.tau / 12), y, g + 8.75 + rz * math.sin(t * math.tau / 12))
                                  for t in range(12)]
        solid(m, [oval(-.15, .55, .7), oval(-.32, .55, .7), oval(-.38, .45, .6)], CARVE)   # its blank cartouche
        for s_ in (-1, 1):                                                       # and the scrolls either side
            slab_y(m, [(xp + s_ * .7, g + 8.05), (xp + s_ * 1.1, g + 8.05), (xp + s_ * .9, g + 8.9)], -.3, -.15, CARVE)
        for u in (10.15, 12.3):
            x = X(u)
            box(m, x - .55, x + .55, .45, 2.4, g + MC1 - .03, g + 9.55, DRESS)
            opening(m, x, .45, g + 8.25, .72, .98, "glass", trim=DRESS)
            slab_y(m, [(x - .7, g + 9.5), (x + .7, g + 9.5), (x, g + 10.05)], .35, 2.6, TILE)

    # ---- the chamfered corner (A2 to A1): the entrance under a lantern -----------------------------------------------------------
    with wall(m, A2, A1):
        opening(m, 0, -.4, g + .15, 1.05, 2.75, DOOR, arch=6, trim=DRESS)
        lathe(m, 0, -1.08, [(g + 3.3, .05), (g + 3.45, .2), (g + 3.9, .25), (g + 4.05, .14), (g + 4.3, .04)], "light", 8)
        rod(m, (0, .05, g + 4.28), (0, -1.08, g + 4.28), .04, "iron")

    # ---- Acton Lane (F to A): x = laf / 2 - v ----------------------------------------------------------------------------------
    Y = lambda v: laf / 2 - v
    with wall(m, F, A):
        ground_storey([(Y(2.6), 2.0, "w"), (Y(5.05), 2.2, "w"), (Y(7.95), 2.2, "w"), (Y(10.0), 1.2, "door"),
                       (Y(11.95), 1.6, "w")],
                      [Y(v) for v in (1.45, 3.8, 6.45, 9.3, 10.95, 12.95)], Y(laf) - .1, Y(CH + .2))
        cartouche(Y(1.45), g + 4.9)
        sash(Y(2.75), g + 4.85, 1.3, 1.95)                                                     # the corner bay
        sash(Y(GV + 1.25), g + 4.85, 1.1, 1.95)                                                # the north range
        sash(Y(GV + 3.0), g + 4.85, 1.1, 1.95)
        sash(Y(2.0), g + 8.4, 1.0, 1.45)
        n = 22
        for k in range(n):
            x = Y(laf - .4) + (laf - .8) * k / (n - 1)
            box(m, x - .08, x + .08, -.3, 0, g + MC0 + .02, g + MC0 + .31, DRESS)
        # The bow window under the gable, its balcony on top
        xb = Y(RV)

        def bow(half, depth, back=.1):
            return [(xb + half * t, -depth * (1 - t * t)) for t in (-1, -.5, 0, .5, 1)] + [(xb + half, back), (xb - half, back)]

        prism(m, bow(1.55, .65), g + GC - .05, g + 4.55, DRESS)
        prism(m, bow(1.5, .6), g + 4.5, g + MC0 - .15, "glass")
        prism(m, bow(1.6, .72), g + MC0 - .2, g + MC1 - .03, DRESS)
        for t in (-1, -.5, .5, 1):
            u, v = xb + 1.5 * t, -.6 * (1 - t * t)
            box(m, u - .07, u + .07, v - .04, v + .12, g + 4.52, g + MC0 - .17, SASH)
        box(m, xb - .07, xb + .07, -.66, -.5, g + 4.52, g + MC0 - .17, SASH)
        rail = [(xb + 1.6 * t, -.72 * (1 - t * t)) for t in (-1, -.5, 0, .5, 1)]
        for (x0, y0), (x1, y1) in zip(rail, rail[1:]):                            # the balcony's balusters, following the bow
            for k in range(3):
                t = (k + .5) / 3
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + .08
                box(m, x - .055, x + .055, y - .06, y + .06, g + MC1 - .05, g + MC1 + .62, DRESS)
        for (x0, y0), (x1, y1) in zip(rail, rail[1:]):                            # its rail, each length a little past the next
            dx, dy = (x1 - x0) * .04, (y1 - y0) * .04
            rod(m, (x0 - dx, y0 - dy + .08, g + MC1 + .65), (x1 + dx, y1 + dy + .08, g + MC1 + .65), .08, DRESS)
        flemish_gable(Y(RV), RV - 3.7)
        balustrade(Y(laf) + .1, Y(GV + .1), -.05, g + MC1)                                     # the north range's balustrade
        x = Y(GV + 2.0)                                                                        # its arched dormer
        box(m, x - .5, x + .5, .4, 1.7, g + MC1 - .03, g + 9.1, DRESS)
        opening(m, x, .4, g + 8.15, .62, .95, "glass", arch=4, trim=DRESS)
        slab_y(m, [(x + .62 * math.cos(math.pi * (1 - k / 6)), g + 9.05 + .5 * math.sin(math.pi * k / 6))
                for k in range(7)], .3, 1.8, TILE)

    # ---- the east side (B to C) and the north sides ------------------------------------------------------------------------------
    wb = math.dist(B, C)
    with wall(m, B, C):
        Z = lambda v: v - vb - wb / 2
        sash(Z(1.6), g + .75, 1.4, 2.1, y=-.15, arch=6, trim=FAID)
        for v in (3.0, 7.2):
            sash(Z(v), g + 4.85, 1.0, 1.9)
        sash(Z(RV), g + 8.45, .9, 1.4)
    for a, b, us in ((C, D, (11.2, 13.2)), (E, F, (2.0, 5.2, 7.6))):
        w = math.dist(a, b)
        ua = uv(a)[0]
        with wall(m, a, b):
            for u in us:
                x = (ua - u) - w / 2
                sash(x, g + 4.85, 1.0, 1.9)
                sash(x, g + 1.0, 1.0, 1.8)
    return m
