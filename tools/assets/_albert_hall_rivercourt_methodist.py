"""Rivercourt Methodist Church, King Street at Rivercourt Road, Hammersmith (OSM osm-1228717961; not on the National Heritage List:
tools/worldbuild/data/raw/nhle lists Rivercourt House and its squash court nearby, not the church).

Built 1875 as a Wesleyan chapel, Charles Bell architect (Wikipedia "Rivercourt Methodist Church"; opening service 1 October 1875).
Victorian Gothic in knapped flint and rubble with Bath stone dressings: the steep nave gable to King Street with its great
Geometric window (four lights under a large circle and two small ones), a band of blind arcading under it, the projecting gabled
porch with its pair of pointed doors, a roundel in the tympanum and a flight of steps up from the pavement; a pinnacle on the
gable's east shoulder and the lower east aisle beside it with two lancets and a gabled door. At the Rivercourt Road corner the
square tower with clasping corner buttresses: a gabled door in its King Street face, paired lancets, the tall louvred belfry
pairs, a cornice with blunt corner pinnacles and a clock gablet on each face, and the octagonal knapped-flint spire with stone
quoins up its arrises and tall stone-framed lucarnes. Down Rivercourt Road: two gabled aisle bays with traceried windows, the transept gable with its rose window over
paired lancets, the lower chancel and vestries behind.
Look-only photographs (not traced, not measured): Wikimedia Commons "Rivercourt Methodist Church 01.JPG", "02.JPG", "03.JPG"
(Edward Hands, CC BY-SA 4.0), "Rivercourt Methodist Church near Ravenscourt Park (North Face - 01).jpg" (CC BY-SA 4.0) and
"Rivercourt Methodist Church, King Street, Hammersmith - geograph.org.uk - 1936787.jpg" (CC BY-SA 2.0). The board on the tower
("RIVERCOURT METHODIST CHURCH / Worship for the People") is a modern sign, not carved, so it is left off; the tympanum's roundel is
drawn plain.

Heights from the EA 1 m LiDAR (albert_hall_survey.json and the DSM read across the plan in the church's own frame): the pavement
on King Street 5.0 m OD (the DTM inside the outline, 2.7-3.0, is the sunken areas round the basement); the nave ridge 20.6-20.8 on
the gable's axis, its walls 8.5 m apart and their eaves about 16.3 (the DSM's 45-degree slopes); the aisles' lean-to roofs falling
to about 13.4 at the outline; the transepts' ridges 18.7-18.9 across the plan 18-23.6 m back from the front; the chancel's ridge
about 18.2 behind, the vestries' flat roofs 11-13; the tower 5 m square at the corner, its corner cells 21.4-22.1 (the cornice
and pinnacles), and the spire's apex the survey's top, 37.85, in the tower's middle cell: the spire, not a tree. The tower's
stages, the windows and the spire's quoins and lucarnes are set from the photographs.

The church is turned about 17 degrees from the survey frame: it is built in its own frame (u east along the King Street front from
the tower's corner, OSM vertex 0, v toward King Street, the front at v = 0) and turned into the survey frame at the end.
"""
import math

NAME = "rivercourt-methodist"
INSCRIPTIONS = []   # no carved or cast lettering is shown in the photographs; the tower's board is a modern sign
PALETTE = {"rmc-rubble": "8e887d", "rmc-bath": "d8c7a0", "rmc-bath-shade": "bba985", "rmc-slate": "5d5a61",
           "rmc-glass": "33404c", "rmc-louvre": "4b4541", "rmc-door": "4a2a22", "rmc-dial": "1c2029"}

RUBBLE, BATH, SHADE, SLATE = "rmc-rubble", "rmc-bath", "rmc-bath-shade", "rmc-slate"
GLASS, LOUVRE, DOOR, DIAL, GILT = "rmc-glass", "rmc-louvre", "rmc-door", "rmc-dial", "gilt"

G, FLOOR = 5.0, 6.4                     # the pavement (DTM) and the church floor at the top of the steps
W, D = 18.866, 29.394                   # the outline: across the front and back from it
NU0, NU1, NE, NR = 5.5, 14.0, 16.3, 20.7          # the nave's walls, eaves and ridge
NB = -23.6                                        # the nave's back wall (the chancel beyond)
TV0, TV1, TE, TR = -23.6, -18.0, 15.2, 18.8       # the transepts: their back and front walls, eaves and ridge
AE = 13.4                                         # the aisles' low eaves at the outline
CU0, CU1, CE, CR = 6.0, 13.5, 14.6, 18.2          # the chancel
TW0, TW1 = 0.0, 4.95                              # the tower, buttresses included (u and -v)
TC = 21.0                                         # the tower's cornice
SPIRE = 37.4                                      # the spire's stone apex (the vane's rod rises above to 38.3)


