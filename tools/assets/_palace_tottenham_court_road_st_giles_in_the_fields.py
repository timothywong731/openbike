"""St Giles-in-the-Fields, St Giles High Street (Historic England 1245864, grade I): Henry Flitcroft, 1731-33, Portland stone.
A plain Palladian box: the ground storey rusticated to a band at the gallery level, plain ashlar over it with rusticated quoins,
round-headed gallery windows with keystones and small flat-arched windows under them, a modillion cornice and blocking course;
five nave bays and the vestibule bay at the west, each side's west bay holding a door in a Gibbs surround; the west front's
pedimented centre (the door, the semicircular-headed window between round-headed niches, square niches over them, and
H FLITCROFT ARCHITECTUS on the frieze), the east end's full-width pediment over the Venetian window. The steeple rises behind the
west pediment: a rusticated base, the belfry with round-headed openings between coupled pilasters, the clock stage with urns at
its corners where the square turns octagonal, the octagonal lantern with engaged columns at the angles under an entablature broken
forward at each, and the banded obelisk spire with its gilt ball and vane, the spire a rider sees over the Denmark Street roofs.
Proportions: the list entry, the Survey of London vol. 5 pt 2 (1914) pp. 127-140 (interior 102 by 57 ft 6 in, the steeple "about
150 feet in height"), the EA LiDAR DSM (blocking course 37-38 m OD, roof ridge 40.5-41 m, lantern 59-63 m, spire 69 m, the
steeple centred about 4 m inside the west wall) and look-only Commons photographs (content/landmarks/SOURCES.md).
Built in a local frame squared to the OSM outline's long sides (u across, v along, +v the west front on St Giles High Street),
then turned into the survey frame. The OSM outline sits about 3.5 m east of the body the DSM sees; the model fills the outline.
From the DSM: the heights (blocking course, ridge, the steeple's stages); estimated from the photographs: the bays, the window and
niche sizes, the band and the steeple's stage heights between the DSM's readings.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lettering import inscription
from city_landmarks import box, lathe, prism, slab_y, solid
from urban import KitMesh

FINISH = {"stg-stone": "d8ccb3", "stg-trim": "c5b89f", "stg-joint": "978c7b", "stg-niche": "a69a86", "stg-louvre": "4a4540",
          "stg-dial": "ece6d8", "stg-ink": "2b2a2e", "stg-copper": "7f9488"}
INSCRIPTIONS = {"st-giles-in-the-fields": [
    ("H FLITCROFT ARCHITECTUS", "NHLE list entry 1245864: carved on the entablature of the west front's pedimented centre"),
]}
TOPS = {"st-giles-in-the-fields": (71.62, "the steeple: about 150 ft (45.72 m) over the west front's ground, 25.9 m OD on the EA "
                                          "DTM (Survey of London vol. 5 pt 2, 1914, p. 131); the 1 m LiDAR DSM's 68.56 m max "
                                          "catches the obelisk spire about 2.5 m under its tip but misses its ball and vane")}

STONE, TRIM, JOINT, NICHE, LOUVRE, GLASS_ = "stg-stone", "stg-trim", "stg-joint", "stg-niche", "stg-louvre", "window-dark"
G = 25.9                     # the west front's ground (DTM), the heights' datum
TOP = G + 150 * .3048


def stg_plate(m, o, ang, pts, n0, n1, color):
    """A section pts (s along the face, z) on a vertical face through o whose outward normal points at ang (radians, local
    frame), from n0 to n1 out of the face."""
    d, t = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
    solid(m, [[(o[0] + d[0] * n + t[0] * s, o[1] + d[1] * n + t[1] * s, z) for s, z in pts] for n in (n0, n1)], color)


def stg_rect(s0, s1, z0, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


def stg_round(w, z0, z1, k=8):
    """A round-headed opening w wide from z0 to its crown z1, centred on s = 0."""
    r, zs = w / 2, z1 - w / 2
    return [(-r, z0), (r, z0)] + [(r * math.cos(math.pi * i / k), zs + r * math.sin(math.pi * i / k)) for i in range(k + 1)]


def stg_window(m, o, ang, w, z0, z1, glass=GLASS_):
    """A gallery window: the round-headed light in its moulded architrave, the keystone, impost blocks and the sill."""
    zs = z1 - w / 2
    stg_plate(m, o, ang, stg_round(w + .36, z0 - .18, z1 + .18), -.04, .07, TRIM)
    stg_plate(m, o, ang, stg_round(w, z0, z1), -.05, .1, glass)
    stg_plate(m, o, ang, [(-.2, z1 + .02), (.2, z1 + .02), (.27, z1 + .4), (-.27, z1 + .4)], -.03, .15, TRIM)
    for s in (-1, 1):
        stg_plate(m, o, ang, stg_rect(s * (w / 2 + .02) - .14, s * (w / 2 + .02) + .14, zs - .16, zs + .04), -.03, .12, TRIM)
    stg_plate(m, o, ang, stg_rect(-w / 2 - .32, w / 2 + .32, z0 - .32, z0 - .17), -.03, .17, TRIM)


def stg_flat(m, o, ang, w, z0, z1):
    """A ground-storey window: square-headed under its flat arch of voussoirs."""
    stg_plate(m, o, ang, stg_rect(-w / 2 - .12, w / 2 + .12, z0 - .12, z1 + .01), -.04, .06, TRIM)
    stg_plate(m, o, ang, stg_rect(-w / 2, w / 2, z0, z1), -.05, .09, GLASS_)
    stg_plate(m, o, ang, [(-w / 2 - .22, z1 + .02), (w / 2 + .22, z1 + .02), (w / 2 + .45, z1 + .55), (-w / 2 - .45, z1 + .55)],
              -.03, .08, TRIM)


def stg_gibbs(m, o, ang, w, z0, z1):
    """A door in a Gibbs surround: the architrave, three blocks up each jamb, the triple keystone and a cornice over."""
    stg_plate(m, o, ang, stg_rect(-w / 2 - .14, w / 2 + .14, z0, z1 + .14), -.04, .07, TRIM)
    stg_plate(m, o, ang, stg_rect(-w / 2, w / 2, z0 + .01, z1), -.05, .09, JOINT)
    h = (z1 - z0) / 5
    for s in (-1, 1):
        for k in (0, 2, 4):
            a = w / 2 + .05
            stg_plate(m, o, ang, sorted_rect(s * (a - .05), s * (a + (.42 if k % 4 == 0 else .3)), z0 + k * h + .045,
                                             z0 + (k + 1) * h - .015), -.03, .15, TRIM)
    stg_plate(m, o, ang, [(-.3, z1 - .25), (.3, z1 - .25), (.4, z1 + .5), (-.4, z1 + .5)], -.03, .17, TRIM)
    stg_plate(m, o, ang, stg_rect(-w / 2 - .6, w / 2 + .6, z1 + .5, z1 + .75), -.03, .3, TRIM)


def sorted_rect(s0, s1, z0, z1):
    return stg_rect(min(s0, s1), max(s0, s1), z0, z1)


def stg_bands(m, u0, u1, v0, v1, z0, z1, step=.56, out=.05, lift=0.0):
    """Rusticated courses: proud bands round a block, their joints the darker wall behind."""
    k = 0
    while z0 + step * (k + 1) <= z1 + 1e-6:
        box(m, u0 - out, u1 + out, v0 - out, v1 + out, z0 + step * k + .06 + lift, z0 + step * (k + 1) + lift, STONE)
        k += 1


def stg_quoins(m, cu, cv, su, sv, z0, n, out=.06):
    """Rusticated quoins at the corner (cu, cv), su and sv the corner's outward signs: long and short blocks in turn."""
    for k in range(n):
        a, b = (1.0, .6) if k % 2 == 0 else (.6, 1.0)
        u0, u1 = sorted((cu - su * a, cu + su * out))
        v0, v1 = sorted((cv - sv * b, cv + sv * out))
        box(m, u0, u1, v0, v1, z0 + k * .6, z0 + k * .6 + .56, STONE)


