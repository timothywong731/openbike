"""The London Pavilion, Piccadilly Circus (Historic England 1226674, II; OSM way 369245408). Built 1885 as a music hall by Worley
and Saunders where Shaftesbury Avenue meets Coventry Street; gutted behind its 1885 front in 1986. A painted stone, French
Renaissance block on a wedge of a site: two street fronts meeting in a round bow that faces the Circus, each front with a giant
Corinthian portico of four columns under a low pediment, three arched bays between the portico and the bow (first-floor windows
under arched recesses with oculi), an arcaded ground storey of shopfronts under a balustraded balcony, an attic storey over the
main cornice, a row of statues on the attic parapet and the pediments, and a slate mansard with round-headed oculus dormers and
iron cresting. No signage, no screens, no lettering.

Look from Wikimedia Commons photographs (look-only, never traced): "London Pavilion.jpg" (the bow, the Coventry Street portico and
the bays between, the domed mansard over the bow), "Londoner Pavillon Piccadilly Circus London.jpg" (the Circus front square on:
storey rhythm, the portico's three tall arched windows, the oculus dormers and the cresting), "London-pavilion-facade.jpg" (2002:
the statues on the pediment and the attic parapet), "London Pavilion Piccadilly Circus London 2020.jpg" and "Body Worlds at the
London Pavilion, Piccadilly Circus - geograph.org.uk - 7278201.jpg" (both fronts and the bow from the Circus).

Survey frame (albert_bridge_survey.json "london-pavilion"): x across, y along bearing 294.5 deg. OSM's outline is a wedge: +y is
the Shaftesbury Avenue front (the route's street, its centreline 7-8 m out), the bow at its west end turns into the Coventry Street
front that faces the Circus (south-west), and the long east side is Great Windmill Street. Heights from the EA LiDAR: pavement
20.36 m OD (DTM median, 19.87 lowest), the mansard's flat top at the DSM eaves (46.17 m) and the cresting at the DSM top (47.3 m).
Storey heights scaled from the photographs to those.
"""
import math

from city_landmarks import lathe, obox, prism, rod, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"london-pavilion"}
BUDGET = {"london-pavilion": 16500}   # over 15000 for the brief's row of statues: 27 figures (~4,600 triangles) and 8 giant columns
FINISH = {"pavilion-cream": "e8d7b8",   # the painted stone (photos: warm cream)
          "pavilion-shade": "cdbc9d"}   # recesses, the balustrade band, the tympana

G = 20.36                    # pavement (DTM median)
CREAM, SHADE, WIN = "pavilion-cream", "pavilion-shade", "window-dark"
BAY = 3.4                    # the arched bays' pitch
COLS = (12.6, 16.4, 20.2, 24.0)     # the portico's columns, metres from the bow along each front
PORTICO = (11.3, 25.3)               # its entablature and pediment
MANSARD = (G + 22.85, .5, G + 25.81, 1.7)   # foot z, inset; top z, inset (top at the DSM eaves, 46.17 m)
CORNERS = {"north": (1.6, 3), "bow": (3.0, 8), "south": (1.8, 3)}   # fillet radius at the wall, segments


# ---- frames and rings ----------------------------------------------------------------------------------------------------------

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


def meet(p1, d1, p2, d2):
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    s = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / cross
    return (p1[0] + s * d1[0], p1[1] + s * d1[1])


def walls(p):
    """The three street lines (point, unit direction, inward normal) in counter-clockwise order: Great Windmill Street,
    Shaftesbury Avenue, Coventry Street, each through its OSM edge."""
    o = p["outline"]
    out = []
    for a, b in ((o[1], o[2]), (o[5], o[6]), (o[9], o[10])):
        length = math.dist(a, b)
        t = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        out.append((tuple(a), t, (-t[1], t[0])))
    return out


