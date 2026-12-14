"""St Margaret Pattens, Rood Lane at Eastcheap (Historic England 1286593, grade I; OSM osm-141329939): Wren, 1684-87, the tower and
spire 1698-1702. The list entry: a rectangular body with a north aisle and a north-west tower; the stone exterior now painted, with
round-arched windows and a parapet hiding the roof; the west front on Rood Lane with a central doorway and a large round-arched window;
the tower carrying an octagonal lead-covered spire. thehistoryoflondon.co.uk: a square Portland stone tower protruding at the
north-west corner, pinnacles on each corner, the octagonal panelled lead spire rising to 200 ft above the ground, the third highest of
the City churches; early 18th-century buildings stand between the church and Eastcheap (the DSM shows them south of the outline).
Look-only Commons photographs (not traced): "Rood Lane and St Margaret Pattens" (CC BY 4.0), "South side of church" (CC BY-SA 3.0),
"Northwest View of the Tower on the Church of St Margaret Pattens (01)" (CC BY-SA 4.0).

Built in the body's own frame: u along the OSM outline's long sides (west, Rood Lane, is +u), v across (+v south, towards Eastcheap),
then turned into the survey frame. From the outline: the body 23.6 by 13.3 m and the tower 6.2 m square north of its west end, its
west face in line with the west front. From the EA 1 m DTM: the ground 15.6-15.8 m OD along Rood Lane, falling east to 12.5 at the
east end (11.2 at the lowest point), so the plinth steps down in four lengths. From the DSM: the body's parapet 29.9-30.6 and a
hidden roof to 31; the tower's balustrade 48-50 (the 5 m wide block of 48-53 m over the tower). The 1 m DSM loses the slender spire
at 63.2 m (13 m over the balustrade), so the vane's height is the cited 200 ft (TOPS). From the photographs: the tower's four stages
(an oculus in each of the lower three, louvred belfry openings), the balustrade, the corner pinnacles, the spire's two tiers of
lucarnes and its round vents, the gilt ball finial and vane, and the body's pedimented west front, quoins and window rhythm.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import box, lathe, pointed, prism, slab_x, solid
from urban import KitMesh

FINISH = {"smp-portland": "d3cbb8", "smp-portland-shade": "b7ae9b", "smp-render": "c6b28d", "smp-lead": "67696e",
          "smp-lead-light": "878990", "smp-shadow": "403b36"}
INSCRIPTIONS = {}
TOPS = {"st-margaret-pattens": (76.76, "the vane: 200 ft (60.96 m) over the ground at the tower's foot on Rood Lane, 15.8 m OD on the "
                                       "EA DTM (stmargaretpattens.org, The Building: 'its 200-ft high spire'; thehistoryoflondon.co.uk: "
                                       "'rises to 200 feet above ground'); the 1 m LiDAR DSM's 63.17 m maximum loses the needle-thin "
                                       "upper spire 13 m over the tower's balustrade")}

STONE, SHADE, RENDER, LEAD, LEAD2, DARK, PANE, GILT = ("smp-portland", "smp-portland-shade", "smp-render", "smp-lead",
                                                      "smp-lead-light", "smp-shadow", "window-dark", "gilt")
G = 15.8                                   # the tower's foot on Rood Lane (EA DTM 15.72-15.86), the cited height's datum
TOP = TOPS["st-margaret-pattens"][0]       # G + 200 ft
W, S, E, N = 0.0, math.pi / 2, math.pi, -math.pi / 2     # outward normals of the four wall directions (+u west, +v south)


def feat(m, o, ang, sec, n0, n1, color):
    """A section in (s, z) on the wall through o = (u, v) whose outward normal points at ang (s runs 90 degrees anticlockwise of
    the normal), run out from n0 to n1 off the wall."""
    c, s = math.cos(ang), math.sin(ang)
    pt = lambda a, n, z: (o[0] + n * c - a * s, o[1] + n * s + a * c, z)
    solid(m, [[pt(a, n0, z) for a, z in sec], [pt(a, n1, z) for a, z in sec]], color)


def disc(m, o, ang, z, r, n0, n1, color, sides=12):
    c, s = math.cos(ang), math.sin(ang)
    m.beam((o[0] + n0 * c, o[1] + n0 * s, z), (o[0] + n1 * c, o[1] + n1 * s, z), r, color, sides)


def rect(a, b, z0, z1):
    return [(a, z0), (b, z0), (b, z1), (a, z1)]


def arched(a, b, z0, z1, d=0.0):
    """A round-headed opening from a to b, sill z0, crown z1, grown by d all round."""
    zs = z1 - (b - a) / 2
    return [(a - d, z0 - d), (b + d, z0 - d), (b + d, zs)] + list(reversed(pointed(a - d, b + d, zs, z1 + d, 4))) + [(a - d, zs)]


def window(m, o, ang, w, z0, z1):
    """A round-headed window: its stone architrave, the dark glass, a sill and a keystone."""
    feat(m, o, ang, arched(-w / 2, w / 2, z0, z1, .16), -.05, .06, STONE)
    feat(m, o, ang, arched(-w / 2, w / 2, z0, z1), -.06, .08, PANE)
    feat(m, o, ang, rect(-w / 2 - .3, w / 2 + .3, z0 - .42, z0 - .1), -.07, .16, STONE)
    feat(m, o, ang, rect(-.2, .2, z1 - .12, z1 + .32), -.08, .12, STONE)
    zs = z1 - w / 2                                            # the glazing bars: a mullion and two transoms
    feat(m, o, ang, rect(-.04, .04, z0 + .02, z1 - .15), -.02, .1, SHADE)
    for t in (1 / 3, 2 / 3):
        z = z0 + (zs - z0) * t
        feat(m, o, ang, rect(-w / 2 + .03, w / 2 - .03, z - .04, z + .04), -.03, .11, SHADE)


def oculus(m, o, ang, z, r):
    disc(m, o, ang, z, r + .18, -.13, .07, STONE)
    disc(m, o, ang, z, r, -.14, .09, PANE)


def doorway(m, o, ang, w, z0, z1, arch=False):
    """A doorway: the dark door, a moulded architrave and, for a square-headed one, a segmental pediment on brackets."""
    sec = arched if arch else (lambda a, b, lo, hi, d=0.0: rect(a - d, b + d, lo, hi + d))
    feat(m, o, ang, sec(-w / 2, w / 2, z0 - .03, z1, .2), -.09, .17, STONE)
    feat(m, o, ang, sec(-w / 2, w / 2, z0, z1), -.1, .2, DARK)
    if not arch:
        h = w / 2 + .55
        feat(m, o, ang, rect(-h, h, z1 + .2, z1 + .55), -.11, .34, STONE)          # the entablature
        seg = [(h * math.cos(t), z1 + .5 + .55 * math.sin(t)) for t in (math.pi * i / 6 for i in range(1, 6))]
        feat(m, o, ang, [(h + .06, z1 + .5), (h + .06, z1 + .62)] + seg + [(-h - .06, z1 + .62), (-h - .06, z1 + .5)], -.12, .3, STONE)


def lucarne(m, cx, cy, ang, apothem, zb, w, h, roof):
    """A gabled lucarne on a spire face: the body from inside the spire to apothem(zb) + 0.35, its gable and a dark louvred light."""
    front, back = apothem(zb) + .35, apothem(zb + h + roof) - .3
    feat(m, (cx, cy), ang, rect(-w / 2, w / 2, zb, zb + h), back, front, LEAD)
    feat(m, (cx, cy), ang, [(-w / 2 - .08, zb + h - .04), (w / 2 + .08, zb + h - .04), (0, zb + h + roof)], back, front + .08, LEAD)
    feat(m, (cx, cy), ang, rect(-w * .3, w * .3, zb + .18, zb + h - .12), front - .05, front + .04, DARK)
    for k in (1, 2):
        z = zb + .18 + (h - .3) * k / 3
        feat(m, (cx, cy), ang, rect(-w * .27, w * .27, z - .04, z + .04), front - .02, front + .08, LEAD2)


def st_margaret_pattens(p):
    out = [tuple(q) for q in p["outline"]]
    # outline: 0 SE, 1 NE, 2 the north wall meets the tower, 3 the tower's NE, 4 its NW, 5 SW; the long sides 0-5 and 1-2 run parallel
    th = (math.atan2(out[5][1] - out[0][1], out[5][0] - out[0][0]) + math.atan2(out[2][1] - out[1][1], out[2][0] - out[1][0])) / 2
    cs, sn = math.cos(th), math.sin(th)
    loc = [(x * cs + y * sn, -x * sn + y * cs) for x, y in out]
    UE, UW = (loc[0][0] + loc[1][0]) / 2, (loc[4][0] + loc[5][0]) / 2
    VS, VN = (loc[0][1] + loc[5][1]) / 2, (loc[1][1] + loc[2][1]) / 2
    TE, TN = (loc[2][0] + loc[3][0]) / 2, (loc[3][1] + loc[4][1]) / 2
    TW, TS = UW + .05, VN + .05            # the tower stands 5 cm proud of the west front
    tu, tv = (TE + TW) / 2, (TN + TS) / 2
    vc = (VN + VS) / 2
    base = p["ground_min"] - .2
    m = KitMesh()

    # ---- the body: rendered walls, stepped stone plinth, cornice, parapet, hidden roof -------------------------------------------
    box(m, UE, UW, VN, VS, base + .05, 29.45, RENDER)
    # the plinth's four lengths, each 0.4 m over the highest DTM along its walls (east end 12.5, Rood Lane 15.8 m OD)
    for u0, u1, top in ((UE - .1, -8.5, 14.05), (-8.48, -4.5, 14.9), (-4.48, -.5, 15.7), (-.48, UW + .1, 16.2)):
        box(m, u0, u1, VN - .1, VS + .1, base, top, SHADE)
    box(m, UE - .25, UW + .25, VN - .25, VS + .25, 29.4, 29.85, STONE)
    ring = lambda d, u1: [(u1, VN - d), (u1, VN + .4 + d), (UE + .4 + d, VN + .4 + d), (UE + .4 + d, VS - .4 - d), (u1, VS - .4 - d),
                          (u1, VS + d), (UE - d, VS + d), (UE - d, VN - d)]
    prism(m, ring(0, UW - .3), 29.8, 30.55, RENDER)
    prism(m, ring(.06, UW - .35), 30.5, 30.7, STONE)
    slab_x(m, [(VN + .3, 30.4), (VS - .3, 30.4), (vc, 31.25)], UE + .3, UW - .4, "lead-dark")
    # the west front's pediment: tympanum, raking cornice (a chevron), its oculus
    ZP = 32.2
    k = (ZP - 29.8) / (vc - VN)
    slab_x(m, [(VN, 29.75), (VS, 29.75), (vc, ZP)], UW - .5, UW, RENDER)
    rake = lambda v: 29.8 + k * (abs(VN - vc) - abs(v - vc))
    lo, hi = VN - .3, VS + .3
    slab_x(m, [(lo, rake(lo) - .1), (vc, ZP - .1), (hi, rake(hi) - .1), (hi, rake(hi) + .35), (vc, ZP + .35), (lo, rake(lo) + .35)],
           UW - .55, UW + .3, STONE)
    oculus(m, (UW, vc), W, 31.0, .42)
    # quoins at the body's three free corners, long and short blocks alternating
    for cu, cv, du, dv, z0 in ((UW, VS, -1, -1, 16.3), (UE, VS, 1, -1, 14.15), (UE, VN, 1, 1, 14.15)):
        z, i = z0, 0
        while z + .55 < 29.4:
            la, lb = (.9, .5) if i % 2 == 0 else (.5, .9)
            box(m, *sorted((cu - du * .05, cu + du * lb)), *sorted((cv - dv * .05, cv + dv * la)), z, z + .55, STONE)
            z, i = z + .62, i + 1
    # west front on Rood Lane: the central doorway under its big window, a window and oculus either side
    doorway(m, (UW, vc), W, 1.7, 15.55, 19.4)
    window(m, (UW, vc), W, 2.3, 20.9, 27.6)
    for dv in (-4.3, 4.3):
        window(m, (UW, vc + dv), W, 1.8, 19.0, 25.6)
        oculus(m, (UW, vc + dv), W, 27.6, .6)
    # south side (towards Eastcheap): the west bay's door, two oculi and a tablet, then four windows with oculi over
    doorway(m, (UW - 2.4, VS), S, 1.5, 15.45, 18.7)
    oculus(m, (UW - 2.4, VS), S, 22.6, .8)
    feat(m, (UW - 2.4, VS), S, rect(-.85, .85, 24.2, 25.0), -.15, .06, STONE)
    oculus(m, (UW - 2.4, VS), S, 26.9, .7)
    for u in (4.6, .3, -4.0, -8.3):
        window(m, (u, VS), S, 1.9, 19.4, 26.2)
        oculus(m, (u, VS), S, 28.05, .5)
    for u in (.6, -3.7, -8.0):                                 # north side
        window(m, (u, VN), N, 1.9, 19.4, 26.2)
        oculus(m, (u, VN), N, 28.05, .5)
    window(m, (UE, vc), E, 2.6, 18.6, 26.8)                     # east end
    for dv in (-4.0, 4.0):
        oculus(m, (UE, vc + dv), E, 25.5, .8)

    # ---- the tower: four stages of Portland stone ------------------------------------------------------------------------------
    box(m, TE, TW, TN, TS, base + .05, 47.0, STONE)
    box(m, TE - .1, TW + .1, TN - .1, TS - .03, base, 16.25, SHADE)                  # its plinth
    for z0, z1 in ((29.55, 29.97), (35.15, 35.57), (40.35, 40.77)):              # string courses between the stages
        box(m, TE - .22, TW + .22, TN - .22, TS + .22, z0, z1, STONE)
    box(m, TE - .15, TW + .15, TN - .15, TS + .15, 46.9, 47.3, SHADE)          # the top cornice in two steps
    box(m, TE - .32, TW + .32, TN - .32, TS + .32, 47.25, 47.72, STONE)
    box(m, TE - .12, TW + .12, TN - .12, TS + .12, 47.68, 48.02, STONE)        # the balustrade's plinth and the tower's roof
    faces = ((W, (TW, tv)), (E, (TE, tv)), (N, (tu, TN)), (S, (tu, TS)))
    doorway(m, (TW, tv), W, 1.5, 15.7, 19.6, arch=True)
    feat(m, (TW, tv), W, rect(-.8, .8, 21.2, 22.4), -.15, .05, SHADE)          # the blank tablet over the door
    feat(m, (tu, TN), N, rect(-.8, .8, 21.2, 22.4), -.15, .05, SHADE)
    for ang, o in faces:
        if ang != S:                                                            # the south face is the body's below 30 m
            oculus(m, o, ang, 26.9, .75)
        oculus(m, o, ang, 32.5, .75)
        oculus(m, o, ang, 37.9, .7)
        # the belfry: a louvred opening in an architrave under a little cornice
        feat(m, o, ang, rect(-.95, .95, 41.75, 45.75), -.05, .06, SHADE)
        feat(m, o, ang, rect(-.7, .7, 42.0, 45.5), -.06, .08, DARK)
        for i in range(6):
            z = 42.3 + i * .55
            feat(m, o, ang, rect(-.68, .68, z - .05, z + .05), -.02, .12, SHADE)
        feat(m, o, ang, rect(-1.15, 1.15, 45.72, 46.05), -.07, .22, STONE)
    # the balustrade: pedestals at the corners carrying the pinnacles, a rail and nine balusters a side
    corners = [(TE + .3, TN + .3), (TW - .3, TN + .3), (TW - .3, TS - .3), (TE + .3, TS - .3)]
    for x, y in corners:
        box(m, x - .45, x + .45, y - .45, y + .45, 47.6, 49.25, STONE)
        box(m, x - .52, x + .52, y - .52, y + .52, 49.2, 49.38, SHADE)
        lathe(m, x, y, [(49.3, .4), (49.85, .4), (49.85, .31), (55.0, .05)], STONE, 8)
        lathe(m, x, y, [(54.85, .08), (55.07, .15), (55.28, .09), (55.45, .02)], STONE, 6)
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        dx, dy = (x1 - x0), (y1 - y0)
        L = math.hypot(dx, dy)
        nx, ny = dy / L, -dx / L                                                # outward: the corners run anticlockwise
        ox, oy = nx * .3, ny * .3                                               # the rail's line, 0.3 out from the corners' line
        a, b = (x0 + ox, y0 + oy), (x1 + ox, y1 + oy)
        rail = [(a[0] - nx * .12, a[1] - ny * .12), (b[0] - nx * .12, b[1] - ny * .12), (b[0] + nx * .12, b[1] + ny * .12),
                (a[0] + nx * .12, a[1] + ny * .12)]
        prism(m, rail, 48.68, 48.92, STONE)
        for i in range(1, 10):
            t = .5 / L + (1 - 1 / L) * i / 10
            cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            box(m, cx - .08, cx + .08, cy - .08, cy + .08, 47.98, 48.72, STONE)

    # ---- the spire: octagonal, lead, ribbed at the arrises, two tiers of lucarnes and round vents, the gilt finial and vane -------
    R0, ZB, ZT, RT = 2.45, 49.5, 74.3, .16
    r = lambda z: R0 + (RT - R0) * (z - ZB) / (ZT - ZB)
    apothem = lambda z: r(z) * math.cos(math.pi / 8)
    lathe(m, tu, tv, [(47.9, R0), (ZB, R0), (ZT, RT)], LEAD, 8)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        p0 = (tu + (r(ZB) + .02) * math.cos(a), tv + (r(ZB) + .02) * math.sin(a), ZB)
        z1 = 73.4
        p1 = (tu + (r(z1) + .02) * math.cos(a), tv + (r(z1) + .02) * math.sin(a), z1)
        m.beam(p0, p1, .07, LEAD2, 4)
    for ang in (W, S, E, N):
        lucarne(m, tu, tv, ang, apothem, 52.6, 1.15, 1.75, .95)
        lucarne(m, tu, tv, ang, apothem, 66.3, .55, .75, .45)
        disc(m, (tu, tv), ang, 60.3, .38, apothem(60.3) - .15, apothem(60.3) + .07, LEAD2, 10)
        disc(m, (tu, tv), ang, 60.3, .26, apothem(60.3) - .16, apothem(60.3) + .1, DARK, 10)
    lathe(m, tu, tv, [(74.15, .24), (74.45, .24)], GILT, 8)                    # the collar
    lathe(m, tu, tv, [(74.4, .12), (74.68, .3), (74.95, .35), (75.22, .3), (75.45, .1)], GILT, 8)        # the ball
    lathe(m, tu, tv, [(75.4, .08), (75.6, .08), (75.7, .19), (75.88, .21), (76.03, .16), (76.1, .05)], GILT, 8)
    m.beam((tu, tv, 76.0), (tu, tv, TOP), .035, GILT, 4)
    box(m, tu + .02, tu + .95, tv - .015, tv + .015, 76.12, 76.48, GILT)        # the vane
    box(m, tu - .7, tu - .02, tv - .02, tv + .02, 76.27, 76.33, GILT)

    m.verts = [(u * cs - v * sn, u * sn + v * cs, z) for u, v, z in m.verts]
    return m


MODELS = {"st-margaret-pattens": st_margaret_pattens}
