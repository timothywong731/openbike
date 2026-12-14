"""The Grosvenor Hotel, Buckingham Palace Road / Terminus Place, Victoria (Grade II*, Historic England list entry 1357254; OSM
osm-140328710, whose name is the current operator's brand and is never lettered).

The list entry: hotel, 1860-1 by J. T. Knowles, carving by Daymond and Sons; yellow brick and Bath stone, a shaped slate mansard
roof; five storeys, nineteen bays; the end pairs of bays set forward slightly under pavilion roofs, "one of the first buildings in
London to use the French pavilion roof"; the ground floor rusticated with a central entrance; windows arched except on the third
floor; first floor with pilasters between the windows and carved spandrels with portrait heads; second-floor windows corniced on
carved consoles, pedimented in the pavilions; the fourth floor like the first but lower; a rich cornice; continuous first- and
second-floor balconies. Photographic references, look-only (not traced or measured; not opened while this model was built, so
a game capture should still be compared with them): Geograph 5351748 "Grosvenor Hotel, Victoria" (CC BY-SA 2.0, the photograph of
Wikipedia's "The Clermont, Victoria") and Wikimedia Commons Category:Grosvenor_Hotel,_Victoria. Street View was not consulted.
Heights from chelsea_bridge_palace_survey.json and the EA 1 m LiDAR DSM sampled over the footprint: the main block's flat mansard top
at ground + 31.8 (the survey's eaves, 36.91 OD), the two pavilion roofs peaking at ground + 41.6 over 6 x 14 m platforms (the
survey's top, 46.8 OD, is their iron cresting), about 12 m wide each; the main block about 20 m deep (24 m at the Terminus Place
end) over an 11 m rear range toward the train shed (victoria-station, modelled separately) and a 10.5 m wing at the south end. The
DSM shows no central pavilion (the list entry names only the end pairs), so the centre is marked by the entrance porch and a wider
pedimented dormer. OSM's notch at the Terminus Place corner sits under the upper floors in the DSM: it is built as an open arched
loggia on a corner pier. Storey heights, bay widths and ornament are estimated from the photographs and the list entry.
Built in a frame squared to the OSM front (u along Buckingham Palace Road from the south-west corner, v outward to the street),
then turned into the survey frame. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "grosvenor-hotel"
INSCRIPTIONS = []   # the list entry cites no inscription; the operator's name is never lettered
PALETTE = {"grosvenor-brick": "cfb98a", "grosvenor-bath": "e6d5ad", "grosvenor-bath-shade": "c8b38a",
           "grosvenor-pierced": "9d8b6b", "grosvenor-slate": "615d68", "grosvenor-iron": "1c1b20"}
BRICK, BATH, SHADE, PIERCED, SLATE, IRON, GLASS = ("grosvenor-brick", "grosvenor-bath", "grosvenor-bath-shade",
                                                   "grosvenor-pierced", "grosvenor-slate", "grosvenor-iron", "glass")

UW, UP1, UP2 = 4.5, 16.6, 74.84   # the main block's south end, the south pavilion's inner side, the north pavilion's inner side
VC = -.45                         # the central range's front: the pavilions stand forward of it
FLAT, PAV_TOP = 31.85, 40.6       # over the ground: the mansard's flat, the pavilion roofs' platforms (LiDAR DSM)


def build(p):
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, rod, slab_x, slab_y, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    H = lambda h: g + h
    V = [tuple(q) for q in p["outline"]]
    d = (V[5][0] - V[0][0], V[5][1] - V[0][1])
    ln = math.hypot(*d)
    t = (d[0] / ln, d[1] / ln)
    n = (-t[1], t[0])
    L = [((q[0] - V[0][0]) * t[0] + (q[1] - V[0][1]) * t[1], (q[0] - V[0][0]) * n[0] + (q[1] - V[0][1]) * n[1]) for q in V]
    UE = L[3][0] + .01                                              # the Terminus Place end (L2-L3 runs square to the front)
    backv = lambda u: L[1][1] + (L[2][1] - L[1][1]) * (u - L[1][0]) / (L[2][0] - L[1][0])
    VE = -24.0                                                       # the north pavilion's back (DSM)
    VB = -20.0                                                       # the south pavilion's and central range's back

    def face(kind, at):
        """A wall context on a face of the local frame: front (x = -u), back (x = u), east (x = v), west (x = -v)."""
        far = 1000.0
        return {"front": lambda: wall(m, (far, at), (-far, at)), "back": lambda: wall(m, (-far, at), (far, at)),
                "east": lambda: wall(m, (at, -far), (at, far)), "west": lambda: wall(m, (at, far), (at, -far))}[kind]()

    def rect(u0, u1, v0, v1, dd=0.0):
        return [(u0 + dd, v0 + dd), (u1 - dd, v0 + dd), (u1 - dd, v1 - dd), (u0 + dd, v1 - dd)]

    def arc(c, r, z0, k=8):
        return [(c + r * math.cos(math.pi * i / k), z0 + r * math.sin(math.pi * i / k)) for i in range(k + 1)]

    # ---- the masses -------------------------------------------------------------------------------------------------------
    box(m, UW, UP1, VB, 0, base + .03, H(25.6), BRICK)                               # the south pavilion
    box(m, UP1 - .1, UP2 + .1, VB + .1, VC, base + .05, H(25.4), BRICK)              # the central range, its ends inside them
    prism(m, [(UP2, backv(UP2)), L[2], L[3], L[4], L[5], (UP2, 0)], base + .04, H(6.2), BATH)   # north ground storey + notch
    box(m, UP2, UE, VE, 0, H(6.2), H(25.6), BRICK)                                   # the north pavilion over its loggia
    prism(m, [L[1], (UW, backv(UW)), (UW, 0), L[0]], base + .06, H(10.5), BRICK)      # the south wing
    prism(m, [(UW, backv(UW)), (UP2, backv(UP2)), (UP2, -19.7), (UW, -19.7)], base + .08, H(10.8), BRICK)   # the rear range
    box(m, L[0][0] - .05, UW + .05, backv(0) - .08, .08, H(10.3), H(10.62), BATH)            # their copings
    box(m, UW - .03, UP2 + .05, backv(UW) - .08, -19.6, H(10.65), H(10.95), BATH)

    # The rusticated Bath stone ground storey: a skin on the south pavilion and the central range, plinth, impost band
    box(m, UW - .06, UP1 + .06, -19.0, .06, base + .07, H(6.2), BATH)
    box(m, UP1 + .06, UP2, -19.05, VC + .06, base + .09, H(6.2), BATH)
    box(m, UW - .02, UP1 + .1, -.3, .16, base + .12, H(.75), SHADE)
    box(m, UP1 + .1, UP2 + .05, VC - .3, VC + .16, base + .13, H(.72), SHADE)
    box(m, UP2 - .05, L[5][0] - .1, -.3, .1, base + .14, H(.78), SHADE)
    box(m, UW - .1, UE + .09, -.6, .18, H(5.55), H(6.22), BATH)                     # the impost band under the balcony

    # ---- the bays ---------------------------------------------------------------------------------------------------------
    cb = (UP2 - UP1) / 15
    central = [UP1 + cb * (i + .5) for i in range(15)]
    pav = {"south": [UW + 3.05, UW + 9.15], "north": [UP2 + 3.05, UP2 + 9.15]}
    door = central[7]

    def storeys(kind, at, x, w, pedimented=False, floors=(1, 2, 3, 4)):
        """One bay's windows over the ground storey, on a face at wall-x x: arched first, second and fourth floors, square
        third; the second floor's cornice on consoles (a pediment in the pavilions)."""
        with face(kind, at):
            if 1 in floors:
                opening(m, x, 0, H(6.85), w, 3.4, GLASS, arch=4, trim=BATH)
            if 2 in floors:
                opening(m, x, 0, H(11.6), w * .95, 3.0, GLASS, arch=4, trim=BATH)
                hw = w * .475
                for s in (-1, 1):
                    box(m, x + s * (hw + .12) - .09, x + s * (hw + .12) + .09, -.26, .05, H(14.2), H(14.75), BATH)
                if pedimented:
                    slab_y(m, [(x - hw - .35, H(14.75)), (x + hw + .35, H(14.75)), (x, H(15.45))], -.3, .05, BATH)
                else:
                    box(m, x - hw - .3, x + hw + .3, -.32, .05, H(14.75), H(14.97), BATH)
            if 3 in floors:
                opening(m, x, 0, H(16.3), w * .92, 2.5, GLASS, arch=0, trim=BATH)
            if 4 in floors:
                opening(m, x, 0, H(20.3), w * .88, 2.6, GLASS, arch=4, trim=BATH)

    def pier(kind, at, x, y0=0.0):
        """A first- and fourth-floor pilaster with a carved roundel (a portrait head) in the spandrel over it."""
        with face(kind, at):
            for z0, z1, zc, r in ((6.45, 9.5, 10.45, .38), (19.98, 22.25, 22.85, .3)):
                box(m, x - .24, x + .24, y0 - .12, y0 + .05, H(z0), H(z1), BATH)
                m.beam((x, y0 + .03, H(zc)), (x, y0 - .08, H(zc)), r, SHADE, 6)
                m.beam((x, y0 - .05, H(zc)), (x, y0 - .16, H(zc + .02)), r * .58, BATH, 6)

    def rusticate(kind, at, x0, x1, holes, y0):
        """Banded rustication on the ground storey's piers between the openings (centre, width) from x0 to x1."""
        edges = [x0 + .05] + [e for c, w in sorted(holes) for e in (c - w / 2 - .12, c + w / 2 + .12)] + [x1 - .05]
        with face(kind, at):
            for a, b in zip(edges[::2], edges[1::2]):
                if b - a > .3:
                    for z0 in (1.45, 2.85, 4.25):
                        box(m, a, b, y0 - .05, y0 + .04, H(z0), H(z0 + .6), BATH)

    # The front to Buckingham Palace Road (wall-x = -u)
    holes = []
    for u in pav["south"] + central + pav["north"][:1]:
        w = 2.4 if u not in central else 2.0
        y = -.06 if u < UP2 else 0
        with face("front", VC if UP1 < u < UP2 else 0):
            if u == door:
                opening(m, -u, y, H(.15), 2.6, 4.75, GLASS, arch=6, trim=BATH)
            else:
                opening(m, -u, y, H(.95), w, 4.3, GLASS, arch=4, trim=BATH)
        holes.append((u, 2.6 if u == door else w))
    rusticate("front", 0, -UP1 - .06, -UW + .06, [(-u, w) for u, w in holes if u < UP1], -.06)
    rusticate("front", VC, -UP2, -UP1 - .06, [(-u, w) for u, w in holes if UP1 < u < UP2], -.06)
    rusticate("front", 0, -L[5][0], -UP2, [(-u, w) for u, w in holes if u > UP2], 0)
    for u in pav["south"] + pav["north"]:
        storeys("front", 0, -u, 1.8, pedimented=True)
    for u in central:
        storeys("front", VC, -u, 1.5)
    for u in (UW + 6.1, UP2 + 6.1):
        pier("front", 0, -u)
    for i in range(1, 15):
        pier("front", VC, -(UP1 + cb * i))

    # The central entrance: a stone porch on four columns
    box(m, door - 2.3, door + 2.3, VC - .1, 1.5, H(4.85), H(5.5), BATH)
    box(m, door - 2.4, door + 2.4, VC - .1, 1.6, H(5.5), H(5.8), SHADE)
    for du in (-1.95, -1.35, 1.35, 1.95):
        lathe(m, door + du, 1.15, [(base + .15, .3), (H(.6), .3), (H(.7), .21), (H(4.6), .18), (H(4.88), .26)], BATH, 8)

    # The Terminus Place corner: an arched loggia under the north pavilion, its corner pier, the door inside
    box(m, 86.3, UE + .06, -.76, .06, base + .1, H(6.2), BATH)
    slab_y(m, [(82.2, H(6.3)), (82.2, H(3.4))] + [(84.3 + x, z) for x, z in arc(0, 2.05, H(3.4))][::-1] +
           [(86.4, H(3.4)), (86.4, H(6.3))], -.35, -.02, BATH)
    v0, v1 = L[3][1] - .1, -.7
    vm = (v0 + v1) / 2
    slab_x(m, [(v0, H(6.3)), (v0, H(3.4))] +
           [(vm + 2.7 * math.cos(math.pi - math.pi * i / 8), H(3.4) + 2.0 * math.sin(math.pi * i / 8)) for i in range(9)] +
           [(v1, H(3.4)), (v1, H(6.3))], UE - .35, UE - .03, BATH)
    with face("front", L[3][1]):
        opening(m, -84.65, 0, H(-.3), 2.0, 3.5, GLASS, arch=6, trim=BATH)

    # The south wing's front: a ground-storey window and one above
    with face("front", 0):
        opening(m, -2.25, 0, H(.95), 1.8, 3.8, GLASS, arch=4, trim=BATH)
        opening(m, -2.25, 0, H(6.0), 1.3, 2.4, GLASS, arch=0, trim=BATH)

    # The Terminus Place end (wall-x = v): ground-storey windows behind the loggia, five bays above
    with face("east", UE):
        for v in (-10.0, -15.0, -20.0):
            opening(m, v, 0, H(.6), 2.0, 4.2, GLASS, arch=4, trim=BATH)
    for v in (-2.4, -7.2, -12.0, -16.8, -21.6):
        storeys("east", UE, v, 1.5)
    for v in (-4.8, -9.6, -14.4, -19.2):
        pier("east", UE, v)
    # The south pavilion's side over the wing (wall-x = -v)
    for v in (-4.0, -10.0, -16.0):
        storeys("west", UW, -v, 1.4, floors=(2, 3, 4))
    # The back over the rear range, plain windows toward the train shed
    for u in [UW + 3.05, UW + 9.15] + central + pav["north"]:
        vb = VE if u > UP2 else (VB + .1 if u > UP1 else VB)
        for z0 in (17.5,):
            box(m, u - .6, u + .6, vb - .05, vb + .05, H(z0), H(z0 + 2.3), GLASS)

    # ---- quoins, balconies, string courses, the cornice ---------------------------------------------------------------------
    for k in range(14):
        z0, ln_, rt = 6.55 + 1.2 * k, (1.0 if k % 2 else .6), (.6 if k % 2 else .35)
        box(m, UW - .06, UW + ln_, -rt, .06, H(z0), H(z0 + .6), BATH)
        box(m, UE - ln_, UE + .06, -rt, .06, H(z0), H(z0 + .6), BATH)
        box(m, UP1 - ln_, UP1 + .06, VC - .05, .06, H(z0), H(z0 + .6), BATH)
        box(m, UP2 - .06, UP2 + ln_, VC - .05, .06, H(z0), H(z0 + .6), BATH)

    def balcony(z, out):
        """A continuous balcony: a stone slab, plinth and top rails, the pierced leaf balustrade between (a shadowed panel) and posts
        at the piers."""
        box(m, UW + .1, UE - .1, -.55, out, H(z - .03), H(z + .22), BATH)
        box(m, UW + .15, UE - .15, out - .28, out - .04, H(z + .22), H(z + .35), BATH)
        box(m, UW + .15, UE - .15, out - .2, out - .14, H(z + .35), H(z + 1.05), PIERCED)
        box(m, UW + .15, UE - .15, out - .3, out - .02, H(z + 1.05), H(z + 1.18), BATH)
        for u in [UW + .4, UW + 6.1, UP1, UP2, UP2 + 6.1, UE - .4] + [UP1 + cb * i for i in range(1, 15)]:
            box(m, u - .15, u + .15, out - .32, out, H(z + .15), H(z + 1.1), BATH)
    balcony(6.2, .9)
    balcony(11.0, .7)

    for z0, z1 in ((15.6, 15.85), (19.7, 19.95)):
        box(m, UW - .1, UP1 + .1, VB - .1, .1, H(z0 + .03), H(z1 + .03), BATH)
        box(m, UP2 - .1, UE + .1, VE - .1, .1, H(z0 + .03), H(z1 + .03), BATH)
        box(m, UP1, UP2, VB, VC + .1, H(z0), H(z1), BATH)

    for (u0, u1, v0, v1), dz in (((UW, UP1, VB, 0), .03), ((UP2, UE, VE, 0), .03), ((UP1, UP2, VB + .1, VC), 0)):
        box(m, u0 - .08, u1 + .08, v0 - .08, v1 + .08, H(23.4 + dz), H(24.0 + dz), BATH)             # frieze
        box(m, u0 - .75, u1 + .75, v0 - .75, v1 + .75, H(24.3 + dz), H(24.85 + dz), BATH)            # corona
        box(m, u0 - .85, u1 + .85, v0 - .85, v1 + .85, H(24.85 + dz), H(25.0 + dz), SHADE)           # cymatium
        box(m, u0 - .05, u1 + .05, v0 - .05, v1 + .05, H(25.0 + dz), H(25.6 + dz), BATH)             # blocking course
        k = int((u1 - u0) / 1.75)
        for i in range(k):                                                                           # consoles under it
            u = u0 + .65 + (u1 - u0 - 1.3) * i / (k - 1)
            box(m, u - .12, u + .12, v1 - .02, v1 + .6, H(23.95 + dz), H(24.33 + dz), SHADE)
    for i in range(13):                                                                              # and on Terminus Place
        v = VE + .7 + (-VE - 1.4) * i / 12
        box(m, UE - .02, UE + .6, v - .12, v + .12, H(23.98), H(24.36), SHADE)

    # ---- the roofs -------------------------------------------------------------------------------------------------------------
    # The shaped slate mansard over the central range, its ends inside the pavilion roofs
    slab_x(m, [(VB + .6, H(25.4)), (VC - .25, H(25.4)), (VC - .6, H(28.6)), (VC - 1.45, H(31.0)), (VC - 2.15, H(FLAT)),
               (VB + 3.0, H(FLAT)), (VB + 1.7, H(30.5))], UP1 - 1.4, UP2 + 1.4, SLATE)
    for u in (24.0, 36.0, 55.5, 67.5):                                                                # chimney stacks
        box(m, u - 1.3, u + 1.3, -6.5, -5.6, H(FLAT - .3), H(34.6), BRICK)
        box(m, u - 1.42, u + 1.42, -6.62, -5.48, H(34.6), H(34.85), BATH)
    for i, u in enumerate(central):                                                                   # stone dormers
        big = u == door
        hw, top = (1.25, 29.2) if big else (.72, 28.7)
        with face("front", VC - .17):
            box(m, -u - hw, -u + hw, 0, 1.8, H(25.45), H(top), BATH)
            if big:
                for dx in (-.55, .55):
                    opening(m, -u + dx, 0, H(25.85), .8, 2.5, GLASS, arch=4, trim=BATH)
                slab_y(m, [(-u + x, z) for x, z in arc(0, hw + .25, H(top), 8)], -.12, 1.8, BATH)
            else:
                opening(m, -u, 0, H(25.85), .95, 2.3, GLASS, arch=4, trim=BATH)
                if i % 2:
                    slab_y(m, [(-u - hw - .15, H(top)), (-u + hw + .15, H(top)), (-u, H(top + .7))], -.12, 1.8, BATH)
                else:
                    slab_y(m, [(-u + x, H(top) + (z - H(top)) * .55) for x, z in arc(0, hw + .15, H(top), 6)], -.12, 1.8,
                           BATH)

    # The pavilion roofs: steep slate truncated pyramids, two tiers of dormers, iron cresting round the platform
    for u0, u1, v0 in ((UW, UP1, VB), (UP2, UE, VE)):
        levels = ((.15, 25.45), (.8, 30.8), (1.55, 35.6), (2.35, 39.0), (2.9, PAV_TOP))
        solid(m, [[(u, v, H(z)) for u, v in rect(u0, u1, v0, 0, dd)] for dd, z in levels], SLATE)
        box(m, u0 + 2.75, u1 - 2.75, v0 + 2.75, -2.75, H(PAV_TOP - .25), H(PAV_TOP + .12), SLATE)    # the lead flat
        a0, a1, b0, b1 = u0 + 2.9, u1 - 2.9, v0 + 2.9, -2.9
        corners = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            k = max(2, round(math.dist((x0, y0), (x1, y1)) / 1.4))
            for j in range(k):
                x, y = x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k
                tall = j == 0
                m.beam((x, y, H(PAV_TOP)), (x, y, H(41.9 if tall else 41.5)), .07 if tall else .03, IRON, 4, tip=.01)
            for z in (40.95, 41.32):
                rod(m, (x0, y0, H(z)), (x1, y1, H(z)), .03, IRON)
        for u in (u0 + 3.05, u0 + 9.15):                                                                             # front dormers
            with face("front", -.35):
                box(m, -u - .95, -u + .95, 0, 1.9, H(25.5), H(29.6), BATH)
                opening(m, -u, 0, H(25.95), 1.2, 3.0, GLASS, arch=6, trim=BATH)
                slab_y(m, [(-u + x, H(29.6) + (z - H(29.6)) * .6) for x, z in arc(0, 1.1, H(29.6), 6)], -.12, 1.9, BATH)
            with face("front", -1.25):                                                                # round upper dormers
                box(m, -u - .6, -u + .6, 0, 1.4, H(33.2), H(34.8), BATH)
                m.beam((-u, .05, H(34.0)), (-u, -.06, H(34.0)), .42, SHADE, 8)
                m.beam((-u, -.04, H(34.0)), (-u, -.1, H(34.0)), .3, GLASS, 8)
                slab_y(m, [(-u - .72, H(34.8)), (-u + .72, H(34.8)), (-u, H(35.4))], -.1, 1.4, BATH)
    for v in (-4.0, -10.0, -16.0):                                                                    # side dormers, south
        with face("west", UW + .35):
            box(m, -v - .85, -v + .85, 0, 1.9, H(25.5), H(29.4), BATH)
            opening(m, -v, 0, H(25.95), 1.0, 2.8, GLASS, arch=6, trim=BATH)
            slab_y(m, [(-v - 1.0, H(29.4)), (-v + 1.0, H(29.4)), (-v, H(30.1))], -.12, 1.9, BATH)
    for v in (-4.5, -12.0, -19.5):                                                                    # and on Terminus Place
        with face("east", UE - .35):
            box(m, v - .85, v + .85, 0, 1.9, H(25.5), H(29.4), BATH)
            opening(m, v, 0, H(25.95), 1.0, 2.8, GLASS, arch=6, trim=BATH)
            slab_y(m, [(v - 1.0, H(29.4)), (v + 1.0, H(29.4)), (v, H(30.1))], -.12, 1.9, BATH)
    for v in (-8.0, -16.0):
        with face("east", UE - 1.25):
            box(m, v - .6, v + .6, 0, 1.4, H(33.2), H(34.8), BATH)
            m.beam((v, .05, H(34.0)), (v, -.06, H(34.0)), .42, SHADE, 8)
            m.beam((v, -.04, H(34.0)), (v, -.1, H(34.0)), .3, GLASS, 8)
            slab_y(m, [(v - .72, H(34.8)), (v + .72, H(34.8)), (v, H(35.4))], -.1, 1.4, BATH)

    m.verts = [(V[0][0] + u * t[0] + v * n[0], V[0][1] + u * t[1] + v * n[1], z) for u, v, z in m.verts]
    return m
