"""Acton Town Underground station, Gunnersbury Lane at Bollo Lane (Grade II, Historic England list entry 1263471; OSM osm-3159273).

Charles Holden with Stanley Heaps for the Underground, 1931-32, replacing the District Railway's station when the Piccadilly line was
extended west: a tall box-like ticket hall of red-brown brick on Gunnersbury Lane, six tall windows on the street front in three pairs,
two panes wide by about 17 high in blue-grey bars (horizontal emphasis), a pale concrete frieze and a flat concrete roof slab projecting about a metre all
round; in front and to the north the single-storey wings of shops under one flat concrete canopy, deep (about 2.7 m) along
Gunnersbury Lane and 1 m round the corner into Bollo Lane, with a blue band at its edge; behind, over the cutting, the concourse deck, a concrete footbridge with stair heads down to the
island platforms, and the platforms' flat concrete canopies with glazed roof lanterns; the brick and render staff block on Bollo Lane;
low brick ranges on the south side. The station is built over the cutting (track 15.5 m OD) at the level of the Gunnersbury Lane bridge
(20.9 m OD).

The OSM way's 3 741 m^2 is the whole station: the hall and its wings (west), the concourse deck, the two island platforms and their
canopies, the footbridge, the staff block on Bollo Lane and the south ranges, so each is built here on the outline's own vertices.
Heights from the EA 1 m LiDAR (albert_hall_survey.json and the DSM across the plan): the hall's roof slab 31.6-31.7 m OD (the
survey's top: the hall itself, 10.8 m over the bridge's 20.9, so no TOP), its slab 22 x 11 m about the front; the wings and the
deck 24.4; the platform canopies 20.85 over platforms at 16.45 (rail 15.5); the footbridge 24.0, 3 m wide, with its stair heads on
the islands; the Bollo Lane block's eaves 27.6 rising to a 30.0 ridge (ground 17.0); the south ranges 22.9 and 24.8. Bays,
glazing, frieze and slab proportions from look-only Wikimedia Commons photographs (never traced or measured): "Acton Town Station
2022-01-25.jpg", "Acton Town station (exterior) - Flickr - James E. Petts.jpg", "Acton Town stn building.JPG", "Main building, Acton
Town Underground station - geograph.org.uk - 5561852.jpg", "Acton Town. Bollo Lane Entrance.jpg", "Acton Town stn high
eastbound.JPG", "Acton Town stn westbound District look east.JPG" and "Acton Town. UndergrounD Sign.jpg".

Left off on purpose: the roundels (a trademark) and all lettering. The frieze's UNDERGROUND and ACTON TOWN STATION are enamel sign
panels fitted into the blue band ("Acton Town. UndergrounD Sign.jpg"), not cast or carved, so the band is built plain. The shops'
signs and the posters are left off. The rear (platform-side) windows repeat the front's six: the list entry has "similar windows
at upper level to the rear". The platform slab over the whole outline, tracks included, is a simplification: the rider never sees
into the cutting under the canopies. Built by albert_hall_landmarks.py.
"""
import math

NAME = "acton-town-station"
INSCRIPTIONS = []   # the frieze's words are enamel sign panels, not cast or carved; no roundels (a trademark)
PALETTE = {"ats-brick": "8c5a4c", "ats-brick-dark": "744a40", "ats-concrete": "d3ccbe", "ats-concrete-dark": "aaa397",
           "ats-blue": "283f8f", "ats-frame": "4d5f86", "ats-glass": "c3ccce", "ats-shop": "3c4954", "ats-dark": "2c2a2d",
           "ats-roof": "7f7875", "ats-render": "d8d1c3", "ats-platform": "a7a097", "ats-pipe": "ddd7ca"}