def corner(l1, l2, d, r, n):
    """The arc filleting the corner from line l1 into l2, both moved d inward, radius r: n + 1 points."""
    (p1, t1, n1), (p2, t2, n2) = l1, l2
    k = d + r
    c = meet((p1[0] + n1[0] * k, p1[1] + n1[1] * k), t1, (p2[0] + n2[0] * k, p2[1] + n2[1] * k), t2)
    a0, a1 = math.atan2(-n1[1], -n1[0]), math.atan2(-n2[1], -n2[0])
    da = (a1 - a0 + math.pi) % math.tau - math.pi
    return [(c[0] + r * math.cos(a0 + da * i / n), c[1] + r * math.sin(a0 + da * i / n)) for i in range(n + 1)]


def ring(lines, d):
    """The wall line moved d inward (outward when negative), corners filleted; the same vertex count for every d."""
    w, s, c = lines
    pts = []
    for l1, l2, key in ((w, s, "north"), (s, c, "bow"), (c, w, "south")):
        r, n = CORNERS[key]
        pts += corner(l1, l2, d, max(r - d, .3), n)
    return pts


def course(m, lines, steps, color):
    """A course run round the whole block: (inset, z) steps, outward when the inset is negative."""
    solid(m, [[(*q, z) for q in ring(lines, d)] for d, z in steps], color)


def fronts(lines):
    """The two street fronts' frames (Shaftesbury Avenue, Coventry Street) and a map from metres-from-the-bow to the frame's u."""
    pts = ring(lines, 0)
    nn, nb = CORNERS["north"][1] + 1, CORNERS["bow"][1] + 1
    shaft = frame(pts[nn - 1], pts[nn])                     # from the Great Windmill Street end west to the bow
    cov = frame(pts[nn + nb - 1], pts[nn + nb])             # from the bow south-east to the far corner
    return [(shaft, lambda s, L=shaft[6]: L - s), (cov, lambda s: s)], pts[nn:nn + nb]


# ---- details -------------------------------------------------------------------------------------------------------------------

def arch(c, hw, z0, zs, n=6):
    """A round-headed opening's section in u-z: jambs from z0, a semicircle springing at zs."""
    return [(c - hw, z0), (c + hw, z0)] + [(c + hw * math.cos(math.pi * i / n), zs + hw * math.sin(math.pi * i / n))
                                           for i in range(n + 1)]


def disc(c, zc, r, n=8):
    return [(c + r * math.cos(math.tau * (i + .5) / n), zc + r * math.sin(math.tau * (i + .5) / n)) for i in range(n)]


def window(m, f, c, hw, z0, z1, frame_w=.18, cap=True):
    """A plain window: dark glass with a raised surround and a cornice head."""
    lbox(m, f, c - hw, c + hw, -.05, .2, z0, z1, WIN, True)
    for a, b in ((c - hw - frame_w, c - hw), (c + hw, c + hw + frame_w)):
        lbox(m, f, a, b, -.1, .14, z0 - .1, z1 + .02, CREAM)
    lbox(m, f, c - hw - frame_w - .08, c + hw + frame_w + .08, -.2, .16, z0 - .22, z0 - .06, CREAM)       # sill
    if cap:
        lbox(m, f, c - hw - frame_w - .12, c + hw + frame_w + .12, -.24, .17, z1, z1 + .3, CREAM)         # cornice head


def figure(m, x, y, z, ang, raised):
    """A draped standing statue 2.15 m tall on a 0.7 m pedestal, facing ang: one arm lifts a wreath over its head (raised) or
    holds it out in front."""
    c, s = math.cos(ang), math.sin(ang)
    obox(m, x, y, .46, .46, z - .05, z + .65, ang, CREAM)
    z += .65
    lathe(m, x, y, [(z - .05, .34), (z + .25, .36), (z + 1.0, .25), (z + 1.25, .22), (z + 1.55, .3), (z + 1.68, .11),
                    (z + 1.75, .14), (z + 1.98, .13), (z + 2.12, .04)], "portland", 6)
    lx, ly, rx, ry = x - s * .27, y + c * .27, x + s * .27, y - c * .27      # shoulders, left and right of the facing
    if raised:
        hand = (lx + c * .1 - s * .1, ly + s * .1 + c * .1, z + 2.45)
    else:
        hand = (lx + c * .55, ly + s * .55, z + 1.35)
    rod(m, (lx, ly, z + 1.5), hand, .065, "portland", 4)
    lathe(m, hand[0], hand[1], [(hand[2] - .06, .17), (hand[2], .21), (hand[2] + .06, .17)], "portland", 6)    # the wreath
    rod(m, (rx, ry, z + 1.5), (rx + c * .12, ry + s * .12, z + .85), .065, "portland", 4)


