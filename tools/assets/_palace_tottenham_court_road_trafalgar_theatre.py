"""The Trafalgar Theatre (the former Whitehall Theatre), 14 Whitehall (Historic England 1259399, II, listed as the Whitehall
Theatre; OSM way 140469329). Edward A. Stone, 1929-30. From the list entry: steel and reinforced concrete clad in brick, with
Portland stone facades to the front and rear; a symmetrical front with bronze windows to the first and second floors linked by
panels set back in chamfered surrounds; a stepped parapet; the rear elevation with arcaded mouldings (here a blind arcade of seven
piers); a stage with a fly tower. No lettering: the theatre's name over the front and on the canopy is not a historic
inscription, and the show banners are left off.

Look from Wikimedia Commons photographs (look-only, never traced): "Trafalgar Theatre facade.jpg" (the front square on: a centre
block of three bays between two lower single-bay wings, all smooth Portland ashlar; three tall round-headed recesses with stepped
reveals, each holding a bronze window, a grey panel with a mask and a second window, under a row of three square second-floor
windows; each wing a tall slot of bronze windows and panels under a small oculus; the centre block's parapet stepped twice; the
black canopy over the doors and the black poster cases in the wings), "Trafalgar Theatre.jpg" and "Trafalgar Theatre corner
view.jpg" (the front between No. 16's red brick and the stone block to the north, flush with both; the centre's shallow
projection) and "London - Trafalgar Theatre - geograph.org.uk - 7765121.jpg" (dusk: the depth of the arched recesses and the
centre's projection seen from the north).

Survey frame (palace_tottenham_court_road_survey.json "trafalgar-theatre"): x across, y along bearing 72.2 deg, +y at Whitehall
(graph centreline at y 23.9, h 5.04). OSM's front is the wings' line at y 13.2-13.7 (the neighbours' fronts too), with the centre
block's 9.3 m drawn 3.2 m further out to y 16.6. The photographs show the centre only about 0.45 m proud and the DSM reads the
band from 13 to 16 m at the canopy's height (about 9.3 m OD), so the front stands on the wings' line, the centre 0.45 m proud, and
OSM's projection is the canopy over paving laid flush on the raised pavement's slope down to the road (the DTM: 5.5-5.7 m OD at
the front, 5.1-5.2 beyond y 15.5). Heights from the EA 1 m LiDAR: the raised pavement 5.6 m OD, the centre's top parapet
20.7-21.1, the foyer roof behind it about 20.5, the auditorium roof 18.3, the stage house 19-21 and the fly tower 22.1-22.2 (y
0-2.7). Storey heights scaled from the square-on photograph (the centre block measures OSM's 9.3 m on it).
"""
import math

from city_landmarks import box, clip, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"trafalgar-theatre"}
FINISH = {"trafalgar-theatre-bronze": "2e2925",   # the bronze window frames (photos: near black)
          "trafalgar-theatre-panel": "77746e",    # the grey metal panels between the windows
          "trafalgar-theatre-black": "1e1d20",    # the canopy and the poster cases
          "trafalgar-theatre-stock": "c2a676",    # the brick-clad side walls, auditorium and fly tower
          "trafalgar-theatre-stone": "ddd0b7",    # the Portland ashlar, weathered a little toward grey-buff (photos)
          "trafalgar-theatre-stone-shade": "c9bca3"}   # its reveals, surrounds and copings
TOPS = {"trafalgar-theatre": (22.2, "EA LiDAR 1 m DSM: the fly tower's flat roof reads 22.1-22.2 m OD (y 0-2.7, x -6 to 4); "
                                    "the survey's 31.31 m top is the taller neighbour on the outline's west edge (x -9.3, y 3)")}

