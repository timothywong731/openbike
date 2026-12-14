"""The supermarket on King Street, Acton, behind the market square and the High Street (not listed; OSM osm-26295319, 4367 m2).

The owner's pick as a local landmark (W5). The building's own form, materials and colours; the fascia carries a generic trade word,
never the operator's name, logo or livery (owner's direction 2026-12-14). A late-C20 Victorian-styled store: buff stock brick over a
red-brick base with red string courses and red chevrons over paired round-headed windows; a band of white clerestory panels under
the eaves; a slate mansard skirt round a flat roof, broken by small white gablets with a dark tie beam; a hipped slate pavilion with
red ridges at the south corner, a square turret with a red-tiled pyramid roof over the market square, a smaller red pyramid over the
car-park entrance bay, and dark-green steel-and-glass A-frame entrances. Look-only photographs (Wikimedia Commons copies of Geograph,
CC BY-SA 2.0; not traced or measured): Geograph 4059406 (N Chadwick, 2014: the car-park front, the fascia lettering on the brick,
the clerestory, the red pyramid), 2215416 (Stacey Harris, 2010: the market-square front, the low glazed shopfront under a slate
canopy, the fascia lettering at the foot of the mansard, the timbered gablets, the turret and the glazed A-frame), 2454053 (Paul
Farmer, 2011: the lane entrance by the High Street, buff and red brick, the white clerestory, the hipped slate roof, the green porch).

The plan (survey frame, +y toward the High Street at y = 73) is the store's ring from plan(), numbered as there: the outline is a
diamond in this frame. Ring edges 0 and 2 front the car park off the High Street (the fascia on 2; the entrance bay stands on edge
1); ring edges 4-6 front the market square (the fascia on 4; the turret and the main entrance on 6); the south-corner pavilion by the
lane to the High Street stands on edge 3; edges 7-12 are the back. Both fronts are what the route sees through the gaps either side
of the High Street frontage (walked: from the High Street the store sits back behind the old fire station, a brick wall and the
open market square). The pavilion's middle reads open ground in the DSM (the outline is followed all the same).

Heights from the EA 1 m LiDAR (ealing_survey.json and the DSM and DTM across the plan): the ground falls from 24.5 m OD on the
market side to 21.2 on the car-park side; the flat roof at 31.7-32.3 (ROOF 32.0); the car-park front rises to about 29.6 within a
metre of the wall and reaches the roof within about 2 m (a short slate skirt over a tall brick wall); the market fronts rise from
the canopy at about 27.6 (3.2 m over the square) to the roof over 3.5-4 m (the steep mansard). The survey's eaves (32.28, its 60th
percentile) is the flat roof, not an eave. The survey's top (37.79) is the turret's pyramid (37.1-37.6 in the DSM about 4.7 m inside
the middle of ring edge 6), so no TOP. The south pavilion's hip peaks at about 36.6, the entrance bay's pyramid at 34.3, a plant
enclosure near the bay at 34.6. Built by ealing_landmarks.py.
"""
import math

NAME = "acton-supermarket"
INSCRIPTIONS = [("SUPERMARKET", "owner's direction 2026-12-14: generic trade word on the fascia, no brand")]
PALETTE = {"acs-buff": "b8a074", "acs-slate": "4d5259", "acs-tile": "a94b35", "acs-green": "2c4a3c", "acs-roof": "7d8085",
           "acs-plant": "9a9fa3", "acs-shopglass": "5f7a8a", "acs-timber": "3b3430"}

ROOF = 32.0                        # m OD, the flat roof (DSM)
FRONTS = {"car": (29.6, 2.2), "market": (27.6, 3.8), "back": (31.4, .6)}   # each front's eave (m OD), its skirt's depth to ROOF
CAR_G, MKT_G, LANE_G = 21.25, 24.4, 21.6   # the car park's, the market square's and the lane's ground by the pavilion (DTM)
PLINTH = 24.3                      # the red-brick base course's top
BANDS = ((25.6, 25.85), (27.9, 28.1))   # red string courses
CLER = (28.3, 29.45)               # the white clerestory band under the car-park eaves
EXT = 4.0                          # the south pavilion's depth back into the store (the DSM's hip)
# the market square's ground 1 m out from ring edges 4-6, (x along the edge from its middle, m OD) from the DTM
GROUND = {4: ((-14.1, 23.9), (-8.1, 24.12), (-.1, 24.32), (9.9, 24.44), (18.3, 24.51)),
          5: ((-5.5, 24.5), (5.5, 24.4)),
          6: ((-12.0, 24.35), (.1, 24.25), (12.0, 24.61))}
