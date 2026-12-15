"""St Mary Abbots, Kensington Church Street at Kensington High Street (Grade II*, Historic England list entry 1239529, "Parish Church of
St Mary Abbot and railings to churchyard"; OSM osm-110348060).

The list entry: rebuilt 1869-72 by Sir George Gilbert Scott, Geometrical (Early English) Gothic in rubblestone (Kentish rag) with ashlar
(Bath stone) dressings; an aisled nave, a lower chancel, an eastern tower topped by a broach spire with double corner pinnacles and
lucarnes; the vaulted entrance cloister of 1889-93 (Micklethwaite and Somers Clarke) from Kensington High Street. The spire, 278 ft
(85 m), is the tallest in London (Wikipedia, "St Mary Abbots").

What is built, from the OSM outline (its long north wall, vertices 16-17, gives the church's axis u, west; v points south, toward the
High Street): the six-bay nave (clerestory roundels, a steep slate roof, the west front's two tall two-light windows, rose and gabled
portal, octagonal turrets at its corners); lean-to aisles with two-light windows between buttresses; the twin north gables by the
chancel (the north transept, the Newton window's side) and the vestry lean-to; the lower chancel with its tall east-bay window, its
east window and corner turrets; the south porch; the tower north of the chancel's east end (OSM's step at vertices 14-16) with its
angle buttresses, belfry pairs, arcaded parapet, eight corner pinnacles and the octagonal broach spire with three tiers of lucarnes and
two bands; the cloister walk from the porch on the High Street (OSM's arm, vertices 4-9) to the south porch, its arcades, pierced
parapet and slate roofs.

Heights, metres OD, from the EA 1 m LiDAR (albert_hall_survey.json and the DSM across the plan): ground 14.7 (the cloister's High
Street end) to 16.5 (the tower); the tower's broach starts at about 53 (its sides read 54-59 at the edge cells), and the DSM over the
spire falls about 10 m per metre out from its axis to 90 m at the cell nearest the tip, a spire about 4 m in apothem at its foot;
the chancel's ridge 36 and eaves about 29.5; the nave's gables 38-39 (the DSM has a void over the nave's slates, so its eaves come from
the photographs: the clerestory over the aisle roofs); the aisle lean-tos 26 at the clerestory falling to 23 at the outer walls; the
north gables about 27; the south porch about 27; the cloister about 21 behind its parapet, its High Street porch gable about 25.
TOP is the cited 278 ft over the tower's ground (DTM 16.3-16.5), the 1 m DSM missing the slender tip.
Look-only photographs (Wikimedia Commons; not traced or measured): "St Mary Abbots Church Kensington.jpg",
"St-Mary-Abbots-Kensington-20060330-003.jpg", "St Mary Abbots 01.JPG", "St Mary Abbots 02.JPG", "St Mary Abbots 03.JPG",
"St Mary Abbots 05.JPG", "St Mary Abbots 09.JPG", "St Mary Abbots 23.JPG", "St Mary Abbots, Kensington 2026-08-16.jpg" and Geograph
2997464 ("Spire, St Mary Abbots Church"). Window counts, bay rhythm, lucarne tiers, pinnacles and the cloister's arcades are estimated
from them. Left off: tracery beyond mullions and roundels, the statue in the porch's niche, the churchyard railings, the war memorial.
"""
import math

NAME = "st-mary-abbots"
INSCRIPTIONS = []   # none: the list entry cites no inscription, and the noticeboards are not carved
TOP = (101.1, "the spire's cross: 278 ft (84.7 m, Wikipedia 'St Mary Abbots', the tallest spire in London) over the tower's ground, "
              "16.3-16.5 m OD on the EA DTM; the 1 m DSM's 89.97 m is the last cell on the spire's slope, the slender tip is lost")
PALETTE = {"sma-rag": "978f7e", "sma-bath": "d8c7a0", "sma-bath-shade": "c4b08b", "sma-spire": "c2bba6", "sma-slate": "5f595d",
           "sma-glass": "353c48", "sma-dark": "302c2a"}

RAG, BATH, ASHLAR, SPIRE, SLATE, GLASS, DARK = ("sma-rag", "sma-bath", "sma-bath-shade", "sma-spire", "sma-slate", "sma-glass",
                                                "sma-dark")
