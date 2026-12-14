"""Former Simpsons, 203-206 Piccadilly (Historic England 1226639, II*; OSM way 290321029). Joseph Emberton with Felix Samuely,
1935-36: a welded steel frame clad in Portland stone, the one modernist front on Piccadilly. Piccadilly front (list entry and
look-only CC photographs, content/landmarks/SOURCES.md): a black marble shopfront under a thin cantilevered canopy; four showroom
storeys of continuous bronze-framed window bands between Portland aprons tilted outward; plain stone panels each side carrying
bronze flagstaffs, set off by black strips; the fifth floor recessed as a terrace under a full-width concrete canopy with glass-block
panels, the plain flat top. Behind, Leo de Syllas's 1962 roof extension sits back behind the parapet. Jermyn Street front: black
marble shopfronts and a central door, a double-height window over them, regular glazing above and set-back balconies.

Survey frame (albert_bridge_survey.json "simpsons-piccadilly"): x across (east), y along bearing 329.6 deg, +y at Piccadilly. EA
LiDAR: Piccadilly pavement 18.85 m OD, Jermyn Street 17.2 m; the stone front and its parapet 43.0 m, the canopy and main roof
46.2-46.5 m (eaves 46.55), the rear Jermyn Street stages stepping 35.4 / 40 / 43 / 47-48.5 m. The DSM top, 58.67 m, is a plant
room on the 1962 extension (DSM 53.5-55 m over x -10..-3, y -11..10; the 58 m spot inside the outline's west edge at y 4-7),
so the model reaches it without a cited top. The DSM sits about 2 m north of OSM's outline; the stages follow the DSM moved onto it.
Lettering: only the generic trade word BOOKS on the black fascia over the entrance (owner direction 2026-12-14); the historic
sign carries the firm's name, so it is not modelled. Stone: the front's weathered Portland (photos about b5ab98), not the palette's.
"""
import math

from city_landmarks import box, ccw, clip, prism, rod, solid
from _lettering import inscription
from urban import KitMesh

INSCRIPTIONS = {"simpsons-piccadilly": [("BOOKS", "generic trade word, owner direction 2026-12-14")]}
FINISH = {"simp-black": "232226", "simp-bronze": "3b342e", "simp-glassblock": "b8c4bd", "simp-concrete": "cdc6b8",
          "simp-plant": "9d978f", "simp-letter": "d9d6cf",
          "simp-portland": "b9ae9a", "simp-portland-shade": "aca18d"}   # the front's weathered Portland (photos about b5ab98)

G0 = 18.85                         # Piccadilly pavement (DTM 18.7-19.0)
FASCIA = 23.9                      # top of the black marble shop storey
APRON, PITCH = 1.75, 4.2           # stone apron and storey heights over the four showroom storeys
PARAPET = 43.0                     # the stone front's top (DSM 43.0 along the face)
TERRACE = 41.9                     # the fifth-floor terrace behind the parapet
CANOPY = (45.85, 46.35)            # the concrete canopy's soffit and top
ROOF = 46.4                        # the main roof (DSM 46.2)
BAND = (2.0, 17.3)                 # the banded front along Piccadilly, metres from the east corner (photos: a narrow east
                                   # panel and strip, a wide west strip and panel)


def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def lbox(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color, sheen)


def wslab(m, f, u0, u1, section, color):
    """A section in the frame's w-z (w inward) run along the face from u0 to u1."""
    solid(m, [[(*pt(f, u, w), z) for w, z in section] for u in (u0, u1)], color)


def span(poly, y):
    """The west and east ends of a region's edge along y."""
    xs = [q[0] for q in poly if abs(q[1] - y) < 1e-6]
    return min(xs), max(xs)


