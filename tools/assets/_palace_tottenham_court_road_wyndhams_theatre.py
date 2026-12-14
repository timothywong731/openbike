"""Wyndham's Theatre, Charing Cross Road (Historic England 1292230, II*; OSM way 139940240). W.G.R. Sprague, 1899. From the list
entry: Portland stone facing, concealed roof, a free classical facade of 2 and 3 storeys with attics, 5 windows wide. The centre
has a triple group of foyer doorways under mezzanine oculi in enriched frames, a first-floor balustraded loggia with Ionic
pilasters dividing the arcaded windows and, above the entablature, a sculpted pediment set against a blind attic. The taller
single-bay wings have archivolt arched openings running through the ground and first floors, then 2 mezzanine windows and finally
2 windows in the attic storey. A 1920s canopy of glass and iron over the ground floor. (The brief named Bath stone; the list entry
says Portland, and the photographs show a pale cream ashlar, so the stone here is a pale cream between the two.) No lettering: the
theatre's name on the north wing is not a historic inscription.

Look from Wikimedia Commons photographs (look-only, never traced): "EH1292230 Wyndhams Theatre.jpg" (the front square on: the wing
arches, the three arched loggia windows with shell heads over bowed balconettes and oculi, the pediment, the attic balustrade and
urns, the wings' herms between the attic windows), "Wyndhams Theatre London 2006-04-17.jpg" and "Wyndham's Theatre, London.JPG"
(the north wing from Charing Cross Road by Leicester Square station: the plain ashlar return on St Martin's Court, the cornices and
balustrade carried round it, stock brick behind), "Wyndham's Theatre - 17 May 2026.jpg" (the south side, a plain painted wall) and
"Wyndham's Theatre London 2011 4.jpg" (the tympanum: a bust on an altar between reclining figures and putti).

Survey frame (palace_tottenham_court_road_survey.json "wyndhams-theatre"): x across, y along bearing 327.2 deg. OSM's outline is a
near-rectangle turned 59 deg in that frame; the code works in its own front frame: u along the Charing Cross Road front from the
north-west corner (OSM node 0) to the south-west corner (node 1), w inward (east). +y is the Cranbourn Street / Charing Cross Road
junction (the route), 14 m north-west of the north wing; north of the theatre is St Martin's Court. Heights from the EA LiDAR:
pavement 19.42 m OD (DTM median, 19.17 lowest); the DSM reads the centre's attic balustrade at about 14 m over the pavement, the
wings' balustrades at 15-16 m and the fly tower over the stage at the back at 18 m (the DSM top, 37.52 m). Storey heights scaled
from the square-on photograph to those.
"""
import math

from city_landmarks import clip, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"wyndhams-theatre"}
FINISH = {"wyndhams-stone": "e2d5b9",    # the front's pale cream ashlar (photos; between the bible's Portland and Bath stone)
          "wyndhams-carve": "cbbc9d",    # carving, tympanum, frames: a shade deeper
          "wyndhams-render": "d9d0bf",   # the painted side and back walls
          "wyndhams-stock": "c2a676",    # weathered London stock brick behind the north wing
          "wyndhams-screen": "3e3128"}   # the dark varnished doors and the wooden screens in the wing arches

WY_G = 19.42                  # pavement (DTM median)
WY_BASE = 19.05               # under the lowest DTM point (19.17)
WY_STONE, WY_CARVE, WY_WIN, WY_WOOD = "wyndhams-stone", "wyndhams-carve", "window-dark", "wyndhams-screen"
WY_WING = 7.0                 # each wing's width along the front
WY_URN = [(0, .17), (.1, .17), (.16, .09), (.34, .24), (.55, .25), (.7, .12), (.8, .15), (.95, .03)]


def _wy_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def _wy_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _wy_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    prism(m, [_wy_pt(f, u0, w0), _wy_pt(f, u1, w0), _wy_pt(f, u1, w1), _wy_pt(f, u0, w1)], z0, z1, color, sheen)


