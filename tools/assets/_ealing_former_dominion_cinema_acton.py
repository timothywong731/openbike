"""The former Dominion cinema, High Street, Acton, 1936-7 by F. E. Bromige (Grade II, Historic England list entry 1385098; OSM
osm-543985620).

The list entry: a tall, symmetrical Moderne front of brown facing brick and render; three pairs of entrance doors under a
cantilevered glazed canopy; twin vertical fins rising from the canopy and curving inward to carry a cornice; Art Deco metal
balustrades to the balconies; stair-tower windows and the top fascia later covered; a brick side return with pilasters expressing
the steel frame; a pitched roof over the auditorium. Proportions from look-only photographs (Geograph 2205378 and 2767387, CC BY-SA
2.0; the 1937 view on Cinema Treasures; none traced): two brick towers with rounded outer corners, each with a tall rendered strip
over its old curved stair window; between them, set back, two glazed bow windows under small balconies either side of a tall
central window, the canopy below and the white curved fascia above. Today the bays under the canopy are closed by white roller
shutters.

Heights from ealing_survey.json and the EA 1 m DSM read across the plan in the survey frame: the ground at the front 13.05 m OD (the
survey's ground, 13.76, is behind); the towers' tops 28.7, the recessed centre and its fascia 27.6-27.9, a raised stair block behind
the east tower 30.3, the auditorium's roof 30.4 at its front falling to 26.7 at its back. The front is parallel to the High Street
but the auditorium behind is turned 20 degrees to it, and OSM's quad is only the auditorium: the DSM puts the front block in front of
its front edge (3 m deep at the west end, 9.5 m at the east), so the front block is built there, past the outline. Behind the
outline's back edge the DSM has a lower stage end (23.1 m OD, 6 m deep) and a lean-to (20.2): both are cut. No lettering: the 1937
name sign does not survive and later operators' names are never modelled. Built by ealing_landmarks.py.

The model is built in the survey frame (x across, +x west; y along the bearing, +y south toward the High Street; z metres OD).
"""
import math

NAME = "former-dominion-cinema-acton"
INSCRIPTIONS = []   # no historic carved or cast lettering survives; operators' names are never lettered
PALETTE = {
    "dom-brick": "8a4a36", "dom-brick-dark": "5b3027", "dom-render": "ece9e0", "dom-shutter": "d6d5cf", "dom-roof": "5d5a58",
}

G = 13.05                        # the ground along the front (DTM), m OD
BASE = 12.75                     # every part's foot
FACE = 19.4                      # the towers' faces, frame y
EAST, WEST = (-15.3, -11.1), (-0.7, 3.6)   # the towers' spans across, frame x
XC = (EAST[1] + WEST[0]) / 2     # the centre line of the front
RECESS = 18.6                    # the centre's wall face
R = 1.2                          # the towers' rounded outer corners
TOWER, CENTRE, STAIR = 28.7, 27.6, 30.3       # tops, m OD
ROOF = (30.4, 26.7)              # the auditorium's roof at the outline's front and back edges
CANOPY = (G + 3.5, G + 4.3)


