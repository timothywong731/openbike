"""The Cabinet Office, 70 Whitehall (OSM way 1105485949), Historic England 1267063 (Grade I), "Treasury Buildings (Cabinet Office
and Privy Council Office)": Soane's Privy Council and Board of Trade offices (1824-27), refronted by Sir Charles Barry (1845-47).
The list entry's Whitehall range: three storeys over a basement, attics to the end pavilions, 23 windows wide including 5-window
terminal pavilions; a rusticated ground floor with ashlar above; engaged Corinthian columns through the first and second floors; a
deep main entablature with an enriched frieze; a balustraded parapet with carved urn finials; panelled pilasters to the pavilions'
attics; Portland stone and slate roofs.

Built by district_landmarks.py (`bespoke`) on its plot (districts.json "cabinet-office"): the same outline, site and origin, so the
placement in game is unchanged. The plot's first edge is the Whitehall front, south (Downing Street) to north (Dover House). The EA
1 m LiDAR DSM (TQ3079 tiles, cached under tools/worldbuild/data/raw/lidar) gives the rest: the south pavilion 19 m long and the
north 21 m (23.2-23.8 m OD at their attic parapets), the centre's balustrade at 20.9 m OD, the front range's roof ridges 25-26 m
about 11 m behind the face, the courtyards west of the range at 2-7 m (outside the outline), Kent's block behind at 25-28 m.
The pavilions keep the outline's face; the centre is set 0.6 m back, so its engaged columns stand within the footprint (lane rule).
The window bays sit 0.2 m behind the face (reveals), so the rich materials read their glass and the night lights light them.
Sources: content/landmarks/SOURCES.md.
"""
from _albert_bridge_burlington_house import along, arch, frame, lbox, lslab, off, pt, tidy
from city_landmarks import arcade, ccw, clip, lathe, prism, solid
from urban import COLORS, linear

# Art bible section 2: Portland ashlar at about 0.85 of the table's albedo (a landmark face square to the sun clips at #ebddc4), a
# shade for the rustication and plinth, a lighter one for the projecting order and mouldings; slate and lead as the table has them,
# so the rich materials read them as roofs.
FINISH = {"co-stone": "d9ccb3", "co-shade": "c9bba2", "co-light": "e6d8bd", "co-slate": "897f80", "co-lead": "b0aeb7",
          "co-sash": "e8dbc0", "co-door": "2a2f2b"}

BAYS, PAV = 23, 5
Z_PL = 4.4                      # plinth (basement) top
SILL0, SPRING, HA = 5.3, 7.6, .85   # ground-storey arched windows: sill, springing, half-width
BAND = (9.6, 10.1)              # string course over the rusticated storey
W1, W2, HW = (10.9, 14.2), (15.9, 17.6), .72   # first and second floor windows, half-width
ENT = (18.0, 19.25)             # architrave and enriched frieze
COR = 20.22                     # top of the main cornice; centre body 20.2
BAL = 21.1                      # balustrade top (LiDAR 20.9)
ATTIC, WA, HWA = 23.0, (21.0, 22.2), .55   # pavilion attic top and windows
E = .03                         # runs stop short of a neighbour's face: no coplanar ends


def paint():
    for k, v in FINISH.items():
        COLORS[k] = tuple(linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4))


def gbox(m, f, u0, u1, w0, w1, z0, z1):
    prism(m, [pt(f, u0, w0), pt(f, u1, w0), pt(f, u1, w1), pt(f, u0, w1)], z0, z1, "glass", True)


def gslab(m, f, section, w0, w1):
    solid(m, [[(*pt(f, u, w), z) for u, z in section] for w in (w0, w1)], "glass", True)


def sash(m, f, c, hw, wf, z0, z1, rail):
    """A recessed sash: glass 0.17 m behind the face, its edges let into the reveals, a mullion and a meeting rail."""
    gbox(m, f, c - hw - .03, c + hw + .03, wf + .17, wf + .21, z0 - .03, z1 + .03)
    lbox(m, f, c - .04, c + .04, wf + .14, wf + .19, z0 - .05, z1 + .05, "co-sash")
    lbox(m, f, c - hw - .02, c + hw + .02, wf + .13, wf + .2, rail - .04, rail + .04, "co-sash")


def skin(m, f, cs, u0, u1, wf, z0, z1, rows, hw):
    """A wall layer 0.3 m deep from the face wf: piers between the window columns, spandrels between the windows."""
    edges = [u0] + [x for c in cs for x in (c - hw, c + hw)] + [u1]
    for a, b in zip(edges[::2], edges[1::2]):
        lbox(m, f, a, b, wf, wf + .3, z0, z1, "co-stone")
    stops = [z0 + .01] + [z for r in rows for z in r] + [z1 - .01]
    for c in cs:
        for a, b in zip(stops[::2], stops[1::2]):
            lbox(m, f, c - hw - .02, c + hw + .02, wf + .02, wf + .28, a, b, "co-stone")


