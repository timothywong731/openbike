"""The Institution of Civil Engineers, One Great George Street (OSM way 31116957), at Great George Street and Storey's Gate.
Historic England 1066740 (II): James Miller, 1910-13, a monumental Edwardian Baroque corner block in Portland stone with slate roofs;
two main storeys over a half basement, nine windows wide in a symmetrical composition with a central entrance and slightly advanced
end bays; a channelled ground floor with a central Ionic columned portal under an elaborately carved group; a giant colonnade to the
first floor; a deep entablature with a balustraded parapet; a tall attic to the corner pavilion.

Survey frame (palace_limehouse_survey.json "institution-of-civil-engineers"): x across (+x east), y along bearing 6 deg (+y north, at
Great George Street). The OSM outline is the walls' face. From the look-only Commons photographs ("Institution of Civil Engineers,
One Great George Street, London.jpg", "...One Great George Street 2026-05-04.jpg", "Instituion of Civil Engineers.jpg",
"Institution of Civil Engineers, Westminster - geograph.org.uk - 3085392.jpg" (the Storey's Gate corner, with both street plates),
"The Institution of Civil Engineers - geograph.org.uk - 2020105.jpg", "View of the Institution of Civil Engineers building from
Horse Guards Road - geograph.org.uk - 3888617.jpg"): the Great George Street front is seven bays between two fully channelled end
pavilions, three arched ground-floor windows either side of the portal, eight giant composite columns standing on pedestals over the
ground storey with balustraded balconies between them, tall windows under hoods and panels; each pavilion has an arched niche
window over a tripartite one. The corner pavilion (north-west, at Storey's Gate, not towards Parliament Square) carries the tall
attic; its Storey's Gate face has two columns in antis; the Storey's Gate front recedes behind it in four bays with segmental
pedimented windows between pilasters to a second advanced bay at the south-west. Stone-balustraded basement areas along both streets.
The EA LiDAR (1 m DSM): the Great George Street range's parapet at 26.5-27.5 m OD, the corner attic 32.5-33.2 m, roof storeys over
the west and south-west ranges at 30-34 m, the east end (both wings beside the light well in the east side) at 33-36 m with its top,
38.6 m, over the north wing: built as an attic with a plant housing. The ground falls from Great George Street's pavement (5.1 m)
to 0.3 m in the DTM's lowest point (the basement area): the base reaches under it. The east and south faces are party walls (the
DSM's neighbours stand against them): plain stone, nothing past the outline. No lettering: the portal's carved name is the
occupant's (operator) name, and the carved group over the portal (the Institution's arms) is suggested by mass only.
"""
import math

from city_landmarks import ccw, clip, inside, lathe, pointed, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}

E = .03                                    # runs stop short of corners: no coplanar end faces
PAVE_N, PAVE_W = 5.05, 4.0                 # Great George Street's and Storey's Gate's pavements (DTM 4.4-5.1, 3.4-4.5)
AREA = 2.4                                 # the basement areas' floor
GF = 6.25                                  # ground floor: seven steps up from Great George Street
LEDGE = (12.85, 13.55)                     # the ground storey's cornice, the colonnade's podium
PED = 14.8                                 # column pedestals
ENT = (23.4, 25.0)                         # entablature
TOP = 26.4                                 # cornice top; parapet to 27.45
PAV = 8.0                                  # end pavilions along Great George Street
PUBLIC = (7, 8, 9, 10, 11, 12)             # outline edges on the streets; the rest are party walls and the east light well


# ---- frames: u along an edge a -> b, w inward (left of a counter-clockwise outline), z up -----------------------------------------

def frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)


def pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def uw(f, p):
    dx, dy = p[0] - f[0], p[1] - f[1]
    return dx * f[2] + dy * f[3], dx * f[4] + dy * f[5]


def off(poly, d):
    """A counter-clockwise polygon's edges moved outward by d (one distance, or one per edge: edge i runs from vertex i), mitred."""
    n = len(poly)
    ds = list(d) if isinstance(d, (list, tuple)) else [d] * n
    out = []
    for i, p1 in enumerate(poly):
        e1, e2 = frame(poly[i - 1], p1), frame(p1, poly[(i + 1) % n])
        a = (p1[0] - e1[4] * ds[i - 1], p1[1] - e1[5] * ds[i - 1])
        b = (p1[0] - e2[4] * ds[i], p1[1] - e2[5] * ds[i])
        cross = e1[2] * e2[3] - e1[3] * e2[2]
        if abs(cross) < 1e-9:
            out.append(a)
            continue
        s = ((b[0] - a[0]) * e2[3] - (b[1] - a[1]) * e2[2]) / cross
        out.append((a[0] + s * e1[2], a[1] + s * e1[3]))
    return out


