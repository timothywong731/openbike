"""Cambridge House, 94 Piccadilly (Historic England 1226748, grade I): Matthew Brettingham, 1756-61, late Palladian, refaced in
Portland stone for the Naval and Military Club (the "In and Out", c. 1865-1999); empty since. Built by albert_bridge_landmarks.py.

Survey frame (albert_bridge_survey.json, OSM way 237702955): x across, +y towards Piccadilly (centreline y 34.2), metres OD.
The OSM outline is the house (21.6 m deep, its 7-bay front about 1.8 degrees off x), a canted bow on the garden side, a service
wedge to the east and the strip of the "IN" carriage drive running up to Piccadilly (x 4.6-11.8, y 9-26.3); the forecourt
itself is outside the outline, so it has no railings here, only the drive's two "IN" gate piers with their lamps and gates.
Heights: the DSM over the house (36-39.4 m, one smooth ridge across the whole outline) is the redevelopment's temporary
roof, not the house, so the storeys come from the photographs scaled to the OSM front (25.5 m for 7 bays): rusticated ground
storey from the forecourt (10.25 m OD, the DTM in front), piano nobile with six pedimented windows and a central Venetian
window over a Tuscan porch and a full-width balustraded balcony, square second-floor windows, cornice at 23.4 m, a central
three-bay pediment, a low hipped slate roof and its stacks (TOPS). Photographs (look-only): Commons "Cambridge House,
Piccadilly (geograph 5299411)" (CC BY-SA 2.0), "Cambridge House, Piccadilly - geograph.org.uk - 2667536", "Cambridge house.jpg".
"""
import math

from city_landmarks import along_edges, lathe, obox, prism, rod, scaled, solid
from urban import KitMesh
from _lettering import inscription

INSCRIPTIONS = {"cambridge-house": [
    ("IN", "painted on the carriage drive's gate piers, the Naval and Military Club's 'In and Out' (Wikipedia: Cambridge House; "
           "Commons photographs geograph 5299411 and 2667536)"),
]}
GLASS = {"cambridge-house"}
FINISH = {"camh-slate": "897f80", "camh-brick": "8c7259", "camh-pot": "b9875c", "camh-paving": "b8ab98"}
TOPS = {"cambridge-house": (28.9, "chimney pots from the front's proportions in Commons geograph 5299411 (7 bays over the OSM "
                                  "front's 25.5 m); the DSM top 39.4 m is the redevelopment's temporary roof spanning the outline")}

A = (-16.766, 8.68)                    # west end of the front (OSM)
ANG = math.atan2(9.342 - 8.68, 4.612 - A[0])
W, D = 25.5, 21.56                     # front width (u) and depth (v), the house's own frame: u along the front, v out of it
G = 10.25                              # forecourt ground at the front, m OD
BASE = 9.55                            # under ground_min 9.67
CENTRE = W / 2
BAYS = [CENTRE + k for k in (-10.36, -7.27, -4.18, 0, 4.18, 7.27, 10.36)]
FLOORS = {"ground": (11.2, 13.4), "first": (14.75, 17.8), "second": (20.65, 22.15)}


def to_frame(p):
    u, v, z = p
    c, s = math.cos(ANG), math.sin(ANG)
    return (A[0] + u * c - v * s, A[1] + u * s + v * c, z)


# the house's faces: (s along the face, t out of it, z) -> (u, v, z); each a proper rotation
FACES = {
    "front": lambda s, t, z: (s, t, z),
    "rear": lambda s, t, z: (W - s, -D - t, z),
    "west": lambda s, t, z: (-t, s - D, z),
    "east": lambda s, t, z: (W + t, -s, z),
}


_BACK = [0]


def back(t0):
    """Embedded backs (t0 < 0) all sit inside the wall: step each one a little deeper so no two hidden backs are coplanar."""
    if t0 >= 0:
        return t0
    _BACK[0] = (_BACK[0] + 1) % 13
    return t0 - .0012 * _BACK[0]


def fbox(k, face, s0, s1, t0, t1, z0, z1, color, sheen=False):
    F = FACES[face]
    t0 = back(t0)
    solid(k, [[F(s, t, z) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))] for z in (z0, z1)], color, sheen)


