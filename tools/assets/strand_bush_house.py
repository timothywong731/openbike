"""Bush House centre block, Aldwych (Historic England 1066492, grade II, "Bush House Centre Block with flanking colonnades"; Helmle and
Corbett, 1925-35; Portland ashlar on a steel frame, slate roofs). OSM way 25904239: the centre block with its two colonnade screens.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_bush_house.py

The list entry: on the Kingsway axis a full-height giant niche (an exedra) with a coffered semi-dome, screened by two huge Corinthian
columns carrying an entablature, with figures of England and America (Malvina Hoffman) above it; six storeys and an attic; the outer
bays plain with flat-arched recessed metal casement windows; a broken pediment and a recessed attic storey above; three-bay colonnade
screens flanking the block; the Strand elevation more restrained, with a deep straight-sided central recess under a pediment.

Measured, from OSM and the EA LiDAR 1 m DSM and DTM (lm162_strand_survey.json and probes in the frame): the Kingsway front is the OSM
way's 26.9 m north-north-west face (bearing 338 deg, the +x end of the frame), the colonnade screens its two set-back wings (2.4 and
3.6 m behind it, DSM 26.2 m OD); the Strand front the 24.5 m face at the -x end (bearing 158). Aldwych at the Kingsway front 18.2 m
OD, the Strand 14.4; a 12 m deep range behind each front with its attic at 47.5-48.0, the core between them at 52.3, its central
plant 55-56 and a lift room to 58.7 (the DSM top, 59.76, is a mast or flagpole on it, not modelled). The game terrain dips to
11.5 m on the side streets: the base reaches it.

Guessed (look-only CC photographs, not measured): the exedra's width (11.2 m) and depth (a half-octagon of 5.6 m), its columns' size
and height, the entablature's level (37-39 m OD), the storey heights (4 m, six storeys over the Aldwych front), the cornice (44.4-45.05)
and the attic's set-back (1.2 m), the pediments' rise and the Strand recess's size (8 m wide, 3 m deep). The figures are plain masses
(the sculpture is in copyright; nothing of it is modelled). No lettering.

Frame: the survey's (x across, y along bearing 219.9 deg; +x is north-west, toward Kingsway). Every wall stands on the OSM outline;
only cornices, heads and the entablatures stand proud (at most 0.45 m, all above 2.3 m over the ground).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import Edge, KitMesh, bays, build, edges, offset, prism, rect, simplify  # noqa: F401

NAME = "bush-house"
FINISH = {"bh-sculpt": "c9bea9", "coffer": "bfb39d"}
Z1 = 45.0                    # the body's top: the cornice line
ROWS = [(15.4 + 4.0 * k, 17.8 + 4.0 * k) for k in range(7)]   # storey windows, m OD (the Strand front's seven, Aldwych's top six)
RUST = 22.9                  # the rusticated base's top
R = 5.6                      # the exedra's radius
ZS = 38.95                   # its springing: the entablature's top
NS = 8                       # half-octagon segments


def near(p, q, d=.6):
    return math.dist(p, q) < d


def inside(poly, p):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def clip(ring, a, n, d):
    """The ring's part where (p - a).n <= d (Sutherland-Hodgman, one half-plane)."""
    f = lambda p: (p[0] - a[0]) * n[0] + (p[1] - a[1]) * n[1] - d
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        fp, fq = f(p), f(q)
        if fp <= 0:
            out.append(p)
        if fp * fq < 0:
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def plan(site):
    """The OSM ring split into the main block and the two colonnade screens."""
    ring = simplify(site.footprint(25904239), .35)
    F = max((E for E in edges(ring) if E.n[0] > .85 and E.L > 20), key=lambda E: E.L)       # the Kingsway front
    S = max((E for E in edges(ring) if E.n[0] < -.85 and E.L > 20), key=lambda E: E.L)      # the Strand front
    # the west screen: its front stands 3.6 m behind F's north-west end; the main block's side runs straight back from F.b
    i1 = next(i for i, p in enumerate(ring) if near(p, F.b)) + 1
    v3, v4 = ring[i1 + 2], ring[i1 + 3]
    side = (-F.n[0], -F.n[1])
    a, dvec = v4, ((v4[0] - v3[0]) / math.dist(v3, v4), (v4[1] - v3[1]) / math.dist(v3, v4))
    # P: where the main block's side (from F.b along -n) meets the screen's back line (v3 -> v4, produced)
    den = side[0] * dvec[1] - side[1] * dvec[0]
    t = ((a[0] - F.b[0]) * dvec[1] - (a[1] - F.b[1]) * dvec[0]) / den
    P = (F.b[0] + side[0] * t, F.b[1] + side[1] * t)
    west = [ring[i1], ring[i1 + 1], v3, P]
    # the east screen: its front stands 2.4 m behind F's south-east end; its outline is the four vertices before F.a's jog
    j = next(i for i, p in enumerate(ring) if near(p, F.a))
    east = [ring[j - 4], ring[j - 3], ring[j - 2], ring[j - 1]]
    drop = {ring[i1], ring[i1 + 1], v3, ring[j - 3], ring[j - 2], ring[j - 1]}
    main = []
    for p in ring:
        if p == ring[i1]:
            main.append(P)
        elif p not in drop:
            main.append(p)
    assert all(not inside(main, q) for q in (west[2], east[1], east[2])), "screens inside the main block"
    return main, F, S, west, east


