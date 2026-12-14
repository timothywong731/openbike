"""Phoenix Theatre, 110 Charing Cross Road at Flitcroft Street, its side on Phoenix Street (Historic England 1242926, grade II; OSM
way 107056902). 1929-30 by Sir Giles Gilbert Scott, Bertie Crewe and Cecil Masey (interior by Komisarjevsky). The list entry:
stucco with brick and stone; the Charing Cross Road front a curved corner with Corinthian columns through the first and second
floors and an attic of seven recessed lights; on Phoenix Street three pairs of enriched doors between metal grilles, a continuous
metal balcony at the first floor, and a stone centre of three round-headed windows on twisted columns, flanked by paired fluted
pilasters, under a decorated entablature and four brick dormers.

Which front faces what (look-only CC photographs, content/landmarks/SOURCES.md): the white stucco front stands on Charing Cross Road
at the Flitcroft Street corner (the Flitcroft Street name plate is on the wall just north of it), with the 1930s brick flats of
Phoenix House to its south; the theatre runs back east to Phoenix Street, where the red-brick front with the stone centrepiece and
the black iron canopy with gilt phoenixes stands on the street's north side. Neither front's lettering is modelled (no theatre
name): the Charing Cross Road canopy is a plain dark red fascia, the vertical sign is left out.

Survey frame (bearing 254.4 deg): +y at Charing Cross Road (graph centreline y 26.8, the front at y 18.3, so the canopy's edge at
y 19.8 is 5 m clear of the lane volume), +x north up Charing Cross Road; Flitcroft Street runs along the outline's north-east side,
Phoenix Street along its west-south-west side (the edge from (-19.2, 5.8) to (-15.6, -7.7)). EA LiDAR: pavement 23.8-24.3 m OD;
the Phoenix Street front's cornice 35-37 rising over a mansard to a flat 41.2 four metres back; the auditorium roof 36.8; the
entrance block behind the Charing Cross Road front 38.3; the stage end on the south-east side 41.6 (the DSM top 41.73).
The OSM tip on Charing Cross Road is only 5 m wide; the curved corner is built as a rounded corner tangent to the front line
(y 18.3) and to Flitcroft Street, which the DSM's front (x 0.5-7.5) supports.
"""
import math

from city_landmarks import ccw, clip, lathe, newell, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"phoenix-theatre"}
FINISH = {"phx-stucco": "e2dccd", "phx-stucco-shade": "c9c0ae", "phx-brick": "93483a", "phx-brick-dark": "7a3a2d",
          "phx-brick-back": "6e4234", "phx-render": "c7c1b5", "phx-roof": "7b7375", "phx-iron": "222024", "phx-door": "5a2620",
          "phx-tile": "2c3632", "phx-fascia": "b8352b", "phx-lamp": "e6dbbd"}

PHX_CANOPY = (27.5, 28.25)       # both canopies: soffit and top
PHX_CORNICE = 36.25              # the Phoenix Street centrepiece's cornice top
PHX_PARAPET = 36.45              # the Phoenix Street front wall's top, the mansard's foot behind it
PHX_FLAT = 41.2                  # the front block's flat roof over the mansard
PHX_AUDITORIUM = 36.8
PHX_STAGE = 41.6
PHX_ENTRANCE = 38.3              # the block behind the Charing Cross Road front
PHX_BOW = (2.43, 13.8, 4.5)      # the curved corner's centre and radius: tangent to y 18.3 and to the Flitcroft Street wall
PHX_FLITCROFT = (0.851, 0.524)   # outward normal of the Flitcroft Street wall (n . p = 13.80 on it)
PHX_BOW_END = math.degrees(math.atan2(PHX_FLITCROFT[1], PHX_FLITCROFT[0]))
PHX_SEGMENTS = 6


def _phx_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)     # w: inward, left of a counter-clockwise edge


