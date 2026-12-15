"""St George's Town Hall, 236 Cable Street (Historic England 1242346, grade II): the vestry hall of St George in the East, 1860,
A. Wilson, Italianate. Built by palace_limehouse_landmarks.py.

Survey frame (palace_limehouse_survey.json, OSM way 41981763): x across (east), y along the bearing (north, to Cable Street, whose
graph centreline runs at y 22), metres OD. The OSM outline: the front on Cable Street from (-14.0, 10.12) to (12.59, 10.59), the
west (mural) wall 18.6 m long to y -8.5, the rear stepping back to a wing at y -11.6 east of x -2.4.
List entry: brick with a Portland stone front, slate roof, brick stacks; two storeys, double-depth plan, eight windows wide; the
ground floor rusticated with square-headed windows; Ionic columns between the first-floor bays on pedestals over balustraded
aprons, a dentilled cornice "which has letters ERECTED AD 1860 to frieze"; cartouches in keyed semicircular arches over the
first-floor windows; a porch "to third bay from right" with banded Doric columns before a keyed round-arched doorway, and a
"similar doorway on left" up steps flanked by iron railings; plate-glass sashes; cast-iron railings to the front area.
The LiDAR (EA 1 m DSM/DTM, sampled over the outline): Cable Street at 11.1-11.3, a sunken front area at 9.5-9.9 (the railings),
the open ground west of the mural wall (Library Place and the gardens) at 9.4; the front cornice 24.3-24.4, a low hipped roof on
the front range (ridge 26.1-26.2 at y 4-5, x -11 to 1), a flat roof at 25.0-25.1 behind it on the west half and 23.2-23.9 on the
east, a stack on the mural wall at y 6-7 (27.0).
The Cable Street Mural (1976-83, about 20 by 15 m, Historic England photograph DP264969: the west wall) covers the whole west wall,
facing the 20 m open gap (Library Place and its garden, DSM 9-11 m from x -34 to -14) before the next block, so a rider riding east
along Cable Street sees it obliquely across the gap from about 55 m out, then square on as they pass it, before the front.
It is a copyright artwork: built here only as broad fields of its dominant colours (sky blues, reds, ochre, navy, cream, a little
green and brown) in three rows of blocks, no figures, banners, text or composition; its painted gable follows the parapet's rake,
split by the brick chimney breast as photographed.
Photographs (look-only): Commons "St George's Town Hall, E1 - geograph.org.uk - 1145481" (Peter Thwaite, CC BY-SA 2.0),
"Shadwell , Cable Street mural - geograph.org.uk - 7739289" (CC BY-SA 2.0), "Trumpism Projection SumOfUs Final 1 (44617362931)"
(CC BY 2.0, the front at dusk).
"""
import math

from _lettering import inscription
from city_landmarks import along_edges, lathe, rod, solid
from urban import KitMesh

INSCRIPTIONS = {"st-georges-town-hall": [("ERECTED AD 1860", "Historic England list entry 1242346: letters to the cornice frieze")]}
FINISH = {"sgth-brick": "a88b68",          # the sooty stock brick of the sides and rear (photographs; #c29a62 read orange)
          # the mural's paint, bright as photographed (the first, darker set read maroon and black on the shaded west wall)
          "sgth-mural-red": "d8492f", "sgth-mural-orange": "e57f36", "sgth-mural-navy": "3d4f7a", "sgth-mural-blue": "4f8fd6",
          "sgth-mural-sky": "92c0ea", "sgth-mural-ochre": "e0b04a", "sgth-mural-cream": "ece2cc", "sgth-mural-green": "5f9a52",
          "sgth-mural-brown": "8c5a3a"}

OUTLINE = [(-13.999, 10.117), (-13.663, -8.497), (-2.492, -8.306), (-2.427, -11.565), (12.977, -11.288), (12.587, 10.585)]
BASE = 9.4                       # under ground_min 9.5 (the front area and the open ground west)
STREET = 11.1                    # Cable Street's pavement
FLOOR = 12.3                     # the raised ground floor (porch and door sills)


