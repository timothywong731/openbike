"""St Martin within Ludgate, Ludgate Hill (Historic England 1359194, grade I): Wren, 1677-86.
The Portland stone south front on Ludgate Hill (+v here): three bays, three doorways under three giant round-headed windows
with hoods on consoles, the main cornice and a panelled attic with pineapple finials; the centre bay rising as the tower, tied
to the attic by two great scroll volutes; the tower's blind pedimented panels, louvred round-headed belfry openings and its
modillion cornice; a square attic stage with diagonal corner scrolls; then the lead: an octagonal bell-shaped cupola with
oval lucarnes, the black balcony and railing, the open octagonal lantern, a ring of scroll consoles and the slender lead
needle spire with its ball and vane. The body behind is plain red brick (the list entry's rear elevation), under a low lead
roof; the sides stand against the neighbours.
Proportions: the list entry ("Portland stone south front ... centre bay rises as tower flanked by large consoles above the
parapet ... octagonal upper stage and shaped spire with gallery"), lookingatbuildings.org.uk (giant windows, curly scrolls,
plain brick back), the EA LiDAR DSM (front attic 26-27 m, roof 26-28.6 m, tower attic 40-41 m, the lantern's 50.3 m) and
look-only Commons photographs (content/landmarks/SOURCES.md). The steeple's stages above the tower attic are scaled from a
long-lens Commons view (attic top to vane, 15 m across 1600 px) between the DSM's attic and the cited 158 ft top.
Built in a local frame squared to the OSM outline's front (u across, v out of the front), then turned into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, box, lathe, obox, prism, slab_y, solid
from urban import KitMesh

FINISH = {"stm-brick": "a65a40", "stm-black": "2d2c31", "stm-spire": "57555c", "stm-verd": "62806f", "stm-shadow": "4a443e",
          "stm-lead": "7e7c83", "stm-groove": "aa9e88"}
INSCRIPTIONS = {}
TOPS = {"st-martin-within-ludgate": (61.36, "the spire's vane: 158 ft (48.16 m) over the Ludgate Hill pavement, 13.2 m OD on the "
                                            "EA DTM (Wikipedia, St Martin, Ludgate; the same 158 ft in the church's published "
                                            "histories); the 1 m LiDAR DSM's 50.34 m max is the lantern and its consoles, the "
                                            "needle spire above them is too slender for the DSM")}

STONE, SHADE, DARK, GLASS = "portland", "portland-shade", "stm-shadow", "window-dark"
LEAD, BLACK, SPIRE = "stm-lead", "stm-black", "stm-spire"
TIP = 13.2 + 158 * .3048           # 61.36 m OD
TC = (0.0, -2.5)                   # the tower's centre (local u, v); its square is 5.7 m, its front face at v = 0.35
H = 2.85                           # the tower's half width


def ground(u):
    """The pavement along the front (EA DTM): 13.7 m OD at the east end (-u) falling to 12.55 m at the west (+u)."""
    return 13.12 - .07 * u


def arched(a, b, z0, zs, n=6):
    """A round-headed opening's outline in (across, z): from z0 up to the springing zs and a semicircle over it."""
    r, c = (b - a) / 2, (a + b) / 2
    return [(a, z0), (b, z0)] + [(c + r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def scroll(m, base, d, half, s0, S, z0, z1, eye, color, lip=.3, n=6):
    """A scroll console in the vertical plane through base along d: concave sweep from its eye at (S, z0) up to (lip, z1), half
    thick across; its spiral eye a boss either side."""
    pts = [(s0, z0), (S, z0)] + [(S - (S - lip) * math.sin(math.pi / 2 * i / n), z1 - (z1 - z0 - 2 * eye) * math.cos(math.pi / 2 * i / n))
                                 for i in range(n + 1)] + [(s0, z1)]
    px, py = -d[1], d[0]
    solid(m, [[(base[0] + d[0] * s + px * t, base[1] + d[1] * s + py * t, z) for s, z in pts] for t in (-half, half)], color)
    ex, ey, ez = base[0] + d[0] * (S - eye), base[1] + d[1] * (S - eye), z0 + eye
    m.beam((ex - px * (half + .04), ey - py * (half + .04), ez), (ex + px * (half + .04), ey + py * (half + .04), ez), eye * 1.04,
           color, 10)
    rings = ((.09, .72, "stm-groove"), (.14, .42, color)) if eye > .5 else ((.09, .5, SHADE),)   # the spiral: a groove, its boss
    for proud, r, c in rings:
        m.beam((ex - px * (half + proud), ey - py * (half + proud), ez), (ex + px * (half + proud), ey + py * (half + proud), ez),
               eye * r, c, 8)


def tower_face(T):
    """One face of the tower, its plane at v = H about the tower's centre (a across, n out of the face)."""
    def fbox(a0, a1, n0, n1, z0, z1, color):
        box(T, a0, a1, H + n0, H + n1, z0, z1, color)

    # the blind panel's frame, its pediment and the swag under it
    for a0, a1, z0, z1, n1 in ((-1.1, -.86, 25.0, 29.4, .1), (.86, 1.1, 25.0, 29.4, .1), (-.88, .88, 24.98, 25.22, .12),
                               (-.88, .88, 29.18, 29.42, .12)):
        fbox(a0, a1, -.02 if n1 == .1 else -.03, n1, z0, z1, SHADE)
    slab_y(T, [(-1.35, 29.36), (1.35, 29.36), (0, 30.25)], H - .05, H + .2, SHADE)
    fbox(-.75, .75, -.02, .13, 24.45, 24.82, SHADE)
    # the louvred belfry opening
    slab_y(T, arched(-.98, .98, 30.82, 34.3), H - .02, H + .09, SHADE)
    slab_y(T, arched(-.8, .8, 31.0, 34.3), H - .04, H + .12, DARK)
    for i in range(6):
        z = 31.3 + i * .55
        fbox(-.76, .76, .1, .155, z, z + .09, "lead-dark")
    fbox(-.05, .05, .09, .17, 31.03, 34.9, SHADE)
    fbox(-.17, .17, .06, .2, 34.88, 35.32, STONE)                   # the keystone
    # the cornice's modillions
    for i in range(13):
        a = -3.0 + i * .5
        fbox(a - .08, a + .08, .3, .62, 36.52, 36.88, STONE)


def ludgate(p):
    out = [tuple(q) for q in p["outline"]]
    A, B = out[2], out[1]                                          # the front's ends
    L = math.dist(A, B)
    U = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
    V = (-U[1], U[0])
    O = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    local = lambda q: ((q[0] - O[0]) * U[0] + (q[1] - O[1]) * U[1], (q[0] - O[0]) * V[0] + (q[1] - O[1]) * V[1])
    W = L / 2
    base = p["ground_min"] - .17
    m = KitMesh()

    # ---- the brick body on the outline, its low lead roof, the corner pier --------------------------------------------------
    body = [local(q) for q in out[1:]]                             # out[0] is a pier 1 m proud of the front's west end
    prism(m, body, base, 26.6, "stm-brick")
    rect = lambda u0, u1, v0, v1, z: [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
    solid(m, [rect(-7.9, 7.9, -22.2, -.5, 26.5), rect(-.4, .4, -17.8, -4.9, 28.55)], "lead")
    pu, pv = local(out[0])
    prism(m, [(W - .4, .05), (pu + .03, pv + .03), (W - .4, pv + .03)], base, 13.35, SHADE)
    back = lambda mid, nrm: nrm[1] < -.9
    along_edges(m, body, 3.6, .95, .2, .03, 15.8, 22.7, SHADE, min_edge=5, keep=back)
    along_edges(m, body, 3.6, .75, .2, .06, 16.0, 22.4, GLASS, min_edge=5, keep=back)

    # ---- the stone front -----------------------------------------------------------------------------------------------------
    box(m, -W - .035, W + .035, -.3, .15, 12.3, 26.5, STONE)
    box(m, -3.0, 3.0, -.28, .45, 12.32, 23.4, STONE)                 # the centre bay, the tower's foot
    box(m, -W - .07, W + .07, -.1, .27, 17.4, 17.7, SHADE)          # the string course
    box(m, -3.08, 3.08, -.08, .57, 17.38, 17.72, SHADE)
    for c in (-5.7, 0.0, 5.7):
        f = .45 if c == 0 else .15                                 # the wall's face
        g = ground(c) - .2
        # the doorway: dark leaves in a stone doorcase under a cornice hood
        box(m, c - .8, c + .8, f - .12, f + .03, g, ground(c) + 3.35, DARK)
        for a0, a1 in ((c - 1.1, c - .8), (c + .8, c + 1.1)):
            box(m, a0, a1, f - .1, f + .14, g, ground(c) + 3.62, SHADE)
        box(m, c - 1.12, c + 1.12, f - .11, f + .16, ground(c) + 3.3, ground(c) + 3.64, SHADE)
        box(m, c - 1.32, c + 1.32, f - .13, f + .3, ground(c) + 3.6, ground(c) + 3.88, STONE)
        # the giant round-headed window, its architrave, hood and consoles
        slab_y(m, arched(c - 1.18, c + 1.18, 17.92, 21.3), f - .05, f + .06, SHADE)
        slab_y(m, arched(c - 1.0, c + 1.0, 18.1, 21.3), f - .07, f + .09, GLASS)
        box(m, c - 1.55, c + 1.55, f - .1, f + .36, 22.6, 22.88, STONE)
        for s in (-1, 1):
            box(m, c + s * 1.42 - .12, c + s * 1.42 + .12, f - .14, f + .26, 22.1, 22.62, SHADE)
    box(m, -W - .12, W + .12, -.1, .5, 23.25, 23.6, SHADE)          # the main cornice
    box(m, -W - .22, W + .22, -.12, .78, 23.55, 24.15, STONE)
    for s in (-1, 1):                                              # the attic's panels, coping and pineapples
        lo, hi = sorted((s * 3.6, s * 7.8))
        box(m, lo, hi, .1, .19, 24.6, 26.0, SHADE)
        lathe(m, s * (W - .25), -.05, [(26.75, .26), (27.0, .26)], SHADE, 4)
        lathe(m, s * (W - .25), -.05, [(26.98, .12), (27.15, .2), (27.45, .27), (27.75, .21), (28.0, .04)], STONE, 8)
    box(m, -W - .1, W + .1, -.45, .3, 26.45, 26.8, SHADE)

    # ---- the tower ------------------------------------------------------------------------------------------------------------
    tx, ty = TC
    box(m, tx - H, tx + H, ty - H, ty + H, 23.5, 36.2, STONE)
    T = KitMesh()
    tower_face(T)
    for k in range(4):                                             # front, west, back, east
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        m.add([(tx + x * c - y * s, ty + x * s + y * c, z) for x, y, z in T.verts], T.faces, [f for f, _ in T.finishes])
    for z0, z1, e, color in ((36.1, 36.45, .15, SHADE), (36.4, 36.9, .35, STONE), (36.85, 37.45, .7, SHADE)):
        box(m, tx - H - e, tx + H + e, ty - H - e, ty + H + e, z0, z1, color)
    for s in (-1, 1):                                              # the great volutes from the attic to the tower
        scroll(m, (s * H, .03), (s, 0), .3, -.1, 3.4, 26.7, 31.6, .7, STONE)
    A2 = 2.3                                                       # the square attic stage, its corner scrolls and cornice
    box(m, tx - A2, tx + A2, ty - A2, ty + A2, 37.35, 40.9, STONE)
    box(m, tx - 2.42, tx + 2.42, ty - 2.42, ty + 2.42, 40.55, 40.86, SHADE)
    box(m, tx - 2.55, tx + 2.55, ty - 2.55, ty + 2.55, 40.82, 41.3, STONE)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d = (math.cos(a), math.sin(a))
        scroll(m, (tx + A2 * math.sqrt(2) * d[0], ty + A2 * math.sqrt(2) * d[1]), d, .14, -.2, .78, 37.43, 39.7, .22, STONE, lip=.12)

    # ---- the lead steeple ---------------------------------------------------------------------------------------------------
    cup = [(41.25, 2.36), (41.43, 2.29), (41.93, 2.06), (42.68, 1.77), (43.43, 1.54), (44.18, 1.4), (44.81, 1.3), (45.05, 1.28)]
    lathe(m, tx, ty, cup, LEAD, 8)
    for k in range(4):                                             # the oval lucarnes on the cardinal faces
        a = k * math.pi / 2
        d = (math.cos(a), math.sin(a))
        ap = 1.62 * math.cos(math.pi / 8)
        m.beam((tx + d[0] * (ap - .35), ty + d[1] * (ap - .35), 43.2), (tx + d[0] * (ap + .2), ty + d[1] * (ap + .2), 43.2), .3, LEAD, 8)
        m.beam((tx + d[0] * (ap + .1), ty + d[1] * (ap + .1), 43.2), (tx + d[0] * (ap + .24), ty + d[1] * (ap + .24), 43.2), .17,
               BLACK, 8)
    lathe(m, tx, ty, [(45.0, 1.33), (45.35, 1.33), (45.56, 1.6), (45.8, 1.6)], BLACK, 8)     # the drum and balcony
    R, sides = 1.52, 8
    ph = math.pi / sides
    corner = [(tx + R * math.cos(ph + i * math.tau / sides), ty + R * math.sin(ph + i * math.tau / sides)) for i in range(sides)]
    for i, a in enumerate(corner):
        b = corner[(i + 1) % sides]
        for z in (45.98, 46.82):
            m.beam((*a, z), (*b, z), .035, BLACK, 4)
        for t in (0, 1 / 3, 2 / 3):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            m.beam((*q, 45.75), (*q, 46.86), .028, BLACK, 4)
    lathe(m, tx, ty, [(45.75, 1.05), (47.35, 1.05)], BLACK, 8)                                # the lantern
    lathe(m, tx, ty, [(47.3, .8), (48.75, .8)], DARK, 8)
    for i in range(8):
        a = ph + i * math.tau / 8
        obox(m, tx + .93 * math.cos(a), ty + .93 * math.sin(a), .11, .11, 47.3, 48.7, a, BLACK)
    lathe(m, tx, ty, [(48.62, 1.0), (49.05, 1.0)], BLACK, 8)
    lathe(m, tx, ty, [(49.0, 1.08), (49.18, 1.16), (49.42, 1.16)], LEAD, 8)
    lathe(m, tx, ty, [(49.38, .92), (50.6, .56)], LEAD, 8)                                   # the consoles' drum
    for i in range(8):
        a = ph + i * math.tau / 8
        d = (math.cos(a), math.sin(a))
        scroll(m, (tx + .55 * d[0], ty + .55 * d[1]), d, .07, -.1, .52, 49.4, 50.45, .12, LEAD, lip=.06, n=4)
    lathe(m, tx, ty, [(50.5, .58), (TIP - 1.8, .05)], SPIRE, 8)                              # the needle spire
    lathe(m, tx, ty, [(TIP - 1.86, .05), (TIP - 1.76, .12), (TIP - 1.64, .17), (TIP - 1.5, .17), (TIP - 1.38, .12),
                      (TIP - 1.3, .04)], "stm-verd", 8)
    m.beam((tx, ty, TIP - 1.34), (tx, ty, TIP), .025, BLACK, 4, tip=.006)
    obox(m, tx + .2, ty, .2, .012, TIP - .82, TIP - .52, 0, BLACK)                          # the vane

    m.verts = [(O[0] + u * U[0] + v * V[0], O[1] + u * U[1] + v * V[1], z) for u, v, z in m.verts]
    return m


MODELS = {"st-martin-within-ludgate": ludgate}
