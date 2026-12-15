"""107 Charing Cross Road, the big bookshop (OSM way 96237045, addr 107 Charing Cross Road; not listed). Built 1938-39 by the London
County Council as St Martin's School of Art, a bookshop since 2014. Charing Cross Road front (look-only CC photographs,
content/landmarks/SOURCES.md): a Portland stone ground storey of big shop windows between stone piers under a plain stone fascia;
three tall art-school storeys of orange-red brick with wide white steel windows of many small panes in a regular rhythm; a dentilled brick cornice;
over it the art school's north-light studios, a two-storey band of steel glazing leaning back between grey piers to a flat top. The
north bay is faced in Portland stone up to the first floor's head, the school's doorway in it and a carved shield over its first-floor
window, rising into the brick spandrel; a narrow stone bay closes the south end. Behind, flat roofs with plant, an atrium well and lower stages to the Greek Street
backs; the side walls are party walls (the 60 m block next door hides the north one).

Footprint: OSM way 96237045 is the building (building=retail, addr:housenumber 107); the survey entry is re-surveyed on it. The
brief's way 40463232 is the Denmark Street block across the road (a building=yes outline round the south side of Denmark Street and
Flitcroft Street, with No 5, 6 (II*), 7 (II*), 9-10 Denmark Street, 6 and 12 Flitcroft Street inside it); the builder refuses it.

Survey frame (re-surveyed on osm-96237045, route palace-tottenham-court-road): x across (south-south-east), y along bearing 74.4 deg,
+y at Charing Cross Road (graph centreline at y 28.9, the front at y 17.8-18.0). EA LiDAR: pavement 23.7-24.4 m OD; the front's
parapet 44-45 (DSM 45-48.6 over the leaning glazing at y 14); the studio roof 51.6-52.2 (y 3-13); plant to 53.7 (x 0-18, y 2-6;
the DSM top 53.82, reached without a cited top); the atrium well 36-42 (x -2..18, y -3..2); the rear stages 48.5-50 (y -4..-11),
45 (y -12..-15), 33.6-38 (y -16..-21).
Lettering: only the generic trade word BOOKS on the fascia over the entrance (owner direction 2026-12-14); the shop's name, its
sign and its colours are not modelled, nor the school's carved name.
"""
import math

from city_landmarks import box, ccw, clip, newell, solid
from _lettering import inscription
from urban import KitMesh

INSCRIPTIONS = {"charing-cross-road-books": [("BOOKS", "generic trade word, owner direction 2026-12-14")]}
GLASS = {"charing-cross-road-books"}
FINISH = {"ccrb-brick": "ab543a", "ccrb-brick-dark": "8f4532", "ccrb-portland": "d3c8b1", "ccrb-frame": "e4e1d9",
          "ccrb-pier": "8d8a8e", "ccrb-roof": "7f797a", "ccrb-black": "262427", "ccrb-letter": "2e2b29", "ccrb-plant": "9d978f"}

FLOOR = 29.8                   # top of the stone ground storey (shop and mezzanine), the first floor
CORNICE = 44.3                 # the dentilled brick cornice's top
PITCH = (CORNICE - 1.0 - FLOOR) / 3   # the three tall brick storeys, floor to the dentils (4.5 m)
GLAZE = (1.1, 4.2, 51.8)       # the studio glazing: its foot (w), its head (w) and the studio roof
BAYS = (3.0, 31.0, 8)          # the brick front's window columns: u from, u to, count (south end bay before, stone north bay after)


def _ccrb_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # inward normal: left of a counter-clockwise edge