def frame(a, b, out):
    """(origin, u along a->b, v outward) in plan; out picks the normal's side (+1: right of a->b)."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], dx, dy, out * dy, -out * dx), length


FRONT, L = frame(OUTLINE[0], OUTLINE[5], -1)     # u from the west corner to the east, v out to Cable Street
WEST, LW = frame(OUTLINE[0], OUTLINE[1], 1)      # u from the front corner back along the mural wall, v out to the west
W = .15                                          # the stone front's face, proud of the OSM line

_SEQ = [0]


def hid(t):
    """Hidden faces (backs inside a wall, bottoms under the ground) step a little deeper each time so no two are coplanar."""
    _SEQ[0] = (_SEQ[0] + 1) % 20
    return t - .002 * (1 + _SEQ[0])


def pt(f, u, v, z):
    return (f[0] + u * f[2] + v * f[4], f[1] + u * f[3] + v * f[5], z)


def bx(k, f, u0, u1, v0, v1, z0, z1, color, sheen=False):
    solid(k, [[pt(f, u0, v0, z), pt(f, u1, v0, z), pt(f, u1, v1, z), pt(f, u0, v1, z)] for z in (z0, z1)], color, sheen)


def sec(k, f, pts, v0, v1, color, sheen=False):
    """A section in (u, z) run along v from v0 to v1."""
    solid(k, [[pt(f, u, v, z) for u, z in pts] for v in (v0, v1)], color, sheen)


def run(k, f, us, section, colors):
    """One solid through (v, z) sections at each u in us, each span between two sections coloured colors[i] (no inner faces)."""
    rings = [[pt(f, u, v, z) for v, z in section(u)] for u in us]
    solid(k, rings, colors[0])
    faces = [colors[0]] + [c for c in colors for _ in rings[0]] + [colors[-1]]
    k.finishes[-len(faces):] = [(c, False) for c in faces]


def col(k, f, u, v, levels, color, sides=12):
    x, y, _ = pt(f, u, v, 0)
    lathe(k, x, y, levels, color, sides)


def arc(c, z, r, n, rev=False):
    pts = [(c - r * math.cos(math.pi * i / n), z + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return pts[::-1] if rev else pts


# ---- the stone front -----------------------------------------------------------------------------------------------------------
PITCH = (L - 1.9) / 8                            # eight bays between the corner columns
BAYS = [.95 + PITCH * (i + .5) for i in range(8)]
PORCH, DOOR = BAYS[2], BAYS[3]                   # third bay from the right (west), the similar doorway on its left
GF_TOP, BAND, PED, FF0, FF1, CAP = 16.3, 16.7, 17.95, 18.1, 21.3, 22.55
ARCH, FRIEZE, CORNICE, TOP = 22.85, 23.2, 23.8, 24.45


def round_door(k, c, w):
    """A keyed round-arched doorway with its overlight: the dark opening, the archivolt, the keystone."""
    sec(k, FRONT, [(c - .77, FLOOR - .05), (c + .77, FLOOR - .05)] + arc(c, 14.6, .77, 8, True), hid(w - .05), w + .04, "wood-dark")
    sec(k, FRONT, arc(c, 14.6, .95, 8) + arc(c, 14.6, .75, 8, True), hid(w - .05), w + .14, "portland-shade")
    for a, b in ((c - .95, c - .75), (c + .75, c + .95)):
        bx(k, FRONT, a, b, hid(w - .05), w + .12, FLOOR - .05, 14.62, "portland-shade")
    bx(k, FRONT, c - .17, c + .17, hid(w - .05), w + .2, 15.2, 15.7, "portland")
    bx(k, FRONT, c - .76, c + .76, hid(w), w + .08, 14.5, 14.58, "white")              # the overlight's transom


def ground_floor(k):
    bx(k, FRONT, -.15, L + .15, hid(-.35), W, hid(BASE), ARCH + .03, "portland")             # the stone front
    bx(k, FRONT, -.22, L + .22, hid(-.3), W + .12, hid(BASE), 11.9, "portland-shade")  # plinth
    z = 12.6
    while z < GF_TOP - .2:                                                             # rustication
        bx(k, FRONT, -.1, L + .1, W - .15, W + .025, z, z + .07, "portland-shade")
        z += .55
    bx(k, FRONT, -.25, L + .25, W - .17, W + .2, GF_TOP, BAND, "portland-shade")   # string course
    for c in BAYS:
        if c in (PORCH, DOOR):
            continue
        bx(k, FRONT, c - .66, c + .66, hid(W - .05), W + .07, 12.5, 15.3, "window-dark", True)
        bx(k, FRONT, c - .64, c + .64, hid(W + .05), W + .1, 13.9, 13.96, "white")     # meeting rail
        bx(k, FRONT, c - .82, c + .82, hid(W - .05), W + .16, 12.32, 12.52, "portland-shade")
        bx(k, FRONT, c - .88, c + .88, hid(W - .05), W + .1, 15.28, 15.75, "portland-shade")
        bx(k, FRONT, c - .16, c + .16, hid(W - .05), W + .17, 15.22, 15.85, "portland")
    round_door(k, PORCH, W)
    round_door(k, DOOR, W)


def first_floor(k):
    bx(k, FRONT, -.2, L + .2, W - .19, W + .18, PED - .15, PED, "portland")       # the sill course
    for c in BAYS:
        bx(k, FRONT, c - .78, c + .78, hid(W - .05), W + .02, BAND + .15, PED - .2, "stone-dark")   # balustraded apron
        for i in range(4):
            b = c - .6 + .4 * i
            bx(k, FRONT, b - .08, b + .08, hid(W - .05), W + .1, BAND + .08, PED - .13, "portland")
        bx(k, FRONT, c - .74, c + .74, hid(W - .05), W + .05, FF0, FF1 + .02, "window-dark", True)
        bx(k, FRONT, c - .7, c + .7, hid(W + .03), W + .08, 19.75, 19.81, "white")
        for a, b in ((c - .9, c - .72), (c + .72, c + .9)):                                 # architrave
            bx(k, FRONT, a, b, hid(W - .05), W + .12, FF0 - .05, FF1 + .05, "portland-shade")
        bx(k, FRONT, c - .95, c + .95, hid(W - .05), W + .14, FF1, FF1 + .14, "portland-shade")
        sec(k, FRONT, arc(c, FF1 + .12, .74, 8, True), hid(W - .05), W + .04,
            "stone-dark")                                                                   # the tympanum
        sec(k, FRONT, arc(c, FF1 + .12, .9, 8) + arc(c, FF1 + .12, .72, 8, True), hid(W - .05), W + .16, "portland-shade")
        bx(k, FRONT, c - .14, c + .14, hid(W - .05), W + .2, FF1 + .78, CAP - .05, "portland")       # keystone
        oval = lambda ru, rz, v: [pt(FRONT, c + ru * math.cos(math.tau * i / 10), v, FF1 + .5 + rz * math.sin(math.tau * i / 10))
                                  for i in range(10)]
        solid(k, [oval(.3, .26, hid(W + .02)), oval(.3, .26, W + .16)], "portland")         # cartouche
    for u0, u1 in ((-.1, .62), (L - .62, L + .1)):                                          # corner pilasters
        bx(k, FRONT, u0, u1, hid(W - .05), W + .22, BAND - .08, ARCH + .08, "portland")
    for c in [.95] + [.95 + PITCH * j for j in range(1, 8)] + [L - .95]:                      # Ionic columns on pedestals
        bx(k, FRONT, c - .45, c + .45, hid(W - .05), W + .62, BAND - .05, PED - .1, "portland")
        bx(k, FRONT, c - .5, c + .5, hid(W - .05), W + .67, PED - .12, PED + .02, "portland-shade")
        col(k, FRONT, c, W + .2, [(PED, .37), (PED + .18, .37), (PED + .18, .33), (CAP - .12, .29), (CAP - .12, .32),
                                  (CAP + .05, .32)], "portland")
        bx(k, FRONT, c - .44, c + .44, hid(W - .05), W + .6, CAP, ARCH + .05, "portland-shade")
        for s in (-1, 1):                                                                   # volutes
            rod(k, pt(FRONT, c + s * .4, W - .05, 22.68), pt(FRONT, c + s * .4, W + .58, 22.68), .12, "portland", 6)


def entablature(k):
    """Architrave, the lettered frieze, a dentilled cornice and the blocking course, returned 1.2 m along both side walls."""
    bx(k, FRONT, -.45, L + .45, hid(-1.2), W + .55, ARCH, FRIEZE, "portland-shade")
    bx(k, FRONT, -.4, L + .4, hid(-1.2), W + .5, FRIEZE - .05, CORNICE + .05, "portland")
    bx(k, FRONT, -.55, L + .55, hid(-1.25), W + .66, CORNICE, CORNICE + .14, "portland-shade")
    bx(k, FRONT, -.5, L + .5, hid(-1.2), W + .5, CORNICE + .1, 24.07, "portland-shade")   # behind the dentils
    u = -.35
    while u < L + .3:                                                                       # dentils
        bx(k, FRONT, u, u + .16, hid(W + .5), W + .8, CORNICE + .12, 24.05, "portland")
        u += .32
    bx(k, FRONT, -.7, L + .7, hid(-1.3), W + 1.05, 24.03, 24.28, "portland-shade")
    solid(k, [[pt(FRONT, u, v, z) for v, z in ((hid(-1.3), 24.26), (W + 1.05, 24.26), (W + .75, TOP), (hid(-1.3), TOP))]
              for u in (-.68, L + .68)], "portland")
    bx(k, FRONT, -.2, L + .2, hid(-1.1), W + .3, hid(TOP), 24.8, "portland")             # blocking course
    t = KitMesh()
    inscription(t, "ERECTED AD 1860", 6.0, 0, (FRIEZE + CORNICE) / 2, "lead-dark", cap=.36)
    for x, y, z in t.verts:                     # the letters face -y: turn them out of the frieze
        k.verts.append(pt(FRONT, L / 2 - x, W + .5 - y, z))
    base = len(k.verts) - len(t.verts)
    k.faces += [tuple(base + i for i in face) for face in t.faces]
    k.finishes += t.finishes


def porch_and_steps(k):
    """The porch's banded Doric columns, entablature and steps; the similar doorway's steps and railings; the area railings."""
    c, d = PORCH, W + 1.9
    bx(k, FRONT, c - 1.75, c + 1.75, hid(W - .05), d + .2, hid(BASE), FLOOR, "portland-shade")       # porch floor over the area
    solid(k, [[pt(FRONT, u, v, z) for v, z in ((d + .1, hid(STREET - .3)), (d + 1.4, STREET - .3), (d + 1.4, STREET + .3),
                                                (d + 1.0, STREET + .3), (d + 1.0, STREET + .6), (d + .6, STREET + .6),
                                                (d + .6, STREET + .9), (d + .1, STREET + .9))]
              for u in (c - 1.5, c + 1.5)], "portland-shade")                                        # steps down to the street
    for s in (-1, 1):
        u = c + s * 1.35
        bx(k, FRONT, u - .25, u + .25, hid(W - .05), W + .25, FLOOR - .05, 15.5, "portland")        # responds
        col(k, FRONT, u, d - .15, [(FLOOR - .05, .34), (FLOOR + .25, .34), (FLOOR + .25, .26), (12.95, .26), (12.95, .31), (13.3, .31),
                                   (13.3, .26), (13.95, .26), (13.95, .31), (14.3, .31), (14.3, .26), (15.1, .25),
                                   (15.1, .32), (15.5, .32)], "portland", 10)
    bx(k, FRONT, c - 1.8, c + 1.8, hid(W - .05), d + .3, 15.45, 16.1, "portland")                    # entablature
    bx(k, FRONT, c - 1.9, c + 1.9, hid(W - .05), d + .4, 16.05, 16.35, "portland-shade")
    # the similar doorway up its own steps, iron railings either side
    e, a = DOOR, W + 1.9
    solid(k, [[pt(FRONT, u, v, z) for v, z in ((hid(W - .05), hid(BASE)), (a + .2, BASE), (a + .2, STREET + .3),
                                                (a - .2, STREET + .3), (a - .2, STREET + .6), (a - .6, STREET + .6),
                                                (a - .6, STREET + .9), (a - 1.0, STREET + .9), (a - 1.0, FLOOR), (hid(W - .05), FLOOR))]
              for u in (e - .95, e + .95)], "portland-shade")
    for s in (-1, 1):
        u = e + s * .88
        rod(k, pt(FRONT, u, W + .1, FLOOR + .95), pt(FRONT, u, a + .2, STREET + .95), .035, "iron")
        for v in (W + .4, a - .7, a + .15):
            z = FLOOR - (v - W - .1) / (a + .1 - W) * (FLOOR - STREET)
            rod(k, pt(FRONT, u, v, z - .5), pt(FRONT, u, v, z + .95), .025, "iron")
    # the front area: its retaining kerb and cast-iron railings, broken at the porch and the doorway steps
    gaps = [(-1.0, -.3), (c - 1.7, c + 1.7), (e - .9, e + .9), (L + .3, L + 1)]
    for (_, u0), (u1, _) in zip(gaps, gaps[1:]):
        bx(k, FRONT, u0, u1, a, a + .3, hid(BASE), STREET + .15, "portland-shade")
        bx(k, FRONT, u0, u1, a + .12, a + .18, STREET + 1.0, STREET + 1.06, "iron")
        n = max(2, int((u1 - u0) / .3))
        for i in range(n):
            u = u0 + .1 + (u1 - u0 - .2) * i / (n - 1)
            rod(k, pt(FRONT, u, a + .15, STREET + .1), pt(FRONT, u, a + .15, STREET + 1.12), .018, "iron")


# ---- the mural wall --------------------------------------------------------------------------------------------------------------
RAKE = [(0.0, 24.75), (5.3, 25.55), (10.0, 25.35), (16.2, 25.3), (LW + .05, 24.1)]   # the parapet over the west wall (DSM)


def rake(u):
    for (u0, z0), (u1, z1) in zip(RAKE, RAKE[1:]):
        if u <= u1:
            return z0 + (z1 - z0) * (u - u0) / (u1 - u0)
    return RAKE[-1][1]


def kinks(u0, u1, cuts):
    """The section stations from u0 to u1: the block edges and the rake's kinks between them."""
    return sorted({u0, u1, *cuts, *(u for u, _ in RAKE if u0 < u < u1)})