LOW = 16.3            # the parts' feet, inside the platform slab
PLAT = 16.45          # the platforms (rail 15.5 m OD, DTM)
STREET = 20.9         # the Gunnersbury Lane bridge (DSM in front of the hall)
DECK = 24.4           # the wings' and concourse's flat roof (DSM)
CANOPY = (23.8, 24.38)  # the street canopy's slab, from inside the wings' walls out to CANOPY_OUT; the blue band at its edge
BAND = (23.25, 23.8)
HALL = (24.3, 30.1, 30.95, 31.7)   # the hall's brick from the deck, the frieze, the roof slab (DSM 31.6-31.7)
HALL_X, HALL_HW = 0.96, 10.4       # the hall's centre and half width along the front edge (DSM slab u 0.3-23.4 m, less 1 m eaves)
HALL_Y = (3.4, 12.7)               # its depth behind the outline's front edge (DSM slab v 2.4-13.7)
WINDOWS = (24.55, 29.95, 1.88)     # the front's six windows: sill, head, width (photographs: two panes by 17)
PLATFORM_CANOPY = (20.3, 20.85)
BRIDGE = (20.55, 24.0, -7.4, -4.4)  # the footbridge: soffit, roof, x span (DSM 24.0 over x -7.5 to -4.5)
NORTH = (22.5, 27.6, 30.0)         # the Bollo Lane block: render to, eaves, ridge (DSM 27.4-30.1; ground 17.0)
SOUTH, SOUTH_TOWER = 22.9, 24.8
# the street's level at the wings' outline vertices (DTM along Gunnersbury Lane north of the bridge and round into Bollo Lane)
STREET_AT = {13: 19.0, 14: 19.0, 15: 19.3, 16: 19.6, 17: 20.0, 18: 20.5}
FRONT = range(14, 23)   # the street edges (outline vertex i to i + 1) under the canopy
# the canopy's depth past each street edge: 1 m round the Bollo Lane curve (edges 14-16), 2.7 m along Gunnersbury Lane, where the
# DSM keeps the deck's 24.4 m 2.5-3.0 m in front of the outline (edges 17-22) and the photographs show a deep soffit
CANOPY_OUT = [1.0] * 3 + [2.7] * 6