def portico(m, f, u):
    """Four giant Corinthian columns on pedestals at the balcony, the entablature and a low pediment with statues."""
    lo, hi = sorted((u(PORTICO[0]), u(PORTICO[1])))
    lbox(m, f, lo - .3, hi + .3, -1.95, .3, G + 6.2, G + 6.78, CREAM)                 # the balcony slab
    for k, s in enumerate(COLS):
        c = u(s)
        x, y = pt(f, c, -1.15)
        lbox(m, f, c - .68, c + .68, -1.83, -.47, G + 6.7, G + 8.0, CREAM)          # pedestal
        lathe(m, x, y, [(G + 7.95, .62), (G + 8.25, .62), (G + 8.3, .5), (G + 15.0, .43)], CREAM, 12)
        lathe(m, x, y, [(G + 14.95, .44), (G + 15.55, .56), (G + 15.95, .68)], SHADE, 12)      # capital
        lbox(m, f, c - .74, c + .74, -1.89, -.41, G + 15.9, G + 16.08, CREAM)       # abacus
        lbox(m, f, c - .4, c + .4, -.2, .1, G + 7.8, G + 16.0, CREAM)               # the respond pilaster on the wall
        if 0 < k < 4:
            lbox(m, f, (u(COLS[k - 1]) + c) / 2 - .9, (u(COLS[k - 1]) + c) / 2 + .9, -1.8, -1.5, G + 6.75, G + 7.7, SHADE)
            lbox(m, f, (u(COLS[k - 1]) + c) / 2 - 1.0, (u(COLS[k - 1]) + c) / 2 + 1.0, -1.86, -1.44, G + 7.66, G + 7.86, CREAM)
            mid = (u(COLS[k - 1]) + c) / 2                                          # the tall arched window behind
            lslab(m, f, arch(mid, 1.0, G + 8.6, G + 14.0), -.06, .2, WIN, True)
            lslab(m, f, arch(mid, 1.25, G + 8.45, G + 14.0), -.03, .25, SHADE)
            lbox(m, f, mid - .2, mid + .2, -.12, .1, G + 14.85, G + 15.45, CREAM)    # keystone
    lbox(m, f, lo, hi, -1.85, .05, G + 16.05, G + 17.38, CREAM)                     # architrave and frieze
    lslab(m, f, [(lo - .25, G + 17.3), (hi + .25, G + 17.3), (hi + .25, G + 17.6), (hi + .05, G + 17.92), (lo - .05, G + 17.92),
                 (lo - .25, G + 17.6)], -2.15, .08, CREAM)                          # cornice
    mid = (lo + hi) / 2
    lslab(m, f, [(lo + .15, G + 17.88), (hi - .15, G + 17.88), (mid, G + 20.1)], -1.7, .5, SHADE)          # tympanum
    for e, ei, dw in ((lo - .15, lo + .5, 0), (hi + .15, hi - .5, .012)):           # raking cornices, crossing past the apex
        past = mid + math.copysign(.35, mid - e)
        lslab(m, f, [(e, G + 17.86), (mid, G + 20.5), (past, G + 20.5 - .35 * 2.64 / abs(mid - e) - .03), (mid, G + 20.02),
                     (ei, G + 17.86)], -2.12 - dw, -1.62 + dw, CREAM)
    for c, z in ((mid, G + 20.4), (lo + .35, G + 17.9), (hi - .35, G + 17.9)):      # apex and corner statues
        x, y = pt(f, c, -1.55)
        figure(m, x, y, z, math.atan2(-f[5], -f[4]), c == mid)