def stg_urn(m, x, y, z, k=1.0):
    lathe(m, x, y, [(z, .26 * k), (z + .22 * k, .26 * k), (z + .3 * k, .14 * k), (z + .62 * k, .33 * k), (z + .95 * k, .22 * k),
                    (z + 1.05 * k, .1 * k), (z + 1.3 * k, .03 * k)], STONE, 8)


def stg_pediment(m, uc, half, zc, rise, v_face, out, depth):
    """A pediment on an end wall at v = v_face facing out (+1 west, -1 east): the tympanum and its raking cornice."""
    apex = zc + rise
    lo, hi = sorted((v_face - out * depth, v_face))
    slab_y(m, [(uc - half, zc), (uc + half, zc), (uc, apex)], lo, hi, STONE)
    k = .5 / half * rise                                  # the raking cornice runs out past the corners on the slope
    lo, hi = sorted((v_face - out * (depth - .3), v_face + out * .55))
    slab_y(m, [(uc - half - .5, zc - k + .02), (uc, apex), (uc + half + .5, zc - k + .02), (uc + half + .5, zc - k + .5),
               (uc, apex + .48), (uc - half - .5, zc - k + .5)], lo, hi, TRIM)


def st_giles(p):
    out = [tuple(q) for q in p["outline"]]
    a, b = out[3], out[4]                                 # the south side, the outline's longest edge
    th = math.atan2(b[0] - a[0], b[1] - a[1])
    cx, cy = sum(q[0] for q in out) / len(out), sum(q[1] for q in out) / len(out)
    cs, sn = math.cos(th), math.sin(th)
    local = lambda q: ((q[0] - cx) * cs - (q[1] - cy) * sn, (q[0] - cx) * sn + (q[1] - cy) * cs)
    base = p["ground_min"] - .15
    m = KitMesh()

    uc, HW = .16, 9.9                                     # the body: its centre line across and half width
    VE, VW, VP = -20.05, 13.55, 14.09                     # the east wall, the west front's outer bays, its pedimented centre
    PH = 5.07                                             # the centre's half width
    BAND, ZE, ZC, ZB = G + 4.45, G + 10.4, G + 11.35, G + 11.85   # gallery band, frieze foot, cornice top, blocking course top
    W0, W1 = uc - HW, uc + HW

    prism(m, [local(q) for q in out], base, G + .35, TRIM)          # the plinth on the exact outline
    # the low east annex in the outline's north-east step (the DSM reads it about 4.5 m high)
    box(m, -10.0, -1.0, -21.15, VE + .15, base + .01, G + 3.9, STONE)
    box(m, -10.05, -.95, -21.2, VE + .1, G + 3.88, G + 4.2, TRIM)

    # ---- the body: rusticated ground storey, band, ashlar, entablature ---------------------------------------------------------
    box(m, W0, W1, VE, VW, base + .02, BAND + .15, JOINT)
    box(m, W0 + .01, W1 - .01, VE + .01, VW - .01, BAND + .05, ZE, STONE)
    stg_bands(m, W0, W1, VE, VW, G + .5, BAND - .02)
    box(m, uc - PH, uc + PH, VW - .3, VP, base + .03, BAND + .16, JOINT)          # the west front's centre
    box(m, uc - PH + .01, uc + PH - .01, VW - .3, VP - .01, BAND + .06, ZE - .01, STONE)
    stg_bands(m, uc - PH, uc + PH, VW - .3, VP, G + .5, BAND - .02, lift=.01)
    box(m, W0 - .16, W1 + .16, VE - .16, VW + .16, BAND, BAND + .4, TRIM)          # the band at the gallery level
    box(m, uc - PH - .16, uc + PH + .16, VW - .2, VP + .16, BAND + .01, BAND + .41, TRIM)
    box(m, W0 - .04, W1 + .04, VE - .04, VW + .04, ZE - .02, ZC - .38, STONE)      # architrave and frieze
    box(m, W0 - .25, W1 + .25, VE - .25, VW + .25, ZC - .4, ZC - .2, TRIM)         # the cornice's bed moulding and modillions
    box(m, W0 - .5, W1 + .5, VE - .5, VW + .5, ZC - .22, ZC, TRIM)                 # its corona
    box(m, uc - PH - .04, uc + PH + .04, VW - .2, VP + .04, ZE - .013, ZC - .373, STONE)
    box(m, uc - PH - .25, uc + PH + .25, VW - .1, VP + .25, ZC - .393, ZC - .193, TRIM)
    box(m, uc - PH - .5, uc + PH + .5, VW, VP + .5, ZC - .213, ZC + .007, TRIM)
    box(m, W0 - .05, W1 + .05, VE + .5, VW + .05, ZC - .02, ZB, STONE)             # the blocking course

    # quoins: the body's corners, the west centre's corners and the vestibule bay's break in each side
    for su, cu in ((-1, W0), (1, W1)):
        for sv, cv in ((-1, VE), (1, VW)):
            stg_quoins(m, cu, cv, su, sv, BAND + .46, 9)
        stg_quoins(m, uc + su * PH, VP, su, 1, BAND + .46, 9)
        for k in range(9):
            w = .5 if k % 2 == 0 else .3
            lo, hi = sorted((cu - su * .1, cu + su * .06))
            box(m, lo, hi, 5.85 - w, 5.85 + w, BAND + .46 + k * .6, BAND + .46 + k * .6 + .56, STONE)

    # the sides: five nave bays and the vestibule bay, gallery windows over the ground storey's flat-arched ones
    bays = [-19.3 + (k + .5) * (24.6 / 5) for k in range(5)]
    for su, cu in ((-1, W0), (1, W1)):
        ang = 0.0 if su > 0 else math.pi
        for v in bays + [9.7]:
            stg_window(m, (cu, v), ang, 1.75, G + 5.6, G + 9.75)
        for v in bays:
            stg_flat(m, (cu + su * .05, v), ang, 1.15, G + 1.5, G + 3.0)
        stg_gibbs(m, (cu + su * .05, 9.7), ang, 1.5, G + .5, G + 3.35)

    # the west front: outer bays, then the pedimented centre with its door, window, niches and the architect's name
    for s in (-1, 1):
        u = uc + s * (PH + (HW - PH) / 2)
        stg_window(m, (u, VW), math.pi / 2, 1.75, G + 5.6, G + 9.75)
        stg_flat(m, (u, VW + .05), math.pi / 2, 1.15, G + 1.5, G + 3.0)
        stg_plate(m, (uc + s * 2.9, VP), math.pi / 2, stg_round(1.0, G + 5.9, G + 8.5), -.12, .03, NICHE)
        stg_plate(m, (uc + s * 2.9, VP), math.pi / 2, stg_round(1.3, G + 5.75, G + 8.65), -.04, .02, TRIM)
        stg_plate(m, (uc + s * 2.9, VP), math.pi / 2, stg_rect(-.45, .45, G + 9.0, G + 9.85), -.12, .03, NICHE)
    stg_window(m, (uc, VP), math.pi / 2, 2.1, G + 5.4, G + 9.85)
    stg_gibbs(m, (uc, VP + .05), math.pi / 2, 1.6, G + .5, G + 3.5)
    for k in range(5):                                    # the seven steps' upper five, inside the outline's projection
        box(m, uc - 1.6 + .1 * k, uc + 1.6 - .1 * k, VP - .3 - .01 * k, VP + .55 - .11 * k, base + .04 + .005 * k,
            G + .1 + .1 * k, TRIM)
    letters = KitMesh()
    inscription(letters, "H FLITCROFT ARCHITECTUS", 6.4, 0, ZE + .3, STONE, cap=.32)
    base_i = len(m.verts)
    m.verts += [(uc - x, VP + .04 - y, z) for x, y, z in letters.verts]           # turned to face +v, the street
    m.faces += [tuple(base_i + i for i in f) for f in letters.faces]
    m.finishes += letters.finishes
    stg_pediment(m, uc, PH + .1, ZC, 2.35, VP, 1, .9)

    # the east end: the Venetian window (glass in its centre only) between sunk panels, and the full-width pediment
    eo = lambda u: (u, VE)
    stg_window(m, eo(uc), -math.pi / 2, 2.3, G + 5.2, G + 9.9)
    for s in (-1, 1):
        stg_plate(m, eo(uc + s * 2.0), -math.pi / 2, stg_rect(-.55, .55, G + 5.2, G + 8.3), -.04, .06, TRIM)
        stg_plate(m, eo(uc + s * 2.0), -math.pi / 2, stg_rect(-.6, .6, G + 8.3, G + 8.65), -.03, .14, TRIM)
        for d in (-.75, .75):
            stg_plate(m, eo(uc + s * (2.0 + d)), -math.pi / 2, stg_rect(-.14, .14, G + 5.0, G + 8.3), -.03, .16, STONE)
        stg_plate(m, eo(uc + s * 6.0), -math.pi / 2, stg_rect(-1.0, 1.0, G + 5.8, G + 9.3), -.08, .02, NICHE)
        stg_flat(m, (uc + s * 6.0, VE - .05), -math.pi / 2, 1.15, G + 1.5, G + 3.0)
    stg_flat(m, (uc, VE - .05), -math.pi / 2, 1.15, G + 1.5, G + 3.0)
    stg_pediment(m, uc, HW + .02, ZC, 3.3, VE, -1, 1.0)

    # the copper roof: a gable from the east pediment, hipped behind the west pediment
    RE, RR = G + 11.8, G + 15.05
    sec = lambda z: [(W0 + .1, RE), (W1 - .1, RE), (uc, z)]
    solid(m, [[(x, v, z) for x, z in sec(r)] for v, r in ((VE + .3, RR), (VW - 4.5, RR), (VW - .6, RE + .45))], "stg-copper")

    # ---- the steeple ---------------------------------------------------------------------------------------------------------
    VT = 8.8                                              # its centre, about 4.75 m inside the west wall (DSM)
    tf = (0.0, math.pi / 2, math.pi, -math.pi / 2)        # the four faces' outward normals
    face = lambda ang, h, s=0.0: (uc + h * math.cos(ang) - s * math.sin(ang), VT + h * math.sin(ang) + s * math.cos(ang))
    T1 = G + 17.0
    box(m, uc - 3.7, uc + 3.7, VT - 3.7, VT + 3.7, ZE, T1, JOINT)                     # the rusticated base
    stg_bands(m, uc - 3.7, uc + 3.7, VT - 3.7, VT + 3.7, ZB - .03, T1 - .02, out=.06)
    for ang in tf:
        stg_plate(m, face(ang, 3.76), ang, stg_rect(-.5, .5, G + 14.4, G + 16.0), -.1, .04, GLASS_)
    box(m, uc - 3.95, uc + 3.95, VT - 3.95, VT + 3.95, T1, T1 + .55, TRIM)
    T2 = T1 + .55
    box(m, uc - 3.35, uc + 3.35, VT - 3.35, VT + 3.35, T2 - .02, G + 22.75, STONE)   # the belfry
    for ang in tf:
        for s in (-2.9, -2.15, 2.15, 2.9):                # coupled pilasters at each corner
            stg_plate(m, face(ang, 3.35, s), ang, stg_rect(-.28, .28, T2, G + 22.65), -.02, .24, STONE)
        stg_plate(m, face(ang, 3.35), ang, stg_round(2.5, G + 18.25, G + 22.5), -.04, .06, TRIM)
        stg_plate(m, face(ang, 3.35), ang, stg_round(2.0, G + 18.6, G + 22.25), -.06, .08, LOUVRE)
        for z in (G + 19.2, G + 19.9, G + 20.6):          # the louvres' boards
            stg_plate(m, face(ang, 3.35), ang, stg_rect(-.97, .97, z, z + .08), .07, .14, JOINT)
        stg_plate(m, face(ang, 3.35), ang, stg_rect(-1.4, 1.4, G + 18.05, G + 18.6), -.03, .2, TRIM)     # balustered sill
    box(m, uc - 3.5, uc + 3.5, VT - 3.5, VT + 3.5, G + 22.6, G + 23.22, STONE)       # entablature
    for su in (-1, 1):                                    # broken forward over the pilaster pairs
        for sv in (-1, 1):
            u0, u1 = sorted((uc + su * 1.8, uc + su * 3.64))
            v0, v1 = sorted((VT + sv * 1.8, VT + sv * 3.64))
            box(m, u0, u1, v0, v1, G + 22.61, G + 23.19, STONE)
    box(m, uc - 3.85, uc + 3.85, VT - 3.85, VT + 3.85, G + 23.2, G + 23.65, TRIM)
    T3, T4 = G + 23.65, G + 27.3
    c = .85                                               # the clock stage: the square chamfered towards the octagon
    oct3 = lambda h, c: [(uc + x, VT + y) for x, y in ((-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h),
                                                       (-h + c, h), (-h, h - c), (-h, -h + c))]
    prism(m, oct3(2.95, c), T3 - .02, T4 + .02, STONE)
    prism(m, oct3(3.2, c + .1), T4, T4 + .4, TRIM)
    for su in (-1, 1):
        for sv in (-1, 1):
            stg_urn(m, uc + su * 3.45, VT + sv * 3.45, T3 - .02, 1.15)
    for ang in tf:                                     # the clocks
        x, y = face(ang, 2.95)
        d = (math.cos(ang), math.sin(ang))
        zc = G + 25.45
        m.beam((x - d[0] * .05, y - d[1] * .05, zc), (x + d[0] * .1, y + d[1] * .1, zc), 1.25, TRIM, 12)
        m.beam((x + d[0] * .05, y + d[1] * .05, zc), (x + d[0] * .16, y + d[1] * .16, zc), 1.05, "stg-dial", 12)
        stg_plate(m, face(ang, 2.95), ang, [(-.04, zc - .05), (.04, zc - .05), (.04, zc + .7), (-.04, zc + .7)], .15, .2,
                  "stg-ink")
        stg_plate(m, face(ang, 2.95), ang, [(-.05, zc - .04), (.52, zc - .04), (.52, zc + .04), (-.05, zc + .04)], .155, .19,
                  "stg-ink")
    T5, T6 = T4 + .4, G + 32.6
    R = 2.3                                               # the lantern: octagon, engaged columns at the angles
    lathe(m, uc, VT, [(T5 - .02, R), (T6, R)], STONE, 8)
    apo = R * math.cos(math.pi / 8)
    for k in range(8):
        ang = k * math.pi / 4
        stg_plate(m, face(ang, apo), ang, stg_round(1.15, T5 + .4, T6 - .4), -.03, .05, TRIM)
        stg_plate(m, face(ang, apo), ang, stg_round(.9, T5 + .55, T6 - .55), -.06, .07, LOUVRE)
        a = math.pi / 8 + ang
        x, y = uc + (R + .12) * math.cos(a), VT + (R + .12) * math.sin(a)
        lathe(m, x, y, [(T5 - .01, .3), (T5 + .3, .3)], TRIM, 8)
        lathe(m, x, y, [(T5 + .29, .2), (T6 - .35, .17)], STONE, 8)
        lathe(m, x, y, [(T6 - .36, .26), (T6 - .07, .26)], TRIM, 8)                # the capitals
        for z0, z1, r in ((T6 - .06, T6 + .49, .34), (T6 + .49, T6 + .82, .42)):    # the entablature broken forward
            lathe(m, x, y, [(z0, r), (z1, r)], STONE if r < .4 else TRIM, 4)
    lathe(m, uc, VT, [(T6 - .05, R + .05), (T6 + .5, R + .05)], STONE, 8)
    lathe(m, uc, VT, [(T6 + .5, R + .25), (T6 + .8, R + .25)], TRIM, 8)
    T7 = T6 + .8
    lathe(m, uc, VT, [(T7 - .02, R - .1), (T7 + .7, R - .1)], STONE, 8)            # the parapet
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        stg_urn(m, uc + (R + .05) * math.cos(a), VT + (R + .05) * math.sin(a), T7 - .01, .7)
    T8 = T7 + .7
    lathe(m, uc, VT, [(T8 - .02, 1.95), (T8 + .45, 1.95)], TRIM, 8)                # the spire's plinth
    S0, S1, r0, r1 = T8 + .45, TOP - 1.4, 1.72, .12                                  # the obelisk spire with its rustic bands
    rad = lambda z: r0 + (r1 - r0) * (z - S0) / (S1 - S0)
    levels = [(S0 - .02, r0)]
    for f in (.12, .3, .48, .66):
        z = S0 + (S1 - S0) * f
        levels += [(z, rad(z)), (z, rad(z) + .09), (z + .3, rad(z + .3) + .09), (z + .3, rad(z + .3))]
    lathe(m, uc, VT, levels + [(S1, r1)], STONE, 8)
    lathe(m, uc, VT, [(S1 - .02, .1), (S1 + .08, .2), (S1 + .3, .34), (S1 + .52, .2), (S1 + .62, .05)], "gilt", 8)
    m.beam((uc, VT, S1 + .6), (uc, VT, TOP), .035, "gilt", 4)
    box(m, uc - .02, uc + .02, VT - .1, VT + .75, TOP - .62, TOP - .3, "gilt")       # the vane

    m.verts = [(cx + u * cs + v * sn, cy - u * sn + v * cs, z) for u, v, z in m.verts]
    return m


MODELS = {"st-giles-in-the-fields": st_giles}
