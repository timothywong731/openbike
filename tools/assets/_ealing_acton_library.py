"""Acton Public Library, High Street at the Winchester Street corner, Acton (Grade II, Historic England list entry 1390680;
OSM osm-1065872462).

The list entry: 1898-1900 by Maurice B. Adams for John Passmore Edwards; red brick with Bath stone dressings, bandings and carvings,
slate roof, two storeys. The High Street front: two projecting two-storey bays with open segmental pediments anchor the base of a
dramatic gable surmounted by a chimney; the entrance in the eastern bay under two carved consoles (an atlante and a caryatid) with a
cartouche over it inscribed PASSMORE EDWARDS PUBLIC LIBRARY, its western equivalent BOROUGH OF ACTON; Ionic columns flank
triple-arched windows; the pediments hold strapwork cartouches with garlands; mullion and transom windows; the gable has a
scroll-flanked oeil-de-boeuf under an arched recess on a bracket, with large scrolls at its base and apex; an arched doorway in the
western bay; the east range (Winchester Street) was one storey, raised later. Proportions from the list entry and look-only Wikimedia
Commons photographs ("Entrance, Acton Library, Acton High Street W3", Geograph 3599094, Robin Sones, CC BY-SA 2.0; "ActOne Cinema,
Acton High Street - 2025-08-29.jpg"; not traced or measured). The building is a cinema now; no operator name is lettered.

Heights from the EA 1 m LiDAR (ealing_survey.json and the DSM across the plan): the front block under the gable (x -10.8 to 2.4)
has eaves at about 27.1 m OD and its ridge at 32.4, running back from the front to a rear gable 9 m behind; the front gable's
chimney tops out at 35.0 and the rear gable's broad stack at 35.35 (the survey's top); the east range's parapet is at about 27.5;
the hall behind is flat at 26.6. The bays are full-height two-storey projections (not porches), about 1.2 m proud of the outline's front
(the DSM's front edge) and 9.5 m high.
The outline is turned 0.19 degrees off the survey frame: the model is built square to it and turned back. Built by
ealing_landmarks.py.
"""
import math
from contextlib import contextmanager

NAME = "acton-library"
INSCRIPTIONS = [("PASSMORE EDWARDS PUBLIC LIBRARY", "Historic England list entry 1390680: the cartouche over the eastern bay's entrance"),
                ("BOROUGH OF ACTON", "Historic England list entry 1390680: the equivalent cartouche on the western bay")]
PALETTE = {"acton-library-brick": "cd673d",   # the art bible's red brick
           "acton-library-bath": "dcc69c",    # Bath stone, warmer than Portland
           "acton-library-slate": "897f80"}   # the art bible's slate

BRICK, BATH, SLATE = "acton-library-brick", "acton-library-bath", "acton-library-slate"
FL = 18.95             # ground floor; the pavement falls from 18.8 (west) to 18.0 (the Winchester Street corner)
F1 = 23.2              # the first-floor string course
EAVES = 27.1           # the front block's eaves (DSM)
RIDGE = 32.4           # its ridge (DSM)
APEX = 33.0            # the front gable's coping apex, a little over the ridge
HALL = 26.6            # the flat hall roof behind (DSM)
EAST = 27.35           # the east range's parapet, under its coping
XG = 2.4               # the front block's east wall; the east range beyond
REAR = 3.0             # the front block's rear gable (frame y)
BAY_W, BAY_D = 4.0, 1.2