def build(p):
    from city_landmarks import box, lathe, pointed, solid
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .25
    k = [0, 0]

    def foot():   # every part's own base, a few mm apart, so no two bottoms are coplanar
        k[0] += 1
        return base - .004 * k[0]

    def slab(axis, face, out, pts, n0, n1, color, sheen=False):
        """A (t, z) outline on a wall plane (axis 'v': the plane v = face, t along u; 'u': the plane u = face, t along v), from
        n0 to n1 outward of it (each part's hidden back a little deeper than the last, so overlapping parts never share a
        plane)."""
        k[1] += 1
        n0 -= .0017 * (k[1] % 29)
        a, b = face + out * n0, face + out * n1
        if axis == "v":
            rings = [[(t, s, z) for t, z in pts] for s in (a, b)]
        else:
            rings = [[(s, t, z) for t, z in pts] for s in (a, b)]
        solid(m, rings, color, sheen)

    def rect(t0, t1, z0, z1):
        return [(t0, z0), (t1, z0), (t1, z1), (t0, z1)]

    def arch(t0, t1, z0, zs, za, steps=4):
        return [(t0, z0), (t1, z0), (t1, zs)] + pointed(t0, t1, zs, za, steps)[::-1] + [(t0, zs)]

    def disc(tc, zc, r, sides=12):
        return [(tc + r * math.cos(i * math.tau / sides), zc + r * math.sin(i * math.tau / sides)) for i in range(sides)]

    def coping(t0, t1, ze, za, dz):
        """A gable's coping: one chevron up both rakes, dz deep."""
        tm = (t0 + t1) / 2
        return [(t0, ze), (tm, za), (t1, ze), (t1, ze + dz), (tm, za + dz), (t0, ze + dz)]

    def gable(t0, t1, z0, ze, za):
        return [(t0, z0), (t1, z0), (t1, ze), ((t0 + t1) / 2, za), (t0, ze)]

    def window(axis, face, out, tc, wd, z0, zs, za, lights=2, color=GLASS):
        """A pointed window: a Bath stone surround, the glass (or louvres), Bath mullions."""
        slab(axis, face, out, arch(tc - wd / 2 - .16, tc + wd / 2 + .16, z0 - .16, zs, za + .16), -.06, .05, BATH)
        slab(axis, face, out, arch(tc - wd / 2, tc + wd / 2, z0, zs, za), -.06, .08, color, color == GLASS)
        for i in range(1, lights):
            t = tc - wd / 2 + wd * i / lights
            slab(axis, face, out, rect(t - .05, t + .05, z0 - .05, zs + (za - zs) * .3), -.06, .11, BATH)

    def rose(axis, face, out, tc, zc, r):
        """A round window: a Bath ring round the glass, a Bath quatrefoil boss in the middle."""
        slab(axis, face, out, disc(tc, zc, r + .14), -.06, .05, BATH)
        slab(axis, face, out, disc(tc, zc, r), -.06, .08, GLASS, True)
        slab(axis, face, out, disc(tc, zc, r * .3, 8), -.06, .11, BATH)
        for i in range(4):   # four spokes from the boss to the ring
            a = i * math.pi / 2 + math.pi / 4
            c, s = math.cos(a), math.sin(a)
            slab(axis, face, out, [(tc + c * q - s * h, zc + s * q + c * h) for q, h in ((r * .28, .045), (r * .28, -.045),
                                                                                         (r * .98, -.045), (r * .98, .045))],
                 -.06, .1, BATH)

    def hand(axis, face, out, tc, zc, a, r, n1):
        c, s = math.cos(a), math.sin(a)
        slab(axis, face, out, [(tc - s * .04, zc + c * .04), (tc + s * .04, zc - c * .04), (tc + c * r, zc + s * r)], -.05, n1, GILT)

    def roof(t0, t1, ze, zr, s0, s1, axis="v", ov=.35, color=SLATE):
        """A pitched roof over a range: its eaves at ze over t0 and t1, its ridge zr midway, run from s0 to s1 (along v for axis
        'v', along u for 'u'); a slab 0.22 m thick lying 3 cm over the walls' gable lines."""
        half = (t1 - t0) / 2
        slope = (zr - ze) / half
        lift = .03 * math.sqrt(1 + slope * slope)
        lo = ze + lift - ov * slope
        sec = [(t0 - ov, lo), (t0 + half, zr + lift), (t1 + ov, lo), (t1 + ov, lo + .22), (t0 + half, zr + lift + .22),
               (t0 - ov, lo + .22)]
        if axis == "v":
            solid(m, [[(t, s, z) for t, z in sec] for s in (s0, s1)], color)
        else:
            solid(m, [[(s, t, z) for t, z in sec] for s in (s0, s1)], color)

    def lean(t_lo, z_lo, t_hi, z_hi, s0, s1, ov=.3, color=SLATE):
        """A lean-to roof along v from its low edge (t_lo, z_lo) up to (t_hi, z_hi), 3 cm over the wall's top."""
        slope = (z_hi - z_lo) / abs(t_hi - t_lo)
        sgn = 1 if t_hi > t_lo else -1
        lift = .03 * math.sqrt(1 + slope * slope)
        a = (t_lo - sgn * ov, z_lo + lift - ov * slope)
        b = (t_hi + sgn * .1, z_hi + lift + .1 * slope)
        sec = [a, b, (b[0], b[1] + .22), (a[0], a[1] + .22)]
        solid(m, [[(t, s, z) for t, z in sec] for s in (s0, s1)], color)

    def pinnacle(u, v, z0, half, shaft, spire):
        box(m, u - half, u + half, v - half, v + half, z0, z0 + shaft, BATH)
        lathe(m, u, v, [(z0 + shaft - .03, half * 1.25 * math.sqrt(2)), (z0 + shaft + .12, half * 1.25 * math.sqrt(2)),
                        (z0 + shaft + .13, half * 1.05 * math.sqrt(2)), (z0 + shaft + spire, .02)], BATH, 4)

    # ---- the nave, its front gable and the great window ------------------------------------------------------------------
    slab("v", 0, -1, gable(NU0, NU1, foot(), NE - .07, NR - .07), .3, -NB - .1, RUBBLE)    # the body, its gable lines under the roof
    roof(NU0, NU1, NE, NR, -.4, NB - .3)
    b = foot()
    front = [(4.7, b), (NU1 + .08, b), (NU1 + .08, NE + .05), ((NU0 + NU1) / 2, NR + .5), (NU0 - .08, NE + .05),
             (4.7, NE + .05)]
    slab("v", 0, 1, front, -.55, .08, RUBBLE)
    nc = (NU0 + NU1) / 2
    half = (NU1 - NU0) / 2 + .08
    slab("v", 0, 1, coping(nc - half - .04, nc + half + .04, NE - .05, NR + .4, .45), -.6, .12, BATH)   # the Bath coping
    rose("v", .08, 1, nc, NR - 1.15, .32)                                              # the roundel high in the gable
    window("v", .08, 1, nc, 4.6, 11.3, 14.7, 18.5, 4)
    rose("v", .18, 1, nc, 17.25, .95)                                                   # the head's tracery: a large circle
    for s in (-1, 1):
        rose("v", .18, 1, nc + s * 1.15, 15.45, .5)                                     # and two small ones
    slab("v", .08, 1, rect(5.0, NU1 - .3, 10.15, 10.95), -.06, .07, BATH)            # the blind arcading under the window
    for i in range(12):
        t = 5.35 + (NU1 - 5.95) * (i + .5) / 12
        slab("v", .08, 1, arch(t - .26, t + .26, 10.2, 10.5, 10.82, 3), -.06, .1, SHADE)
    slab("v", .08, 1, rect(5.0, NU1 - .3, 11.0, 11.18), -.06, .12, BATH)
    for t in (6.55, 12.95):                                                            # small two-lights either side of the porch
        window("v", .08, 1, t, .9, 7.5, 8.9, 9.6, 2)
    # the east shoulder: a buttress rising to a pinnacle
    box(m, NU1 - .32, NU1 + .48, -.25, .3, foot(), NE + .2, BATH)
    pinnacle(NU1 + .08, .02, NE + .2, .3, 1.0, 1.2)

    # ---- the porch, its doors and the steps ------------------------------------------------------------------------------
    P0, P1, PV = nc - 2.2, nc + 2.2, .75
    slab("v", 0, 1, gable(P0, P1, foot(), 11.1, 13.4), -.3, PV, BATH)
    slab("v", 0, 1, coping(nc - 2.32, nc + 2.32, 10.95, 13.3, .35), -.25, PV + .1, SHADE)
    slab("v", PV, 1, arch(nc - 1.55, nc + 1.55, FLOOR - .02, 9.3, 11.0, 5), -.05, .06, SHADE)     # the moulded outer arch
    for s in (-1, 1):
        slab("v", PV, 1, arch(nc + s * .68 - .55, nc + s * .68 + .55, FLOOR, 8.8, 9.75, 4), -.05, .1, DOOR)
    slab("v", PV, 1, rect(nc - .1, nc + .1, FLOOR - .04, 9.0), -.05, .14, BATH)              # the middle shaft
    slab("v", PV, 1, disc(nc, 10.25, .5), -.05, .1, BATH)                              # the plain roundel in the tympanum
    pinnacle(nc, PV - .12, 13.5, .13, .3, .7)
    b = foot()
    step = [(PV - .05, b), (PV + 2.45, b)]
    for i in range(6):
        v, z = PV + 2.45 - i * .4, G + (i + 1) * (FLOOR - G) / 6
        step += [(v, z), (v - .4, z)]
    step[-1] = (PV - .05, FLOOR)
    solid(m, [[(u, v, z) for v, z in step] for u in (P0 - .25, P1 + .25)], BATH)
    for u in (P0 - .5, P1 + .1):                                                       # the dwarf walls beside the flight
        box(m, u, u + .4, PV - .2, PV + 2.55, foot(), FLOOR + .5, RUBBLE)
        box(m, u - .05, u + .45, PV - .25, PV + 2.6, FLOOR + .48, FLOOR + .64, BATH)

    # ---- the aisles: lean-tos beside the nave, gabled bays down Rivercourt Road ----------------------------------------------
    b = foot()
    slab("v", 0, -1, [(.12, b), (NU0 + .2, b), (NU0 + .2, NE - .25), (.12, AE)], 4.7, -TV1 + .2, RUBBLE)   # west
    box(m, 4.6, NU0 + .2, -4.8, -.3, foot(), NE - .1, RUBBLE)            # between the tower and the nave, behind the gable
    lean(.12, AE, NU0 + .2, NE - .25, -4.6, TV1 - .6)
    b = foot()
    slab("v", 0, -1, [(NU1 - .2, b), (W, b), (W, AE), (NU1 - .2, NE - .25)], .02, -TV1 + .2, RUBBLE)          # east
    lean(W, AE, NU1 - .2, NE - .25, .25, TV1 - .6)
    # the east aisle's front: two lancets and a gabled door
    for t in (15.55, 17.25):
        window("v", 0, 1, t, .5, 10.7, 12.2, 12.75, 1)
    slab("v", 0, 1, gable(15.3, 17.5, foot(), 8.4, 9.9), -.05, .18, BATH)
    slab("v", .18, 1, arch(15.85, 16.95, G, 7.3, 8.0), -.05, .06, DOOR)
    # the west bays: gablets over traceried windows, buttresses between, lower lights to the hall
    for vc, hw, za, wd in ((-10.3, 2.1, 16.1, 2.2), (-14.75, 1.7, 15.5, 1.6)):
        slab("u", .12, -1, gable(vc - hw, vc + hw, AE - 1.0, AE + .25, za), -5.5, .1, RUBBLE)
        roof(vc - hw, vc + hw, AE + .25, za, .3, 5.6, "u", .2)
        slab("u", .12, -1, coping(vc - hw - .1, vc + hw + .1, AE + .1, za - .05, .3), -.35, .2, BATH)
        window("u", .02, -1, vc, wd, 10.1, AE - .2, za - .75, 3 if wd > 2 else 2)
        if wd > 2:
            rose("u", -.05, -1, vc, AE + .65, .4)
    for v in (-7.85, -12.55, -16.85):
        box(m, -.45, .3, v - .35, v + .35, foot(), 11.6, RUBBLE)
        solid(m, [[(-.48, v + s * .37, 11.55), (.28, v + s * .37, 11.55), (.28, v + s * .37, 12.7), (-.48, v + s * .37, 11.8)]
                  for s in (-1, 1)], BATH)
    for vc in (-6.6, -9.3, -11.3, -13.8, -15.7):
        window("u", .12, -1, vc, .55, 6.7, 8.0, 8.55, 1)

    # ---- the transepts: gables with rose windows over paired lancets, both sides ------------------------------------------
    tvc = (TV0 + TV1) / 2
    solid(m, [[(u, v, z) for v, z in gable(TV0, TV1, foot(), TE - .07, TR - .07)] for u in (.4, W - .4)], RUBBLE)
    roof(TV0, TV1, TE, TR, -.3, 8.0, "u")
    roof(TV0, TV1, TE, TR, 11.5, W + .3, "u")
    for face, out in ((-.06, -1), (W + .06, 1)):
        slab("u", face, out, gable(TV0 - .08, TV1 + .08, foot(), TE + .05, TR + .45), -.5, 0, RUBBLE)
        hw = (TV1 - TV0) / 2 + .08
        slab("u", face, out, coping(tvc - hw - .04, tvc + hw + .04, TE - .05, TR + .35, .45), -.55, .12, BATH)
        rose("u", face, out, tvc, TE + .75, .85)
        for s in (-1, 1):
            window("u", face, out, tvc + s * .85, .55, 10.6, 13.0, 13.6, 1)
            window("u", face, out, tvc + s * 1.1, .6, 6.6, 7.9, 8.5, 1)
        for v in (TV0 + .05, TV1 - .05):
            box(m, *sorted((face - out * .1, face + out * .55)), v - .32, v + .32, foot(), TE - .4, RUBBLE)
            solid(m, [[(face + out * q, v + sv * .32, z) for q, z in ((.58, TE - .45), (-.08, TE - .45), (-.08, TE + .5), (.58, TE - .2))]
                      for sv in (-1.08, 1.08)], BATH)                                        # its weathered stone cap

    # ---- the chancel and the vestries behind ------------------------------------------------------------------------------
    slab("v", 0, -1, gable(CU0, CU1, foot(), CE - .07, CR - .07), -NB - .4, D - .1, RUBBLE)
    roof(CU0, CU1, CE, CR, NB + .2, -D + .25)
    slab("v", -D, -1, gable(CU0 - .08, CU1 + .08, foot(), CE + .05, CR + .4), -.5, .08, RUBBLE)
    window("v", -D - .08, -1, (CU0 + CU1) / 2, 2.4, 9.5, 12.6, 14.9, 3)
    box(m, 0, CU0 + .15, -D, TV0 + .1, foot(), 11.4, RUBBLE)
    box(m, -.06, CU0 + .2, -D - .06, TV0 + .05, 11.35, 11.6, BATH)
    box(m, CU1 - .15, W, -D, TV0 + .1, foot(), 12.9, RUBBLE)
    box(m, CU1 - .2, W + .06, -D - .06, TV0 + .05, 12.85, 13.1, BATH)
    for vc in (-25.3, -27.8):
        window("u", 0, -1, vc, .7, 7.0, 9.2, 9.8, 1)

    # ---- the tower ---------------------------------------------------------------------------------------------------------
    TB0, TB1 = .3, 4.65                    # the body between the buttresses (u, and -v)
    box(m, TB0, TB1, -TB1, -TB0, foot(), TC, RUBBLE)
    for cu in (0, 1):
        for cv in (0, 1):
            for j, (z0, z1, inset) in enumerate(((None, 10.45, 0), (10.4, 16.4, .1), (16.35, TC + .02, .22))):
                reach = 1.05 - .03 * j
                u0 = TW0 + inset if cu == 0 else TW1 - reach
                u1 = TW0 + reach if cu == 0 else TW1 - inset
                v1 = -(TW0 + inset) if cv == 0 else -(TW1 - reach)
                v0 = -(TW0 + reach) if cv == 0 else -(TW1 - inset)
                box(m, u0, u1, v0, v1, z0 if z0 is not None else foot(), z1, BATH if z0 and z0 > 16 else RUBBLE)
    for z in (10.3, 16.25):                                                             # string courses
        box(m, TB0 - .12, TB1 + .12, -TB1 - .12, -TB0 + .12, z, z + .22, BATH)
    box(m, TW0 - .1, TW1 + .1, -TW1 - .1, -TW0 + .1, TC - .05, TC + .3, BATH)          # the cornice
    # the faces: (axis, plane, outward, centre)
    tc = (TB0 + TB1) / 2
    faces = {"N": ("v", -TB0, 1, tc), "S": ("v", -TB1, -1, tc), "W": ("u", TB0, -1, -tc), "E": ("u", TB1, 1, -tc)}
    for i, (name, (axis, face, out, c)) in enumerate(faces.items()):
        # the belfry: paired tall louvred lights under one hood
        slab(axis, face, out, arch(c - 1.25, c + 1.25, 16.55, 19.2, 20.6, 4), -.05, .07, BATH)
        for s in (-1, 1):
            slab(axis, face, out, arch(c + s * .58 - .4, c + s * .58 + .4, 16.8, 19.3, 20.1, 3), -.05, .1, LOUVRE)
        if name in "NW":                                                               # the paired lancets of the stage below
            for s in (-1, 1):
                window(axis, face, out, c + s * .65, .5, 11.0, 13.2, 13.7, 1)
        # the clock gablet over the cornice, a dial on the King Street and Rivercourt Road faces
        slab(axis, face - out * .1, out, gable(c - 1.6, c + 1.6, TC + .1 + .01 * i, TC + .15, TC + 3.3), -1.0, .2, BATH)
        if name in "NW":
            slab(axis, face - out * .1, out, disc(c, TC + 1.45, .78, 16), -.05, .26, GILT)
            slab(axis, face - out * .1, out, disc(c, TC + 1.45, .66, 16), -.05, .29, DIAL)
            hand(axis, face - out * .1, out, c, TC + 1.45, 1.2, .5, .32)
            hand(axis, face - out * .1, out, c, TC + 1.45, -.6, .36, .34)
    # the gabled door in the King Street face
    axis, face, out, c = faces["N"]
    slab(axis, face, out, gable(c - 1.05, c + 1.05, G - .3, G + 3.3, G + 4.4), -.05, .14, BATH)
    slab(axis, face, out, arch(c - .6, c + .6, G, G + 2.25, G + 3.0), -.05, .2, DOOR)
    window("u", TB0, -1, -tc, .45, 6.6, 8.6, 9.0, 1)                                     # a small light to Rivercourt Road
    for u in (TW0 + .45, TW1 - .45):                                                    # the corner pinnacles
        for v in (-(TW0 + .45), -(TW1 - .45)):
            pinnacle(u, v, TC + .28, .3, 2.6, .55)                                     # blunt capped shafts

    # the spire: octagonal knapped flint with stone quoins up its eight arrises, a lucarne on each cardinal face, the vane
    r0 = 2.2
    rz = lambda z: r0 * (SPIRE - z) / (SPIRE - TC)
    lathe(m, tc, -tc, [(TC + .2, r0), (SPIRE, .04)], RUBBLE, 8)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        m.beam((tc + r0 * math.cos(a), -tc + r0 * math.sin(a), TC + .2),
               (tc + rz(SPIRE - 1.2) * math.cos(a), -tc + rz(SPIRE - 1.2) * math.sin(a), SPIRE - 1.2), .06, BATH, 4)
    zl = 26.8
    ap = rz(zl) * math.cos(math.pi / 8)
    for i in range(4):
        a = i * math.pi / 2
        nu, nv = math.cos(a), math.sin(a)
        rings = []
        for s in (ap - .45, ap + .2):   # tall, near-flush, stone-framed, with a long lancet slit
            rings.append([(tc + nu * s - nv * t, -tc + nv * s + nu * t, z) for t, z in gable(-.4, .4, zl, zl + 1.7, zl + 2.5)])
        solid(m, rings, BATH)
        rings = []
        for s in (ap + .15, ap + .25):
            rings.append([(tc + nu * s - nv * t, -tc + nv * s + nu * t, z) for t, z in arch(-.1, .1, zl + .3, zl + 1.6, zl + 1.85, 2)])
        solid(m, rings, LOUVRE)
    m.beam((tc, -tc, SPIRE - .3), (tc, -tc, SPIRE + .92), .035, GILT, 4)
    m.beam((tc - .32, -tc, SPIRE + .45), (tc + .32, -tc, SPIRE + .45), .025, GILT, 4)
    m.beam((tc, -tc - .05, SPIRE + .85), (tc, -tc + .45, SPIRE + .85), .06, GILT, 4)

    # ---- into the survey frame: u along the front from OSM vertex 0 toward vertex 3, v toward King Street ----------------------
    out = [tuple(q) for q in p["outline"]]
    (ax, ay), (dx, dy) = out[0], out[3]
    span = math.hypot(dx - ax, dy - ay)
    eu = ((dx - ax) / span, (dy - ay) / span)
    ev = (-eu[1], eu[0])                     # a quarter turn anticlockwise from u: out of the front, toward the street
    m.verts = [(ax + u * eu[0] + v * ev[0], ay + u * eu[1] + v * ev[1], z) for u, v, z in m.verts]
    return m