def cut(ring, F, S, u0, u1):
    """The main ring with the exedra (a half-octagon on F) and the Strand recess (u0-u1 on S, 3 m deep) cut into it."""
    out = []
    mid = F.L / 2
    for p in ring:
        out.append(p)
        if near(p, F.a, 1e-6):
            out += [F.at(mid - R * math.cos(math.pi * k / NS), -R * math.sin(math.pi * k / NS)) for k in range(NS + 1)]
        if near(p, S.a, 1e-6):
            out += [S.at(u0, 0), S.at(u0, -3.0), S.at(u1, -3.0), S.at(u1, 0)]
    return out


def windows(site, m, E, us, rows, width=1.3, skip=(), top=26.2):
    """Storey windows on a wall, in the rows that clear its ground by 0.9 m and, below top, lie outside the polygons in skip."""
    g = E.ground(site)
    for z0, z1 in rows:
        for u in us:
            if z0 >= g + .9 and not any(z0 < top and inside(poly, E.at(u, 1.0)) for poly in skip):
                E.window(m, u, z0, z1, width, w=.08 if z0 < RUST else 0.0)


def on(E, F):
    """E lies on F's line, facing the same way."""
    return E.n[0] * F.n[0] + E.n[1] * F.n[1] > .99 and abs((E.mid[0] - F.a[0]) * F.n[0] + (E.mid[1] - F.a[1]) * F.n[1]) < .05


def main_block(site, m, main, F, S, screens):
    base = site.lowest(main) - .3
    mid, su0, su1 = F.L / 2, S.L / 2 - 4.0, S.L / 2 + 4.0
    body = cut(main, F, S, su0, su1)
    prism(m, body, base, Z1, "st")
    prism(m, offset(body, .08), base + .05, RUST, "st-shade")                 # the rusticated base storeys
    for z in (16.6, 18.8, 20.9):
        prism(m, offset(body, .1), z, z + .1, "st-deep")                       # its channelled joints
    prism(m, offset(body, .2), RUST - .05, RUST + .3, "st-light")              # the string course
    prism(m, offset(body, .45), 44.4, 45.05, "st-light")                      # the main cornice
    # the recessed attic, its cornice, the core between the two fronts' ranges, its plant and lift room
    att = offset(simplify(main, 1.0), -1.2)
    prism(m, att, 44.95, 47.45, "st")
    prism(m, offset(att, .15), 47.35, 47.62, "st-light")
    core = offset(clip(clip(simplify(main, 1.0), F.a, F.n, -12.0), S.a, S.n, -12.0), -.3)
    prism(m, core, 47.55, 52.1, "st")
    prism(m, offset(core, .25), 52.0, 52.35, "st-light")
    plant = offset(clip(clip(core, F.a, F.n, -26.0), S.a, S.n, -24.0), -2.0)
    prism(m, plant, 52.3, 55.3, "st-shade")
    rect(m, -1.0, 6.0, 4.0, 3.0, 55.2, 58.6, math.atan2(F.d[1], F.d[0]), "st-shade")
    # windows: the storeys on every wall but the fronts' centres, the exedra and the recess; the attic's and the core's
    for E in edges(body):
        if E.L < 3.0 or on(E, F) or on(E, S):
            continue
        if math.dist(E.mid, F.at(mid, -R / 2)) < R + .5 or math.dist(E.mid, S.at(S.L / 2, -1.5)) < 4.5:
            continue
        windows(site, m, E, bays(E.L, 3.4, 1.0), [r for r in ROWS if r[1] < 43.0], skip=screens)
    for E in edges(att):
        if E.L > 4:
            for u in bays(E.L, 3.4, 1.0):
                E.window(m, u, 45.6, 46.9, 1.0)
    for E in edges(core):
        if E.L > 4:
            for u in bays(E.L, 3.6, 1.0):
                E.window(m, u, 48.6, 50.6, 1.1)
    return base, body


