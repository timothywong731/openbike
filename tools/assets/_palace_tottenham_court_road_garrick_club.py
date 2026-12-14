"""The Garrick Club, 15 Garrick Street (Historic England 1066808, grade II*; OSM way 183362109). Frederick Marrable, 1864: a large
Italianate palazzo in Portland cement render under a slate mansard. The list entry: "3 tall storeys on basement and dormered mansard.
7 windows wide. Deeply channelled ground floor, with vermiculated rustication to basement, has enriched architraved semicircular arched
portal, to right of centre, containing the flight of steps up to lobby doors. Segmental arched basement lights in plinth and tall
architraved ground floor sash windows, 1st floor tall piano nobile windows with balustrading and segmental pediments. 2nd floor
windows set in festooned frieze with long console brackets to projecting modillion main cornice. Rusticated and vermiculated quoins,
applied pedestal with sill course to 1st floor. The main cornice is surmounted by balustrade with 4 dies developed as corniced chimney
stacks." From the look-only Commons photographs (content/landmarks/SOURCES.md): the portal is the fifth bay from the viewer's left
under a balcony on consoles; wedge keystones over the ground-floor windows; consoles flanking every second-floor window with swags
between; the ground storey and plinth a shade darker than the render above. No lettering.

Survey frame (osm-183362109): x across, y along bearing 20.9 deg, +y at Garrick Street (graph centreline at y 19.9; the front is the
outline's straight edge at y 11.67, x -15.8 to 11.1). EA LiDAR: pavement 20.7-21.1 m OD along the front, the DTM falling to 16.6
under the rear; the cornice and balustrade 38-41 (DSM 60th percentile 39.65), the mansard 41.5-42.6 from y 9 back to y 4, the
chimney stacks to the DSM top 43.1; behind, the rear ranges at 35-38 (x < -1), the top-lit staircase's lantern at 41-42 (x 1-7,
y -4..1.5) and the low tail at 28-30 (y < -6.6). Storey heights from the photographs, scaled to those readings.
"""
import math

from city_landmarks import box, ccw, clip, lathe, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"garrick-club"}
FINISH = {"gc-render": "c3b8a3", "gc-rustic": "ab9f8a", "gc-plinth": "978c7a", "gc-trim": "d0c5ad", "gc-shadow": "4b4640",
          "gc-sash": "e2ddd2", "gc-door": "4a3426", "gc-iron": "1c1b20", "gc-slate": "897f80",
          "gc-pot": "b06a4c"}

F = 11.672                                   # the front wall (the outline's Garrick Street edge)
XL, XR = -15.802, 11.118                     # its ends: the viewer's right (west) and left
QUOIN = .95
PITCH = (XR - QUOIN - (XL + QUOIN)) / 7      # seven bays between the quoins
BAY = [XR - QUOIN - PITCH * (k + .5) for k in range(7)]     # bay centres from the viewer's left; the portal is BAY[4]
DOOR = 4
PLINTH, SILL0 = 22.4, 22.65                  # the basement plinth's top, the ground-floor sill course's top
GF = (23.0, 26.6)                            # ground-floor windows
BAND1 = (27.35, 27.7)                        # the string course under the first-floor pedestal
SILL1 = (28.9, 29.1)                         # the pedestal's sill course
FF = (29.1, 33.0)                            # piano nobile windows
BAND2 = (34.2, 34.4)                         # the frieze's foot
SF = (34.75, 36.2)                           # second-floor windows in the frieze
FRIEZE, CORNICE = 37.0, 38.1                 # the frieze's top, the main cornice's top
RAIL = 39.45                                 # the balustrade's top
STACK = 42.95                                # the corniced chimney stacks' tops (pots over them)


def gc_ground(x):
    """The pavement in front (EA DTM), rising west to east."""
    return 20.75 + (x - XL) / (XR - XL) * .37


def gc_box(m, x0, x1, d0, d1, z0, z1, color, sheen=False):
    """A box on the front: d metres proud of the wall (negative: into it)."""
    box(m, x0, x1, F + d0, F + d1, z0, z1, color, sheen)


def gc_xz(m, pts, d0, d1, color, sheen=False):
    """A section in x-z on the front, from d0 to d1 proud."""
    solid(m, [[(x, F + d0, z) for x, z in pts], [(x, F + d1, z) for x, z in pts]], color, sheen)