def tidy(poly):
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > .02:
            out.append(p)
    return out[:-1] if math.dist(out[0], out[-1]) <= .02 else out


def lbox(m, f, u0, u1, w0, w1, z0, z1, color):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, color)


def lslab(m, f, section, w0, w1, color):
    """A section in the frame's u-z, run from w0 to w1."""
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color)


def along(m, f, u0, u1, section, color):
    """A section in the frame's w-z, run along the face from u0 to u1."""
    solid(m, [[(*pt(f, u, w), z) for w, z in section] for u in (u0, u1)], color)


def run(poly, i0, i1, f=None, u0=None, u1=None):
    """The points of a polygon from vertex i0 to vertex i1 + 1; with a frame f parallel to edge i0 (i1), the run starts (ends) on
    that edge where f's u is u0 (u1)."""
    pts = [poly[k % len(poly)] for k in range(i0, i1 + 2)]
    for end, u, (a, b) in ((0, u0, (pts[0], pts[1])), (-1, u1, (pts[-2], pts[-1]))):
        if u is not None:
            ua, ub = uw(f, a)[0], uw(f, b)[0]
            t = (u - ua) / (ub - ua)
            pts[end] = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    return pts


def strip(m, outer, inner, z0, z1, color):
    """One prism over the band between two runs of points (outer and inner, same direction): a ring's pieces in one solid, so
    no two pieces share a corner."""
    prism(m, outer + inner[::-1], z0, z1, color)


def arch(c, half, z0, zs, n=4):
    return [(c - half, z0), (c + half, z0), (c + half, zs)] + pointed(c - half, c + half, zs, zs + half, n)[::-1] + [(c - half, zs)]


def archband(c, ri, ro, zs, n=4):
    return ([(c - ro, zs)] + pointed(c - ro, c + ro, zs, zs + ro, n) + [(c + ro, zs), (c + ri, zs)]
            + pointed(c - ri, c + ri, zs, zs + ri, n)[::-1] + [(c - ri, zs)])


# ---- parts ------------------------------------------------------------------------------------------------------------------------

def bands(m, f, u0, u1, z0, z1, w0, pitch, cuts=()):
    """Channelled rustication: shadowed joints 0.06 m proud of the face at w0, cut round openings (a, b, za, zb)."""
    z = z0
    while z + .1 < z1:
        spans, a = [], u0 + .1
        for c0, c1, za, zb in sorted(cuts):
            if za <= z + .1 and z <= zb and c1 > a:
                if c0 > a:
                    spans.append((a, c0))
                a = max(a, c1)
        spans.append((a, u1 - .1))
        for a, b in spans:
            if b - a > .25:
                lbox(m, f, a, b, w0 - .06, w0 + .05, z, z + .1, "portland-shade")
        z += pitch


def column(m, f, u, w, z0, z1, r, sides=12):
    """A giant order column on its base, the shaft tapering to a capital spreading under the abacus."""
    lathe(m, *pt(f, u, w), [(z0, r * 1.15), (z0 + .3, r * 1.15), (z0 + .32, r), (z1 - .7, r * .86), (z1 - .66, r * 1.04),
                            (z1, r * 1.32)], "portland", sides)


def arched_window(m, f, c, hw, z0, zs, w0=0.0):
    lslab(m, f, arch(c, hw, z0, zs), w0 - .03, w0 + .1, "window-dark")
    lslab(m, f, archband(c, hw, hw + .5, zs), w0 - .1, w0 + .05, "portland")
    lbox(m, f, c - .22, c + .22, w0 - .18, w0 + .04, zs + hw + .3, zs + hw + .62, "portland")        # keystone
    lbox(m, f, c - hw - .2, c + hw + .2, w0 - .14, w0 + .05, z0 - .2, z0, "portland")                  # sill


