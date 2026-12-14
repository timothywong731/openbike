"""Victoria Coach Station, 164 Buckingham Palace Road at Elizabeth Street (Grade II, Historic England list entry 1418262; OSM
osm-742341354, the departures building).

The list entry: 1931-2 by Wallis, Gilbert and Partners for London Coastal Coaches; a steel frame faced in concrete, now painted,
with brick on the rear elevations. An L on the corner of Buckingham Palace Road and Elizabeth Street: five storeys and a set-back
attic, the ground storey taller with a mezzanine; Art Deco with neo-Egyptian touches. The corner entrance tower is "one of
London's most distinctive Art Deco landmarks": bold stepped and fluted detailing, triple full-height central bays and triglyph
parapets. Both ranges curve where they meet the tower, and the Buckingham Palace Road range curves again at its end. The long
ranges are banded by projecting fluted bands between the storeys; the ground storey has large transomed windows under a fluted
mezzanine. The Elizabeth Street range carries the eight bays of the former lounge and restaurant (vertical three-light windows)
and the coach exit to their right between stepped pilasters; the south-end entrance of the Buckingham Palace Road range has curved
shoulders and a chevron frieze. The corner entrance was rebuilt plainly in the 1950s; behind the Elizabeth Street range a
full-length louvred, hipped, glazed canopy on steel trusses covers the departures yard. The 1963 extension further down Buckingham
Palace Road (No. 172) is excluded from the listing; it is modelled in the same banded manner, plainer, because the rider sees it
as one front. The opening-era green and black faience and red lettering no longer survive (list entry), so nothing is lettered.

Look-only photographs (not traced or measured): Wikimedia Commons "Victoria Coach Station.jpg" (27 October 2010, CC BY 2.0) and
"Victoria Coach Station (London, UK).jpg" (Lreis, 25 December 2016, CC BY-SA 4.0): the off-white rendered fronts, the window
rows between projecting bands wrapping round the curved ends, the tower's three window columns with fluted spandrels between
piers, its stepped shoulders with single narrow windows, the plain top with a row of small square triglyph openings, and the
flat entrance canopy at its foot.
Heights from chelsea_bridge_palace_survey.json and the EA 1 m DSM read in the survey frame: the ranges' roofs are flat at 29.3 m
OD (the 1932 building) and 30.1 m (the extension), the corner tower at 34.7 with its top (the survey's 36.22) over the back of the
tower, a plant room on the extension at 34 and a stair head on the 1932 range at 33; the glazed canopy rises from about 13 to 17
m and the rear block and the yard wing stand at about 14-15 m. The survey's eaves (16.47) is a percentile over the canopy, not a
cornice. No operator name or logo anywhere. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "victoria-coach-station"
INSCRIPTIONS = []   # the original faience lettering is gone (list entry); the operator's signs are never lettered
PALETTE = {"coach-render": "e6e1d3", "coach-shade": "c9c3b3", "coach-frame": "3d4247", "coach-plinth": "2e3a33",
           "coach-canopy": "8d9fa8", "coach-brick": "7d5a4a",
           "coach-recess": "8e8a81"}

PODIUM = 11.9                       # metres OD: the top of the ground storey and mezzanine
FLOORS = (11.9, 15.2, 18.5, 21.8)   # the four banded storeys above it
CORNICE = 25.1                      # the main cornice under the set-back attic
ROOF, EXT_ROOF = 29.3, 30.1         # the 1932 ranges' coping and the 1963 extension's (DSM)
TOWER, TOWER_TOP = 34.8, 36.2       # the tower's parapet and its lift room (the survey's top)
SHOULDER = 31.0                     # the tower's stepped shoulders
R = 3.0                             # radius of the ranges' curved ends


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def _unit(v):
    d = math.hypot(*v)
    return v[0] / d, v[1] / d


def _meet(p, d, q, e):
    """Where the line through p along d crosses the line through q along e."""
    den = d[0] * e[1] - d[1] * e[0]
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return p[0] + d[0] * t, p[1] + d[1] * t


def fillet(ring, i, r, n):
    """The ring with corner i rounded to radius r in n facets (an arc tangent to both edges)."""
    p, a, b = ring[i], ring[i - 1], ring[(i + 1) % len(ring)]
    d1, d2 = _unit(_sub(a, p)), _unit(_sub(b, p))
    half = math.acos(max(-1.0, min(1.0, d1[0] * d2[0] + d1[1] * d2[1]))) / 2
    t = r / math.tan(half)
    bis = _unit((d1[0] + d2[0], d1[1] + d2[1]))
    c = (p[0] + bis[0] * r / math.sin(half), p[1] + bis[1] * r / math.sin(half))
    t1, t2 = (p[0] + d1[0] * t, p[1] + d1[1] * t), (p[0] + d2[0] * t, p[1] + d2[1] * t)
    a1, a2 = math.atan2(t1[1] - c[1], t1[0] - c[0]), math.atan2(t2[1] - c[1], t2[0] - c[0])
    sweep = (a2 - a1 + math.pi) % math.tau - math.pi
    arc = [(c[0] + r * math.cos(a1 + sweep * k / n), c[1] + r * math.sin(a1 + sweep * k / n)) for k in range(n + 1)]
    return ring[:i] + arc + ring[i + 1:]


def convex(ring):
    """True when the ring turns left (counter-clockwise) at every corner."""
    return all((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0
               for a, b, c in zip(ring, ring[1:] + ring[:1], ring[2:] + ring[:2]))


def plan(p):
    """The plan in the survey frame: rings for every block and the tower's frame. Pure Python: checked without Blender."""
    V = [tuple(q) for q in p["outline"]]
    c = ((V[22][0] + V[0][0]) / 2, (V[22][1] + V[0][1]) / 2)          # the tower stands on the corner's chamfer V22-V0
    along = _unit(_sub(V[0], V[22]))                                    # tower local x: toward Elizabeth Street
    inward = (-along[1], along[0])                                      # tower local y: into the block
    T = lambda x, y: (c[0] + along[0] * x + inward[0] * y, c[1] + along[1] * x + inward[1] * y)
    back_b = (V[10], _unit(_sub(V[11], V[10])))                         # the back of the Buckingham Palace Road range
    back_e = (V[2], _unit(_sub(V[0], V[1])))                            # the back of the Elizabeth Street range
    kc = _meet(*back_b, *back_e)                                        # the L's inner corner, behind the tower
    r21 = _meet(V[21], (-back_b[1][1], back_b[1][0]), *back_b)          # the end of the 1932 range at the extension
    qb = _meet(V[22], _unit(_sub(V[21], V[22])), T(-5.0, 0), inward)    # the ranges' fronts at the tower's sides
    qe = _meet(V[0], _unit(_sub(V[1], V[0])), T(5.0, 0), inward)
    ring_b = fillet(fillet([kc, r21, V[21], qb], 3, R, 6), 2, 2.5, 4)  # the Buckingham Palace Road range above the podium
    ring_e = fillet([V[1], V[2], kc, qe], 3, R, 6)                      # the Elizabeth Street range
    ext = _sub(r21, (back_b[1][0] * 1.5, back_b[1][1] * 1.5))
    ring_x = [ext, V[19], V[20], V[21]]                                 # the 1963 extension, overlapping the 1932 range's end
    kc_in = (kc[0] - back_e[1][0] * -1.0, kc[1] - back_e[1][1] * -1.0)
    pods = [([kc, r21, V[21], V[22], V[0]], PODIUM),                    # the ground storey follows the outline exactly
            ([V[1], V[2], kc_in, V[0]], PODIUM - .03),
            ([ext, V[11], V[18], V[19], V[20], V[21]], PODIUM - .06)]
    nb = (back_e[1][1], -back_e[1][0])                                  # out of the Elizabeth Street range, into the yard
    into_e = lambda q, d: (q[0] - nb[0] * d, q[1] - nb[1] * d)
    z2 = _meet((0, V[10][1] + .4), (1, 0), *back_e)
    rear = [into_e(V[2], .4), *V[3:11], (V[10][0], V[10][1] + .4), into_e(z2, .4)]   # canopy and rear block: one plain mass
    stub = [(V[11][0], V[11][1] + .4), *V[12:18], (V[18][0], V[18][1] + .4)]          # the low wing into the yard
    canopy = [V[2], V[9], V[10], kc]
    return dict(V=V, T=T, along=along, inward=inward, kc=kc, ring_b=ring_b, ring_e=ring_e, ring_x=ring_x, pods=pods, rear=rear,
                stub=stub, canopy=canopy)