def inset(ring, d):
    """A counter-clockwise ring with every edge moved d metres inward (negative: outward); parallel neighbours keep the offset
    vertex."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        length = math.hypot(x2 - x1, y2 - y1)
        tx, ty = (x2 - x1) / length, (y2 - y1) / length
        lines.append(((x1 - ty * d, y1 + tx * d), (tx, ty)))
    out = []
    for i in range(n):
        (px, py), (rx, ry) = lines[i - 1]
        (qx, qy), (sx, sy) = lines[i]
        c = rx * sy - ry * sx
        if abs(c) < 1e-3:
            out.append((qx, qy))
            continue
        u = ((qx - px) * sy - (qy - py) * sx) / c
        out.append((px + rx * u, py + ry * u))
    return out


def outward(chain, d):
    """An open chain of a counter-clockwise outline moved outward (to its right): d metres, or d[i] metres for edge i."""
    ds = d if isinstance(d, list) else [d] * (len(chain) - 1)
    lines = []
    for ((x1, y1), (x2, y2)), d in zip(zip(chain, chain[1:]), ds):
        length = math.hypot(x2 - x1, y2 - y1)
        tx, ty = (x2 - x1) / length, (y2 - y1) / length
        lines.append(((x1 + ty * d, y1 - tx * d), (tx, ty), length))
    out = [lines[0][0]]
    for ((px, py), (rx, ry), _), ((qx, qy), (sx, sy), _) in zip(lines, lines[1:]):
        c = rx * sy - ry * sx
        u = ((qx - px) * sy - (qy - py) * sx) / c
        out.append((px + rx * u, py + ry * u))
    (px, py), (rx, ry), length = lines[-1]
    return out + [(px + rx * length, py + ry * length)]


def span(poly, x):
    """The lowest and highest y where the vertical line at x crosses the polygon."""
    ys = [y1 + (y2 - y1) * (x - x1) / (x2 - x1) for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1])
          if (x1 - x) * (x2 - x) < 0]
    return min(ys), max(ys)


def area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


def build(p):
    from civic import wall
    from city_landmarks import box, prism, rod, solid
    from urban import KitMesh

    m = KitMesh()
    o = [tuple(q) for q in p["outline"]]
    foot = p["ground_min"] - .2

    def stack(ring, levels, color, bottom, top):
        """A prism of stacked bands over a counter-clockwise ring: levels are each a height or a list of heights per vertex;
        color(i, band) colours wall i (ring[i] to ring[i + 1]) in band."""
        assert area(ring) > 0
        n = len(ring)
        zs = [lv if isinstance(lv, list) else [lv] * n for lv in levels]
        rings = [[(x, y, z[i]) for i, (x, y) in enumerate(ring)] for z in zs]
        m.profile(rings, [bottom] + [color(i, b) for b in range(len(levels) - 1) for i in range(n)] + [top])

    def run(a, b, section, color, sheen=False):
        """A section (across to the left, z) run from a to b in plan."""
        length = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
        solid(m, [[(q[0] + nx * s, q[1] + ny * s, z) for s, z in section] for q in (a, b)], color, sheen)

    # ---- the platforms: a slab over the whole outline (inset 0.12 m), down to the lowest ground ----
    prism(m, inset(o, .12), foot, PLAT, "ats-platform")

    # ---- the west block: the wings of shops and the concourse deck, at the bridge's level over a plinth in the cutting ----
    west = o[6:28] + [(-21.5, -9.75)]
    split = [STREET_AT.get(i, STREET) for i in range(6, 28)] + [STREET]
    street_edge = lambda i: 6 + i in FRONT
    stack(west, [LOW, split, DECK], lambda i, b: ("ats-concrete-dark" if street_edge(i) else "ats-brick-dark") if b == 0
          else "ats-brick", "ats-concrete-dark", "ats-roof")
    chain = o[14:24]
    solid(m, [[(x, y, z) for x, y in outward(chain, -.15) + outward(chain, CANOPY_OUT)[::-1]] for z in CANOPY], "ats-concrete")
    solid(m, [[(x, y, z) for x, y in outward(chain, [d - .12 for d in CANOPY_OUT]) + outward(chain, [d - .02 for d in CANOPY_OUT])[::-1]]
             for z in BAND], "ats-blue")
    run((-40.2, 10.5), (-40.4, 15.5), [(-1.2, 24.3), (1.2, 24.3), (1.2, 24.75), (0, 25.15), (-1.2, 24.75)], "ats-glass", True)

    def shopfront(x0, x1, z0, door=None):
        """A shop under the canopy (local wall frame): brick riser, glass, a pale fascia panel, glazing bars; a dark door."""
        box(m, x0, x1, -.06, .02, z0, z0 + .55, "ats-brick-dark")
        box(m, x0, x1, -.05, .015, z0 + .55, 22.55, "ats-shop", True)
        box(m, x0, x1, -.055, .025, 22.55, 23.2, "ats-concrete")
        k = max(1, int((x1 - x0) / 1.6))
        for j in range(1, k):
            x = x0 + (x1 - x0) * j / k
            box(m, x - .04, x + .04, -.09, -.01, z0 + .56, 22.54, "ats-frame")
        if door is not None:
            box(m, door - .5, door + .5, -.07, .005, z0 + .01, 22.4, "ats-dark")

    for i in FRONT:
        a, b = o[i], o[i + 1]
        z0 = max(STREET_AT.get(i, STREET), STREET_AT.get(i + 1, STREET)) + .02
        with wall(m, a, b) as w:
            h = w / 2
            if i == 20:          # the hall's front: the open booking hall between brick piers, brick with poster frames
                u = lambda s: s - h
                for x0, x1 in ((1.4, 6.6), (7.3, 13.7), (14.4, 17.7)):
                    box(m, u(x0), u(x1), -.05, .02, z0, 23.2, "ats-dark")
                for x0 in (18.4, 20.0):
                    box(m, u(x0), u(x0 + 1.2), -.08, .02, 21.4, 23.0, "ats-blue")
                    box(m, u(x0) + .08, u(x0 + 1.2) - .08, -.1, .0, 21.5, 22.9, "ats-concrete")
            elif w > 3.0:        # the wings' shops
                n = max(1, int((w - .8) / 4.2))
                for j in range(n):
                    x0 = -h + .4 + (w - .8) * j / n + .25
                    x1 = -h + .4 + (w - .8) * (j + 1) / n - .25
                    shopfront(x0, x1, z0, door=x1 - .8 if w > 5 else None)

    # ---- the ticket hall: brick box, pale frieze, projecting roof slab; six tall windows on the street front and the rear ----
    with wall(m, o[20], o[21]):
        x0, x1 = HALL_X - HALL_HW, HALL_X + HALL_HW
        y0, y1 = HALL_Y
        rect = lambda e: [(x0 - e, y0 - e), (x1 + e, y0 - e), (x1 + e, y1 + e), (x0 - e, y1 + e)]
        z_deck, z_brick, z_frieze, z_top = HALL
        stack(rect(0), [z_deck, z_brick, z_frieze], lambda i, b: "ats-brick" if b == 0 else "ats-concrete", "ats-concrete",
              "ats-concrete")
        m.profile([[(x, y, z) for x, y in rect(e)] for e, z in ((.8, z_frieze), (1.0, z_frieze + .25), (1.0, z_top))],
                  "ats-concrete")
        sill, head, width = WINDOWS

        def window(xc, face, s):
            """Two columns of panes (the frame and one central bar) by 17 rows in blue-grey bars, proud of the face (s: -1 the front,
            +1 the rear)."""
            def pb(xa, xb, d0, d1, za, zb, color, sheen=False):
                ya, yb = face + s * d0, face + s * d1
                box(m, xa, xb, min(ya, yb), max(ya, yb), za, zb, color, sheen)
            half = width / 2
            pb(xc - half + .03, xc + half - .03, -.02, .03, sill + .02, head - .02, "ats-glass", True)
            pb(xc - half - .1, xc + half + .1, -.02, .12, sill - .14, sill + .01, "ats-concrete")
            for k in range(3):
                x = xc - half + .04 + k * (width - .08) / 2
                pb(x - .035, x + .035, .005, .065, sill, head, "ats-frame")
            for j in range(18):
                z = sill + .04 + j * (head - sill - .08) / 17
                pb(xc - half, xc + half, .01, .06, z - .03, z + .03, "ats-frame")

        for c in (-5.35, 0.0, 5.35):
            for d in (-1.16, 1.16):
                window(HALL_X + c + d, y0, -1)
                window(HALL_X + c + d, y1, 1)
        for y in (y0 + 1.0, y1 - 1.0):            # downpipes on the plain north side
            rod(m, (x0 - .06, y, z_deck + .05), (x0 - .06, y, z_frieze), .07, "ats-pipe", 6)

    # ---- the platforms' canopies: flat concrete with a chamfered edge, columns on the islands' axes, glazed roof lanterns ----
    canopies = [
        [(-22.0, -9.6), (-0.3, -9.7)] + o[51:56] + [(-1.75, -1.67), (-22.0, -1.7)],
        [(-22.0, 4.9), (-0.9, 4.9)] + o[58:64] + [(-2.1, 12.5), (-6.6, 12.1), (-22.0, 11.4)],
    ]
    z0, z1 = PLATFORM_CANOPY
    for poly in canopies:
        solid(m, [[(x, y, z) for x, y in ring] for ring, z in ((inset(poly, .3), z0), (poly, z0 + .25), (poly, z1))],
              "ats-concrete")
        mid = lambda x: sum(span(poly, x)) / 2
        for x in [-19.0 + 6.5 * k + d for k in range(11) for d in (0, 1.8)]:   # paired piers: broad and narrow bays in turn
            if not -11 < x < -1:                   # the stair heads stand there
                y = mid(x)
                box(m, x - .2, x + .2, y - .2, y + .2, PLAT - .05, z0 + .05, "ats-concrete")
        for x in (1.0, 9.0, 17.0, 25.0, 33.0, 41.0):
            a, b = (x, mid(x)), (x + 6.0, mid(x + 6.0))
            run(a, b, [(-1.1, z1 - .05), (1.1, z1 - .05), (1.1, z1 + .15), (0, z1 + .65), (-1.1, z1 + .15)], "ats-glass", True)

    # ---- the footbridge over the tracks, its stair heads on the islands and the landing on the Bollo Lane side ----
    soffit, roof, bx0, bx1 = BRIDGE
    box(m, bx0, bx1, -17.3, 21.0, soffit, roof - .2, "ats-concrete")
    box(m, bx0 - .1, bx1 + .1, -17.2, 20.9, roof - .25, roof, "ats-concrete-dark")
    for k in range(13):
        y = -15.0 + 2.9 * k
        for x in (bx0 - .06, bx1 + .06):
            box(m, x - .06, x + .06, y - .15, y + .15, soffit + .05, roof - .3, "ats-concrete-dark")
    for y0, y1 in ((-9.3, -5.2), (5.2, 9.0)):
        box(m, -10.5, -1.5, y0, y1, LOW + .02, roof - .02, "ats-concrete")
        box(m, -10.6, -1.4, y0 - .1, y1 + .1, roof - .27, roof + .02, "ats-concrete-dark")
    box(m, -8.6, -2.25, 19.6, 23.2, LOW + .03, roof - .03, "ats-brick")

    # ---- the low entrance range on the Bollo Lane side: a blue-framed window and door under a curved concrete hood ----
    ns = [o[65], o[66], o[3], (-2.1, 23.58)]
    stack(ns, [LOW + .01, 20.9], lambda i, b: "ats-brick", "ats-brick", "ats-roof")
    with wall(m, o[3], ns[3]) as w:
        u = lambda s: s - w / 2                  # from the east end
        box(m, u(5.5), u(11.5), -1.3, .02, 20.05, 20.5, "ats-concrete")
        box(m, u(5.6), u(11.4), -.05, .0, 19.7, 20.05, "ats-blue")         # the blue tile band on the wall under the hood
        box(m, u(9.4), u(10.6), -.06, .02, 17.45, 19.75, "ats-blue")
        box(m, u(6.4), u(9.2), -.04, .02, 17.9, 19.8, "ats-glass", True)
        for k in range(1, 6):
            z = 17.9 + 1.9 * k / 6
            box(m, u(6.35), u(9.25), -.07, -.02, z - .03, z + .03, "ats-blue")

    # ---- the staff block on Bollo Lane: rendered below, a brick top storey with ribbon windows, a low hipped roof, a stack ----
    render, eaves, ridge = NORTH
    nb = [o[66], o[0], o[1], o[2], o[3]]
    stack(nb, [LOW, render, eaves], lambda i, b: "ats-render" if b == 0 else "ats-brick", "ats-render", "ats-roof")
    prism(m, inset(nb, -.06), eaves - .25, eaves + .08, "ats-concrete")
    q = [o[66], o[0], o[1], o[2]]
    east = ((o[0][0] + o[1][0]) / 2 - 6.0, (o[0][1] + o[1][1]) / 2)
    west_end = ((o[66][0] + o[2][0]) / 2 + 6.0, (o[66][1] + o[2][1]) / 2)
    hip = [(west_end[0], west_end[1] - .4), (east[0], east[1] - .4), (east[0], east[1] + .4), (west_end[0], west_end[1] + .4)]
    solid(m, [[(x, y, z) for x, y in ring] for ring, z in ((inset(q, .1), eaves + .08), (hip, ridge))], "ats-roof")
    box(m, 21.6, 22.6, 22.6, 23.3, eaves - .5, 30.7, "ats-brick")
    box(m, 21.5, 22.7, 22.5, 23.4, 30.7, 30.85, "ats-concrete")
    for a, b in ((o[1], o[2]), (o[66], o[0])):
        with wall(m, a, b) as w:
            h = w / 2 - 1.5
            box(m, -h, h, -.05, .02, 24.3, 25.9, "ats-shop", True)
            for k in range(int(2 * h / 1.5) + 1):
                x = -h + k * 2 * h / int(2 * h / 1.5)
                box(m, x - .05, x + .05, -.08, .0, 24.25, 25.95, "ats-frame")
            box(m, -h - .1, h + .1, -.12, .02, 24.12, 24.3, "ats-concrete")
            if a == o[66]:                       # the track side: tall dark panels in the render
                for x in (-9.0, -5.0, -1.0, 3.0):
                    box(m, x - 1.4, x + 1.4, -.05, .02, 17.6, 21.8, "ats-dark")
            else:                                # Bollo Lane: windows and a door in the render
                for x in (-12.0, -7.0, -2.0, 3.0, 8.0, 13.0):
                    box(m, x - .8, x + .8, -.05, .02, 18.6, 20.6, "ats-shop", True)
                box(m, -16.2, -15.0, -.06, .02, 17.0, 19.4, "ats-dark")

    # ---- the low south ranges: brick under concrete copings ----
    tower = [o[34], o[35], o[36], o[37]]
    south = [o[31], o[32], o[33], o[34]] + o[37:50]
    for ring, top, d in ((south, SOUTH, 0), (tower, SOUTH_TOWER, .01)):
        stack(ring, [LOW + d, top], lambda i, b: "ats-brick-dark", "ats-brick-dark", "ats-roof")
        prism(m, inset(ring, -.05), top - .3, top + .06, "ats-concrete")
    return m