def bay(m, f, c, arched):
    """One bay of a street front, ground to attic: an arched shopfront, the first-floor window, an arched recess with its oculus
    (arched bays) or a second-floor window, the attic window."""
    lslab(m, f, arch(c, 1.15, G + .8, G + 4.0), -.05, .25, WIN, True)
    lslab(m, f, arch(c, 1.4, G + .9, G + 4.0), -.02, .3, SHADE)
    lbox(m, f, c - .22, c + .22, -.12, .1, G + 5.05, G + 5.75, CREAM)              # keystone
    window(m, f, c, .7, G + 8.4, G + 11.2)
    if arched:
        lslab(m, f, arch(c, 1.45, G + 11.55, G + 12.65), -.03, .25, SHADE)
        lslab(m, f, disc(c, G + 12.95, .68), -.08, .2, CREAM)
        lslab(m, f, disc(c, G + 12.95, .44), -.11, .22, WIN, True)
        lbox(m, f, c - .2, c + .2, -.1, .1, G + 13.95, G + 14.45, CREAM)
        window(m, f, c, .5, G + 14.75, G + 15.6, .12, False)
    else:
        window(m, f, c, .6, G + 12.6, G + 15.0)
    window(m, f, c, .55, G + 18.5, G + 20.5, .14, False)


def pilaster(m, f, c):
    lbox(m, f, c - .38, c + .38, -.2, .1, G + 7.8, G + 15.95, CREAM)
    lbox(m, f, c - .5, c + .5, -.32, .12, G + 15.3, G + 15.98, SHADE)               # capital
    lbox(m, f, c - .32, c + .32, -.12, .1, G + 17.9, G + 21.85, CREAM)             # attic strip


def dormer(m, f, c, mansard):
    """A round-headed oculus dormer standing out of the mansard."""
    z0, d0, z1, d1 = mansard
    w = d0 + (G + 23.0 - z0) * (d1 - d0) / (z1 - z0) - .15
    lslab(m, f, arch(c, .95, G + 22.95, G + 24.15, 6), w, w + 1.6, CREAM)
    lslab(m, f, disc(c, G + 24.15, .5), w - .06, w + .5, WIN, True)