G = 5.60                       # the raised pavement at the front (DTM)
TTH_BASE = 4.99                # under the lowest DTM point (5.08)
XC = -1.37                     # the front's axis
CX0, CX1 = -6.04, 3.30         # the centre block (OSM's projection)
WL, WR = -9.02, 6.51           # the wings' outer ends
WF, CS, CF = 13.40, 13.65, 13.85   # the wings' face, the centre's stepped corner strips, the centre's face
WP = 13.35                     # the window plane in the centre's recesses (the core's face)
TOP = G + 14.0                 # the wings' parapet and the centre's main face
BAYS = [XC + 2.0 * k for k in (-1, 0, 1)]
RO, RI = .71, .42              # the recesses' outer and inner half-widths (stepped reveals)
SILL, SPRING = G + 4.25, G + 8.55
UW0, UW1 = G + 10.81, G + 11.42   # the second-floor windows
DOOR0, DOOR1, DOORH = XC - 3.35, XC + 3.35, G + 2.85
STONE, SHADE = "trafalgar-theatre-stone", "trafalgar-theatre-stone-shade"
BRONZE, PANEL = "trafalgar-theatre-bronze", "trafalgar-theatre-panel"

_tth_n = [0]


def _tth_foot():
    """Each grounded part's own base, 2 mm deeper than the last, so no two bottoms are coplanar."""
    _tth_n[0] += 1
    return TTH_BASE - .002 * _tth_n[0]


def _tth_xz(m, section, y0, y1, color, sheen=False):
    """A convex section in x-z run along y from y0 to y1."""
    solid(m, [[(x, y0, z) for x, z in section], [(x, y1, z) for x, z in section]], color, sheen)


def _tth_arc(cx, r, n=8, z=SPRING):
    return [(cx + r * math.cos(math.pi * (1 - i / n)), z + r * math.sin(math.pi * (1 - i / n))) for i in range(n + 1)]


def _tth_window(m, x0, x1, y, z0, z1, panes):
    """A bronze window: frame on the wall at y, glass panes and bars just proud of it."""
    box(m, x0, x1, y - .04, y + .02, z0, z1, BRONZE)
    for a, b in panes:
        box(m, a, b, y - .03, y + .035, z0 + .06, z1 - .06, "window-dark", True)


def _tth_panel(m, x0, x1, y, z0, z1):
    """A grey metal panel with its small bronze mask."""
    box(m, x0 + .01, x1 - .01, y - .04, y + .05, z0, z1, PANEL)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    box(m, cx - .11, cx + .11, y + .03, y + .1, cz - .22, cz + .25, BRONZE)


def _tth_bay(m, cx):
    """One of the centre's three bays: the stepped arched recess with its windows and panel, the square second-floor window."""
    out, inner = _tth_arc(cx, RO), _tth_arc(cx, RI)
    # the face over the recess: one piece per facet of the arch, up to the second-floor window, and the piece above it
    # (neighbouring pieces alternate their front and back by 2 mm, so abutting parts never share an edge)
    for i, ((xa, za), (xb, zb)) in enumerate(zip(out, out[1:])):
        d = .002 * (1 + i % 2)
        _tth_xz(m, [(xa, za), (xb, zb), (xb, UW0), (xa, UW0)], WP - .05 - d, CF - d, STONE)
    box(m, cx - RO, cx + RO, WP - .054, CF - .004, UW1, TOP, STONE)
    box(m, cx - RO, cx + RO, WP - .054, CF - .004, DOORH, SILL, STONE)
    # the stepped reveal: jambs and a half ring 0.25 m behind the face
    for s in (-1, 1):
        box(m, cx + s * RI, cx + s * RO, WP - .046, CS - .056, SILL, SPRING, SHADE)
    for i, ((xa, za), (xb, zb), (xc, zc), (xd, zd)) in enumerate(zip(inner, inner[1:], out[1:], out)):
        d = .002 * (i % 2)
        _tth_xz(m, [(xa, za), (xb, zb), (xc, zc), (xd, zd)], WP - .04 - d, CS - .05 - d, SHADE)
    # windows, the panel and the fanlight
    x0, x1 = cx - RI + .02, cx + RI - .02
    _tth_window(m, x0, x1, WP, G + 4.38, G + 5.91, [(x0 + .07, cx - .03), (cx + .03, x1 - .07)])
    _tth_panel(m, x0, x1, WP, G + 5.91, G + 7.24)
    _tth_window(m, x0, x1, WP, G + 7.24, SPRING, [(x0 + .07, cx - .03), (cx + .03, x1 - .07)])
    fan = _tth_arc(cx, RI - .025, 6)
    _tth_xz(m, fan, WP - .04, WP + .02, BRONZE)
    _tth_xz(m, _tth_arc(cx, RI - .09, 6, SPRING + .03), WP - .03, WP + .035, "window-dark", True)
    # the second-floor window in its plain reveal, three lights
    w0, w1 = cx - RO + .03, cx + RO - .03
    _tth_window(m, w0, w1, WP, UW0, UW1, [(w0 + .06 + k * .45, w0 + .45 + k * .45) for k in range(3)])
    box(m, cx - RO - .02, cx + RO + .02, CF - .02, CF + .06, UW0 - .08, UW0 + .01, STONE)      # its sill