# the EA DTM at the OSM outline's vertices, for the cloister's sills on the falling ground
DTM = [16.09, 15.84, 16.09, 15.67, 15.75, 14.74, 15.09, 15.68, 15.3, 16.08, 16.02, 15.99, 16.21, 16.14, 16.41, 16.23, 16.5, 16.28,
       16.24, 16.21, 16.21]
# plan (u west along the axis, v south), from the outline: nave and aisles
NV0, NV1 = -8.3, 2.9                  # the nave's north and south walls
NU0, NU1 = -4.5, 27.6                 # its east gable and west front
NAVE_EAVE, NAVE_RIDGE = 31.5, 39.3
CH_V0, CH_V1, CH_U0 = -7.75, 2.95, -21.4   # the chancel, its east wall at u -21.4
CH_EAVE, CH_RIDGE = 29.6, 36.0
AISLE_IN, AISLE_OUT = 26.6, 23.0
TU, TV, TH = -19.5, -13.9, 4.6        # the tower's centre and half width (the DSM's square of high cells)
TTOP, SPIRE_TIP = 53.0, 99.6
APO0 = 3.9                            # the spire's apothem at its foot


def _solid(m, rings, color, sheen=False):
    from city_landmarks import solid
    solid(m, rings, color, sheen)


def face_slab(m, o, d, n, section, n0, n1, color, sheen=False):
    """A section (s along the wall, z) on a wall through o, d along it, n out of it, from n0 to n1 off the wall's face."""
    _solid(m, [[(o[0] + d[0] * s + n[0] * k, o[1] + d[1] * s + n[1] * k, z) for s, z in section] for k in (n0, n1)], color, sheen)


def arch_pts(a, b, z0, z1, rise=.8, n=3):
    from city_landmarks import pointed
    zs = z1 - rise * (b - a)
    return [(a, z0), (b, z0), (b, zs)] + list(reversed(pointed(a, b, zs, z1, n))) + [(a, zs)]


def window(m, o, d, n, c, w, z0, z1, lights=2, pane=GLASS, trim=BATH):
    """A pointed window: the stone surround proud of the wall, the pane 3 cm proud of that, mullions over the pane."""
    face_slab(m, o, d, n, arch_pts(c - w / 2 - .16, c + w / 2 + .16, z0 - .16, z1 + .16), -.04, .03, trim)
    face_slab(m, o, d, n, arch_pts(c - w / 2, c + w / 2, z0, z1), -.05, .06, pane, pane == GLASS)
    top = z1 - .8 * w * .55
    for i in range(1, lights):
        s = c - w / 2 + w * i / lights
        face_slab(m, o, d, n, [(s - .07, z0 + .03), (s + .07, z0 + .03), (s + .07, top), (s - .07, top)], -.02, .1, trim)


def roundel(m, o, d, n, c, zc, r, sides=12):
    ring = lambda rr: [(c + rr * math.cos(math.tau * k / sides), zc + rr * math.sin(math.tau * k / sides)) for k in range(sides)]
    face_slab(m, o, d, n, ring(r + .17), -.04, .03, BATH)
    face_slab(m, o, d, n, ring(r), -.05, .06, GLASS, True)
    face_slab(m, o, d, n, [(c - r * .88, zc - .06), (c + r * .88, zc - .06), (c + r * .88, zc + .06), (c - r * .88, zc + .06)], -.02, .1,
              BATH)
    face_slab(m, o, d, n, [(c - .06, zc - r * .88), (c + .06, zc - r * .88), (c + .06, zc + r * .88), (c - .06, zc + r * .88)], -.03, .09,
              BATH)


def run(m, axis, a0, a1, section, color, sheen=False):
    """A section in (b, z) run along u (axis 'u', b = v) or along v (axis 'v', b = u)."""
    at = (lambda a, b, z: (a, b, z)) if axis == "u" else (lambda a, b, z: (b, a, z))
    _solid(m, [[at(a, b, z) for b, z in section] for a in (a0, a1)], color, sheen)


