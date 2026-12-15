"""The Dominion Theatre, 268-269 Tottenham Court Road (Historic England 1379033, II; OSM way 183366864). W. and T.R. Milburn,
1928-29: a steel frame behind a Portland stone front. From the list entry: a narrow front of three main bays; recessed entrance
doors, wooden and glazed in panels to full height, across the whole front under a projecting canopy; above, pilaster strips to the
corners and a projecting centre of three bays, sculptured plaques with masks at the bases of the pilaster strips; the front above
concave, with three square-headed apertures filled with decorative wrought-iron work; a simple cornice band, slightly raised to the
centre. No lettering: the theatre's name and the show signs are sign zones, left as plain panels (the frieze, the canopy fascia).

Look from Wikimedia Commons photographs (look-only, never traced): "Dominion Theatre, Tottenham Court Road - geograph.org.uk -
5212652.jpg" (the whole front by day: the two plain corner piers with their mask plaques, the four pilasters with scrolled capitals
and the two tiers of tall bronze-framed windows between them, the entablature and the name frieze, the concave attic with its three
fan grilles and the carved cartouche under the middle one, the canopy), "The Devil wears Prada at the Dominion Theatre, July
2025.jpg" (the same front square on, between its neighbours), "Dominion theatre.JPG" (the concave attic's cornice from below) and
"Dominion Theatre and Centre Point 2008-05-21.jpg" (the front's attic from the north, Corinthian House beyond it).

Survey frame (palace_tottenham_court_road_survey.json "dominion-theatre"): x across, y along bearing 218.5 deg. The front is OSM's
13.2 m edge from out[24] (its north end) to out[25] facing Tottenham Court Road and, beyond it, St Giles Circus, where the route
turns (the graph's Oxford Street, Charing Cross Road and New Oxford Street meet 25 m off its south corner; Tottenham Court Road
itself is not rideable here). Behind it OSM takes in the whole theatre: the foyer, the fly tower and the auditorium. Heights from
the EA 1 m LiDAR: pavement 25.65 m OD (DTM), lowest ground 23.15 (the Great Russell Street side); the DSM reads the canopy at
30.0, the front's attic at 43.5-44.5, the foyer roof behind it at 38.8, the fly tower 19-33 m back at 51.0-51.2 (front half) and
50.1 (back half), the auditorium block at 44-47 with a hipped roof rising to 50-51, and a lower strip along the Great Russell
Street side (36-43). The front's storeys are scaled from the photographs to the canopy and attic heights.
"""
import math

from city_landmarks import clip, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"dominion-theatre"}
FINISH = {"dominion-brick": "b29c7e",    # the buff stock brick of the fly tower and auditorium walls, weathered
          "dominion-stone": "d6cab3",    # the front's Portland stone, a weathered cream-grey (photos; the art bible's 0.78-0.7 scaling)
          "dominion-carved": "bdb09a",   # its carved plaques, panels and cartouche, a shade deeper
          "dominion-bronze": "5e4a2c"}   # the window frames and spandrels (photos: dark bronze, not gilt)
TOPS = {"dominion-theatre": (51.2, "EA LiDAR 1 m DSM: the fly tower's flat roof reads 51.0-51.2 m OD and nothing inside the "
                                   "footprint 1.5 m clear of its edges passes 51.6; the survey's 53.3 m top lies on the party wall "
                                   "with Corinthian House (OSM way 149173460), whose own DSM reaches 53.3")}

BASE = 23.0                  # under the lowest DTM point (23.15)
G = 25.65                    # the pavement in front (DTM)
WIN = "window-dark"


def _dom_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def _dom_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _dom_uw(f, q):
    dx, dy = q[0] - f[0], q[1] - f[1]
    return (dx * f[2] + dy * f[3], dx * f[4] + dy * f[5])


def _dom_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    prism(m, [_dom_pt(f, u0, w0), _dom_pt(f, u1, w0), _dom_pt(f, u1, w1), _dom_pt(f, u0, w1)], z0, z1, color, sheen)