def _tth_wing(m, x0, x1, slot):
    """A single-bay wing: the slot of bronze windows and panels in a stepped surround, the oculus, the poster case."""
    box(m, x0 + .003, x1 - .003, 12.28, WF - .22, _tth_foot(), TOP - .02, STONE)               # core, face at 13.18
    s0, s1 = slot - .3, slot + .3
    for a, b in ((x0, s0 - .12), (s1 + .12, x1)):
        box(m, a, b, WF - .25, WF, _tth_foot(), TOP, STONE)
    box(m, s0 - .12, s1 + .12, WF - .252, WF - .002, _tth_foot(), G + 2.5, STONE)
    box(m, s0 - .12, s1 + .12, WF - .252, WF - .002, G + 8.62, TOP, STONE)
    # the chamfered surround: an inner step 0.12 m wide, 0.12 m behind the face
    for a, b in ((s0 - .12, s0), (s1, s1 + .12)):
        box(m, a, b, WF - .24, WF - .12, G + 2.5, G + 8.62, SHADE)
    box(m, s0, s1, WF - .238, WF - .122, G + 2.5, G + 2.64, SHADE)
    box(m, s0, s1, WF - .238, WF - .122, G + 8.47, G + 8.62, SHADE)
    y = WF - .22
    _tth_window(m, s0, s1, y, G + 7.24, G + 8.47, [(s0 + .06, s1 - .06)])
    _tth_panel(m, s0, s1, y, G + 5.84, G + 7.24)
    _tth_window(m, s0, s1, y, G + 4.31, G + 5.84, [(s0 + .06, s1 - .06)])
    _tth_panel(m, s0, s1, y, G + 2.64, G + 4.31)
    # the oculus over it: a moulded ring and the glass
    for r, y0, y1, color, sheen in ((.42, WF - .02, WF + .05, SHADE, False), (.3, WF - .01, WF + .08, "window-dark", True)):
        solid(m, [[(slot + r * math.cos(math.tau * k / 12), yy, G + 10.99 + r * math.sin(math.tau * k / 12)) for k in range(12)]
                  for yy in (y0, y1)], color, sheen)
    # the black poster case at the foot
    inner = x1 if x1 < XC else x0
    a, b = (x0 + .18, inner - .3) if x1 < XC else (inner + .3, x1 - .18)
    box(m, a, b, WF - .03, WF + .08, G + .83, G + 2.45, "trafalgar-theatre-black")
    left = x1 < XC                                     # the coping, stopped 6 mm short of the centre block
    box(m, x0 - (.03 if left else -.006), x1 + (-.006 if left else .03), 12.26, WF + .07, TOP - .03, TOP + .12, STONE)