def tall_window(m, f, c, hw, z0, z1, w0=0.0, hood="cornice"):
    lbox(m, f, c - hw, c + hw, w0 - .03, w0 + .1, z0, z1, "window-dark")
    for a, b in ((c - hw - .2, c - hw), (c + hw, c + hw + .2)):
        lbox(m, f, a, b, w0 - .12, w0 + .1, z0 - .1, z1 + .05, "portland")
    if hood == "segment":
        lbox(m, f, c - hw - .35, c + hw + .35, w0 - .3, w0 + .1, z1 + .05, z1 + .3, "portland")
        lslab(m, f, [(c - hw - .45, z1 + .3), (c + hw + .45, z1 + .3), (c + hw * .5, z1 + .62), (c - hw * .5, z1 + .62)],
              w0 - .32, w0 + .1, "portland")
    else:
        lbox(m, f, c - hw - .35, c + hw + .35, w0 - .32, w0 + .1, z1 + .05, z1 + .35, "portland")


def balustrade(m, f, u0, u1, w0, w1, z, h=.95, pitch=.34):
    """Plinth, square-cut balusters and a rail between u0 and u1, w0 outside w1."""
    lbox(m, f, u0, u1, w0 - .03, w1 + .03, z, z + .15, "portland")
    n = max(1, int((u1 - u0 - .2) / pitch))
    for k in range(n):
        u = u0 + .1 + (u1 - u0 - .2) * (k + .5) / n
        lbox(m, f, u - .07, u + .07, w0 + .08, w1 - .08, z + .15, z + h - .18, "portland")
    lbox(m, f, u0, u1, w0 - .05, w1 + .05, z + h - .18, z + h, "portland")


def niche(m, f, c, w0):
    """An end pavilion's upper storey: the arched niche window on its balcony, a cartouche block at the head."""
    lslab(m, f, arch(c, 1.3, 14.9, 19.9), w0 - .04, w0 + .1, "window-dark")
    lslab(m, f, archband(c, 1.3, 2.0, 19.9), w0 - .2, w0 + .05, "portland")
    lbox(m, f, c - .7, c + .7, w0 - .45, w0 + .04, 21.0, 22.9, "portland")
    for u in (c - 1.65, c + 1.65):                               # the niche's jambs
        lbox(m, f, u - .35, u + .35, w0 - .23, w0 + .03, 14.7, 20.1, "portland")
    lbox(m, f, c - 1.5, c + 1.5, w0 - .7, w0 + .05, 14.45, 14.7, "portland")
    balustrade(m, f, c - 1.4, c + 1.4, w0 - .65, w0 - .3, 14.7, .8)


def tripartite(m, f, c, w0):
    for a, hw in ((c, .85), (c - 1.55, .32), (c + 1.55, .32)):
        lbox(m, f, a - hw, a + hw, w0 - .09, w0 + .1, 7.3, 11.3, "window-dark")
    lbox(m, f, c - 2.1, c + 2.1, w0 - .16, w0 + .05, 7.1, 7.3, "portland")
    lbox(m, f, c - 2.1, c + 2.1, w0 - .2, w0 + .05, 11.3, 11.65, "portland")


