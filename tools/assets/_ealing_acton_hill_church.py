"""Acton Hill Church (Acton Hill Methodist Church), High Street, Acton (Grade II, Historic England list entry 1079420; OSM
osm-1067597609).

The list entry: 1907 by Gordon and Gunton, rubble-faced, free Gothic; the tower at the north-east angle with an entrance under it;
the north end of the nave a double window over a triple window; a low entrance porch on the right (west); six bays inside with an
apse at the liturgical east (here the south end). Look-only photographs (not traced, not measured): Wikimedia Commons "Acton Hill
Methodist Church - geograph.org.uk - 2766925" (the east side from Woodlands Avenue: grey ragstone with pale ashlar dressings, a
steep slate roof carried down over the aisles, gabled bays with tall pointed windows, a low gabled wing, the polygonal apse under
the south gable, and the tower's angle buttresses, two-light louvred bell openings and crenellated parapet with corner pinnacles),
"Acton Hill Church 2015.jpg" and "Acton Methodist Church - geograph.org.uk - 4059363" (the High Street front: the gable with two
big traceried windows over three pointed arches, an octagonal turret with a stone spirelet and cross at its west corner, a lower
one at the aisle's corner, the porch's pointed doorway, the tower's pointed doorway). Heights from ealing_survey.json and the EA
1 m DSM: the nave roof one 45-degree plane each side, its ridge 14.3 m over the ground on the nave's axis and its eaves at 6.0 on
the aisle walls (the survey's eaves, 35.51 m OD, is the DSM's 60th percentile, on the slope); the tower's flat top at 20-21 m with
its pinnacles at the survey's top (46.81 m OD); the apse 7-10 m, the halls and wings behind it 4-7 m.

The plan is built in the church's own frame: u east along its north gable wall (outline vertex 3 to 2), v north. Built by
ealing_landmarks.py.
"""
import math

NAME = "acton-hill-church"
INSCRIPTIONS = []   # the list entry and the photographs show no carved or cast inscription
PALETTE = {"actonhill-rag": "948c7c", "actonhill-slate": "7d7475"}   # walls darker than the caen dressings; slate after the art bible's #897f80

RAG, TILE, DRESS = "actonhill-rag", "actonhill-slate", "caen"
EAVE, RIDGE = 6.0, 14.3            # the nave and aisles' eaves and ridge, over the ground
STRINGS = (5.2, 13.4, 18.85)       # the tower's string courses
PARAPET = 19.9                      # the tower's parapet (its coping 0.15 higher, the central merlons to 21.05)