def ground(m, f, cs, u0, u1, wf, door):
    """The rusticated ground storey: round-arched windows in a 0.3 m arcade, dado, sill, keystone and channelled courses."""
    lbox(m, f, u0, u1, wf - .1, wf + .3, 2.3, Z_PL, "co-shade")
    arches = [(c - HA, c + HA, SPRING, SPRING + HA) for c in cs]
    lslab(m, f, arcade(u0, u1, Z_PL, BAND[0], arches, 4), wf, wf + .3, "co-stone")
    for c in cs:
        lbox(m, f, c - .22, c + .22, wf - .12, wf + .1, SPRING + HA - .25, SPRING + HA + .6, "co-light")
        if c == door:
            lbox(m, f, c - HA - .03, c + HA + .03, wf + .12, wf + .22, Z_PL - .1, SPRING - .05, "co-door")
            lbox(m, f, c - .03, c + .03, wf + .09, wf + .15, Z_PL - .05, SPRING - .08, "co-shade")
            gslab(m, f, arch(c, HA + .04, SPRING - .1, SPRING, 4), wf + .17, wf + .21)
            lbox(m, f, c - 1.3, c + 1.3, wf - .45, wf + .12, 3.2, 3.98, "co-shade")
            lbox(m, f, c - 1.15, c + 1.15, wf - .2, wf + .14, 3.25, 4.2, "co-shade")
            continue
        lbox(m, f, c - HA - .05, c + HA + .05, wf + .12, wf + .27, Z_PL - .1, SILL0, "co-shade")
        gslab(m, f, arch(c, HA + .04, SILL0 - .05, SPRING, 4), wf + .17, wf + .21)
        lbox(m, f, c - .04, c + .04, wf + .14, wf + .19, SILL0 - .08, SPRING + HA + .05, "co-sash")
        lbox(m, f, c - HA - .02, c + HA + .02, wf + .13, wf + .2, SPRING - .08, SPRING, "co-sash")
        lbox(m, f, c - HA - .15, c + HA + .15, wf - .08, wf + .15, SILL0 - .12, SILL0 + .06, "co-light")
    # Channelled courses on the piers between the arches, and two full courses over the keystones.
    cuts = [(c - HA - .1, c + HA + .1) for c in cs]
    for z in (5.0, 5.8, 6.6, 7.4, 8.15):
        a = u0 + E
        for c0, c1 in cuts + [(u1 - E, u1)]:
            if c0 - a > .2:
                lbox(m, f, a, c0, wf - .04, wf + .02, z, z + .09, "co-shade")
            a = c1
    lbox(m, f, u0 + E, u1 - E, wf - .04, wf + .02, 9.25, 9.34, "co-shade")


def upper(m, f, cs, u0, u1, wf, pav):
    """First and second floors: aedicules with alternating pediments on consoles over the first floor, eared architraves above."""
    skin(m, f, cs, u0, u1, wf, BAND[1] - .05, ENT[0] + .05, (W1, W2), HW)
    for k, c in enumerate(cs):
        for (z0, z1), rail in ((W1, (W1[0] + W1[1]) / 2 + .2), (W2, (W2[0] + W2[1]) / 2)):
            sash(m, f, c, HW, wf, z0, z1, rail)
            for s in (-1, 1):
                lbox(m, f, c + s * (HW + .09) - .11, c + s * (HW + .09) + .11, wf - .12, wf + .05, z0 - .15, z1 + .15, "co-light")
            lbox(m, f, c - HW - .3, c + HW + .3, wf - .2, wf + .07, z0 - .3, z0 - .1, "co-light")
        z = W1[1] + .15
        lbox(m, f, c - HW - .35, c + HW + .35, wf - .3, wf + .05, z, z + .25, "co-light")
        for s in (-1, 1):
            lbox(m, f, c + s * (HW + .27) - .08, c + s * (HW + .27) + .08, wf - .22, wf + .02, W1[1] - .5, z + .02, "co-stone")
        w = HW + .42
        if k % 2:
            head = [(c - w, z + .23), (c + w, z + .23), (c, z + .95)]
        else:   # segmental
            head = [(c - w, z + .23), (c + w, z + .23)] + [(c + w * (1 - i / 3), z + .23 + .55 * (1 - (i / 3 - 1) ** 2))
                                                           for i in range(1, 6)]
        lslab(m, f, head, wf - .28, wf + .08, "co-light")
        lbox(m, f, c - HW - .26, c + HW + .26, wf - .14, wf + .09, W2[1] + .1, W2[1] + .3, "co-light")
    if pav:
        for u in [u0 + .42] + [c + 1.94 for c in cs[:-1]] + [u1 - .42]:
            lbox(m, f, u - .3, u + .3, wf - .18, wf + .1, BAND[1] - .07, ENT[0] - .4, "co-light")
            lbox(m, f, u - .38, u + .38, wf - .28, wf + .12, ENT[0] - .45, ENT[0] + .03, "co-light")
        return []
    cols = [u0 + .52] + [u0 + k * (u1 - u0) / len(cs) for k in range(1, len(cs))] + [u1 - .52]
    for u in cols:
        lbox(m, f, u - .5, u + .5, wf - .5, wf + .1, BAND[1] - .07, BAND[1] + .35, "co-shade")
        x, y = pt(f, u, wf - .06)
        lathe(m, x, y, [(10.4, .46), (10.62, .46), (10.75, .38), (16.95, .32), (17.0, .34), (17.7, .47)], "co-light", 8)
        lbox(m, f, u - .5, u + .5, wf - .55, wf + .1, 17.68, ENT[0] + .03, "co-light")
    return cols