def ground(x):
    """The pavement in metres OD at frame x along Buckingham Palace Road (DTM: 6.6 at the corner to 4.5 at the far end)."""
    return max(4.4, min(6.55, 6.55 - .0185 * (x + 44)))


def build(p):
    from civic import opening, wall
    from city_landmarks import box, prism, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    base = p["ground_min"] - .25
    P = plan(p)
    V, T = P["V"], P["T"]
    off = lambda ring, d: offset(ring, [d] * len(ring))

    def in_tower(q):
        d = _sub(q, T(0, 0))
        lx, ly = d[0] * P["along"][0] + d[1] * P["along"][1], d[0] * P["inward"][0] + d[1] * P["inward"][1]
        return abs(lx) < 5.5 and -.7 < ly < 16.2

    def win(x, z, w, h, color="glass", y=0.0):
        opening(m, x, y, z, w, h, color, trim="coach-frame")

    def row(L, z, w, h, pitch, margin=1.0, y=0.0):
        n = int((L - 2 * margin - w) // pitch) + 1
        for i in range(max(n, 0)):
            win((i - (n - 1) / 2) * pitch, z, w, h, y=y)

    # ---- the ground storey and mezzanine: the outline itself, a dark plinth and a cornice along the street fronts ----
    for k, (ring, top) in enumerate(P["pods"]):   # bases a centimetre apart: overlapping pieces share no plane
        prism(m, ring, base + .01 * k, top, "coach-render")
    prism(m, P["rear"], base + .03, 12.8, "coach-brick")
    prism(m, P["stub"], base + .04, 15.0, "coach-brick")
    hip = P["canopy"]
    solid(m, [[(x, y, 12.75) for x, y in hip], [(x, y, 16.8) for x, y in off(hip, 6.0)]], "coach-canopy")

    # (a, b, overlap past a, past b): none at V21's shallow kink, and clear of the 1932 range's end face there
    fronts = [(V[20], V[21], .3, 0), (V[21], V[22], -.1, .3), (V[22], V[0], .3, .3), (V[0], V[1], .3, .3)]
    for k, (a, b, e0, e1) in enumerate(fronts):
        with wall(m, a, b) as L:
            ga, gb = (ground(a[0]), ground(b[0])) if k < 3 else (6.0, 6.0)
            x0, x1, z0 = -L / 2 - e0, L / 2 + e1, base + .05 + .01 * k
            slab_y(m, [(x0, z0), (x1, z0), (x1, gb + .4), (x0, ga + .4)], -.07, .05, "coach-plinth")
            box(m, x0, x1, -.32, .05, 11.62 + .02 * k, 11.96 + .02 * k, "coach-render")   # podium cornice
            box(m, x0, x1, -.16, .04, 10.05 + .02 * k, 10.2 + .02 * k, "coach-shade")      # fluted mezzanine

    def shopfronts(a, b, pitch, skip=()):
        """Large transomed ground windows, their transom lights and the mezzanine windows above, bay by bay."""
        with wall(m, a, b) as L:
            n = int((L - 2.0) // pitch)
            for i in range(n):
                x = (i - (n - 1) / 2) * pitch
                if any(lo <= x + L / 2 <= hi for lo, hi in skip):
                    continue
                g = ground(a[0] + (b[0] - a[0]) * (x + L / 2) / L)
                win(x, g + .5, pitch - 1.0, 9.1 - g - .5)
                win(x, 9.25, pitch - 1.0, .65)
                win(x, 10.4, pitch - 1.4, .95)

    shopfronts(V[20], V[21], 4.6)
    shopfronts(V[21], V[22], 4.0, skip=[(0, 6.5)])

    # The south-end entrance of the 1932 range: a doorway with curved shoulders under a chevron frieze
    with wall(m, V[21], V[22]) as L:
        x0, g = -L / 2 + 3.4, ground(V[21][0] - 3.4)
        sh = [(x0 - 1.9, g + .35), (x0 + 1.9, g + .35)] + [(x0 + 1.2 + .7 * math.cos(math.pi / 2 * k / 3),
                                                          g + 4.1 + .7 * math.sin(math.pi / 2 * k / 3)) for k in range(4)]
        sh += [(x0 - 1.2 - .7 * math.cos(math.pi / 2 * k / 3), g + 4.1 + .7 * math.sin(math.pi / 2 * k / 3))
               for k in range(3, -1, -1)]
        slab_y(m, sh, -.18, .05, "coach-shade")
        win(x0, g + .4, 2.2, 3.5, "black", y=-.18)
        for k in range(7):
            cx = x0 - 1.5 + .5 * k
            slab_y(m, [(cx - .24, g + 5.4), (cx + .24, g + 5.4), (cx, g + 5.0)], -.25, .03, "coach-frame")

    # The corner: the 1950s entrance under a flat canopy at the tower's foot
    with wall(m, V[22], V[0]):
        win(0, 6.7, 5.0, 2.7, "glass")
        win(0, 9.55, 5.0, 1.6, "glass")
        box(m, -3.2, 3.2, -2.0, .05, 9.4, 9.45 + .55, "coach-shade")
        for x in (-3.9, 3.9):
            win(x, 7.0, .7, 3.6)

    # The Elizabeth Street front: two windows, the eight lounge bays, the coach exit between stepped pilasters, more windows
    with wall(m, V[0], V[1]) as L:
        s = lambda d: d - L / 2
        for d in (4.0, 8.0):
            win(s(d), 6.5, 2.4, 2.6)
            win(s(d), 10.4, 2.0, .95)
        for d in (11.0, 42.6):
            win(s(d), 6.9, .6, 4.6)
        for i in range(8):
            x = s(13.85 + 3.7 * i)
            win(x, 6.9, 2.6, 4.6)
            for dx in (-.43, .43):
                box(m, x - .07 + dx, x + .07 + dx, -.15, .0, 6.95, 11.45, "coach-frame")
            box(m, x - 1.25, x + 1.25, -.13, -.01, 9.3, 9.42, "coach-frame")
        x = s(51.0)
        win(x, 6.0, 7.2, 4.6, "black")
        for side in (-1, 1):
            c = x + side * 4.3
            for k, (w, y0, z1) in enumerate(((.55, -.35, 11.2), (.35, -.6, 11.75), (.15, -.8, 12.3))):
                box(m, c - w, c + w, y0, y0 + .38, base + .1 + .01 * k, z1, "coach-render")
        for i in range(5):
            d = 59.5 + 4.0 * i
            win(s(d), 6.5, 2.8, 2.6)
            win(s(d), 10.4, 2.4, .95)

    # ---- the banded ranges: bodies, fluted bands, curved ends, set-back attics; windows on the street fronts and curves ----
    def banded(ring, roof, dz, fronts_at):
        prism(m, ring, PODIUM - .1 + dz, CORNICE + dz, "coach-render")
        for z in FLOORS[1:]:
            prism(m, off(ring, -.36), z - .36 + dz, z - .12 + dz, "coach-render")
            prism(m, off(ring, -.22), z - .14 + dz, z + .1 + dz, "coach-shade")
        prism(m, off(ring, -.4), CORNICE - .35 + dz, CORNICE + .06 + dz, "coach-render")
        attic = off(ring, .6)
        prism(m, attic, CORNICE - .1 + dz, roof - .4, "coach-render")
        prism(m, off(ring, .42), roof - .45, roof, "coach-render")
        for ring_, levels, ww, hh in ((ring, FLOORS, 1.45, 1.8), (attic, (CORNICE,), 1.2, 1.4)):
            pts = ring_
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                kind = fronts_at(i)
                if not kind:
                    continue
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if in_tower(mid):
                    continue
                with wall(m, a, b) as L:
                    for z in levels:
                        if kind == "front":
                            row(L, z + .7, ww, hh, 2.45, margin=.6)
                        elif L > .8:
                            win(0, z + .7, min(ww, L * .7), hh)

    ne = len(P["ring_e"])
    # ring_b: kc, r21, the V21 arc (5 points), the tower-side arc (7 points): edges 2-5 and 7-12 are curves, 6 the front
    banded(P["ring_b"], ROOF, 0, lambda i: "front" if i == 6 else ("arc" if 2 <= i <= 5 or 7 <= i <= 12 else None))
    # ring_e: V1, V2, kc, the tower-side arc (7 points): edges 3-8 are the curve, 9 (arc end to V1) the Elizabeth Street front
    banded(P["ring_e"], ROOF, .01, lambda i: "front" if i == ne - 1 else ("arc" if 3 <= i <= 8 else None))
    banded(P["ring_x"], EXT_ROOF, .02, lambda i: "front" if i == 2 else None)
    box(m, 46.0, 58.0, 44.5, 49.0, EXT_ROOF - .2, 34.0, "coach-shade")      # plant room on the extension (DSM)
    box(m, -1.0, 3.5, 45.5, 49.5, ROOF - .2, 33.0, "coach-shade")          # stair head on the 1932 range (DSM)

    # ---- the corner tower, built square to the chamfer: local x toward Elizabeth Street, -y out over the junction ----
    rows = (12.6, 15.9, 19.2, 22.5, 25.8, 29.1)
    with wall(m, V[22], V[0]):
        box(m, -3.4, 3.4, -.6, 16.0, PODIUM - .15, TOWER - .3, "coach-render")
        box(m, -3.55, 3.55, -.72, 16.12, TOWER - .32, TOWER, "coach-render")             # the coping
        for x in (-3.3, 3.3):
            box(m, x - .2, x + .2, -.8, -.4, TOWER - .1, TOWER + .35, "coach-render")     # corner lugs
        box(m, -1.5, 1.5, 12.5, 15.5, TOWER - .2, TOWER_TOP, "coach-shade")              # lift room
        for x in (-2.85, -.95, .95, 2.85):                                                # the piers between the bays
            box(m, x - .2, x + .2, -1.2, -.5, PODIUM, 31.6, "coach-render")             # 0.6 m proud of the face
            box(m, x - .12, x + .12, -1.1, -.52, 31.5, 32.1, "coach-render")
        for x in (-1.9, 0, 1.9):
            box(m, x - .8, x + .8, -.63, -.57, PODIUM + .05, 31.2, "coach-recess")       # the darker recess of each bay
            for k, z in enumerate(rows):
                win(x, z, 1.2, 1.9, y=-.6)
                if k + 1 < len(rows):
                    for dx in (-.3, 0, .3):                                                # fluted spandrels
                        box(m, x + dx - .05, x + dx + .05, -.7, -.55, z + 2.1, rows[k + 1] - .2, "coach-shade")
        for k in range(9):                                                                 # the triglyph openings
            x = -2.6 + .65 * k
            box(m, x - .17, x + .17, -.66, -.5, 33.55, 33.9, "coach-frame")
        for side in (-1, 1):                                                               # the stepped shoulders
            arc = lambda cx, cz, r: [(side * (cx + r * math.cos(math.pi / 2 * k / 3)), cz + r * math.sin(math.pi / 2 * k / 3))
                                     for k in range(4)]
            sec = [(side * 3.3, PODIUM - .2), (side * 5.4, PODIUM - .2)] + arc(4.4, SHOULDER - 1, 1) + [(side * 3.3, SHOULDER)]
            slab_y(m, sec, -.2, 15.0, "coach-render")
            sec = [(side * 3.3, SHOULDER - .1), (side * 4.2, SHOULDER - .1)] + arc(3.5, SHOULDER + .5, .7)
            sec += [(side * 3.3, SHOULDER + 1.2)]
            slab_y(m, sec, -.05, 14.0, "coach-render")
            for z in rows[:-1]:
                win(side * 4.4, z, .7, 1.9, y=-.2)
    return m


if __name__ == "__main__":   # ponytail: the one check that runs without Blender - every banded ring is convex, so offset() holds
    import json
    from pathlib import Path
    survey = json.loads((Path(__file__).with_name("chelsea_bridge_palace_survey.json")).read_text(encoding="utf-8"))[NAME]
    P = plan(survey)
    for key in ("ring_b", "ring_e", "ring_x", "canopy"):
        assert convex(P[key]), key
    print(len(P["ring_b"]), len(P["ring_e"]), "rings convex")
