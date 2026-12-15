"""The London and Blackwall railway viaducts beside Royal Mint Street and Cable Street (palace-limehouse, route along ~6000-6900 m).

Two models along one structure, split at E 534215 (east of Leman Street): blackwall-viaduct-royal-mint (Mansell Street to Leman
Street, with the Docklands Light Railway's Bank branch climbing from its tunnel beside Royal Mint Street) and
blackwall-viaduct-cable-street (Back Church Lane to past the Cannon Street Road bridge). Everything is read from their entries in
palace_limehouse_survey.json, written by _blackwall_viaduct_survey.py (OSM rail and street ways, ODbL; EA LiDAR DSM/DTM, OGL v3;
how each number is measured is in that script's docstring). Per cross-section (every 5 m) the plan is: the DLR's 1987 concrete
viaduct on the south (route) side from s to k, the 1840 brick viaduct from k to n.

What it is (Survey of London, "Pier in middle of Leman Street", surveyoflondon.org/map/feature/1284; look-only):
- the 1838-40 viaduct: yellow-stock brick, ~285 semi-elliptical arches mostly of 30 ft (9.14 m) span on 3 ft 6 in (1.07 m) piers,
  broader beside road bridges, a continuous corbelled stone cornice above the arcade, parapet walls; the arches let and fenced in
  (stores, workshops: here roller-shuttered or bricked-up arch units);
- widened on the north 1853-5, rebuilt there 1892-3 on steel or wrought-iron girders on brick piers; Leman Street crossed by
  wrought-iron girders either side of an 1853-5 stone-faced pier that still stands in the road;
- the DLR (1987) on "a separate concrete viaduct on tall white columns on the north side of Cable Street and Royal Mint Street".
The route walk (look-only, "Viaduct", stops 6460-6850) saw the steel/concrete deck with a corrugated noise screen about
8 m from the kerb and 7-8 m up, blue palisade fences at its foot, and a brick arch bridge over Cannon Street Road.

Made up where no source gives it (say so if a photo shows otherwise): the DLR columns' 20 m pitch and size, the arches' 3.0 m
springing and 1.9 m rise, which arches are shuttered, the 1.4 m DLR beam depth, the girder spans' stiffener pitch.
"""
import math

from city_landmarks import lathe, newell, obox, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {"bv-stock": "b39b6d", "bv-stock-dark": "8e7754", "bv-stone": "cbc1aa", "bv-concrete": "c6c3ba", "bv-concrete-dark": "a4a198",
          "bv-column": "e3e0d7", "bv-screen": "7e8881", "bv-rib": "656e68", "bv-girder": "3e4950", "bv-shutter": "8d9397",
          "bv-door": "2f3d39", "bv-palisade": "2f5f9e", "bv-mast": "8e9290", "bv-yard": "5f615f", "bv-post": "264f86"}
# blackwall-viaduct-royal-mint: the DSM's highest cell over the plan (58.76 m) is the 14-storey block built over the DLR's Tower
# Gateway tracks at E 533925-534003. The viaduct's own top is the DLR's noise screen at Mansell Street: the DLR deck there (survey
# sections zD, the DSM median over the DLR part: 21.48 m, climbing to Tower Gateway) plus a 1 m screen (the DSM reads about 20.7 m over a 19.6 m deck at E 534336).
TOPS = {"blackwall-viaduct-royal-mint": (22.47, "DLR noise screen at Mansell Street: DSM deck 21.48 m (survey sections zD) + 1 m "
                                                "screen (DSM about 20.7 m over a 19.6 m deck at E 534336); the DSM top 58.76 m is the block built over the DLR")}

