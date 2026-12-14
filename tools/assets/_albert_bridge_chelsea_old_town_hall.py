"""Chelsea Old Town Hall, King's Road (Historic England 1224630, grade II): Leonard Stokes's front of 1906-08 on the south side
of King's Road where Sydney Street turns off. Built by albert_bridge_landmarks.py.

Survey frame (albert_bridge_survey.json, OSM way 32427834): x across, y along the bearing, metres OD. The front runs 51.3 degrees
off x, so the hall is built in its own frame (u along the front from the west end, v out of it towards King's Road, whose
centreline is 12.4 m out) and turned into the survey frame. The OSM outline: two end pavilions on the front line (west u 0-14.31,
east u 46.02-59.83, v 0.27), the brick centre range between them set back 1.08 m, narrow set-back returns at each end and the
block 17 m deep with a rear wing.
List entry: red brick and stone on a granite plinth, slate roof, two storeys, fifteen windows wide; three pedimented stone bays at
each end with Roman Ionic columns in antis framing the entrances; the centre red brick with stone architraves, aprons and
cornices; segmental-headed (here round-arched, as photographed) ground-floor windows, square-headed above; a central bellcote with
a split pediment over a large projecting dado. Each pavilion: rusticated end piers, four giant Ionic columns on pedestals, the
middle bay a door under a carved hood up a flight of steps, a pediment with an oval cartouche, its roof a slate gable running back
over the block (the DSM: 20.2-20.4 m along the pavilions). The centre: nine bays of stone strips (arched window, apron, square
window with its cornice) between brick piers, a stone entablature at 18.6 m OD (the DSM eaves 18.3-18.6), a slate roof (ridge
20.1), the bellcote over the middle bay (the DSM top 22.16) and the bracket clock a bay east of it.
The Old Vestry Hall (Brydon) is the separate building behind in Chelsea Manor Gardens, outside this outline, so not built here.
The clock's painted motto is not carved, so no lettering.
Photographs (look-only): Commons "Chelsea Old Town Hall - geograph.org.uk - 7628836" (CC BY-SA 2.0), "Chelsea Library and Town
Hall, Kings Road SW3 (geograph 2752474)" (CC BY-SA 2.0), "Town Hall Clock, King's Road SW3 - geograph.org.uk - 2752477"
(CC BY-SA 2.0), "Chelsea Town Hall (3).jpg" (CC BY-SA 4.0, the rear).
"""
import math

from city_landmarks import along_edges, lathe, rod, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"chelsea-old-town-hall"}
FINISH = {"cot-brick": "b5573a",   # the deeper, muted red-brown of the photographs (the art bible's #cd673d read orange)
          "cot-slate": "897f80"}

A = (-11.932, 27.991)                  # west end of the west pavilion's front (OSM), the hall frame's origin
DU = (0.625649, -0.780105)             # u: along the front, west to east
NV = (-DU[1], DU[0])                   # v: out of the front, towards King's Road
BASE = 6.25                            # under ground_min 6.36 (the DTM falls to the south-west)
CF = -1.08                             # the centre range's front
PAVILIONS = ((0.0, 14.31, 0.0, -16.9), (46.02, 59.83, 0.27, -16.2))   # (u0, u1, front v, rear of the roof)
BAYS = [14.31 + (46.02 - 14.31) * (i + .5) / 9 for i in range(9)]
BODY = [(-1.28, -1.11), (-1.26, -17.04), (17.22, -17.06), (17.22, -13.67), (28.28, -13.68), (28.27, -19.75), (32.54, -19.76),
        (32.54, -12.99), (46.8, -13.01), (46.91, -16.31), (59.34, -16.71), (59.81, -15.46), (60.88, -15.03), (60.93, -1.91),
        (59.7, -1.905), (59.7, -1.07), (46.02, -1.06)]   # the OSM outline, its fronts pulled behind the pavilions' stone

_SEQ = [0]


def hid(t):
    """Hidden faces (backs inside a wall, bottoms under the ground) step a little deeper each time so no two are coplanar."""
    _SEQ[0] = (_SEQ[0] + 1) % 29
    return t - .0013 * _SEQ[0]


def bx(k, u0, u1, v0, v1, z0, z1, color, sheen=False):
    solid(k, [[(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)] for z in (z0, z1)], color, sheen)


def sec(k, pts, v0, v1, color, sheen=False):
    """A section in (u, z) run along v from v0 to v1."""
    solid(k, [[(u, v, z) for u, z in pts] for v in (v0, v1)], color, sheen)


