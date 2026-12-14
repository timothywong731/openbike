"""Fortnum & Mason, 181 Piccadilly (OSM way 211484721; no NHLE entry in the footprint). The 1920s store: a ground storey of arched
shop windows in eau-de-nil frames between stone piers under a pale green canopy, five storeys of red brick over it (four under the
main modillion cornice, one above), rusticated Portland stone quoins and a rusticated rounded corner on Duke Street St James's, a
stone band over the first floor, two pedimented aedicules with balconies on the second, a slate mansard with dormers. The projecting
clock over the entrance: a case with a round dial between two small pavilions with onion cupolas, on gilt consoles (plain form, no
figures). The OSM way also takes in 185-186 Piccadilly to the east: four storeys of red brick under a mansard, green arched shop
fronts and a cast-iron balcony. A brand: modelled by shape, materials and colour only; the one fascia carries the generic trade
word GROCERS (owner direction 2026-12-14).

Look from Wikimedia Commons / Geograph photographs (look-only, never traced): "Fortnum and Mason Piccadilly Exterior Nov 2020.jpg"
(the front square on: seven bays between the quoins, aedicules in the second and sixth, the clock in the fourth, the cornice under
the fifth storey, the mansard's seven dormers), "View of Fortnum and Mason from Piccadilly - geograph.org.uk - 2929032.jpg" (the
brick, the canopy and its central fascia, the arches), "Fortnum ^ Mason on Piccadilly - geograph.org.uk - 3154318.jpg" (the
rusticated corner on Duke Street), "Fortnum ^ Mason, Piccadilly, London - geograph.org.uk - 7778028.jpg" (185-186: green arches,
the balcony) and "Clock, Fortnum ^ Mason, Piccadilly W1 - geograph.org.uk - 2835717.jpg" (the clock's case, dial, cupolas, consoles).

Survey frame (albert_bridge_survey.json "fortnum-and-mason"): x across, y along bearing 331.9 deg, +y at Piccadilly (OSM edge A-B),
-x Duke Street St James's, -y Jermyn Street, +x the party wall with Hatchards. EA LiDAR: Piccadilly pavement 18.5-18.7 m OD, Jermyn
Street 16.7-17.1. The DSM (1 m) gives the massing kept here: the store's U (the Duke Street wing x < -4, the Piccadilly range
y > 14 to x 2.5, the Jermyn Street range y < -3) at 44 m OD to the mansard's foot and 47-48 m on its ridge (DSM top 48.55); 185-186
(x > 2.5, y > 14) at 37-39 m; a strip along the party wall at 38-42 m; the light-well roofs between at 28-33 m.
"""
import math

from city_landmarks import arcade, ccw, clip, lathe, prism, solid
from _lettering import inscription
from urban import KitMesh

INSCRIPTIONS = {"fortnum-and-mason": [("GROCERS", "generic trade word, owner direction 2026-12-14")]}
FINISH = {"fm-brick": "8c3f2f", "fm-nil": "a6d3bf", "fm-dial": "e2eadc", "fm-sash": "efebe2"}

FLOORS = [(24.7, 27.4), (29.0, 31.8), (32.6, 34.9), (35.6, 37.8), (40.2, 42.5)]   # first to fifth storeys
E_FLOORS = [(24.6, 27.3), (28.2, 30.6), (31.6, 33.9)]                             # 185-186
QUOIN = (24.2, 38.35)
MANSARD = (43.75, .35, 48.3, 2.3)        # foot z, inset; top z, inset
E_MANSARD = (35.75, .3, 39.0, 1.9)


def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def lbox(m, f, u0, u1, w0, w1, z0, z1, color):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color)


def lslab(m, f, section, w0, w1, color):
    """A section in the frame's u-z run from w0 to w1 inward."""
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color)


def off(poly, d):
    """A counter-clockwise polygon offset outward by d (inward when negative), mitred."""
    out = []
    for i, p1 in enumerate(poly):
        e1, e2 = frame(poly[i - 1], p1), frame(p1, poly[(i + 1) % len(poly)])
        a = (p1[0] - e1[4] * d, p1[1] - e1[5] * d)
        b = (p1[0] - e2[4] * d, p1[1] - e2[5] * d)
        cross = e1[2] * e2[3] - e1[3] * e2[2]
        if abs(cross) < 1e-9:
            out.append(a)
            continue
        s = ((b[0] - a[0]) * e2[3] - (b[1] - a[1]) * e2[2]) / cross
        out.append((a[0] + s * e1[2], a[1] + s * e1[3]))
    return out