ARCH, PIER = 9.14, 1.07          # the 1840 arches: 30 ft span on 3 ft 6 in piers (Survey of London)
SPRING, RISE = 3.0, 1.9          # springing above the ground, rise of the semi-elliptical arch (made up: a 20 ft viaduct)
BEAM, COLUMNS = 1.4, 20.0        # DLR beam depth and column pitch (made up)
PALISADE = 2.4                   # palisade fence height
# blackwall-viaduct-cable-street is 485 m of viaduct (103 sections, 8 times a building's length): its two faces' arcades, the DLR's
# columns and screen ribs and the fence along it need more than the default 15000
BUDGET = {"blackwall-viaduct-cable-street": 18000}
STEEL = {"Mansell Street", "Leman Street", "Back Church Lane", "Christian Street", "Golding Street", "Abel's Buildings", "Mill Yard"}
STONE_PIER = {"Leman Street"}    # the 1853-5 stone-faced pier in the middle of the road (Survey of London)


def unit(v):
    d = math.hypot(*v)
    return (v[0] / d, v[1] / d)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Face:
    """A polyline in plan with a value per point (ground), walked by arc length."""

    def __init__(self, pts, ground, outward):
        self.pts, self.ground, self.out = pts, ground, outward
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.dist(a, b))
        self.length = self.cum[-1]

    def at(self, d):
        """(point, tangent, outward normal, ground) at arc length d."""
        i = max(0, min(len(self.pts) - 2, next((j for j in range(len(self.cum) - 1) if self.cum[j + 1] >= d), len(self.cum) - 2)))
        seg = self.cum[i + 1] - self.cum[i]
        t = (d - self.cum[i]) / seg if seg > 1e-9 else 0.0
        a, b = self.pts[i], self.pts[i + 1]
        tan = unit((b[0] - a[0], b[1] - a[1]))
        nrm = (tan[1], -tan[0])
        o = lerp(self.out[i], self.out[i + 1], t)
        if nrm[0] * o[0] + nrm[1] * o[1] < 0:
            nrm = (-nrm[0], -nrm[1])
        return lerp(a, b, t), tan, nrm, self.ground[i] + (self.ground[i + 1] - self.ground[i]) * t


def sweep(m, rings, color):
    """A solid through rings swept along a path that may curve back on itself (an arch): turned outward by the path's direction at
    its last ring, not by its ends (city_landmarks.solid)."""
    mid = lambda r: [sum(q[i] for q in r) / len(r) for i in range(3)]
    a, b, n = mid(rings[-2]), mid(rings[-1]), newell(rings[-1])
    if sum(n[i] * (b[i] - a[i]) for i in range(3)) < 0:
        rings = [r[::-1] for r in rings]
    m.profile(rings, color)


def overrun(rings, d=.05):
    """Rings with the first and last pushed d further along the sweep, so its end caps stand clear of another part's ending on the
    same section (coplanar caps z-fight)."""
    def push(r, ref):
        mid = lambda q: [sum(v[i] for v in q) / len(q) for i in range(3)]
        a, b = mid(r), mid(ref)
        v = (a[0] - b[0], a[1] - b[1])
        u = unit(v) if math.hypot(*v) > 1e-9 else (0.0, 0.0)
        return [(x + u[0] * d, y + u[1] * d, z) for x, y, z in r]
    return [push(rings[0], rings[1])] + rings[1:-1] + [push(rings[-1], rings[-2])]


def plate(m, p, tan, nrm, shape, w0, w1, color):
    """A flat shape (u along the face, z) extruded square to the face from w0 to w1 (outward)."""
    q = lambda u, z, w: (p[0] + tan[0] * u + nrm[0] * w, p[1] + tan[1] * u + nrm[1] * w, z)
    sweep(m, [[q(u, z, w0) for u, z in shape], [q(u, z, w1) for u, z in shape]], color)