def arc(cx, cy, r, a0, a1, n=6):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def build(p):
    from city_landmarks import box, obox, prism, solid
    from urban import KitMesh

    m = KitMesh()
    out = [tuple(q) for q in p["outline"]]               # front west, front east, back east, back west (counter-clockwise)
    (fwx, fwy), (fex, fey) = out[0], out[1]
    slope = (fwy - fey) / (fwx - fex)
    edge = lambda x: fey + slope * (x - fex)              # the outline's front edge, frame y at x
    ln = math.hypot(fwx - fex, fwy - fey)
    nx, ny = (fey - fwy) / ln, (fwx - fex) / ln           # inward from the front edge
    depth = sum((q[0] - fex) * nx + (q[1] - fey) * ny for q in out[2:]) / 2
    roof = lambda x, y: ROOF[0] + (ROOF[1] - ROOF[0]) * ((x - fex) * nx + (y - fey) * ny) / depth

    # ---- the auditorium on OSM's outline: brick walls under a roof falling to the back, pilasters along both sides --------------
    solid(m, [[(x, y, BASE) for x, y in out], [(x, y, roof(x, y)) for x, y in out]],
          ["dom-brick"] * (len(out) + 1) + ["dom-roof"])

    def on_edge(a, b, t, half, deep, proud, z0, z1, color):
        """A box on the outline's edge a-b at t metres along it, its outer face proud of the wall."""
        L = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        cx, cy = a[0] + dx * t + dy * (proud - deep / 2), a[1] + dy * t - dx * (proud - deep / 2)
        obox(m, cx, cy, half, deep / 2, z0, z1, math.atan2(dy, dx), color)
        return cx, cy

    for a, b in ((out[1], out[2]), (out[3], out[0])):    # the east and west sides
        L = math.dist(a, b)
        bays = 7
        for k in range(bays + 1):
            t = 1.0 + (L - 2.0) * k / bays
            x, y = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
            on_edge(a, b, t, .35, .4, .22, BASE - .05, roof(x, y) - .35, "dom-brick")
            on_edge(a, b, t, .3, .4, .25, BASE - .06, p["ground"] + 1.0, "dom-brick-dark")   # their plinths
    a, b = out[3], out[0]                                 # two doors in the west side, toward the side street
    L = math.dist(a, b)
    for k in (3, 5):                                      # between the pilasters
        on_edge(a, b, 1.0 + (L - 2.0) * (k + .5) / 7, .9, .2, .06, BASE - .07, p["ground"] + 2.3, "black")
    on_edge(out[2], out[3], math.dist(out[2], out[3]) / 2, 12.0, .3, .12, roof(*out[2]) - .4, roof(*out[2]) - .1, "dom-brick-dark")

    # ---- the front block, past the outline's front edge, square to the street ----------------------------------------------------
    def tower(x0, x1, outer, grow=0.0):
        """A tower's plan: its back on the outline's front edge (0.6 m into the auditorium), its outer front corner rounded; grow
        pushes every side out."""
        back = [(x0 - grow, edge(x0) - .6 - grow), (x1 + grow, edge(x1) - .6 - grow)]
        f = FACE + grow
        if outer > 0:                                     # the outer corner at x1 (west)
            return back + arc(x1 - R, FACE - R, R + grow, 0, math.pi / 2) + [(x0 - grow, f)]
        return back + [(x1 + grow, f)] + arc(x0 + R, FACE - R, R + grow, math.pi / 2, math.pi)

    for (x0, x1), outer in ((EAST, -1), (WEST, 1)):
        prism(m, tower(x0, x1, outer), BASE - .01, TOWER, "dom-brick")
        prism(m, tower(x0, x1, outer, .05), TOWER - .02, TOWER + .12, "dom-render")      # a rendered coping
        # the tall rendered strip over the old stair window, round the rounded corner and onto the front
        cx = x1 - R if outer > 0 else x0 + R
        a0, a1 = (-.25, math.pi / 2) if outer > 0 else (math.pi / 2, math.pi + .25)
        ring = arc(cx, FACE - R, R + .07, a0, a1, 8) + arc(cx, FACE - R, R - .06, a1, a0, 8)
        lip = -outer * .2                                 # and 0.2 m along the front
        ends = [(cx + lip, FACE + .07), (cx + lip, FACE - .06)]
        ring = (ring[:9] + [ends[0]] + [ends[1]] + ring[9:]) if outer > 0 else ([ends[1], ends[0]] + ring)
        prism(m, ring, G + 3.3, G + 14.6, "dom-render")
        # the plinth, the poster cases either side of the entrance
        mid = (x0 + x1) / 2 - outer * .5
        box(m, x0 + .1 if outer > 0 else x0 + R, x1 - R if outer > 0 else x1 - .1, FACE - .1, FACE + .08, BASE - .08, G + .45, "dom-brick-dark")
        box(m, mid - 1.0, mid + 1.0, FACE - .05, FACE + .1, G + .7, G + 3.0, "dom-render")
        box(m, mid - .8, mid + .8, FACE - .03, FACE + .14, G + .9, G + 2.8, "black")

    # the stair block behind the east tower (DSM 30.3 m OD)
    prism(m, [(-13.6, edge(-13.6) - .8), (-9.4, edge(-9.4) - .8), (-9.4, 17.2), (-13.6, 17.2)], BASE - .02, STAIR, "dom-brick")
    box(m, -13.65, -9.35, 17.15, 17.25, STAIR - .1, STAIR + .05, "dom-render")

    # the recessed centre between the towers
    cx0, cx1 = EAST[1] - .3, WEST[0] + .3
    prism(m, [(cx0, edge(cx0) - .6), (cx1, edge(cx1) - .6), (cx1, RECESS), (cx0, RECESS)], BASE - .03, CENTRE, "dom-brick")
    x0, x1 = EAST[1], WEST[0]

    # the ground storey: a rendered frame, three shuttered bays, the canopy over them
    box(m, x0 - .05, x1 + .05, RECESS - .1, RECESS + .12, BASE - .04, CANOPY[0] + .05, "dom-render")
    for k in (-1, 0, 1):
        x = XC + 3.25 * k
        box(m, x - 1.3, x + 1.3, RECESS + .05, RECESS + .2, G + .02, G + 3.08, "dom-shutter")
        box(m, x - 1.4, x + 1.4, RECESS + .05, RECESS + .26, G + 3.05, G + 3.3, "dom-render")
    canopy = [(x0 - .3, RECESS - .2), (x1 + .3, RECESS - .2)] + arc(x1 + .3 - 1.5, 21.9 - 1.5, 1.5, 0, math.pi / 2) \
        + arc(x0 - .3 + 1.5, 21.9 - 1.5, 1.5, math.pi / 2, math.pi)
    prism(m, canopy, *CANOPY, "dom-render")

    # the first floor: two bow windows with horizontal glazing bars under balconies with railings, the tall window between,
    # framed by the fins that rise from the canopy to the fascia
    for x in (XC - 3.1, XC + 3.1):
        r = 1.55
        # each half-round's back (its diameter) a few mm apart, inside the wall
        half = lambda rad, z0, z1, color, back, sheen=False: prism(m, arc(x, RECESS - .3 + back, rad, 0, math.pi, 10), z0, z1, color,
                                                                    sheen)
        half(r + .15, CANOPY[1] - .05, CANOPY[1] + .2, "dom-render", 0)                   # the sill
        half(r, CANOPY[1] + .15, G + 8.65, "glass", .01, True)
        for i, z in enumerate((G + 5.3, G + 6.2, G + 7.1, G + 8.0)):
            half(r + .035, z, z + .07, "iron", .02 + .01 * i)
        for t in (.5, 1.2, 1.94, 2.64):
            ux, uy = math.cos(t), math.sin(t)
            box(m, x + ux * (r - .02) - .04, x + ux * (r - .02) + .04, RECESS - .3 + uy * (r - .02) - .04,
                RECESS - .3 + uy * (r - .02) + .04, CANOPY[1] + .18, G + 8.62, "iron")
        half(r + .2, G + 8.6, G + 8.85, "dom-render", .07)                                # the balcony
        rail = arc(x, RECESS - .3, r + .14, 0, math.pi, 10) + arc(x, RECESS - .3, r + .09, math.pi, 0, 10)
        prism(m, rail, G + 9.8, G + 9.86, "iron")
        for i in range(11):
            ux, uy = math.cos(math.pi * i / 10), math.sin(math.pi * i / 10)
            m.beam((x + ux * (r + .115), RECESS - .3 + uy * (r + .115), G + 8.8), (x + ux * (r + .115), RECESS - .3 + uy * (r + .115), G + 9.84),
                   .018, "iron", 4)
        box(m, x - .6, x + .6, RECESS - .05, RECESS + .08, G + 9.0, G + 10.6, "glass", True)   # the window over each balcony
        box(m, x - .7, x + .7, RECESS - .06, RECESS + .13, G + 10.58, G + 10.75, "dom-render")
    box(m, XC - 1.15, XC + 1.15, RECESS - .1, RECESS + .06, CANOPY[1] - .05, G + 11.3, "glass", True)
    k = 0
    while XC - 1.15 + .38 * k <= XC + 1.16:
        u = XC - 1.15 + .38 * k
        box(m, u - .035, u + .035, RECESS - .05, RECESS + .11, CANOPY[1] - .03, G + 11.28, "iron")
        k += 1
    for z in (G + 6.0, G + 8.6):
        box(m, XC - 1.12, XC + 1.12, RECESS - .04, RECESS + .1, z, z + .06, "iron")
    for s in (-1, 1):
        box(m, XC + s * 1.32 - .22, XC + s * 1.32 + .22, RECESS - .12, RECESS + .35, CANOPY[1] - .07, G + 11.4, "dom-render")

    # the curved fascia between the towers, carried on the fins
    front = [(x0 - .15 + (x1 - x0 + .3) * i / 14, 0) for i in range(15)]
    fascia = [(x, FACE + .1 + 1.4 * math.sin(math.pi * i / 14)) for i, (x, _) in enumerate(front)] + [(x1 + .15, RECESS - .3), (x0 - .15, RECESS - .3)]
    prism(m, fascia, G + 11.25, 27.95, "dom-render")
    return m