def _wy_slab(m, f, section, w0, w1, color, sheen=False):
    """A convex section in the frame's u-z, run from w0 to w1 inward."""
    solid(m, [[(*_wy_pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def _wy_run(m, f, section, u0, u1, color):
    """A convex section in the frame's w-z, run along u from u0 to u1."""
    solid(m, [[(*_wy_pt(f, u, w), z) for w, z in section] for u in (u0, u1)], color)


def _wy_stack(m, f, u0, u1, w0, w1, levels, color, ends=True):
    """Rectangles at each (z, d), grown by d to the front (and the two ends): cornices, hipped roofs (d < 0 insets all round)."""
    rings = []
    for z, d in levels:
        e = d if ends else 0
        back = w1 if d >= 0 else w1 + d
        rings.append([(*_wy_pt(f, a, b), z) for a, b in ((u0 - e, w0 - d), (u1 + e, w0 - d), (u1 + e, back), (u0 - e, back))])
    solid(m, rings, color)


def _wy_turn(m, f, u, w, levels, color, sides=8):
    """Rings about (u, w) at (z, radius) levels, flats square to the front."""
    ph = math.pi / sides
    solid(m, [[(*_wy_pt(f, u + r * math.cos(ph + math.tau * k / sides), w + r * math.sin(ph + math.tau * k / sides)), z)
               for k in range(sides)] for z, r in levels], color)


def _wy_disc(cu, cz, r, n=12):
    return [(cu + r * math.cos(math.tau * k / n), cz + r * math.sin(math.tau * k / n)) for k in range(n)]


def _wy_arched(cu, hw, z0, zs, n=6):
    """A round-headed opening's section in u-z: foot z0, springing zs."""
    return [(cu - hw, z0), (cu + hw, z0)] + [(cu + hw * math.cos(math.pi * k / n), zs + hw * math.sin(math.pi * k / n)) for k in range(n + 1)]


def _wy_archivolt(m, f, cu, r0, r1, z0, zs, w0, w1, color, n=7):
    """An arch's moulded band, one closed solid: up one jamb from z0 to the springing zs, over a half ring of n facets between
    radii r0 and r1, down the other jamb."""
    ring = lambda a, z: [(*_wy_pt(f, cu + r * math.cos(a), w), z + r * math.sin(a)) for r, w in ((r0, w0), (r1, w0), (r1, w1), (r0, w1))]
    rings = [[(x, y, z0) for x, y, _ in ring(math.pi, zs)]]
    rings += [ring(math.pi * (1 - k / n), zs) for k in range(n + 1)]
    rings.append([(x, y, z0) for x, y, _ in ring(0, zs)])
    up = [b - a for a, b in zip([sum(q[i] for q in rings[0]) / 4 for i in range(3)], [sum(q[i] for q in rings[1]) / 4 for i in range(3)])]
    nrm = [0.0, 0.0, 0.0]
    for q0, q1 in zip(rings[0], rings[0][1:] + rings[0][:1]):    # Newell normal of the first ring: it must face the sweep
        nrm[0] += (q0[1] - q1[1]) * (q0[2] + q1[2])
        nrm[1] += (q0[2] - q1[2]) * (q0[0] + q1[0])
        nrm[2] += (q0[0] - q1[0]) * (q0[1] + q1[1])
    if sum(a * b for a, b in zip(nrm, up)) < 0:
        rings = [r[::-1] for r in rings]
    m.profile(rings, color)


def _wy_rail(m, f, axis, c, s0, s1, z0, z1):
    """A balustrade along u (axis "u", centred on w = c) or along w (centred on u = c) from s0 to s1: plinth, square balusters
    about 0.32 m apart, coping."""
    def box(a0, a1, b0, b1, za, zb):
        if axis == "u":
            _wy_box(m, f, a0, a1, b0, b1, za, zb, WY_STONE)
        else:
            _wy_box(m, f, b0, b1, a0, a1, za, zb, WY_STONE)
    box(s0, s1, c - .2, c + .2, z0, z0 + .16)
    box(s0, s1, c - .22, c + .22, z1 - .13, z1)
    n = max(1, round((s1 - s0) / .32))
    for k in range(n):
        s = s0 + (s1 - s0) * (k + .5) / n
        u, w = (s, c) if axis == "u" else (c, s)
        _wy_turn(m, f, u, w, [(z0 + .15, .065), (z0 + .3, .1), (z1 - .12, .055)], WY_STONE, 4)


def _wy_pedestal(m, f, u, w, z0, z1, urn=True):
    _wy_box(m, f, u - .27, u + .27, w - .27, w + .27, z0 - .01, z1 + .08, WY_STONE)
    if urn:
        _wy_turn(m, f, u, w, [(z1 + .06 + z, r) for z, r in WY_URN], WY_STONE)


def _wy_wing(m, f, L, north):
    """One of the taller single-bay wings, 0.35 m proud of the centre: the archivolt arch through ground and first floors, two
    mezzanine and two attic windows between herms, two cornices, a balustrade with urns carried round three sides."""
    G = WY_G
    at = (lambda v: v) if north else (lambda v: L - v)               # wing-local u (from its outer edge) to frame u
    span = lambda a, b: (min(at(a), at(b)), max(at(a), at(b)))
    u0, u1 = span(-.05, WY_WING)
    F = -.35                                                         # the wing's face
    _wy_box(m, f, u0, u1, F, 6.2, WY_BASE, G + 14.75, WY_STONE)
    # Ground-storey string course on the piers and round the outer side
    for a, b in ((-.1, .86), (5.44, 6.98)):
        _wy_box(m, f, *span(a, b), -.5, -.32, G + 4.4, G + 4.62, WY_STONE)
    side = u0 - .15 if north else u1 - .02
    for z in (G + 4.4, G + 9.45):
        _wy_box(m, f, side, side + .17, -.32, 6.1, z, z + .22, WY_STONE)

    # The arch through ground and first floors: dark wooden screen, archivolt, keystone, a balcony across it over the canopy
    c, hw = at(3.15), 1.95
    _wy_slab(m, f, _wy_arched(c, hw, G - .05, G + 7.1, 8), -.40, -.30, WY_WOOD)
    _wy_archivolt(m, f, c, hw, hw + .35, G - .06, G + 7.1, -.47, -.31, WY_STONE)
    _wy_box(m, f, c - .25, c + .25, -.55, -.32, G + 8.95, G + 9.75, WY_CARVE)
    _wy_box(m, f, c - 1.9, c + 1.9, -.9, -.33, G + 4.62, G + 4.8, WY_STONE)
    _wy_rail(m, f, "u", -.65, c - 1.85, c + 1.85, G + 4.78, G + 5.6)
    # Fluted pilaster on the inner pier, its capital
    _wy_box(m, f, *span(5.6, 6.7), -.5, -.33, G + 4.6, G + 9.3, WY_STONE)
    _wy_box(m, f, *span(5.5, 6.8), -.6, -.34, G + 9.3, G + 9.65, WY_CARVE)

    # Two mezzanine windows over the arch and two attic windows, in raised frames
    for k in (-1, 1):
        u = c + 1.15 * k
        for z0, z1 in ((G + 10.0, G + 11.2), (G + 12.75, G + 13.95)):
            _wy_box(m, f, u - .65, u + .65, -.44, -.32, z0 - .15, z1 + .18, WY_CARVE)
            _wy_box(m, f, u - .47, u + .47, -.48, -.31, z0, z1, WY_WIN, True)
    # Main cornice (level with the centre's), round the front and both sides
    _wy_stack(m, f, u0, u1, F, 6.1, [(G + 11.55, .03), (G + 11.8, .25), (G + 12.0, .55), (G + 12.3, .55)], WY_STONE)
    # Attic storey: herms between the windows, a garland frieze, the top cornice
    for k in (-1, 0, 1):
        u = c + 2.4 * k
        solid(m, [[(*_wy_pt(f, u + a * hw2, w), z) for a, w in ((-1, -.52 + .1 * (1 - t)), (1, -.52 + .1 * (1 - t)), (1, -.33), (-1, -.33))]
                  for z, hw2, t in ((G + 12.45, .14, 0), (G + 13.75, .26, 1))], WY_CARVE)
        _wy_turn(m, f, u, -.46, [(G + 13.7, .12), (G + 13.85, .18), (G + 14.1, .15)], WY_CARVE, 6)
        _wy_box(m, f, u - .32, u + .32, -.6, -.34, G + 14.05, G + 14.35, WY_CARVE)
    _wy_box(m, f, u0 - .03, u1 + .03, -.42, -.335, G + 14.38, G + 14.62, WY_CARVE)
    _wy_stack(m, f, u0, u1, F, 6.1, [(G + 14.6, .03), (G + 14.85, .2), (G + 15.02, .45), (G + 15.25, .45)], WY_STONE)

    # Balustrade round the front and both sides, urns on the front pedestals and the back corners
    z0, z1 = G + 15.23, G + 16.05
    fu = [at(.2), at(2.35), at(4.6), at(6.75)]
    _wy_rail(m, f, "u", -.2, min(fu), max(fu), z0, z1)
    for u in (fu[0], fu[3]):
        _wy_rail(m, f, "w", u, .05, 5.6, z0, z1)
        _wy_pedestal(m, f, u, 5.75, z0, z1)
        _wy_pedestal(m, f, u, 2.8, z0, z1, False)
    for u in fu:
        _wy_pedestal(m, f, u, -.2, z0, z1)


def wyndhams_theatre(p):
    m = KitMesh()
    G = WY_G
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 4
    f = _wy_frame(out[0], out[1])                                    # the Charing Cross Road front, north-west corner first
    L = f[6]
    depth = lambda q: (q[0] - f[0]) * f[4] + (q[1] - f[1]) * f[5]

    # Behind the stone front: the painted body on OSM's outline, the auditorium and its hipped slate roof, the brick fly tower
    prism(m, clip(out, lambda q: depth(q) - 6.0), WY_BASE - .02, G + 12.8, "wyndhams-render")
    north = _wy_frame(out[3], out[0])                                # St Martin's Court side, back to front
    _wy_box(m, north, .1, north[6] - 6.25, -.09, .02, WY_BASE + .02, G + 12.7, "wyndhams-stock")
    _wy_box(m, f, .6, L - .6, 6.3, 16.9, G + 12.6, G + 14.45, "wyndhams-render")
    _wy_stack(m, f, .6, L - .6, 6.3, 16.9, [(G + 14.4, .1), (G + 15.5, -2.4)], "slate")
    _wy_box(m, f, 5.0, 22.5, 16.8, 24.6, G + 12.6, G + 16.7, "wyndhams-stock")
    _wy_run(m, f, [(16.65, G + 16.65), (24.75, G + 16.65), (20.7, G + 18.0)], 4.85, 22.65, "lead-dark")
    side = _wy_frame(out[1], out[2])                                 # the south side's stair and dressing-room windows
    for s, z in ((8.5, 5.4), (8.5, 8.4), (13.0, 5.4), (13.0, 8.4), (18.0, 6.9), (22.5, 6.9)):
        _wy_box(m, side, s - .45, s + .45, -.07, .2, G + z, G + z + 1.4, WY_WIN, True)
    for s, z in ((9.0, 6.9), (14.0, 6.9), (19.0, 9.6)):
        _wy_box(m, north, s - .45, s + .45, -.16, .1, G + z, G + z + 1.4, WY_WIN, True)

    # The centre: three bays between paired pilasters, 0.35 m behind the wings
    c0, c1 = WY_WING - .1, L - WY_WING + .1
    bays = [L / 2 + 2.85 * k for k in (-1, 0, 1)]
    _wy_box(m, f, c0, c1, 0, 6.5, WY_BASE + .03, G + 11.65, WY_STONE)
    _wy_box(m, f, c0 + .05, c1 - .05, -.22, .02, G + 4.4, G + 4.6, WY_STONE)          # ground-storey string course
    pil = [7.15, 7.75, L - 7.6, L - 8.2] + [L / 2 - 1.425 - .225, L / 2 + 1.425 - .225]
    for a in pil:                                                    # Ionic pilasters: plinth, shaft, capital
        _wy_box(m, f, a - .03, a + .48, -.2, .03, G + 4.55, G + 4.9, WY_STONE)
        _wy_box(m, f, a, a + .45, -.15, .04, G + 4.85, G + 9.4, WY_STONE)
        _wy_box(m, f, a - .06, a + .51, -.25, .05, G + 9.35, G + 9.7, WY_CARVE)
    for u in bays:
        _wy_box(m, f, u - .85, u + .85, -.05, .04, G - .02, G + 3.1, WY_WOOD)            # the foyer doors
        _wy_slab(m, f, _wy_disc(u, G + 5.55, .8), -.12, .01, WY_CARVE)                   # oculus in its enriched frame
        _wy_slab(m, f, _wy_disc(u, G + 5.55, .5), -.16, 0, WY_WIN, True)
        # The loggia: a bowed balconette on a corbel, the arched window with its shell head and archivolt, a keystone
        solid(m, [[(*_wy_pt(f, u + a * hw2, w), z) for a, w in ((-1, -d), (1, -d), (1, .02), (-1, .02))]
                  for z, hw2, d in ((G + 6.0, .4, .1), (G + 6.42, .55, .5))], WY_CARVE)
        bow = [(u - .95, .03), (u + .95, .03), (u + .95, -.3), (u + .6, -.62), (u - .6, -.62), (u - .95, -.3)]
        solid(m, [[(*_wy_pt(f, a, w), z) for a, w in bow] for z in (G + 6.4, G + 6.62)], WY_CARVE)
        _wy_rail(m, f, "u", -.42, u - .6, u + .6, G + 6.6, G + 7.45)
        _wy_box(m, f, u - .62, u + .62, -.06, .02, G + 6.6, G + 9.35, WY_WIN, True)
        _wy_slab(m, f, [(u + .62 * math.cos(math.pi * i / 6), G + 9.35 + .62 * math.sin(math.pi * i / 6)) for i in range(7)], -.05, .015, WY_CARVE)
        _wy_archivolt(m, f, u, .62, .82, G + 6.6, G + 9.35, -.1, .03, WY_STONE, 6)
        _wy_box(m, f, u - .17, u + .17, -.16, .01, G + 9.85, G + 10.35, WY_CARVE)
    for u in (7.675, L - 7.675):                                     # cartouches on the outer piers
        _wy_slab(m, f, _wy_disc(u, G + 10.95, .42, 8), -.2, 0, WY_CARVE)
    _wy_box(m, f, c0 + .04, c1 - .04, -.18, .01, G + 10.4, G + 10.65, WY_STONE)        # architrave
    _wy_stack(m, f, c0 + .02, c1 - .02, 0, 6.38, [(G + 11.6, .03), (G + 11.85, .22), (G + 12.02, .5), (G + 12.25, .5)],
              WY_STONE, ends=False)

    # The sculpted pediment against the blind attic: raking cornices, a recessed tympanum, a bust on an altar between reclining
    # figures and putti
    B, mid, k = G + 12.2, L / 2, 1.75 / (L / 2 - 7.0)
    _wy_slab(m, f, [(7.15, B), (L - 7.15, B), (mid, B + 1.74)], .35, 1.25, WY_CARVE)
    for s in (-1, 1):
        _wy_slab(m, f, [(mid + s * .55, B + .06), (mid + s * 2.4, B + .06), (mid + s * 2.4, B + .55), (mid + s * .9, B + .95)],
                 .08, .4, WY_STONE)
        _wy_slab(m, f, [(mid + s * 3.0, B + .06), (mid + s * 4.1, B + .06), (mid + s * 3.9, B + .42), (mid + s * 3.2, B + .58)],
                 .1, .4, WY_STONE)
    rake = lambda u, z: [(*_wy_pt(f, u, w), zz) for w, zz in ((-.4, z), (.95, z), (.95, z + .42), (-.4, z + .42))]
    solid(m, [rake(6.95, B), rake(mid, B + (mid - 6.95) * k), rake(L - 6.95, B)], WY_STONE)          # the raking cornices
    _wy_box(m, f, mid - .35, mid + .35, .05, .4, B + .05, B + .72, WY_STONE)
    _wy_turn(m, f, mid, .22, [(B + .7, .14), (B + .9, .2), (B + 1.12, .17), (B + 1.3, .1)], WY_STONE, 6)

    # The attic over the centre, its cornice, the balustrade and five urns
    _wy_box(m, f, c0 + .05, c1 - .05, 1.2, 6.45, G + 12.22, G + 13.55, WY_STONE)
    _wy_stack(m, f, c0 + .07, c1 - .07, 1.2, 6.4, [(G + 13.5, .03), (G + 13.6, .12), (G + 13.75, .12)], WY_STONE, ends=False)
    z0, z1 = G + 13.73, G + 14.5
    _wy_rail(m, f, "u", 1.25, c0 + .05, c1 - .05, z0, z1)
    for u in (8.0, mid - 2.3, mid, mid + 2.3, L - 8.0):
        _wy_pedestal(m, f, u, 1.25, z0, z1)

    for north_wing in (True, False):
        _wy_wing(m, f, L, north_wing)

    # The 1920s glass and iron canopy over the ground floor, its line of lamps, tie rods to the wall
    _wy_box(m, f, .4, L - .4, -2.7, .05, G + 3.55, G + 3.85, "iron")
    _wy_box(m, f, .45, L - .45, -2.75, -2.6, G + 3.45, G + 3.6, "warm-glass")
    for u in (8.4, L / 2 - 1.2, L / 2 + 1.2, L - 8.4):
        m.beam((*_wy_pt(f, u, -2.4), G + 3.8), (*_wy_pt(f, u, .02), G + 4.5), .03, "iron", 4)
    return m


MODELS = {"wyndhams-theatre": wyndhams_theatre}
