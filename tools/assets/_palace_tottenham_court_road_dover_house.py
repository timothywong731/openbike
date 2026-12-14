"""Dover House, Whitehall (Historic England 1066101, grade I; OSM way 1902531). James Paine's mansion of 1755-58 for Sir Matthew
Featherstonhaugh, enlarged for the Duke of York in 1787 by Henry Holland, who built a porticoed forebuilding with a circular
entrance hall on the site of Paine's forecourt. From the list entry: Portland stone, slate roof. The Whitehall front is Holland's
"very sophisticated Parisian neo-Classical screen": a central tetrastyle Greek Ionic pedimented portico projecting over the pavement;
flanking recessed sections of fine ashlar rusticated screen wall, the entablature broken forward over 4 free-standing columns of the
same order surmounted by neo-classical vases; the entablature and balustraded parapet carried across over the similarly rusticated
blind end walls of Paine's low single-storey wings. Behind it the circular saucer-domed hall lit by a lantern, and behind that
Paine's house: 3 storeys and a dormered hipped roof, 5 windows wide; its Horse Guards Parade front has a rusticated ground floor,
pedimented first-floor windows, the central one a Venetian window in a semicircular arched recess, a continuous iron balcony to the
first floor, a crowning cornice and balustraded parapet, and a 3-storey one-window south extension. No lettering: the office's
name over the door is not a historic inscription.

Look from Wikimedia Commons photographs (look-only, never traced): "Dover House 1.jpg" (the whole Whitehall front square on from
across the road: the long blind south end wall, the two free columns each side, the portico, the balustrade, the lead saucer dome
over the screen, the house's slate roof, dormers and stacks behind), "Scotland Office, Dover House, Whitehall 01.jpg" and "02.jpg"
and "Scotland Office, Dover House, Whitehall, London, UK - 20130629.jpg" (the portico close: the column spacing, the wider middle
intercolumniation, the plain tympanum and apex block, the arched doorway with its voussoirs, fanlight and blue doors between
pilasters, the antae, the banded rustication, the vases on the broken entablature, the area railings) and "Dover House Scottish
Office (West Face - 01).jpg" (the Horse Guards Parade front: 5 bays, pedimented first-floor windows, the Venetian window in its
arched recess, the balustrade, the dormers and tall stacks).

Survey frame (palace_tottenham_court_road_survey.json "dover-house"): x across (south), y along bearing 79.6 deg (+y east, at
Whitehall, whose rideable line runs 30 m in front). The screen is built in its own frame: u along the recessed screen's face from
its south end (OSM node 20) to its north end (node 21), so +u runs left to right seen from Whitehall, w outward to the street. The
house is built in a frame on its Horse Guards Parade front (OSM nodes 6 to 7): s along it from the north-west corner, r inward
(east). Heights from the EA LiDAR: pavement 4.40 m OD (DTM along the front; 4.12 lowest), the screen's balustrade at 7.3-7.7 m over
the pavement, the dome's crown at 11.5 m, the house's parapet at 14 m, its roof flat at 16-17 m and the stacks at 19.5 m (the DSM
top, 23.93 m OD). Column spacing, storey heights and the bays from the photographs scaled to those.
"""
import math

from city_landmarks import ccw, clip, lathe, newell, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"dover-house"}
FINISH = {"dover-house-stack": "bfae8f"}   # the weathered stone of the stacks (darker and warmer than the ashlar)

DH_G = 4.40                   # the pavement on Whitehall (DTM along the front)
DH_BASE = 4.02                # under the lowest DTM point (4.12); overlapping parts' feet step down from it by a centimetre or two
DH_STONE, DH_SHADE, DH_WIN, DH_DOOR, DH_IRON = "portland", "portland-shade", "window-dark", "blue", "iron"
DH_ROOF, DH_LEAD, DH_FLAT, DH_STACK = "slate", "lead", "lead-dark", "dover-house-stack"
DH_URN = [(0, .25), (.15, .25), (.24, .13), (.5, .36), (.8, .37), (1.05, .18), (1.2, .22), (1.42, .04)]

# The screen's heights over the pavement (the portico's run 0.03 m higher so no two faces lie in one plane)
DH_ENT, DH_COR, DH_PAR = 5.5, 6.8, 7.7        # architrave foot, cornice top, balustrade coping top