def at_x(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def bays(u0, u1, n):
    return [u0 + (u1 - u0) * (k + .5) / n for k in range(n)]


def window(m, f, c, half, z0, z1, proud=0.0):
    """A white sash frame with its dark glass standing proud of it, proud metres out from the wall face."""
    lbox(m, f, c - half, c + half, -.03 - proud, .12, z0, z1, "fm-sash")
    lbox(m, f, c - half + .1, c + half - .1, -.06 - proud, .1, z0 + .1, z1 - .1, "window-dark")


def rusticate(m, f, u0, u1, z0, z1, at_end, dz):
    """Rusticated quoins on an edge (u0..u1 the long stones, short ones 0.65 of that from the corner), joints 8 cm; at_end: the
    corner is at u1. u0, u1 both given for an all-stone face (the rounded corners)."""
    z, k = z0 + dz, 0
    while z + .62 <= z1:
        a, b = u0, u1
        if at_end is not None and k % 2:
            if at_end:
                a = u1 - .65 * (u1 - u0)
            else:
                b = u0 + .65 * (u1 - u0)
        lbox(m, f, a, b, -.1, .05, z, z + .62, "portland")
        z, k = z + .7, k + 1


def dormer(m, f, c, foot, inset, slope, color="fm-sash"):
    dm = lambda z: inset + (z - foot) * slope
    w0 = dm(foot + .25) - .06
    lbox(m, f, c - .6, c + .6, w0, w0 + 2.3, foot + .03, foot + 2.65, color)
    lbox(m, f, c - .38, c + .38, w0 - .04, w0 + .2, foot + .35, foot + 2.25, "window-dark")
    lbox(m, f, c - .72, c + .72, w0 - .1, w0 + 2.5, foot + 2.6, foot + 2.85, "slate")


def letters(m, f, words, width, u, w, z, cap):
    """Raised letters on a face of frame f at (u, w), facing out (inscription builds them facing -y)."""
    t = KitMesh()
    inscription(t, words, width, 0, z, "gilt", cap=cap)
    ox, oy = -f[4], -f[5]
    ang = math.atan2(ox, -oy)
    c, s = math.cos(ang), math.sin(ang)
    px, py = pt(f, u, w)
    base = len(m.verts)
    m.verts += [(px + x * c - y * s, py + x * s + y * c, z_) for x, y, z_ in t.verts]
    m.faces += [tuple(base + i for i in face) for face in t.faces]
    m.finishes += t.finishes


def clock(m, f, c):
    """The projecting clock over the entrance, in the middle bay, drawn at second-storey height (the caller lowers it 1.2 m)."""
    lbox(m, f, c - .75, c + .75, -1.0, .05, 29.3, 31.9, "fm-nil")                                # the case
    lslab(m, f, [(c - .8, 31.85), (c + .8, 31.85), (c + .55, 32.25), (c, 32.45), (c - .55, 32.25)], -1.05, .03, "gilt")
    m.beam((*pt(f, c, -.95), 30.6), (*pt(f, c, -1.09), 30.6), .62, "gilt", 12)                 # bezel
    m.beam((*pt(f, c, -1.0), 30.6), (*pt(f, c, -1.13), 30.6), .5, "fm-dial", 12)               # dial
    lbox(m, f, c - .03, c + .03, -1.17, -1.11, 30.6, 31.0, "iron")                               # hands
    lbox(m, f, c, c + .3, -1.16, -1.1, 30.57, 30.63, "iron")
    lathe(m, *pt(f, c, -.55), [(28.6, .04), (29.0, .2), (29.4, .35)], "gilt", 6)                 # pendant
    for side in (-1, 1):                                                                         # the pavilions
        u = c + side * 1.25
        lathe(m, *pt(f, u, -.3), [(28.5, .08), (29.6, .5)], "gilt", 4)                           # console
        lbox(m, f, u - .4, u + .4, -.8, .05, 29.55, 31.4, "fm-nil")
        lbox(m, f, u - .48, u + .48, -.88, .03, 31.35, 31.55, "gilt")
        lathe(m, *pt(f, u, -.38), [(31.5, .3), (31.75, .34), (32.0, .26), (32.25, .1), (32.55, .03)], "fm-nil", 8)
        m.beam((*pt(f, u, -.38), 32.5), (*pt(f, u, -.38), 32.95), .04, "gilt", 4)


def aedicule(m, f, c):
    """A second-storey window in a pedimented stone frame over a balcony; the first-storey window under it in an architrave."""
    lbox(m, f, c - .85, c + .85, -.15, .05, 28.6, 32.2, "portland")
    lslab(m, f, [(c - 1.0, 32.15), (c + 1.0, 32.15), (c, 32.5)], -.22, .03, "portland")
    lbox(m, f, c - .95, c + .95, -.6, .02, 28.45, 28.65, "portland")
    lbox(m, f, c - .9, c + .9, -.58, -.5, 28.6, 29.5, "iron")
    window(m, f, c, .55, *FLOORS[1], proud=.15)
    lbox(m, f, c - .75, c + .75, -.1, .05, 24.5, 27.6, "portland")
    window(m, f, c, .55, *FLOORS[0], proud=.1)


def fortnum_and_mason(p):
    m = KitMesh()
    out = ccw([tuple(v) for v in p["outline"]])
    A, B, C, D, E, F = out
    base = p["ground_min"] - .3
    P1, P2 = at_x(A, B, 2.5), at_x(E, F, 16.5)
    main = [P1, B, C, D, E, P2, (16.5, -3.0), (-4.0, -3.0), (-4.0, 14.0), (2.5, 14.0)]
    assert ccw(main) == main
    east = off(clip(clip(out, lambda q: q[0] - 2.4), lambda q: q[1] - 13.9), -.04)        # 185-186 Piccadilly
    strip = off(clip(clip(out, lambda q: q[0] - 16.4), lambda q: 14.1 - q[1]), -.08)       # along the party wall
    NF, BC, CD, DE, EF = (frame(a, b) for a, b in ((A, B), (B, C), (C, D), (D, E), (E, F)))
    u1, u2 = math.dist(A, P1), math.dist(E, P2)

    # Massing: the ground storey under everything (the arcades face it on the streets; brick on the party wall), the brick blocks
    # over it, the light wells' roofs
    prism(m, off(out, .12), base, 23.6, "fm-brick")
    prism(m, main, 23.4, 43.4, "fm-brick")
    prism(m, east, 23.38, 35.0, "fm-brick")
    prism(m, strip, 23.36, 40.0, "fm-brick")
    prism(m, off(strip, .05), 39.95, 40.2, "portland-shade")
    prism(m, [(-4.1, -3.1), (16.6, -3.1), (16.6, 14.1), (-4.1, 14.1)], 23.34, 31.0, "lead-dark")
    prism(m, off(out, .2), 23.55, 24.15, "portland")                                           # band over the shop fronts
    prism(m, off(main, .08), 28.15, 28.55, "portland")                                         # band over the first storey
    solid(m, [[(*q, z) for q in off(main, d)] for d, z in ((.03, 38.35), (.45, 38.8), (.95, 39.35), (.95, 39.75))], "portland")
    solid(m, [[(*q, z) for q in off(main, d)] for d, z in ((.03, 43.2), (.3, 43.45), (.3, 43.8))], "portland")
    solid(m, [[(*q, z) for q in off(east, d)] for d, z in ((-.01, 34.95), (.45, 35.4), (.55, 35.8))], "portland")

    # Mansards
    foot, inset, top, inset2 = MANSARD
    solid(m, [[(*q, foot) for q in off(main, -inset)], [(*q, top) for q in off(main, -inset2)]], "slate")
    slope = (inset2 - inset) / (top - foot)
    efoot, einset, etop, einset2 = E_MANSARD
    solid(m, [[(*q, efoot) for q in off(east, -einset)], [(*q, etop) for q in off(east, -einset2)]], "slate")
    eslope = (einset2 - einset) / (etop - efoot)

    # Ground storey: arched shop windows, eau-de-nil on Piccadilly and the corner, stone on Duke Street and Jermyn Street
    # bays: 7 on Piccadilly counted in the photos; 14 on Duke Street and 10 on Jermyn Street assumed (the front's 3 m pitch over
    # the survey edges, no photo checked)
    front_bays = bays(u1 + 1.2, NF[6] - 1.2, 7)
    east_bays = bays(.4, u1 - .2, 4)
    duke_bays = bays(1.2, CD[6] - 1.2, 14)
    back_bays = bays(1.2, u2 - 1.2, 10)
    for i, (f, arches, color) in enumerate((
            (NF, [(c, .85, 21.4) for c in front_bays] + [(c, 1.3, 21.0) for c in east_bays], "fm-nil"),
            (BC, [(BC[6] / 2, .8, 21.3)], "fm-nil"),
            (CD, [(c, .8, 21.2) for c in duke_bays], "portland"),
            (DE, [(DE[6] / 2, .8, 21.0)], "portland"),
            (EF, [(c, .8, 20.6) for c in back_bays], "portland"))):
        holes = [(c - h, c + h, s, s + h) for c, h, s in sorted(arches)]
        lslab(m, f, arcade(0, f[6], base - .04, 23.7 + .013 * i, holes, 6), -.32, -.1, color)
        for c, h, s in arches:
            lbox(m, f, c - h + .02, c + h - .02, -.2, 0, base - .08, s + h - .05, "window-dark")
    for k in range(8):                                                                         # stone piers between the arches
        u = u1 + 1.2 + (NF[6] - 2.4 - u1) * k / 7
        lbox(m, NF, u - .25, u + .25, -.42, -.2, base - .12, 22.8, "portland")

    # The canopy along the store's front, its fascia with the trade word over the entrance
    lbox(m, NF, u1 + .3, NF[6] - .3, -1.8, -.05, 22.95, 23.25, "fm-nil")
    lbox(m, NF, u1 + .28, NF[6] - .28, -1.85, -1.65, 22.7, 23.3, "fm-nil")
    mid = front_bays[3]
    lbox(m, NF, mid - 1.9, mid + 1.9, -1.6, -1.45, 23.2, 24.0, "fm-nil")
    letters(m, NF, "GROCERS", 3.4, mid, -1.6, 23.6, .45)

    # Quoins and the two rounded corners, all rusticated
    q0, q1 = QUOIN
    rusticate(m, NF, u1 + .03, u1 + 1.1, q0, q1, False, 0)          # .03: clear of the side wall's plane
    rusticate(m, NF, NF[6] - 1.1, NF[6], q0, q1, True, 0)
    rusticate(m, BC, 0, BC[6], q0, q1, None, .012)
    rusticate(m, CD, 0, 1.0, q0, q1, False, .024)
    rusticate(m, CD, CD[6] - 1.0, CD[6], q0, q1, True, .024)
    rusticate(m, DE, 0, DE[6], q0, q1, None, .012)
    rusticate(m, EF, 0, 1.0, q0, q1, False, 0)
    rusticate(m, EF, u2 - 1.0, u2 - .03, q0, q1, True, 0)

    # Windows: the Piccadilly front (aedicules in bays 2 and 6, the clock in bay 4), the corners, Duke Street, Jermyn Street,
    # the light wells over their roofs
    for k, c in enumerate(front_bays):
        if k in (1, 5):
            aedicule(m, NF, c)
        for j, (z0, z1) in enumerate(FLOORS):
            if (k in (1, 5) and j < 2) or (k == 3 and j == 1):
                continue
            window(m, NF, c, .5, z0, z1)
    t = KitMesh()                       # the clock, 1.2 m down: across the first/second-storey junction, as in the photos
    clock(t, NF, mid)
    base_i = len(m.verts)
    m.verts += [(x, y, z - 1.2) for x, y, z in t.verts]
    m.faces += [tuple(base_i + i for i in face) for face in t.faces]
    m.finishes += t.finishes
    for f in (BC, DE):
        for z0, z1 in FLOORS:
            window(m, f, f[6] / 2, .5, z0, z1, proud=.1)
    for f, us in ((CD, duke_bays), (EF, back_bays)):
        for c in us:
            for z0, z1 in FLOORS:
                window(m, f, c, .55, z0, z1)
    for z0, z1 in FLOORS[:4]:
        window(m, EF, (u2 + EF[6]) / 2, .5, z0, z1)
    for i, n in ((6, 6), (7, 5), (8, 2)):
        f = frame(main[i], main[(i + 1) % len(main)])
        for c in bays(.8, f[6] - .8, n):
            for z0, z1 in FLOORS[2:]:
                window(m, f, c, .5, z0, z1)

    # 185-186: windows with stone hoods, the balcony along the first storey
    lbox(m, NF, .3, u1 - .3, -.7, .05, 24.1, 24.3, "portland")
    lbox(m, NF, .32, u1 - .32, -.68, -.6, 25.05, 25.2, "iron")
    for k in range(13):
        u = .4 + (u1 - .8) * k / 12
        lbox(m, NF, u - .03, u + .03, -.67, -.61, 24.28, 25.08, "iron")
    for c in bays(.6, u1 - .6, 5):
        for j, (z0, z1) in enumerate(E_FLOORS):
            window(m, NF, c, .55, z0, z1, proud=-.04)
            if j == 0:
                lbox(m, NF, c - .8, c + .8, -.12, .05, 27.35, 27.65, "portland")
        dormer(m, NF, c, efoot, einset + .04, eslope)

    # Dormers in the main mansard
    for f, us in ((NF, front_bays), (BC, [BC[6] / 2]), (CD, duke_bays), (DE, [DE[6] / 2]), (EF, back_bays)):
        for c in us:
            dormer(m, f, c, foot, inset, slope)

    # Chimney stacks on the roof (positions assumed: on the wings' ridges, inside the mansard's flat top; not from the DSM)
    for x, y in ((-12.0, 8.0), (-12.0, -10.0), (0.0, -14.0), (10.0, -14.0)):
        prism(m, [(x - 1.2, y - .5), (x + 1.2, y - .5), (x + 1.2, y + .5), (x - 1.2, y + .5)], 48.0, 49.3, "fm-brick")
        prism(m, [(x - 1.35, y - .65), (x + 1.35, y - .65), (x + 1.35, y + .65), (x - 1.35, y + .65)], 49.25, 49.5,
              "portland-shade")
    return m


MODELS = {"fortnum-and-mason": fortnum_and_mason}
