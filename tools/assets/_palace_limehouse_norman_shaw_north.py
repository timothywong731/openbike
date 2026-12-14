"""The former New Scotland Yard, Norman Shaw North Building, Victoria Embankment (Historic England 1274511, I; OSM way 78294).
Richard Norman Shaw with John Dixon Butler, 1887-90. From the list entry: red brick and Portland stone banding and dressings above a
granite podium, slate roofs; four storeys, basement and three tiers of dormers in a steep roof; nine bays plus corner tourelles,
deeply corbelled as bartizans, with finialed cupola roofs; architraved windows, segmental heads on the first floor, segmental
pediments on the second; a deep corbelled eaves cornice; the north and south fronts flanked by attic storeys under large gables
with broken segmental pediment aedicules and obelisk finials. No lettering (the list entry cites no inscription; the bronze
portrait roundel is an artwork and too small to read from the road, so it is left out).

Look from Commons/Geograph photographs (look-only, never traced): "New Scotland Yard, Victoria Embankment (geograph 5650866).jpg"
(the Embankment front from the river: the two round corner turrets corbelled out at the granite's top, their stone top storey and
bell caps with spikes, nine bays of segmental-headed then pedimented windows, the cornice, the steep slate roof with five big
pedimented stone dormers, five small and five smaller above, two tall banded stacks rising off stone shaped gables in the roof, the
side gables' obelisks seen edge-on behind the turrets), "Norman Shaw Buildings (New Scotland Yard) 2012 01.jpg" (the bands, about
one stone course to a metre of brick, the corbels, the turret caps) and "View of buildings either side of Derby Gate from the
Victoria Embankment - geograph.org.uk - 6105307.jpg" (the Derby Gate front: a corner turret, the shaped gable bay with its stone
aedicule and obelisks, a second turret in the re-entrant beside it).

Survey frame (palace_limehouse_survey.json "norman-shaw-north"): x across, y along bearing 97.5 deg; +y is the Embankment front
(the route's road 28 m out). The building's own axes turn 5.7 deg from the frame (OSM's Embankment edge): `local` turns them back
(X north to south, Y west to east). Heights from the EA LiDAR: ground 4.81 m OD (DTM median, 2.2 lowest), the slate roof's top at
38.7 and the stacks and the gables' obelisks at the DSM top (44.8); the storeys, cornice (27.8) and turret caps scaled from the
river photograph (0.053 m to a pixel between the ground and the stacks' tops).
"""
import math

from city_landmarks import interp, lathe, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"norman-shaw-north"}
FINISH = {"nsn-brick": "cd673d",     # the art bible's red brick
          "nsn-granite": "8f8b85",   # the podium's grey granite (photos: a mid grey, darker than the city kit's granite)
          "nsn-cap": "5f5c60"}       # the turrets' dark slate-and-lead bell caps
# 18000: a Grade I hero on the route's Embankment leg; five 16-sided turrets banded like the walls (about 1500 triangles each) and
# dressed windows on all four fronts do not fit 15000 without dropping the turrets' bands, which is what makes the building read.
BUDGET = {"norman-shaw-north": 18000}

BRICK, STONE, GRANITE, ROOF, CAP, WIN = "nsn-brick", "portland", "nsn-granite", "slate", "nsn-cap", "window-dark"
BASE = 2.1                          # under the lowest DTM point (2.2)
PODIUM = 14.3                       # the granite podium (basement and ground storey) and its string course
CORNICE = 27.8                      # the corbelled eaves cornice's top
RIDGE = 38.7                        # the slate roof's flat top round the court
BANDS = [14.95 + 1.05 * k for k in range(11)]       # Portland courses in the brick, 0.28 m deep, from the first floor to the frieze
GABLE = [(-6, 26.6), (6, 26.6), (6, 33.2), (4.6, 34.2), (4.6, 36.0), (2.6, 37.4), (2.6, 39.2),
         (-2.6, 39.2), (-2.6, 37.4), (-4.6, 36.0), (-4.6, 34.2), (-6, 33.2)]   # the side fronts' shaped gable, u from its axis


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
    """A counter-clockwise polygon offset outward by d, mitred."""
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


def seg(u, hw, z0, zs, apex):
    """A segmental head's section in u-z: square from z0 to zs, then an arc to apex."""
    arc = [(u + hw - 2 * hw * t, zs + (apex - zs) * math.sin(math.pi * t)) for t in (.15, .32, .5, .68, .85)]
    return [(u - hw, z0), (u + hw, z0), (u + hw, zs)] + arc + [(u - hw, zs)]


def inset(z):
    """How far the roof's slope stands in from the cornice line at height z."""
    return .5 + 6.0 * (z - 27.7) / 11.0


