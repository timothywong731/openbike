"""The Palace Theatre, Cambridge Circus (Historic England 1066339, II*; OSM way 149173471). T.E. Collcutt with G.H. Holloway,
1888-91, built as the Royal English Opera House: an island site in banded Ellistown red brick and Doulton's buff terracotta, slate
and lead roofs, Collcutt's Northern Renaissance. From the list entry: four main storeys; the slight concave front to the Circus in
three main bays between octagonal corbelled corner towers and similar inner turrets crowned by domes, a broad banded gable over all;
arcaded doors under a glazed cantilevered canopy returned to the sides; mullioned, transomed arcaded-light windows (loggias),
moulded terracotta aprons, friezes and cornices, the same details on the side elevations. No lettering (the theatre's name is not
historic inscription).

Look from Wikimedia Commons photographs (look-only, never traced): "Palace Theatre Cambridge Circus.JPG" and "The Palace Theatre
at Cambridge Circus - geograph.org.uk - 7216029.jpg" (the Circus front: the domed corner towers with gablets round the dome, the
two inner turrets, the banded gable with its oculus, two figures at its foot and the figure on the apex pinnacle, the storey
rhythm: arched pairs, mullioned pairs, a broad terracotta frieze, arched triplets over a balcony), "Palace Theatre, Soho, W1.jpg"
(the same front, the canopy) and "Palace Theatre Cambridge Circus London (1).jpg" (the Shaftesbury Avenue side: the banding on
every storey, a domed stair turret behind the corner tower, roof dormers, two small domed turrets at the Greek Street end).

Survey frame (albert_bridge_survey.json "palace-theatre"): x across, y along bearing 135.6 deg. +y is Shaftesbury Avenue (the
route's street, its centreline 7 m out from the wall), -x the Circus front (OSM's three concave edges between two corner
chamfers), -y Romilly Street, +x Greek Street. Heights from the EA LiDAR: pavement 23.9 m OD (DTM median, 23.55 lowest), the main
cornice at the DSM's eaves (43.3 m), the apex figure at the DSM top (51.2 m). Storey heights scaled from the photographs to those.
"""
import math

from city_landmarks import clip, lathe, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"palace-theatre"}
FINISH = {"palace-brick": "cd673d",   # the art bible's red brick (Ellistown red)
          "palace-buff": "e2c4a2",    # Doulton's buff terracotta (photos: pale pinkish buff)
          "palace-terra": "c99c82"}   # the moulded friezes and aprons, a shade deeper

G = 23.87                       # pavement (DTM median)
BASE = 23.25                    # under the lowest DTM point (23.55)
CORNICE = 43.35                 # the main cornice's top (DSM eaves 43.34)
GABLE = 49.0                    # the gable's apex; its pinnacle and figure reach 51.15 (DSM top 51.19)
WIN = "window-dark"


def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def lbox(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color, sheen)


def lslab(m, f, section, w0, w1, color, sheen=False):
    """A section in the frame's u-z run from w0 to w1 inward."""
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def off(poly, d):
    """A counter-clockwise polygon offset outward by d (inward when negative), mitred."""
    out = []
    for i, p1 in enumerate(poly):
        p0, p2 = poly[i - 1], poly[(i + 1) % len(poly)]
        e1, e2 = frame(p0, p1), frame(p1, p2)
        a = (p1[0] - e1[4] * d, p1[1] - e1[5] * d)
        b = (p1[0] - e2[4] * d, p1[1] - e2[5] * d)
        cross = e1[2] * e2[3] - e1[3] * e2[2]
        if abs(cross) < 1e-9:
            out.append(a)
            continue
        s = ((b[0] - a[0]) * e2[3] - (b[1] - a[1]) * e2[2]) / cross
        out.append((a[0] + s * e1[2], a[1] + s * e1[3]))
    return out


