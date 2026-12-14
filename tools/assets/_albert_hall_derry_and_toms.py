"""The former Derry and Toms department store, 99 Kensington High Street (Grade II*, Historic England list entry 1222781, listed with
its roof garden; OSM way 34119034, no OSM name).

The list entry: 1933 by Bernard George (floor layouts by C. A. Wheeler of Chicago), the roof garden opened in 1938 (Ralph Hancock,
for Trevor Bowen). A steel frame clad in Portland stone on the front and sides, a brick rear with stone dressings; bronze glazing bars,
spandrel panels and shopfront. A symmetrical Kensington High Street front of seven storeys over a basement, nine bays: fluted
pilasters between the windows of the first to fourth floors, Walter Gilbert's zodiac figures in the metal grilles, bronze panels
between the windows; the seventh floor set back, with six flagpoles; ten bays to Derry Street. Built here as the look-only Commons
photographs show it (never traced or measured): a pavilion at each end of the front, projecting a little, with a broad fluted corner
pilaster, two three-light bays of bronze-framed windows over three floors with bronze spandrel panels, a bowed stone apron under them
and a small first-floor window below, then a stone strip with a tall narrow grille; between the pavilions the nine bays of two-light
windows between broad stone piers, each on a stone apron; over every bay at the top floor a dark grille window, relief panels between
them, a deep cornice and a plain parapet set back over it with the six flagpoles; shopfronts in bronze under a plain fascia and two
canopies at the ground floor (no shop names or lettering: the tenants are chains). The Derry Street side repeats the middle bays, ten
of them. The roof garden behind the parapet is a lawn-green roof with a few flat-shaded tree crowns; the brick seventh-floor block at
the back of the roof and the set-back block over the front's centre are plain masses at their DSM heights. The back (south and west
party walls, over the station and the arcade) is plain brick.

Photographs (Wikimedia Commons, look-only): "Derry & Toms 01.JPG", "Derry & Toms 02.JPG" and "Derry & Toms 03.JPG" (Edwardx, CC BY-SA
3.0: the front from the west, the pavilion's bays, aprons, frieze grilles, cornice and flagpoles), "Barkers building and Derry & Toms
building 2026-07-26.jpg" (Amanda Slater, CC BY-SA 4.0) and "London , Kensington - Derry Street - geograph.org.uk - 2546963.jpg" (Lewis
Clarke, CC BY-SA 2.0: the Derry Street side).

Heights from the EA 1 m LiDAR (albert_hall_survey.json; the DSM over the plan): the pavement 13.2-13.7 m OD along the front, 12.3 at
Derry Street's south end; the front's cornice at the DSM's 38-40 m, the roof (the garden) at 37.7-38.1, the parapet to 41 (the
survey's eaves 41.01); a set-back block over the front's centre at 43.6-44 (x -1 to 9, y 10 to 37); the roof garden's trees at 43.5-46
(peaks of the DSM, standing in for the gardens' trees); the brick block at the back of the roof at 46 (x -22 to 30, y -19 to -1), its
upper stage at 47.5 and its plant room at 49, rising to 50.5 (the survey's top, at x 24, y -11). The survey's ground_min, 8.82 m, is
the station cutting under the south-west corner (DTM 9-11 m there): the base solid goes down to it. Barkers (osm-128290566, the
existing `barkers` model) stands 10-15 m east, across Derry Street: no wall is shared. The west side is a party wall with the
Kensington Arcade (to 28 m OD) and High Street Kensington station.
"""
import math

NAME = "derry-and-toms"
INSCRIPTIONS = []   # the list entry cites no lettering; the shop fascias stay plain (the tenants' names are brands)
PALETTE = {
    "dnt-bronze": "37302c", "dnt-bronze-lit": "4a3d33", "dnt-glass": "3c4852", "dnt-brick": "b2603f", "dnt-lawn": "7b9634",
    "dnt-leaf": "a5b721", "dnt-leaf-under": "304f11", "dnt-trunk": "5a4636", "dnt-roof": "8b7f81",
}