def kingsway_front(site, m, F, body):
    """The exedra: the half-octagon niche, its two giant columns and entablature, the figures, the coffered semi-dome; the outer bays
    and the broken pediment."""
    mid, g = F.L / 2, F.ground(site)
    ang = math.atan2(F.d[1], F.d[0])
    windows(site, m, F, (2.3, 5.5, F.L - 5.5, F.L - 2.3), [r for r in ROWS if r[1] < 43.0])
    for E in edges(body):                                                      # the niche's back: casements, the entrance below
        if E.L < 3.0 and math.dist(E.mid, F.at(mid, 0)) < R + .1 and math.dist(E.mid, F.at(mid, 0)) > R - 1.0:
            if math.dist(E.mid, F.at(mid, -R)) < 2.5:
                E.window(m, E.L / 2, g + .05, g + 4.2, 1.5, w=.08)
            for z0, z1 in ROWS:
                if g + 4.5 < z0 and z1 < ZS - 1.0:
                    E.window(m, E.L / 2, z0, z1, 1.2)
    for s in (-1, 1):                                                          # the giant order in the niche's mouth
        F.column(m, mid + s * 2.75, -1.1, g - .1, 37.0, .95, sides=12)
    F.box(m, mid - R - .5, mid + R + .5, -2.45, .35, 36.95, 38.6, "st-light")   # the entablature
    F.box(m, mid - R - .6, mid + R + .6, -2.55, .43, 38.55, ZS, "st-shade")
    for s in (-1, 1):                                                          # the figures: plain masses
        x, y = F.at(mid + s * 1.5, -1.3)
        rect(m, x, y, .55, .45, ZS - .05, ZS + .45, ang, "st-shade")
        m.lathe(x, y, [(ZS + .4, .62), (ZS + 1.6, .56), (ZS + 2.9, .46), (ZS + 3.4, .32), (ZS + 4.0, .26)], "bh-sculpt", 6)
    x, y = F.at(mid, -1.3)
    m.lathe(x, y, [(ZS - .05, .18), (ZS + 4.4, .14), (ZS + 4.45, .3), (ZS + 5.0, .22)], "bh-sculpt", 6)   # the torch
    # the coffered semi-dome: six stepped half-rings (the last a half-disc) with ribs between the coffers
    C = F.at(mid, 0)
    arc = lambda r, k: F.at(mid - r * math.cos(math.pi * k / NS), -r * math.sin(math.pi * k / NS))
    nb = 6
    for k in range(nb):
        ro = R + .15 + .04 * (k % 2)          # alternate: stacked bands share no edges
        z0, z1 = ZS + R * math.sin(math.pi / 2 * k / nb), ZS + R * math.sin(math.pi / 2 * (k + 1) / nb)
        if k == nb - 1:
            z1 = Z1 + .1
            poly = [F.at(mid - ro, -.02)] + [arc(ro, j) for j in range(1, NS)] + [F.at(mid + ro, -.02)]
            prism(m, poly, z0, z1, "coffer")
            continue
        ri = R * math.cos(math.pi / 2 * (k + .5) / nb)
        poly = ([F.at(mid - ro, -.02)] + [arc(ro, j) for j in range(1, NS)] + [F.at(mid + ro, -.02), F.at(mid + ri, -.02)]
                + [arc(ri, j) for j in range(NS - 1, 0, -1)] + [F.at(mid - ri, -.02)])
        prism(m, poly, z0, z1, "coffer")
        for j in range(1, NS):
            th = math.pi * j / NS
            dx, dy = -math.cos(th) * F.d[0] - math.sin(th) * F.n[0], -math.cos(th) * F.d[1] - math.sin(th) * F.n[1]
            rc = ri
            rect(m, C[0] + dx * rc, C[1] + dy * rc, .2, .13, z0 + .01, z1 - .01, math.atan2(dy, dx), "st-light")
    F.ring_arch(m, mid, ZS, R - .25, R + .45, -.12, .18, "st-light", NS)        # the archivolt
    # the broken pediment over the centre, a pedestal in its break, the attic behind
    half, rise = R + 1.4, 2.4
    for s in (-1, 1):
        u0, u1 = mid + s * half, mid + s * 1.8
        F.slab(m, [(u0, Z1), (u1, Z1), (u1, Z1 + rise * (half - 1.8) / half)], -.7, .3, "st")
    F.box(m, mid - 1.2, mid + 1.2, -.95, .12, Z1 - .02, Z1 + 1.5, "st-light")


