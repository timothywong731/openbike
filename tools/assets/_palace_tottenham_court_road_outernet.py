"""Outernet London, Charing Cross Road at St Giles Circus (OSM way 1083568906; not listed, 2020s): the new landmark on the circus.
A black frame of finely ribbed cladding round gold-coloured metal: the Charing Cross Road front's north half and the St Giles
Square (plaza) face are the screen building, its giant screens filling glazed bays on the first to third floors, gold sawtooth
fins (vertical blades turned across the facade) over the glass above them, a gold corner pier between the two screens and a black
top band; the front's south half is gold panelling slit by tall narrow windows under a band of gold-framed glazing; the ground
storey is dark shop glass under a gold fascia. Over the plaza face the top storey is glass set back behind the frame. Behind,
the lower south range on the plaza: tall gold fins over glazing in a black ribbed frame, small trees on its roof, gold panelling
with slit windows on its St Giles end (look-only CC photographs, content/landmarks/SOURCES.md). The screens are flat bright
panels with no content; no names, logos or lettering.

Survey frame (osm-1083568906, bearing 256.1 deg): x across (+x NNW, to the plaza and Centre Point), y along (+y WSW, Charing Cross
Road, its graph centreline at y 32.5, the front at y 21). EA LiDAR DSM: the main block's roof 53.6 m OD, flush to the front over
the screen half (x -10..13) and set back 5 m over the front's south half (49.6 there) and 2.7 m from the plaza face (48.8-49
along it); a rooflight sloping from 55.7 (x -6) to 54 (x 7) over y 5-16, the DSM top; the south range 41.8 (x > 6.5), 45.4
(x -4.6..6.5) and 39.6 (its west tail); the strip between the two ranges (the outline's link across the courtyard, north of the
wall line through vertices 10, 11, 2 and 3) is open or low (25-34), modelled as a one-storey link. The survey eaves 53.6 is the
main block's own roof, not a neighbour's. DTM 25.0-25.3 all round.
"""
import math

from city_landmarks import along_edges, clip, lathe, solid
from urban import KitMesh

INSCRIPTIONS = {}
FINISH = {"otn-black": "262428", "otn-rib": "38353c", "otn-wall": "3d3a40", "otn-gold": "cfab5c", "otn-gold-dark": "9a7838",
          "otn-roof": "736d6e", "otn-plant": "8e8985", "otn-bezel": "18171b", "otn-screen-a": "e0587f", "otn-screen-b": "6cc4e8",
          "otn-top-glass": "52687a", "otn-leaf": "5f7d22"}

FLOOR = 29.6          # the ground storey's head: the gold fascia over it to 30.7
SCREEN = 30.7         # the screens' and the gold panelling's foot
MAIN = 53.65          # the main block's roof (DSM 53.6)
BODY = 49.55          # the frame's top over the setbacks (DSM 49.6 front, 48.8-49 plaza)
LINK = 3.2            # metres north of the wall line 10-11-2-3 where the main block starts
BAY = 1.3             # the screen building's frame plane: metres proud of the wall, so the screens stand back in deep bays