def institution_of_civil_engineers(p):
    m = KitMesh()
    raw = [tuple(v) for v in p["outline"]]
    out = ccw(raw)
    assert out == raw and len(out) == 14, "the outline's edge numbering is assumed below"
    base = p["ground_min"] - .15
    feet = iter(base + .003 * k for k in range(1, 60))              # each piece its own foot: no coplanar bottoms
    F = frame(out[7], out[8])                                    # Great George Street, east to west
    L = F[6]
    W = {i: frame(out[i], out[(i + 1) % 14]) for i in (8, 9, 10, 11, 12)}
    pub = lambda d, party=.0: [d if i in PUBLIC else party for i in range(14)]

    # ---- the block, the end pavilions breaking forward, entablature, cornice -----------------------------------------------
    prism(m, out, base, ENT[0] + .2, "portland")
    for ds, cut in (([.45 if i in (7, 8, 9) else .02 for i in range(14)],
                     lambda q: (pt(F, L - PAV, 0)[0] - q[0], q[1] - 6.5)),
                    ([.45 if i in (11, 12) else .02 for i in range(14)], lambda q: (-19.0 - q[0], -11.5 - q[1])),
                    ([.45 if i == 7 else .02 for i in range(14)], lambda q: (q[0] - pt(F, PAV, 0)[0], q[1] - 12.0))):
        block = clip(clip(off(out, ds), lambda q: cut(q)[0]), lambda q: cut(q)[1])
        prism(m, tidy(block), next(feet), ENT[0] + .06, "portland")
    ent = [1.85 if i == 7 else 1.35 if i in PUBLIC else .03 for i in range(14)]
    prism(m, off(out, [d + .1 if i in PUBLIC else .05 for i, d in enumerate(ent)]), ENT[0] - .15, ENT[0] + .45, "portland")
    prism(m, off(out, ent), ENT[0], ENT[1], "portland")
    proj = [(ENT[1] - .02, .06, .06), (ENT[1] + .3, .22, .08), (TOP - .45, .75, .1), (TOP, .75, .1)]
    solid(m, [[(x, y, z) for x, y in off(out, [d + (a if i in PUBLIC else b) for i, d in enumerate(ent)])] for z, a, b in proj],
          "portland")

    # ---- the parapet: balustrades over the streets, plain upstands elsewhere ------------------------------------------------
    outer, inner = off(out, ent), off(out, [d - .45 for d in ent])
    strip(m, run(outer, 7, 12), run(inner, 7, 12), TOP, TOP + .2, "portland")
    strip(m, run(outer, 7, 12), run(inner, 7, 12), TOP + .82, TOP + 1.05, "portland")
    for i in PUBLIC:
        f = frame(outer[i], outer[(i + 1) % 14])
        if i == 7:
            dies = [uw(f, pt(F, u, 0))[0] for u in [.8, PAV - .3, L - PAV + .3, L - .8] + [PAV + (L - 2 * PAV) / 7 * k
                                                                                             for k in range(1, 7)]]
        else:
            n = max(1, round(f[6] / 5.5))
            dies = [min(max(f[6] * k / n, .8), f[6] - .8) for k in range(n + 1)]
        dies = sorted(dies)
        for u in dies:
            lbox(m, f, u - .3, u + .3, .02, .43, TOP + .18, TOP + .84, "portland")
        for a, b in zip(dies, dies[1:]):
            k = max(1, int((b - a - .6) / .34))
            for j in range(k):
                u = a + .3 + (b - a - .6) * (j + .5) / k
                lbox(m, f, u - .07, u + .07, .14, .31, TOP + .2, TOP + .82, "portland")

    # ---- basement areas along both streets: floor, outer wall and its balustrade -----------------------------------------------
    wall_o = off(out, pub(2.2))
    wall_i = off(out, pub(1.85))
    face = off(out, pub(0.0))
    c_door = L / 2
    strip(m, run(wall_i, 7, 12), run(face, 7, 12), next(feet), AREA, "portland-shade")
    for chain, pave in (((7, 7), PAVE_N), ((8, 12), PAVE_W)):           # the outer wall, stepping down at the corner
        strip(m, run(wall_o, *chain), run(wall_i, *chain), next(feet), pave, "portland-shade")
    rails = {d: off(out, pub(d)) for d in (2.18, 1.87, 2.12, 1.93, 2.2, 1.85)}
    for i0, i1, u0, u1, pave in ((7, 7, None, c_door - 2.0, PAVE_N), (7, 7, c_door + 2.0, None, PAVE_N),
                                 (8, 12, None, None, PAVE_W)):
        for (do, di), z0, z1, color in (((2.18, 1.87), pave, pave + .18, "portland"),
                                        ((2.12, 1.93), pave + .19, pave + .79, "portland-shade"),
                                        ((2.2, 1.85), pave + .8, pave + .98, "portland")):
            strip(m, run(rails[do], i0, i1, F, u0, u1), run(rails[di], i0, i1, F, u0, u1), z0, z1, color)
    for i in PUBLIC:
        pave = PAVE_N if i == 7 else PAVE_W
        f = frame(wall_o[i], wall_o[(i + 1) % 14])
        spans = [(0, f[6])]
        if i == 7:
            g = uw(f, pt(F, c_door, 0))[0]
            spans = [(0, g - 2.0), (g + 2.0, f[6])]
        for a, b in spans:
            n = max(1, round((b - a) / 3.2))
            for k in range(n + 1):
                u = min(max(a + (b - a) * k / n, a + .7), b - .7)
                lbox(m, f, u - .25, u + .25, -.02, .37, pave + .16, pave + .82, "portland")

    # ---- Great George Street: the seven-bay colonnade between the pavilions -------------------------------------------------
    P = (L - 2 * PAV) / 7
    cs = [PAV + P * (k + .5) for k in range(7)]
    cols = [PAV + P * k for k in range(8)]
    cols[0] += .9
    cols[-1] -= .9
    cuts = [(c - 1.75, c + 1.75, 7.1, 12.1) for k, c in enumerate(cs) if k != 3] + [(c_door - 2.75, c_door + 2.75, 0, 99)]
    bands(m, F, PAV, L - PAV, GF + .45, LEDGE[0] - .1, 0, .78, cuts)
    for k, c in enumerate(cs):
        if k != 3:
            arched_window(m, F, c, 1.15, 7.4, 10.2)
        tall_window(m, F, c, .95, 14.95, 21.0)
        lbox(m, F, c - .9, c + .9, -.1, .1, 21.85, 22.85, "portland-shade")                             # panel
    along(m, F, PAV + E, L - PAV - E, [(.1, LEDGE[0]), (-.25, LEDGE[0]), (-.25, LEDGE[0] + .2), (-1.82, LEDGE[0] + .45),
                                       (-1.82, LEDGE[1]), (.1, LEDGE[1])], "portland")
    for u in cols:
        lbox(m, F, u - .9, u + .9, -1.78, .05, LEDGE[1], PED, "portland")
        column(m, F, u, -.88, PED, ENT[0] + .05, .66)
    for k, (a, b) in enumerate(zip(cols, cols[1:])):
        if k != 3:                                               # the carved group stands in the middle bay
            balustrade(m, F, a + .9, b - .9, -1.5, -1.1, LEDGE[1])
    # the portal: Ionic columns, its entablature, the carved group (mass only) and the steps over the area
    lbox(m, F, c_door - 1.05, c_door + 1.05, -.03, .1, GF, 10.7, "window-dark")
    for u in (c_door - 1.8, c_door + 1.8):
        lathe(m, *pt(F, u, -.6), [(GF, .46), (GF + .3, .46), (GF + .32, .36), (10.75, .32), (10.8, .44), (11.1, .5)], "portland", 10)
        lbox(m, F, u - .45, u + .45, -.25, .05, GF + .01, 11.05, "portland")
    lbox(m, F, c_door - 2.5, c_door + 2.5, -1.15, .05, 11.05, 12.45, "portland")
    lbox(m, F, c_door - 2.75, c_door + 2.75, -1.4, .05, 12.45, 12.8, "portland")
    lbox(m, F, c_door - 1.7, c_door + 1.7, -1.45, -.08, LEDGE[1], 14.35, "portland")
    for u, levels in ((c_door - 1.0, [(14.35, .45), (15.05, .4), (15.65, .26), (15.9, .1)]),
                      (c_door + 1.0, [(14.35, .45), (15.05, .4), (15.65, .26), (15.9, .1)]),
                      (c_door, [(14.35, .6), (15.4, .55), (16.0, .34), (16.4, .12)])):
        lathe(m, *pt(F, u, -.75), levels, "portland-shade", 6)
    for k in range(7):                                           # the landing and six steps down to the pavement, a stack
        lbox(m, F, c_door - 1.95 - .005 * k, c_door + 1.95 + .005 * k, -.25 - .3 * k, .1 + .004 * k, next(feet),
             GF - (GF - PAVE_N - .02) * k / 6, "portland")

    # ---- the end pavilions: channelled full height, a tripartite window under the arched niche ---------------------------------
    for u0, u1 in ((E, PAV), (L - PAV, L + .45)):
        c = (u0 + min(u1, L)) / 2
        tripartite(m, F, c, -.45)
        niche(m, F, c, -.45)
        bands(m, F, u0, u1, GF + .45, ENT[0] - .2, -.45, .9, [(c - 2.15, c + 2.15, 7.0, 11.7), (c - 2.05, c + 2.05, 14.4, 23.0)])
    f = W[8]                                                     # the corner pavilion on Storey's Gate: columns in antis
    c = f[6] / 2
    tripartite(m, f, c, -.45)
    bands(m, f, -.45, f[6] + .45, GF + .45, ENT[0] - .2, -.45, .9, [(c - 2.15, c + 2.15, 7.0, 11.7), (c - 2.9, c + 2.9, 14.4, 23.5)])
    tall_window(m, f, c, .95, 14.95, 21.4, -.45)
    lbox(m, f, c - 1.5, c + 1.5, -1.0, 0, LEDGE[1] + .6, LEDGE[1] + .85, "portland")
    balustrade(m, f, c - 1.4, c + 1.4, -.95, -.6, LEDGE[1] + .85, .8)
    for u in (c - 2.25, c + 2.25):
        lbox(m, f, u - .6, u + .6, -1.05, -.43, LEDGE[1], PED, "portland")
        column(m, f, u, -.72, PED, ENT[0] + .05, .45)
    for i in (9, 11):                                            # the advanced bays' returns
        f = W[i]
        bands(m, f, -.45 if i == 9 else .05, f[6] + (.45 if i == 11 else 0), GF + .45, ENT[0] - .2, -.45, .9)
    f = W[12]                                                    # the south-west bay
    c = f[6] / 2
    tripartite(m, f, c, -.45)
    niche(m, f, c, -.45)
    bands(m, f, -.45, f[6], GF + .45, ENT[0] - .2, -.45, .9, [(c - 2.15, c + 2.15, 7.0, 11.7), (c - 2.05, c + 2.05, 14.4, 23.0)])

    # ---- Storey's Gate between the advanced bays: four bays, segmental pediments between pilasters --------------------------------
    f = W[10]
    n = 4
    cs = [1.4 + (f[6] - 2.3) * (k + .5) / n for k in range(n)]
    bands(m, f, .05, f[6] - .05, GF + .45, LEDGE[0] - .1, 0, .78, [(c - 1.6, c + 1.6, 7.1, 11.9) for c in cs])
    along(m, f, E, f[6] - E, [(.1, LEDGE[0]), (-.3, LEDGE[0]), (-.3, LEDGE[1]), (.1, LEDGE[1])], "portland")
    for c in cs:
        arched_window(m, f, c, 1.0, 7.4, 10.1)
        tall_window(m, f, c, .85, 14.6, 20.6, 0, "segment")
        lbox(m, f, c - .95, c + .95, -.18, .05, 14.2, 14.45, "portland")
    for k in range(n + 1):
        u = 1.4 + (f[6] - 2.3) * k / n
        lbox(m, f, u - .36, u + .36, -.32, .05, LEDGE[1], ENT[0] + .05, "portland")

    # ---- roofs: Great George Street range's slates, the west and south-west roof storeys, the two attics ------------------------
    along(m, F, PAV + .6, L - PAV - .6, [(1.15, TOP - .08), (11.5, TOP - .08), (6.3, 27.85)], "slate")
    west = tidy(clip(out, lambda q: -17.0 - q[0]))
    rear = tidy(clip(clip(out, lambda q: -9.5 - q[0]), lambda q: 7.5 - q[1]))
    for poly, inset, z1, windows in ((west, 1.4, 31.2, True), (rear, 1.9, 30.6, False)):
        body = off(poly, -inset)
        prism(m, body, next(feet), z1, "portland")
        prism(m, off(body, .25), z1, z1 + .35, "portland")
        prism(m, off(body, -.4), z1 + .3, z1 + .75, "lead-dark")
        if windows:
            for i, a in enumerate(body):
                f = frame(a, body[(i + 1) % len(body)])
                if f[6] < 3 or inside(pt(f, f[6] / 2, -inset - .3), out):   # a face towards Storey's Gate, not into the block
                    continue
                k = max(1, int(f[6] / 3.2))
                for j in range(k):
                    u = f[6] * (j + .5) / k
                    lbox(m, f, u - .45, u + .45, -.04, .1, 27.6, 29.9, "window-dark")
    corner = [pt(F, L - PAV + .8, .9), pt(F, L - .9, .9), pt(F, L - .9, 10.2), pt(F, L - PAV + .8, 10.2)]
    prism(m, corner, next(feet), 32.4, "portland")
    for i in range(2):                                           # its faces' raised panels, north and west
        f = frame(corner[i], corner[i + 1])
        lbox(m, f, 1.2, f[6] - 1.2, -.1, .05, 28.0, 31.6, "portland-shade")
    prism(m, off(corner, .4), 32.4, 32.85, "portland")
    prism(m, off(corner, .12), 32.85, 33.3, "portland")
    prism(m, off(corner, -.35), 33.25, 33.55, "lead-dark")
    for y0, y1 in ((9.5, 99), (-10.0, .5)):                     # the east end's two wings either side of the light well
        east = tidy(off(tidy(clip(clip(clip(out, lambda q: q[0] - 21.0), lambda q: q[1] - y0), lambda q: y1 - q[1])), -.9))
        prism(m, east, next(feet), 34.3, "portland")
        prism(m, off(east, .3), 34.3, 34.7, "portland")
        prism(m, off(east, -.2), 34.65, 34.95, "lead-dark")
    housing = [(22.7, 10.2), (25.6, 10.2), (25.6, 14.0), (22.7, 14.0)]
    prism(m, housing, 34.9, 37.9, "portland-shade")
    prism(m, off(housing, .2), 37.9, 38.25, "lead-dark")
    return m


MODELS = {"institution-of-civil-engineers": institution_of_civil_engineers}