def _phx_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _phx_solid(m, rings, wall, roof="phx-roof", slope="slate"):
    """A closed solid through rings, turned outward; faces looking up are roof (flat) or slope (pitched), the rest wall."""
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

    def tone(face):
        nx, ny, nz = newell([pts[i] for i in face])
        k = nz / math.sqrt(nx * nx + ny * ny + nz * nz)
        return roof if k > .9 else slope if k > .3 else wall
    m.add(pts, faces, [tone(f) for f in faces])


def _phx_block(m, poly, z0, z1, wall, roof="phx-roof"):
    _phx_solid(m, [[(x, y, z0) for x, y in poly], [(x, y, z1) for x, y in poly]], wall, roof)


def _phx_lbox(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    pts = [_phx_pt(f, u0, w0), _phx_pt(f, u1, w0), _phx_pt(f, u1, w1), _phx_pt(f, u0, w1)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _phx_face(m, f, uz, w0, w1, color, sheen=False):
    """A shape drawn on the wall in (u, z), run from w0 to w1."""
    solid(m, [[(*_phx_pt(f, u, w), z) for u, z in uz] for w in (w0, w1)], color, sheen)


def _phx_span(poly, f, w):
    """The outline's ends (u) along the line w in from the frame's edge."""
    us = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        wa, wb = ((q[0] - f[0]) * f[4] + (q[1] - f[1]) * f[5] for q in (a, b))
        if wa != wb and (wa - w) * (wb - w) <= 0:
            t = (w - wa) / (wb - wa)
            us.append((a[0] + t * (b[0] - a[0]) - f[0]) * f[2] + (a[1] + t * (b[1] - a[1]) - f[1]) * f[3])
    return min(us), max(us)


def _phx_radial(theta):
    """A frame about the bow's centre turned to theta degrees: u along the tangent, w outward."""
    t = math.radians(theta)
    return (PHX_BOW[0], PHX_BOW[1], -math.sin(t), math.cos(t), math.cos(t), math.sin(t))


def _phx_theta(k):
    return 90 - (90 - PHX_BOW_END) * k / PHX_SEGMENTS


def _phx_bow(r, back, dx, recess=None):
    """The curved corner's plan at radius r: the party wall from y back, the front line, the arc (at recess, between flush end
    piers, if given), then the Flitcroft Street wall's line (r - radius out from it) back to y back."""
    cx, cy, _ = PHX_BOW
    nx, ny = PHX_FLITCROFT
    party = lambda y: .633 + (y - 10.539) / (16.252 - 10.539) * .404       # the party wall with Phoenix House (OSM)
    arc = recess or r
    pts = [(party(back) + dx, back), (1.037 + dx, 16.252), (1.06 + dx, cy + r)]
    if recess:
        pts.append((cx, cy + r))
    for k in range(PHX_SEGMENTS + 1):
        t = math.radians(_phx_theta(k))
        pts.append((cx + arc * math.cos(t), cy + arc * math.sin(t)))
    end = (cx + r * nx, cy + r * ny)
    if recess:
        pts.append(end)
    run = (end[1] - back) / nx                                             # along the wall, (ny, -nx), down to y back
    pts.append((end[0] + ny * run, back))
    return ccw(pts)


def _phx_tier(m, r, z0, z1, color, back, dx, recess=None):
    _phx_block(m, _phx_bow(r, back, dx, recess), z0, z1, color, color)


def _phx_column(m, x, y, z0, z1, twisted=False):
    """A column with its base and capital: Corinthian (plain shaft, flared capital) or twisted (banded shaft)."""
    lathe(m, x, y, [(z0, .3), (z0 + .22, .3)], "phx-stucco", sides=8)
    if twisted:
        n = 10
        lathe(m, x, y, [(z0 + .18 + (z1 - z0 - .5) * i / n, (.2, .14)[i % 2]) for i in range(n + 1)], "phx-stucco-shade", sides=8)
        lathe(m, x, y, [(z1 - .36, .17), (z1, .28)], "phx-stucco", sides=8)
    else:
        lathe(m, x, y, [(z0 + .18, .25), (z1 - .62, .22)], "phx-stucco", sides=12)
        lathe(m, x, y, [(z1 - .66, .23), (z1 - .3, .31), (z1, .38)], "phx-stucco-shade", sides=8)


def _phx_window(m, f, c, width, z0, z1, w=-.06, bars=True):
    """A sash window: dark glass proud of the wall (w its face), a white cross of glazing bars."""
    h = width / 2
    _phx_lbox(m, f, c - h, c + h, w, w + .16, z0, z1, "window-dark", True)
    if bars:
        _phx_lbox(m, f, c - .03, c + .03, w - .03, w + .02, z0 + .02, z1 - .02, "phx-stucco")
        _phx_lbox(m, f, c - h + .02, c + h - .02, w - .025, w + .025, (z0 + z1) / 2 - .03, (z0 + z1) / 2 + .03, "phx-stucco")


def _phx_phoenix_street(m, f, length, base):
    """The Phoenix Street front (u from the Charing Cross Road end, w inward, the wall face at w 0)."""
    c0, c1 = 3.2, 11.4                                   # the stone centrepiece
    lo, hi = PHX_CANOPY
    # Ground storey: tiled dado in the west bay, the three pairs of doors between grilles, a grille in the east bay
    _phx_lbox(m, f, .1, c0 - .1, -.06, .1, base + .01, lo - .1, "phx-tile")
    _phx_lbox(m, f, c0 + 1.2, c1 - 1.2, -.08, .1, base + .02, 26.9, "phx-door")
    _phx_lbox(m, f, c0 + 1.25, c1 - 1.25, -.05, .1, 26.85, lo - .05, "window-dark", True)
    for u in (c0 + .2, c1 - 1.1):
        _phx_lbox(m, f, u, u + .9, -.07, .1, base + .03, lo - .15, "phx-iron")
    _phx_lbox(m, f, c1 + .4, length - .5, -.07, .1, base + .04, 26.6, "phx-iron")
    # The iron canopy right along the front, its gilt phoenixes on the edge
    _phx_lbox(m, f, .15, length - .15, -2.2, .12, lo + .12, hi, "phx-iron")
    _phx_lbox(m, f, .2, length - .2, -2.15, .08, lo + .07, lo + .15, "phx-lamp")
    for k in range(13):                                  # the fascia's lattice panels, framed in grey
        u = .3 + (length - .6) * k / 12
        _phx_lbox(m, f, u - .04, u + .04, -2.23, -2.0, lo + .14, hi - .02, "phx-render")
    _phx_lbox(m, f, .2, length - .2, -2.225, -2.05, lo + .38, lo + .44, "phx-render")
    for k in range(8):
        u = .9 + (length - 1.8) * k / 7
        _phx_lbox(m, f, u - .12, u + .12, -2.1, -1.88, hi - .03, hi + .3, "gilt", True)
        _phx_face(m, f, [(u - .32, hi + .5), (u - .05, hi + .2), (u + .05, hi + .2), (u + .32, hi + .5), (u, hi + .36)],
                  -2.03, -1.95, "gilt", True)
    # Brick bays: a window under a rubbed-brick pediment, a window over it, a white coping
    for c, width in ((1.6, 1.5), (12.65, 1.3)):
        _phx_lbox(m, f, c - width / 2 - .1, c + width / 2 + .1, -.16, .05, 29.1, 29.28, "phx-stucco")
        _phx_window(m, f, c, width, 29.26, 31.8)
        _phx_lbox(m, f, c - width / 2 - .25, c + width / 2 + .25, -.3, .04, 31.95, 32.15, "phx-brick-dark")
        _phx_face(m, f, [(c - width / 2 - .3, 32.12), (c + width / 2 + .3, 32.12), (c, 32.75)], -.28, .03, "phx-brick-dark")
        _phx_window(m, f, c, width - .2, 33.1, 35.2)
    for u0, u1 in ((.02, c0 + .05), (c1 - .05, length - .02)):
        _phx_lbox(m, f, u0, u1, -.12, .3, 36.3, 36.52, "phx-stucco")
    # The stone centrepiece: its field, the balcony's balustrade, the paired fluted pilasters
    _phx_lbox(m, f, c0, c1, -.12, .15, hi - .2, 36.0, "phx-stucco")
    _phx_lbox(m, f, c0 + 1.7, c1 - 1.7, -.5, -.07, hi - .05, hi + .12, "phx-stucco")
    for k in range(19):
        u = c0 + 1.85 + (c1 - c0 - 3.7) * k / 18
        _phx_lbox(m, f, u - .04, u + .04, -.4, -.3, hi + .1, hi + .65, "phx-stucco")
    _phx_lbox(m, f, c0 + 1.7, c1 - 1.7, -.52, -.18, hi + .63, hi + .76, "phx-stucco")
    for s in (c0 + .1, c1 - 1.62):
        _phx_lbox(m, f, s - .04, s + 1.56, -.44, -.08, hi + .6, hi + .9, "phx-stucco")              # the pair's base
        _phx_lbox(m, f, s - .05, s + 1.57, -.46, -.07, 34.6, 34.95, "phx-stucco")                   # and capital
        for p in (s, s + .78):
            _phx_lbox(m, f, p, p + .74, -.36, -.09, hi + .85, 34.65, "phx-stucco")                  # shaft
            for g in range(4):
                q = p + .13 + g * .16
                _phx_lbox(m, f, q, q + .06, -.38, -.3, hi + 1.0, 34.5, "phx-stucco-shade")          # flutes
    # Three arched windows between four twisted columns, each with a dark iron spandrel panel and an archivolt
    cols = [c0 + 1.95 + k * 1.43 for k in range(4)]
    spring = 33.55
    for a, b in zip(cols, cols[1:]):
        c, r = (a + b) / 2, .52
        arch = [(c + r * math.cos(math.pi * i / 6), spring + r * math.sin(math.pi * i / 6)) for i in range(7)]
        _phx_face(m, f, [(c - r, hi + .8)] + [(c + r, hi + .8)] + arch, -.17, .02, "window-dark", True)
        _phx_lbox(m, f, c - r + .03, c + r - .03, -.22, -.12, 31.15, 31.75, "phx-iron")
        _phx_lbox(m, f, c - .025, c + .025, -.2, -.1, hi + .85, spring, "phx-iron")
        ring = [(c + (r + .2) * math.cos(math.pi * i / 6), spring + (r + .2) * math.sin(math.pi * i / 6)) for i in range(7)]
        ring += [(c + r * math.cos(math.pi * i / 6), spring + r * math.sin(math.pi * i / 6)) for i in range(6, -1, -1)]
        _phx_face(m, f, ring, -.25, -.08, "phx-stucco")
    for u in cols:
        x, y = _phx_pt(f, u, -.32)
        _phx_column(m, x, y, hi + .7, spring, twisted=True)
    # The decorated entablature and dentilled cornice, a blocking course over it
    _phx_lbox(m, f, c0 - .02, c1 + .02, -.32, -.05, 34.9, 35.2, "phx-stucco")
    _phx_lbox(m, f, c0 + .05, c1 - .05, -.26, -.06, 35.18, 35.72, "phx-stucco-shade")
    for k in range(27):
        u = c0 + .1 + (c1 - c0 - .4) * k / 26
        _phx_lbox(m, f, u, u + .2, -.55, -.2, 35.6, 35.76, "phx-stucco")
    _phx_lbox(m, f, c0 - .15, c1 + .15, -.8, -.04, 35.74, 36.02, "phx-stucco")
    _phx_lbox(m, f, c0 - .1, c1 + .1, -.6, -.03, 36.0, PHX_CORNICE, "phx-stucco")
    _phx_lbox(m, f, c0 + .02, c1 - .02, -.1, .35, PHX_CORNICE - .05, 36.6, "phx-stucco")
    # Four brick dormers on the mansard, white-capped
    for c in (1.6, 5.1, 9.5, 12.65):
        _phx_lbox(m, f, c - .8, c + .8, 1.3, 3.6, 36.3, 38.7, "phx-brick")
        _phx_lbox(m, f, c - .95, c + .95, 1.15, 3.65, 38.66, 38.92, "phx-stucco")
        _phx_lbox(m, f, c - .45, c + .45, 1.21, 1.42, 36.95, 38.35, "window-dark", True)


def _phx_charing_cross_road(m, base):
    """The white stucco curved corner: ground storey, canopy, the column loggia, its entablature, the attic of seven lights."""
    cx, cy, R = PHX_BOW
    lo, hi = PHX_CANOPY
    # Each tier's party-wall side stands dx in from Phoenix House's wall (osm-107056903), never over it, and a few mm off the
    # tiers it overlaps in height, so no two side faces share a plane.
    _phx_tier(m, R - .02, base - .01, 28.3, "phx-stucco", 12.9, .02)
    _phx_tier(m, R + .03, base - .03, 24.45, "phx-iron", 12.94, .03)                     # black plinth
    _phx_tier(m, R + 1.4, lo, hi, "phx-fascia", 12.6, .05)                              # canopy: a red fascia, no lettering
    _phx_tier(m, R + 1.45, lo - .1, lo + .04, "phx-lamp", 12.63, .06)
    _phx_tier(m, R + 1.43, hi - .04, hi + .06, "phx-iron", 12.66, .07)
    _phx_tier(m, R + .1, 28.2, 28.75, "phx-stucco", 12.45, .015)                         # the loggia's floor
    _phx_tier(m, R - .05, 28.7, 34.05, "phx-stucco", 12.48, .045, recess=R - .9)         # flush end piers, the recessed curve
    _phx_tier(m, R + .15, 34.0, 34.85, "phx-stucco", 12.51, .025)                        # entablature
    _phx_tier(m, R - .12, 34.8, 37.3, "phx-stucco", 12.54, .01)                          # attic
    _phx_tier(m, R + .4, 37.25, 37.8, "phx-stucco", 12.57, .055)                         # attic cornice
    _phx_tier(m, R - .3, 37.75, 38.05, "phx-stucco-shade", 12.6, .04)
    # Doors: two pairs of dark red doors on the curve's ground storey
    seg = (90 - PHX_BOW_END) / PHX_SEGMENTS
    apo = (R - .02) * math.cos(math.radians(seg / 2))
    for k in (1, 2, 4, 5):
        f = _phx_radial(_phx_theta(k + .5))
        _phx_lbox(m, f, -.3, .3, apo - .1, apo + .06, 24.4, 26.8, "phx-door")
    # Four Corinthian columns in the recessed curve, dark glazing on all six facets behind them
    for k in (.75, 2.25, 3.75, 5.25):
        t = math.radians(_phx_theta(k))
        _phx_column(m, cx + (R - .35) * math.cos(t), cy + (R - .35) * math.sin(t), 28.72, 34.02)
    apo = (R - .9) * math.cos(math.radians(seg / 2))
    for k in range(PHX_SEGMENTS):                        # the dark glazing filling the recess behind them
        f = _phx_radial(_phx_theta(k + .5))
        _phx_lbox(m, f, -.3, .3, apo - .1, apo + .05, 28.9, 33.6, "window-dark", True)
    # The attic: seven lights (one on each facet, one on the flush bay) between pilaster strips
    apo = (R - .12) * math.cos(math.radians(seg / 2))
    for k in range(PHX_SEGMENTS):
        f = _phx_radial(_phx_theta(k + .5))
        _phx_lbox(m, f, -.24, .24, apo - .08, apo + .04, 35.3, 36.8, "window-dark", True)
    _phx_lbox(m, _phx_radial(90), .52, 1.0, R - .2, R - .08, 35.3, 36.8, "window-dark", True)
    for k in range(PHX_SEGMENTS + 1):
        _phx_lbox(m, _phx_radial(_phx_theta(k)), -.1, .1, R - .2, R - .03, 34.82, 37.28, "phx-stucco-shade")
    # Banner panels on the flush end piers
    _phx_lbox(m, _phx_radial(90), .25, 1.2, R - .1, R + .02, 29.2, 33.6, "phx-stucco-shade")
    f = (cx + R * PHX_FLITCROFT[0], cy + R * PHX_FLITCROFT[1], PHX_FLITCROFT[1], -PHX_FLITCROFT[0], *PHX_FLITCROFT)
    _phx_lbox(m, f, .3, 1.3, -.1, .02, 29.2, 33.6, "phx-stucco-shade")


def phoenix_theatre(p):
    assert p["ways"] == [107056902], p["ways"]
    m = KitMesh()
    P = ccw([tuple(v) for v in p["outline"]])
    base = p["ground_min"] - .3
    ph = next(i for i in range(len(P)) if abs(P[i][0] + 19.213) < .01)           # the Phoenix Street wall starts here
    FP = _phx_frame(P[ph], P[(ph + 1) % len(P)])
    st = next(i for i in range(len(P)) if abs(P[i][0] + 3.352) < .01)            # the stage end's rear wall
    FS = _phx_frame(P[st], P[(st + 1) % len(P)])
    assert 13 < FP[6] < 15 and 18 < FS[6] < 20, (FP[6], FS[6])
    wp = lambda q: (q[0] - FP[0]) * FP[4] + (q[1] - FP[1]) * FP[5]
    ws = lambda q: (q[0] - FS[0]) * FS[4] + (q[1] - FS[1]) * FS[5]
    split = lambda q: q[1] - 7.0 + .22 * q[0]                                     # the entrance block from the auditorium

    # Volumes from below the lowest ground, parting the outline (staggered feet)
    sec = [(0, base), (8.6, base), (8.6, PHX_FLAT), (4.4, PHX_FLAT), (1.0, PHX_PARAPET), (0, PHX_PARAPET)]
    _phx_solid(m, [[(*_phx_pt(FP, _phx_span(P, FP, w)[end], w), z) for w, z in sec] for end in (0, 1)], "phx-brick")
    rest = clip(P, lambda q: wp(q) - 8.6)
    _phx_block(m, clip(rest, lambda q: 4.6 - ws(q)), base - .02, PHX_STAGE, "phx-brick-back")
    hall = clip(rest, lambda q: ws(q) - 4.6)
    _phx_block(m, clip(hall, lambda q: -split(q)), base - .04, PHX_AUDITORIUM, "phx-brick-back")
    entrance = clip(clip(hall, split), lambda q: 13.2 - q[1])
    _phx_block(m, entrance, base - .06, PHX_ENTRANCE, "phx-render")

    _phx_phoenix_street(m, FP, FP[6], base)
    _phx_charing_cross_road(m, base)

    # Flitcroft Street side of the entrance block: windows on two floors, an exit door
    fl = next(i for i in range(len(P)) if abs(P[i][0] - 14.79) < .01)
    FF = _phx_frame(P[fl], P[(fl + 1) % len(P)])
    for u in (4.3, 7.3, 10.3):
        for z0, z1 in ((29.6, 31.6), (32.9, 34.9)):
            _phx_window(m, FF, u, 1.1, z0, z1, bars=False)
    _phx_lbox(m, FF, 8.6, 10.2, -.06, .1, base + .05, 26.4, "phx-iron")
    return m


MODELS = {"phoenix-theatre": phoenix_theatre}
