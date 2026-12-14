"""The Parish Church of Christ the Saviour, New Broadway, Ealing (Grade II*, Historic England list entry 1079392; OSM osm-89702384).

The list entry: built 1852 to Sir George Gilbert Scott's design (as Christ Church; G. F. Bodley's additions and redecoration came
later, c1906), Kentish rag with Bath stone dressings, a west tower and spire, Early English with geometric tracery, a five-bay nave;
restored after bomb damage. Look-only photographs (not traced, not measured): Wikimedia Commons "Christ the Saviour, Ealing Broadway"
(geograph 1759006, the south side from the Broadway, and 1759007, from the south-east; John Salmon, CC BY-SA 2.0) and "Southwest View of
Church of Christ the Saviour, Ealing Broadway (05)" (Doyle of London, CC BY-SA 4.0). They show the square west tower with paired angle
buttresses stepping in at each stage, the west door under a three-light geometric window, a small lancet to the ringing stage, paired
louvred belfry lancets on every face, a clock over them (south and east), corner pinnacles round the foot of a tall octagonal
needle spire with one tier of gabled lucarnes and a vane; the nave's steep slate roof over a clerestory and lean-to aisles, pinnacles
on the clerestory buttresses, the gabled south porch towards the Broadway, the lower chancel with its great east window between pinnacled
buttresses, and the nave's east gable and cross over the chancel roof.

Heights from ealing_survey.json and the EA 1 m DSM read across the plan (built in the church's own frame: s east along the nave,
t across it, +t south; OSM's walls are squared to it): the tower's top 25 m over the ground with pinnacle cells to 29-30; the spire's
axis at s -16.6, t 1.4 (the DSM's 47.7 m cell) and its faces falling about 8 m per metre out; the nave's eaves 12.0 and ridge 17.4;
the lean-to aisles 8.3 at the nave wall to 5.4 at their walls; the chancel's eaves 9.6 and ridge 15.2; the north annexe flat at 3.4;
the south porch's ridge 5.6. Built by ealing_landmarks.py.
"""
import json
import math
from pathlib import Path

NAME = "christ-the-saviour-ealing"
INSCRIPTIONS = []   # the list entry cites no inscription; the clock dials carry no numerals
# The DSM's highest cell (78.97 m OD, 47.7 m over the ground) lies within half a metre of the needle's axis, where the spire's faces
# fall about 8 m per metre: the stone tip stands near 48.6 m (the photographs: the spire as tall again as the 25 m tower), and the
# vane the 1 m cells miss rises 1.4 m over it.
PALETTE = {"cts-rag": "958a73", "cts-bath": "d9cba8", "cts-slate": "6f7277"}   # the rag darker and warmer than its Bath dressings

RAG, BATH, SLATE = "cts-rag", "cts-bath", "cts-slate"
# Heights over the ground (p["ground"])
NAVE_EAVE, NAVE_RIDGE = 12.0, 17.4
CHANCEL_EAVE, CHANCEL_RIDGE = 9.6, 15.2
AISLE_HI, AISLE_LO = 8.35, 5.4           # the lean-to aisles at the nave wall and at their own walls
TOWER_TOP, TIP, VANE = 25.0, 48.6, 50.0  # the tower's cornice, the spire's stone tip, the vane's top
SC, TC, HALF = -17.1, 1.2, 3.4           # the tower's centre (s, t) and half its width
SPIRE = 2.85                              # the spire's half width across the flats at its foot
DIVISIONS = (-12.0, -7.0, -2.0, 3.0, 8.0)  # the bay divisions (s): the west bay behind the tower, four bays clear of it
BAYS = (-13.5, -9.5, -4.5, 0.5, 5.5)
GROUND = json.loads((Path(__file__).with_name("ealing_survey.json")).read_text(encoding="utf-8"))[NAME]["ground"]
TOP = (GROUND + VANE, "the 1 m DSM catches the needle spire about 0.9 m under its tip and misses the 1.4 m vane over it")