def _ccrb_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _ccrb_solid(m, rings, wall, roof):
    # city_landmarks.solid gives a solid one colour; this one is city_landmarks.solid with a wall and a roof colour
    """A closed solid through rings (KitMesh.profile), turned outward, each face coloured roof if it faces up, else wall."""
    mid = lambda r: [sum(p[i] for p in r) / len(r) for i in range(3)]
    a, b, n = mid(rings[0]), mid(rings[-1]), newell(rings[-1])
    if sum(n[i] * (b[i] - a[i]) for i in range(3)) < 0:
        rings = [r[::-1] for r in rings]
    count = len(rings[0])
    faces = [tuple(reversed(range(count)))]
    for s in range(0, count * (len(rings) - 1), count):
        faces += [(s + i, s + (i + 1) % count, s + count + (i + 1) % count, s + count + i) for i in range(count)]
    faces.append(tuple(range(count * (len(rings) - 1), count * len(rings))))
    pts = [p for r in rings for p in r]
    up = lambda f: (lambda n: n[2] > .7 * math.sqrt(sum(c * c for c in n)))(newell([pts[i] for i in f]))
    m.add(pts, faces, [roof if up(f) else wall for f in faces])


def _ccrb_block(m, poly, z0, z1, wall="ccrb-brick", roof="ccrb-roof"):
    _ccrb_solid(m, [[(x, y, z0) for x, y in poly], [(x, y, z1) for x, y in poly]], wall, roof)


