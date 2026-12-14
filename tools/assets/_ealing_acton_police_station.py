"""Acton Police Station, 250 High Street, Acton W3 (not listed; the owner's pick; OSM osm-318887955 "MPS Acton").

What the open photographs show (look-only, not traced or measured: Wikimedia Commons "Acton police station (44219).jpg",
"Acton Police Station - geograph.org.uk - 2766918.jpg", "- 6120049.jpg" and "- 4059378.jpg"): a modern station, no Edwardian
red-brick part on this site. To the High Street a three-level entrance block clad in pale grey square tiles: a fully glazed ground
floor under a blue fascia band, glazed double doors in the middle, a suspended glass canopy hung on tie rods (two of them meeting in
a V over the doors), a blue sign panel above it, a blank tiled first floor, and a top storey set back and a little narrower, with a
ribbon of green-tinted windows under a hung sunshade. Beside it to the east a cream-buff three-storey flat-roofed block of the
1960s-70s with near-continuous rows of white-framed, green-tinted windows, set back behind a sunken forecourt; a blue lamp on a black cast-iron
standard at the entrance block's east corner and a flagpole in front of the buff block. West of the entrance a gated vehicle way, an
orange-brick three-storey wing with a roof railing set back behind the neighbour (the painted-brick two-storey building with sashes
on the pavement is the neighbour, outside this outline), and single-storey garages round the rear yard. OSM's "mansard" is wrong:
every roof is flat behind a coping.

Heights from the EA 1 m LiDAR (ealing_survey.json and the DSM across the plan): the entrance block's lower part 29.5 m OD (the DSM's
front strip), its top storey 32.35, set back about 1.5 m; the buff block's parapet 32.5 over a sunken front at 20.8 m; the orange
wing 33.1; a low range in front of the orange wing 26.2; the rear garages 25.1 and 26.1; a rooftop plant room on the buff block's
east end reaching the survey's top (35.11). No crest, badge or force name: the sign carries only a plain POLICE (the owner's
direction); the blue lamp is a lamp. Built by ealing_landmarks.py.
"""
import math

NAME = "acton-police-station"
INSCRIPTIONS = [("POLICE", "Owner's direction 2026-12-14 (W5 brief): plain POLICE word on the entrance sign, no crest or force name")]
PALETTE = {"aps-tile": "dedcd5", "aps-joint": "b9b6ae", "aps-buff": "cbb68e", "aps-brick": "c4673e", "aps-green": "8cc4b5",
           "aps-blue": "22409a", "aps-lamp": "3a63c8", "aps-steel": "a9afb4", "aps-canopy": "c3ddd6", "aps-coping": "5d5f63",
           "aps-roof": "7d7b77", "aps-cream": "e3d49c", "aps-planter": "d6cdb9", "aps-dark-brick": "3b3532"}

GE = 22.2      # m OD: the entrance block's forecourt (DTM)
GW = 20.8      # m OD: the buff block's sunken front and ground floor (DTM)
E_LOW, E_TOP = GE + 7.3, 32.35          # the entrance block's tiled lower part and its top storey
W_E_TOP, W_W_TOP, LOW_TOP = 32.5, 33.1, 26.2