def radial(m, c, r, a, hw, z0, z1):
    """A window on a round turret, facing a."""
    ca, sa = math.cos(a), math.sin(a)
    prism(m, [(c[0] + d * ca - s * sa, c[1] + d * sa + s * ca) for d, s in ((r - .3, -hw), (r + .12, -hw), (r + .12, hw), (r - .3, hw))],
          z0, z1, WIN, True)


def turret(m, c, r):
    """A round bartizan: a moulded corbel under the podium's top, banded brick to the cornice carried round, a stone top storey,
    a small cornice, a bell cap and a spike finial; windows on the outward half."""
    x, y = c
    a = math.atan2(y, x)                                        # outward, from the building's middle
    lathe(m, x, y, [(12.3, .45), (12.8, r * .5), (13.5, r * .8), (14.0, r + .1), (14.45, r + .1)], STONE, 16)
    lathe(m, x, y, [(14.3, r), (27.9, r)], BRICK, 16)
    for z in BANDS:
        lathe(m, x, y, [(z - .02, r + .05), (z + .3, r + .05)], STONE, 16)     # 2 cm over the walls' bands: no shared faces
    lathe(m, x, y, [(26.5, r + .03), (27.2, r + .7), (CORNICE + .05, r + .7)], STONE, 16)
    lathe(m, x, y, [(27.75, r), (30.9, r)], STONE, 16)
    lathe(m, x, y, [(30.7, r + .02), (31.0, r + .3), (31.2, r + .3)], STONE, 16)
    lathe(m, x, y, [(31.15, r + .15), (31.7, r), (32.5, r * .78), (33.3, r * .45), (33.9, r * .2), (34.3, .14)], CAP, 16)
    lathe(m, x, y, [(34.2, .12), (34.55, .22), (34.8, .12), (35.9, .03)], CAP, 8)
    for k in (-1, 0, 1):
        radial(m, c, r, a + .75 * k, .45, 15.3, 18.2)
        radial(m, c, r, a + .75 * k, .4, 21.5, 24.2)
    for k in (-2, -1, 0, 1, 2):
        radial(m, c, r, a + .6 * k, .3, 28.5, 30.1)


def windows(m, f, us):
    """The storeys' windows at u along an outline edge: two plain granite storeys, segmental heads on the first floor, segmental
    pediments on the second; glass proud of the bands (0.05) and the architraves."""
    for u in us:
        lbox(m, f, u - .65, u + .65, -.17, .3, 5.9, 8.0, WIN, True)
        lbox(m, f, u - .75, u + .75, -.17, .3, 10.1, 12.7, WIN, True)
        lbox(m, f, u - 1.05, u + 1.05, -.02, .22, 14.85, 18.75, STONE)
        lbox(m, f, u - .8, u + .8, -.09, .3, 15.1, 18.55, WIN, True)
        lslab(m, f, seg(u, 1.4, 18.7, 18.95, 19.6), -.12, .15, STONE)
        lbox(m, f, u - 1.0, u + 1.0, -.02, .22, 21.15, 24.5, STONE)
        lbox(m, f, u - .75, u + .75, -.09, .3, 21.4, 24.3, WIN, True)
        lslab(m, f, seg(u, 1.25, 24.45, 24.7, 25.2), -.15, .15, STONE)


def dormer(m, f, u, tier):
    """Stone-faced dormers in the slate: big pedimented ones over the cornice, smaller flat-topped ones above."""
    hw, z0, z1 = {1: (1.15, 27.75, 31.0), 2: (.65, 31.8, 33.4), 3: (.5, 35.4, 36.6)}[tier]
    w = inset(z0) - .15
    lbox(m, f, u - hw, u + hw, w, w + 3.2, z0 - .6, z1, STONE)
    lbox(m, f, u - hw + .25, u + hw - .25, w - .06, w + .3, z0 + .3, z1 - .25, WIN, True)
    if tier == 1:
        lslab(m, f, [(u - hw - .2, z1 - .05), (u + hw + .2, z1 - .05), (u, z1 + .75)], w - .1, w + 3.0, STONE)
    else:
        lbox(m, f, u - hw - .1, u + hw + .1, w - .1, w + 3.0, z1 - .05, z1 + .2, ROOF)


def stack(m, f, u, w, z0, z1, hw=1.55, d=1.8):
    """A banded brick chimney stack from z0, its stone cap at z1 and a brick top course over it."""
    lbox(m, f, u - hw, u + hw, w, w + d, z0, z1 - .1, BRICK)
    z = z0 + .9
    while z < z1 - 1.0:
        lbox(m, f, u - hw - .05, u + hw + .05, w - .05, w + d + .05, z, z + .3, STONE)
        z += .9
    lbox(m, f, u - hw - .25, u + hw + .25, w - .25, w + d + .25, z1 - .35, z1, STONE)
    lbox(m, f, u - hw + .15, u + hw - .15, w + .15, w + d - .15, z1 - .05, z1 + .4, BRICK)


