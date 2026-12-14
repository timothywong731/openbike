"""Gwydyr House, 26 Whitehall, east side (Historic England 1066107, II*; OSM way 31119923). A town mansion of about 1772 (the list
entry names Thomas Lunton, questionably John Marquand), the attic storey added in 1886. From the list entry: brown brick with
sparse stone dressings, a plain astylar Palladian front of 3 storeys and an attic on a basement, 5 windows wide; the central
entrance up steps, a panelled door and side lights in a tripartite frame of engaged Roman Doric columns under an entablature, and
over it the first-floor Venetian window with Ionic columns and a balustrade under its sill, the whole a stone-dressed centrepiece;
recessed glazing-bar sashes under flat gauged arches; plat bands at the ground and first floors; a modillion cornice over the
second floor and a cornice and blocking course to the attic; wrought-iron area railings and a scrollwork overthrow with a lamp
over the steps. No lettering (the brief: the GWYDYR HOUSE carved on the side's band is left off).

Look from Wikimedia Commons photographs (look-only, never traced): "Gwydyr House, Whitehall (geograph 5590927).jpg" (the front
square on: the two pairs of windows either side of the centrepiece, the eared and consoled second-floor centre window, the darker
brown brick of the first and second floors between yellower ground and attic storeys, the roof clutter), "Wales Office, Gwydyr
House, Whitehall.jpg" (the doorcase, the Venetian window and its balustrade, the overthrow lamp) and "Gwydyr House lights in red
for 2018 Anti-Slavery Day (1).jpg" (the storeys from the pavement: ground, first, second, attic; the stone bands; the railings and
steps).

Survey frame (palace_tottenham_court_road_survey.json "gwydyr-house"): x across, y along bearing 262.84 deg, so +y is west, to
Whitehall. The code works in a front frame on OSM's Whitehall edge (nodes 1 to 2): u along the front from its north end (the
viewer's left), w inward. Heights from the EA LiDAR: the Whitehall pavement at 4.1 m OD (DTM in front), the blocking course at
22.75 m (DSM along the front, the survey's eaves 22.71), a hipped roof rising to a ridge at about 25 m, and the 27.88 m DSM top a
single 1 m spike over the roof: the flagpole. The DSM sees the body about 2.4 m west of OSM's outline; the model fills the outline.
Storey heights and bays scaled from the square-on photograph to those heights.
"""
import math

from city_landmarks import clip, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"gwydyr-house"}
FINISH = {"gwydyr-stock": "a88a5c",   # the yellower stock brick of the ground and attic storeys
          "gwydyr-brick": "7f6552",   # the brown brick of the first and second floors
          "gwydyr-gauged": "8a6450",  # the flat gauged (rubbed) brick arches over the windows
          "gwydyr-door": "5e3a22"}    # the varnished panelled door

GW_P = 4.10                     # Whitehall pavement (DTM in front of the house)
GW_BASE = 2.75                  # under the lowest DTM point (2.85)
GW_SKIN = .25                   # the front wall's depth: the window reveals
GW_TOP = GW_P + 18.65           # the blocking course (DSM 22.7-22.8 along the front)
GW_STONE, GW_CARVE, GW_GLASS, GW_SASH, GW_IRON = "portland", "portland-shade", "window-dark", "white", "iron"
GW_ROWS = [(2.1, 4.85, .68), (6.75, 9.95, .68), (11.55, 13.85, .65), (15.6, 17.0, .6)]   # storeys: sill, head, half width
GW_STOREY_COLOR = [(5.4, "gwydyr-stock"), (14.85, "gwydyr-brick"), (99, "gwydyr-stock")]  # (top over the pavement, brick)


def _gw_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def _gw_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _gw_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    solid(m, [[(*_gw_pt(f, u, w), z) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))] for z in (z0, z1)], color, sheen)