def arcade(m, face, z_cap, ring=True, piers=True, seed=0):
    """The 1840 arcade on a brick face: arches at 10.21 m pitch, broader end piers, each arch's infill (bricked up with a door, or a
    roller-shuttered arch unit), a brick ring and the piers proud of the wall."""
    pitch = ARCH + PIER
    margin = 1.6
    n = int((face.length - 2 * margin + PIER) // pitch)
    if n < 1:
        return
    start = (face.length - n * pitch) / 2 + pitch / 2
    a = ARCH / 2
    for j in range(n):
        p, tan, nrm, g = face.at(start + j * pitch)
        zs = g + SPRING
        rise = min(RISE, z_cap - .5 - zs)
        if rise < .6:
            continue
        foot = g - .15
        arc = [(a * math.cos(math.pi * k / 4), zs + rise * math.sin(math.pi * k / 4)) for k in range(5)]
        kind = (j * 7 + seed) % 5
        plate(m, p, tan, nrm, [(-a, foot), (a, foot)] + arc, -.15, .07, "bv-stock-dark" if kind else "bv-stock")
        if kind in (1, 3):                   # a roller-shuttered arch unit
            plate(m, p, tan, nrm, [(-a + .6, foot + .12), (a - .6, foot + .12), (a - .6, zs - .2), (-a + .6, zs - .2)], .05, .12, "bv-shutter")
        elif kind == 2:                      # bricked up with a door
            plate(m, p, tan, nrm, [(-.6, foot + .12), (.6, foot + .12), (.6, g + 2.2), (-.6, g + 2.2)], .05, .11, "bv-door")
        if ring:
            q = lambda u, z, w: (p[0] + tan[0] * u + nrm[0] * w, p[1] + tan[1] * u + nrm[1] * w, z)
            rings = []
            for k in range(5):
                c, s = math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)
                inner, outer = (a * c, zs + rise * s), ((a + .45) * c, zs + (rise + .45) * s)
                rings.append([q(*inner, -.05), q(*outer, -.05), q(*outer, .15), q(*inner, .15)])
            sweep(m, rings, "bv-stock")
    if piers:                                # pilasters between the arches, broader at the ends, to the springing
        for j in range(n + 1):
            p, tan, nrm, g = face.at(start + (j - .5) * pitch)
            u0, u1 = (PIER / 2 - margin, PIER / 2) if j == 0 else (-PIER / 2, -PIER / 2 + margin) if j == n else (-PIER / 2, PIER / 2)
            plate(m, p, tan, nrm, [(u0, g - .2), (u1, g - .2), (u1, g + SPRING - .05), (u0, g + SPRING - .05)], -.08, .12, "bv-stock")


def runs(flags):
    """Maximal runs of consecutive True segment flags as (first station, last station)."""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    return out