def ring(c, r, z, ang, n=8):
    """A regular n-gon about c, circumradius r, with a flat facing ang."""
    return [(c[0] + r * math.cos(ang + math.pi / n + math.tau * k / n), c[1] + r * math.sin(ang + math.pi / n + math.tau * k / n), z)
            for k in range(n)]


def arched(c, hw, z0, zs, n=4):
    """A round-headed light's section in u-z: sill z0, springing zs."""
    return [(c - hw, z0), (c + hw, z0)] + [(c + hw * math.cos(math.pi * k / n), zs + hw * math.sin(math.pi * k / n)) for k in range(n + 1)]


def lights(m, f, c, count, hw, gap, z0, z1, arch, w0=-.07):
    """count lights side by side about c, glass proud of the wall (w0) and of its bands (0.05)."""
    for k in range(count):
        u = c + (k - (count - 1) / 2) * (2 * hw + gap)
        if arch:
            lslab(m, f, arched(u, hw, z0, z1 - hw), w0, .2, WIN, True)
        else:
            lbox(m, f, u - hw, u + hw, w0, .2, z0, z1, WIN, True)


def turret(m, c, ang, r, z0, z1, top, facets=(), storeys=()):
    """An octagonal corbelled tower: buff corbel under z0, banded brick to z1, a cornice, gablets round a lead dome to top, a finial;
    windows on the facets (offsets from ang) for each (z0, z1) in storeys."""
    solid(m, [ring(c, r * .35, z0 - 1.0, ang), ring(c, r, z0 + .1, ang)], "palace-buff")
    prism(m, [q[:2] for q in ring(c, r, 0, ang)], z0, z1, "palace-brick")
    z = z0 + .47                                                 # bands clear of the walls' band and dormer levels
    while z < z1 - .7:
        prism(m, [q[:2] for q in ring(c, r + .07, 0, ang)], z, z + .22, "palace-buff")
        z += .9
    solid(m, [ring(c, r + .03, z1 - .3, ang), ring(c, r + .35, z1, ang), ring(c, r + .35, z1 + .25, ang)], "palace-buff")
    h = top - z1 - .2
    solid(m, [ring(c, r * f, z1 + .2 + h * t, ang) for t, f in ((0, .95), (.3, .9), (.6, .72), (.82, .45), (.95, .2))], "lead")
    a = (r + .35) * math.cos(math.pi / 8) - .1
    hw, gh = r * math.sin(math.pi / 8) * .8, min(.9, h * .45)
    for k in range(8):
        n = ang + math.tau * k / 8
        nx, ny, tx, ty = math.cos(n), math.sin(n), -math.sin(n), math.cos(n)
        solid(m, [[(c[0] + d * nx + s * tx, c[1] + d * ny + s * ty, zz) for s, zz in ((-hw, z1 + .2), (hw, z1 + .2), (0, z1 + .2 + gh))]
                  for d in (a - .3, a)], "palace-buff")
    lathe(m, c[0], c[1], [(top - .05 * h - .05, .14), (top + .25, .22), (top + .4, .1), (top + .95, .03)], "lead", 6)
    for k in facets:
        n = ang + k * math.pi / 4
        ap = r * math.cos(math.pi / 8)
        for s0, s1 in storeys:                                     # glass 0.1 proud of the facet, 0.035 of the bands
            prism(m, [(c[0] + d * math.cos(n) - s * math.sin(n), c[1] + d * math.sin(n) + s * math.cos(n))
                      for d, s in ((ap - .3, -.3), (ap + .1, -.3), (ap + .1, .3), (ap - .3, .3))], s0, s1, WIN, True)


def dormer(m, f, u, w0):
    lbox(m, f, u - .75, u + .75, w0, w0 + 2.2, 43.2, 45.2, "slate")
    lbox(m, f, u - .45, u + .45, w0 - .05, w0 + .2, 43.6, 44.9, WIN, True)
    lslab(m, f, [(u - .95, 45.15), (u + .95, 45.15), (u, 46.0)], w0 - .1, w0 + 2.2, "palace-buff")