def _gw_slab(m, f, section, w0, w1, color, sheen=False):
    """A convex section in the frame's u-z, run from w0 to w1 inward."""
    solid(m, [[(*_gw_pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def _gw_turn(m, f, u, w, levels, color, sides=8):
    ph = math.pi / sides
    solid(m, [[(*_gw_pt(f, u + r * math.cos(ph + math.tau * k / sides), w + r * math.sin(ph + math.tau * k / sides)), z)
               for k in range(sides)] for z, r in levels], color)


def _gw_offset(poly, d):
    """A convex counter-clockwise polygon grown outward by d (negative: inset)."""
    lines = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        lines.append(((a[0] + t[1] * d, a[1] - t[0] * d), t))
    out = []
    for (p1, t1), (p2, t2) in zip(lines[-1:] + lines[:-1], lines):
        den = t1[0] * t2[1] - t1[1] * t2[0]
        s = ((p2[0] - p1[0]) * t2[1] - (p2[1] - p1[1]) * t2[0]) / den
        out.append((p1[0] + s * t1[0], p1[1] + s * t1[1]))
    return out


def _gw_ring(m, poly, levels, color):
    """Bands and cornices carried round the building: the outline grown by d at each (z, d)."""
    solid(m, [[(x, y, z) for x, y in _gw_offset(poly, d)] for z, d in levels], color)


def _gw_window(m, f, u, hw, z0, z1, w0, bars=2, cross=True):
    """A sash window: dark glass from w0 inward, a white frame, the meeting rail and glazing bars just in front of the glass."""
    _gw_box(m, f, u - hw - .02, u + hw + .02, w0, w0 + .1, z0 - .02, z1 + .02, GW_GLASS, True)
    for s in (-1, 1):
        _gw_box(m, f, *sorted((u + s * hw, u + s * (hw - .07))), w0 - .05, w0 + .01, z0, z1, GW_SASH)
    a, b = u - hw + .07, u + hw - .07
    _gw_box(m, f, a, b, w0 - .042, w0 + .006, z1 - .07, z1, GW_SASH)      # rails a hair thinner than the stiles: no shared edges
    _gw_box(m, f, a, b, w0 - .042, w0 + .006, z0, z0 + .09, GW_SASH)
    zm = (z0 + z1) / 2
    _gw_box(m, f, a, b, w0 - .036, w0 + .006, zm - .03, zm + .03, GW_SASH)
    for k in range(1, bars + 1):
        x = a + (b - a) * k / (bars + 1)
        _gw_box(m, f, x - .018, x + .018, w0 - .03, w0 + .002, z0 + .09, z1 - .07, GW_SASH)
    if cross:
        for za, zb in ((z0 + .09, zm - .03), (zm + .03, z1 - .07)):
            h = (za + zb) / 2
            _gw_box(m, f, a, b, w0 - .02, w0, h - .018, h + .018, GW_SASH)


def _gw_front_wall(m, f, L, holes):
    """The front wall, GW_SKIN deep, cut by the recessed windows: full strips between the storeys, piers between the windows."""
    P = GW_P
    cuts = {GW_BASE, P + 18.2} | {P + z for z, _ in GW_STOREY_COLOR[:-1]} | {P + z for r in GW_ROWS for z in r[:2]}
    cuts = sorted(cuts)
    for za, zb in zip(cuts, cuts[1:]):
        mid = (za + zb) / 2 - P
        color = next(c for top, c in GW_STOREY_COLOR if mid < top)
        row = next((i for i, (s, h, _) in enumerate(GW_ROWS) if s < mid < h), None)
        e = .01 if color == "gwydyr-brick" else 0          # stacked pieces never share an edge (welded, they would
        gaps = [(-e, L + e)]                                # cross windings): the brown strips and the end piers overhang
        if row is not None:
            edges = [-.02] + [x for u, hw in holes[row] for x in (u - hw, u + hw)] + [L + .02]
            gaps = list(zip(edges[::2], edges[1::2]))
        for a, b in gaps:
            _gw_box(m, f, a, b, 0, GW_SKIN, za, zb, color)


def _gw_flat_arch(m, f, u, hw, z1):
    """The flat gauged brick arch over a window."""
    _gw_box(m, f, u - hw - .14, u + hw + .14, -.02, .02, z1 + .01, z1 + .36, "gwydyr-gauged")


def _gw_arch_band(m, f, cu, zs, r0, r1, w0, w1, color, n=7):
    """A semicircular band (archivolt) in n flat voussoir blocks, alternate blocks a little proud (no shared edges)."""
    for k in range(n):
        d = (.015, .003) if k % 2 else (0, 0)
        a, b = math.pi * k / n, math.pi * (k + 1) / n
        _gw_slab(m, f, [(cu + r0 * math.cos(a), zs + r0 * math.sin(a)), (cu + r1 * math.cos(a), zs + r1 * math.sin(a)),
                        (cu + r1 * math.cos(b), zs + r1 * math.sin(b)), (cu + r0 * math.cos(b), zs + r0 * math.sin(b))],
                 w0 - d[0], w1 - d[1], color)


def _gw_half_disc(cu, zs, r, n=8):
    return [(cu + r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def _gw_centrepiece(m, f, c):
    """The stone-dressed centre: steps, the Doric doorcase, the balustrade and the Ionic Venetian window, the consoled second-floor
    window."""
    P = GW_P
    # Steps from the pavement over the basement area to the door (each a hair wider than the one above: no shared faces)
    for k in range(5):
        _gw_box(m, f, c - 1.2 - .012 * (4 - k), c + 1.2 + .012 * (4 - k), -1.6 + .32 * k, .02 + .005 * k,
                GW_BASE + .02 if k == 0 else P + .26 * k - .03, P + .26 * (k + 1), GW_STONE)   # backs staggered too
    # Doorcase: plinths, engaged Roman Doric columns, entablature and cornice
    _gw_box(m, f, c - 1.62, c + 1.62, -.03, .004, P + 1.25, P + 4.95, GW_STONE)            # stone ground of the frame
    for s in (-1, 1):
        u = c + s * 1.86
        _gw_box(m, f, u - .3, u + .3, -.5, .01, P - .3, P + 1.6, GW_STONE)
        _gw_turn(m, f, u, -.2, [(P + 1.58, .25), (P + 1.7, .25), (P + 1.72, .21), (P + 4.55, .18), (P + 4.6, .22),
                                 (P + 4.75, .25)], GW_STONE, 10)
        _gw_box(m, f, u - .3, u + .3, -.5, .01, P + 4.73, P + 4.92, GW_CARVE)            # abacus
        # side lights in their stone frame
        _gw_box(m, f, *sorted((c + s * 1.0, c + s * 1.38)), -.07, .02, P + 1.65, P + 3.9, GW_GLASS, True)
        for a, b in ((.72, 1.0), (1.38, 1.6)):
            _gw_box(m, f, *sorted((c + s * a, c + s * b)), -.14, .01, P + 1.3, P + 3.95, GW_STONE)
    _gw_box(m, f, c - .72, c + .72, -.06, .02, P + 1.3, P + 3.9, "gwydyr-door")               # the panelled door
    for s in (-1, 1):
        _gw_box(m, f, *sorted((c + s * .03, c + s * .6)), -.09, -.05, P + 2.75, P + 3.75, "gwydyr-door")
        _gw_box(m, f, *sorted((c + s * .03, c + s * .6)), -.09, -.05, P + 1.45, P + 2.6, "gwydyr-door")
    _gw_box(m, f, c - 1.66, c + 1.66, -.16, .016, P + 3.92, P + 4.12, GW_STONE)                  # transom
    _gw_slab(m, f, _gw_half_disc(c, P + 4.12, .66), -.06, .02, GW_GLASS, True)                # fanlight
    _gw_arch_band(m, f, c, P + 4.12, .66, .86, -.14, .01, GW_STONE)
    _gw_box(m, f, c - 2.2, c + 2.2, -.5, .016, P + 4.92, P + 5.55, GW_STONE)                    # architrave and frieze
    _gw_box(m, f, c - 2.32, c + 2.32, -.64, .01, P + 5.55, P + 5.76, GW_CARVE)                 # cornice
    for s in (-1, 1):                                                                          # paterae on the frieze
        for a in (.9, 1.86):
            _gw_turn(m, f, c + s * a, -.53, [(P + 5.12, .1), (P + 5.36, .1)], GW_CARVE, 6)

    # The balustrade under the Venetian window, on the doorcase cornice
    _gw_box(m, f, c - 1.98, c + 1.98, -.42, .004, P + 5.74, P + 5.88, GW_STONE)
    _gw_box(m, f, c - 2.0, c + 2.0, -.45, .01, P + 6.36, P + 6.5, GW_STONE)
    for a in (-1.78, -.84, .84, 1.78):
        _gw_box(m, f, c + a - .17, c + a + .17, -.4, .016, P + 5.86, P + 6.38, GW_STONE)
    for lo, hi in ((-1.6, -1.02), (-.66, .66), (1.02, 1.6)):
        n = max(1, round((hi - lo) / .22))
        for k in range(n):
            _gw_turn(m, f, c + lo + (hi - lo) * (k + .5) / n, -.22,
                     [(P + 5.87, .06), (P + 5.98, .09), (P + 6.12, .05), (P + 6.37, .05)], GW_STONE, 4)

    # The Venetian window: jambs, two Ionic columns, entablatures over the side lights, the arched centre light and archivolt
    for s in (-1, 1):
        _gw_box(m, f, *sorted((c + s * 1.62, c + s * 1.98)), -.12, .01, P + 6.5, P + 9.42, GW_STONE)
        _gw_window(m, f, c + s * 1.3, .32, P + 6.75, P + 9.41, -.02, bars=0)
        u = c + s * .84
        _gw_box(m, f, u - .17, u + .17, -.34, .016, P + 6.49, P + 6.66, GW_STONE)
        _gw_turn(m, f, u, -.16, [(P + 6.64, .15), (P + 9.25, .12)], GW_STONE, 10)
        _gw_box(m, f, u - .23, u + .23, -.38, .022, P + 9.18, P + 9.42, GW_CARVE)
        _gw_box(m, f, *sorted((c + s * .66, c + s * 2.02)), -.38, .01, P + 9.42, P + 9.86, GW_STONE)
        _gw_box(m, f, *sorted((c + s * .64, c + s * 2.06)), -.47, .01, P + 9.86, P + 9.99, GW_CARVE)
        _gw_box(m, f, *sorted((c + s * .66, c + s * 1.02)), -.1, .01, P + 6.5, P + 9.2, GW_STONE)
    _gw_window(m, f, c, .64, P + 6.75, P + 9.99, -.02)
    _gw_slab(m, f, _gw_half_disc(c, P + 9.99, .64), -.01, .08, GW_GLASS, True)
    _gw_arch_band(m, f, c, P + 9.99, .66, .9, -.14, .01, GW_STONE)
    _gw_box(m, f, c - .13, c + .13, -.2, .016, P + 10.55, P + 11.0, GW_CARVE)                  # keystone

    # The second-floor centre window: eared architrave, a sill on scroll consoles
    _gw_box(m, f, c - .86, c - .65, -.1, .01, P + 11.45, P + 13.86, GW_STONE)
    _gw_box(m, f, c + .65, c + .86, -.1, .01, P + 11.45, P + 13.86, GW_STONE)
    _gw_box(m, f, c - 1.02, c + 1.02, -.13, .01, P + 13.86, P + 14.12, GW_STONE)
    for s in (-1, 1):
        _gw_box(m, f, *sorted((c + s * .86, c + s * 1.0)), -.1, .016, P + 13.55, P + 13.9, GW_STONE)   # ears
        _gw_box(m, f, *sorted((c + s * .76, c + s * .96)), -.15, .01, P + 10.9, P + 11.3, GW_CARVE)     # consoles
    _gw_box(m, f, c - 1.02, c + 1.02, -.17, .01, P + 11.3, P + 11.45, GW_STONE)


def _gw_railings(m, f, c, L):
    """The basement area's wrought-iron railings on a stone kerb, returned to the house at both ends and up both sides of the
    steps, and the scrollwork overthrow with its lamp over the steps."""
    P, W = GW_P, -1.75
    runs = [(.12, c - 1.15), (c + 1.15, L - .12)]
    for a, b in runs:
        _gw_box(m, f, a, b, W - .12, W + .12, GW_BASE + .05, P + .18, GW_STONE)
        _gw_box(m, f, a, b, W - .03, W + .03, P + 1.0, P + 1.06, GW_IRON)
        n = round((b - a) / .22)
        for k in range(n + 1):
            u = a + (b - a) * k / n
            m.beam((*_gw_pt(f, u, W), P + .16), (*_gw_pt(f, u, W), P + 1.18), .016, GW_IRON, 4)
    for u in (.12, L - .12):                                       # returns to the house wall
        _gw_box(m, f, u - .12, u + .12, W - .1, .02, GW_BASE + .08, P + .17, GW_STONE)
        _gw_box(m, f, u - .03, u + .03, W, .02, P + 1.01, P + 1.07, GW_IRON)
        for k in range(1, 8):
            w = W + (-W) * k / 8
            m.beam((*_gw_pt(f, u, w), P + .15), (*_gw_pt(f, u, w), P + 1.18), .016, GW_IRON, 4)
    for s in (-1, 1):                                              # up the sides of the steps
        u = c + s * 1.2
        m.beam((*_gw_pt(f, u, -1.62), P + 1.0), (*_gw_pt(f, u, -.02), P + 2.3), .03, GW_IRON, 4)
        for k in range(6):
            w = -1.5 + 1.4 * k / 5
            z = P + .26 * min(5, int((w + 1.6) / .32) + 1)
            m.beam((*_gw_pt(f, u, w), z - .05), (*_gw_pt(f, u, w), P + 1.0 + 1.3 * (w + 1.62) / 1.6), .016, GW_IRON, 4)
        # the overthrow's standard and its scrolled arm over the steps
        m.beam((*_gw_pt(f, u, -1.0), P + .45), (*_gw_pt(f, u, -1.0), P + 3.0), .035, GW_IRON, 6)
        pts = [(u - s * 1.2 * (1 - math.cos(t * math.pi / 2)), P + 3.0 + .9 * math.sin(t * math.pi / 2))
               for t in (0, .25, .5, .75, 1)]
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            m.beam((*_gw_pt(f, ua, -1.0), za), (*_gw_pt(f, ub, -1.0), zb), .022, GW_IRON, 4)
    _gw_turn(m, f, c, -1.0, [(P + 3.0, .06), (P + 3.1, .18)], GW_IRON, 4)                     # the lamp: base, glass, cap
    _gw_turn(m, f, c, -1.0, [(P + 3.08, .17), (P + 3.54, .22)], "warm-glass", 4)
    _gw_turn(m, f, c, -1.0, [(P + 3.52, .24), (P + 3.6, .27), (P + 3.82, .06), (P + 3.92, .03)], GW_IRON, 4)
    m.beam((*_gw_pt(f, c, -1.0), P + 3.88), (*_gw_pt(f, c, -1.0), P + 3.96), .03, GW_IRON, 4)


def gwydyr_house(p):
    m = KitMesh()
    P = GW_P
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 4
    f = _gw_frame(out[1], out[2])                                    # the Whitehall front, north end first
    L = f[6]
    c = L / 2
    depth = lambda q: (q[0] - f[0]) * f[4] + (q[1] - f[1]) * f[5]

    # The body behind the front wall (the front's brick changes colour with the storeys, as the photographs show)
    body = clip(out, lambda q: depth(q) - GW_SKIN)
    solid(m, [[(x, y, z) for x, y in body] for z in (GW_BASE, P + 18.2)], "gwydyr-brick")

    # The front: five bays, two pairs either side of the stone centrepiece
    U = [2.2, 5.1, c, L - 5.1, L - 2.2]
    holes = [[(u, hw) for u in U if u != c or row >= 2] for row, (_, _, hw) in enumerate(GW_ROWS)]
    _gw_front_wall(m, f, L, holes)
    for row, (s, h, hw) in enumerate(GW_ROWS):
        for u, _ in holes[row]:
            _gw_window(m, f, u, hw, P + s, P + h, .2, cross=row < 3)
            if not (row == 2 and u == c):
                _gw_flat_arch(m, f, u, hw, P + h)
                _gw_box(m, f, u - hw - .1, u + hw + .1, -.07, .05, P + s - .1, P + s + .01, GW_STONE)
    _gw_centrepiece(m, f, c)

    # Plat bands at the ground and first floors, the modillion cornice over the second floor, the attic cornice and blocking
    # course, all carried round the house
    _gw_ring(m, out, [(P + 5.3, .06), (P + 5.52, .06)], GW_STONE)
    _gw_ring(m, out, [(P + 6.45, .08), (P + 6.62, .08)], GW_STONE)
    _gw_ring(m, out, [(P + 14.75, .03), (P + 14.93, .15), (P + 15.1, .15), (P + 15.1, .5), (P + 15.36, .5), (P + 15.44, .42),
                      (P + 15.44, .02)], GW_STONE)
    for edge, end in ((f, L), (_gw_frame(out[2], out[3]), math.dist(out[2], out[3]))):
        n = round((end - .5) / .45)
        for k in range(n + 1):
            u = .25 + (end - .5) * k / n
            _gw_box(m, edge, u - .065, u + .065, -.47, -.12, P + 14.93, P + 15.11, GW_CARVE)
    _gw_ring(m, out, [(P + 17.5, .03), (P + 17.7, .12), (P + 17.82, .3), (P + 18.06, .3), (P + 18.1, .03)], GW_STONE)
    _gw_ring(m, out, [(P + 18.08, .03), (GW_TOP, .03)], GW_STONE)

    # The exposed south side over the lower neighbour and the garden front: plainer sashes, flush in the wall
    side = _gw_frame(out[2], out[3])
    S = side[6]
    for row in (2, 3):
        s, h, hw = GW_ROWS[row]
        for u in (S * .22, S * .5, S * .78):
            _gw_window(m, side, u, hw, P + s, P + h, -.02, bars=2, cross=False)
            _gw_box(m, side, u - hw - .14, u + hw + .14, -.04, .02, P + h + .02, P + h + .36, "gwydyr-gauged")
    back = _gw_frame(out[3], out[0])
    B = back[6]
    for row in range(4):
        s, h, hw = GW_ROWS[row]
        for u in (B * .12, B * .3, B * .5, B * .7, B * .88):
            _gw_window(m, back, u, hw, P + s, P + h, -.02, bars=0, cross=False)

    # The hipped slate roof behind the blocking course, its ridge front to back as the DSM reads it, and the flagpole
    ridge = [(-1.9, -1.5), (-1.9, 3.0), (-2.1, 3.0), (-2.1, -1.5)]   # out[0] +x-y, out[1] +x+y, out[2] -x+y, out[3] -x-y
    solid(m, [[(x, y, GW_TOP - .05) for x, y in _gw_offset(out, -.6)], [(x, y, 24.9) for x, y in ridge]], "slate")
    m.beam((-1.0, -.4, 24.3), (-1.0, -.4, 27.6), .06, GW_IRON, 6)
    solid(m, [[(-1.0 + r * math.cos(math.tau * k / 6), -.4 + r * math.sin(math.tau * k / 6), z) for k in range(6)]
              for z, r in ((27.55, .05), (27.62, .1), (27.74, .06))], "gilt")

    _gw_railings(m, f, c, L)
    return m


MODELS = {"gwydyr-house": gwydyr_house}