def crown(m, f, cs, u0, u1, wf, ends):
    """Entablature with frieze panels, modillion cornice; u-runs overhang the outer corners (ends) so the cornice returns."""
    a, b = u0 - ends[0], u1 + ends[1]
    along(m, f, a + E, b - E, [(wf + .32, ENT[0]), (wf - .15, ENT[0]), (wf - .15, 18.45), (wf - .22, 18.5), (wf - .08, 18.56),
                               (wf - .08, ENT[1]), (wf + .32, ENT[1])], "co-stone")
    for c in cs:
        lbox(m, f, c - 1.2, c + 1.2, wf - .12, wf - .02, 18.65, 19.12, "co-light")
    along(m, f, a + E, b - E, [(wf + .31, ENT[1]), (wf - .12, ENT[1]), (wf - .12, 19.4), (wf - .28, 19.55), (wf - .28, 19.62),
                               (wf - .82, 19.62), (wf - .82, 19.95), (wf - .92, 20.08), (wf - .92, COR), (wf + .31, COR)], "co-light")
    for c in cs:
        for u in (c - 1.3, c, c + 1.3):
            lbox(m, f, u - .1, u + .1, wf - .76, wf - .2, 19.45, 19.64, "co-stone")


def urn(m, f, u, w, z):
    x, y = pt(f, u, w)
    lathe(m, x, y, [(z - .02, .2), (z + .15, .2), (z + .22, .12), (z + .45, .3), (z + .75, .27), (z + .9, .14), (z + 1.05, .16),
                    (z + 1.25, .03)], "co-light", 6)


def balustrade(m, f, cs, cols, u0, u1, wf):
    lbox(m, f, u0 + 2 * E, u1 - 2 * E, wf - .25, wf + .35, COR - .07, 20.4, "co-stone")
    lbox(m, f, u0 + 3 * E, u1 - 3 * E, wf - .22, wf + .3, 20.9, BAL, "co-stone")
    for u in cols:
        lbox(m, f, u - .3, u + .3, wf - .28, wf + .28, 20.36, BAL + .1, "co-stone")
    for c in cs:
        for j in range(7):
            x = c + (j - 3) * .4
            lbox(m, f, x - .075, x + .075, wf - .12, wf + .03, 20.38, 20.92, "co-light")
    for i, u in enumerate(cols):
        if i % 2 == 0 or i == len(cols) - 1:
            urn(m, f, u, wf, BAL + .1)


def attic(m, f, cs, u0, u1, wf, ends):
    """The pavilion's attic: square windows between panelled pilasters, its cornice and a blocking course."""
    skin(m, f, cs, u0, u1, wf, COR - .05, ATTIC + .02, (WA,), HWA)
    for c in cs:
        sash(m, f, c, HWA, wf, *WA, (WA[0] + WA[1]) / 2)
        lbox(m, f, c - HWA - .2, c + HWA + .2, wf - .1, wf + .05, WA[0] - .18, WA[0] - .02, "co-light")
    for u in [u0 + .42] + [c + 1.94 for c in cs[:-1]] + [u1 - .42]:
        for s in (-1, 1):
            lbox(m, f, u + s * .26 - .06, u + s * .26 + .06, wf - .12, wf + .05, COR - .02, ATTIC - .05, "co-light")
        lbox(m, f, u - .21, u + .21, wf - .06, wf + .04, COR - .01, ATTIC - .07, "co-stone")
    a, b = u0 - ends[0], u1 + ends[1]
    along(m, f, a + E, b - E, [(wf + .32, ATTIC), (wf - .1, ATTIC), (wf - .25, ATTIC + .15), (wf - .55, ATTIC + .3),
                               (wf - .55, ATTIC + .45), (wf + .32, ATTIC + .45)], "co-light")
    lbox(m, f, a + .3, b - .3, wf - .15, wf + .5, ATTIC + .42, ATTIC + .9, "co-stone")