def build(p):
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, rod, slab_y, solid
    from _barnes_sun_inn_barnes import offset
    from _lettering import inscription
    from urban import KitMesh

    m = KitMesh()
    base = p["ground_min"] - .25
    v = [tuple(q) for q in p["outline"]]
    ang = math.atan2(v[5][1] - v[0][1], v[5][0] - v[0][0])
    c, s = math.cos(ang), math.sin(ang)
    q = [(x * c + y * s, -x * s + y * c) for x, y in v]      # the outline squared to the frame (turned back at the end)
    XW, XE, YF = q[0][0], q[5][0], q[0][1]
    GC = (XW + XG) / 2                                      # the gable's middle
    GH = (XG - XW) / 2

    def at_y(a, b, y):
        t = (y - a[1]) / (b[1] - a[1])
        return a[0] + t * (b[0] - a[0]), y

    def at_x(a, b, x):
        t = (x - a[0]) / (b[0] - a[0])
        return x, a[1] + t * (b[1] - a[1])

    def arc(x0, x1, z0, rise, n=8):
        """A segmental arc from (x0, z0) over to (x1, z0), rising rise at the middle."""
        h = (x1 - x0) / 2
        r = (h * h + rise * rise) / (2 * rise)
        t = math.asin(h / r)
        return [((x0 + x1) / 2 + r * math.sin(-t + 2 * t * i / n), z0 + rise - r + r * math.cos(-t + 2 * t * i / n))
                for i in range(n + 1)]

    # ---- the plan: the front block under the gable, the east range on Winchester Street, the flat hall behind ----
    west_rear = at_y(q[0], q[1], REAR)
    hall = [q[1], q[2], q[3], at_x(q[3], q[4], XG), (XG, REAR), west_rear]
    east = [at_x(q[3], q[4], XG), q[4], q[5], (XG, YF)]
    front = [west_rear, (XG, REAR), (XG, YF), q[0]]

    prism(m, offset(q, [-.06] * 6), base, FL + .1, BATH)                # the stone plinth
    prism(m, hall, base + .02, HALL + .05, BRICK)
    prism(m, east, base + .03, EAST, BRICK)
    prism(m, front, base + .04, EAVES, BRICK)
    prism(m, offset(hall, [.35, .35, .35, .35, .35, .35]), HALL, HALL + .1, "lead-dark")
    prism(m, offset(east, [-.06, -.06, -.06, -.06]), EAST, EAST + .15, BATH)
    prism(m, offset(east, [.3, .3, .3, .3]), EAST + .1, EAST + .18, "lead-dark")

    # the slate roof of the front block, between its gables
    roof = [(XW - .3, EAVES - .25), (XG + .3, EAVES - .25), (GC, RIDGE)]
    solid(m, [[(x, y, z) for x, z in roof] for y in (REAR + .2, YF - .3)], SLATE)
    rear_gable = [(XW, HALL - .1), (XG, HALL - .1), (GC, RIDGE + .25)]
    solid(m, [[(x, y, z) for x, z in rear_gable] for y in (REAR - .3, REAR + .35)], BRICK)
    # the rear gable's broad stack (the LiDAR's top) and the ridge's lead
    box(m, GC - 1.0, GC + 1.0, REAR + .1, REAR + 1.4, RIDGE - 1.0, p["top"] - .35, BRICK)
    box(m, GC - 1.15, GC + 1.15, REAR - .05, REAR + 1.55, p["top"] - .35, p["top"], BATH)

    @contextmanager
    def street():
        """The High Street front: local x = -(frame x), local -y toward the pavement (civic's wall convention), y = 0 the wall."""
        start = len(m.verts)
        yield
        m.verts[start:] = [(-x, YF - y, z) for x, y, z in m.verts[start:]]

    def fbox(x0, x1, y0, y1, z0, z1, color):
        """A box in frame x (x0 < x1), front-local y and z."""
        box(m, -x1, -x0, y0, y1, z0, z1, color)

    def window(x, y, z, w, h, lights=2, transom=.66, arch=0, trim=BATH):
        """A stone-dressed window with white mullions and a transom (x in frame x)."""
        opening(m, -x, y, z, w, h, "glass", arch=arch, trim=trim)
        for k in range(1, lights):
            u = x - w / 2 + w * k / lights
            fbox(u - .04, u + .04, y - .1, y - .04, z + .1, z + h - .1, "white")
        if transom:
            fbox(x - w / 2 + .1, x + w / 2 - .1, y - .11, y - .05, z + h * transom - .04, z + h * transom + .04, "white")

    def coping(x0, z0, x1, z1, y0, y1, color=BATH, t=.28):
        """A sloping stone coping from (x0, z0) to (x1, z1), t deep."""
        slab_y(m, [(-x0, z0 - t / 2), (-x1, z1 - t / 2), (-x1, z1 + t / 2), (-x0, z0 + t / 2)], y0, y1, color)

    with street():
        # ---- bandings: stone courses through the ground floor and the front block's first floor ----
        for k in range(7):
            z = FL + .55 + k * .55
            fbox(XW - .02, XE + .06, -.04, .02, z, z + .2, BATH)
        for k in range(5):
            z = F1 + .7 + k * .65
            fbox(XW - .02, 4.25, -.04, .02, z, z + .2, BATH)
        fbox(XW - .05, XE + .14, -.12, .02, F1, F1 + .3, BATH)                # the first-floor string course
        fbox(XW - .05, XG + .04, -.16, .02, EAVES - .3, EAVES + .05, BATH)    # the cornice at the gable's foot
        fbox(XG - .02, XE + .14, -.12, .02, EAST - .45, EAST - .2, BATH)       # the east range's cornice

        # ---- the gable: banded brick, coped in stone, the oeil-de-boeuf and the arched recess, a chimney on the apex ----
        slope = (APEX - EAVES - .25) / GH
        slab_y(m, [(-XW, EAVES - .2), (-XG, EAVES - .2), (-GC, APEX)], -.04, .6, BRICK)
        for z in (28.1, 29.95, 31.35):
            hw = (APEX - z - .22) / slope - .12
            fbox(GC - hw, GC + hw, -.08, .02, z, z + .22, BATH)
        coping(XW - .15, EAVES + .1, GC, APEX + .05, -.12, .62)
        coping(GC, APEX + .05, XG + .15, EAVES + .1, -.1, .64)
        for x in (XW - .2, XG - .55):          # the large scrolls at the gable's feet
            fbox(x, x + .75, -.22, .3, EAVES - .05, EAVES + .55, BATH)
            fbox(x + .1, x + .65, -.3, .2, EAVES + .55, EAVES + .95, BATH)
        # the oeil-de-boeuf between its scrolls
        rod(m, (-GC, .05, 29.0), (-GC, -.14, 29.0), .82, BATH, 12)
        rod(m, (-GC, -.1, 29.0), (-GC, -.2, 29.0), .55, "glass", 12)
        fbox(GC - .55, GC + .55, -.24, -.18, 28.96, 29.04, "white")
        fbox(GC - .03, GC + .03, -.24, -.18, 28.45, 29.55, "white")
        for sgn in (-1, 1):
            fbox(GC + sgn * 1.15 - .18, GC + sgn * 1.15 + .18, -.24, .02, 28.45, 29.6, BATH)
            fbox(GC + sgn * 1.15 - .25, GC + sgn * 1.15 + .25, -.28, .04, 29.45, 29.75, BATH)
        # the arched recess on a cherub-head bracket, a cartouche in it, the scroll under the chimney
        opening(m, -GC, 0, 30.3, 1.1, 1.6, "soot", arch=6, trim=BATH)
        fbox(GC - .28, GC + .28, -.3, -.05, 30.1, 30.55, BATH)
        fbox(GC - .32, GC + .32, -.26, -.05, 30.55, 31.55, BATH)
        fbox(GC - .7, GC + .7, -.3, .2, 31.75, 32.35, BATH)
        # the chimney on the apex: brick with stone bands and a corniced cap
        fbox(GC - .75, GC + .75, -.15, .85, 31.9, 34.55, BRICK)
        for z in (32.75, 33.65):
            fbox(GC - .79, GC + .79, -.19, .89, z, z + .18, BATH)
        fbox(GC - .95, GC + .95, -.32, 1.02, 34.55, 34.8, BATH)
        fbox(GC - .82, GC + .82, -.22, .92, 34.8, 35.0, BATH)

        # ---- the two bays at the gable's base: stone, Ionic columns round triple-arched windows, open segmental pediments ----
        words = {k: t for (t, _), k in zip(INSCRIPTIONS, ("east", "west"))}
        for side, cx in (("east", GC + 3.4), ("west", GC - 3.4)):
            x0, x1 = cx - BAY_W / 2, cx + BAY_W / 2
            bd = -BAY_D
            # the bays' bottoms sit 1 cm apart from each other and from the plinth and bodies (base + 0 to .04), so no two hidden
            # bottom faces are coplanar (the QA counts those as z-fighting)
            fbox(x0, x1, bd, .1, base + .05 + (.01 if side == "west" else 0), EAVES - .25, BATH)
            # ground floor: an arched doorway (the entrance in the east bay, the librarian's former door in the west)
            opening(m, -cx, bd, FL, 1.6, 3.0, "wood-dark", arch=6, trim=BATH)
            for sgn in (-1, 1):
                fbox(cx + sgn * 1.45 - .3, cx + sgn * 1.45 + .3, bd - .12, bd + .02, FL - .05, F1 - .1, BATH)
            # the consoles over the door, an atlante and a caryatid in the east bay (plain corbels in the west)
            for sgn in (-1, 1):
                u = cx + sgn * 1.05
                fbox(u - .18, u + .18, bd - .34, bd + .04, 21.9, 22.85, BATH)
                fbox(u - .13, u + .13, bd - .3, bd - .05, 22.85, 23.1, BATH)
            fbox(x0 - .15, x1 + .15, bd - .42, bd + .02, 23.1, 23.45, BATH)     # the balcony over the door
            for t in range(9):
                u = x0 + .2 + (BAY_W - .4) * t / 8
                lathe(m, -u, bd - .3, [(23.45, .06), (23.6, .09), (23.85, .05), (24.1, .06)], BATH, 4)
            fbox(x0 - .1, x1 + .1, bd - .4, bd - .2, 24.1, 24.25, BATH)
            # the cartouche over the door, lettered as the list entry gives it
            fbox(cx - 1.27, cx + 1.27, bd - .14, bd + .02, 24.35, 25.05, BATH)
            fbox(cx - 1.2, cx + 1.2, bd - .2, bd - .1, 24.4, 25.0, BATH)
            text = words[side].split()
            lines = [" ".join(text[:2]), " ".join(text[2:])] if len(text) > 3 else [words[side]]
            for i, line in enumerate(lines):
                zl = 24.7 + (.15 - .3 * i if len(lines) > 1 else 0)
                inscription(m, line, 2.3, bd - .2, zl, "soot", x=-cx, cap=.14)
            # the first floor: Ionic columns either side of the triple-arched window
            for k in (-1, 0, 1):
                window(cx + k * .72, bd, 25.2, .58, 1.65, lights=1, transom=0, arch=6)
            for sgn in (-1, 1):
                u = cx + sgn * 1.55
                fbox(u - .26, u + .26, bd - .42, bd + .02, 24.25, 25.1, BATH)
                lathe(m, -u, bd - .15, [(25.1, .22), (25.3, .22), (25.35, .16), (26.55, .14), (26.62, .2), (26.8, .24)], BATH, 10)
            fbox(x0 - .12, x1 + .12, bd - .3, bd + .02, 26.8, 27.15, BATH)    # entablature
            # the open segmental pediment, its strapwork cartouche and garlands, a lead top
            ped = arc(-(x1 + .2), -(x0 - .2), 27.15, 1.0)
            slab_y(m, ped, bd - .3, bd + .6, BATH)
            h = BAY_W / 2 + .2
            zc = 27.15 + 1.0 - (h * h + 1.0) / 2.0            # the arc's centre, on the bay's axis
            out = [(u[0] + (u[0] + cx) * .12 / math.hypot(u[0] + cx, u[1] - zc),
                    u[1] + (u[1] - zc) * .12 / math.hypot(u[0] + cx, u[1] - zc)) for u in ped]
            slab_y(m, ped + out[::-1], bd - .36, bd + .65, "lead-dark")     # one crescent: no shared edges between pieces
            fbox(cx - .4, cx + .4, bd - .42, bd - .25, 27.25, 27.95, BATH)
            fbox(cx - .28, cx + .28, bd - .48, bd - .38, 27.35, 27.85, BATH)
            for sgn in (-1, 1):
                rod(m, (-(cx + sgn * .42), bd - .36, 27.8), (-(cx + sgn * 1.2), bd - .36, 27.4), .07, BATH, 4)

        # ---- between the bays: a mullion-and-transom window on each floor ----
        window(GC, 0, FL + .75, 2.0, 2.6, lights=3)
        window(GC, 0, F1 + .8, 1.8, 2.25, lights=3)
        # west of the west bay: a narrow window on each floor
        window(XW + .55, 0, FL + .75, .7, 2.4, lights=1)

        # ---- the east range's High Street front: a narrow bay beside the gable, then the corner bay ----
        window(3.35, 0, FL + .75, 1.1, 2.6, lights=2)
        window(3.35, 0, F1 + .8, 1.1, 2.25, lights=2)
        cx = (4.25 + XE) / 2
        for u in (cx - .95, cx + .95):
            window(u, 0, FL + .7, 1.5, 2.55, lights=2)
        coping(cx - 2.6, 22.45, cx - .35, 23.1, -.2, .035)          # the open pediment over the ground-floor pair
        coping(cx + .35, 23.1, cx + 2.6, 22.45, -.22, .035)
        fbox(cx - .2, cx + .2, -.26, .05, 22.6, 23.15, BATH)
        # the first floor's big window on a stone-capped brick apron
        fbox(cx - 1.65, cx + 1.65, -.45, .02, F1 + .3, F1 + .85, BRICK)
        fbox(cx - 1.75, cx + 1.75, -.52, .02, F1 + .85, F1 + 1.0, BATH)
        window(cx, -.02, F1 + 1.0, 2.5, 2.55, lights=3)

        # the entrance steps
        ex = GC + 3.4
        fbox(ex - 1.1, ex + 1.1, -BAY_D - .6, -BAY_D + .05, base + .1, FL - .2, BATH)
        fbox(ex - .95, ex + .95, -BAY_D - .3, -BAY_D + .08, base + .12, FL, BATH)

    # ---- Winchester Street: banded ground floor, tall first-floor windows; small pediments over the later rear storey ----
    with wall(m, q[4], q[5]) as w:
        mid = (q[4][1] + q[5][1]) / 2
        y0, y1 = q[4][1] - mid, q[5][1] - mid
        for k in range(7):
            z = FL + .55 + k * .55
            box(m, y0 - .02, y1 - .05, -.04, .02, z, z + .2, BATH)
        box(m, y0 - .02, y1 - .05, -.12, .02, F1, F1 + .3, BATH)
        box(m, y0 - .02, y1 - .05, -.12, .02, EAST - .45, EAST - .2, BATH)
        for i, yy in enumerate((9.2, 5.6, 2.0, -1.6, -5.2, -8.8)):
            u = yy - mid
            opening(m, u, 0, FL + .75, 1.5, 2.45, "glass", trim=BATH)
            opening(m, u, 0, F1 + .75, 1.5, 2.5, "glass", trim=BATH)
            box(m, u - .04, u + .04, -.1, -.04, F1 + .85, F1 + 3.15, "white")
            box(m, u - .65, u + .65, -.11, -.05, F1 + 2.35, F1 + 2.43, "white")
            if i >= 3:
                slab_y(m, [(u - 1.1, EAST - .2), (u + 1.1, EAST - .2), (u, EAST + .55)], -.14, .02, BATH)

    # the west side and the back: a few plain sashes
    with wall(m, q[0], q[1]) as w:
        for u in (-8.0, -4.0, 4.0):
            opening(m, u, 0, F1 + .8, 1.2, 2.2, "glass", trim=BATH)

    m.verts = [(x * c - y * s, x * s + y * c, z) for x, y, z in m.verts]
    return m