def fslab(k, face, section, t0, t1, color, sheen=False):
    """A section in (s, z) on a face, from t0 to t1 out of it."""
    F = FACES[face]
    t0 = back(t0)
    solid(k, [[F(s, t, z) for s, z in section] for t in (t0, t1)], color, sheen)


def arc(cx, z, r, n, reverse=False):
    pts = [(cx - r * math.cos(math.pi * i / n), z + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return pts[::-1] if reverse else pts


def window(k, face, s, z0, z1, w, rich=False, pediment=False):
    """Dark glazing just proud of the wall; rich: an architrave, a sill, glazing bars; pediment: a triangular one over it."""
    h = w / 2
    fbox(k, face, s - h, s + h, -.05, .03, z0, z1, "window-dark", True)
    fbox(k, face, s - h - .2, s + h + .2, -.05, .13, z0 - .2, z0 - .04, "portland-shade")       # sill
    if not rich:
        fbox(k, face, s - h - .12, s + h + .12, -.05, .09, z1 + .02, z1 + .22, "portland-shade")  # lintel
        return
    for a, b in ((s - h - .16, s - h + .01), (s + h - .01, s + h + .16)):
        fbox(k, face, a, b, -.05, .1, z0 - .1, z1 + .12, "portland-shade")
    fbox(k, face, s - h - .21, s + h + .21, -.05, .12, z1 + .05, z1 + .24, "portland-shade")
    fbox(k, face, s - .03, s + .03, 0, .05, z0 + .01, z1 - .01, "white")
    zm = z0 + (z1 - z0) * .62
    fbox(k, face, s - h + .01, s + h - .01, 0, .045, zm - .03, zm + .03, "white")
    if pediment:
        fslab(k, face, [(s - h - .36, z1 + .22), (s + h + .36, z1 + .22), (s, z1 + .9)], -.05, .2, "portland-shade")


def venetian(k, s):
    """The piano nobile's centre: an arched light between two lower side lights, an archivolt, little cornices, a keystone."""
    z0, zs = 14.75, 17.85
    fslab(k, "front", [(s - .65, z0), (s + .65, z0), (s + .65, zs)] + arc(s, zs, .65, 8, True)[1:-1] + [(s - .65, zs)],
          -.05, .03, "window-dark", True)
    fslab(k, "front", arc(s, zs, .86, 8) + arc(s, zs, .65, 8, True), -.05, .12, "portland-shade")
    fbox(k, "front", s - .12, s + .12, -.05, .17, zs + .6, zs + .95, "portland-shade")                # keystone
    for side in (-1, 1):
        c = s + side * 1.2
        fbox(k, "front", c - .3, c + .3, -.05, .03, z0, 17.55, "window-dark", True)
        fbox(k, "front", c - .02, c + .02, 0, .05, z0 + .01, 17.54, "white")
        a, b = sorted((s + side * .72, s + side * 1.68))
        fbox(k, "front", a, b, -.05, .16, 17.55, 17.9, "portland-shade")                              # side cornice
        a, b = sorted((s + side * 1.5, s + side * 1.68))
        fbox(k, "front", a, b, -.05, .1, 14.6, 17.57, "portland-shade")                              # outer jamb
    fbox(k, "front", s - 1.75, s + 1.75, -.05, .14, 14.55, 14.72, "portland-shade")                 # sill


def run(k, p0, p1, lo, dies=()):
    """A balustrade from p0 to p1 (u, v) on a floor at lo: a plinth, square balusters, a top rail, ending 0.18 m short of each end's
    die centre (the dies are built by the caller) and broken by dies at the given distances along it."""
    (u0, v0), (u1, v1) = p0, p1
    L = math.hypot(u1 - u0, v1 - v0)
    du, dv = (u1 - u0) / L, (v1 - v0) / L
    ang = math.atan2(dv, du)
    stops = [0.0] + sorted(dies) + [L]
    for a, b in zip(stops, stops[1:]):
        a, b = a + .18, b - .18
        mid = ((a + b) / 2)
        cu, cv = u0 + du * mid, v0 + dv * mid
        obox(k, cu, cv, (b - a) / 2, .15, lo - .06, lo + .15, ang, "portland")
        obox(k, cu, cv, (b - a) / 2, .16, lo + .78, lo + .93, ang, "portland")
        n = max(1, int((b - a) / .3))
        for i in range(n):
            t = a + (b - a) * (i + .5) / n
            obox(k, u0 + du * t, v0 + dv * t, .055, .055, lo + .11, lo + .82, ang, "portland")
    for d in dies:
        die(k, u0 + du * d, v0 + dv * d, lo)


def die(k, u, v, lo):
    k.box(u, v, lo - .1, .44, .44, 1.11, "portland")


def house():
    k = KitMesh()
    rect = [(0, -D), (W, -D), (W, 0), (0, 0)]
    prism(k, rect, BASE, 22.6, "portland")
    prism(k, [(-.25, -D - .25), (W + .25, -D - .25), (W + .25, .25), (-.25, .25)], 22.55, 22.97, "portland")   # frieze
    prism(k, [(-.6, -D - .6), (W + .6, -D - .6), (W + .6, .6), (-.6, .6)], 22.95, 23.4, "portland-shade")    # cornice
    prism(k, [(-.1, -D - .1), (W + .1, -D - .1), (W + .1, .1), (-.1, .1)], 19.55, 19.75, "portland-shade")   # sill course
    k.rectangular(W / 2, -D / 2, [(23.35, W - .2, D - .2), (25.4, W - 6.8, D - 6.8)], "camh-slate")          # low hipped roof

    # pediment over the three middle bays, its roof running back into the main roof
    fslab(k, "front", [(6.6, 23.36), (18.9, 23.36), (CENTRE, 25.75)], -.3, .12, "portland")
    fslab(k, "front", [(6.3, 23.3), (CENTRE + .1, 25.69), (CENTRE + .1, 25.99), (6.3, 23.6)], -.27, .35, "portland-shade")
    fslab(k, "front", [(CENTRE - .1, 25.69), (19.2, 23.3), (19.2, 23.6), (CENTRE - .1, 25.99)], -.26, .34, "portland-shade")
    fslab(k, "front", [(6.1, 23.38), (19.4, 23.38), (CENTRE, 25.92)], -4.2, -.25, "camh-slate")

    # chimney stacks (u, v, across, deep, foot)
    for u, v, w, d, foot in ((24.0, -2.2, 1.0, 1.7, 23.5), (15.3, -4.6, .9, 1.4, 25.1), (10.2, -4.6, .9, 1.4, 25.1),
                             (6.6, -4.6, 2.4, 1.0, 25.1), (6.6, -17.0, 2.4, 1.0, 25.1), (19.0, -17.0, 1.6, 1.0, 25.1)):
        k.box(u, v, foot, w, d, 28.35 - foot, "camh-brick")
        k.box(u, v, 28.3, w + .3, d + .3, .22, "portland-shade")
        pots = max(2, int(w / .45))
        for i in range(pots):
            pu = u - w / 2 + w * (i + .5) / pots
            k.lathe(pu, v, [(28.48, .14), (28.9, .11)], "camh-pot", sides=6)

    # front: rusticated ground storey, porch, balcony, piano nobile, second floor
    for z in (10.75, 11.3, 11.85, 12.4, 12.95, 13.5):   # rustication: channels between the openings
        g0, g1 = FLOORS["ground"]
        cuts = [(CENTRE - .95, CENTRE + .95)] + [(b - .6, b + .6) for b in BAYS if abs(b - CENTRE) > 1 and z + .05 > g0 and z < g1]
        edges = [.05] + [e for a, b in sorted(cuts) for e in (a + .05, b - .05)] + [W - .05]
        for a, b in zip(edges[::2], edges[1::2]):
            fbox(k, "front", a, b, -.03, .02, z, z + .05, "portland-shade")
    for b in BAYS:
        if abs(b - CENTRE) > 1:
            window(k, "front", b, *FLOORS["ground"], 1.2)
            window(k, "front", b, *FLOORS["first"], 1.2, rich=True, pediment=True)
        window(k, "front", b, *FLOORS["second"], 1.35, rich=True)
    venetian(k, CENTRE)
    # door and the Tuscan porch: four columns in pairs, an entablature carrying the balcony's centre
    fbox(k, "front", CENTRE - .95, CENTRE + .95, -.05, .08, 10.3, 13.45, "portland-shade")
    fbox(k, "front", CENTRE - .75, CENTRE + .75, -.05, .12, 10.4, 13.25, "wood-dark")
    fbox(k, "front", 9.35, 16.15, -.05, 2.95, 9.8, 10.45, "portland-shade")                              # step
    fbox(k, "front", 9.65, 15.85, -.05, 2.6, 13.95, 14.6, "portland")                                   # entablature
    fbox(k, "front", 9.6, 15.9, 2.1, 2.66, 13.88, 14.12, "portland-shade")                               # its architrave
    for u in (10.15, 10.85, 14.65, 15.35):
        lathe(k, u, 2.15, [(10.4, .36), (10.62, .36), (10.62, .27), (13.6, .23), (13.75, .32), (13.97, .32)], "portland", 12)
        fbox(k, "front", u - .22, u + .22, -.05, .14, 10.4, 13.97, "portland")                          # respond
    # the balcony on consoles, its balustrade, and the porch's
    fbox(k, "front", .02, W - .02, -.05, .95, 14.35, 14.57, "portland-shade")
    for u in [u for u in [(a + b) / 2 for a, b in zip(BAYS, BAYS[1:])] if abs(u - CENTRE) > 3.4] + [.6, W - .6]:
        fbox(k, "front", u - .12, u + .12, -.05, .82, 13.9, 14.37, "portland-shade")
    lo = 14.57
    for u, v in ((.3, .78), (W - .3, .78)):
        die(k, u, v, lo)
    for u, v in ((9.75, .78), (9.75, 2.4), (15.75, 2.4), (15.75, .78)):
        die(k, u, v, 14.6)
    mids = [(a + b) / 2 for a, b in zip(BAYS, BAYS[1:])]
    run(k, (.3, .78), (9.75, .78), lo, [m - .3 for m in mids if m < 9.4])
    run(k, (15.75, .78), (W - .3, .78), lo, [m - 15.75 for m in mids if m > 16.1])
    run(k, (9.75, .78), (9.75, 2.4), 14.6)
    run(k, (9.75, 2.4), (15.75, 2.4), 14.6, [3.0])
    run(k, (15.75, 2.4), (15.75, .78), 14.6)

    # garden front (the middle bays are the bow's), west side, the east side's light-well stretch
    for b in BAYS:
        s = W - b
        if 7.0 < b < 15.6:
            continue
        for name in FLOORS:
            window(k, "rear", s, *FLOORS[name], 1.2)
    for i in range(5):
        s = D * (i + .5) / 5
        for name in FLOORS:
            window(k, "west", s, *FLOORS[name], 1.2)
    for s in (1.9, 4.6):
        for name in ("first", "second"):
            window(k, "east", s, *FLOORS[name], 1.1)
    return k


def merge(m, k, fn):
    base = len(m.verts)
    m.verts += [fn(v) for v in k.verts]
    m.faces += [tuple(base + i for i in f) for f in k.faces]
    m.finishes += k.finishes


def bow(m):
    """The canted bow on the garden side (OSM), full height under the cornice, windows on its three faces."""
    pts = [(-8.574, -12.755), (-8.414, -13.376), (-6.178, -14.771), (-3.207, -14.694), (-.939, -13.147), (-.952, -12.51),
           (-.952, -12.0), (-8.574, -12.25)]
    prism(m, pts, 9.5, 22.35, "portland")
    prism(m, scaled(pts, 1.05), 22.25, 22.65, "portland-shade")
    prism(m, scaled(pts, .97), 22.6, 22.9, "lead")
    front = lambda mid, n: n[1] < -.3
    for z0, z1 in FLOORS.values():
        along_edges(m, pts, 2.2, .55, .08, .03, z0, z1, "window-dark", min_edge=2.0, margin=.4, keep=front)


def wedge(m):
    """The service wedge east of the house (OSM), two storeys over its higher ground."""
    pts = [(8.6, -12.43), (14.812, -12.368), (18.079, 1.381), (8.67, 3.147)]
    prism(m, pts, 9.6, 20.6, "portland-shade")
    prism(m, scaled(pts, 1.03), 20.5, 20.9, "portland")
    outside = lambda mid, n: n[0] > -.5
    for z0, z1 in ((15.3, 17.0), (18.3, 19.8)):
        along_edges(m, pts, 3.0, .55, .08, .03, z0, z1, "window-dark", margin=1.0, keep=outside)


def west_edge(y):
    pts = [(9.342, 4.612), (12.208, 4.549), (13.658, 5.626), (26.315, 5.774)]
    for (y0, x0), (y1, x1) in zip(pts, pts[1:]):
        if y <= y1:
            return x0 + (x1 - x0) * max(0, y - y0) / (y1 - y0)
    return pts[-1][1]


def drive(m):
    """The "IN" drive from Piccadilly down to the house: paving just over the DTM, two gate piers with lamps and an arched gate."""
    east = lambda y: 8.67 + (y - 3.147) * (11.839 - 8.67) / (26.214 - 3.147)
    top = [(9.0, 10.9), (12.208, 11.8), (13.658, 12.15), (16.0, 12.38), (20.0, 12.45), (22.5, 12.52), (24.2, 13.5),
           (25.2, 14.0), (26.25, 14.12)]
    solid(m, [[(west_edge(y), y, 10.5), (east(y), y, 10.5), (east(y), y, z), (west_edge(y), y, z)] for y, z in top], "camh-paving")
    piers = [(6.27, 25.75), (11.28, 25.65)]
    for cx, cy in piers:
        m.box(cx, cy, 13.0, .95, .95, 1.4, "portland-shade")
        m.box(cx, cy, 14.35, .85, .85, 3.05, "portland")
        m.box(cx, cy, 17.35, 1.05, 1.05, .2, "portland-shade")
        m.box(cx, cy, 17.5, .8, .8, .2, "portland")
        m.lathe(cx, cy, [(17.65, .07), (18.05, .07)], "iron", sides=8)
        m.rectangular(cx, cy, [(18.0, .28, .28), (18.6, .36, .36)], "warm-glass", sheen=True)
        m.rectangular(cx, cy, [(18.58, .44, .44), (18.85, .06, .06)], "iron")
        k = KitMesh()   # "IN" on the street face: lettering faces -y, so build it on the back and turn it about the pier
        inscription(k, "IN", .7, cy - .425, 15.9, "ink", x=cx, font="sans", cap=.4)
        merge(m, k, lambda p, cx=cx, cy=cy: (2 * cx - p[0], 2 * cy - p[1], p[2]))
    x0, x1 = piers[0][0] + .425, piers[1][0] - .425
    y = (piers[0][1] + piers[1][1]) / 2
    crown = lambda x: 16.55 + .45 * math.sin(math.pi * (x - x0) / (x1 - x0))
    mid = (x0 + x1) / 2
    for z0, z1 in ((14.12, 14.22), (15.2, 15.28)):
        obox(m, mid, y, (x1 - x0) / 2 + .05, .025, z0, z1, 0, "iron")
    n = 8
    for i in range(n):
        a, b = x0 - .05 + (x1 - x0 + .1) * i / n, x0 - .05 + (x1 - x0 + .1) * (i + 1) / n
        e = (b - a) * .08
        rod(m, (a - e, y, crown(min(max(a, x0), x1))), (b + e, y, crown(min(max(b, x0), x1))), .035, "iron", 4)
    bars = 26
    for i in range(bars):
        x = x0 + (x1 - x0) * (i + .5) / bars
        obox(m, x, y, .016, .016, 13.98, crown(x) + .02, 0, "iron")
    obox(m, mid, y, .03, .03, 13.98, crown(mid) + .03, 0, "iron")   # the meeting stiles


def cambridge_house(p):
    m = KitMesh()
    merge(m, house(), to_frame)
    bow(m)
    wedge(m)
    drive(m)
    return m


MODELS = {"cambridge-house": cambridge_house}