def strand_front(site, m, S):
    """The Strand front: the straight-sided recess, its entrance, the entablature bridging it and the pediment."""
    u0, u1 = S.L / 2 - 4.0, S.L / 2 + 4.0
    back = Edge(S.at(u0, -3.0), S.at(u1, -3.0))
    g = back.ground(site)
    back.window(m, 4.0, g + .05, g + 4.4, 2.2, w=.08)
    windows(site, m, back, (2.0, 6.0), [r for r in ROWS if g + 4.6 < r[0] and r[1] < 43.0])
    windows(site, m, S, [u for u in bays(S.L, 3.4, 1.0) if u < u0 - 1.0 or u > u1 + 1.0], [r for r in ROWS if r[1] < 43.0])
    S.box(m, u0 - .5, u1 + .5, -3.05, .35, 43.4, Z1 + .12, "st-light")
    S.pediment(m, u0 - .9, u1 + .9, Z1, 2.2, -.7, .3, "st")


def screen(site, m, poly, n, base, main):
    """A three-bay colonnade screen: a two-storey body 2 m behind its front, four columns, the entablature and a balustrade."""
    i = max(range(4), key=lambda k: Edge(poly[k], poly[(k + 1) % 4]).n[0] * n[0] + Edge(poly[k], poly[(k + 1) % 4]).n[1] * n[1])
    E = Edge(poly[i], poly[(i + 1) % 4])
    body = [(p[0] - n[0] * 2.0, p[1] - n[1] * 2.0) if k in (i, (i + 1) % 4) else p for k, p in enumerate(poly)]
    prism(m, body, base - .07, 25.9, "st")
    prism(m, offset(body, .08), base - .02, RUST - .1, "st-shade")
    g = E.ground(site)
    for k in range(4):
        E.column(m, .6 + k * (E.L - 1.2) / 3, -.9, g - .1, 24.45, .4)
    E.box(m, .02, E.L - .02, -2.05, .22, 24.4, 25.6, "st-light")
    E.box(m, .02, E.L - .02, -.1, .3, 25.55, 26.45, "st-light")
    inner = Edge(*(body[i], body[(i + 1) % 4]))
    for u in bays(inner.L, 3.0, .8):
        inner.window(m, u, max(g + .9, 19.4), 21.8, 1.2, w=.08)
    for k in range(4):
        F = Edge(body[k], body[(k + 1) % 4])
        if k != i and F.L > 4 and F.n[0] * n[0] + F.n[1] * n[1] > -.5 and not inside(main, F.at(F.L / 2, .5)):
            windows(site, m, F, bays(F.L, 3.4, 1.0), [r for r in ROWS if r[1] < 24.0])


def make(site):
    m = KitMesh()
    main, F, S, west, east = plan(site)
    base, body = main_block(site, m, main, F, S, (west, east))
    kingsway_front(site, m, F, body)
    strand_front(site, m, S)
    for poly in (west, east):
        screen(site, m, poly, F.n, base, main)
    return m


if __name__ == "__main__":
    build(NAME, make, 15000, FINISH)