def mural_wall(k):
    # the rendered wall the mural is painted on, its top the parapet's rake, and the coping along it
    us = [.05] + [u for u, _ in RAKE][1:]
    back, foot = hid(-.22), hid(BASE)
    run(k, WEST, us, lambda u: [(back, foot), (.05, foot), (.05, rake(u)), (back, rake(u))], ["portland-shade"] * 4)
    run(k, WEST, [-.05] + us[1:-1] + [LW + .1], lambda u: [(-.4, rake(u) - .06), (.14, rake(u) - .06), (.14, rake(u) + .14),
                                                          (-.4, rake(u) + .14)], ["stone-dark"] * 4)
    bx(k, WEST, .2, LW - .1, -.02, .14, hid(BASE), 10.5, "sgth-brick")                    # the brick plinth under the paint
    # the paint: three rows of broad colour fields (sky over the crowd's reds, navy and ochre), each row one solid
    rows = ((.25, LW - .15, 10.45, 14.25, .02, .1, (3.7, 7.9, 12.6, 15.8),
             ("sgth-mural-red", "sgth-mural-navy", "sgth-mural-ochre", "sgth-mural-red", "sgth-mural-brown")),
            (.25, LW - .15, 14.4, 19.5, .02, .1, (2.6, 6.2, 9.3, 13.7),
             ("sgth-mural-ochre", "sgth-mural-red", "sgth-mural-orange", "sgth-mural-navy", "sgth-mural-green")),
            (.35, LW - .25, 19.4, None, .01, .12, (4.3, 8.4, 11.9, 15.1),
             ("sgth-mural-sky", "sgth-mural-blue", "sgth-mural-cream", "sgth-mural-red", "sgth-mural-blue")))
    for u0, u1, z0, z1, v0, v1, cuts, colors in rows:
        us = kinks(u0, u1, cuts)
        edges = [u0, *cuts, u1]
        spans = [colors[max(i for i, e in enumerate(edges[:-1]) if e <= a)] for a in us[:-1]]
        top = (lambda u: z1) if z1 else (lambda u: rake(u) - .35)
        run(k, WEST, us, lambda u, top=top: [(v0, z0), (v1, z0), (v1, top(u)), (v0, top(u))], spans)
    bx(k, WEST, .15, LW - .05, -.01, .13, 14.2, 14.45, "sgth-mural-cream")                # the painted border between rows
    # the brick chimney breast that splits the painted gable, and the stack at its front end
    bx(k, WEST, 9.6, 10.9, hid(-.6), .45, 14.3, 26.45, "sgth-brick")
    bx(k, WEST, 9.5, 11.0, hid(-.7), .55, 26.4, 26.58, "stone-dark")
    bx(k, WEST, 3.0, 4.3, -1.1, .2, hid(24.0), 26.85, "sgth-brick")
    bx(k, WEST, 2.9, 4.4, -1.2, .3, 26.82, 27.0, "stone-dark")