def gc_dz(m, pts, x0, x1, color):
    """A section in (proud, z), run along x from x0 to x1."""
    solid(m, [[(x0, F + d, z) for d, z in pts], [(x1, F + d, z) for d, z in pts]], color)


def gc_arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def gc_segment(zb, w, h):
    """The segmental arc over a chord 2w wide at zb rising h: its centre's z, radius and the arc's half-angle."""
    r = (w * w + h * h) / (2 * h)
    return zb + h - r, r, math.asin(w / r)


def gc_window(m, c, w, z0, z1, frame, proud):
    """A sash window: dark glass, a meeting rail and a central bar, in an architrave frame wide, proud metres off the wall."""
    gc_box(m, c - w, c + w, -.08, .03, z0, z1, "window-dark", True)
    gc_box(m, c - w + .02, c + w - .02, .02, .06, (z0 + z1) / 2 - .04, (z0 + z1) / 2 + .04, "gc-sash")
    gc_box(m, c - .03, c + .03, .02, .05, z0 + .02, z1 - .02, "gc-sash")
    for s in (-1, 1):
        gc_box(m, *sorted((c + s * w, c + s * (w + frame))), -.03, proud, z0 - frame, z1 + .02, "gc-trim")
    gc_box(m, c - w - frame - .02, c + w + frame + .02, -.04, proud + .02, z1, z1 + frame, "gc-trim")


def gc_minus(spans, holes):
    """The x-intervals spans with holes cut out."""
    for h0, h1 in holes:
        spans = [piece for a, b in spans for piece in ((a, min(b, h0)), (max(a, h1), b)) if piece[1] - piece[0] > .05]
    return spans


def gc_block(m, poly, z0, z1):
    # ponytail: one colour per block; the flat roofs are out of sight from the street
    solid(m, [[(x, y, z0) for x, y in poly], [(x, y, z1) for x, y in poly]], "gc-render")