def _ccrb_lbox(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    pts = [_ccrb_pt(f, u0, w0), _ccrb_pt(f, u1, w0), _ccrb_pt(f, u1, w1), _ccrb_pt(f, u0, w1)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _ccrb_span(poly, f, w):
    """The outline's ends (u) along the line w in from the front."""
    us = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        wa, wb = ((q[0] - f[0]) * f[4] + (q[1] - f[1]) * f[5] for q in (a, b))
        if wa != wb and (wa - w) * (wb - w) <= 0:
            t = (w - wa) / (wb - wa)
            us.append((a[0] + t * (b[0] - a[0]) - f[0]) * f[2] + (a[1] + t * (b[1] - a[1]) - f[1]) * f[3])
    return min(us), max(us)


def _ccrb_window(m, f, c, width, z0, z1, mullions=2, transoms=1, proud=0.0):
    """A white steel window of small panes: the dark glass, the frame and its glazing bars standing proud of it (each kind of bar
    a few millimetres off the next, so no two faces share a plane)."""
    h, p = width / 2, proud
    _ccrb_lbox(m, f, c - h, c + h, p - .04, p + .25, z0, z1, "window-dark", True)
    for u in (c - h, c + h):
        _ccrb_lbox(m, f, u - .05, u + .05, p - .095, p - .01, z0 - .06, z1 + .06, "ccrb-frame")
    for z in (z0, z1):
        _ccrb_lbox(m, f, c - h + .03, c + h - .03, p - .09, p - .015, z - .045, z + .045, "ccrb-frame")
    for k in range(1, mullions + 1):
        u = c - h + width * k / (mullions + 1)
        _ccrb_lbox(m, f, u - .025, u + .025, p - .08, p - .02, z0 + .02, z1 - .02, "ccrb-frame")
    for k in range(1, transoms + 1):
        z = z0 + (z1 - z0) * k / (transoms + 1)
        _ccrb_lbox(m, f, c - h + .02, c + h - .02, p - .075, p - .025, z - .025, z + .025, "ccrb-frame")


def _ccrb_lean(m, f, u0, u1, t0, t1, off, color, sheen=False, depth=.1):
    """A slab on the leaning studio glazing, from t0 to t1 of the way up it, its face off metres proud of the plane, depth deep."""
    (w0, z0), (w1, z1) = (GLAZE[0], CORNICE), (GLAZE[1], GLAZE[2])
    run, rise = w1 - w0, z1 - z0
    k = math.hypot(run, rise)
    nw, nz = -rise / k, run / k                     # outward normal of the plane in (w, z): towards the street and up
    at = lambda t, o: (w0 + run * t + nw * o, z0 + rise * t + nz * o)
    sec = [at(t0, off), at(t0, off - depth), at(t1, off - depth), at(t1, off)]
    solid(m, [[(*_ccrb_pt(f, u, w), z) for w, z in sec] for u in (u0, u1)], color, sheen)


def charing_cross_road_books(p):
    assert p["ways"] == [96237045], ("charing-cross-road-books wants the survey on osm-96237045 (107 Charing Cross Road), "
                                     "not the Denmark Street block", p["ways"])
    m = KitMesh()
    P = ccw([tuple(v) for v in p["outline"]])
    front = max(range(len(P)), key=lambda i: P[i][1] + P[(i + 1) % len(P)][1])     # the edge along Charing Cross Road (+y)
    F = _ccrb_frame(P[front], P[(front + 1) % len(P)])
    L = F[6]
    assert 42 < L < 45 and min(q[1] for q in P[front:front + 2]) > 17, (L, P)
    base = p["ground_min"] - .3
    w = lambda q: (q[0] - F[0]) * F[4] + (q[1] - F[1]) * F[5]
    band = lambda poly, a, b: clip(clip(poly, lambda q: w(q) - a), lambda q: b - w(q))

    # Volumes from below the lowest ground, parting the outline (staggered feet: no two share a bottom edge)
    gw, gh, roof = GLAZE
    sec = [(0, base), (4.6, base), (4.6, roof), (gh, roof), (gw, CORNICE), (0, CORNICE)]
    _ccrb_solid(m, [[(*_ccrb_pt(F, _ccrb_span(P, F, ww)[end], ww), z) for ww, z in sec] for end in (0, 1)], "ccrb-brick", "ccrb-roof")
    well = band(P, 15.5, 21.0)
    stages = [(band(P, 4.6, 15.5), roof - .04), (clip(well, lambda q: q[0] + 3), 41.5), (clip(well, lambda q: -3 - q[0]), 53.2),
              (band(P, 21.0, 30.0), 49.0), (band(P, 30.0, 34.0), 45.0), (band(P, 34.0, 60.0), 36.0)]
    for i, (poly, top) in enumerate(stages):
        _ccrb_block(m, poly, base - .02 * (i + 1), top)
    box(m, 1.0, 16.5, 3.2, 6.8, roof - .3, 53.7, "ccrb-plant")      # the plant on the studio roof (the DSM top)
    box(m, 4.0, 9.0, -8.0, -5.0, 48.7, 50.6, "ccrb-plant")

    # Ground storey: Portland piers and fascia, shop glass over a black stall riser, the entrance under BOOKS
    u0, u1, n = BAYS
    pitch = (u1 - u0) / n
    _ccrb_lbox(m, F, .07, L - .02, -.18, .3, FLOOR - 1.6, FLOOR, "ccrb-portland")
    _ccrb_lbox(m, F, .09, u0 + .25, -.2, .32, base + .01, FLOOR + PITCH - .2, "ccrb-portland")      # the narrow south bay
    for k in range(n + 1):
        u = u0 + k * pitch
        _ccrb_lbox(m, F, u - .3, u + .3, -.16, .26, base + .02, FLOOR - 1.5, "ccrb-portland")
    _ccrb_lbox(m, F, u0 + .2, u1 - .2, -.1, .28, base + .03, 24.75, "ccrb-black")
    _ccrb_lbox(m, F, u0 + .2, u1 - .2, -.06, .32, 24.7, FLOOR - 1.55, "window-dark", True)
    _ccrb_lbox(m, F, u0 + .22, u1 - .22, -.09, .1, FLOOR - 1.85, FLOOR - 1.58, "ccrb-black")
    door = u0 + pitch * (n // 2 + .5)                                     # the entrance bay: a black panel over its glass doors
    _ccrb_lbox(m, F, door - pitch / 2 + .3, door + pitch / 2 - .3, -.12, .27, 26.9, FLOOR - 1.8, "ccrb-black")
    t = KitMesh()
    inscription(t, "BOOKS", 3.6, 0, FLOOR - .8, "ccrb-letter", font="sans", cap=.7)
    start = len(m.verts)                     # inscription faces -y: turned so +x reads along u and -y faces out of the fascia
    m.verts += [(*_ccrb_pt(F, door + x, -.18 + y), z) for x, y, z in t.verts]
    m.faces += [tuple(start + i for i in face) for face in t.faces]
    m.finishes += t.finishes

    # Three tall brick storeys of wide steel windows; the dentilled cornice
    for j in range(n):
        c = u0 + pitch * (j + .5)
        for s in range(3):
            z = FLOOR + s * PITCH
            _ccrb_window(m, F, c, pitch - .85, z + .6, z + 3.9, transoms=3)
    _ccrb_window(m, F, 1.65, 1.2, 25.2, 27.6, mullions=1, proud=-.2)        # the south bay's narrow windows
    for s in range(3):
        z = FLOOR + s * PITCH
        _ccrb_window(m, F, 1.65, 1.2, z + .8, z + 3.6, mullions=1, transoms=2, proud=-.2 if s < 1 else 0)
    _ccrb_lbox(m, F, .04, L - .01, -.35, .3, CORNICE - .75, CORNICE - .45, "ccrb-brick-dark")
    for k in range(int((L - .4) / .6)):                                       # dentils, 0.6 m apart
        u = .3 + k * .6
        _ccrb_lbox(m, F, u, u + .3, -.28, .2, CORNICE - 1.0, CORNICE - .74, "ccrb-brick-dark")
    _ccrb_lbox(m, F, .05, L, -.22, .4, CORNICE - .2, CORNICE + .12, "ccrb-portland")

    # The stone north bay: the school's doorway and ground windows, first-floor windows, the shield; brick storeys above
    b0, b1 = u1, L
    top = FLOOR + PITCH - .3
    _ccrb_lbox(m, F, b0 + .02, b1 - .03, -.22, .32, base + .05, top, "ccrb-portland")
    _ccrb_lbox(m, F, b0 - .1, b1 - .02, -.36, .2, top - .35, top + .1, "ccrb-portland")
    bc = [b0 + (b1 - b0) * (k + .5) / 3 for k in range(3)]
    _ccrb_lbox(m, F, bc[1] - .85, bc[1] + .85, -.3, .3, base + .06, 27.6, "ccrb-black")
    for c in (bc[0], bc[2]):
        _ccrb_window(m, F, c, 3.0, 25.2, 27.9, mullions=3, proud=-.22)
    for c in bc:
        _ccrb_window(m, F, c, 3.0, FLOOR + .4, FLOOR + 2.6, mullions=3, proud=-.22)
    _ccrb_lbox(m, F, bc[1] - .7, bc[1] + .7, -.42, .2, FLOOR + 3.0, FLOOR + 5.3, "ccrb-portland")      # the carved shield, over the
    _ccrb_lbox(m, F, bc[1] - .45, bc[1] + .45, -.5, .1, FLOOR + 2.8, FLOOR + 3.15, "ccrb-portland")    # stone's top into the brick
    for s in (1, 2):
        z = FLOOR + s * PITCH
        for c in bc:
            _ccrb_window(m, F, c, 3.1, z + 1.0, z + 3.9, mullions=3, transoms=2)

    # The north-light studios: glazing leaning back from the cornice to the studio roof between grey piers, a grey coping
    g1 = _ccrb_span(P, F, gh)[1]
    piers = 13
    us = [.35 + (g1 - .7) * k / (piers - 1) for k in range(piers)]
    for k, u in enumerate(us):
        _ccrb_lean(m, F, u - .22, u + .22, -.02, 1.0, .16, "ccrb-pier", depth=.3)
        if k < piers - 1:
            a, b = u + .22, us[k + 1] - .22
            _ccrb_lean(m, F, a, b, .01, .99, .05, "window-dark", True)
            for t in (.25, .5, .75):
                _ccrb_lean(m, F, a + .01, b - .01, t - .012, t + .012, .1, "ccrb-frame")
            for t in (1 / 3, 2 / 3):
                _ccrb_lean(m, F, a + (b - a) * t - .03, a + (b - a) * t + .03, .02, .98, .09, "ccrb-frame")
    _ccrb_lbox(m, F, .06, g1 - .05, gh - .35, 4.75, roof - .25, roof + .25, "ccrb-pier")
    return m


MODELS = {"charing-cross-road-books": charing_cross_road_books}