def viaduct(p):
    m = KitMesh()
    sec = p["sections"]
    base = p["ground_min"] - .3
    S = [(q[0], q[1]) for q in sec]
    K = [(q[2], q[3]) for q in sec]
    N = [(q[4], q[5]) for q in sec]
    gS, gN, zB, zP, zD, zT, zR = ([q[i] for q in sec] for i in range(6, 13))
    count = len(sec)
    dlr = [zD[i] is not None and math.dist(S[i], K[i]) > .3 for i in range(count)]
    out_n = [unit((N[i][0] - K[i][0], N[i][1] - K[i][1])) for i in range(count)]
    out_s = [unit((S[i][0] - N[i][0], S[i][1] - N[i][1])) for i in range(count)]
    span_of = {}
    for sp in p["spans"]:
        for i in range(sp["from"], sp["to"]):
            span_of[i] = sp
    closed = [i not in span_of for i in range(count - 1)]
    off = lambda pt, o, d: (pt[0] + o[0] * d, pt[1] + o[1] * d)
    top_k = [zB[i] + .273 if dlr[i] else zP[i] for i in range(count)]   # .273: never on a survey height (2 decimals), so no
    # vertex of one part lands on another's (the QA welds coincident vertices, which would join two solids)
    low = lambda i: dlr[i] and min(zR[i], zD[i]) - gS[i] < 5.0

    # the brick viaduct between the streets: ground to deck, its parapet on the north (and south where the DLR is not beside it)
    for i0, i1 in runs(closed):
        sweep(m, [[(*N[i], base), (*K[i], base), (*K[i], top_k[i]), (*N[i], zP[i])] for i in range(i0, i1 + 1)], "bv-stock")
        arcade(m, Face([N[i] for i in range(i0, i1 + 1)], [gN[i] for i in range(i0, i1 + 1)], [out_n[i] for i in range(i0, i1 + 1)]),
               min(zB[i0:i1 + 1]) - .9, ring=False, piers=False, seed=i0)   # the north face: seen across the yards only
        for j0, j1 in runs([not (low(i) or low(i + 1)) for i in range(i0, i1)]):   # not where the DLR's ramp hides it
            j0, j1 = j0 + i0, j1 + i0
            south = Face(K[j0:j1 + 1], gS[j0:j1 + 1], out_s[j0:j1 + 1])
            cap = min(min(zR[i], zD[i]) - BEAM if dlr[i] else zB[i] - .9 for i in range(j0, j1 + 1))
            arcade(m, south, cap, ring=True, piers=True, seed=j0 + 3)
    # the bridges over the streets: girders (brick arch for Cannon Street Road, which the route walk saw, look-only), the stone pier in Leman Street
    for sp in p["spans"]:
        i0, i1 = sp["from"], sp["to"]
        z0 = sp["soffit"]
        steel = sp["name"] in STEEL
        sweep(m, [[(*N[i], z0), (*K[i], z0), (*K[i], top_k[i] - .03), (*N[i], zP[i] - .03)] for i in range(i0, i1 + 1)],
              "bv-girder" if steel else "bv-stock")
        for face, outs in ((N, out_n), (K, out_s)):
            f = Face(face[i0:i1 + 1], [z0] * (i1 - i0 + 1), outs[i0:i1 + 1])
            if steel:                        # the plate girder's bottom flange and stiffeners
                pt, tan, nrm, _ = f.at(f.length / 2)
                plate(m, pt, tan, nrm, [(-f.length / 2 + .05, z0 - .02), (f.length / 2 - .05, z0 - .02),
                                        (f.length / 2 - .05, z0 + .25), (-f.length / 2 + .05, z0 + .25)], -.1, .1, "bv-girder")
                for j in range(1, int(f.length // 1.6)):
                    pt, tan, nrm, _ = f.at(j * f.length / int(f.length // 1.6))
                    zt = min(zB[i0], zB[i1]) - .1
                    plate(m, pt, tan, nrm, [(-.08, z0 + .25), (.08, z0 + .25), (.08, zt), (-.08, zt)], -.1, .14, "bv-girder")
            else:                            # a segmental brick arch ring and the stone voussoir band at its crown
                pt, tan, nrm, _ = f.at(f.length / 2)
                a = f.length / 2 - .1
                rise = max(.1, min(.5, min(zB[i0], zB[i1]) - .95 - z0 - .42))     # its crown clear under the cornice
                q = lambda u, z, w: (pt[0] + tan[0] * u + nrm[0] * w, pt[1] + tan[1] * u + nrm[1] * w, z)
                sweep(m, [[q(a * c, z0 + .02 + rise * (1 - c * c), -.07), q((a + .4) * c, z0 + .42 + rise * (1 - c * c), -.07),
                           q((a + .4) * c, z0 + .42 + rise * (1 - c * c), .14), q(a * c, z0 + .02 + rise * (1 - c * c), .14)]
                          for c in [1 - 2 * k / 8 for k in range(9)]], "bv-stone")
        if sp["name"] in STONE_PIER:
            mid = (i0 + i1) / 2
            j, t = int(mid), mid - int(mid)
            j = min(j, i1 - 1)
            n0, k0 = lerp(N[j], N[j + 1], t), lerp(K[j], K[j + 1], t)
            ang = math.atan2(N[j + 1][1] - N[j][1], N[j + 1][0] - N[j][0])
            cx, cy = (n0[0] + k0[0]) / 2, (n0[1] + k0[1]) / 2
            obox(m, cx, cy, .9, math.dist(n0, k0) / 2 + .1, base, z0 + .02, ang, "bv-stone")

    # the continuous stone cornice over the arcade and the coping on the north parapet
    sweep(m, overrun([[(*off(N[i], out_n[i], -.05), zB[i] - .9), (*off(N[i], out_n[i], .3), zB[i] - .9),
                       (*off(N[i], out_n[i], .3), zB[i] - .45), (*off(N[i], out_n[i], -.05), zB[i] - .45)] for i in range(count)]), "bv-stone")
    sweep(m, overrun([[(*off(N[i], out_n[i], -.5), zP[i] - .2), (*off(N[i], out_n[i], .12), zP[i] - .2),
                       (*off(N[i], out_n[i], .12), zP[i] + .08), (*off(N[i], out_n[i], -.5), zP[i] + .08)] for i in range(count)]), "bv-stone")
    for i0, i1 in runs([not dlr[i] and not dlr[i + 1] for i in range(count - 1)]):   # the south face where the DLR is not beside it
        sweep(m, overrun([[(*off(K[i], out_s[i], -.05), zB[i] - .9), (*off(K[i], out_s[i], .3), zB[i] - .9),
                           (*off(K[i], out_s[i], .3), zB[i] - .45), (*off(K[i], out_s[i], -.05), zB[i] - .45)] for i in range(i0, i1 + 1)]),
              "bv-stone")

    # the DLR's concrete viaduct: a beam on white columns, solid down to the ground where the Bank branch is still low on its ramp
    for i0, i1 in runs([dlr[i] and dlr[i + 1] for i in range(count - 1)]):
        rings = []
        for i in range(i0, i1 + 1):
            zs, zk = min(zR[i], zD[i]), zD[i]
            bs, bk = (base + .01, base + .01) if low(i) else (zs - BEAM, zk - BEAM)
            rings.append([(*K[i], bk), (*S[i], bs), (*S[i], zs), (*K[i], zk)])
        sweep(m, rings, "bv-concrete")
        # the corrugated noise screen on the south edge, its ribs every 5 m
        sweep(m, overrun([[(*off(S[i], out_s[i], -.23), min(zR[i], zD[i]) - .05), (*off(S[i], out_s[i], .02), min(zR[i], zD[i]) - .05),
                           (*off(S[i], out_s[i], .02), min(zR[i], zD[i]) + zT[i] - zD[i]),
                           (*off(S[i], out_s[i], -.23), min(zR[i], zD[i]) + zT[i] - zD[i])] for i in range(i0, i1 + 1)], -.05), "bv-screen")
        edge = Face(S[i0:i1 + 1], [min(zR[i], zD[i]) for i in range(i0, i1 + 1)], out_s[i0:i1 + 1])
        h = [zT[i] - zD[i] for i in range(i0, i1 + 1)]
        for j in range(1, int(edge.length // 5)):
            pt, tan, nrm, z = edge.at(j * 5.0)
            hh = h[min(len(h) - 1, int(j * 5.0 / max(edge.length, 1e-6) * (len(h) - 1) + .5))]
            plate(m, pt, tan, nrm, [(-.1, z + .03), (.1, z + .03), (.1, z + hh - .02), (-.1, z + hh - .02)], -.03, .09, "bv-rib")
        # the white columns, in a line down the middle (two across where the deck carries four tracks)
        mid = Face([lerp(S[i], K[i], .5) for i in range(i0, i1 + 1)], [i for i in range(i0, i1 + 1)], out_s[i0:i1 + 1])
        for j in range(int(mid.length // COLUMNS) + 1):
            d = COLUMNS / 2 + j * COLUMNS
            if d > mid.length - 2:
                break
            pt, tan, nrm, fi = mid.at(d)
            i = int(fi)
            t = fi - i
            i2 = min(i + 1, i1)
            if any(span_of.get(x) for x in (i - 1, i, i2)) or low(i) or low(i2):
                continue
            width = math.dist(S[i], K[i])
            lo = min(min(zR[x], zD[x]) for x in (i, i2)) - BEAM          # the beam's soffit, lowest and highest over the column
            hi = max(zD[x] for x in (i, i2)) - BEAM
            g = min(gS[i], gS[i2], gN[i], gN[i2])
            for o in ((0.0,) if width < 9 else (-width / 4, width / 4)):
                c = (pt[0] + nrm[0] * o, pt[1] + nrm[1] * o)
                lathe(m, c[0], c[1], [(g - .37, .55), (lo - .7, .55), (lo - .45, .85), (hi + .3, .85)], "bv-column")
        # the yard under it and the blue palisade fence along its foot, between the streets
        for f0, f1 in runs([closed[i] and not low(i) and not low(i + 1) for i in range(i0, i1)]):
            f0, f1 = f0 + i0, f1 + i0
            sweep(m, [[(*K[i], gS[i] - .25), (*off(S[i], out_s[i], -.04), gS[i] - .25), (*off(S[i], out_s[i], -.04), gS[i] + .05),
                       (*K[i], gS[i] + .05)] for i in range(f0, f1 + 1)], "bv-yard")
            # the fence: a concrete plinth, its posts every 2.75 m (pointed pale tops) and a top rail; open between, as the route walk saw (look-only)
            sweep(m, overrun([[(*off(S[i], out_s[i], -.3), gS[i] - .15), (*S[i], gS[i] - .15), (*S[i], gS[i] + .25),
                               (*off(S[i], out_s[i], -.3), gS[i] + .25)] for i in range(f0, f1 + 1)], .05), "bv-concrete-dark")
            sweep(m, [[(*off(S[i], out_s[i], -.19), gS[i] + PALISADE - .35), (*off(S[i], out_s[i], -.11), gS[i] + PALISADE - .35),
                       (*off(S[i], out_s[i], -.11), gS[i] + PALISADE - .27), (*off(S[i], out_s[i], -.19), gS[i] + PALISADE - .27)]
                      for i in range(f0, f1 + 1)], "bv-palisade")
            foot = Face(S[f0:f1 + 1], gS[f0:f1 + 1], out_s[f0:f1 + 1])
            n_post = max(1, round((foot.length - .6) / 2.75))   # an end post at each end holds even a short run's rail
            for j in range(n_post + 1):
                pt, tan, nrm, z = foot.at(.3 + (foot.length - .6) * j / n_post)
                plate(m, pt, tan, nrm, [(-.05, z + .2), (.05, z + .2), (.05, z + PALISADE - .1), (0, z + PALISADE), (-.05, z + PALISADE - .1)],
                      -.21, -.09, "bv-post")

    # overhead line portals and masts the DSM shows over the tracks
    for g in p.get("masts", []):
        a, b, top = g["a"], g["b"], g["top"]
        z0 = min(zB) - .2
        if math.dist(a, b) > 1:
            d = unit((b[0] - a[0], b[1] - a[1]))
            a, b = (a[0] - d[0] * .6, a[1] - d[1] * .6), (b[0] + d[0] * .6, b[1] + d[1] * .6)
            ang = math.atan2(d[1], d[0])
            for c in (a, b):
                obox(m, c[0], c[1], .2, .2, z0, top - .55, ang, "bv-mast")
            obox(m, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.dist(a, b) / 2 + .25, .25, top - .6, top, ang, "bv-mast")
        else:
            obox(m, a[0], a[1], .2, .2, z0, top, 0.0, "bv-mast")
    return m


MODELS = {"blackwall-viaduct-royal-mint": viaduct, "blackwall-viaduct-cable-street": viaduct}
