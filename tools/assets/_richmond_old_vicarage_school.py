"""The Old Vicarage School, Richmond Hill (Historic England 1249946, II*): the white-rendered castellated Gothick house that reads
as a small castle from the hill. Survey frame (richmond_survey.json, OSM way 222578405): x across, y along the bearing, +y is
Richmond Hill, z metres OD.

From the list entry and look-only photographs (content/landmarks/SOURCES.md): three storeys over a basement with a set-back
embattled attic, a symmetrical five-bay front to the hill, faceted battlemented turrets at the corners with blind arrow slits and
cross loops, a canted centre bay over an embattled porch with a pointed arch, flanked by faceted shafts; sashes under hood moulds,
pointed lights on the second floor; stucco string courses at every floor. The OSM outline is a plain quadrilateral: the body fills it,
the turrets sit on its corners and stand a little proud, the porch projects 1.5 m toward the road (whose lane starts 4.6 m in front).
The ground falls 0.9 m from the rear left to the front right, so the walls all go down below ground_min.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, ccw, lathe, obox, pointed, prism, solid
from urban import KitMesh

FINISH = {"ovs-render": "ebe2c8", "ovs-shade": "d3c9ae", "ovs-bar": "f4f1e9", "ovs-door": "352e2b"}
GLASS = {"old-vicarage-school"}
INSCRIPTIONS = {}

RENDER, SHADE, BAR, DOOR, GLAZE = "ovs-render", "ovs-shade", "ovs-bar", "ovs-door", "window-dark"
FLOORS = {"g": (28.05, 30.45), "1": (31.95, 34.35), "2": (35.45, 37.3)}   # window sill and head, m OD
STRINGS = (31.15, 34.75)          # floor bands' feet; 0.24 m deep
CORNICE, PARAPET = 37.95, 38.2    # cornice foot, the body's top (the merlons above it)
ATTIC = 40.85                     # the set-back attic's top
TURRET = 40.35                    # turret corbel foot; its merlons reach 42.5 (DSM top 42.56)


def face(a, b):
    """(s, d) -> plan point: s metres along a->b, d outward (right of a counter-clockwise edge)."""
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (lambda s, d: (a[0] + ux * s + uy * d, a[1] + uy * s - ux * d)), length


def plate(m, f, s0, s1, z0, z1, d0, d1, color, sheen=False):
    prism(m, [f(s0, d0), f(s1, d0), f(s1, d1), f(s0, d1)], z0, z1, color, sheen)


def shaped(m, f, section, d0, d1, color, sheen=False):
    """A section in (s, z) on a wall, run outward from d0 to d1."""
    solid(m, [[(*f(s, d0), z) for s, z in section], [(*f(s, d1), z) for s, z in section]], color, sheen)


def window(m, f, s, w, floor, lights=1):
    z0, z1 = FLOORS[floor]
    a, b = s - w / 2, s + w / 2
    if floor == "2":   # pointed lights under a square hood
        zs = z1 - w * .7 / lights
        if lights == 1:
            shaped(m, f, [(a, z0), (a, zs)] + pointed(a, b, zs, z1, 4) + [(b, zs), (b, z0)], -.1, .03, GLAZE, True)
        else:
            plate(m, f, a, b, z0, z1, -.1, .03, GLAZE, True)
    else:
        plate(m, f, a, b, z0, z1, -.1, .03, GLAZE, True)
        top = z0 + .64 * (z1 - z0)
        plate(m, f, a + .03, b - .03, top - .04, top + .04, -.13, .055, BAR)          # meeting rail
    for i in range(1, lights + 1 if lights > 1 else 2):                   # mullions
        x = a + w * i / (lights if lights > 1 else 2)
        if a < x < b:
            plate(m, f, x - .035, x + .035, z0 + .02, z1 - (.08 if floor != "2" else w / 2 / max(lights, 1)), -.12, .07, BAR)
    plate(m, f, a - .08, b + .08, z0 - .12, z0 + .03, -.14, .09, SHADE)          # sill
    plate(m, f, a - .18, b + .18, z1 + .08, z1 + .24, -.16, .13, SHADE)    # hood mould
    for x in (a - .16, b + .05):                                          # its label stops
        plate(m, f, x, x + .11, z1 - .22, z1 + .16, -.15, .11, SHADE)


def offset(pts, ds):
    """A convex counter-clockwise polygon with each edge moved outward by its own distance."""
    lines = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        f, _ = face(a, b)
        lines.append((f(0, ds[i]), f(1, ds[i])))
    out = []
    for i in range(len(lines)):
        (p1, p2), (p3, p4) = lines[i - 1], lines[i]
        d = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
        t = ((p1[0] - p3[0]) * (p3[1] - p4[1]) - (p1[1] - p3[1]) * (p3[0] - p4[0])) / d
        out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    return out


def turret(m, c, out, base):
    """A faceted corner turret: a broad lower stage, the shaft, a corbelled embattled cap; slits and cross loops facing out."""
    x, y = c
    r0, r1, r2 = 1.2, 1.06, 1.3   # lower stage, shaft, cap (vertex radii)
    lathe(m, x, y, [(base, r0), (STRINGS[0] + .2, r0), (STRINGS[0] + .45, r1), (TURRET, r1),
                    (TURRET + .45, r2), (41.6, r2)], RENDER)
    lathe(m, x, y, [(CORNICE - .05, r1 + .07), (CORNICE + .32, r1 + .07)], SHADE)
    lathe(m, x, y, [(TURRET - .12, r1 + .08), (TURRET + .02, r1 + .08)], SHADE)
    ap = r2 * math.cos(math.pi / 8)
    for k in range(8):
        t = k * math.tau / 8
        obox(m, x + (ap - .1) * math.cos(t), y + (ap - .1) * math.sin(t), .25, .14, 41.45, 42.5, t + math.pi / 2, RENDER)
    for k in range(8):   # the facets, k-th between vertices k and k+1
        t0, t1 = math.pi / 8 + k * math.tau / 8, math.pi / 8 + (k + 1) * math.tau / 8
        mid = (t0 + t1) / 2
        facing = math.cos(mid) * out[0] + math.sin(mid) * out[1]
        if facing < .3:
            continue
        for r, zs in ((r0, (28.6,)), (r1, (32.7, 36.4))):
            f, length = face((x + r * math.cos(t0), y + r * math.sin(t0)), (x + r * math.cos(t1), y + r * math.sin(t1)))
            for z in zs:
                if facing < .9 and z == 32.7:   # cross loops on the flats parallel to the walls, slits on the rest
                    plate(m, f, length / 2 - .08, length / 2 + .08, z - .1, z + .8, -.1, .03, GLAZE)
                    plate(m, f, length / 2 - .26, length / 2 + .26, z + .4, z + .55, -.12, .045, GLAZE)
                else:
                    plate(m, f, length / 2 - .07, length / 2 + .07, z, z + 1.15, -.1, .03, GLAZE)


def old_vicarage_school(p):
    m = KitMesh()
    pts = [tuple(q) for q in p["outline"]]   # CCW: right side, front (to the hill), left side, rear
    base = p["ground_min"] - .35
    prism(m, pts, base, PARAPET, RENDER)
    prism(m, offset(pts, [.08] * 4), base - .02, p["ground"] + .4, SHADE)            # plinth
    for z in STRINGS:
        prism(m, offset(pts, [.1] * 4), z, z + .24, SHADE)
    prism(m, offset(pts, [.14] * 4), CORNICE, CORNICE + .2, SHADE)
    along_edges(m, pts, 1.2, .3, .3, .05, PARAPET - .18, PARAPET + .65, RENDER, margin=1.7)  # feet clear of the cornice band
    attic = offset(pts, [-.6, -1.8, -.6, -.6])
    prism(m, attic, PARAPET - .2, ATTIC, RENDER)
    prism(m, offset(attic, [.1] * 4), ATTIC - .45, ATTIC - .3, SHADE)
    along_edges(m, attic, 1.2, .3, .3, .05, ATTIC - .25, ATTIC + .62, RENDER, margin=.9)

    # corner turrets, a little proud of the outline's corners
    for i, q in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % 4]
        u = [(q[0] - a[0]) / math.dist(q, a) + (q[0] - b[0]) / math.dist(q, b),
             (q[1] - a[1]) / math.dist(q, a) + (q[1] - b[1]) / math.dist(q, b)]
        n = math.hypot(*u)
        out = (u[0] / n, u[1] / n)
        turret(m, (q[0] - out[0] * .3, q[1] - out[1] * .3), out, base - .05)

    # windows: front and rear five bays (the front's centre is the porch and bay), sides three
    for i in range(4):
        f, length = face(pts[i], pts[(i + 1) % 4])
        c = length / 2
        bays = ([2.35, 3.95, length - 3.95, length - 2.35] if i == 1 else [2.6, 4.3, length - 4.3, length - 2.6]) if i in (1, 3) else [length * .3, c, length * .7]
        if i == 3:
            bays.insert(2, c)
        for s in bays:
            for floor in "g12":
                window(m, f, s, .95, floor)
        if i == 1:
            front(m, f, c)
        fa, la = face(attic[i], attic[(i + 1) % 4])
        for s in ([la * .22, la / 2, la * .78] if i in (1, 3) else [la * .35, la * .65]):
            plate(m, fa, s - .35, s + .35, 39.05, 39.95, -.1, .03, GLAZE, True)
            plate(m, fa, s - .45, s + .45, 39.95 + .06, 39.95 + .2, -.16, .12, SHADE)
    return m


def front(m, f, c):
    """The centre bay: an embattled porch with a pointed arch, a canted bay over it, two faceted shafts either side."""
    base = 26.0
    plate(m, f, c - 1.6, c + 1.6, base, 31.55, -.3, 1.5, RENDER)
    plate(m, f, c - 1.7, c + 1.7, 31.3, 31.5, -.35, 1.6, SHADE)
    porch = ccw([f(c - 1.6, -.3), f(c - 1.6, 1.5), f(c + 1.6, 1.5), f(c + 1.6, -.3)])
    normal = f(0, 1)
    origin = f(0, 0)
    out = (normal[0] - origin[0], normal[1] - origin[1])
    back = lambda mid, n: n[0] * out[0] + n[1] * out[1] > -.9
    along_edges(m, porch, .8, .2, .3, .04, 31.35, 32.1, RENDER, margin=.35, keep=back)
    a, b = c - .75, c + .75
    shaped(m, f, [(a, 27.15), (a, 29.35)] + pointed(a, b, 29.35, 30.6, 5) + [(b, 29.35), (b, 27.15)], 1.3, 1.53, DOOR)
    shaped(m, f, [(a - .2, 30.7), (b + .2, 30.7), (b + .2, 30.88), (a - .2, 30.88)], 1.28, 1.62, SHADE)   # arch hood
    for s0, sign in ((c - 1.6, 1), (c + 1.6, -1)):   # the side arches (the door, and a blind arch)
        g, length = face(f(s0, -.3), f(s0, 1.5)) if sign > 0 else face(f(s0, 1.5), f(s0, -.3))
        e0, e1 = length / 2 - .5, length / 2 + .5
        shaped(m, g, [(e0, 27.15), (e0, 29.35)] + pointed(e0, e1, 29.35, 30.4, 4) + [(e1, 29.35), (e1, 27.15)], -.1, .03, DOOR)   # g's outward: away from the centre
    for s in (c - 1.6, c + 1.6):   # pinnacles at the porch's front corners
        x, y = f(s, 1.5)
        lathe(m, x, y, [(29.6, .2), (32.25, .2), (32.25, .27), (32.45, .27), (32.45, .2), (32.9, .02)], RENDER)

    # the canted bay, first and second floors, embattled
    bay = ccw([f(c - 1.5, -.2), f(c - .9, .78), f(c + .9, .78), f(c + 1.5, -.2)])
    prism(m, bay, 31.45, 37.85, RENDER)
    prism(m, offset(bay, [.08] * 4), STRINGS[1] - .02, STRINGS[1] + .2, SHADE)
    prism(m, offset(bay, [.1] * 4), 37.55, 37.75, SHADE)
    along_edges(m, bay, .58, .15, .26, .04, 37.6, 38.35, RENDER, margin=.12, keep=back)
    segs = [(f(c - 1.5, -.2), f(c - .9, .78)), (f(c - .9, .78), f(c + .9, .78)), (f(c + .9, .78), f(c + 1.5, -.2))]
    for k, (p0, p1) in enumerate(segs):
        g, length = face(p0, p1)
        for floor in "12":
            window(m, g, length / 2, 1.3 if k == 1 else .5, floor, 3 if k == 1 else 1)

    for s in (c - 1.8, c + 1.8):   # the faceted shafts flanking the bay, up past the parapet
        x, y = f(s, .12)
        lathe(m, x, y, [(base - .05, .34), (39.45, .34), (39.45, .42), (39.75, .42), (39.75, .3), (40.05, .3)], RENDER)
        lathe(m, x, y, [(32.25, .4), (32.4, .4)], SHADE)


MODELS = {"old-vicarage-school": old_vicarage_school}