def build(p):
    from _barnes_sun_inn_barnes import offset
    from civic import opening, wall
    from city_landmarks import box, lathe, obox, prism, rod
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .25
    v = [tuple(q) for q in p["outline"]]

    def along(a, b, t):
        return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])

    def meet(a, b, c, d):
        """Where line a-b crosses line c-d."""
        r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
        t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
        return along(a, b, t)

    def roof(ring, top, color, foot=0.0, ds=None):
        """Walls to top under a dark coping rim and a grey membrane (a clockwise ring; offset > 0 moves an edge in)."""
        n = len(ring)
        prism(m, ring, base + foot, top - .1, color)
        prism(m, offset(ring, ds or [-.03] * n), top - .16, top + .05, "aps-coping")
        prism(m, offset(ring, [.35] * n), top, top + .09, "aps-roof")

    # ---- the plan (clockwise rings, outline order) ----
    # the entrance block between the outline's front bay sides, as deep as its east side; the front-west low range and the orange
    # wing behind it, split on a line 3.65 m in from the outline's front edge (the DSM's 10 m front there); the buff block east of
    # and behind the entrance block; the garages round the yard
    b2 = along(v[3], v[2], math.dist(v[4], v[5]) / math.dist(v[3], v[2]))
    ent = offset([b2, v[3], v[4], v[5]], [0, 0, 0, -.3])
    k = (v[2][0] - v[1][0], v[2][1] - v[1][1])
    k = (-k[1] / math.hypot(*k) * 3.65, k[0] / math.hypot(*k) * 3.65)          # v1 -> v2's left normal: inward
    f1, f2 = (v[1][0] + k[0], v[1][1] + k[1]), (v[2][0] + k[0], v[2][1] + k[1])
    p1, p2 = meet(f1, f2, v[0], v[1]), meet(f1, f2, v[8], b2)
    west = offset([v[0], p1, p2, v[8], v[9], v[17]], [0, 0, -.3, 0, 0, 0])
    low = offset([p1, v[1], v[2], b2, p2], [0, 0, -.3, -.3, -.3])
    east = [v[5], v[6], v[7], v[8], b2]
    kk = (v[15][0] + (v[16][0] - v[15][0]) * (v[10][0] - v[15][0]) / (v[16][0] - v[15][0]),
          v[15][1] + (v[16][1] - v[15][1]) * (v[10][0] - v[15][0]) / (v[16][0] - v[15][0]))
    garages = offset([v[9], v[10], kk, v[16], v[17]], [0, -.3, 0, 0, -.3])
    block = [v[10], v[11], v[12], v[13], v[14], v[15], kk]
    axis = math.atan2(v[5][1] - v[6][1], v[5][0] - v[6][0])                  # the buff block's front, west to east reversed

    # ---- the buff block: three storeys of white-framed green window runs, a rooftop plant room ----
    roof(east, W_E_TOP, "aps-buff")
    obox(m, -24.0, 4.8, 5.0, 2.3, W_E_TOP - .2, p["top"] - .12, axis, "aps-steel")
    obox(m, -24.0, 4.8, 5.15, 2.45, p["top"] - .14, p["top"], axis, "aps-coping")
    obox(m, -1.0, 10.5, 1.6, 1.1, W_E_TOP - .2, W_E_TOP + 1.4, axis, "aps-steel")

    def pane(x, z, w, h, transom=True):
        opening(m, x, 0, z, w, h, "aps-green", trim="white")
        if transom:
            box(m, x - w / 2 + .1, x + w / 2 - .1, -.1, -.03, z + h * .4, z + h * .4 + .07, "white")

    floors = (GW + .9, GW + 4.4, GW + 8.0)
    with wall(m, v[5], v[6]) as w:              # the High Street front
        for i in range(8):                     # near-continuous runs: wide frames on thin piers, a mullion in each
            x = -10.5 + i * 3.0
            for z in floors:
                h = 1.75 if z > GW + 1 else 1.6
                pane(x, z, 2.75, h)
                box(m, x - .03, x + .03, -.11, -.04, z + .1, z + h - .1, "white")
    with wall(m, v[6], v[7]) as w:              # the east end
        for x in (-3.3, 0.0, 3.3):
            for z in floors:
                pane(x, z, 1.6, 1.7)
    with wall(m, v[7], v[8]) as w:              # the yard side
        for i in range(10):
            for z in floors:
                pane(-15.3 + i * 3.4, z, 1.6, 1.7, transom=False)

    # ---- the orange-brick wing, its roof railing and a cream stair strip by the entrance block ----
    roof(west, W_W_TOP, "aps-brick", .06)
    with wall(m, west[1], west[2]) as w:
        box(m, w / 2 - 2.6, w / 2 - .5, -.12, .05, LOW_TOP - .3, W_W_TOP + .2, "aps-cream")
        for z in (LOW_TOP + .5, LOW_TOP + 3.9):
            opening(m, w / 2 - 1.55, -.12, z, .9, 1.5, "aps-green", trim="white")
        for i in range(int(w / 1.5) + 1):
            x = -w / 2 + .3 + i * (w - 3.3) / int(w / 1.5)
            box(m, x - .025, x + .025, .25, .3, W_W_TOP - .05, W_W_TOP + 1.1, "iron")
        box(m, -w / 2 + .3, w / 2 - 2.8, .24, .31, W_W_TOP + 1.05, W_W_TOP + 1.12, "iron")
    with wall(m, v[8], v[9]) as w:              # the yard side
        for i in range(8):
            for z in (GE + .9, GE + 4.4, GE + 7.8):
                opening(m, -11.9 + i * 3.4, 0, z, 1.5, 1.7, "aps-green", trim="white")
    with wall(m, v[0], v[1]) as w:              # the west side, over the neighbours
        for i in range(11):
            for z in (GE + 4.4, GE + 7.8):
                opening(m, -18.0 + i * 3.6, 0, z, 1.5, 1.7, "aps-green", trim="white")
    with wall(m, v[17], v[0]) as w:
        for x in (-2.2, 2.2):
            for z in (GE + .9, GE + 4.4, GE + 7.8):
                opening(m, x, 0, z, 1.5, 1.7, "aps-green", trim="white")

    # ---- the low range in front of the wing (behind the gated way) and the garages round the yard ----
    roof(low, LOW_TOP, "aps-dark-brick", .04)
    with wall(m, v[1], v[2]) as w:              # its street face: a plinth, a band under the coping, barred windows, doors
        box(m, -w / 2 - .02, w / 2 + .02, -.06, .03, base + .07, 22.95, "aps-coping")
        box(m, -w / 2 - .02, w / 2 + .02, -.05, .03, LOW_TOP - .65, LOW_TOP - .45, "aps-coping")
        box(m, w / 2 - 4.2, w / 2 - .8, -.07, .05, GE + .05, GE + 3.0, "aps-steel")
        opening(m, -2.0, 0, 22.4, 1.1, 2.3, "wood-dark", trim="aps-coping")
        for x in (-6.0, -4.4, -.2, 1.4):
            opening(m, x, 0, 23.6, 1.1, 1.3, "glass", trim="aps-coping")
            for k in (-.2, .2):
                box(m, x + k - .02, x + k + .02, -.1, -.03, 23.7, 24.8, "iron")
    roof(garages, 25.1, "stock", .03)
    roof(block, 26.1, "stock", .05)
    with wall(m, v[9], v[10]) as w:
        for i in range(7):
            x = -w / 2 + 2.2 + i * (w - 4.4) / 6
            box(m, x - 1.3, x + 1.3, -.06, .05, GE + .02, GE + 2.4, "aps-steel")
    with wall(m, v[10], v[11]) as w:
        for x in (-3.5, 3.5):
            box(m, x - 1.3, x + 1.3, -.06, .05, GE + .02, GE + 2.4, "aps-steel")

    # ---- the entrance block: a recessed glazed ground floor, tiled walls, the canopy, the sign, the set-back top storey ----
    prism(m, offset(ent, [.04, .45, .04, -.03]), base + .02, GE + 3.2, "aps-tile")
    prism(m, ent, base + .01, GE + .04, "slab")
    prism(m, ent, GE + 3.15, E_LOW - .1, "aps-tile")
    prism(m, offset(ent, [-.03] * 4), E_LOW - .16, E_LOW + .05, "aps-coping")
    top = offset(ent, [1.0, 1.5, .4, 0])
    prism(m, top, E_LOW, E_TOP - .1, "aps-tile")
    prism(m, offset(top, [-.03, -.03, -.03, -.06]), E_TOP - .16, E_TOP + .05, "aps-coping")
    prism(m, offset(top, [.35] * 4), E_TOP, E_TOP + .09, "aps-roof")

    def joints(w, z0, z1, y=0.0, cx=0.0, pitch=.75, course=.6):
        """The cladding's square tile grid: proud joint strips, the uprights and the courses at different depths."""
        n = int(w / pitch)
        for i in range(1, n):
            x = cx - w / 2 + i * w / n
            box(m, x - .012, x + .012, y - .008, y + .02, z0 + .02, z1 - .02, "aps-joint")
        for j in range(1, int((z1 - z0) / course)):
            box(m, cx - w / 2 + .02, cx + w / 2 - .02, y - .016, y + .025, z0 + j * course - .012, z0 + j * course + .012, "aps-joint")

    with wall(m, v[3], v[4]) as w:
        half = w / 2
        joints(w, GE + 3.25, E_LOW - .2)
        # the ground floor: dark glazing behind steel mullions, glazed double doors, a blue fascia band over
        box(m, -half + .1, half - .1, .38, .5, GE + .04, GE + 3.15, "glass")
        for x in (-4.4, -3.2, -2.0, 2.0, 3.2, 4.4):
            box(m, x - .03, x + .03, .33, .4, GE + .02, GE + 3.18, "aps-steel")
        box(m, -half + .12, half - .12, .34, .41, GE + 2.35, GE + 2.42, "aps-steel")
        for x in (-half + .25, -1.3, 1.3, half - .25):
            lathe(m, x, .2, [(GE + .04, .11), (GE + 3.17, .11)], "aps-steel", 8)
        box(m, -1.25, 1.25, .3, .4, GE + .02, GE + 2.5, "aps-steel")
        for x in (-.6, .6):
            box(m, x - .52, x + .52, .26, .33, GE + .1, GE + 2.4, "glass")
        box(m, -half - .02, half + .02, -.05, .03, GE + 2.95, GE + 3.25, "aps-blue")
        # the suspended glass canopy: steel arms under the glass, a front edge beam, four tie rods (the middle two in a V)
        box(m, -3.9, 3.9, -2.3, .05, GE + 3.75, GE + 3.83, "aps-canopy")
        box(m, -3.95, 3.95, -2.35, -2.25, GE + 3.7, GE + 3.86, "aps-steel")
        for x in (-3.4, -1.5, 0.0, 1.5, 3.4):
            box(m, x - .06, x + .06, -2.26, .05, GE + 3.55, GE + 3.76, "aps-steel")
        for s in (-1, 1):
            rod(m, (s * 3.5, -.02, GE + 6.6), (s * 3.75, -2.3, GE + 3.84), .02, "aps-steel")
            rod(m, (s * 1.5, -.02, GE + 6.7), (s * 1.5, -2.3, GE + 3.84), .02, "aps-steel")
            rod(m, (s * 1.5, -.02, GE + 6.7), (0, -2.3, GE + 3.86), .02, "aps-steel")
            for x in (s * 3.5, s * 1.5):
                box(m, x - .07, x + .07, -.06, .03, GE + 6.55, GE + 6.85, "aps-steel")
        # the sign: a blue panel, a plain POLICE (no crest, no force name)
        box(m, -1.3, 1.3, -.1, .03, GE + 5.45, GE + 6.25, "aps-blue")
        inscription(m, "POLICE", 2.4, -.08, GE + 5.85, "white", font="sans", cap=.5)
        # the top storey's ribbon of green windows under a hung sunshade
        joints(w - 1.4, E_LOW + .1, E_TOP - .2, y=1.5, cx=.3)
        opening(m, .3, 1.45, GE + 7.45, 6.3, 1.15, "aps-green", trim="aps-steel")
        for i in range(1, 6):
            x = .3 - 3.15 + i * 1.05
            box(m, x - .03, x + .03, 1.3, 1.36, GE + 7.5, GE + 8.55, "aps-steel")
        box(m, -3.3, 3.9, .45, 1.55, GE + 8.85, GE + 8.95, "aps-steel")
        for i in range(7):
            x = -3.0 + i * 1.1
            rod(m, (x, 1.53, GE + 9.55), (x, .55, GE + 8.93), .015, "aps-steel")
        # two low planters with clipped shrubs on the forecourt
        for x0, x1 in ((-half + .2, -1.9), (1.9, half - .2)):
            box(m, x0, x1, -3.6, -2.8, GE - .3, GE + .55, "aps-planter")
            for k2 in range(int((x1 - x0) / 1.3)):
                x = x0 + .65 + k2 * 1.3
                lathe(m, x, -3.2, [(GE + .5, .35), (GE + .85, .55), (GE + 1.15, .3)], "leaf", 6)
    for a, b in ((b2, v[3]), (v[4], v[5])):     # the plain tiled sides, and the top storey's
        with wall(m, a, b) as w:
            joints(w, GE + 3.25, E_LOW - .2)
    for a, b in ((top[0], top[1]), (top[2], top[3])):
        with wall(m, a, b) as w:
            joints(w, E_LOW + .1, E_TOP - .2)

    # ---- the blue lamp on its cast-iron standard and the flagpole, in front of the buff block ----
    d = ((v[4][0] - v[3][0]) / math.dist(v[3], v[4]), (v[4][1] - v[3][1]) / math.dist(v[3], v[4]))
    lx, ly = v[4][0] + .9 * d[0] + .4 * d[1], v[4][1] + .9 * d[1] - .4 * d[0]
    z = GE    # the lantern stands level with the sign in the photographs: the standard rises from the forecourt's level
    lathe(m, lx, ly, [(base, .2), (z + .5, .2), (z + .75, .13), (z + 1.0, .09), (z + 5.4, .07)], "iron", 8)
    box(m, lx - .35, lx + .35, ly - .03, ly + .03, z + 4.95, z + 5.02, "iron")
    lathe(m, lx, ly, [(z + 5.35, .08), (z + 5.45, .2), (z + 6.0, .28)], "aps-lamp", 4)
    lathe(m, lx, ly, [(z + 5.98, .31), (z + 6.05, .31), (z + 6.3, .1), (z + 6.55, .03)], "iron", 4)
    fx, fy = lx + 2.4 * d[0] - 2.2 * d[1], ly + 2.4 * d[1] + 2.2 * d[0]
    lathe(m, fx, fy, [(base, .18), (20.95, .18), (21.0, .06), (29.6, .035)], "white", 6)
    lathe(m, fx, fy, [(29.58, .07), (29.72, .07)], "gold", 6)
    return m