def chevron(b0, b1, eave, ridge, oh, low, t):
    mid, k = (b0 + b1) / 2, (ridge - eave) / ((b1 - b0) / 2)
    z = eave - low - oh * k
    return [(b0 - oh, z), (mid, ridge - low), (b1 + oh, z), (b1 + oh, z + t), (mid, ridge - low + t), (b0 - oh, z + t)]


def gable(m, axis, a0, a1, b0, b1, zb, eave, ridge, wallc, roof=(0, 0), oh=.3, coping=()):
    """Walls with gables over a rectangle, the ridge along the axis; a slate roof from roof[0] to roof[1] along it, its underside
    5 cm into the walls' slopes; a stone coping over each gable at a in coping."""
    mid = (b0 + b1) / 2
    run(m, axis, a0, a1, [(b0, zb), (b1, zb), (b1, eave), (mid, ridge), (b0, eave)], wallc)
    if roof != (0, 0):
        run(m, axis, roof[0], roof[1], chevron(b0, b1, eave, ridge, oh, .05, .25), SLATE)
    for a in coping:
        run(m, axis, a - .26, a + .26, chevron(b0, b1, eave, ridge, .12, .02, .48), BATH)


def leanto(m, axis, a0, a1, b_in, b_out, zb, z_in, z_out, wallc, oh=.3, roof=None):
    """A lean-to against a higher wall at b_in (both start 10 cm inside it): its wall to z_out at b_out, the slate roof over it."""
    s = 1 if b_out > b_in else -1
    b_in -= s * .1
    k = (z_in - z_out) / abs(b_out - b_in)
    run(m, axis, a0, a1, [(b_in, zb), (b_out, zb), (b_out, z_out), (b_in, z_in)], wallc)
    z = z_out - .05 - oh * k
    r0, r1 = roof or (a0 - .2, a1 + .2)
    bi = b_in - s * .05                                       # the roof's head on its own plane, inside the higher wall
    run(m, axis, r0, r1, [(bi, z_in - .05), (b_out + s * oh, z), (b_out + s * oh, z + .25), (bi, z_in + .2)], SLATE)


def tetra(m, pts, color):
    """A tetrahedron, each face turned away from the fourth point."""
    faces = []
    for i in range(4):
        f = [j for j in range(4) if j != i]
        a, b, c = (pts[j] for j in f)
        nrm = [(b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
               (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])]
        if sum(nrm[k] * (pts[i][k] - a[k]) for k in range(3)) > 0:
            f = [f[0], f[2], f[1]]
        faces.append(tuple(f))
    m.add(list(pts), faces, color)


def cross(m, x, y, z, h, axis_dir):
    from city_landmarks import rod
    rod(m, (x, y, z - .2), (x, y, z + h), .07, BATH)
    a = h * .3
    rod(m, (x - axis_dir[0] * a, y - axis_dir[1] * a, z + h * .62), (x + axis_dir[0] * a, y + axis_dir[1] * a, z + h * .62), .06, BATH)


def turret(m, x, y, zb, z1, r, z_tip, shaft=BATH, tip=SPIRE):
    """An octagonal corner turret: its shaft, a capping ring and an octagonal spirelet."""
    from city_landmarks import lathe
    lathe(m, x, y, [(zb, r), (z1, r)], shaft)
    lathe(m, x, y, [(z1 - .15, r + .12), (z1 + .2, r + .12)], BATH)
    lathe(m, x, y, [(z1 + .15, r * .88), (z_tip, .03)], tip)