STONE, CARVE = "portland", "portland-shade"
ROOF = 37.9            # the roof garden's level (DSM 37.7-38.1)
BAND = (22.6, 34.0)    # the windows of the second to fourth floors, between the aprons and the pilasters' capitals
TIERS = ((23.0, 26.75), (27.65, 30.35), (31.25, 33.8))   # the three floors of lights
SPANDRELS = ((26.8, 27.6), (30.4, 31.2))
PAV = 17.0             # each pavilion's width along the front
PROJ = .6              # the pavilions' projection beyond the OSM front
TREES = ((27.0, 31.0, 45.5), (17.0, 33.0, 44.5), (28.0, 3.0, 44.3), (-30.0, -5.0, 44.1), (-34.0, -23.0, 45.3),
         (-22.0, -29.0, 45.4), (-3.0, -29.0, 46.0), (8.0, -34.0, 45.4))   # DSM peaks over the garden (x, y, m OD)


class Frame:
    """A wall's frame: u along it from o, v out of the building, from a counter-clockwise outline edge a -> b (o = b)."""

    def __init__(self, a, b):
        d = math.dist(a, b)
        self.o, self.t, self.length = b, ((a[0] - b[0]) / d, (a[1] - b[1]) / d), d

    def p(self, u, v):
        (ox, oy), (tx, ty) = self.o, self.t
        return ox + tx * u - ty * v, oy + ty * u + tx * v

    def uv(self, x, y):
        (ox, oy), (tx, ty) = self.o, self.t
        return (x - ox) * tx + (y - oy) * ty, -(x - ox) * ty + (y - oy) * tx


def meet(f, v, a, b, out):
    """The point on f's line at offset v where it crosses the line a-b moved out (to its right) by `out`."""
    (ax, ay), (bx, by) = a, b
    d = math.dist(a, b)
    nx, ny = (by - ay) / d, -(bx - ax) / d
    ex, ey = bx - ax, by - ay
    ax, ay = ax + nx * out, ay + ny * out
    p0, p1 = f.p(0, v), f.p(1, v)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    s = ((ax - p0[0]) * ey - (ay - p0[1]) * ex) / (dx * ey - dy * ex)
    return p0[0] + dx * s, p0[1] + dy * s