def london_pavilion(p):
    m = KitMesh()
    lines = walls(p)
    base = p["ground_min"] - .3
    out = [tuple(v) for v in p["outline"]]

    # Granite plinth on OSM's outline (every vertex down to the ground), the walls on the filleted wedge
    prism(m, [(x + .14 * nx, y + .14 * ny) for (x, y), (nx, ny) in zip(out, normals(out))], base, G + .75, "granite")
    course(m, lines, [(0, base + .02), (0, G + 22.0)], CREAM)

    # Courses round the block: ground-storey cornice and balcony, main entablature and cornice, attic cornice and blocking course
    course(m, lines, [(-.05, G + 6.15), (-.55, G + 6.42), (-.55, G + 6.72)], CREAM)
    course(m, lines, [(-.36, G + 6.68), (-.36, G + 7.72)], SHADE)
    course(m, lines, [(-.44, G + 7.68), (-.44, G + 7.86)], CREAM)
    course(m, lines, [(-.16, G + 15.95), (-.16, G + 17.35)], CREAM)
    course(m, lines, [(-.1, G + 17.28), (-.78, G + 17.62), (-.78, G + 17.95)], CREAM)
    course(m, lines, [(-.06, G + 21.8), (-.52, G + 22.05), (-.52, G + 22.36)], CREAM)
    course(m, lines, [(-.22, G + 22.32), (-.22, G + 22.98)], CREAM)

    # The mansard, its iron cresting
    z0, d0, z1, d1 = MANSARD
    course(m, lines, [(d0, z0), (d1, z1)], "slate")
    top = ring(lines, d1 + .1)
    top = [q for i, q in enumerate(top) if i % 2 == 0 or math.dist(q, top[i - 1]) > 1.0]     # the corners' arcs coarser
    for a, b in zip(top, top[1:] + top[:1]):
        n = max(1, round(math.dist(a, b) / 2.4))
        for k in range(n):
            q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            rod(m, (*q, z1 - .05), (*q, 47.15), .04, "iron", 4)
        rod(m, (*a, 47.1), (*b, 47.1), .045, "iron", 4)
        rod(m, (*a, z1 + .45), (*b, z1 + .45), .035, "iron", 4)

    # The street fronts: arched bays from the bow to the portico, the portico, plainer bays beyond, statues on the parapet
    street, bow = fronts(lines)
    for f, u in street:
        L = f[6]
        near = [1.0 + BAY * (k + .5) for k in range(3)]
        rest = PORTICO[1] + .1, L - 1.0
        k = max(1, round((rest[1] - rest[0]) / BAY))
        far = [rest[0] + (rest[1] - rest[0]) * (i + .5) / k for i in range(k)]
        for s in near:
            bay(m, f, u(s), True)
        for s in far:
            bay(m, f, u(s), False)
        piers = [1.0 + BAY * k for k in range(4)] + [rest[0] + (rest[1] - rest[0]) * i / k for i in range(k + 1)]
        for s in piers:
            pilaster(m, f, u(s))
        for k2, s in enumerate(COLS[:3]):                                          # ground-storey openings under the portico
            bay_ground = (s + COLS[k2 + 1]) / 2
            lslab(m, f, arch(u(bay_ground), 1.3, G + .8, G + 4.2), -.05, .25, WIN, True)
            lslab(m, f, arch(u(bay_ground), 1.55, G + .9, G + 4.2), -.02, .3, SHADE)
        portico(m, f, u)
        for s in near + far + [(PORTICO[0] + PORTICO[1]) / 2 + d for d in (-4.0, 4.0)]:
            dormer(m, f, u(s), MANSARD)
        stat = [s for s in piers if not PORTICO[0] - .5 < s < PORTICO[1] + .5] + [PORTICO[0] - .4, PORTICO[1] + .4]
        for k2, s in enumerate(stat):
            x, y = pt(f, u(s), .2)
            figure(m, x, y, G + 22.98, math.atan2(-f[5], -f[4]), k2 % 2 == 0)

    # The bow: ground-storey doorway, a window and oculus over it, the attic window, a statue over it
    mid = len(bow) // 2
    bf = frame(bow[mid - 1], bow[mid + 1])
    c = bf[6] / 2
    lslab(m, bf, arch(c, 1.0, G + .8, G + 4.0), -.12, .3, WIN, True)
    window(m, bf, c, .62, G + 8.4, G + 11.2)
    lslab(m, bf, disc(c, G + 13.0, .62), -.12, .2, CREAM)
    lslab(m, bf, disc(c, G + 13.0, .4), -.15, .22, WIN, True)
    window(m, bf, c, .5, G + 14.7, G + 15.6, .12, False)
    window(m, bf, c, .5, G + 18.5, G + 20.5, .12, False)
    x, y = pt(bf, c, .2)
    figure(m, x, y, G + 22.98, math.atan2(-bf[5], -bf[4]), True)

    # Great Windmill Street: plain windows on every storey, a dormer over every other bay
    gf = frame(*top_edge(lines))
    n = round((gf[6] - 2.0) / BAY)
    for k in range(n):
        c = 1.0 + (gf[6] - 2.0) * (k + .5) / n
        for z0_, z1_ in ((G + 1.2, G + 4.4), (G + 8.4, G + 11.0), (G + 12.4, G + 14.8), (G + 18.5, G + 20.5)):
            lbox(m, gf, c - .65, c + .65, -.05, .2, z0_, z1_, WIN, True)
        if k % 2:
            dormer(m, gf, c, MANSARD)
    return m


def normals(poly):
    """Each vertex's outward mitre direction scaled so an offset of 1 moves both its edges 1 m out."""
    out = []
    for i, p1 in enumerate(poly):
        p0, p2 = poly[i - 1], poly[(i + 1) % len(poly)]
        n = []
        for a, b in ((p0, p1), (p1, p2)):
            length = math.dist(a, b)
            n.append(((b[1] - a[1]) / length, -(b[0] - a[0]) / length))
        sx, sy = n[0][0] + n[1][0], n[0][1] + n[1][1]
        k = 2 / (sx * n[0][0] + sy * n[0][1] + sx * n[1][0] + sy * n[1][1])
        out.append((sx * k, sy * k))
    return out


def top_edge(lines):
    """The Great Windmill Street wall's straight run, between the south and north fillets."""
    pts = ring(lines, 0)
    return pts[-1], pts[0]


MODELS = {"london-pavilion": london_pavilion}