LIFT = {4: 0.0, 5: .02, 6: .04}    # a few cm per market edge: their shopfronts never share a plane where they meet at a corner


def unit(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def meet(a, b, c, d):
    """Where the line through a and b meets the line through c and d."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = a, b, c, d
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return x1 + t * (x2 - x1), y1 + t * (y2 - y1)


def inset(ring, ds):
    """A counter-clockwise ring with edge i (ring[i] to ring[i + 1]) moved ds[i] metres inward (negative: outward); a vertex
    between (nearly) collinear edges moves along the mean normal."""
    n = len(ring)
    lines = []
    for i in range(n):
        tx, ty = unit(ring[i], ring[(i + 1) % n])
        lines.append(((ring[i][0] - ty * ds[i], ring[i][1] + tx * ds[i]), (tx, ty)))
    out = []
    for i in range(n):
        (px, py), (rx, ry) = lines[i - 1]
        (qx, qy), (sx, sy) = lines[i]
        den = rx * sy - ry * sx
        if abs(den) < .02:
            d0, d1 = ds[i - 1], ds[i]
            out.append((ring[i][0] - (ry * d0 + sy * d1) / 2, ring[i][1] + (rx * d0 + sx * d1) / 2))
        else:
            u = ((qx - px) * sy - (qy - py) * sx) / den
            out.append((px + rx * u, py + ry * u))
    return out


def plan(p):
    """The store's ring, each ring edge's front ("car", "market" or "back"), each vertex's eave, the car-park entrance bay and the
    south pavilion, from the survey outline v. The ring and its edges: 0 v0-v1 car park; 1 v1-v4 behind the entrance bay (v1-v4);
    2 v4-v5 car park, the fascia; 3 v5-q behind the pavilion (v5-v6-v7); 4 q-v8, 5 v8-v9 and 6 v9-v10 the market square; 7 v10-s7,
    8 s7-v11, 9 v11-v12, 10 v12-v13, 11 v13-s0 and 12 s0-v0 the back."""
    v = [tuple(q) for q in p["outline"]]
    q = meet(v[4], v[5], v[7], v[8])                       # the store's corner behind the pavilion
    ux, uy = unit(q, v[8])
    qd = (q[0] + EXT * ux, q[1] + EXT * uy)
    a = (v[5][0] + qd[0] - q[0], v[5][1] + qd[1] - q[1])
    pavilion = inset([a, v[6], v[7], qd], [0, 0, -.12, 0])  # its market face stands 0.12 proud of the store's
    bx, by = unit(v[2], v[1])
    cx, cy = unit(v[3], v[4])
    bay = [(v[1][0] + .5 * bx, v[1][1] + .5 * by), v[2], v[3], (v[4][0] + .5 * cx, v[4][1] + .5 * cy)]
    # the back's eave meets the fronts' over a skirt's depth, as the skirt turns the corner
    s7 = tuple(c + FRONTS["market"][1] * u for c, u in zip(v[10], unit(v[10], v[11])))
    s0 = tuple(c + FRONTS["car"][1] * u for c, u in zip(v[0], unit(v[0], v[13])))
    ring = [v[0], v[1], v[4], v[5], q, v[8], v[9], v[10], s7, v[11], v[12], v[13], s0]
    kinds = ["car"] * 4 + ["market"] * 3 + ["back"] * 6
    eaves = [FRONTS[k][0] for k in ["car"] * 4 + ["market"] * 4 + ["back"] * 5]
    return ring, kinds, eaves, bay, pavilion


def turns(ring):
    """Each vertex's turn: the cross product of its edges' directions (negative: reflex, about 0: straight)."""
    n = len(ring)
    out = []
    for i in range(n):
        (ax, ay), (bx, by) = unit(ring[i - 1], ring[i]), unit(ring[i], ring[(i + 1) % n])
        out.append(ax * by - ay * bx)
    return out


def build(p):
    from city_landmarks import box, interp, lathe, obox, prism, rod, slab_x, slab_y, solid
    from civic import opening, wall
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .25
    ring, kinds, eaves, bay, pav = plan(p)
    n = len(ring)
    turn = turns(ring)

    def ends(i, w):
        """Facade work along ring edge i: short of a convex corner, into the store at a reflex one, 2 cm short of a straight
        joint."""
        def d(t):
            return .15 if t < -.02 else -.02 if abs(t) <= .02 else -.1
        return -w / 2 - d(turn[i]), w / 2 + d(turn[(i + 1) % n])

    def bands(x0, x1, dz=0.0):
        for z0, z1 in BANDS:
            box(m, x0, x1, -.05, .03, z0 + dz, z1 + dz, "brick")

    def clerestory(x0, x1, dz=0.0, pitch=2.4, band=True):
        """The white clerestory panels between slate mullions (band False: the white is a ring round a bay)."""
        z0, z1 = CLER[0] + dz, CLER[1] + dz
        if band:
            box(m, x0, x1, -.04, .03, z0, z1, "white")
        k = max(1, round((x1 - x0) / pitch))
        for j in range(k + 1):
            u = x0 + .1 + (x1 - x0 - .2) * j / k
            box(m, u - .07, u + .07, -.09, -.02, z0 - .03, z1 + .03, "acs-slate")

    def lancets(x, z):
        """Two round-headed windows under a red-brick chevron."""
        for s in (-1, 1):
            opening(m, x + s * .55, 0, z, .7, 1.7, "glass", arch=2, trim="brick")
        for s in (-1, 1):
            rod(m, (x + s * 1.45, -.07, z + 1.35), (x, -.07, z + 2.15), .09, "brick")

    def gablet(x, eave, w, wall_h, apex, depth):
        """A small white gable breaking the slate skirt: a dark window, a dark timber tie beam across its foot of the gable
        (the Tudor-styled read of Geograph 2215416), its slate roof proud."""
        sec = [(x - w / 2, eave - .3), (x + w / 2, eave - .3), (x + w / 2, eave + wall_h), (x, eave + apex),
               (x - w / 2, eave + wall_h)]
        slab_y(m, sec, -.15, depth, "white")
        box(m, x - w * .3, x + w * .3, -.2, -.1, eave + .1, eave + wall_h - .05, "glass")
        box(m, x - w / 2 + .03, x + w / 2 - .03, -.22, -.12, eave + wall_h - .1, eave + wall_h + .06, "acs-timber")
        e = w / 2 + .25
        top = [(x - e, eave + wall_h - .15), (x, eave + apex + .15), (x + e, eave + wall_h - .15)]
        slab_y(m, top + [(u, z - .18) for u, z in reversed(top)], -.35, depth + .05, "acs-slate")

    def porch(x, w, g, h, apex, proj, back):
        """A dark-green steel A-frame entrance, glazed: front posts, rakes, ridge, eaves rails, transom, mullion."""
        sec = [(x - w / 2, g - .3), (x + w / 2, g - .3), (x + w / 2, g + h), (x, g + apex), (x - w / 2, g + h)]
        solid(m, [[(u, -proj, z) for u, z in sec], [(u, back, z) for u, z in sec]], "glass", True)
        f, r = -proj - .05, .07
        for s in (-1, 1):
            rod(m, (x + s * w / 2, f, g - .2), (x + s * w / 2, f, g + h), r, "acs-green")
            rod(m, (x + s * w / 2, f, g + h), (x, f, g + apex), r, "acs-green")
            rod(m, (x + s * w / 2, f, g + h), (x + s * w / 2, .05, g + h), r * .8, "acs-green")
        rod(m, (x, f, g + apex), (x, min(back, .05), g + apex), r * .8, "acs-green")
        rod(m, (x - w / 2, f, g + 2.45), (x + w / 2, f, g + 2.45), r * .7, "acs-green")
        rod(m, (x, f, g - .2), (x, f, g + 2.45), r * .7, "acs-green")

    def ribbon(xs, y0, y1, bottoms, tops, color, sheen=False):
        """A slab along the wall whose foot and head follow the given heights at each x."""
        solid(m, [[(x, y0, b), (x, y1, b), (x, y1, t), (x, y0, t)] for x, b, t in zip(xs, bottoms, tops)], color, sheen)

    # ---- the store: buff brick walls on the outline, the slate skirt to the flat roof, a red base course ----
    inner = inset(ring, [FRONTS[k][1] for k in kinds])
    m.profile([[(x, y, base) for x, y in ring], [(x, y, z) for (x, y), z in zip(ring, eaves)],
               [(x, y, ROOF) for x, y in inner]],
              ["acs-buff"] * (n + 1) + ["acs-slate"] * n + ["acs-roof"])
    # the base course: to PLINTH on the car park and the back; on the market fronts the square stands above it, so it stays low
    low = {i for i in range(n) if kinds[i - 1] == "market" and kinds[i] == "market"} | {4, 7}
    m.profile([[(x, y, base + .01) for x, y in inset(ring, [-.05] * n)],
               [(x, y, base + .3 if i in low else PLINTH) for i, (x, y) in enumerate(inset(ring, [-.05] * n))]], "brick")
    cx, cy = 30.5, .5                                       # the plant enclosure on the roof by the entrance bay (DSM 34.6)
    ex, ey = unit(ring[0], ring[1])
    obox(m, cx, cy, 2.75, 2.75, ROOF - .1, 34.6, math.atan2(ey, ex), "acs-plant")
    # a coping round the flat roof where the skirt meets it: each edge's a centimetre apart, so none shares a plane at a corner
    inner_turn = turns(inner)
    for i in range(n):
        with wall(m, inner[i], inner[(i + 1) % n]) as w:
            a = -.02 if abs(inner_turn[i]) <= .02 else .15
            b = -.02 if abs(inner_turn[(i + 1) % n]) <= .02 else .15
            box(m, -w / 2 - a, w / 2 + b, -.05, .25, ROOF - .1 + .01 * i, ROOF + .3 + .01 * i, "acs-plant")

    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if i in (1, 3):                                     # behind the entrance bay and the pavilion
            continue
        with wall(m, a, b) as w:
            x0, x1 = ends(i, w)
            if kinds[i] == "car":
                bands(x0, x1)
                clerestory(x0, x1)
                g = FRONTS["car"][0]
                xs = (-6.5, 0, 6.5) if i == 0 else (-13, -6.5, 0, 6.5, 13)
                for x in xs:
                    gablet(x, g, 2.4, 1.25, 2.25, 2.2)
                lights = (-7.5, -2.5, 2.5, 7.5) if i == 0 else range(-12, 13, 4)
                for x in lights:                            # the ground floor's shop windows
                    box(m, x - 1.3, x + 1.3, -.12, .03, CAR_G + .3, PLINTH - .4, "acs-shopglass", True)
                for x in ((-6.5, 6.5) if i == 0 else (-11.5, 11.5)):
                    lancets(x, 25.95)
                if i == 2:
                    # the fascia: the trade word on the brick between the string courses (Geograph 4059406)
                    inscription(m, "SUPERMARKET", 13.0, -.02, 26.62, "iron", font="sans", cap=1.0)
            elif kinds[i] == "market":
                lift = LIFT[i]
                gx, gz = [x for x, _ in GROUND[i]], [z for _, z in GROUND[i]]
                if i == 4:
                    x0 = -w / 2 + EXT + .15                          # clear of the pavilion
                runs = [(x0, x1)] if i != 6 else [(x0, 4.2), (9.8, x1)]
                for r0, r1 in runs:
                    # the low shopfront: a red stall riser on the square's ground, glass over it between buff piers, under a
                    # slate canopy with a fascia board
                    xs = [r0] + [x for x in gx if r0 + .3 < x < r1 - .3] + [r1]
                    gs = [interp(x, gx, gz) + lift for x in xs]
                    ribbon(xs, -.15, .04, [g - .3 for g in gs], [g + .45 for g in gs], "brick")
                    ribbon([xs[0] + .02] + xs[1:-1] + [xs[-1] - .02], -.12, .03, [g + .42 for g in gs], [27.05 + lift] * len(xs),
                           "acs-shopglass", True)
                    k = max(1, round((r1 - r0) / 3.6))
                    for j in range(k + 1):
                        u = r0 + .3 + (r1 - r0 - .6) * j / k
                        box(m, u - .25, u + .25, -.2, .06, min(gz) - .4, 27.1 + lift, "acs-buff")
                    slab_x(m, [(.05, 27.78), (-1.65, 27.3), (-1.65, 27.1), (.05, 27.55)], r0, r1, "acs-slate")
                    box(m, r0 + .03, r1 - .03, -1.72, -1.56, 26.45 + lift, 27.25 + lift, "acs-slate")
                if i == 4:
                    # the fascia word on a board at the foot of the mansard, over the canopy (Geograph 2215416)
                    box(m, -4.3, 4.3, -.32, .6, 27.6, 28.75, "acs-slate")
                    inscription(m, "SUPERMARKET", 8.2, -.32, 28.2, "white", font="sans", cap=.72)
                xs = {4: (-10, 9, 15), 5: (0,), 6: (-7.5,)}[i]
                for x in xs:
                    gablet(x, FRONTS["market"][0], 2.6, 1.5, 2.6, 2.5)
                if i == 6:
                    # the turret over the square: brick shaft, red band, white clerestory, slate eaves, red-tiled pyramid
                    tx, ty, h = .8, 3.6, 2.9
                    box(m, tx - h, tx + h, ty - h, ty + h, base + .06, 33.0, "acs-buff")
                    box(m, tx - h - .04, tx + h + .04, ty - h - .04, ty + h + .04, 31.3, 31.55, "brick")
                    box(m, tx - h - .03, tx + h + .03, ty - h - .03, ty + h + .03, 32.95, 34.0, "white")
                    for j in range(3):
                        u = -h + .1 + (2 * h - .2) * j / 2
                        box(m, tx + u - .07, tx + u + .07, ty - h - .09, ty - h, 32.92, 34.03, "acs-slate")
                        for s in (-1, 1):
                            box(m, tx + s * (h + .09) - .045, tx + s * (h + .09) + .045, ty + u - .07, ty + u + .07,
                                32.92, 34.03, "acs-slate")
                    box(m, tx - h - .45, tx + h + .45, ty - h - .45, ty + h + .45, 33.95, 34.15, "acs-slate")
                    lathe(m, tx, ty, [(34.1, (h + .5) * math.sqrt(2)), (37.6, .1)], "acs-tile", 4)
                    porch(7.0, 5.2, MKT_G, 3.3, 6.5, 1.8, 3.0)          # the main entrance from the square
            else:
                bands(x0, x1)

    def block(ring4, dz):
        """A bay or pavilion's buff brick body with its own base course, string courses and white clerestory ring (dz keeps
        its horizontal faces off the store's)."""
        prism(m, ring4, base + .02 + dz, FRONTS["car"][0], "acs-buff")
        prism(m, inset(ring4, [-.05] * 4), base + .03 + dz, PLINTH + dz, "brick")
        for z0, z1 in BANDS:
            prism(m, inset(ring4, [-.05] * 4), z0 + dz, z1 + dz, "brick")
        prism(m, inset(ring4, [-.04] * 4), CLER[0] + dz, CLER[1] + dz, "white")

    eave = FRONTS["car"][0]

    # ---- the car-park entrance bay: a red-tiled pyramid, a green glazed porch ----
    dz = .02
    block(bay, dz)
    mx, my = sum(x for x, _ in bay) / 4, sum(y for _, y in bay) / 4
    rim = inset(bay, [-.4] * 4)
    tip = [(mx + .03 * (x - mx), my + .03 * (y - my)) for x, y in rim]
    m.profile([[(x, y, eave - .05) for x, y in rim], [(x, y, eave + .2) for x, y in rim],
               [(x, y, 34.4) for x, y in tip]], ["acs-slate"] * 5 + ["acs-tile"] * 5)
    for i, (a, b) in enumerate(zip(bay[:3], bay[1:])):
        with wall(m, a, b) as w:
            clerestory(-w / 2 + .1, w / 2 - .1, dz, 2.2, band=False)
            if i == 1:
                porch(0, 4.2, CAR_G, 2.9, 4.5, 2.4, .3)
                lancets(0, 25.97)

    # ---- the south pavilion by the lane: a tall hipped slate roof with red ridges, a green porch ----
    dz = .04
    block(pav, dz)
    rim = inset(pav, [-.4] * 4)
    ux, uy = unit(pav[0], pav[1])
    vx, vy = unit(pav[1], pav[2])
    mx, my = sum(x for x, _ in pav) / 4, sum(y for _, y in pav) / 4
    half = (math.dist(pav[0], pav[1]) - math.dist(pav[1], pav[2])) / 2
    ridge = [(mx + su * half * ux + sv * .06 * vx, my + su * half * uy + sv * .06 * vy)
             for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.profile([[(x, y, eave - .05) for x, y in rim], [(x, y, eave + .2) for x, y in rim],
               [(x, y, 36.2) for x, y in ridge]], "acs-slate")
    rod(m, (*ridge[0], 36.25), (*ridge[1], 36.25), .1, "brick")
    for (ex, ey), (rx, ry) in zip(rim, ridge):
        rod(m, (ex, ey, eave + .28), (rx, ry, 36.25), .09, "brick")
    v5 = tuple(p["outline"][5])
    for a, b, k in ((v5, pav[1], 0), (pav[1], pav[2], 1), (pav[2], pav[3], 2)):
        with wall(m, a, b) as w:
            clerestory(-w / 2 + .1, w / 2 - .1, dz, 2.2, band=False)
            if k == 1:
                lancets(-2.0, 25.99)
                porch(1.9, 3.4, LANE_G, 2.8, 4.2, 2.2, .3)
            elif k == 2:
                lancets(0, 25.99)
    return m