def obelisk(m, f, u, w, z0, top):
    x, y = pt(f, u, w)
    h = top - z0
    lathe(m, x, y, [(z0, .42), (z0 + .12 * h, .42), (z0 + .12 * h, .27), (top - .1 * h, .12), (top, .02)], STONE, 4)


def gable(m, f, c, s):
    """The side fronts' attic gable on edge frame f about u = c, s its scale: shaped brick, Portland bands and copings, windows,
    obelisks on the lower shoulders, a broken segmental pediment aedicule on top with the tall obelisk, a slate roof behind."""
    Z = lambda z: CORNICE + (z - CORNICE) * s if z > CORNICE else z
    half = lambda z: interp(z, [26.6, 33.2, 34.2, 36.0, 37.4, 39.2], [6, 6, 4.6, 4.6, 2.6, 2.6]) * s
    lslab(m, f, [(c + u * s, Z(z)) for u, z in GABLE], -.05, .85, BRICK)
    for z in (28.85, 29.95, 31.05, 32.15, 34.65, 35.5, 37.75, 38.6):
        lbox(m, f, c - half(z) - .05, c + half(z) + .05, -.1, .9, Z(z), Z(z) + .28 * s, STONE)
    for (u0, z0), (u1, z1) in (((6, 33.2), (4.6, 34.2)), ((4.6, 36.0), (2.6, 37.4))):
        for k in (-1, 1):
            lslab(m, f, [(c + k * (u0 + .1) * s, Z(z0) - .05), (c + k * (u0 + .1) * s, Z(z0) + .25),
                         (c + k * (u1 - .05) * s, Z(z1) + .25), (c + k * (u1 - .05) * s, Z(z1) - .05)], -.15, .95, STONE)
    for z0, z1, us, hw in ((28.4, 30.4, (-2.6, 2.6), .7), (31.5, 33.0, (-2.6, 2.6), .6), (34.5, 35.95, (0,), .55), (37.6, 38.9, (0,), .45)):
        for u in us:
            lbox(m, f, c + u * s - hw, c + u * s + hw, -.13, .4, Z(z0), Z(z1), WIN, True)
    for k in (-1, 1):
        obelisk(m, f, c + k * 5.6 * s, .4, Z(33.15), Z(36.6))
    lbox(m, f, c - 2.3 * s, c + 2.3 * s, -.2, .9, Z(39.15), Z(40.5), STONE)
    lbox(m, f, c - .9 * s, c + .9 * s, -.26, .3, Z(39.4), Z(40.3), WIN, True)
    for k in (-1, 1):
        lslab(m, f, [(c + k * 2.6 * s, Z(40.45)), (c + k * .7 * s, Z(40.45)), (c + k * .7 * s, Z(41.25)), (c + k * 1.7 * s, Z(41.15)),
                     (c + k * 2.6 * s, Z(40.85))], -.3, .95, STONE)
    lbox(m, f, c - .45, c + .45, -.05, .85, Z(40.4), Z(41.1), STONE)
    obelisk(m, f, c, .4, Z(41.05), Z(44.7))
    lslab(m, f, [(c - 5.8 * s, Z(33.0)), (c + 5.8 * s, Z(33.0)), (c, Z(39.0))], .8, 9.0, ROOF)