def plain(m, a, b):
    """A rear or return face: three rows of flush sashes and a string course under the lowest top (20.2 m)."""
    f = frame(a, b)
    length = f[6]
    if length < 6:
        return
    n = max(1, round((length - 2) / 3.9))
    for k in range(n):
        c = 1 + (length - 2) * (k + .5) / n
        for z0, z1 in ((5.3, 8.0), (10.9, 13.8), (15.9, 17.6)):
            gbox(m, f, c - .68, c + .68, -.05, .03, z0, z1)
    for z0, z1 in ((9.6, 9.95), (19.6, 20.05)):
        lbox(m, f, 1.0, length - 1.0, -.15, .05, z0, z1, "co-stone")


def cabinet_office(m, p):
    paint()
    # The generic massing district_landmarks.build laid first is replaced: this builds its own plan pieces.
    m.verts.clear()
    m.faces.clear()
    m.finishes.clear()
    g = p["ground"]
    out = ccw([tuple(v) for v in p["outline"]])
    a, b = tuple(p["outline"][0]), tuple(p["outline"][1])
    F = frame(a, b)
    L = F[6]
    P = L / BAYS
    U0, U1 = PAV * P, (BAYS - PAV) * P
    u = lambda q: (q[0] - F[0]) * F[2] + (q[1] - F[1]) * F[3]
    w = lambda q: (q[0] - F[0]) * F[4] + (q[1] - F[1]) * F[5]
    feet = iter(g - 1.8 - .004 * k for k in range(10))

    def part(poly, z1, roof=None):
        poly = tidy(poly)
        prism(m, poly, next(feet), z1, "co-stone")
        if roof:
            prism(m, off(poly, -.4), z1 - .02, z1 + .25, roof)

    rest = clip(out, lambda q: u(q) - U0)
    part(clip(clip(out, lambda q: U0 - u(q)), lambda q: w(q) - .25), ATTIC)
    part(clip(clip(clip(rest, lambda q: U1 - u(q)), lambda q: w(q) - .85), lambda q: 17 - w(q)), 20.2)
    part(clip(clip(clip(rest, lambda q: u(q) - U1), lambda q: w(q) - .25), lambda q: 17 - w(q)), ATTIC)
    part(clip(rest, lambda q: w(q) - 17), 22.0, "co-lead")

    cs = [(k + .5) * P for k in range(BAYS)]
    door = cs[BAYS // 2]
    for u0, u1, wf, bays, ends in ((0, U0 - E, 0, cs[:PAV], (.9, 0)), (U0 + E, U1 - E, .6, cs[PAV:-PAV], (0, 0)),
                                   (U1 + E, L, 0, cs[-PAV:], (0, .9))):
        pav = wf == 0
        ground(m, F, bays, u0, u1, wf, door)
        along(m, F, u0 - ends[0] + E, u1 + ends[1] - E, [(wf + .32, BAND[0]), (wf - .3, BAND[0]), (wf - .3, 9.9), (wf - .4, 10.0),
                                                          (wf - .4, BAND[1]), (wf + .32, BAND[1])], "co-light")
        cols = upper(m, F, bays, u0, u1, wf, pav)
        crown(m, F, bays, u0, u1, wf, ends)
        if pav:
            attic(m, F, bays, u0, u1, wf, ends)
            r0, r1 = (u0 + .6, u1 - .6)
            ring = lambda d0, d1, w0, w1: [pt(F, d0, w0), pt(F, d1, w0), pt(F, d1, w1), pt(F, d0, w1)]
            solid(m, [[(*q, ATTIC - .05) for q in ring(r0, r1, .8, 16.2)], [(*q, 25.6) for q in ring(r0 + 3.4, r1 - 3.4, 8, 11.5)]],
                  "co-slate")
        else:
            balustrade(m, F, bays, cols, u0, u1, wf)
            along(m, F, U0 - 4.5, U1 + 4.5, [(1.3, 20.15), (16.3, 20.15), (11.0, 25.5)], "co-slate")
            for k in (7, 10, 13, 16):
                lbox(m, F, k * P - .9, k * P + .9, 10.4, 11.6, 24.0, 26.4, "co-stone")
                lbox(m, F, k * P - 1.0, k * P + 1.0, 10.3, 11.7, 26.4, 26.6, "co-light")
    # Kent's block behind: a hipped slate roof over the lead flats.
    solid(m, [[(x, y, z) for x, y in r] for r, z in (([(-33, -9.5), (-17, -9.5), (-17, 17), (-33, 17)], 22.2),
                                                       ([(-27, -3.5), (-23, -3.5), (-23, 11), (-27, 11)], 26.5))], "co-slate")
    for i in range(1, len(out)):
        plain(m, out[i], out[(i + 1) % len(out)])