def _dom_slab(m, f, section, w0, w1, color, sheen=False):
    """A section in the frame's u-z run from w0 to w1 inward."""
    solid(m, [[(*_dom_pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def _dom_run(m, f, section, u0, u1, color):
    """A section in the frame's w-z (a moulding's profile) run along u from u0 to u1."""
    solid(m, [[(*_dom_pt(f, u, w), z) for w, z in section] for u in (u0, u1)], color)


def _dom_off(poly, d):
    """A counter-clockwise polygon offset outward by d (inward when negative), mitred."""
    out = []
    for i, p1 in enumerate(poly):
        p0, p2 = poly[i - 1], poly[(i + 1) % len(poly)]
        e1, e2 = _dom_frame(p0, p1), _dom_frame(p1, p2)
        a = (p1[0] - e1[4] * d, p1[1] - e1[5] * d)
        b = (p1[0] - e2[4] * d, p1[1] - e2[5] * d)
        cross = e1[2] * e2[3] - e1[3] * e2[2]
        if abs(cross) < 1e-9:
            out.append(a)
            continue
        s = ((b[0] - a[0]) * e2[3] - (b[1] - a[1]) * e2[2]) / cross
        out.append((a[0] + s * e1[2], a[1] + s * e1[3]))
    return out


def _dom_cut(poly, *sides):
    """poly clipped to where every side(q) >= 0, near-duplicate corners dropped."""
    for side in sides:
        poly = clip(poly, side)
    return [q for i, q in enumerate(poly) if math.dist(q, poly[i - 1]) > 1e-3]


def _dom_left(a, b):
    """Distance to the left of the line a->b (linear in q, for clip)."""
    length = math.dist(a, b)
    return lambda q: ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / length


def dominion_theatre(p):
    m = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    assert len(out) == 26
    F = _dom_frame(out[24], out[25])                 # the front: u from its north end, w inward
    L = F[6]                                         # 13.17 m
    wmin = lambda d: (lambda q: _dom_uw(F, q)[1] - d)  # keep w >= d
    wmax = lambda d: (lambda q: d - _dom_uw(F, q)[1])
    umin = lambda d: (lambda q: _dom_uw(F, q)[0] - d)
    umax = lambda d: (lambda q: d - _dom_uw(F, q)[0])
    # The DSM's breaks behind the front, in the survey frame: the auditorium block's edge over the lower strip on the Great
    # Russell Street side (L1) and over the low rear range (L2)
    l1 = _dom_left((10.0, -17.0), (20.0, -1.0))
    l2 = _dom_left((-24.0, -20.0), (2.0, -31.0))

    # The body behind the front: everything up to the foyer roof, the auditorium block over it, the fly tower over that
    prism(m, _dom_cut(out, wmin(4.3)), BASE, 38.8, "dominion-brick")
    prism(m, _dom_off(_dom_cut(out, wmin(23.3), l1, l2), -.04), 38.7, 45.0, "dominion-brick")
    # the +x lobe past L1 north of y = -1, where the DSM holds at 44 (the lower strip beside it, south of y = -1, falls to 36-43)
    prism(m, _dom_off(_dom_cut(out, wmin(23.3), l2, lambda q: .1 - l1(q), lambda q: q[1] + 1.0), -.07), 38.65, 44.6, "dominion-brick")
    prism(m, [(1.5, -3.0), (12.0, -3.0), (12.0, 12.5), (1.5, 12.5)], 44.95, 46.8, "dominion-brick")   # the raised block (DSM 46-47)
    solid(m, [[(-12.0, -1.0, 44.92), (2.0, -1.0, 44.92), (2.0, -29.0, 44.92), (-12.0, -23.5, 44.92)],      # the auditorium's hipped roof
              [(-8.5, -11.5, 50.6), (-.5, -11.5, 50.6), (-.5, -23.5, 50.6), (-8.5, -21.5, 50.6)]], "slate")
    fly = [_dom_off(_dom_cut(out, wmin(23.5), wmax(30.6), umax(16.5)), -.07),
           _dom_off(_dom_cut(out, wmin(30.4), wmax(37.5), umax(16.5)), -.1)]
    for poly, z0, top, band in zip(fly, (44.9, 44.85), (51.15, 50.15), (46.3, 46.25)):
        prism(m, poly, z0, top, "dominion-brick")
        prism(m, _dom_off(poly, .12), top - .45, top - .2, "dominion-stone")        # coping
        prism(m, _dom_off(poly, .06), band, band + .25, "dominion-stone")          # string course
    # ponytail: the fly tower and auditorium walls are left blank, as seen from the street; no windows modelled on them

    # The ground storey: a recessed wall of doors across the whole front between two plain piers, under the canopy
    zone = _dom_cut(out, wmax(4.5))
    prism(m, _dom_off(_dom_cut(zone, wmin(1.5)), -.03), BASE - .09, 29.5, "dominion-stone")
    prism(m, _dom_off(_dom_cut(zone, umax(.9)), -.06), BASE - .12, 29.55, "dominion-stone")
    prism(m, _dom_off(_dom_cut(zone, umin(L - .9)), -.06), BASE - .12, 29.55, "dominion-stone")
    pitch = (L - 2.0) / 6
    for k in range(6):
        c = 1.0 + pitch * (k + .5)
        _dom_box(m, F, c - .78, c + .78, 1.40, 1.58, G - .05, 28.6, "wood-dark")
        for s in (-.4, .4):
            _dom_box(m, F, c + s - .26, c + s + .26, 1.34, 1.45, 25.95, 28.3, WIN, True)
    _dom_box(m, F, .9, L - .9, 1.45, 1.57, 28.7, 29.0, "dominion-bronze")
    _dom_box(m, F, -.4, L + .4, -2.7, 1.6, 28.95, 30.05, "iron")                 # the canopy (DSM 30.0), 2.7 m out
    _dom_box(m, F, -.45, L + .45, -2.75, -2.5, 29.1, 29.9, "edge")               # its fascia: a plain sign zone

    # The corner piers above the canopy, with their pilaster strips, mask plaques and top panels
    for lo, hi, strip, panel in ((0, 2.3, (.12, .6), (.85, 1.85)), (L - 2.3, L, (L - .6, L - .12), (L - 1.85, L - .85))):
        pier = _dom_off(_dom_cut(zone, wmin(.45), umin(lo), umax(hi)), -.09)
        prism(m, pier, 29.3, 44.3, "dominion-stone")
        prism(m, _dom_off(pier, .1), 44.2, 44.45, "dominion-stone")
        _dom_box(m, F, *strip, .44, .6, 29.35, 44.15, "dominion-stone")
        _dom_box(m, F, *panel, .42, .6, 30.6, 32.0, "dominion-carved")             # the mask plaques
        _dom_box(m, F, *panel, .47, .62, 41.6, 43.6, "dominion-carved")

    # The projecting centre: four pilasters with scrolled capitals, two tiers of bronze-framed windows, the entablature, the frieze
    prism(m, _dom_cut(zone, wmin(.2), umin(2.1), umax(L - 2.1)), 29.2, 40.2, "dominion-stone")
    us = [2.45 + k * (L - 4.9) / 3 for k in range(4)]
    for u in us:
        _dom_box(m, F, u - .4, u + .4, -.14, .32, 29.95, 30.4, "dominion-stone")
        _dom_box(m, F, u - .32, u + .32, -.08, .3, 30.35, 37.7, "dominion-stone")
        _dom_slab(m, F, [(u - .45, 37.65), (u + .45, 37.65), (u + .52, 37.87), (u + .45, 38.1), (u - .45, 38.1), (u - .52, 37.87)],
                  -.22, .34, "dominion-stone")
    for a, b in zip(us, us[1:]):
        c = (a + b) / 2
        _dom_box(m, F, c - .92, c + .92, .12, .36, 30.5, 37.35, "dominion-bronze")
        for z0, z1 in ((30.62, 33.1), (34.0, 37.23)):                           # three lights a tier, the glass over its frame
            _dom_box(m, F, c - .8, c + .8, .08, .22, z0, z1, WIN, True)
            for s in (-.27, .27):
                _dom_box(m, F, c + s - .035, c + s + .035, .03, .15, z0 - .05, z1 + .05, "dominion-bronze")
        _dom_box(m, F, c - .84, c + .84, .04, .16, 36.26, 36.34, "dominion-bronze")   # the upper tier's transom
    _dom_run(m, F, [(.6, 37.95), (-.15, 37.95), (-.15, 38.55), (-.5, 38.85), (-.5, 39.1), (.6, 39.1)], 1.9, L - 1.9, "dominion-stone")
    _dom_box(m, F, 3.0, L - 3.0, .06, .28, 39.25, 40.15, "dominion-stone")         # the name frieze: a plain sign zone

    # The concave attic: its front bowed back 1.1 m at the middle, straight across each grille so the grilles sit flat
    uc, hw = L / 2, L / 2 - 2.15
    bow = lambda u: .2 + 1.1 * (1 - ((u - uc) / hw) ** 2)
    grilles = [(c - .7, c + .7) for c in ((a + b) / 2 for a, b in zip(us, us[1:]))]
    knots = [2.15] + [u for g in grilles for u in g] + [L - 2.15]
    front = [(u, bow(u)) for u in knots]
    xy = lambda pts: [_dom_pt(F, u, w) for u, w in pts]
    prism(m, xy(front + [(L - 2.15, 4.2), (2.15, 4.2)]), 40.1, 43.3, "dominion-stone")
    band = [(u, w - .22) for u, w in front]
    band = [(2.05, band[0][1])] + band[1:-1] + [(L - 2.05, band[-1][1])]           # the cornice band, run into the piers
    prism(m, xy(band + [(L - 2.05, 4.1), (2.05, 4.1)]), 43.2, 43.5, "dominion-stone")
    mid = [(u, w - .3) for u, w in front[2:-2]]
    prism(m, xy(mid + [(mid[-1][0], 4.0), (mid[0][0], 4.0)]), 43.4, 43.8, "dominion-stone")   # the cornice raised to the centre
    for k, (a, b) in enumerate(grilles):
        g = _dom_frame(_dom_pt(F, a, bow(a)), _dom_pt(F, b, bow(b)))
        n = g[6]
        _dom_box(m, g, -.12, n + .12, -.04, .2, 40.55, 42.3, "dominion-carved")    # the square-headed opening's surround
        _dom_box(m, g, 0, n, -.1, .15, 40.7, 42.15, "iron")                       # its wrought-iron grille
        _dom_slab(m, g, [(n / 2 + .55 * math.cos(math.pi * i / 6), 40.72 + .55 * math.sin(math.pi * i / 6)) for i in range(7)],
                  -.16, -.05, "lead")                                             # the grille's fan
        if k == 1:                                                                # the carved cartouche under the middle one
            _dom_box(m, g, n / 2 - .6, n / 2 + .6, -.38, .12, 39.75, 40.85, "dominion-carved")
    return m


MODELS = {"dominion-theatre": dominion_theatre}