def build(p):
    from city_landmarks import box, inside, lathe, prism, rod
    from urban import KitMesh

    m = KitMesh()
    o = [tuple(q) for q in p["outline"]]
    L = math.dist(o[16], o[17])
    U = ((o[17][0] - o[16][0]) / L, (o[17][1] - o[16][1]) / L)   # west, along the north wall
    V = (-U[1], U[0])                                            # south, toward the High Street
    q = [(x * U[0] + y * U[1], x * V[0] + y * V[1]) for x, y in o]
    base = p["ground_min"] - .2
    bottoms = iter(16.40 + .004 * i for i in range(80))          # distinct wall feet inside the plinth: no coplanar bottoms
    zb = lambda: next(bottoms)
    EAST, WEST, NORTH, SOUTH = (-1, 0), (1, 0), (0, -1), (0, 1)
    ALONG_V, ALONG_U = (0, 1), (1, 0)

    # ---- plinths: the church body, the south porch and the cloister on the exact outline, on the falling ground ------------------
    body = [q[i] for i in (0, 1, 2, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20)]
    prism(m, body, base, 16.7, ASHLAR)
    shift = lambda pt, dv: (pt[0], pt[1] + dv)
    porch = [shift(q[2], -.3), q[3], q[4], q[9], shift(q[10], -.3)]
    prism(m, porch, base - .02, 20.8, RAG)
    e94 = (q[4][0] - q[9][0], q[4][1] - q[9][1])
    k94 = math.hypot(*e94)
    into = (e94[1] / k94 * .3, -e94[0] / k94 * .3)                # 30 cm across edge 9-4 into the porch
    cl9, cl4 = (q[9][0] + into[0], q[9][1] + into[1]), (q[4][0] + into[0], q[4][1] + into[1])
    cloister = [cl4, q[5], q[6], q[7], q[8], cl9]
    prism(m, cloister, base - .04, 20.55, ASHLAR)

    # ---- the nave: gabled walls, the roof, clerestory roundels between pilasters, the eaves course -------------------------------
    gable(m, "u", NU0, NU1, NV0, NV1, zb(), NAVE_EAVE, NAVE_RIDGE, RAG, roof=(NU0 + .2, NU1 - .25), coping=(NU0, NU1))
    bay = (NU1 - NU0) / 6
    for wall_v, n in ((NV0, NORTH), (NV1, SOUTH)):
        box(m, NU0 + .3, NU1 - .3, *sorted((wall_v - n[1] * .05, wall_v + n[1] * .22)), 30.95, 31.3, BATH)
        for i in range(7):
            u = NU0 + bay * i
            if 0 < i < 6:
                box(m, u - .25, u + .25, *sorted((wall_v - n[1] * .05, wall_v + n[1] * .25)), AISLE_IN - .4, 31.0, BATH)
            if i < 6:
                roundel(m, (u + bay / 2, wall_v), ALONG_U, n, 0, 29.0, .95)
    for u, s in ((NU1, 1), (NU0, -1)):
        cross(m, u + s * .05, (NV0 + NV1) / 2, NAVE_RIDGE + .45, 1.6, ALONG_V)

    # the west front: two tall two-light windows, the rose in the gable, the gabled portal, the corner turrets
    wf = (NU1, (NV0 + NV1) / 2)
    for c in (-1.65, 1.65):
        window(m, wf, ALONG_V, WEST, c, 2.6, 20.9, 31.0)
    roundel(m, wf, ALONG_V, WEST, 0, 34.4, 1.45, 16)
    pw, pz = 2.1, 21.9
    box(m, NU1 - .3, NU1 + .55, wf[1] - pw, wf[1] + pw, 15.5, pz, BATH)
    run(m, "u", NU1 - .25, NU1 + .62, [(wf[1] - pw - .1, pz - .1), (wf[1] + pw + .1, pz - .1), (wf[1], pz + 2.6)], BATH)
    face_slab(m, (NU1 + .55, wf[1]), ALONG_V, WEST, arch_pts(-1.35, 1.35, 16.72, 21.3, .7), -.1, .04, DARK)
    cross(m, NU1 + .3, wf[1], pz + 2.4, 1.0, ALONG_V)
    for v, z0 in ((NV0, 15.55), (NV1, 15.58)):
        turret(m, NU1 - .1, v, z0, 35.2, .55, 38.8, RAG, BATH)   # rag shafts, Bath only for the cap and spirelet
        turret(m, NU0 + .1, v, zb(), 34.0, .7, 37.2)

    # ---- aisles: lean-tos, buttresses and windows; the south one runs on past the chancel as its south chapel -------------------
    S_OUT, N_OUT = 8.5, -13.4
    leanto(m, "u", q[11][0] + .04, NU1 - .05, NV1, S_OUT, zb(), AISLE_IN, AISLE_OUT, RAG)
    leanto(m, "u", 6.2, NU1 - .05, NV0, N_OUT, zb(), AISLE_IN, AISLE_OUT, RAG)
    s_bays = [q[11][0] + (NU0 - q[11][0]) * (i + .5) / 2 for i in range(2)] + [NU0 + bay * (i + .5) for i in range(6)]
    for u in s_bays:
        if not 1.2 < u < 11.4:                              # the south porch covers these
            window(m, (u, S_OUT), ALONG_U, SOUTH, 0, 1.9, 18.0, 21.9)
    n_bays = [6.28 + (NU1 - 6.28) * (i + .5) / 4 for i in range(4)]
    for u in n_bays[1:]:
        window(m, (u, N_OUT), ALONG_U, NORTH, 0, 1.9, 18.0, 21.9)
    for u in [q[11][0] + .4, NU0, *[NU0 + bay * i for i in range(1, 6)]]:
        if not 1.2 < u < 11.4:
            box(m, u - .35, u + .35, S_OUT - .05, S_OUT + .75, 15.7, 20.6, BATH)
            box(m, u - .3, u + .3, S_OUT - .05, S_OUT + .45, 20.5, 21.7, BATH)
    for u in [6.28 + (NU1 - 6.28) * i / 4 for i in range(1, 4)]:
        box(m, u - .35, u + .35, N_OUT - .75, N_OUT + .05, 15.72, 20.6, BATH)
        box(m, u - .3, u + .3, N_OUT - .45, N_OUT + .05, 20.5, 21.7, BATH)
    for v0, v1, c in ((NV1, S_OUT, (NV1 + S_OUT) / 2), (N_OUT, NV0, (N_OUT + NV0) / 2)):   # the aisles' west windows
        window(m, (NU1 - .05, c), ALONG_V, WEST, 0, 1.6, 18.2, 22.0)

    # the vestry block west of the north gables (OSM's step at vertices 17-20), flat behind a parapet
    box(m, 6.2, 10.12, -15.72, N_OUT + .1, zb(), 21.6, RAG)
    box(m, 6.15, 10.2, -15.8, N_OUT + .05, 21.5, 21.95, BATH)

    # ---- the north gables (the transept, two ridges) and the vestry lean-to north of the chancel --------------------------------
    gw = (6.28 - (-4.2)) / 2
    for i in range(2):
        u0 = -4.2 + gw * i - .02 * (1 - i)
        u1 = u0 + gw + .04
        gable(m, "v", NV0 + .1, -18.85, u0, u1, zb(), 23.6, 27.4, RAG, roof=(NV0 + .05, -19.0))
        c = (u0 + u1) / 2
        window(m, (c, -18.85), ALONG_U, NORTH, 0, 2.0, 17.6, 22.7)
        roundel(m, (c, -18.85), ALONG_U, NORTH, 0, 25.0, .55, 10)
        cross(m, c, -18.95, 27.55, .9, ALONG_U)
    leanto(m, "u", TU + TH - .05, -4.1, CH_V0, -18.85, zb(), 26.0, 22.6, RAG)
    for u in (-12.0, -7.6):
        window(m, (u, -18.85), ALONG_U, NORTH, 0, .9, 18.0, 21.2, lights=1)

    # ---- the chancel: lower than the nave, its south side over the chapel's lean-to, the tall east bay, the east window --------
    gable(m, "u", CH_U0, NU0 + .2, CH_V0, CH_V1, zb(), CH_EAVE, CH_RIDGE, RAG, roof=(CH_U0 + .25, NU0 + .1), coping=(CH_U0,))
    box(m, CH_U0 + .3, TU + TH + .05, -9.35, CH_V0 + .1, zb(), 28.0, RAG)          # the link to the tower
    for u in (-13.6, -8.7):
        roundel(m, (u, CH_V1), ALONG_U, SOUTH, 0, 27.8, .8)
    window(m, ((CH_U0 + q[11][0]) / 2, CH_V1), ALONG_U, SOUTH, 0, 2.4, 18.6, 28.7)
    window(m, (CH_U0, (CH_V0 + CH_V1) / 2), ALONG_V, EAST, 0, 4.2, 19.5, 32.8, lights=3)
    cross(m, CH_U0 - .05, (CH_V0 + CH_V1) / 2, CH_RIDGE + .45, 1.4, ALONG_V)
    turret(m, CH_U0 + .1, CH_V1 - .1, 15.8, 32.2, .72, 35.6)
    turret(m, q[11][0], CH_V1 + .15, 15.82, 30.6, .62, 33.6)

    # ---- the south porch, gabled toward the cloister --------------------------------------------------------------------------
    gable(m, "v", 8.0, 15.0, 2.0, 10.6, zb(), 21.8, 26.8, RAG, roof=(8.2, 15.2))
    face_slab(m, (6.3, 15.0), ALONG_U, SOUTH, arch_pts(-1.6, 1.6, 15.75, 20.6), -.04, .04, BATH)
    face_slab(m, (6.3, 15.0), ALONG_U, SOUTH, arch_pts(-1.3, 1.3, 15.8, 20.3), -.05, .1, DARK)
    roundel(m, (6.3, 15.0), ALONG_U, SOUTH, 0, 23.6, .7, 10)
    cross(m, 6.3, 15.05, 26.95, .9, ALONG_U)

    # ---- the cloister walk: arcades along its outer walls, the pierced parapet, hipped slate roofs, the High Street porch --------
    ground = lambda i, j, t: DTM[i] + (DTM[j] - DTM[i]) * t
    ring = [(4, cl4), (5, q[5]), (6, q[6]), (7, q[7]), (8, q[8]), (9, cl9)]
    for (i, a), (j, b) in zip(ring, ring[1:]):
        lg = math.dist(a, b)
        d = ((b[0] - a[0]) / lg, (b[1] - a[1]) / lg)
        n = (d[1], -d[0])
        mid = ((a[0] + b[0]) / 2 + n[0] * .2, (a[1] + b[1]) / 2 + n[1] * .2)
        if inside(mid, cloister):
            n = (-n[0], -n[1])
        face_slab(m, a, d, n, [(-.1, 20.2), (lg + .1, 20.2), (lg + .1, 21.2), (-.1, 21.2)], -.05, .15, BATH)
        for k in range(1, int(lg // 1.1)):                  # the parapet's piercings
            s = lg * k / int(lg // 1.1)
            face_slab(m, a, d, n, [(s - .22, 20.4), (s + .22, 20.4), (s + .22, 20.95), (s - .22, 20.95)], .1, .18, DARK)
        count = int((lg - 1.0) // 3.3)
        for k in range(count):
            t = (k + .5) / count
            s = lg * t
            u, v = a[0] + d[0] * s, a[1] + d[1] * s
            if u < -18.3 and v > 23.0:                       # the porch's walls
                continue
            g = ground(i, j, t)
            face_slab(m, a, d, n, arch_pts(s - 1.17, s + 1.17, g + .5, min(g + 4.15, 19.95)), -.04, .03, BATH)
            face_slab(m, a, d, n, arch_pts(s - .98, s + .98, g + .65, min(g + 3.95, 19.75)), -.05, .06, DARK)
            face_slab(m, a, d, n, [(s - .07, g + .68), (s + .07, g + .68), (s + .07, g + 2.9), (s - .07, g + 2.9)], -.02, .1, BATH)

    def hip(c0, c1, half, eave, ridge, inset):
        lg = math.dist(c0, c1)
        d = ((c1[0] - c0[0]) / lg, (c1[1] - c0[1]) / lg)
        n = (-d[1], d[0])
        pt = lambda s, w, z: (c0[0] + d[0] * s + n[0] * w, c0[1] + d[1] * s + n[1] * w, z)
        _solid(m, [[pt(0, -half, eave), pt(lg, -half, eave), pt(lg, half, eave), pt(0, half, eave)],
                   [pt(inset, -.05, ridge), pt(lg - inset, -.05, ridge), pt(lg - inset, .05, ridge), pt(inset, .05, ridge)]], SLATE)
    hip((-21.6, 27.3), (-7.6, 27.3), 3.65, 20.45, 23.0, 2.6)
    arm0, arm1 = ((q[5][0] + q[8][0]) / 2, (q[5][1] + q[8][1]) / 2), ((cl4[0] + cl9[0]) / 2, (cl4[1] + cl9[1]) / 2)
    hip(arm0, arm1, 3.35, 20.47, 23.0, 2.6)

    PU0, PU1, PV0, PV1 = -24.45, -18.9, 23.7, 31.0           # the High Street porch, its gable to the street
    pc = (PU0 + PU1) / 2
    gable(m, "v", PV0, PV1, PU0, PU1, base - .06, 21.8, 25.0, ASHLAR, roof=(PV0 + .1, PV1 + .2), coping=(PV1 - .05,))
    face_slab(m, (pc, PV1), ALONG_U, SOUTH, arch_pts(-1.62, 1.62, 15.0, 20.3), -.04, .04, BATH)
    face_slab(m, (pc, PV1), ALONG_U, SOUTH, arch_pts(-1.35, 1.35, 15.05, 19.95), -.05, .1, DARK)
    face_slab(m, (pc, PV1), ALONG_U, SOUTH, arch_pts(-.42, .42, 21.2, 23.1, 1.0), -.05, .09, DARK)  # the niche (its statue left off)
    for u in (PU0 + .2, PU1 - .2):
        turret(m, u, PV1 - .15, base - .08, 22.4, .58, 24.6)
    cross(m, pc, PV1 + .1, 25.4, 1.0, ALONG_U)

    # ---- the tower: angle buttresses in three stages, string courses, windows, belfry pairs, the arcaded parapet ---------------
    H = TH
    box(m, TU - H, TU + H, TV - H, TV + H, zb(), TTOP, RAG)
    for z0, z1, out in ((23.6, 23.9, .12), (39.6, 40.0, .14), (52.35, 52.98, .3)):
        box(m, TU - H - out, TU + H + out, TV - H - out, TV + H + out, z0, z1, BATH)
    stages = ((15.9, 30.0, 1.0, 1.2), (29.95, 44.0, .75, 1.1), (43.95, 53.4, .5, 1.0))
    for s1 in (-1, 1):
        for s2 in (-1, 1):
            for j, (z0, z1, dep, wid) in enumerate(stages):
                e = H - .1 - .02 * j                         # each stage's back and corner faces on their own planes
                us = sorted((TU + s1 * e, TU + s1 * (H + dep)))
                vs = sorted((TV + s2 * (e - wid), TV + s2 * e))
                box(m, *us, *vs, z0, z1, RAG)
                box(m, *sorted((TU + s1 * (e - wid), TU + s1 * e)), *sorted((TV + s2 * e, TV + s2 * (H + dep))), z0 + .002, z1 + .002,
                    RAG)
                zs = z1 - .35                                # the set-off's weathering course
                box(m, *sorted((TU + s1 * (e + .03), TU + s1 * (H + dep + .06))), *sorted((TV + s2 * (e - wid - .06), TV + s2 * (e - .03))),
                    zs, z1 - .05, BATH)
                box(m, *sorted((TU + s1 * (e - wid - .06), TU + s1 * (e - .03))), *sorted((TV + s2 * (e + .03), TV + s2 * (H + dep + .06))),
                    zs + .003, z1 - .047, BATH)
            # the double corner pinnacles on the buttresses' heads
            for x, y in ((TU + s1 * (H + .3), TV + s2 * (H - .75)), (TU + s1 * (H - .75), TV + s2 * (H + .3))):
                box(m, x - .38, x + .38, y - .38, y + .38, 53.2, 59.6, BATH)
                box(m, x - .47, x + .47, y - .47, y + .47, 59.4, 59.75, BATH)
                lathe(m, x, y, [(59.7, .6), (66.4, .02)], SPIRE, 4)
    faces = ((EAST, ALONG_V, (TU - H, TV)), (WEST, ALONG_V, (TU + H, TV)), (NORTH, ALONG_U, (TU, TV - H)), (SOUTH, ALONG_U, (TU, TV + H)))
    for n, d, o_ in faces:
        for c in (-1.05, 1.05):
            window(m, o_, d, n, c, 1.25, 42.0, 51.2, lights=1, pane=DARK)
        if n in (EAST, NORTH):
            window(m, o_, d, n, 0, 2.4, 26.0, 36.6, pane=GLASS)
        else:
            window(m, o_, d, n, 0, 2.0, 30.6, 38.0, pane=GLASS)
    face_slab(m, (TU - H, TV), ALONG_V, EAST, arch_pts(-1.35, 1.35, 16.62, 21.8), -.04, .05, BATH)   # the door to Church Street
    face_slab(m, (TU - H, TV), ALONG_V, EAST, arch_pts(-1.1, 1.1, 16.65, 21.5), -.05, .1, DARK)
    Hi, Ho = H - .45, H + .12
    box(m, TU - Ho, TU + Ho, TV + Hi, TV + Ho, TTOP - .01, 54.2, BATH)
    box(m, TU - Ho, TU + Ho, TV - Ho, TV - Hi, TTOP - .01, 54.2, BATH)
    box(m, TU - Ho + .02, TU - Hi, TV - Hi - .05, TV + Hi + .05, TTOP - .02, 54.17, BATH)
    box(m, TU + Hi, TU + Ho - .02, TV - Hi - .05, TV + Hi + .05, TTOP - .02, 54.17, BATH)
    for n, d, o_ in faces:                                    # the parapet's arcading
        out = .12
        o2 = (o_[0] + n[0] * out, o_[1] + n[1] * out)
        for k in range(6):
            s = -3.0 + 6.0 * (k + .5) / 6
            face_slab(m, o2, d, n, arch_pts(s - .3, s + .3, 53.2, 54.0, .9), -.04, .03, DARK)

    # ---- the broach spire: the octagon, its four broaches, three tiers of lucarnes, two bands, the cross ----------------------
    R0 = APO0 / math.cos(math.pi / 8)
    apo = lambda z: APO0 * (SPIRE_TIP - z) / (SPIRE_TIP - 52.9)
    lathe(m, TU, TV, [(52.9, R0), (SPIRE_TIP, .03)], SPIRE)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        cx, cy = math.cos(a), math.sin(a)
        corner = (TU + math.copysign(Hi - .05, cx), TV + math.copysign(Hi - .05, cy), 52.85)
        va = (TU + R0 * math.cos(a - math.pi / 8), TV + R0 * math.sin(a - math.pi / 8), 52.85)
        vb = (TU + R0 * math.cos(a + math.pi / 8), TV + R0 * math.sin(a + math.pi / 8), 52.85)
        top = (TU + (apo(58.4) - .1) * cx, TV + (apo(58.4) - .1) * cy, 58.4)
        tetra(m, [corner, va, vb, top], SPIRE)
    for z, w in ((63.0, .5), (75.5, .45)):
        r = apo(z) / math.cos(math.pi / 8) + .13
        lathe(m, TU, TV, [(z, r), (z + w, r)], BATH)
    tiers = ((54.3, 1.8, 3.2, 0), (67.0, 1.1, 1.9, math.pi / 4), (79.0, .72, 1.3, 0))
    for zl, w, h, rot in tiers:
        for k in range(4):
            a = rot + k * math.pi / 2
            n = (math.cos(a), math.sin(a))
            d = (-n[1], n[0])
            gz = zl + h + .55 * w
            front, back = apo(zl) + .25 + .1 * w, apo(gz) - .3
            section = [(-w / 2, zl), (w / 2, zl), (w / 2, zl + h), (0, gz), (-w / 2, zl + h)]
            face_slab(m, (TU, TV), d, n, section, back, front, SPIRE)
            face_slab(m, (TU, TV), d, n, [(-w / 2 - .08, zl + h - .05), (w / 2 + .08, zl + h - .05), (0, gz + .12)], front - .25,
                      front + .06, BATH)
            face_slab(m, (TU, TV), d, n, arch_pts(-w * .3, w * .3, zl + .25, zl + h - .05, .9), front - .05, front + .03, DARK)
    lathe(m, TU, TV, [(SPIRE_TIP - .5, .12), (SPIRE_TIP - .25, .28), (SPIRE_TIP + .05, .1)], BATH)
    rod(m, (TU, TV, SPIRE_TIP - .2), (TU, TV, TOP[0]), .06, BATH)
    rod(m, (TU - .4, TV, TOP[0] - .55), (TU + .4, TV, TOP[0] - .55), .05, BATH)

    m.verts = [(u * U[0] + v * V[0], u * U[1] + v * V[1], z) for u, v, z in m.verts]
    return m