def build(p):
    from city_landmarks import box, lathe, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    out = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .05
    n = len(out)
    front = Frame(out[5], out[6])      # u 0 at the west corner, 78.3 m to Derry Street
    derry = Frame(out[4], out[5])      # u 0 at the front's east corner, 50.8 m south along Derry Street
    L = front.length

    def fbox(f, u0, u1, z0, z1, v0, v1, color, sheen=False):
        prism(m, [f.p(u0, v0), f.p(u1, v0), f.p(u1, v1), f.p(u0, v1)], z0, z1, color, sheen)

    def run(f, u0, u1, section, color):
        """A (v, z) section run along f from u0 to u1."""
        solid(m, [[(*f.p(u, v), z) for v, z in section] for u in (u0, u1)], color)

    # ---- the block: the outline from the station cutting to the roof garden; stone to the streets, brick behind ---------------------
    sides = ["dnt-brick"] * n
    sides[4] = sides[5] = STONE
    m.profile([[(x, y, z) for x, y in out] for z in (base, ROOF)], ["dnt-brick"] + sides + ["dnt-lawn"])

    # ---- the front's two pavilions: projecting boxes, their outer sides on the west party wall and the Derry Street wall ----------
    xw = lambda v: front.uv(*meet(front, v, out[6], out[7], .05))[0]   # the west side (into the arcade's party wall)
    xe = lambda v: front.uv(*meet(front, v, out[4], out[5], .05))[0]   # the Derry Street side
    prism(m, [front.p(xw(-6.0), -6.0), front.p(PAV, -6.0), front.p(PAV, PROJ), front.p(xw(PROJ), PROJ)], 12.6, 37.4, STONE)
    prism(m, [front.p(L - PAV, -2.0), front.p(xe(-2.0), -2.0), front.p(xe(PROJ), PROJ), front.p(L - PAV, PROJ)], 12.6, 37.4, STONE)

    def window(f, c, half, face, lights):
        """A bronze-framed window over the three floors: frame, lights, spandrel panels, the stone apron under it, the first-floor
        window below, the grille at the top floor."""
        fbox(f, c - half, c + half, *BAND, face - .2, face + .05, "dnt-bronze")
        w = (2 * half - .2) / lights
        for k in range(lights):
            u0 = c - half + .1 + k * w
            for z0, z1 in TIERS:
                fbox(f, u0 + .06, u0 + w - .06, z0, z1, face - .1, face + .09, "dnt-glass", True)
        for z0, z1 in TIERS:   # a bronze transom across each floor's lights
            fbox(f, c - half + .1, c + half - .1, (z0 + z1) / 2 - .05, (z0 + z1) / 2 + .05, face - .05, face + .13, "dnt-bronze")
        for z0, z1 in SPANDRELS:
            fbox(f, c - half + .1, c + half - .1, z0, z1, face - .1, face + .12, "dnt-bronze-lit")
        # the apron: a stone sill on a corbel
        sec = [(face - .1, 21.25), (face + .12, 21.25), (face + .5, 21.9), (face + .5, 22.7), (face - .1, 22.7)]
        run(f, c - half, c + half, sec, STONE)
        fbox(f, c - half + .2, c + half - .2, 19.3, 21.05, face - .2, face + .05, "dnt-bronze")
        for k in range(lights):
            u0 = c - half + .3 + k * (2 * half - .6) / lights
            fbox(f, u0 + .05, u0 + (2 * half - .6) / lights - .05, 19.4, 20.95, face - .1, face + .09, "dnt-glass", True)
        fbox(f, c - half + .25, c + half - .25, 34.8, 36.7, face - .1, face + .06, "dnt-bronze")       # the zodiac grille

    def ground(f, u0, u1, face, glass=True):
        """A shop window in a bronze frame (or a stone ground-floor wall with nothing on it)."""
        if glass:
            fbox(f, u0, u1, 12.95, 17.1, face - .15, face + .04, "dnt-bronze")
            fbox(f, u0 + .12, u1 - .12, 13.0, 17.0, face - .1, face + .1, "dnt-glass", True)

    def storeys(f, u0, u1, face, fascia_z, band_z, band_out):
        """The bronze fascia over the shops and the stone band over it, along f from u0 to u1."""
        fbox(f, u0, u1, *fascia_z, face - .1, face + .2, "dnt-bronze")
        fbox(f, u0, u1, *band_z, face - .1, face + band_out, CARVE)

    def bays(f, u0, u1, count, shops, door=None, cz=(37.03, 37.92), c0=None, foot=12.9):
        """The middle bays: broad stone piers, two-light windows on aprons, grilles and relief panels at the top floor."""
        pitch = (u1 - u0) / count
        for j in range(count + 1):
            u = u0 + pitch * j
            fbox(f, u - 1.15, u + 1.15, 18.85, 34.3, -.2, .35, STONE)                     # the pier
            fbox(f, u - 1.25, u + 1.25, 34.2, 34.6, .2, .42, CARVE)                       # its capital
            fbox(f, u - .75, u + .75, 34.8, 36.7, -.05, .1, CARVE)                        # the relief panel over it
            fbox(f, u - .5, u + .5, foot, 17.2, -.1, .16, STONE)                          # the ground-floor pier
        for i in range(count):
            c = u0 + pitch * (i + .5)
            window(f, c, pitch / 2 - 1.21, 0.0, 2)
            if i in shops:
                ground(f, c - pitch / 2 + .45, c + pitch / 2 - .45, 0.0)
            elif i == door:
                fbox(f, c - 1.1, c + 1.1, 12.2, 16.2, -.15, .06, "dnt-bronze")
                fbox(f, c - .9, c + .9, 12.3, 15.9, -.1, .1, "dnt-glass", True)
        run(f, u0 - .3 if c0 is None else c0, u1 + .3, [(-.6, cz[0]), (.35, cz[0]), (.8, cz[0] + .45), (.8, cz[1]), (-.6, cz[1])], STONE)   # cornice

    # ---- the middle of the front: nine bays between the pavilions ---------------------------------------------------------------
    storeys(front, PAV - .2, L - PAV + .2, 0.0, (17.05, 18.1), (18.08, 18.9), .41)
    bays(front, PAV, L - PAV, 9, range(9))

    # ---- the pavilions ---------------------------------------------------------------------------------------------------------
    f = PROJ
    for side in (1, -1):
        U = (lambda u: u) if side == 1 else (lambda u: L - u)
        span = lambda a, b: (min(U(a), U(b)), max(U(a), U(b)))
        end = xw(f) - .02 if side == 1 else xe(f) + .02
        # the broad corner pilaster, the one between the two bays, both fluted; their capitals and the relief panels over them
        for a, b in ((0.0, 2.8), (6.65, 9.05)):
            u0, u1 = span(a, b)
            if a == 0.0:
                u0, u1 = (min(end, u0), u1) if side == 1 else (u0, max(end, u1))
            fbox(front, u0, u1, 18.85, 34.1, f - .2, f + .3, STONE)
            ribs = int((u1 - u0) / .5)
            for k in range(ribs):
                r = u0 + (u1 - u0) * (k + .5) / ribs
                fbox(front, r - .08, r + .08, 19.0, 34.05, f + .25, f + .36, STONE)
            fbox(front, u0 - .1, u1 + .1, 34.0, 34.6, f + .2, f + .42, CARVE)
            mid = (u0 + u1) / 2
            fbox(front, mid - .8, mid + .8, 34.8, 36.7, f - .05, f + .1, CARVE)
        for c in (4.725, 10.925):
            window(front, U(c), 1.85, f, 3)
            ground(front, U(c) - 1.8, U(c) + 1.8, f)
        # the stone strip toward the middle: a tall narrow grille in a carved surround, a small window under it, a relief over it
        c = U(14.9)
        fbox(front, c - 1.0, c + 1.0, 22.2, 33.6, f - .1, f + .03, CARVE)
        fbox(front, c - .6, c + .6, 22.6, 33.2, f - .14, f + .08, "dnt-bronze")
        fbox(front, c - .7, c + .7, 19.4, 21.2, f - .1, f + .06, "dnt-bronze")
        fbox(front, c - 1.0, c + 1.0, 34.6, 36.7, f - .05, f + .09, CARVE)
        fbox(front, c - 1.6, c + 1.6, 12.95, 17.1, f - .15, f + .05, "dnt-bronze")           # the entrance
        fbox(front, c - 1.4, c + 1.4, 13.0, 16.6, f - .1, f + .1, "dnt-glass", True)
        # fascia, band, cornice, and the canopy over the entrance
        u0, u1 = span(0.0, PAV + .02)
        u0, u1 = (end, u1) if side == 1 else (u0, end)
        storeys(front, u0, u1, f, (17.05, 18.1), (18.08, 18.9), .36)
        run(front, u0, u1, [(f - .6, 37.0), (f + .3, 37.0), (f + .75, 37.45), (f + .75, 37.95), (f - .6, 37.95)], STONE)
        fbox(front, c - 3.4, c + 3.4, 17.25, 17.7, f - .2, f + 2.8, "dnt-bronze")
        fbox(front, c - 3.45, c + 3.45, 17.2, 18.0, f + 2.55, f + 2.85, "dnt-bronze-lit")
        # the pavilion's raised parapet
        u0, u1 = span(-.05, PAV)
        fbox(front, u0, u1, 37.45, 41.0, -1.7, -.3, STONE)

    # ---- Derry Street: ten bays, shops on the four nearest the High Street, the roof garden's door further down -----------------
    storeys(derry, 0.0, derry.length, 0.0, (17.07, 18.08), (18.1, 18.87), .41)
    D0, D1 = 3.4, derry.length - .6
    bays(derry, D0, D1, 10, range(4), door=7, cz=(37.06, 37.89), c0=0.0, foot=12.0)
    # the quieter bays down the street: bronze service doors and high windows; the pavement falls from 13.6 to 12.45 m OD
    pave = lambda u: 13.6 - 1.15 * u / derry.length
    for i in (4, 5, 6, 8, 9):
        c = D0 + (D1 - D0) / 10 * (i + .5)
        if i in (5, 8):
            g = pave(c)
            fbox(derry, c - .9, c + .9, g - .1, g + 2.6, -.12, .08, "dnt-bronze")
            fbox(derry, c - .75, c + .75, g + 2.75, g + 3.3, -.1, .1, "dnt-glass", True)
        else:
            fbox(derry, c - 1.0, c + 1.0, 14.4, 16.7, -.15, .04, "dnt-bronze")
            fbox(derry, c - .85, c + .85, 14.5, 16.6, -.1, .1, "dnt-glass", True)
    # a stone return pier ends the Derry Street front where the outline turns south-west (the brick back range beyond it)
    fbox(derry, derry.length - 1.8, derry.length + .6, 11.95, 37.85, -.25, .45, STONE)

    # ---- the west pavilion's stone return over the arcade (to 28.2 m OD): a fluted corner, a blank panel and a grille -----------
    west = Frame(out[6], out[7])
    wc = west.uv(*front.p(xw(PROJ), PROJ))[0]      # the pavilion's front corner, along the west wall
    wb = west.uv(*front.p(xw(-6.0), -6.0))[0]      # its back
    wf = .05                                        # the return's face, just over the party wall
    fbox(west, wc - 2.4, wc - .02, 28.4, 34.08, wf - .2, wf + .28, STONE)
    for k in range(4):
        r = wc - 2.4 + 2.38 * (k + .5) / 4
        fbox(west, r - .08, r + .08, 28.6, 34.0, wf + .22, wf + .34, STONE)
    fbox(west, wc - 2.5, wc - .02, 34.03, 34.57, wf + .18, wf + .4, CARVE)
    fbox(west, wb + .6, wc - 3.0, 29.2, 33.6, wf - .1, wf + .07, CARVE)                # the blank panel
    fbox(west, wb + .9, wc - 3.3, 34.8, 36.7, wf - .1, wf + .06, "dnt-bronze")         # the grille
    run(west, wb, wc - .3, [(wf - .6, 37.02), (wf + .3, 37.02), (wf + .75, 37.47), (wf + .75, 37.93), (wf - .6, 37.93)], STONE)

    # ---- the parapet round the roof garden, the flagpoles over the front -------------------------------------------------------
    for i in range(n):
        e = Frame(out[i], out[(i + 1) % n])
        top = 40.6 if i == 5 else 40.0 + .03 * i
        fbox(e, .45, e.length - .45, 37.5 + .01 * i, top, -1.5, -.5, STONE)
    for k in range(6):
        x, y = front.p(PAV - 2.1 + (L - 2 * PAV + 4.2) * k / 5, -1.0)
        rod(m, (x, y, 40.3), (x, y, 47.0), .07, "white", 6)
        lathe(m, x, y, [(46.95, .11), (47.2, .11)], "gilt", 6)

    # ---- the set-back block over the front's centre, the brick seventh-floor block and plant at the back of the roof -----------
    box(m, -1.5, 9.5, 10.0, 37.3, ROOF - .3, 43.6, CARVE)
    box(m, -1.3, 9.3, 37.25, 37.4, 40.0, 42.6, "dnt-glass", True)
    box(m, -22.0, 30.0, -19.0, -1.0, ROOF - .35, 46.0, "dnt-brick")
    box(m, -22.2, 30.2, -19.2, -.8, 45.7, 46.25, STONE)
    for z in (39.2, 42.6):
        box(m, -20.5, 28.5, -1.12, -.9, z, z + 2.2, "dnt-glass", True)
    box(m, -2.0, 27.0, -16.0, -1.5, 46.1, 47.6, "dnt-brick")
    box(m, 12.0, 26.6, -15.6, -8.0, 47.5, 49.0, "dnt-roof")
    box(m, 21.5, 25.5, -14.0, -9.5, 48.9, 50.3, "dnt-roof")

    # ---- the roof garden's trees: a trunk and a faceted crown, sky-facing faces lit, the underside dark --------------------------
    for x, y, top in TREES:
        rod(m, (x, y, ROOF - .1), (x, y, ROOF + 1.8), .22, "dnt-trunk", 6)
        r = min(3.3, (top - ROOF) * .5)
        levels = [(ROOF + 1.4, r * .35), (ROOF + 1.4 + (top - ROOF - 1.4) * .35, r), (top - (top - ROOF) * .22, r * .85),
                  (top, r * .3)]
        sides = 8
        colors = ["dnt-leaf-under"] * (1 + sides) + ["dnt-leaf"] * (2 * sides + 1)
        ph = math.pi / sides
        m.profile([[(x + rr * math.cos(ph + a * math.tau / sides), y + rr * math.sin(ph + a * math.tau / sides), z)
                    for a in range(sides)] for z, rr in levels], colors)
    return m