def trafalgar_theatre(p):
    m = KitMesh()
    _tth_n[0] = 0                                     # a second build in one process keeps the same bases
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 11

    # Behind the front: the brick-clad body on OSM's outline to the auditorium roof, the foyer block behind the centre, the stage
    # house and the fly tower; the Portland rear front
    prism(m, clip(out, lambda q: 12.32 - q[1]), _tth_foot(), 18.35, "trafalgar-theatre-stock")
    box(m, CX0 + .04, CX1 - .04, 8.6, 12.4, 18.2, 20.5, "trafalgar-theatre-stock")
    stage = [(-8.99, 2.8), (-5.05, -15.15), (8.87, -15.33), (8.63, 2.15), (6.35, 2.1), (6.35, 2.8)]
    prism(m, stage, 18.25, 20.3, "trafalgar-theatre-stock")
    box(m, -6.0, 4.0, -.6, 2.7, 20.2, 22.2, "trafalgar-theatre-stock")
    rear = [(-5.29, -15.43), (9.11, -15.62), (9.09, -15.3), (-5.2, -15.11)]                    # Portland on the rear wall
    prism(m, rear, _tth_foot(), 20.0, STONE)
    rear_y = lambda x: -15.43 - .0132 * (x + 5.29)                                            # the rear face's line
    piers = [-4.99 + 2.3 * k for k in range(7)]
    for x in piers:                                                                           # the arcade: piers and arches
        box(m, x - .3, x + .3, rear_y(x) - .12, rear_y(x) + .2, _tth_foot(), 19.4, STONE)
    for a, b in zip(piers, piers[1:]):
        c, y = (a + b) / 2, rear_y((a + b) / 2)
        arc = [(c + .85 * math.cos(math.pi * (1 - i / 6)), 17.5 + .85 * math.sin(math.pi * (1 - i / 6))) for i in range(7)]
        for i, ((xa, za), (xb, zb)) in enumerate(zip(arc, arc[1:])):
            d = .002 * (i % 2)
            _tth_xz(m, [(xa, za), (xb, zb), (xb, 19.4), (xa, 19.4)], y - .12 - d, y + .2 - d, STONE)
    prism(m, [(-5.33, -15.5), (9.15, -15.69), (9.13, -15.2), (-5.24, -15.0)], 19.95, 20.4, STONE)

    # The centre block: the core at the window plane, the stepped corner strips, the face between the bays and over the doors
    box(m, CX0 + .003, CX1 - .003, 12.28, WP, _tth_foot(), TOP - .03, STONE)
    for a, b in ((CX0, CX0 + .2), (CX1 - .2, CX1)):
        box(m, a, b, WP - .05, CS, _tth_foot(), TOP, STONE)
    edges = [CX0 + .2] + [x for c in BAYS for x in (c - RO, c + RO)] + [CX1 - .2]
    for a, b in zip(edges[::2], edges[1::2]):                                                 # margins and piers
        for lo, hi in ((a, min(b, DOOR0)), (max(a, DOOR1), b)):
            if hi - lo > .01:
                box(m, lo, hi, WP - .05, CF, _tth_foot(), TOP, STONE)
        lo, hi = max(a, DOOR0), min(b, DOOR1)
        if hi - lo > .01:
            box(m, lo, hi, WP - .052, CF - .002, DOORH, TOP, STONE)
    for c in BAYS:
        _tth_bay(m, c)
    # the stepped parapet: two tiers set back over the centre, the coping on the top one
    box(m, CX0 + .1, CX1 - .1, 12.3, CF - .23, TOP - .05, G + 14.65, STONE)
    box(m, CX0 + .25, CX1 - .25, 12.35, CF - .47, G + 14.6, G + 15.33, STONE)
    box(m, CX0 + .2, CX1 - .2, 12.33, CF - .42, G + 15.3, G + 15.45, SHADE)
    box(m, CX0 + .05, CX1 - .05, CF - .26, CF + .05, TOP - .06, TOP + .1, STONE)              # the face's coping
    # the doors: bronze-framed glass across the foyer front
    _tth_window(m, DOOR0 + .02, DOOR1 - .02, WP, _tth_foot(), DOORH - .02,
                [(DOOR0 + .08 + k * .66, DOOR0 + .66 + k * .66) for k in range(10)])

    for x0, x1, slot in ((WL, CX0, XC - 6.05), (CX1, WR, XC + 6.05)):
        _tth_wing(m, x0, x1, slot)

    # The black canopy over the doors and its row of lamps; under it OSM's projection is paved flush with the ground: the slab's top
    # 3 cm over the DTM at its corners (5.66 and 5.56 m OD at the front wall, 5.19 and 5.08 at the outline's front), so no ends show
    box(m, XC - 5.8, XC + 5.8, 13.26, 16.4, G + 3.22, G + 4.02, "trafalgar-theatre-black")
    box(m, XC - 5.65, XC + 5.65, 15.9, 16.25, G + 3.08, G + 3.23, "warm-glass", True)
    pave = [(-6.14, 13.42, 5.69), (3.21, 13.42, 5.59), (3.21, 16.66, 5.11), (-6.14, 16.66, 5.22)]
    foot = _tth_foot()
    solid(m, [[(x, y, foot) for x, y, _ in pave], [(x, y, z) for x, y, z in pave]], "granite")
    return m


MODELS = {"trafalgar-theatre": trafalgar_theatre}