def build(p):
    from civic import opening, wall
    from city_landmarks import pointed, rod, solid
    from _barnes_sun_inn_barnes import offset   # mitred outline offset (its lines meet at every corner, convex or not)
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    ring = [tuple(q) for q in p["outline"]]
    o = ring[3]
    length = math.dist(ring[3], ring[4])
    d = ((ring[4][0] - o[0]) / length, (ring[4][1] - o[1]) / length)   # s: east, along the south aisle's wall
    n = (d[1], -d[0])                                         # t: across, toward the south

    def uv(q):
        return (q[0] * d[0] + q[1] * d[1], q[0] * n[0] + q[1] * n[1])

    def P(s, t):
        return (s * d[0] + t * n[0], s * d[1] + t * n[1])

    def quad(s0, s1, t0, t1, z0, z1, c):
        solid(m, [[(*P(s, t), z) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))] for z in (z0, z1)], c)

    def run_s(section, s0, s1, c):
        """A (t, z) section run along s from s0 to s1."""
        solid(m, [[(*P(s, t), z) for t, z in section] for s in (s0, s1)], c)

    def run_t(section, t0, t1, c):
        """An (s, z) section run along t from t0 to t1."""
        solid(m, [[(*P(s, t), z) for s, z in section] for t in (t0, t1)], c)

    def face(s, t, ds, dt, hw=1.0):
        """wall()'s ends for a face through (s, t) looking out along (ds, dt): its local x runs along the face, -y outward."""
        ox, oy = ds * d[0] + dt * n[0], ds * d[1] + dt * n[1]
        c, k = -oy, ox
        x, y = P(s, t)
        return (x - hw * c, y - hw * k), (x + hw * c, y + hw * k)

    def oct_ring(sc, tc, z, r):
        """An octagon about (sc, tc) at z, r across its flats' half, its flats square to s and t."""
        R = r / math.cos(math.pi / 8)
        return [(*P(sc + R * math.cos(math.pi / 8 + k * math.pi / 4), tc + R * math.sin(math.pi / 8 + k * math.pi / 4)), z)
                for k in range(8)]

    def pointed_opening(x, z, width, h, color):
        """civic.opening's projected surround and recessed face (wall coordinates) under a two-centred pointed head."""
        r = width / 2

        def course(dd, depth):
            a, za = r - dd, z + h - dd
            zs = za - 1.3 * a
            pts = [(x - a, z + dd), (x + a, z + dd), (x + a, zs)] + pointed(x - a, x + a, zs, za, 4)[::-1] + [(x - a, zs)]
            return [(u, -depth, v) for u, v in pts]
        rings = [course(0, -.09), course(0, .14), course(min(.16, r * .19), .055)]
        m.profile(rings, [BATH] * (2 * len(rings[0]) + 1) + [color])

    def window(x, z, w, h, lights=2, color="window-dark"):
        """A traceried window in wall coordinates: the pointed opening, its mullions and a roundel in the head."""
        pointed_opening(x, z, w, h, color)
        for k in range(1, lights):
            u = x - w / 2 + w * k / lights
            m.box(u, -.09, z + .1, .09, .07, h - w * .62 - .1, BATH)
        if lights > 2:
            rod(m, (x, -.02, z + h - w * .42), (x, -.1, z + h - w * .42), w * .2, BATH, 8)

    def pinnacle(s, t, z0, z1, top, half=.3):
        """A square pinnacle shaft with a moulded head and a steep pyramid cap."""
        quad(s - half, s + half, t - half, t + half, z0, z1, BATH)
        quad(s - half - .07, s + half + .07, t - half - .07, t + half + .07, z1 - .02, z1 + .18, BATH)
        solid(m, [[(*P(s + a, t + b), z) for a, b in ((-q, -q), (q, -q), (q, q), (-q, q))] for z, q in
                  ((z1 + .16, half + .02), (top, .02))], BATH)

    def gabled_roof(along, a0, a1, b0, b1, eave, ridge, oh=.35, end=-.06):
        """A slate roof's two slopes over a rectangle, the ridge along s (or t) from a0 to a1, the eaves at b0 and b1; the gable
        triangle under it in rag, 2 cm inside the rectangle's sides and 2 cm proud of its ends; the slopes stop 6 cm inside the ends,
        in the copings."""
        run = run_s if along == "s" else run_t
        mid = (b0 + b1) / 2
        run([(b0 + .02, eave - .4), (b1 - .02, eave - .4), (b1 - .02, eave), (mid, ridge - .05), (b0 + .02, eave)], a0 - .02, a1 + .02,
            RAG)
        for b in (b0, b1):
            sg = 1 if b > mid else -1
            k = (ridge - eave) / abs(b - mid)
            low = (b + sg * oh, eave - .05 - oh * k)
            q = .02 * (sg > 0)
            run([low, (mid, ridge - .1 - q), (mid, ridge + .13 + q), (low[0], low[1] + .23)], a0 - end, a1 + end, SLATE)

    def coping(along, at, b0, b1, eave, ridge, out):
        """A gable's stone coping standing over the roof at the end a = at (out: +-1, the gable's outward side)."""
        mid = (b0 + b1) / 2
        sec = [(b0 - .14, eave - .1), (mid, ridge - .1), (b1 + .14, eave - .1), (b1 + .14, eave + .35), (mid, ridge + .32),
               (b0 - .14, eave + .35)]
        (run_s if along == "s" else run_t)(sec, at - .25 * out, at + .12 * out, BATH)

    def cross(s, t, z, along_s=True):
        """A stone cross on a gable's apex, its arms across the gable."""
        quad(s - .09, s + .09, t - .09, t + .09, z - .2, z + 1.2, BATH)
        if along_s:
            quad(s - .08, s + .08, t - .4, t + .4, z + .6, z + .78, BATH)
        else:
            quad(s - .4, s + .4, t - .08, t + .08, z + .6, z + .78, BATH)

    # ---- the plinth: OSM's whole outline, 5 cm proud of every wall on it ------------------------------------------------------
    grown = offset(ring, [-.05] * len(ring))
    solid(m, [[(x, y, z) for x, y in grown] for z in (base - .08, g + .4)], "stone-dark")

    # The plan, read from the outline
    s_nw, t_n = uv(ring[14])          # the north aisle's west end and wall
    s_sw, t_s = uv(ring[19])[0], uv(ring[4])[1]
    s_ne = uv(ring[9])[0]             # the north chapel's east end
    s_se = uv(ring[4])[0]             # the south aisle's east end
    s_e = uv(ring[6])[0]              # the chancel's east gable
    t_cn, t_cs = uv(ring[7])[1] + .1, uv(ring[5])[1]   # the chancel's walls (north 10 cm in, clear of the nave's)
    t_nn, t_ns = -3.5, 5.0            # the nave's walls (DSM: its eaves step at t -3.5 and 5.0)
    s_nave0, s_nave1 = -14.9, 8.6

    # ---- the aisles: lean-to roofs from the clerestory down to their walls -----------------------------------------------------
    slope_n = (AISLE_HI - AISLE_LO) / (t_cn + .05 - t_n)
    run_s([(t_n, base + .02), (t_cn + .05, base + .02), (t_cn + .05, g + AISLE_HI), (t_n, g + AISLE_LO)], s_nw, s_ne, RAG)
    run_s([(t_n - .32, g + AISLE_LO - .1 - .32 * slope_n), (t_nn + .02, g + AISLE_HI - .1 - (t_cn + .05 - t_nn - .02) * slope_n),
           (t_nn + .02, g + AISLE_HI + .25 - (t_cn + .05 - t_nn - .02) * slope_n), (t_n - .32, g + AISLE_LO + .25 - .32 * slope_n)],
          s_nw - .2, s_ne + .2, SLATE)
    slope_s = (AISLE_HI - AISLE_LO) / (t_s - (t_cs - .06))
    run_s([(t_s, base + .02), (t_cs - .06, base + .02), (t_cs - .06, g + AISLE_HI), (t_s, g + AISLE_LO)], s_sw, s_se, RAG)
    run_s([(t_s + .32, g + AISLE_LO - .1 - .32 * slope_s), (t_ns - .02, g + AISLE_HI - .1 - (t_ns - .02 - t_cs + .06) * slope_s),
           (t_ns - .02, g + AISLE_HI + .25 - (t_ns - .02 - t_cs + .06) * slope_s), (t_s + .32, g + AISLE_LO + .25 - .32 * slope_s)],
          s_sw - .2, s_se + .2, SLATE)
    for t, out in ((t_n, -1), (t_s, 1)):   # aisle buttresses at the bay divisions, clear of the porch and the annexe
        for s in DIVISIONS + (13.0,):
            if (out < 0 and 2.0 < s < 8.2) or (out > 0 and -11.2 < s < -5.1) or s > (s_ne if out < 0 else s_se) - .5:
                continue
            sec = [(0, base + .05), (.7, base + .05), (.7, g + 2.6), (.42, g + 3.1), (.42, g + 4.4), (-.1, g + 5.3), (-.1, base + .05)]
            run_s([(t + out * a, z) for a, z in sec], s - .28, s + .28, RAG)
    for s in BAYS + (11.0, 16.0):           # the aisle and chapel windows
        for t, out, s_end in ((t_n, -1, s_ne), (t_s, 1, s_se)):
            if s > s_end - 1.2 or (out < 0 and 2.0 < s < 8.2) or (out > 0 and -11.2 < s < -5.1):
                continue
            a, b = face(s, t, 0, out)
            with wall(m, a, b):
                window(0, g + 1.5, 1.4, 2.9)
    for s, t, ds in ((s_nw, (t_n + t_nn) / 2, -1), (s_sw, (t_s + t_ns) / 2, -1), (s_ne, (t_n + t_cn) / 2, 1),
                     (s_se, (t_s + t_cs) / 2, 1)):   # a lancet in each aisle end
        a, b = face(s, t, ds, 0)
        with wall(m, a, b):
            window(0, g + 1.6, .9, 3.0, lights=1)

    # ---- the nave: clerestory walls, the steep slate roof, the east gable's coping, cross and corner pinnacles -----------------
    quad(s_nave0, s_nave1, t_nn, t_ns, base + .08, g + NAVE_EAVE, RAG)
    quad(s_nave0 + .02, s_nave1 - .02, t_nn - .12, t_ns + .12, g + NAVE_EAVE - .45, g + NAVE_EAVE - .2, BATH)   # eaves course
    gabled_roof("s", s_nave0, s_nave1, t_nn, t_ns, g + NAVE_EAVE, g + NAVE_RIDGE)
    coping("s", s_nave1, t_nn, t_ns, g + NAVE_EAVE, g + NAVE_RIDGE, 1)
    coping("s", s_nave0, t_nn, t_ns, g + NAVE_EAVE, g + NAVE_RIDGE, -1)
    cross(s_nave1 - .06, (t_nn + t_ns) / 2, g + NAVE_RIDGE + .3)
    for t in (t_nn - .15, t_ns + .15):
        pinnacle(s_nave1 - .1, t, g + NAVE_EAVE - .6, g + NAVE_EAVE + 1.2, g + NAVE_EAVE + 3.0, half=.28)
    for s in BAYS[1:]:                      # the clerestory: a two-light window in each bay over the aisle roofs
        for t, out in ((t_nn, -1), (t_ns, 1)):
            a, b = face(s, t, 0, out)
            with wall(m, a, b):
                window(0, g + AISLE_HI + .55, 1.3, 2.45)
    for s in DIVISIONS[:4]:                 # the clerestory buttresses' pinnacles, standing on the aisle roofs
        for t, out in ((t_nn, -1), (t_ns, 1)):
            tc = t + out * .5
            lo, hi = (tc - .26, t + .1) if out < 0 else (t - .1, tc + .26)
            quad(s - .26, s + .26, lo, hi, g + AISLE_HI - 1.5, g + NAVE_EAVE - 1.6, RAG)
            pinnacle(s, tc, g + NAVE_EAVE - 1.65, g + NAVE_EAVE - .9, g + NAVE_EAVE + .6, half=.24)

    # ---- the chancel: lower roof, the great east window between pinnacled buttresses ----------------------------------------------
    quad(s_nave1 - .2, s_e, t_cn, t_cs, base + .1, g + CHANCEL_EAVE, RAG)
    gabled_roof("s", s_nave1 - .2, s_e, t_cn, t_cs, g + CHANCEL_EAVE, g + CHANCEL_RIDGE)
    coping("s", s_e, t_cn, t_cs, g + CHANCEL_EAVE, g + CHANCEL_RIDGE, 1)
    cross(s_e - .06, (t_cn + t_cs) / 2, g + CHANCEL_RIDGE + .3)
    tm = (t_cn + t_cs) / 2
    a, b = face(s_e, tm, 1, 0)
    with wall(m, a, b):
        window(0, g + 2.6, 4.2, 9.6, lights=5)
    for t, out in ((t_cn, -1), (t_cs, 1)):   # the east corners: stepped buttresses carrying pinnacles
        sec = [(0, base + .04), (.85, base + .04), (.85, g + 4.0), (.6, g + 4.6), (.6, g + 8.2), (.4, g + 8.6), (.4, g + 9.5),
               (-.1, g + 9.5), (-.1, base + .04)]
        run_s([(t + out * a_, z) for a_, z in sec], s_e - 1.0, s_e - .02, RAG)
        run_t([(s_e + a_, z - .03 * (z < g)) for a_, z in sec], *((t + .02, t + .98) if out < 0 else (t - .98, t - .02)), RAG)
        pinnacle(s_e + .08, t + out * .08, g + 9.4, g + 11.4, g + 13.9, half=.38)
    a, b = face(s_e - 2.3, t_cs, 0, 1)
    with wall(m, a, b):
        window(0, g + 3.0, 1.5, 4.9)

    # ---- the porches and the annexe --------------------------------------------------------------------------------------------
    sp0, sp1 = uv(ring[0])[0], uv(ring[2])[0]   # the south porch, gabled to the south
    tp1 = uv(ring[1])[1]
    quad(sp0, sp1, t_s - .2, tp1, base + .11, g + 3.2, RAG)
    gabled_roof("t", t_s - .3, tp1, sp0, sp1, g + 3.2, g + 5.6, oh=.25)
    coping("t", tp1, sp0, sp1, g + 3.2, g + 5.6, 1)
    cross((sp0 + sp1) / 2, tp1 - .06, g + 5.9, along_s=False)
    a, b = face((sp0 + sp1) / 2, tp1, 0, 1)
    with wall(m, a, b):
        pointed_opening(0, g, 1.7, 3.0, "wood-dark")
    for s in (sp0 - .1, sp1 + .1):                # its corner buttresses rising into pinnacles (geograph 1759006)
        pinnacle(s, tp1 - .12, base + .13, g + 3.6, g + 5.3, half=.24)
    sa0, sa1, ta = uv(ring[13])[0], uv(ring[10])[0], uv(ring[12])[1]   # the low flat-roofed annexe (DSM 3.4)
    quad(sa0, sa1, ta, t_n + .2, base + .12, g + 3.2, RAG)
    quad(sa0 - .06, sa1 + .06, ta - .06, t_n + .1, g + 3.15, g + 3.45, BATH)
    quad(sa0 + .3, sa1 - .3, ta + .3, t_n - .2, g + 3.3, g + 3.48, "lead")
    for s in (sa0 + 1.4, sa1 - 1.4):
        a, b = face(s, ta, 0, -1)
        with wall(m, a, b):
            opening(m, 0, 0, g + 1.0, 1.0, 1.6, "window-dark", trim=BATH)

    # ---- the tower: three stages, paired angle buttresses, the west door and window, belfry lancets, clocks ---------------------
    s0, s1, t0, t1 = SC - HALF, SC + HALF, TC - HALF, TC + HALF
    quad(s0, s1, t0, t1, base, g + TOWER_TOP - .3, RAG)
    for z in (10.5, 16.5):
        quad(s0 - .1, s1 + .1, t0 - .1, t1 + .1, g + z, g + z + .25, BATH)
    quad(s0 - .18, s1 + .18, t0 - .18, t1 + .18, g + TOWER_TOP - .5, g + TOWER_TOP, BATH)   # the cornice
    sec = [(-.1, base + .03), (1.1, base + .03), (1.1, g + 7.6), (.8, g + 8.4), (.8, g + 14.8), (.5, g + 15.6), (.5, g + 22.6),
           (-.1, g + 23.6)]
    for t, out in ((t0, -1), (t1, 1)):         # the west corners' buttresses; the east corners stand inside the nave
        run_s([(t + out * a_, z) for a_, z in sec], s0 + .02, s0 + 1.0, RAG)
        run_t([(s0 - a_, z + .03 * (z < g)) for a_, z in sec], *((t + .02, t + 1.0) if out < 0 else (t - 1.0, t - .02)), RAG)
    for t, out in ((t0, -1), (t1, 1)):         # the east corners above the nave's roof
        run_s([(t + out * a_, z) for a_, z in [(-.1, g + 16.0), (.5, g + 16.6), (.5, g + 22.6), (-.1, g + 23.6)]], s1 - 1.0,
              s1 - .02, RAG)
    for (s, t) in ((s0, t0), (s0, t1), (s1, t0), (s1, t1)):   # the corner pinnacles round the spire's foot
        pinnacle(s, t, g + TOWER_TOP - .1, g + TOWER_TOP + 1.6, g + 29.7, half=.5)

    faces = {"w": (s0, TC, -1, 0), "n": (SC, t0, 0, -1), "s": (SC, t1, 0, 1), "e": (s1, TC, 1, 0)}
    for key, (s, t, ds, dt) in faces.items():
        a, b = face(s, t, ds, dt)
        with wall(m, a, b):
            for x in (-.66, .66):              # the belfry: tall paired louvred lancets under one pointed hood mould
                pointed_opening(x, g + 16.95, .9, 5.55, "soot")
                for k in range(1, 10):
                    m.box(x, -.08, g + 16.95 + k * .5, .78, .06, .05, "stone-dark")
            m.box(0, -.04, g + 16.85, .32, .12, 5.0, BATH)
            zs = g + 21.6                      # the hood: a pointed band over the pair, dropping to short label stops
            outer = [(-1.34, zs - .6), (-1.34, zs)] + pointed(-1.34, 1.34, zs, zs + 1.46, 6) + [(1.34, zs), (1.34, zs - .6)]
            inner = [(1.2, zs - .6), (1.2, zs)] + pointed(-1.2, 1.2, zs, zs + 1.3, 6)[::-1] + [(-1.2, zs), (-1.2, zs - .6)]
            solid(m, [[(x, y, z) for x, z in outer + inner] for y in (.03, -.15)], BATH)
            if key != "e":                     # a lancet to the ringing stage
                pointed_opening(0, g + 12.4, .55, 2.6, "window-dark")
            if key in "se":                    # the clocks seen in the photographs, no numerals
                zc = g + 23.75
                rod(m, (0, .08, zc), (0, -.1, zc), .68, BATH, 16)
                rod(m, (0, .05, zc), (0, -.16, zc), .58, "ink", 16)
                for i in range(12):
                    q = i * math.pi / 6
                    m.box(.48 * math.sin(q), -.175, zc + .48 * math.cos(q) - .05, .05, .04, .1, "gold")
                rod(m, (0, -.18, zc), (.1, -.18, zc + .28), .025, "gold")
                rod(m, (0, -.18, zc), (-.33, -.18, zc + .1), .022, "gold")
            if key == "w":                     # the west door and the three-light window over it
                pointed_opening(0, g, 1.9, 4.0, "wood-dark")
                window(0, g + 4.9, 2.8, 5.3, lights=3)

    # ---- the needle spire: octagonal, two bands, four gabled lucarnes, the vane --------------------------------------------------
    rz = lambda z: SPIRE * (TIP - z) / (TIP - TOWER_TOP)
    levels = [(TOWER_TOP - .1, SPIRE + .01)]
    for zb in (31.5, 38.5):
        r = rz(zb)
        levels += [(zb, r), (zb, r + .07), (zb + .25, r + .07 - .025), (zb + .25, rz(zb + .25))]
    levels.append((TIP, .04))
    solid(m, [oct_ring(SC, TC, g + z, r) for z, r in levels], BATH)

    for cs, ct in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        def lu(u, v, z):
            return (*P(SC + u * cs - v * ct, TC + u * ct + v * cs), g + z)
        front, back = rz(27.2) + .35, rz(30.2) - .3
        solid(m, [[lu(u, v, z) for v, z in ((-.7, 27.2), (.7, 27.2), (.7, 29.9), (-.7, 29.9))] for u in (back, front)], BATH)
        solid(m, [[lu(u, v, z) for v, z in ((-.85, 29.8), (.85, 29.8), (0, 31.5))] for u in (back - .2, front + .1)], BATH)
        for v in (-.3, .3):                    # its two lights, dark panels 2 cm proud of its face
            pts = [(v - .2, 27.65), (v + .2, 27.65), (v + .2, 29.1), (v, 29.45), (v - .2, 29.1)]
            solid(m, [[lu(u, a_, z) for a_, z in pts] for u in (front - .02, front + .02)], "soot")
    vx, vy = P(SC, TC)
    rod(m, (vx, vy, g + TIP - .3), (vx, vy, g + VANE), .04, "iron", 6)
    m.beam((vx, vy, g + VANE - .9), (vx, vy, g + VANE - .75), .14, "gold", 8)
    ax, ay = P(SC + .55, TC)
    bx, by = P(SC - .45, TC)
    rod(m, (bx, by, g + VANE - .45), (ax, ay, g + VANE - .45), .03, "iron")
    solid(m, [[(*P(SC - .5 + a_, TC + w), g + VANE + z) for a_, z in ((0, -.6), (.22, -.6), (.22, -.3), (0, -.3))]
              for w in (-.015, .015)], "iron")   # the vane's tail
    return m