def _dh_frame(a, b, side):
    """Origin a, unit t along a->b, unit n square to it: side +1 to the right of a->b (outward on a counter-clockwise outline)."""
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, side * ty, -side * tx)


def _dh_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _dh_uw(f, p):
    dx, dy = p[0] - f[0], p[1] - f[1]
    return (dx * f[2] + dy * f[3], dx * f[4] + dy * f[5])


def _dh_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    pts = [_dh_pt(f, u0, w0), _dh_pt(f, u1, w0), _dh_pt(f, u1, w1), _dh_pt(f, u0, w1)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _dh_slab(m, f, section, w0, w1, color, sheen=False):
    """A convex section in the frame's u-z, run from w0 to w1."""
    solid(m, [[(*_dh_pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def _dh_stack(m, f, u0, u1, wb, wf, levels, color, ends=False):
    """A moulding (entablature, cornice) as one solid: rectangles at each (z, d) from wb (buried) out to wf + d."""
    rings = []
    for z, d in levels:
        e = d if ends else 0
        rings.append([(*_dh_pt(f, a, b), z) for a, b in ((u0 - e, wb), (u1 + e, wb), (u1 + e, wf + d), (u0 - e, wf + d))])
    solid(m, rings, color)


def _dh_prism(m, pts, z0, z1, wall, top):
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], [wall] * (len(pts) + 1) + [top])


def _dh_entablature(m, f, u0, u1, wb, wf, dz=0.0, ends=False):
    """The screen's Ionic entablature from u0 to u1, its face at wf (back buried at wb): architrave, frieze and cornice, raised dz;
    with ends, returned round both ends."""
    z = DH_G + DH_ENT + dz
    for za, zb, d, back in ((z, z + .45, .08, wb), (z + .45, z + .9, .02, wb + .05)):   # backs apart: no shared edges
        e = d if ends else 0
        _dh_box(m, f, u0 - e, u1 + e, back, wf + d, za, zb, DH_STONE)
    _dh_stack(m, f, u0, u1, wb, wf, [(z + .9, .06), (z + 1.05, .24), (z + 1.18, .45), (z + 1.3, .45)], DH_STONE, ends)


def _dh_inset(pts, d):
    """A counter-clockwise outline with every edge moved d inward (each corner where its two moved edges meet)."""
    out = []
    for i, p in enumerate(pts):
        a, c = pts[i - 1], pts[(i + 1) % len(pts)]
        (ax, ay), (bx, by) = [(q[0] - r[0], q[1] - r[1]) for q, r in ((p, a), (c, p))]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        ax, ay, bx, by = ax / la, ay / la, bx / lb, by / lb
        pa = (a[0] - ay * d, a[1] + ax * d)                  # a point on each moved edge (inward: left of the edge)
        pb = (p[0] - by * d, p[1] + bx * d)
        den = ax * by - ay * bx
        if abs(den) < 1e-6:
            out.append(pb)
            continue
        t = ((pb[0] - pa[0]) * by - (pb[1] - pa[1]) * bx) / den
        out.append((pa[0] + ax * t, pa[1] + ay * t))
    return out


def _dh_column(m, f, u, w, top):
    """A Greek Ionic column on its square plinth: base mouldings, a tapered 12-sided shaft, the volute capital (the bolster with a
    volute disc at each corner, front and back) and the abacus, up to top."""
    c = _dh_pt(f, u, w)
    _dh_box(m, f, u - .47, u + .47, w - .47, w + .47, DH_BASE + .01, DH_G + .25, DH_STONE)
    lathe(m, *c, [(DH_G + .24, .42), (DH_G + .36, .42), (DH_G + .43, .36), (DH_G + .5, .345), (top - .5, .29), (top - .46, .33),
                  (top - .36, .33)], DH_STONE, 12)
    _dh_box(m, f, u - .48, u + .48, w - .27, w + .27, top - .4, top - .14, DH_STONE)
    for s in (-1, 1):                                    # the street-facing volutes only: the back ones face the wall
        disc = [(u + s * .36 + .13 * math.cos(math.tau * k / 8), top - .27 + .13 * math.sin(math.tau * k / 8)) for k in range(8)]
        _dh_slab(m, f, disc, w + .26, w + .31, DH_SHADE)
    _dh_box(m, f, u - .41, u + .41, w - .41, w + .41, top - .15, top, DH_STONE)


def _dh_rail(m, f, axis, c, s0, s1, z0, z1, pitch=.36):
    """A balustrade along u (axis "u", centred on w = c) or along w (centred on u = c) from s0 to s1: plinth, square balusters,
    coping."""
    def box(a0, a1, b0, b1, za, zb):
        if axis == "u":
            _dh_box(m, f, a0, a1, b0, b1, za, zb, DH_STONE)
        else:
            _dh_box(m, f, b0, b1, a0, a1, za, zb, DH_STONE)
    box(s0, s1, c - .2, c + .2, z0, z0 + .16)
    box(s0, s1, c - .23, c + .23, z1 - .14, z1)
    n = max(1, round((s1 - s0) / pitch))
    for k in range(n):
        s = s0 + (s1 - s0) * (k + .5) / n
        lathe(m, *_dh_pt(f, *((s, c) if axis == "u" else (c, s))), [(z0 + .15, .07), (z0 + .32, .11), (z1 - .13, .06)], DH_STONE, 4)


def _dh_railing(m, f, axis, c, s0, s1):
    """Iron area railings along u (axis "u", on w = c) or along w (on u = c) from s0 to s1: two rails and bars 0.16 m apart."""
    at = (lambda s: (s, c)) if axis == "u" else (lambda s: (c, s))
    for z0, z1 in ((DH_G + .08, DH_G + .14), (DH_G + 1.12, DH_G + 1.18)):
        (u0, w0), (u1, w1) = at(s0), at(s1)
        _dh_box(m, f, min(u0, u1) - (.03 if axis == "w" else 0), max(u0, u1) + (.03 if axis == "w" else 0),
                min(w0, w1) - (.03 if axis == "u" else 0), max(w0, w1) + (.03 if axis == "u" else 0), z0, z1, DH_IRON)
    n = round((s1 - s0) / .16)
    for k in range(1, n):
        p = _dh_pt(f, *at(s0 + (s1 - s0) * k / n))
        m.beam((*p, DH_G - .2), (*p, DH_G + 1.3), .014, DH_IRON, 4)


def _dh_pedestal(m, f, u, w, z0, z1, urn=True, half=.3):
    _dh_box(m, f, u - half, u + half, w - half, w + half, z0 - .03, z1 + .05, DH_STONE)
    if urn:
        lathe(m, *_dh_pt(f, u, w), [(z1 + .04 + z, r) for z, r in DH_URN], DH_STONE, 8)


def _dh_arch_ring(m, f, cu, zs, r0, r1, w0, w1, color, n=7):
    """An arch's ring of voussoirs, one swept solid: a half ring of n facets between radii r0 and r1 springing at zs."""
    rings = [[(*_dh_pt(f, cu + r * math.cos(a), w), zs + r * math.sin(a)) for r, w in ((r0, w0), (r1, w0), (r1, w1), (r0, w1))]
             for a in (math.pi * (1 - k / n) for k in range(n + 1))]
    mid = [[sum(q[i] for q in r) / 4 for i in range(3)] for r in rings[:2]]
    if sum(a * (b - c) for a, b, c in zip(newell(rings[0]), mid[1], mid[0])) < 0:      # the first ring faces the sweep
        rings = [r[::-1] for r in rings]
    m.profile(rings, color)


def _dh_courses(m, f, u0, u1, w, z0, z1, pitch=.5):
    """Banded rustication: courses pitch high with a 0.05 m channel under each, their face at w, 0.1 m deep."""
    n = round((z1 - z0) / pitch)
    for k in range(n):
        za = z0 + (z1 - z0) * k / n
        _dh_box(m, f, u0, u1, w - .1, w, za + .05, za + (z1 - z0) / n, DH_STONE)


def _dh_screen(m, f, out):
    """Holland's screen to Whitehall: the rusticated end walls of the wings, the recessed screen with its 4 free columns under the
    broken entablature and vases, the portico, the doors and the area railings."""
    G = DH_G
    south = [_dh_uw(f, out[i]) for i in (18, 19)]        # the south wing's end wall front (OSM nodes 18, 19)
    north = [_dh_uw(f, out[i]) for i in (0, 1)]           # the north wing's (nodes 0, 1)
    us, ws = min(p[0] for p in south), sum(p[1] for p in south) / 2
    un, wn = max(p[0] for p in north), sum(p[1] for p in north) / 2
    L = _dh_uw(f, out[21])[0]                            # the recessed screen's length (u of its north end)
    uc = L / 2                                           # the portico's axis

    # The end walls of the wings: core, banded rustication, plinth, entablature, balustrade with returns to the recessed screen
    for u0, u1, wf, outer in ((us, 0, ws, us), (L, un, wn, un)):
        _dh_box(m, f, u0, u1, -1.2, wf - .04, DH_BASE - .01, G + DH_ENT + .02, DH_SHADE)
        e0, e1 = (u0 - .03, u1 + .03)
        _dh_courses(m, f, e0, e1, wf, G + .45, G + 5.45)
        _dh_box(m, f, e0 - .02, e1 + .02, wf - .3, wf + .06, DH_BASE - .02, G + .45, DH_STONE)
        _dh_entablature(m, f, u0, u1, -1.2, wf)
        a, b = (u0 + .35, u1 - .3) if outer < 0 else (u0 + .3, u1 - .35)
        _dh_rail(m, f, "u", wf - .25, a, b, G + DH_COR - .01, G + DH_PAR)
        inner = u1 - .35 if outer < 0 else u0 + .35
        _dh_pedestal(m, f, outer + (.35 if outer < 0 else -.35), wf - .25, G + DH_COR, G + DH_PAR + .1, False)
        _dh_pedestal(m, f, inner, wf - .25, G + DH_COR, G + DH_PAR + .1, False)
        _dh_pedestal(m, f, inner, .15, G + DH_COR, G + DH_PAR + .1, False)
        _dh_rail(m, f, "w", inner, .45, wf - .55, G + DH_COR - .01, G + DH_PAR)

    # The recessed screen: core, banded rustication, plinth course, entablature (stopping at the portico) and balustrade
    pl, pr = uc - 4.15, uc + 4.15                        # the portico's entablature (the DSM: 9 m wide over the cornice)
    _dh_box(m, f, 0, L, -1.15, -.04, DH_BASE - .01, G + DH_ENT + .02, DH_SHADE)
    _dh_courses(m, f, -.05, L + .05, 0, G + .45, G + 5.45)
    _dh_box(m, f, -.05, L + .05, -.3, .06, DH_BASE - .02, G + .45, DH_STONE)
    for a, b in ((0, pl), (pr, L)):
        _dh_entablature(m, f, a, b, -1.15, 0)
    for a, b, die in ((-.1, pl - .75, pl - .5), (pr + .75, L + .1, pr + .5)):
        _dh_rail(m, f, "u", .15, a, b, G + DH_COR - .01, G + DH_PAR)
        _dh_pedestal(m, f, die, .15, G + DH_COR, G + DH_PAR + .1, False)
    # The free columns, the entablature broken forward over each, a vase on a pedestal over it
    for u in (1.9, 4.6, L - 4.6, L - 1.9):
        _dh_column(m, f, u, 1.0, G + DH_ENT + .02)
        _dh_entablature(m, f, u - .5, u + .5, -.3, 1.45, .02, True)
        _dh_pedestal(m, f, u, 1.0, G + DH_COR + .02, G + DH_PAR + .12)
    # The two doors in the recessed bays by the end walls, under stone lintels
    for a in (.3, L - 1.3):
        _dh_box(m, f, a, a + 1.0, -.06, .05, G - .1, G + 2.85, DH_DOOR)
        _dh_box(m, f, a - .2, a + 1.2, -.06, .09, G + 2.85, G + 3.2, DH_STONE)
    # Area railings on the column line, returned to the antae of the portico
    for a, b in ((-.05, pl + .25), (pr - .25, L + .05)):
        _dh_railing(m, f, "u", 1.0, a, b)
    for u in (pl + .2, pr - .2):
        _dh_railing(m, f, "w", u, .1, 1.0)

    # The portico: four columns (the middle intercolumniation wider), the entablature returned to the screen, the pediment
    pz = .03
    top = G + DH_ENT + pz
    for k in (-3.65, -1.55, 1.55, 3.65):
        _dh_column(m, f, uc + k, 3.0, top + .02)
    _dh_entablature(m, f, pl, pr, -.3, 3.45, pz, True)
    pb = G + DH_COR + pz
    k = .25                                              # the pediment's pitch: 14 deg (16 in the photographs; the DSM's ridge is lower)
    rise = (uc - pl + .4) * k
    rake = lambda u, z: [(*_dh_pt(f, u, w), zz) for w, zz in ((-.3, z), (3.88, z), (3.88, z + .32), (-.3, z + .32))]
    solid(m, [rake(pl - .4, pb - .02), rake(uc, pb - .02 + rise), rake(pr + .4, pb - .02)], DH_STONE)
    _dh_slab(m, f, [(pl - .4, pb - .02), (pr + .4, pb - .02), (uc, pb + rise + .14)], -.25, 3.3, DH_STONE)   # tympanum and roof
    _dh_box(m, f, uc - .35, uc + .35, 3.0, 3.7, pb + rise + .2, pb + rise + .55, DH_STONE)          # the block on the apex
    # The portico's back wall: antae at the corners, the arched doorway between pilasters (blue doors, fanlight, voussoirs), a step
    for s in (-1, 1):
        _dh_box(m, f, uc + s * 3.65 - .3, uc + s * 3.65 + .3, -.08, .28, G - .1, top + .01, DH_STONE)
        _dh_box(m, f, uc + s * 3.65 - .38, uc + s * 3.65 + .38, -.11, .36, top - .3, top + .03, DH_STONE)
        _dh_box(m, f, uc + s * 1.33 - .23, uc + s * 1.33 + .23, -.07, .18, G + .15, G + 4.4, DH_STONE)
        _dh_box(m, f, uc + s * 1.33 - .29, uc + s * 1.33 + .29, -.09, .24, G + 4.4, G + 4.62, DH_STONE)
    _dh_box(m, f, uc - .8, uc + .8, -.06, .05, G + .14, G + 2.75, DH_DOOR)
    _dh_slab(m, f, [(uc + .8 * math.cos(math.pi * i / 8), G + 2.75 + .8 * math.sin(math.pi * i / 8)) for i in range(9)],
             -.05, .04, DH_WIN, True)
    _dh_arch_ring(m, f, uc, G + 2.75, .8, 1.32, -.04, .12, DH_STONE)
    _dh_box(m, f, uc - 1.15, uc + 1.15, -.1, .7, DH_BASE + .03, G + .15, DH_STONE)
    return uc


def _dh_house(m, out):
    """Paine's house behind: 3 storeys, 5 bays, the cornice and balustrade, the dormered hipped roof with its flat and stacks, the
    Horse Guards Parade front's rusticated ground floor, pedimented first-floor windows and the Venetian window in its recess."""
    G = DH_G
    h = _dh_frame(out[6], out[7], -1)                     # s along the Parade front from its north-west corner, r inward
    S, R = math.dist(out[6], out[7]), 18.6               # 5 bays; the east wall where the DSM's parapet line runs
    bays = [S / 2 + 4.0 * k for k in (-2, -1, 0, 1, 2)]
    _dh_box(m, h, 0, S, 0, R, DH_BASE - .03, G + 12.4, DH_STONE)
    # Parade front: rusticated ground floor to the balcony band, the iron balcony, the windows
    _dh_box(m, h, .03, S - .03, -.05, .3, DH_BASE - .01, G + 4.4, DH_SHADE)
    _dh_courses_r(m, h, -.03, S + .03, G + .5, G + 4.25)
    _dh_box(m, h, -.02, S + .02, -.2, .2, G + 4.35, G + 4.6, DH_STONE)
    _dh_box(m, h, .2, S - .2, -.85, -.19, G + 4.6, G + 4.7, DH_IRON)
    _dh_box(m, h, .2, S - .2, -.85, -.79, G + 5.55, G + 5.62, DH_IRON)
    for k in range(1, 34):
        s = .2 + (S - .4) * k / 34
        m.beam((*_dh_pt(h, s, -.82), G + 4.69), (*_dh_pt(h, s, -.82), G + 5.56), .02, DH_IRON, 4)
    for s in bays:
        _dh_box(m, h, s - .6, s + .6, -.18, -.04, G + 1.3, G + 3.4, DH_WIN, True)       # ground floor, in the rustication
        _dh_box(m, h, s - .55, s + .55, -.06, .05, G + 9.6, G + 10.9, DH_WIN, True)      # second floor
        if s == bays[2]:
            continue
        _dh_box(m, h, s - .65, s + .65, -.06, .05, G + 5.0, G + 7.4, DH_WIN, True)
        _dh_box(m, h, s - .85, s + .85, -.2, .02, G + 7.45, G + 7.6, DH_STONE)
        _dh_slab_r(m, h, [(s - .9, G + 7.58), (s + .9, G + 7.58), (s, G + 8.15)], -.22, .06, DH_STONE)
    c = bays[2]                                           # the Venetian window in its arched recess
    _dh_slab_r(m, h, [(c - 1.75, G + 4.62), (c + 1.75, G + 4.62)] +
               [(c + 1.75 * math.cos(math.pi * i / 8), G + 7.3 + 1.75 * math.sin(math.pi * i / 8)) for i in range(9)],
               -.04, .02, DH_SHADE)
    _dh_slab_r(m, h, [(c - .6, G + 5.0), (c + .6, G + 5.0)] +
               [(c + .6 * math.cos(math.pi * i / 6), G + 7.0 + .6 * math.sin(math.pi * i / 6)) for i in range(7)],
               -.08, .03, DH_WIN, True)
    for s in (-1, 1):
        _dh_box(m, h, c + s * 1.05 - .3, c + s * 1.05 + .3, -.08, .04, G + 5.0, G + 6.85, DH_WIN, True)
        _dh_box(m, h, c + s * 1.05 - .42, c + s * 1.05 + .42, -.16, .05, G + 6.85, G + 7.0, DH_STONE)
    # The other sides: second-floor windows (the first floor sits behind the wings and the forebuilding)
    for s in bays:
        _dh_box(m, h, s - .55, s + .55, R - .05, R + .06, G + 9.6, G + 10.9, DH_WIN, True)
    for r in (4.5, 9.3, 14.1):
        _dh_box(m, h, -.06, .05, r - .55, r + .55, G + 9.6, G + 10.9, DH_WIN, True)
        _dh_box(m, h, -.06, .05, r - .6, r + .6, G + 6.7, G + 8.0, DH_WIN, True)
    # Crowning cornice; the balustrade on the two fronts with dies at the corners and the bay divisions, plain at the ends
    rings = []
    for z, d in ((G + 12.3, .03), (G + 12.45, .2), (G + 12.6, .42), (G + 12.9, .42)):
        rings.append([(*_dh_pt(h, a, b), z) for a, b in ((-d, -d), (S + d, -d), (S + d, R + d), (-d, R + d))])
    solid(m, rings, DH_STONE)
    z0, z1 = G + 12.89, G + 13.8
    for r in (.25, R - .25):
        cuts = [.25] + [(a + b) / 2 for a, b in zip(bays, bays[1:])] + [S - .25]
        for a, b in zip(cuts, cuts[1:]):
            _dh_rail(m, h, "u", r, a + .3, b - .3, z0, z1, .4)
        for s in cuts:
            _dh_pedestal(m, h, s, r, z0 + .01, z1 + .05, False)
    for s in (.25, S - .25):
        for a, b in ((.25, R / 2), (R / 2, R - .25)):
            _dh_box(m, h, s - .2, s + .2, a + .3, b - .3, z0, z1, DH_STONE)     # the ends: a plain blocking course
        _dh_pedestal(m, h, s, R / 2, z0 + .01, z1 + .05, False)
    # The hipped roof: steep slate slopes to a lead flat; dormers with pediments; the stacks
    roof = [[(*_dh_pt(h, a, b), z) for a, b in ((i, i), (S - i, i), (S - i, R - i), (i, R - i))] for z, i in ((G + 12.88, .6), (G + 16.8, 3.6))]
    solid(m, roof, [DH_ROOF] * 5 + [DH_FLAT])
    for r0, r1, face in ((.95, 3.2, .95), (R - 3.2, R - .95, R - .95)):
        for s in bays[1:4]:
            _dh_box(m, h, s - .75, s + .75, r0, r1, G + 12.85, G + 14.8, DH_STONE)
            gable = [(s - .9, G + 14.75), (s + .9, G + 14.75), (s, G + 15.4)]
            _dh_slab_r(m, h, gable, r0 - .1, r1 + .1, DH_STONE)
            out_r = face - .04 if face < R / 2 else face + .04
            _dh_box(m, h, s - .4, s + .4, min(face, out_r), max(face, out_r), G + 13.2, G + 14.5, DH_WIN, True)
    for s, r, a, b in ((5.6, 3.4, 1.1, .5), (S - 5.6, 3.4, 1.1, .5), (5.6, R - 3.4, 1.1, .5), (S - 5.6, R - 3.4, 1.1, .5),
                       (3.4, R / 2, .5, 1.1), (S - 3.4, R / 2, .5, 1.1)):
        _dh_box(m, h, s - a, s + a, r - b, r + b, G + 14.5, G + 19.2, DH_STACK)
        _dh_box(m, h, s - a - .12, s + a + .12, r - b - .12, r + b + .12, G + 19.2, G + 19.45, DH_STACK)
    return h


def _dh_courses_r(m, h, s0, s1, z0, z1, pitch=.5):
    """Banded rustication on the house's Parade front (face at r = -0.1)."""
    n = round((z1 - z0) / pitch)
    for k in range(n):
        za = z0 + (z1 - z0) * k / n
        _dh_box(m, h, s0, s1, -.12, .1, za + .05, za + (z1 - z0) / n, DH_STONE)


def _dh_slab_r(m, h, section, r0, r1, color, sheen=False):
    """A convex section in the house frame's s-z, run from r0 to r1."""
    solid(m, [[(*_dh_pt(h, s, r), z) for s, z in section] for r in (r0, r1)], color, sheen)


def dover_house(p):
    m = KitMesh()
    G = DH_G
    out = ccw([tuple(v) for v in p["outline"]])
    assert len(out) == 22 and math.dist(out[20], (11.364, 16.865)) < .01, "the OSM outline changed: check the node indices"
    f = _dh_frame(out[20], out[21], 1)                   # the recessed screen, south end first; w outward to Whitehall

    # The wings and the forebuilding behind the screen, on OSM's outline (moved 5 cm in so the house's walls stand clear of it)
    _dh_prism(m, clip(_dh_inset(out, .05), lambda q: -_dh_uw(f, q)[1] - .3), DH_BASE, G + 6.3, DH_STONE, DH_FLAT)
    uc = _dh_screen(m, f, out)
    h = _dh_house(m, out)
    # The 3-storey south extension on the Parade front
    ext = clip(clip(out, lambda q: q[0] - 10.3), lambda q: -5.5 - q[1])
    _dh_prism(m, ext, DH_BASE - .05, G + 12.0, DH_STONE, DH_FLAT)
    for z0, z1 in ((G + 1.3, G + 3.4), (G + 5.0, G + 7.4), (G + 9.6, G + 10.9)):
        _dh_box(m, h, 25.0, 26.2, 2.0, 2.12, z0, z1, DH_WIN, True)

    # Holland's circular hall: the drum, a balustrade round the saucer dome, the dome, the low lantern. The DSM centres it 0.6 m
    # south of the portico's axis and reads the dome 9.5 m over the pavement 6.5 m out, its crown at 11.6 m
    cx, cy = _dh_pt(f, uc - .6, -9.0)
    R = 7.6
    lathe(m, cx, cy, [(G + 6.0, R), (G + 7.27, R)], DH_STONE, 32)
    n = 88
    for k in range(n):
        a = math.tau * (k + .5) / n
        lathe(m, cx + (R - .15) * math.cos(a), cy + (R - .15) * math.sin(a), [(G + 7.25, .07), (G + 7.42, .11), (G + 7.98, .06)],
              DH_STONE, 4)
    lathe(m, cx, cy, [(G + 7.96, R + .08), (G + 8.12, R + .08)], DH_STONE, 32)
    lathe(m, cx, cy, [(G + 7.9, 7.1), (G + 8.6, 6.85), (G + 9.4, 6.2), (G + 10.1, 5.1), (G + 10.8, 3.6), (G + 11.3, 2.2),
                      (G + 11.48, 1.45)], DH_LEAD, 32)
    lathe(m, cx, cy, [(G + 11.4, 1.35), (G + 11.72, 1.35), (G + 11.72, 1.5), (G + 11.84, 1.5), (G + 12.05, .5), (G + 12.1, .15)],
          DH_LEAD, 12)
    for k in range(8):
        a = math.tau * k / 8
        _dh_box(m, (cx + (R - .15) * math.cos(a), cy + (R - .15) * math.sin(a), math.cos(a + math.pi / 2), math.sin(a + math.pi / 2),
                    math.cos(a), math.sin(a)), -.22, .22, -.22, .22, G + 7.26, G + 8.05, DH_STONE)
    return m


MODELS = {"dover-house": dover_house}