def norman_shaw_north(p):
    m = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 30
    th = math.atan2(out[28][1] - out[29][1], out[28][0] - out[29][0])       # the Embankment front's turn from the frame (5.7 deg)
    co, si = math.cos(th), math.sin(th)
    local = lambda X, Y: (X * co - Y * si, X * si + Y * co)
    unlocal = lambda q: (q[0] * co + q[1] * si, -q[0] * si + q[1] * co)
    lo = [unlocal(q) for q in out]
    XN, XS, YW, YE = -23.5, 23.1, -28.2, lo[29][1]                         # the main block's planes (OSM's walls -23.26..-23.76 north,
                                                                           # 22.4..24.09 south with bays, -28.1..-28.45 west)

    # The walls: granite podium, its Portland string course, the banded brick, the frieze and the corbelled eaves cornice
    prism(m, off(out, .1), BASE + .1, PODIUM - .45, GRANITE)
    prism(m, off(out, .3), BASE, 5.55, GRANITE)                           # the plinth
    prism(m, off(out, .18), 8.95, 9.3, GRANITE)                           # a course between the granite storeys
    prism(m, off(out, .18), PODIUM - .55, PODIUM, STONE)
    prism(m, out, PODIUM - .4, 26.8, BRICK)
    for z in BANDS:
        prism(m, off(out, .05), z, z + .28, STONE)
    solid(m, [[(*q, z) for q in off(out, d)] for d, z in ((.03, 26.55), (.75, 27.25), (.75, CORNICE))], STONE)

    # The steep slate roof round the court: up to a flat top 6.5 m in, down to the court's roofs 11 m in
    rect = lambda i: [local(XS - i, YW + i), local(XS - i, YE - i), local(XN + i, YE - i), local(XN + i, YW + i)]
    solid(m, [[(*q, z) for q in rect(i)] for i, z in ((.5, 27.7), (6.5, RIDGE), (8.0, RIDGE), (11.0, 33.0))], ROOF)
    roof = {"E": frame(local(XS, YE), local(XN, YE)), "N": frame(local(XN, YE), local(XN, YW)),
            "W": frame(local(XN, YW), local(XS, YW)), "S": frame(local(XS, YW), local(XS, YE))}

    # The turrets: the Embankment front's two, flush with the side fronts and 0.8 m proud of it, the west corners' two, and the
    # Derby Gate front's re-entrant one between the gable bay and the middle
    towers = [(local(lo[29][0] + 2.75, YE + .8), 2.75), (local(lo[24][0] - 2.75, YE + .8), 2.75),
              (local(lo[0][0] + 2.75, lo[0][1] - .8), 2.75), (local(lo[9][0] - 2.75, lo[9][1] - .8), 2.75),
              (local(lo[21][0] + 1.6, (lo[21][1] + lo[22][1]) / 2), 2.2)]
    for c, r in towers:
        turret(m, c, r)

    # Windows: the Embankment front's nine bays (the ninth on OSM's set-back corner), elsewhere spaced along each edge
    cols = [-16.7 + 4.35 * k for k in range(9)]
    windows(m, frame(out[28], out[29]), [lo[28][0] - X for X in cols if X < lo[28][0]])
    windows(m, frame(out[26], out[27]), [lo[26][0] - X for X in cols if X > lo[28][0]])
    for i in range(30):
        if i in (26, 28):
            continue
        f = frame(out[i], out[(i + 1) % 30])
        if f[6] < 3.0:
            continue
        n = max(1, round((f[6] - 2.4) / 4.35))
        us = [1.2 + (f[6] - 2.4) * (k + .5) / n for k in range(n)]
        windows(m, f, [u for u in us if all(math.dist(pt(f, u, 0), c) > r + 1.2 for c, r in towers)])

    # The roof: three tiers of dormers on the Embankment, two on the side fronts; the Embankment's two tall stacks on stone shaped
    # gables, lesser stacks on the other slopes
    E = roof["E"]
    for X in (-11.9, -5.4, .6, 7.1, 13.1):
        dormer(m, E, XS - X, 1)
        dormer(m, E, XS - X, 2)
    for X in (-14.1, -5.9, -.2, 6.0, 14.2):
        dormer(m, E, XS - X, 3)
    for X in (-11.1, 10.4):
        u, w = XS - X, inset(34.3) - .1
        lslab(m, E, seg(u, 1.9, 34.3, 37.2, 38.3), w, w + 3.0, STONE)
        lbox(m, E, u - .6, u + .6, w - .06, w + .3, 35.0, 36.8, WIN, True)
        stack(m, E, u, w + .6, 36.5, 44.1)
    for Y in (-3.5, 1.5, 6.5):
        for tier in (1, 2):
            dormer(m, roof["N"], YE - Y, tier)
            if Y < 5:
                dormer(m, roof["S"], Y - YW, tier)
    for side, u in (("N", YE + 18.5), ("S", -18.5 - YW), ("W", 8.0 - XN), ("W", -8.0 - XN)):
        stack(m, roof[side], u, inset(34.0) + .1, 34.0, 41.6, 1.2, 1.6)

    # The side fronts' attic gables: Derby Gate's on its east and west bays, the north front's opposite them
    s1, s2 = frame(out[23], out[24]), frame(out[15], out[16])
    gable(m, s1, s1[6] / 2, 1.0)
    gable(m, s2, s2[6] / 2, .62)
    north = frame(out[29], out[0])
    gable(m, north, YE - (lo[23][1] + lo[24][1]) / 2, 1.0)
    gable(m, north, YE - (lo[15][1] + lo[16][1]) / 2, .65)
    return m


MODELS = {"norman-shaw-north": norman_shaw_north}