def palace_theatre(p):
    m = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 14
    roof = [out[i] for i in (0, 1, 2, 4, 5, 6, 9, 11, 13)]      # the outline less its small corner chamfers

    # Walls: the buff ground storey, the brick body, terracotta bands, the frieze, the balcony and the main cornice
    prism(m, off(out, .08), BASE, 29.3, "palace-buff")
    prism(m, out, 29.0, 42.7, "palace-brick")
    prism(m, off(out, .14), 29.2, 30.3, "palace-terra")                       # moulded aprons
    prism(m, off(out, .2), 27.75, 28.0, "palace-buff")                        # the ground storey's string course
    for z0, z1, d, color in ((31.75, 31.95, .05, "palace-buff"), (33.75, 34.25, .08, "palace-buff"), (35.75, 35.95, .05, "palace-buff"),
                             (37.35, 38.95, .1, "palace-terra"), (39.2, 39.45, .32, "palace-buff"), (39.45, 39.85, .22, "palace-terra"),
                             (40.75, 40.95, .05, "palace-buff")):
        prism(m, off(out, d), z0, z1, color)
    solid(m, [[(*q, z) for q in off(out, d)] for d, z in ((.03, 42.45), (.6, 42.95), (.6, CORNICE))], "palace-buff")

    # Slate mansard over the block, dormers on Shaftesbury Avenue and Romilly Street
    foot, top = off(roof, -.3), off(roof, -2.2)
    for k in range(len(roof)):                                   # the inset keeps every edge's direction (no flipped edge)
        a, b = frame(top[k - 1], top[k]), frame(roof[k - 1], roof[k])
        assert a[6] > .3 and a[2] * b[2] + a[3] * b[3] > .999, k
    solid(m, [[(*q, z) for q in r] for r, z in ((foot, CORNICE - .2), (top, 45.9))], "slate")
    for i, n in ((6, 7), (7, 2), (2, 10)):                         # roof's Shaftesbury edges and its Romilly edge
        f = frame(roof[i], roof[i + 1])
        for k in range(n):
            dormer(m, f, f[6] * (k + .5) / n, .55)

    # Windows: (edge, groups, margin at start, at end); ground storey, arched pairs, mullioned pairs, arched triplets
    for i, n, m0, m1 in ((13, 2, 1.8, .9), (0, 1, .9, .9), (1, 2, .9, 2.0), (3, 12, 2.0, 1.4), (5, 7, 1.4, 1.6),
                         (9, 7, 1.6, .4), (10, 3, .4, .4), (11, 3, .4, 2.0)):
        f = frame(out[i], out[(i + 1) % 14])
        for k in range(n):
            c = m0 + (f[6] - m0 - m1) * (k + .5) / n
            front = i in (13, 0, 1)
            if front:                                                # the arcaded doors under the canopy
                lights(m, f, c, 3 if i == 0 else 2, .45, .25, G + .05, 26.9, True, -.14)
            else:
                lbox(m, f, c - .95, c + .95, -.14, .1, G + .05, 26.8, WIN, True)
            lbox(m, f, c - 1.1, c + 1.1, -.2, .1, 30.35, 30.7, "palace-buff")      # apron under the first storey
            three = i == 0
            lights(m, f, c, 3 if three else 2, .42, .26, 30.75, 33.35, True)
            lights(m, f, c, 3 if three else 2, .42, .26, 34.6, 37.1, False)
            lights(m, f, c, 3, .28, .18, 39.6, 41.95, True)

    # The glazed canopy over the Circus front, returned along both sides (further along Shaftesbury Avenue)
    prism(m, clip(off(out, 2.3), lambda q: -3.5 + .425 * q[1] - q[0]), 27.45, 27.7, "iron")

    # Corner towers on the Circus front's two chamfers, octagonal, corbelled over the corners
    towers = []
    for i in (12, 2):
        e = frame(out[i], out[(i + 1) % 14])
        mid = pt(e, e[6] / 2, 1.1)
        ang = math.atan2(-e[5], -e[4])
        towers.append(mid)
        turret(m, mid, ang, 1.75, 29.3, 46.4, 49.4, (-1, 0, 1), ((30.8, 33.0), (34.6, 37.0), (39.6, 41.6), (44.2, 45.4)))

    # The front: a chord between the towers' centres (Shaftesbury Avenue end first), inner turrets on OSM's two bends
    F = frame(towers[0], towers[1])
    L = F[6]
    out_ang = math.atan2(-F[5], -F[4])
    for v in (out[0], out[1]):                                      # banded piers between the bays from the first storey up
        turret(m, (v[0] + F[4] * .5, v[1] + F[5] * .5), out_ang, 1.0, 30.4, 45.0, 46.7, (-1, 0, 1), ((44.0, 44.8),))

    # The broad banded gable over all, its oculus, the roof behind it, two figures at its foot and the figure on its apex pinnacle
    g0, g1, mid = 1.2, L - 1.2, L / 2
    rake = lambda z: (z - 43.0) / (GABLE - 43.0) * (mid - g0)
    lslab(m, F, [(g0, 43.0), (g1, 43.0), (mid, GABLE)], .75, 1.55, "palace-brick")
    lslab(m, F, [(g0 - .4, 43.1), (g1 + .4, 43.1), (mid, 48.55)], 1.45, 11.0, "slate")
    for z in (44.3, 45.5, 47.3, 48.2):
        a, b = g0 + rake(z) - .15, g0 + rake(z + .2) - .15                 # the ends run on under the copings
        lslab(m, F, [(a, z), (L - a, z), (L - b, z + .2), (b, z + .2)], .69, 1.0, "palace-buff")
    lslab(m, F, [(g0 - .35, 42.9), (g0 + .25, 42.9), (mid, GABLE - .3), (mid, GABLE + .4)], .7, 1.6, "palace-buff")   # the rakes' copings
    lslab(m, F, [(g1 - .25, 42.9), (g1 + .35, 42.9), (mid, GABLE + .4), (mid, GABLE - .3)], .68, 1.62, "palace-buff")
    disc = lambda r, zc: [(mid + r * math.cos(math.tau * k / 12), zc + r * math.sin(math.tau * k / 12)) for k in range(12)]
    lslab(m, F, disc(1.3, 46.35), .6, .9, "palace-buff")
    lslab(m, F, disc(.95, 46.35), .56, .85, WIN, True)
    for u in (mid - 2.4, mid + 2.4):
        lbox(m, F, u - .35, u + .35, .4, 1.1, 43.2, 44.0, "palace-buff")
        x, y = pt(F, u, .75)
        lathe(m, x, y, [(43.95, .27), (44.6, .25), (45.1, .21), (45.2, .11), (45.27, .14), (45.55, .1)], "portland", 8)
    x, y = pt(F, mid, 1.15)
    lathe(m, x, y, [(48.3, .5), (49.75, .5), (49.8, .68), (50.05, .68), (50.1, .32)], "palace-buff", 8)
    lathe(m, x, y, [(50.0, .27), (50.6, .24), (50.95, .2), (51.0, .11), (51.05, .14), (51.15, .1)], "portland", 8)

    # A domed stair turret on Shaftesbury Avenue behind the corner tower, small domed turrets on the Greek Street corners
    e = frame(out[11], out[12])
    turret(m, pt(e, 3.3, .6), math.atan2(-e[5], -e[4]), 1.1, 37.6, 45.4, 47.2, (-1, 0, 1), ((39.8, 41.5),))
    for i in (8, 4):
        e = frame(out[i], out[(i + 1) % 14])
        turret(m, pt(e, e[6] / 2, 1.0), math.atan2(-e[5], -e[4]), 1.2, 38.0, 45.2, 46.9)
    return m


MODELS = {"palace-theatre": palace_theatre}