def _otn_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def _otn_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _otn_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    """A box in an edge's frame: u along it, w inward (negative stands out of the wall), z metres OD."""
    pts = [_otn_pt(f, u0, w0), _otn_pt(f, u1, w0), _otn_pt(f, u1, w1), _otn_pt(f, u0, w1)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _otn_fin(m, f, u, w, z0, z1, width, thick, ang, color):
    """A vertical blade centred at (u, w), width across, thick deep, turned ang (radians) from the facade."""
    c, s = math.cos(ang), math.sin(ang)
    pts = [(u + a * c * width / 2 - b * s * thick / 2, w + a * s * width / 2 + b * c * thick / 2)
           for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pts = [_otn_pt(f, uu, ww) for uu, ww in pts]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color)


def _otn_block(m, poly, z0, z1, wall, roof):
    """A closed prism over a counter-clockwise polygon, its top face roof-coloured, the rest wall-coloured."""
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(reversed(range(n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    m.add(verts, faces, [wall] * (n + 1) + [roof])


def _otn_ribbed(m, f, u0, u1, z0, z1, proud=.35):
    """A black pier of the frame, its face finely ribbed: ribs 0.3 m apart standing 0.15 m proud."""
    _otn_box(m, f, u0, u1, -proud, .3, z0, z1, "otn-black")
    k = max(2, int((u1 - u0) / .3))
    for i in range(k):
        u = u0 + (u1 - u0) * (i + .5) / k
        _otn_box(m, f, u - .05, u + .05, -proud - .15, -proud + .05, z0 + .04, z1 - .05, "otn-rib")


def _otn_shopfront(m, f, u0, u1, base, pitch=3.0, fascia="otn-gold", proud=.75):
    """The ground storey: dark shop glass between black mullions, the gold fascia over it."""
    _otn_box(m, f, u0, u1, -.1, .15, base + .03, FLOOR, "window-dark", True)
    k = max(1, round((u1 - u0) / pitch))
    for i in range(k + 1):
        u = u0 + (u1 - u0) * i / k
        _otn_box(m, f, u - .12, u + .12, -.3, .11, base + .04, FLOOR + .05, "otn-black")
    _otn_box(m, f, u0 - .02, u1 + .02, -proud, .13, FLOOR - .02, SCREEN, fascia)


def _otn_screen(m, f, u0, u1, z0, z1, color):
    """A giant screen standing back in its deep glazed bay: a bright flat panel in a dark bezel on the wall, the bay's gold
    returns at its sides and a black soffit over it, BAY deep."""
    _otn_box(m, f, u0 + .3, u1 - .3, -.04, .12, z0, z1 - .55, "otn-bezel")
    _otn_box(m, f, u0 + .55, u1 - .55, -.08, .09, z0 + .25, z1 - .8, color, True)
    for a, b in ((u0, u0 + .3), (u1 - .3, u1)):
        _otn_box(m, f, a, b, -BAY, .05, z0, z1 + .02, "otn-gold-dark")
    _otn_box(m, f, u0 + .3, u1 - .3, -BAY, .06, z1 - .55, z1, "otn-black")


def _otn_sawtooth(m, f, u0, u1, z0, z1, pitch=1.05):
    """Gold blades turned 35 degrees across the facade, in the frame plane over the dark glazing (the screen building's upper
    storeys; the glazing stands BAY - 0.55 proud of the wall)."""
    _otn_box(m, f, u0, u1, .55 - BAY, .14, z0, z1, "window-dark", True)
    k = max(1, int((u1 - u0) / pitch))
    for i in range(k):
        _otn_fin(m, f, u0 + (u1 - u0) * (i + .5) / k, .22 - BAY, z0 + .03, z1 - .03, 1.15, .08, math.radians(35), "otn-gold")


def _otn_tall_fins(m, f, u0, u1, z0, z1, pitch, depth, thick):
    """Tall gold fins square to the facade, standing in front of the glass wall behind them."""
    _otn_box(m, f, u0, u1, -.05, .1, z0, z1, "window-dark", True)
    k = max(1, round((u1 - u0) / pitch))
    for i in range(k + 1):
        u = u0 + .2 + (u1 - u0 - .4) * i / k
        _otn_fin(m, f, u, -depth / 2 + .04, z0 + .03, z1 - .03, depth, thick, math.pi / 2, "otn-gold")


def _otn_pleats(m, f, u0, u1, z0, z1):
    """A gold pleated flank: blades folded alternately across the bay's side."""
    k = max(2, round((u1 - u0) / .5))
    step = (u1 - u0) / k
    _otn_box(m, f, u0, u1, .2 - BAY, .12, z0, z1, "otn-gold-dark")
    for i in range(k):
        _otn_fin(m, f, u0 + step * (i + .5), .02 - BAY, z0 + .02, z1 - .02, step * 1.25, .07,
                 math.radians(40 if i % 2 else -40), "otn-gold")


def _otn_slit_panels(m, f, u0, u1, z0, z1, slits):
    """Gold panelling, its joints at each storey, slit by tall narrow windows."""
    _otn_box(m, f, u0, u1, -.45, .1, z0, z1, "otn-gold")
    for z in (z0 + 3.9, z0 + 7.8):
        if z < z1 - 1:
            _otn_box(m, f, u0 + .03, u1 - .03, -.48, -.4, z - .04, z + .04, "otn-gold-dark")
    for i in range(slits):
        c = u0 + (u1 - u0) * (i + .5) / slits
        _otn_box(m, f, c - .6, c + .6, -.52, -.38, z0 + .35, z1 - .35, "window-dark", True)
        for t in (1 / 3, 2 / 3):
            z = z0 + .35 + (z1 - z0 - .7) * t
            _otn_box(m, f, c - .62, c + .62, -.56, -.44, z - .05, z + .05, "otn-gold")


def _otn_edge(poly, pick):
    """The polygon edge (a, b) whose midpoint scores highest on pick(mid)."""
    edges = list(zip(poly, poly[1:] + poly[:1]))
    return max(edges, key=lambda e: pick(((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2)))


def outernet(p):
    assert p["ways"] == [1083568906], ("outernet wants the survey on osm-1083568906", p["ways"])
    m = KitMesh()
    P = [tuple(v) for v in p["outline"]]
    assert len(P) == 19 and sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0, P
    base = p["ground_min"] - .3

    # The wall line 10-11-2-3 parts the main block (north) from the south range; the main block's south strip is the low link
    a, b = P[2], P[3]
    k = math.dist(a, b)
    wl = lambda q: (-(b[1] - a[1]) * (q[0] - a[0]) + (b[0] - a[0]) * (q[1] - a[1])) / k     # metres north of the wall line
    M = [P[i] for i in (3, 4, 5, 6, 7, 8, 9, 10, 11)]
    S = [P[i] for i in (11, 12, 13, 14, 15, 16, 17, 18, 0, 1, 2)]
    main = clip(M, lambda q: wl(q) - LINK)
    link = clip(M, lambda q: LINK - wl(q))
    upper = clip(clip(main, lambda q: 12.9 - q[0]), lambda q: q[0] + 9.8)           # flush to the front, set back from the plaza
    upper_s = clip(clip(main, lambda q: -9.8 - q[0]), lambda q: 16.5 - q[1])       # set back 5 m over the front's south half
    s_e = clip(S, lambda q: q[0] - 6.5)
    s_w = clip(clip(S, lambda q: 6.5 - q[0]), lambda q: q[0] + 4.6)
    s_ww = clip(S, lambda q: -4.6 - q[0])
    for i, (poly, top, wall) in enumerate([(main, BODY, "otn-wall"), (link, 29.2, "otn-black"), (s_e, 41.8, "otn-wall"),
                                           (s_w, 45.4, "otn-wall"), (s_ww, 39.6, "otn-wall")]):
        _otn_block(m, poly, base - .02 * (i + 1), top, wall, "otn-roof")
    _otn_block(m, upper, BODY, MAIN, "otn-top-glass", "otn-roof")
    _otn_block(m, upper_s, BODY, MAIN - .03, "otn-top-glass", "otn-roof")

    # The set-back glass top: black mullions on its plaza and Charing Cross Road faces
    along_edges(m, upper, 1.5, .05, .25, .12, BODY + .05, MAIN - .05, "otn-black", margin=.4, keep=lambda mid, n: n[0] > .9)
    along_edges(m, upper_s, 1.5, .05, .25, .12, BODY + .05, MAIN - .08, "otn-black", margin=.4, keep=lambda mid, n: n[1] > .9)
    along_edges(m, upper_s, 1.5, .05, .25, .12, BODY + .05, MAIN - .08, "otn-black", margin=.4,
                keep=lambda mid, n: n[1] < .5 and n[0] < -.5)
    # The rooflight sloping from the DSM top (55.7) down to the east, and the plant on the roof
    rl = [(-6.5, 5.0), (7.0, 5.0), (7.0, 16.0), (-6.5, 16.0)]
    slope = lambda x: 55.7 - (x + 6.5) * 1.65 / 13.5
    solid(m, [[(x, y, MAIN - .2) for x, y in rl], [(x, y, slope(x)) for x, y in rl]], "otn-plant")
    solid(m, [[(x, y, MAIN - .15) for x, y in [(-11.6, -1.2), (-9.6, -1.2), (-9.6, 1.2), (-11.6, 1.2)]],
              [(x, y, 54.7) for x, y in [(-11.6, -1.2), (-9.6, -1.2), (-9.6, 1.2), (-11.6, 1.2)]]], "otn-plant")
    solid(m, [[(x, y, MAIN - .15) for x, y in [(-5.8, -.8), (-4.2, -.8), (-4.2, .8), (-5.8, .8)]],
              [(x, y, 54.65) for x, y in [(-5.8, -.8), (-4.2, -.8), (-4.2, .8), (-5.8, .8)]]], "otn-plant")

    # Charing Cross Road front (u 0 at the plaza corner): the screen half, a ribbed pier, the gold slit half
    F = _otn_frame(P[4], P[5])
    L = F[6]
    assert 37 < L < 39, L
    _otn_box(m, F, -BAY - .15, 1.3, -BAY - .15, .6, base + .01, 53.98, "otn-gold")    # the gold corner pier, both screens' side
    for u in (-1.2, -.6, 0, .6):
        _otn_box(m, F, u - .04, u + .04, -BAY - .23, -BAY - .1, base + .05, 53.9, "otn-gold-dark")
    _otn_shopfront(m, F, 1.3, 21.8, base, proud=BAY + .05)
    _otn_screen(m, F, 3.4, 19.6, SCREEN + .02, 42.4, "otn-screen-b")
    _otn_pleats(m, F, 1.3, 3.35, SCREEN + .03, 42.6)
    _otn_pleats(m, F, 19.65, 21.8, SCREEN + .03, 42.6)
    _otn_sawtooth(m, F, 1.3, 21.85, 42.4, 52.3)
    _otn_box(m, F, 1.25, 21.85, -BAY - .12, .2, 52.28, 53.88, "otn-black")             # the top band
    _otn_ribbed(m, F, 21.8, 24.6, base + .02, 53.95, proud=BAY)                        # the dividing pier, 2.8 m
    _otn_shopfront(m, F, 24.6, 36.6, base)
    _otn_slit_panels(m, F, 24.6, 36.6, SCREEN + .01, 42.9, 4)
    _otn_box(m, F, 24.6, 36.6, -.25, .16, 42.88, 48.75, "window-dark", True)             # the gold-framed glazing band
    for i in range(7):
        u = 24.85 + 11.6 * i / 6
        _otn_box(m, F, u - .1, u + .1, -.5, -.2, 42.92, 48.72, "otn-gold")
    _otn_box(m, F, 24.7, 36.5, -.47, -.22, 45.78, 45.9, "otn-gold")
    _otn_box(m, F, 24.65, 36.55, -.55, .3, 48.7, 49.35, "otn-gold")
    _otn_box(m, F, 24.5, 36.7, -.6, .35, 49.33, 49.9, "otn-black")
    _otn_ribbed(m, F, 36.6, 37.85, base + .03, 50.1)

    # The plaza face (u 0 at its east end): from where the main block starts, a ribbed pier, tall fins, a pleat, the screen
    N = _otn_frame(P[3], P[4])
    n0 = LINK * N[6] / wl(P[4]) + .1             # wl runs linearly along the edge, from 0 at vertex 3 (on the wall line)
    assert abs(wl(P[3])) < 1e-9 and 1 < n0 < 8, ("the plaza face's main-block start", n0, wl(P[3]))
    _otn_ribbed(m, N, n0, n0 + 1.2, base + .02, BODY + .25, proud=BAY)
    _otn_shopfront(m, N, n0 + 1.2, 22.5, base, proud=BAY + .05)
    _otn_tall_fins(m, N, n0 + 1.3, n0 + 6.6, SCREEN + .02, 41.6, .85, BAY, .12)
    _otn_pleats(m, N, n0 + 6.6, n0 + 7.6, SCREEN + .03, 41.7)
    _otn_screen(m, N, n0 + 7.6, 22.45, SCREEN + .02, 41.55, "otn-screen-a")
    _otn_sawtooth(m, N, n0 + 1.2, 22.5, 41.55, 47.8)
    _otn_box(m, N, n0 + 1.15, 22.55, -BAY - .12, .2, 47.78, 49.75, "otn-black")

    # The link: a black one-storey range on the courtyard strip
    lf = _otn_frame(*_otn_edge(link, lambda q: q[0]))
    if lf[6] > 1.5:
        _otn_box(m, lf, .2, lf[6] - .2, -.1, .15, base + .03, 28.4, "window-dark", True)

    # The south range on the plaza: a ribbed frame round tall gold fins over glazing; trees on its roof
    E = _otn_frame(P[18], P[0])
    _otn_ribbed(m, E, 0, 1.2, base + .02, 42.15)
    _otn_ribbed(m, E, E[6] - 1.2, E[6], base + .03, 42.15)
    _otn_shopfront(m, E, 1.2, E[6] - 1.2, base, fascia="otn-black")
    _otn_tall_fins(m, E, 1.2, E[6] - 1.2, SCREEN + .08, 40.4, 1.3, 1.0, .35)
    _otn_box(m, E, 1.15, E[6] - 1.15, -.85, .2, 40.38, 42.1, "otn-black")
    for x, y in ((10.0, -12.0), (13.0, -17.0), (9.5, -21.0)):
        solid(m, [[(x + dx, y + dy, 41.75) for dx, dy in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8))],
                  [(x + dx, y + dy, 42.3) for dx, dy in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8))]], "otn-black")
        lathe(m, x, y, [(42.25, .45), (43.0, 1.2), (43.9, .95), (44.4, .2)], "otn-leaf", sides=6)

    # Its St Giles end: gold panelling slit by windows over a shopfront, the black coping
    # (the taller block west of x 6.5 is gold to its top, a glazed slot at its plaza corner; the lower range east of it)
    T = _otn_frame(P[17], P[18])
    us = (6.5 - T[0]) / T[2]                      # where x 6.5 (the 45.4 / 41.8 step) meets the face
    assert 6 < us < T[6] - 6, us
    _otn_shopfront(m, T, .3, T[6] - .3, base)
    _otn_slit_panels(m, T, .3, us - 1.5, SCREEN + .01, 44.3, 2)
    _otn_box(m, T, us - 1.5, us, -.5, .12, SCREEN + .02, 44.25, "window-dark", True)         # the glazed corner slot
    for z in (34.6, 38.5, 42.4):
        _otn_box(m, T, us - 1.52, us + .02, -.56, -.44, z - .05, z + .05, "otn-gold")
    _otn_slit_panels(m, T, us, T[6] - .3, SCREEN + .01, 41.0, 4)
    _otn_box(m, T, .25, us + .05, -.55, .3, 44.28, 45.62, "otn-black")
    _otn_box(m, T, us, T[6] - .25, -.55, .3, 40.98, 42.05, "otn-black")
    X = _otn_frame(*_otn_edge(s_w, lambda q: q[0]))                     # the taller block's face over the lower range's roof
    assert abs(X[0] - 6.5) < 1e-6 and X[6] > 10, X
    _otn_slit_panels(m, X, .1, X[6] - .1, 41.7, 45.3, 5)
    _otn_box(m, X, 0, X[6], -.55, .3, 45.28, 45.6, "otn-black")

    # The plain sides (Denmark Place, the passage between the ranges): dark cladding with a window strip on each floor
    def strips(f, u0, u1, floors, z0=SCREEN + .6):
        for s in range(floors):
            _otn_box(m, f, u0, u1, -.08, .1, z0 + s * 3.7, z0 + s * 3.7 + 2.0, "window-dark", True)

    D = _otn_frame(P[7], P[8])
    strips(D, 1.0, D[6] - 2.0, 5)
    Q = _otn_frame(*_otn_edge(main, lambda q: -wl(q)))                  # the main block's side over the link
    strips(Q, 1.0, Q[6] - 1.0, 5)
    strips(_otn_frame(P[0], P[1]), 1.5, math.dist(P[0], P[1]) - 1.0, 3)
    strips(_otn_frame(P[16], P[17]), 1.0, math.dist(P[16], P[17]) - 1.0, 3)
    return m


MODELS = {"outernet": outernet}