def build(p):
    from civic import opening, wall
    from city_landmarks import box, lathe, obox, pointed, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    g, top = p["ground"], p["top"]
    feet = iter(range(100))

    def foot():
        """The base under ground_min, 13 mm deeper for each part, so no two parts' bottoms are coplanar."""
        return p["ground_min"] - .25 - .013 * next(feet)
    ring = [tuple(q) for q in p["outline"]]
    o, e = ring[3], ring[2]
    d = ((e[0] - o[0]) / math.dist(o, e), (e[1] - o[1]) / math.dist(o, e))   # u: east, along the north gable wall
    n = (-d[1], d[0])                                                          # v: north, toward the High Street

    def P(u, v):
        return (o[0] + u * d[0] + v * n[0], o[1] + u * d[1] + v * n[1])

    def uv(q):
        return ((q[0] - o[0]) * d[0] + (q[1] - o[1]) * d[1], (q[0] - o[0]) * n[0] + (q[1] - o[1]) * n[1])

    def angle(du, dv):
        return math.atan2(du * d[1] + dv * n[1], du * d[0] + dv * n[0])

    def quad(u0, u1, v0, v1, z0, z1, c):
        prism(m, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], z0, z1, c)

    def poly(pts, z0, z1, c):
        prism(m, [P(u, v) for u, v in pts], z0, z1, c)

    def run(along, section, a0, a1, c):
        """A (across, z) section run along u (or v) from a0 to a1."""
        at = (lambda a, b: P(a, b)) if along == "u" else (lambda a, b: P(b, a))
        solid(m, [[(*at(a, b), z) for b, z in section] for a in (a0, a1)], c)

    def house(along, a0, a1, b0, b1, eave, ridge, mid=None):
        """Walls from the base to the eaves at b0 and b1 and the gable over them, one solid run along a0 to a1."""
        mid = (b0 + b1) / 2 if mid is None else mid
        z0 = foot()
        run(along, [(b0, z0), (b1, z0), (b1, eave), (mid, ridge - .05), (b0, eave)], a0, a1, RAG)

    def slopes(along, a0, a1, b0, b1, eave, ridge, mid=None, oh=.35, lift=0.0):
        """The two slated slopes of a gable roof (St Mary Barnes's pattern): overhanging the eaves by oh, their undersides 5 cm
        inside the gable's slopes, the second 2 cm higher at the ridge so the two share no edge; lift raises both."""
        mid = (b0 + b1) / 2 if mid is None else mid
        for b in (b0, b1):
            s = 1 if b > mid else -1
            k = (ridge - eave) / abs(b - mid)
            low = (b + s * oh, eave - .05 - oh * k + lift)
            q = .02 * (s > 0)
            r = mid - s * .015 * (lift > 0)   # a lifted pair laps 1.5 cm past the ridge: its ridge faces clear the lower pair's
            run(along, [low, (r, ridge - .1 - q + lift), (r, ridge + .13 + q + lift), (low[0], low[1] + .23)], a0, a1, TILE)

    def pointed_opening(x, z, width, h, color, n=4, y=0.0):
        """civic.opening's projected surround and recessed face (wall coordinates) under a two-centred pointed head whose rise
        is 1.3 times its half-span."""
        r = width / 2

        def course(dd, depth):
            a, za = r - dd, z + h - dd
            zs = za - 1.3 * a
            pts = [(x - a, z + dd), (x + a, z + dd), (x + a, zs)] + pointed(x - a, x + a, zs, za, n)[::-1] + [(x - a, zs)]
            return [(u, y - depth, v) for u, v in pts]
        rings = [course(0, -.09), course(0, .14), course(min(.16, r * .19), .055)]
        m.profile(rings, [DRESS] * (2 * len(rings[0]) + 1) + [color])

    def traceried(x, z, w, h, lights):
        """A pointed window of several lights: glass, stone mullions to the springing, a central one into the head."""
        pointed_opening(x, z, w, h, "glass")
        spring = z + h - 1.3 * w / 2
        for k in range(1, lights):
            u = x - w / 2 + w * k / lights
            box(m, u - .055, u + .055, -.1, -.03, z + .12, spring + (.9 if abs(u - x) < .01 else .25), DRESS)
        box(m, x - w / 2 + .1, x + w / 2 - .1, -.11, -.04, spring - .06, spring + .06, DRESS)

    def cross(x, y, z, size=1.0):
        """A plain stone cross on a short pedestal."""
        lathe(m, x, y, [(z - .05, .2 * size), (z + .35 * size, .2 * size)], DRESS, 8)
        a = angle(1, 0)
        obox(m, x, y, .06 * size, .06 * size, z + .3 * size, z + 1.0 * size, a, DRESS)
        obox(m, x, y, .26 * size, .06 * size, z + .62 * size, z + .75 * size, a, DRESS)

    U = [uv(q) for q in ring]
    uW, uE = U[5][0], U[20][0]          # the aisles' outer walls
    vR, vS = U[4][1], U[16][1]          # the west aisle's front (set back from the gable) and the nave's south gable
    mid = (uW + uE) / 2                  # the nave's axis and ridge
    fb = RIDGE - mid                     # the front gable's springing (its roof the nave's planes)
    t0, t1, tS, tN = U[1][0], U[0][0], U[20][1], U[0][1]   # the tower's outline
    su0, su1, sv0, sv1 = t0 + .3, t1 - .44, tS + .37, tN - .65   # the tower's shaft inside its corner buttresses

    # ---- the nave and aisles under one roof, the front gable bay between the turret and the tower --------------------------
    house("v", vS, vR, uW, uE, g + EAVE, g + RIDGE)
    slopes("v", vS - .3, vR + .3, uW, uE, g + EAVE, g + RIDGE)
    house("v", vR - .45, 0, 0, 2 * mid, g + fb, g + RIDGE)
    slopes("v", vR - .6, -.15, 0, 2 * mid, g + fb, g + RIDGE, lift=.03)

    def rake(u):
        return g + RIDGE - abs(u - mid)
    ue = t0 + .15                         # the coping runs into the tower
    run("v", [(-.2, rake(-.2) - .1), (mid, g + RIDGE - .1), (ue, rake(ue) - .1), (ue, rake(ue) + .28), (mid, g + RIDGE + .32),
              (-.2, rake(-.2) + .28)], -.3, .12, DRESS)
    cross(*P(mid, -.09), g + RIDGE + .3)

    with wall(m, P(2 * mid, 0), P(0, 0)):   # the High Street front: three pointed arches, a string, the double window, a cross slit
        for u in (mid - 2.3, mid, mid + 2.3):
            pointed_opening(mid - u, g + .3, 1.7, 3.1, "glass")
        box(m, -4.3, 4.3, -.14, .02, g + 3.85, g + 4.1, DRESS)
        for u in (mid - 2.25, mid + 2.25):
            traceried(mid - u, g + 4.5, 3.3, 5.3, 4)
        box(m, -.1, .1, -.06, .02, g + 10.9, g + 12.1, "soot")       # local x is mid - u
        box(m, -.35, .35, -.08, .01, g + 11.55, g + 11.75, "soot")

    # the octagonal turret at the gable's west corner and the lower one at the aisle's corner, stone spirelets and crosses
    for (u, v), r, rise, shaft, spire in (((0, 0), .5, 4.2, 11.5, 13.7), ((uW, vR), .4, 3.5, 7.8, 9.3)):
        x, y = P(u, v)
        obox(m, x, y, r, r, foot(), g + rise, angle(1, 0), RAG)
        obox(m, x, y, r + .06, r + .06, g + rise - .05, g + rise + .12, angle(1, 0), DRESS)
        lathe(m, x, y, [(g + rise + .1, r), (g + shaft, r)], RAG, 8)
        lathe(m, x, y, [(g + shaft - .05, r + .12), (g + shaft + .25, r + .12)], DRESS, 8)
        lathe(m, x, y, [(g + shaft + .2, r - .02), (g + shaft + .8, r - .02)], RAG, 8)
        lathe(m, x, y, [(g + shaft + .75, r + .1), (g + shaft + .95, r + .1), (g + spire, .04)], DRESS, 8)
        cross(x, y, g + spire - .05, .7)

    # the low porch before the west aisle, its pointed doorway to the street
    house("v", vR - .2, -.3, -2.9, -.3, g + 3.0, g + 4.6)
    slopes("v", vR - .4, -.05, -2.9, -.3, g + 3.0, g + 4.6, oh=.25)
    with wall(m, P(-.3, -.3), P(-2.9, -.3)):
        pointed_opening(0, g - .05, 1.25, 2.55, "soot")
    with wall(m, P(uW, vR), P(uW, -15.4)):   # the west aisle's windows
        for x in (-3.0, 0.5, 4.0):
            traceried(x, g + 1.8, 1.5, 3.5, 2)

    # ---- the tower: corner buttresses in three offsets rising into pinnacles, strings, the doorway, bell openings, parapet --
    quad(su0, su1, sv0, sv1, foot(), g + PARAPET, RAG)
    for z in STRINGS:
        quad(su0 - .1, su1 + .1, sv0 - .1, sv1 + .1, g + z - .12, g + z + .12, DRESS)
    quad(su0 - .05, su1 + .05, sv0 - .05, sv1 + .05, g + PARAPET - .05, g + PARAPET + .15, DRESS)
    quad(su0 + .3, su1 - .3, sv0 + .3, sv1 - .3, g + PARAPET + .1, g + PARAPET + .18, "lead")
    corners = ((t1, tN, -1, -1), (t0, tN, 1, -1), (t1, tS, -1, 1), (t0, tS, 1, 1))
    stages = ((None, 6.5, 0), (6.45, 12.8, .12), (12.75, PARAPET + .05, .24))
    for cu, cv, du, dv in corners:
        def pier(inset, z0, z1, c, size):
            """A stage of the corner buttress, inset from the outline's corner; its inner sides (inside the shaft) differ
            by size, so no two stages share a face."""
            a, b = cu + du * inset, cv + dv * inset
            quad(*sorted((a, cu + du * size)), *sorted((b, cv + dv * size)), z0, z1, c)
        for i, (zb, zt, inset) in enumerate(stages):
            pier(inset, foot() if zb is None else g + zb, g + zt, RAG, 1.2 + .03 * i)
            if zt < PARAPET:
                pier(inset - .04, g + zt - .1, g + zt + .12, DRESS, 1.1 + .03 * i)
        pier(.36, g + PARAPET, top - .32, RAG, 1.3)
        pier(.3, top - .34, top, DRESS, 1.35)
    faces = [(P(su1, sv1), P(su0, sv1), "n"), (P(su1, sv0), P(su1, sv1), "e"), (P(su0, sv1), P(su0, sv0), "w"),
             (P(su0, sv0), P(su1, sv0), "s")]
    for a, b, side in faces:
        with wall(m, a, b) as w:
            pointed_opening(0, g + 14.0, 2.6, 4.5, RAG)                # the bell opening: two louvred lights under a hood,
            for x in (-.6, .6):                                         # an oculus in the head
                pointed_opening(x, g + 14.15, .95, 3.3, "soot", y=-.06)
                for k in range(1, 6):
                    box(m, x - .3, x + .3, -.17, -.1, g + 14.15 + k * .45 - .03, g + 14.15 + k * .45 + .03, "stone-dark")
            rod(m, (0, -.04, g + 17.8), (0, -.1, g + 17.8), .28, DRESS, 8)
            box(m, -.65, .65, -.04, .4, g + PARAPET + .13, g + 20.95, RAG)    # the central merlon, a slit in it
            box(m, -.71, .71, -.1, .46, g + 20.9, g + 21.05, DRESS)
            box(m, -.06, .06, -.07, -.02, g + 20.2, g + 20.75, "soot")
            if side in ("n", "e"):
                pointed_opening(0, g + 8.0, .6, 2.2, "soot")            # a lancet to the ringing stage
            if side == "n":
                pointed_opening(0, g - .2, 1.8, 3.8, "soot")            # the entrance under the tower

    # ---- the east side to Woodlands Avenue: three gabled bays with tall windows, buttresses, the low wing and its door -------
    bays = (-6.9, -11.4, -15.9)
    for vc in bays:
        house("u", mid + 4.9, uE + .16, vc - 1.85, vc + 1.85, g + EAVE - .3, g + 9.2)
        slopes("u", mid + 4.6, uE + .46, vc - 1.85, vc + 1.85, g + EAVE - .3, g + 9.2, oh=.25)
        with wall(m, P(uE + .16, vc - 1.85), P(uE + .16, vc + 1.85)):
            traceried(0, g + 1.5, 2.0, 6.0, 3)
    for vb in (-4.17, -9.15, -13.65, -18.15):
        quad(uE - .1, uE + .7, vb - .3, vb + .3, foot(), g + 4.4, RAG)
        run("v", [(uE - .1, g + 4.3), (uE + .78, g + 4.3), (uE + .78, g + 4.45), (uE - .1, g + 5.3)], vb - .34, vb + .34, DRESS)
    wv0, wv1, wu = U[17][1], U[18][1], U[17][0]
    house("u", uE - .2, wu, wv0, wv1, g + 3.6, g + 7.2)
    slopes("u", uE - 1.5, wu + .3, wv0, wv1, g + 3.6, g + 7.2, oh=.3)
    with wall(m, P(wu, wv0), P(wu, wv1)):
        for x in (-1.4, 1.4):
            traceried(x, g + .6, 1.4, 2.6, 2)
    with wall(m, P(uE, -19.65), P(uE, -18.5)):
        pointed_opening(0, g - .8, 1.0, 2.6, "soot")

    # ---- the apse under the south gable, the halls behind it, the west ranges ---------------------------------------------
    R = 3.9
    arc = [(mid + R * math.cos(math.pi + k * math.pi / 4), vS + R * math.sin(math.pi + k * math.pi / 4)) for k in range(5)]
    poly([(mid - R, vS + .3)] + arc + [(mid + R, vS + .3)], foot(), g + 6.5, RAG)
    ring_at = lambda s, z: [(*P(mid + (u - mid) * s, vS + (v - vS) * s), z)
                            for u, v in [(mid - R, vS + .3)] + arc + [(mid + R, vS + .3)]]
    s = (R + .3) / R
    solid(m, [ring_at(s, g + 6.3), ring_at(s, g + 6.55), ring_at(.06, g + 10.4)], TILE)
    for (a, b) in zip(arc, arc[1:]):
        with wall(m, P(*a), P(*b)):
            pointed_opening(0, g + 5.0, .6, 1.2, "glass")
    with wall(m, P(uE, vS), P(uW, vS)):   # the south gable's slit and the cross on its apex
        box(m, -.1, .1, -.06, .02, g + 10.6, g + 11.8, "soot")
    cross(*P(mid, vS - .1), g + RIDGE - .05)

    hall = [U[13], U[14], U[15], (U[16][0], vS + .16), (U[12][0], vS + .16), U[12]]
    poly(hall, foot(), g + 3.4, RAG)
    hm = (U[14][1] + vS + .16) / 2   # the gable over the halls, sunk 0.3 into their walls, 2 cm inside the sides, 4 cm proud
    run("u", [(U[14][1] + .02, g + 3.1), (vS + .14, g + 3.1), (vS + .14, g + 3.4), (hm, g + 4.75), (U[14][1] + .02, g + 3.4)],
        U[14][0] - .04, U[15][0] + .04, RAG)
    slopes("u", U[14][0] - .3, U[15][0] + .3, U[14][1], vS + .16, g + 3.4, g + 4.8, oh=.3)

    def lean(u0, z0):
        return lambda u: g + z0 + .3 * (u - u0)
    za = lean(U[9][0], 4.3)
    poly([U[10], (-7.5, U[11][1]), (-7.5, -29.3), (uW + .2, -29.3), (uW + .2, U[9][1]), U[9]], foot(), g + 4.3, RAG)
    poly([(U[8][0], U[8][1] - .06), (uW + .2, U[8][1] - .06), (uW + .2, U[7][1]), U[7]], foot(), za(U[7][0]), RAG)
    for u0, v0, v1, lift in ((U[9][0], vS + .16, U[9][1], 0), (U[7][0], U[8][1] - .3, U[7][1] + .3, .03)):
        a, b = u0 - .3, uW + .25
        run("v", [(a, za(a) - .05 + lift), (b, za(b) - .05 + lift), (b, za(b) + .2 + lift), (a, za(a) + .2 + lift)], v0, v1, TILE)
    with wall(m, P(*U[9]), P(*U[10])):
        for x in (-2.2, 2.2):
            opening(m, x, 0, g + 1.0, 1.1, 1.8, "glass", arch=4, trim=DRESS)
    return m