def garrick_club(p):
    assert p["ways"] == [183362109], ("garrick-club wants the survey on osm-183362109", p["ways"])
    m = KitMesh()
    P = ccw([tuple(v) for v in p["outline"]])
    edge = [(a, b) for a, b in zip(P, P[1:] + P[:1]) if min(a[1], b[1]) > F - .01]
    assert len(edge) == 1 and abs(abs(edge[0][0][0] - edge[0][1][0]) - (XR - XL)) < .01, edge
    base = p["ground_min"] - .3
    # the front range's side walls (for the mansard's ends): x at y along the OSM outline's edges (-16.234, 2.206)-(XL, F) and
    # (10.651, 1.764)-(XR, F)
    cx = lambda y: (-16.234 + (y - 2.206) / (F - 2.206) * (XL + 16.234), 10.651 + (y - 1.764) / (F - 1.764) * (XR - 10.651))

    # Volumes from below the lowest ground, the outline parted at y 3 (behind the front range) and -6.6 (the low tail); staggered feet
    front = clip(P, lambda q: q[1] - 3.0)
    rear = clip(P, lambda q: 3.0 - q[1])
    mid = clip(rear, lambda q: q[1] + 6.6)
    for i, (poly, top) in enumerate([(front, CORNICE - .1), (clip(mid, lambda q: -1.0 - q[0]), 36.5),
                                     (clip(mid, lambda q: q[0] + 1.0), 39.0), (clip(rear, lambda q: -6.6 - q[1]), 29.5)]):
        gc_block(m, poly, base - .02 * i, top)
    # the top-lit staircase's lantern: a kerb and a glazed hipped light
    box(m, 1.2, 6.8, -3.8, 1.3, 38.8, 39.5, "gc-trim")
    solid(m, [[(x, y, z) for x, y in ((1.35, -3.65), (6.65, -3.65), (6.65, 1.15), (1.35, 1.15))] for z in (39.45,)]
          + [[(2.4, -2.6, 41.4), (5.6, -2.6, 41.4), (5.6, .1, 41.4), (2.4, .1, 41.4)],
             [(3.2, -1.4, 41.9), (4.8, -1.4, 41.9), (4.8, -1.1, 41.9), (3.2, -1.1, 41.9)]], "window-dark", True)

    # The mansard behind the balustrade, its dormers over the bays
    sec = [(11.35, CORNICE - .3), (7.9, 42.45), (5.0, 42.45), (3.2, 39.5), (3.2, CORNICE - .3)]
    solid(m, [[(cx(y)[0] + .04, y, z) for y, z in sec], [(cx(y)[1] - .04, y, z) for y, z in sec]], "gc-slate")
    for c in BAY:
        box(m, c - .6, c + .6, 9.3, 10.25, 38.6, 40.9, "gc-render")
        box(m, c - .72, c + .72, 9.2, 10.4, 40.88, 41.1, "lead")
        box(m, c - .38, c + .38, 10.2, 10.3, 39.5, 40.6, "window-dark", True)

    # Basement plinth with its segmental basement lights; the ground-floor sill course and its consoles
    for s in (-1, 1):                                                             # cut for the portal
        gc_box(m, *sorted((BAY[DOOR] + s * 1.4, XL + .03 if s < 0 else XR - .03)), -.02, .22, base + .1, PLINTH, "gc-plinth")
        gc_box(m, *sorted((BAY[DOOR] + s * 1.45, XL + .02 if s < 0 else XR - .02)), -.04, .3, PLINTH - .05, SILL0, "gc-trim")
    for k, c in enumerate(BAY):
        if k == DOOR:
            continue
        g = gc_ground(c)
        zc, r, a = gc_segment(g + .95, .55, .2)
        light = [(c - .55, g + .1), (c + .55, g + .1)] + gc_arc(c, zc, r, math.pi / 2 - a, math.pi / 2 + a, 6)
        gc_xz(m, light, .2, .25, "gc-iron")
        ring = gc_arc(c, zc, r + .14, math.pi / 2 - a * 1.2, math.pi / 2 + a * 1.2, 6)
        gc_xz(m, ring + gc_arc(c, zc, r - .02, math.pi / 2 + a, math.pi / 2 - a, 6), .18, .29, "gc-trim")
        for s in (-1, 1):
            gc_dz(m, [(-.04, PLINTH - .45), (.12, PLINTH - .45), (.36, PLINTH - .05), (-.04, PLINTH - .05)],
                  c + s * .8 - .1, c + s * .8 + .1, "gc-trim")

    # The channelled ground storey: courses between the openings, the quoins up both ends
    rows = 9
    h = (BAND1[0] - SILL0 - (rows - 1) * .06) / rows
    for i in range(rows):
        z0 = SILL0 - .02 + i * (h + .06)
        z1 = z0 + h + (.04 if i == rows - 1 else 0)
        holes = [(BAY[DOOR] - 2.06, BAY[DOOR] + 2.06)]
        if z0 < GF[1] + .2 and z1 > GF[0] - .2:
            holes += [(c - 1.0, c + 1.0) for k, c in enumerate(BAY) if k != DOOR]
        for a, b in gc_minus([(XL + QUOIN + .05, XR - QUOIN - .05)], sorted(holes)):
            gc_box(m, a, b, -.03, .12, z0, z1, "gc-rustic")
    bands = [(PLINTH - .1, SILL0 + .05), BAND1, SILL1, BAND2, (FRIEZE - .1, CORNICE + .1)]
    z, i = SILL0 + .03, 0
    while z + .5 < FRIEZE:
        z1 = z + .5
        if not any(z < b1 + .01 and z1 > b0 - .01 for b0, b1 in bands):
            wide = (.92 if i % 2 else .62)
            gc_box(m, XL + .04, XL + .04 + wide, -.025, .17, z, z1, "gc-rustic" if z < BAND1[0] else "gc-render")
            gc_box(m, XR - .04 - wide, XR - .04, -.025, .17, z, z1, "gc-rustic" if z < BAND1[0] else "gc-render")
        z, i = z1 + .07, i + 1

    # Ground-floor windows: architraves and wedge keystones
    for k, c in enumerate(BAY):
        if k == DOOR:
            continue
        gc_window(m, c, .78, GF[0], GF[1], .2, .22)
        gc_xz(m, [(c - .26, GF[1] + .1), (c + .26, GF[1] + .1), (c + .42, BAND1[0] + .05), (c - .42, BAND1[0] + .05)], .05, .32,
              "gc-trim")

    # The portal: the arched opening and its steps, the enriched architrave, the piers and consoles under the balcony
    c, g = BAY[DOOR], gc_ground(BAY[DOOR])
    spring, w = 25.0, 1.1
    gc_xz(m, [(c - w, g - .4), (c + w, g - .4)] + gc_arc(c, spring, w, 0, math.pi, 8), -.3, .05, "gc-shadow")
    gc_box(m, c - .8, c + .8, .04, .09, g + .62, 24.4, "gc-door")
    for i, (out, half) in enumerate(((.8, 1.05), (.5, 1.03), (.2, 1.01))):
        gc_box(m, c - half, c + half, -.2 - .02 * i, out, g - .3 - .02 * i, g + .2 * (i + 1), "gc-plinth")
    outer = [(c - 1.36, g - .2)] + gc_arc(c, spring, 1.36, math.pi, 0, 8) + [(c + 1.36, g - .2)]
    inner = [(c + w, g - .2)] + gc_arc(c, spring, w, 0, math.pi, 8) + [(c - w, g - .2)]
    gc_xz(m, outer + inner, .1, .26, "gc-trim")
    gc_xz(m, [(c - .22, spring + w - .1), (c + .22, spring + w - .1), (c + .38, BAND1[0] + .02), (c - .38, BAND1[0] + .02)],
          .12, .4, "gc-trim")
    for s in (-1, 1):
        x0, x1 = sorted((c + s * 1.42, c + s * 2.02))
        gc_box(m, x0, x1, -.03, .35, g - .2, BAND1[0] + .02, "gc-rustic")
        gc_dz(m, [(-.04, 26.1), (.32, 26.1), (.75, 27.0), (1.05, BAND1[1] + .02), (-.04, BAND1[1] + .02)], x0 + .1, x1 - .1,
              "gc-trim")

    # The first-floor pedestal: the string course, balustraded aprons under the windows, pierced panels between, the sill course;
    # the balcony over the portal
    gc_box(m, XL + .02, XR - .02, -.05, .34, *BAND1, "gc-trim")
    gc_box(m, XL + .02, XR - .02, -.06, .28, *SILL1, "gc-trim")
    for k, c in enumerate(BAY):
        if k == DOOR:
            continue
        gc_box(m, c - .95, c + .95, -.04, .03, BAND1[1] - .02, SILL1[0] + .02, "gc-shadow")
        for j in range(6):
            u = c - .78 + 1.56 * j / 5
            gc_box(m, u - .07, u + .07, .0, .17, BAND1[1] - .01, SILL1[0] + .01, "gc-trim")
    for a, b in zip(BAY, BAY[1:]):
        mid_ = (a + b) / 2
        gc_box(m, mid_ - .5, mid_ + .5, -.05, .06, BAND1[1] + .4, BAND1[1] + .8, "gc-trim")          # a panel with its pierced fret
        gc_box(m, mid_ - .4, mid_ + .4, .04, .08, BAND1[1] + .5, BAND1[1] + .7, "gc-shadow")
    c = BAY[DOOR]
    gc_box(m, c - 2.25, c + 2.25, -.07, 1.15, BAND1[1] - .1, BAND1[1] + .35, "gc-trim")       # well proud of the aprons
    gc_box(m, c - 2.1, c + 2.1, .85, 1.12, SILL1[0] + .15, SILL1[0] + .45, "gc-trim")
    for j in range(13):
        u = c - 1.8 + 3.6 * j / 12
        gc_box(m, u - .07, u + .07, .92, 1.06, BAND1[1] + .34, SILL1[0] + .16, "gc-trim")
    for s in (-1, 1):
        gc_box(m, *sorted((c + s * 2.2, c + s * 1.95)), -.045, 1.13, BAND1[1] + .34, SILL1[0] + .5, "gc-trim")

    # Piano nobile windows: architraves, consoles and segmental pediments
    for c in BAY:
        gc_window(m, c, .8, FF[0], FF[1], .17, .16)
        for s in (-1, 1):
            x0, x1 = sorted((c + s * .99, c + s * 1.2))
            gc_dz(m, [(-.03, FF[1] - .9), (.14, FF[1] - .9), (.34, FF[1] + .2), (-.03, FF[1] + .2)], x0, x1, "gc-trim")
        zb = FF[1] + .4
        gc_box(m, c - 1.3, c + 1.3, -.05, .4, FF[1] + .18, zb, "gc-trim")
        zc, r, a = gc_segment(zb, 1.24, .5)
        gc_xz(m, gc_arc(c, zc, r, math.pi / 2 - a, math.pi / 2 + a, 8) + [(c - 1.24, zb - .06), (c + 1.24, zb - .06)], -.04, .16,
              "gc-render")
        lo = lambda rr: math.acos(math.sqrt(rr * rr - (zb - zc) ** 2) / rr)      # where an arc of radius rr meets zb
        ro, ri = r + .16, r - .1
        gc_xz(m, gc_arc(c, zc, ro, lo(ro), math.pi - lo(ro), 10) + gc_arc(c, zc, ri, math.pi - lo(ri), lo(ri), 10), -.03, .38,
              "gc-trim")

    # The frieze: the string course, second-floor windows between long consoles, swags between the bays
    gc_box(m, XL + .02, XR - .02, -.05, .22, *BAND2, "gc-trim")
    for c in BAY:
        gc_window(m, c, .6, SF[0], SF[1], .14, .12)
        for s in (-1, 1):
            x0, x1 = sorted((c + s * .9, c + s * 1.16))
            gc_dz(m, [(-.04, BAND2[1] - .02), (.14, BAND2[1] - .02), (.2, 35.9), (.5, 36.6), (.6, FRIEZE + .06),
                      (-.04, FRIEZE + .06)], x0, x1, "gc-trim")
    for a, b in zip([XR - QUOIN + PITCH / 2] + BAY, BAY + [XL + QUOIN - PITCH / 2]):
        x0, x1 = sorted((a, b))
        x0, x1 = max(x0 + 1.18, XL + QUOIN), min(x1 - 1.18, XR - QUOIN)
        if x1 - x0 < .4:
            continue
        xm, zt = (x0 + x1) / 2, FRIEZE - .2
        gc_xz(m, [(x0, zt), (x1, zt), (x1 - .04, zt - .3), (xm + (x1 - x0) * .24, zt - .66), (xm, zt - .72),
                  (xm - (x1 - x0) * .24, zt - .66), (x0 + .04, zt - .3)], -.03, .15, "gc-trim")

    # The main cornice on its modillions
    gc_dz(m, [(-.35, FRIEZE), (.5, FRIEZE), (.62, 37.38), (1.2, 37.38), (1.2, 37.8), (1.38, 37.95), (1.38, CORNICE),
              (-.35, CORNICE)], XL + .02, XR - .02, "gc-trim")
    n = int((XR - XL - .6) / .6)
    for k in range(n + 1):
        u = XL + .3 + (XR - XL - .6) * k / n
        gc_box(m, u - .09, u + .09, .58, 1.12, 37.2, 37.4, "gc-trim")

    # The balustrade, its small dies over the piers and the four dies raised as corniced chimney stacks
    gc_box(m, XL + .03, XR - .03, -.28, .28, CORNICE - .05, CORNICE + .3, "gc-trim")
    gc_box(m, XL + .04, XR - .04, -.22, .22, RAIL - .3, RAIL, "gc-trim")
    stacks = [XR - .6, BAY[1] - PITCH / 2, BAY[4] - PITCH / 2, XL + .6]
    dies = [BAY[k] - PITCH / 2 for k in (0, 2, 3, 5)]
    for x in dies:
        gc_box(m, x - .26, x + .26, -.27, .27, CORNICE + .25, RAIL + .2, "gc-trim")
    k = 0
    while XL + .25 + k * .34 < XR - .25:
        u = XL + .25 + k * .34
        k += 1
        if min(abs(u - x) for x in stacks) < .72 or min(abs(u - x) for x in dies) < .38:
            continue
        gc_box(m, u - .075, u + .075, -.1, .1, CORNICE + .28, RAIL - .28, "gc-trim")
    for x in stacks:
        gc_box(m, x - .55, x + .55, -.7, .24, CORNICE + .2, STACK - .65, "gc-render")
        gc_box(m, x - .7, x + .7, -.85, .38, STACK - .66, STACK - .4, "gc-trim")
        gc_box(m, x - .5, x + .5, -.6, .14, STACK - .42, STACK, "gc-render")
        for s in (-1, 1):
            lathe(m, x + s * .24, F - .23, [(STACK - .02, .15), (STACK + .3, .12)], "gc-pot", sides=6)
    return m


MODELS = {"garrick-club": garrick_club}