# ---- the body and roofs ------------------------------------------------------------------------------------------------------------
def body(k):
    solid(k, [[(x, y, z) for x, y in OUTLINE] for z in (BASE, 24.2)], "sgth-brick")
    k.finishes[-1] = ("lead", False)
    # sash windows on the brick sides and rear (not the front, not the mural wall)
    keep = lambda mid, n: not (n[1] > .9 and mid[1] > 9) and not (n[0] < -.9 and mid[0] < -13)
    for z0, z1 in ((12.5, 15.3), (18.1, 21.3)):
        along_edges(k, OUTLINE, 3.1, .6, .1, .03, z0, z1, "window-dark", min_edge=3.0, margin=1.4, keep=keep)
    # the flat roof behind the front range on the west half (25.0, the DSM), inside the walls
    solid(k, [[(x, y, z) for x, y in ((-13.35, -8.0), (-4.0, -7.85), (-4.0, .6), (-13.5, .4))] for z in (hid(24.1), 25.0)], "lead")
    # the front range's low hipped slate roof behind the blocking course, ridge 26.2 at y 4.8
    ring = lambda u0, u1, v0, v1, z: [pt(FRONT, u0, v0, z), pt(FRONT, u1, v0, z), pt(FRONT, u1, v1, z), pt(FRONT, u0, v1, z)]
    solid(k, [ring(.3, 18.6, -9.4, -.25, hid(24.15)), ring(4.3, 14.8, -5.55, -5.45, 26.2)], "slate")


def st_georges_town_hall(p):
    _SEQ[0] = 0
    k = KitMesh()
    body(k)
    ground_floor(k)
    first_floor(k)
    entablature(k)
    porch_and_steps(k)
    mural_wall(k)
    return k


MODELS = {"st-georges-town-hall": st_georges_town_hall}