def windows(m, f, u0, u1, rows, pitch, half, color="window-dark"):
    """Separate windows on a plain face, pitch apart between u0 and u1, at (z0, z1) rows."""
    n = max(1, int((u1 - u0) // pitch))
    for k in range(n):
        c = u0 + (u1 - u0) * (k + .5) / n
        for z0, z1 in rows:
            lbox(m, f, c - half, c + half, -.06, .3, z0, z1, color, True)


def simpsons(p):
    m = KitMesh()
    P = ccw([tuple(v) for v in p["outline"]])
    A, B, C, D, E = P[:5]
    assert A[1] > 20 and B[1] > 20 and D[1] < -20 and E[1] < -20, P
    base = p["ground_min"] - .3
    F = frame(A, B)                          # Piccadilly face, u from the east corner westward
    J = frame(D, E)                          # Jermyn Street face, u from the west corner eastward
    w = lambda q: (q[0] - F[0]) * F[4] + (q[1] - F[1]) * F[5]

    # Volumes, each from below the lowest ground: they part the outline exactly
    east = clip(P, lambda q: q[0] - 8.75)                                  # the bay behind the narrow east panel (DSM 41-44 m)
    Q = clip(P, lambda q: 8.75 - q[0])
    front = clip(clip(Q, lambda q: w(q) - .75), lambda q: 2.9 - w(q))     # behind the shopfront and bands, to the terrace
    R = clip(Q, lambda q: w(q) - 2.9)
    north = clip(R, lambda q: q[1] - 10)
    mid = clip(clip(R, lambda q: q[1] + 11), lambda q: 10 - q[1])
    tall = clip(mid, lambda q: -3 - q[0])                                  # the 1962 roof extension
    core = clip(clip(mid, lambda q: q[0] + 3), lambda q: 5.5 - q[0])
    well = clip(mid, lambda q: q[0] - 5.5)                                 # light well (DSM 27 m)
    rear = clip(R, lambda q: -11 - q[1])
    rear_e = clip(rear, lambda q: q[0] - 3.5)
    rear_w = clip(rear, lambda q: 3.5 - q[0])
    steps = []
    for y0, y1, top in ((-11, -16.5, 47.0), (-16.5, -18.0, 43.0), (-18.0, -21.5, 40.0), (-21.5, -30.0, 35.5)):
        steps.append((clip(clip(rear_w, lambda q, a=y0: a - q[1]), lambda q, b=y1: q[1] - b), top, y0))
    for i, (poly, top, color) in enumerate([(east, 43.2, "simp-portland"), (front, TERRACE, "simp-portland-shade"), (north, ROOF, "simp-portland-shade"),
                             (core, ROOF, "simp-portland-shade"), (tall, 54.5, "simp-portland-shade"), (well, 27.0, "simp-portland-shade"),
                             (rear_e, 48.5, "simp-portland")] + [(s, t, "simp-portland") for s, t, _ in steps]):
        prism(m, poly, base - .02 * i, top, color)    # staggered feet: no two volumes share a bottom edge

    # Piccadilly ground storey: black marble piers, the shop glass, fascia and the cantilevered canopy
    L = F[6]
    lbox(m, F, .02, BAND[0] - .05, -.04, .95, base + .02, FASCIA + .05, "simp-black")
    lbox(m, F, BAND[1] + .05, L - .02, -.04, .95, base + .02, FASCIA + .05, "simp-black")
    lbox(m, F, BAND[0] - .1, BAND[1] + .1, .5, .8, base + .05, 22.9, "window-dark", True)
    for k in range(1, 6):
        u = BAND[0] + (BAND[1] - BAND[0]) * k / 6
        lbox(m, F, u - .05, u + .05, .42, .6, base + .1, 22.88, "simp-bronze")
    lbox(m, F, BAND[0] - .1, BAND[1] + .1, -.05, .78, 22.85, FASCIA, "simp-black")
    door = (BAND[0] + BAND[1]) / 2                                      # the entrance bay: canopy and lettering over it
    lbox(m, F, door - .2 * (BAND[1] - BAND[0]), door + .2 * (BAND[1] - BAND[0]), -1.9, .6, 22.55, 22.8, "simp-black")
    t = KitMesh()
    inscription(t, "BOOKS", 4.5, 0, 23.32, "simp-letter", font="sans", cap=.5)
    base_v = len(m.verts)                    # inscription faces -y; turned so +x reads along u and -y faces out of the fascia
    m.verts += [(*pt(F, door + x, -.02 + y), z) for x, y, z in t.verts]
    m.faces += [tuple(base_v + i for i in face) for face in t.faces]
    m.finishes += t.finishes

    # The stone side panels, the black strips that frame the bands, the bronze flagstaffs
    lbox(m, F, .04, BAND[0] - .45, -.06, 1.0, FASCIA - .1, PARAPET + .3, "simp-portland")
    lbox(m, F, BAND[1] + .8, L - .04, -.06, 1.0, FASCIA - .1, CANOPY[1] - .05, "simp-portland")
    lbox(m, F, BAND[0] - .55, BAND[0] + .05, -.12, 1.08, FASCIA - .15, CANOPY[0] + .05, "simp-black")
    lbox(m, F, BAND[1] - .05, BAND[1] + .9, -.18, 1.05, FASCIA - .15, CANOPY[0] + .05, "simp-black")
    for u in ((BAND[0] - .45) / 2, (BAND[1] + .8 + L) / 2):
        rod(m, (*pt(F, u, .3), 24.6), (*pt(F, u, -1.5), 41.0), .07, "simp-bronze", 6)

    # Four showroom storeys: stone aprons tilted outward, continuous window bands in three bronze-framed groups, the parapet
    u0, u1 = BAND
    dividers = [u0 + (u1 - u0) * t for t in (.24, .62)]
    for k in range(5):
        z0 = FASCIA - .05 + k * PITCH
        z1 = PARAPET if k == 4 else z0 + APRON
        wslab(m, F, u0, u1, [(.9, z0), (-.22, z0), (-.22, z0 + .12), (-.05, z1), (.9, z1)], "simp-portland")
        if k == 4:
            break
        g0, g1 = z1 - .03, z0 + PITCH + .03
        lbox(m, F, u0, u1, .3, .85, g0, g1, "window-dark", True)
        lbox(m, F, u0 + .05, u1 - .05, .24, .38, g1 - .68, g1 - .62, "simp-bronze")
        for d in dividers:
            lbox(m, F, d - .15, d + .15, .18, .45, g0 - .02, g1 + .02, "simp-bronze")
        for j in range(1, 15):
            u = u0 + (u1 - u0) * j / 15
            if min(abs(u - d) for d in dividers) > .4:
                lbox(m, F, u - .035, u + .035, .22, .4, g0 - .02, g1 + .02, "simp-bronze")

    # The recessed fifth floor and its full-width canopy, glass-block panels in its soffit
    g0, g1 = 2.3, BAND[1] + .3
    lbox(m, F, g0, g1, 2.82, 3.1, 42.2, 45.4, "window-dark", True)
    for k in range(1, 12):
        u = g0 + (g1 - g0) * k / 12
        lbox(m, F, u - .04, u + .04, 2.76, 2.95, 42.15, 45.45, "simp-bronze")
    lbox(m, F, .06, BAND[1] + .5, -.4, 3.05, *CANOPY, "simp-concrete")
    cols, rows = 14, 2
    for i in range(cols):
        a, b = .3 + (BAND[1] - .3) * i / cols, .3 + (BAND[1] - .3) * (i + 1) / cols
        for j in range(rows):
            c, d = -.2 + 2.9 * j / rows, -.2 + 2.9 * (j + 1) / rows
            lbox(m, F, a + .12, b - .12, c + .12, d - .12, CANOPY[0] - .06, CANOPY[0] + .08, "simp-glassblock", True)

    # The 1962 extension's window bands and its plant room (the DSM top); a plant housing on the main roof
    xw, xe = span(tall, 10)
    for f in (frame((xe, 10), (xw, 10)), frame((-3, -11), (-3, 10)), frame((span(tall, -11)[0], -11), (-3, -11))):
        for z0, z1 in ((47.6, 49.4), (50.6, 52.4)):
            lbox(m, f, .4, f[6] - .4, -.06, .15, z0, z1, "window-dark", True)
    box(m, -9.2, -6.8, 4.0, 7.5, 54.3, 58.6, "simp-plant")
    box(m, -1.5, 2.5, -3.5, 1.5, ROOF - .2, 48.2, "simp-plant")

    # Jermyn Street: black marble shopfronts and central door, the double-height window, regular glazing; the set-back stages
    LJ = J[6]
    lbox(m, J, .02, LJ - .02, -.05, .5, base + .03, 21.4, "simp-black")
    for a, b in ((1.2, 7.6), (10.8, 17.2)):
        lbox(m, J, a, b, -.09, .3, 17.6, 20.8, "window-dark", True)
    lbox(m, J, 8.4, 10.0, -.08, .3, p["ground_min"] + .03, 20.6, "simp-bronze")
    lbox(m, J, 5.0, 13.4, -.07, .3, 22.2, 28.6, "window-dark", True)
    for k in range(1, 6):
        u = 5.0 + 8.4 * k / 6
        lbox(m, J, u - .05, u + .05, -.12, .1, 22.15, 28.65, "simp-bronze")
    split = 3.5 - D[0]
    windows(m, J, .6, split - .4, ((29.8, 31.8), (32.8, 34.6)), 1.9, .6)
    windows(m, J, split + .2, LJ - .4, ((29.8, 31.8), (32.8, 34.6), (35.9, 37.9), (39.0, 41.0), (42.1, 44.1), (45.2, 47.2)), 1.9, .6)
    for (poly, _, y), row in zip(steps[1:], ((43.8, 46.0), (40.6, 42.4), (36.3, 38.6))):
        a, b = span(poly, y)                     # the higher stage's south face, over this stage's north edge
        windows(m, frame((a, y), (b, y)), .6, b - a - .4, (row,), 1.9, .6)
    return m


MODELS = {"simpsons-piccadilly": simpsons}