def sec_u(k, pts, u0, u1, color):
    """A section in (v, z) run along u from u0 to u1."""
    solid(k, [[(u, v, z) for v, z in pts] for u in (u0, u1)], color)


def arc(c, z, r, n, rev=False):
    pts = [(c - r * math.cos(math.pi * i / n), z + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return pts[::-1] if rev else pts


def arched(k, c, w, z0, zs, h):
    """A round-arched window on the wall face w: glass, archivolt, jambs, keystone, sill."""
    sec(k, [(c - h - .05, z0), (c + h + .05, z0)] + arc(c, zs, h + .05, 8, True), hid(w - .05), w + .09, "window-dark", True)
    sec(k, arc(c, zs, h + .18, 8) + arc(c, zs, h, 8, True), hid(w - .05), w + .13, "portland-shade")
    for a, b in ((c - h - .18, c - h), (c + h, c + h + .18)):
        bx(k, a, b, hid(w - .05), w + .12, z0 - .02, zs + .05, "portland-shade")
    bx(k, c - .14, c + .14, hid(w - .05), w + .17, zs + h + .08, zs + h + .34, "portland")
    bx(k, c - h - .25, c + h + .25, hid(w - .05), w + .18, z0 - .2, z0 + .02, "portland-shade")
    bx(k, c - .03, c + .03, hid(w + .05), w + .11, z0 - .03, zs + h, "white")


def square(k, c, w, z0, z1, h):
    """A square-headed sash window on the wall face w: glass, glazing bars, architrave, sill and a little cornice."""
    bx(k, c - h - .05, c + h + .05, hid(w - .05), w + .09, z0, z1 + .03, "window-dark", True)
    for a, b in ((c - h - .17, c - h), (c + h, c + h + .17)):
        bx(k, a, b, hid(w - .05), w + .13, z0 - .02, z1 + .02, "portland-shade")
    bx(k, c - h - .2, c + h + .2, hid(w - .05), w + .14, z1, z1 + .2, "portland-shade")
    bx(k, c - h - .35, c + h + .35, hid(w - .05), w + .24, z1 + .18, z1 + .36, "portland")
    bx(k, c - h - .25, c + h + .25, hid(w - .05), w + .18, z0 - .18, z0 + .02, "portland-shade")
    bx(k, c - .03, c + .03, hid(w + .05), w + .11, z0 - .03, z1 + .05, "white")
    zm = z0 + (z1 - z0) * .55
    bx(k, c - h - .04, c + h + .04, w + .072, w + .105, zm - .03, zm + .03, "white")


def pavilion(k, u0, u1, f, rear):
    """A stone end pavilion: rusticated piers, a portico of four giant Ionic columns in antis, a pediment and its gable roof."""
    a = u0 + (u1 - u0 - 10.0) / 2      # the portico between the piers, 10 m
    b, mid, w = a + 10.0, a + 5.0, f - .6
    bx(k, u0 - .06, u1 + .06, hid(f - .7), f + .1, hid(7.62), 8.6, "granite")                 # plinth
    for p0, p1 in ((u0, a), (b, u1)):
        bx(k, p0, p1, -3.5, f, hid(7.62), 19.3, "portland")
        bx(k, p0 - .1, p1 + .1, -3.6, f + .15, 19.2, 19.42, "portland-shade")
        bx(k, p0 + .05, p1 - .05, -3.45, f + .02, 19.38, 19.6, "portland")
        z = 8.75
        while z < 18.9:                 # rustication
            bx(k, p0 + .02, p1 - .02, hid(f - .02), f + .025, z, z + .07, "portland-shade")
            z += .56
    bx(k, a - .05, b + .05, -3.45, w, hid(7.6), 18.8, "portland")                            # the wall in antis
    for p0, p1 in ((a - .03, a + .7), (b - .7, b + .03)):                                   # antae
        bx(k, p0, p1, hid(w - .05), w + .3, 8.9, 17.3, "portland")
    # steps up to the door, one solid stepped in (v, z)
    sec_u(k, [(f - .7, hid(7.55)), (f + 2.2, 7.55), (f + 2.2, 8.13), (f + 1.85, 8.13), (f + 1.85, 8.41), (f + 1.5, 8.41),
              (f + 1.5, 8.69), (f + 1.15, 8.69), (f + 1.15, 8.97), (f - .7, 8.97)], mid - 1.8, mid + 1.8, "granite")
    # columns on pedestals
    cv = f + .15
    for c in (a + 1.4, a + 3.7, a + 6.3, a + 8.6):
        bx(k, c - .55, c + .55, hid(f - .65), cv + .57, 8.5, 9.85, "portland")
        bx(k, c - .62, c + .62, hid(f - .62), cv + .64, 9.82, 10.04, "portland-shade")
        lathe(k, c, cv, [(9.98, .56), (10.18, .56), (10.18, .5), (10.32, .46), (10.32, .42), (16.55, .36), (16.55, .4),
                         (16.8, .42)], "portland", 12)
        bx(k, c - .55, c + .55, cv - .45, cv + .45, 16.78, 17.02, "portland")
        bx(k, c - .5, c + .5, cv - .5, cv + .5, 16.98, 17.27, "portland-shade")
        for s in (-1, 1):               # volutes
            rod(k, (c + s * .5, cv - .42, 16.88), (c + s * .5, cv + .42, 16.88), .14, "portland", 8)
    # entablature, pediment, cartouche, the gable roof behind
    bx(k, a - .05, b + .05, hid(w - .05), f + .6, 17.25, 17.82, "portland-shade")
    bx(k, a - .05, b + .05, hid(w - .05), f + .55, 17.8, 18.37, "portland")
    bx(k, a - .45, b + .45, hid(w - .1), f + 1.0, 18.35, 18.77, "portland-shade")
    sec(k, [(a - .3, 18.75), (b + .3, 18.75), (mid, 20.4)], hid(w - .05), f + .5, "portland")
    sec(k, [(a - .5, 18.72), (mid, 20.27), (b + .5, 18.72), (b + .5, 19.07), (mid, 20.62), (a - .5, 19.07)],
        hid(w - .1), f + .95, "portland-shade")
    oval = lambda ru, rz, v: [(mid + ru * math.cos(math.tau * i / 12), v, 19.35 + rz * math.sin(math.tau * i / 12)) for i in range(12)]
    solid(k, [oval(.8, .5, f + .45), oval(.8, .5, f + .6)], "portland-shade")
    solid(k, [oval(.42, .28, f + .55), oval(.42, .28, f + .64)], "window-dark")
    for s in (-1, 1):
        lo, hi = sorted((mid + s * .7, mid + s * 1.5))
        bx(k, lo, hi, f + .4, f + .56, 19.05, 19.3, "portland-shade")
    sec(k, [(a + .2, 18.3), (b - .2, 18.3), (b - .2, 18.7), (mid, 20.35), (a + .2, 18.7)], rear, w + .05, "cot-slate")
    # windows: arched below and square above in the side bays, the door under its hood in the middle
    for c in (a + 2.55, b - 2.55):
        arched(k, c, w, 10.3, 12.3, .62)
    for c in (a + 2.55, mid, b - 2.55):
        square(k, c, w, 14.3, 16.75, .62)
    bx(k, a + .65, b - .65, hid(w - .05), w + .12, 13.55, 13.75, "portland-shade")            # string course
    bx(k, mid - .85, mid + .85, hid(w - .06), w + .04, 8.95, 11.5, "wood-dark")
    sec(k, [(mid - .9, 11.45), (mid + .9, 11.45)] + arc(mid, 11.6, .9, 8, True), hid(w - .05), w + .06, "window-dark", True)
    sec(k, arc(mid, 11.6, 1.25, 8) + arc(mid, 11.6, .9, 8, True), hid(w - .05), w + .2, "portland-shade")
    for lo, hi in ((mid - 1.25, mid - .9), (mid + .9, mid + 1.25)):
        bx(k, lo, hi, hid(w - .05), w + .2, 8.9, 11.65, "portland-shade")
    bx(k, mid - 1.45, mid + 1.45, hid(w - .05), w + .3, 12.8, 13.15, "portland")              # hood
    bx(k, mid - .45, mid + .45, hid(w - .05), w + .3, 13.1, 13.7, "portland-shade")           # carving over it


def centre(k):
    """The brick centre range: nine stone-dressed bays, the entablature, the slate roof."""
    bx(k, 14.21, 46.12, hid(CF - .05), CF + .14, hid(7.6), 9.1, "granite")
    for c in BAYS:
        bx(k, c - .92, c + .92, hid(CF - .05), CF + .06, 9.05, 17.82, "portland")
        arched(k, c, CF + .06, 9.75, 12.15, .62)
        bx(k, c - .7, c + .7, hid(CF + .01), CF + .12, 13.3, 14.2, "portland-shade")        # apron
        square(k, c, CF + .06, 14.6, 17.0, .6)
    bx(k, 14.22, 46.11, hid(CF - .05), CF + .1, 17.78, 18.22, "portland")
    bx(k, 14.23, 46.1, hid(CF - .08), CF + .5, 18.2, 18.55, "portland-shade")
    bx(k, 14.24, 46.09, CF - .3, CF + .05, 18.4, 18.85, "portland")
    sec_u(k, [(-1.6, 18.3), (-12.8, 18.3), (-12.8, 18.6), (-7.0, 20.1), (-1.6, 18.65)], 14.25, 46.08, "cot-slate")


def bellcote(k):
    """The bellcote over the middle bay: a projecting dado with scrolls, an open stage on four piers, a split pediment, a cap."""
    c, cv = BAYS[4], -2.75
    bx(k, c - 1.3, c + 1.3, cv - 1.2, -.98, 18.35, 19.6, "portland")
    bx(k, c - 1.45, c + 1.45, cv - 1.35, -.85, 19.55, 19.78, "portland-shade")
    for s in (-1, 1):
        rod(k, (c + s * 1.35, cv - 1.1, 18.9), (c + s * 1.35, -1.05, 18.9), .28, "portland-shade", 8)
    bx(k, c - .82, c + .82, cv - .82, cv + .82, 19.74, 20.0, "portland")
    for su in (-1, 1):
        for sv in (-1, 1):
            bx(k, c + su * .55 - .15, c + su * .55 + .15, cv + sv * .55 - .15, cv + sv * .55 + .15, 19.96, 21.57, "portland")
    bx(k, c - .45, c + .45, cv - .45, cv + .45, 19.98, 21.55, "lead-dark")
    spandrel = lambda m, top: arc(m, 20.95, .41, 6) + [(m + .41, top), (m - .41, top)]
    sec(k, spandrel(c, 21.62), cv - .6, cv + .6, "portland")
    sec_u(k, spandrel(cv, 21.6), c - .61, c + .61, "portland")
    bx(k, c - .8, c + .8, cv - .8, cv + .8, 21.52, 21.74, "portland-shade")
    for s in (-1, 1):
        sec(k, [(c + s * .85, 21.72), (c + s * .25, 21.72), (c + s * .25, 21.95)], cv - .75, cv + .75, "portland-shade")
    lathe(k, c, cv, [(21.7, .5), (21.98, .46), (22.2, .3), (22.35, .1)], "lead", 8)
    rod(k, (c, cv, 22.3), (c, cv, 22.7), .045, "gilt", 6)


def clock(k):
    """The bracket clock on the bay east of the bellcote (5.5/9 along the centre, geograph 2752474), its dials up and down
    King's Road; its console stands just proud of the window cornice it crosses."""
    u, f = 14.31 + 5.5 * (46.02 - 14.31) / 9, CF
    bx(k, u - .12, u + .12, hid(f - .05), f + .95, 17.15, 17.38, "iron")
    bx(k, u - .1, u + .1, hid(f - .05), f + .34, 16.3, 17.24, "gilt")
    bx(k, u - .2, u + .2, f + .7, f + 1.6, 16.2, 17.3, "iron")
    bx(k, u - .24, u + .24, f + .66, f + 1.64, 17.28, 17.42, "gilt")
    for s in (-1, 1):
        ring = lambda du: [(u + s * du, f + 1.15 + .36 * math.cos(math.tau * i / 10), 16.75 + .36 * math.sin(math.tau * i / 10))
                           for i in range(10)]
        solid(k, [ring(.19), ring(.225)], "white")


def chelsea_old_town_hall(p):
    _SEQ[0] = 0
    k = KitMesh()
    solid(k, [[(u, v, BASE) for u, v in BODY], [(u, v, 18.45) for u, v in BODY]], "cot-brick")
    # ponytail: one flat lead roof at 18.45 behind the slopes; the DSM rear drops to about 16.5-17, unseen from King's Road
    k.finishes[-1] = ("lead", False)
    rear = lambda mid, n: n[1] < -.5 or (abs(n[0]) > .7 and mid[1] < -2.0)
    for z0, z1 in ((10.0, 12.6), (13.8, 16.4)):
        along_edges(k, BODY, 3.5, .6, .1, .03, z0, z1, "window-dark", min_edge=3.0, margin=1.0, keep=rear)
    for u0, u1, f, back in PAVILIONS:
        pavilion(k, u0, u1, f, back)
    centre(k)
    bellcote(k)
    clock(k)
    k.verts = [(A[0] + u * DU[0] + v * NV[0], A[1] + u * DU[1] + v * NV[1], z) for u, v, z in k.verts]
    return k


MODELS = {"chelsea-old-town-hall": chelsea_old_town_hall}
