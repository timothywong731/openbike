"""The West Strand Improvements, 434-449 Strand opposite Charing Cross station (Historic England 1237040, grade II*; OSM way 109555):
John Nash's triangular stucco block of 1830-32 between the Strand, William IV Street and Adelaide Street. A long cream stucco range,
the ground storey shopfronts of plain glazed bays under a fascia, a continuous first-floor cast-iron balcony, two storeys of sash
windows (hoods over the first floor's), a main entablature and an attic storey over it, giant pilasters and raised attics on the
pavilions; its corners closed by the round domed turrets, the 'pepperpots': a glazed ground storey, the balcony round it,
giant Corinthian pilasters between two storeys of windows, the entablature, a balustrade, a set-back windowed drum, a cornice and
a shallow lead dome under a finial. The middle of the Strand front is Frederick Gibberd's glazed front of the 1970s bank behind
the Nash ends: a glass wall over the entrance canopy, leaning back as a glazed slope to the pale stone blocks over the courtyard.
The list entry (NHLE 1237040): stucco, three storeys and an attic, slate roofs; the Strand ranges each 12 windows wide; a pavilion
of 5 windows at the William IV Street end; at the Adelaide Street junction "a pair of circular pavilions linked by a single window
bay". Proportions besides: look-only Commons photographs (content/landmarks/SOURCES.md): "Pepperpot, Strand" (geograph 5556091),
"Corner of William IV and Adelaide Street, Charing Cross, August 2021", "London - Adelaide Street - View North", "Coutts, 440
Strand, July 2022", "Coutts Headquarters June 2022".

Survey frame (osm-109555, route palace-tottenham-court-road): x across (+x at bearing 229.9 deg, west-south-west), y along
bearing 139.9 deg, +y at the Strand (graph centreline y 35-37). The Strand front runs along y 24-26 (x -64..44), the atrium notch
x -22..3 (front y 22); William IV Street is the -x face (x -66 -> 2, y 14 -> -40), Adelaide Street the +x face (x 18 -> 54,
y -39 -> 7). The turrets (WSP_TOWERS, named after their junctions) fit the outline's corner arcs: william (Strand / William IV
Street, (-67.45, 20.12) r 4.56), apex (William IV / Adelaide Street, (10.29, -42.87) r 4.03) and the list entry's pair at the
Adelaide Street junction, adelaide ((56.02, 15.41) r 4.38) and adelaide-strand ((47.68, 22.58) r 3.92, closing the Strand front),
linked by the single window bay on outline edge 52-53 (the DSM dips to about 26 m between the pair's crowns). The crowns sit
about 1.5 m off the OSM circles towards +x -y, all four alike. EA LiDAR DTM along the outline: Strand
12.8-13.9 m OD, William IV Street 13.9 -> 15.5 at the apex, Adelaide Street 15.5 -> 12.9; each face keeps level floors on its own
datum (WSP_DATUM), the turrets hide the steps. DSM: the Strand parapet 28-29 m, the roofs behind it 29-32 (a slate mansard here),
the inner blocks 34-36 (the DSM top 36.44), nothing over the atrium (the 1 m LiDAR sees through its glass), and the domes' crowns
34.26 (william), 34.38 (adelaide), 34.31 (adelaide-strand) and 36.19 (apex, on the highest ground): WSP_DOME, which sets each drum's
height. The Strand front's line stands in front of the outline's small jogs (WSP_FRONTS); the outline itself is the block's mass.
No lettering: the shops' and the bank's names are not modelled.
"""
import math

from city_landmarks import ccw, clip, inside, lathe, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"west-strand-pepperpots"}
FINISH = {"wsp-stucco": "e4d4b2", "wsp-trim": "eee2c7", "wsp-shade": "b9a98a", "wsp-iron": "1c1b20", "wsp-lead": "b0aeb7",
          "wsp-slate": "897f80", "wsp-core": "cfc8ba", "wsp-plant": "8f8a86"}

STUCCO, TRIM, SHADE, IRON, LEAD, GLAZE = "wsp-stucco", "wsp-trim", "wsp-shade", "wsp-iron", "wsp-lead", "window-dark"
WSP_DATUM = {"strand": 13.4, "william": 14.5, "adelaide": 14.2}       # each face's floor datum: its pavement's mean (m OD)
WSP_TOWERS = {"william": ((-67.45, 20.12), 4.56, ("strand", "william")), "apex": ((10.29, -42.87), 4.03, ("william", "adelaide")),
              "adelaide": ((56.02, 15.41), 4.38, ("strand", "adelaide")),
              "adelaide-strand": ((47.68, 22.58), 3.92, ("strand", "strand"))}   # on the Strand datum, as the link bay
WSP_DOME = {"william": 34.26, "apex": 36.19, "adelaide": 34.38, "adelaide-strand": 34.31}   # the DSM's crowns (m OD)
WSP_ARCS = {"william": range(14, 21), "apex": range(30, 36), "adelaide": range(45, 52), "adelaide-strand": (54, 55, 56, 0)}
WSP_LINK = (52, 53, 2.0)                  # the pair's link bay: its outline edge, and how deep it stands in front of the block
# Each front's line: two outline points giving its direction (counter-clockwise) and the outline points it must stand in front of
WSP_FRONTS = {"strand": (2, 11, (53, 54, 55, 56, 0, 1, 2, 3, 10, 11, 12, 13)), "william": (22, 25, (22, 23, 24, 25, 26)),
              "adelaide": (38, 42, (37, 38, 39, 40, 41, 42, 43, 44))}
WSP_ATRIUM = (-22.15, 3.1, (21.3, 22.2), 13.6)   # the glazed front: x from, x to, its face (y at each end), its back (in the block)
# Heights over a face's datum: the shop fascia, the balcony, first and second floors, the entablature, attic, parapet
FASCIA, BALCONY, FLOOR2, ENTAB, CORNICE, PARAPET = 4.0, 4.6, 8.6, 12.2, 13.45, 16.0
ROOF = 29.3                               # the range's flat behind the parapets; the mansard rises from it to 32.0
PITCH = 3.3                               # the bays


def _wsp_frame(a, b):
    length = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0], a[1], tx, ty, -ty, tx, length)      # w: inward (left of a counter-clockwise edge); negative w stands proud


def _wsp_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def _wsp_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    pts = [_wsp_pt(f, u0, w0), _wsp_pt(f, u1, w0), _wsp_pt(f, u1, w1), _wsp_pt(f, u0, w1)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _wsp_tbox(m, c, ang, rad, half, d0, d1, z0, z1, color, sheen=False):
    """A box on a turret: centred on the bearing ang at radius rad, half wide along the tangent, from d0 to d1 out of rad."""
    ox, oy, tx, ty = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    pts = [(c[0] + ox * (rad + d) + tx * s, c[1] + oy * (rad + d) + ty * s) for d, s in ((d0, -half), (d1, -half), (d1, half), (d0, half))]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, sheen)


def _wsp_line(P, face, ends):
    """A street front's wall line: the face's direction (WSP_FRONTS), moved out to the outermost of its outline points (the
    outline's small jogs stay behind the front's skin), running from ends[0] to ends[1]: a turret's name (its centre) or an
    x (the atrium's side)."""
    i, j, idx = WSP_FRONTS[face]
    f = _wsp_frame(P[i], P[j])
    pts = [P[k] for k in idx if all(math.dist(P[k], c) > r + .4 for c, r, _ in WSP_TOWERS.values())]
    w = min((q[0] - f[0]) * f[4] + (q[1] - f[1]) * f[5] for q in pts)
    ox, oy = f[0] + f[4] * w, f[1] + f[5] * w
    at = lambda e: ((WSP_TOWERS[e][0][0] - ox) * f[2] + (WSP_TOWERS[e][0][1] - oy) * f[3]) if isinstance(e, str) else (e - ox) / f[2]
    ua, ub = at(ends[0]), at(ends[1])
    return (ox + f[2] * ua, oy + f[3] * ua, f[2], f[3], f[4], f[5], ub - ua)


def _wsp_clear(f, gap):
    """The edge's u range outside every turret's circle grown by gap (negative: the range runs into the turrets)."""
    u0, u1 = 0.0, f[6]
    for c, r, _ in WSP_TOWERS.values():
        uc = (c[0] - f[0]) * f[2] + (c[1] - f[1]) * f[3]
        d = (c[0] - f[0]) * f[4] + (c[1] - f[1]) * f[5]
        if abs(d) < r + gap:
            h = math.sqrt((r + gap) ** 2 - d * d)
            if uc - h < u0 + .5 and uc + h > u0:
                u0 = max(u0, uc + h)
            if uc + h > u1 - .5 and uc - h < u1:
                u1 = min(u1, uc - h)
    return u0, u1


def _wsp_tri(lines, d):
    """The triangle the three street lines make, each moved d inwards (a counter-clockwise triangle's left)."""
    moved = []
    for a, b in lines:
        f = _wsp_frame(a, b)
        moved.append(((a[0] + f[4] * d, a[1] + f[5] * d), (f[2], f[3])))
    out = []
    for (p, t), (q, s) in zip(moved, moved[1:] + moved[:1]):
        k = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / (t[0] * s[1] - t[1] * s[0])
        out.append((p[0] + t[0] * k, p[1] + t[1] * k))
    return out


def _wsp_front(m, f, D, base, n=None):
    """A Nash street front along the line f: its stucco skin, shopfronts, balcony, two storeys, entablature, attic and parapet;
    pavilions at the ends (giant pilasters, a raised attic). Each band ends a few millimetres off the next (no coplanar ends)."""
    b0, b1 = _wsp_clear(f, -.35)                 # the bands run into the turrets
    _wsp_box(m, f, b0 + 0.000, b1 - 0.000, -.03, .8, base - .015, D + PARAPET, STUCCO)                       # the front's skin
    _wsp_box(m, f, b0 + 0.006, b1 - 0.006, -.14, .3, D + PARAPET - .25, D + PARAPET + .12, TRIM)              # its coping
    _wsp_box(m, f, b0 + 0.012, b1 - 0.012, -.3, .2, D + FASCIA, D + BALCONY + .1, TRIM)                       # the shop fascia
    _wsp_box(m, f, b0 + 0.018, b1 - 0.018, -.95, .1, D + BALCONY, D + BALCONY + .22, STUCCO)                  # the balcony
    _wsp_box(m, f, b0 + 0.024, b1 - 0.024, -.92, -.87, D + BALCONY + .2, D + BALCONY + 1.15, IRON)             # its railing
    _wsp_box(m, f, b0 + 0.030, b1 - 0.030, -.97, -.83, D + BALCONY + 1.13, D + BALCONY + 1.2, IRON)            # and handrail
    _wsp_box(m, f, b0 + 0.036, b1 - 0.036, -.08, .2, D + FLOOR2 - .12, D + FLOOR2 + .08, TRIM)                # the second-floor band
    _wsp_box(m, f, b0 + 0.042, b1 - 0.042, -.14, .2, D + ENTAB, D + CORNICE - .4, TRIM)                       # the frieze
    _wsp_box(m, f, b0 + 0.048, b1 - 0.048, -.62, .2, D + CORNICE - .45, D + CORNICE, TRIM)                    # the main cornice
    u0, u1 = _wsp_clear(f, .5)
    n = n or max(1, round((u1 - u0) / PITCH))
    pitch = (u1 - u0) / n
    pav = 2 if n >= 7 else 0                        # pavilion bays at each end of a long front
    _wsp_box(m, f, u0 + .025, u1 - .025, -.05, .1, base + .02, D + FASCIA + .05, GLAZE, True)                 # the shop glass
    for k in range(n + 1):
        u = u0 + k * pitch
        _wsp_box(m, f, u - .35, u + .35, -.2, .15, base + .01, D + FASCIA + .02, STUCCO)     # the shopfront piers
        if pav and (k <= pav or k >= n - pav):
            _wsp_box(m, f, u - .32, u + .32, -.28, .05, D + BALCONY + .15, D + ENTAB - .02, TRIM)     # giant pilasters
            _wsp_box(m, f, u - .42, u + .42, -.36, .04, D + ENTAB - .5, D + ENTAB + .05, TRIM)        # their capitals
    for j in range(n):
        c = u0 + pitch * (j + .5)
        end = pav and (j < pav or j >= n - pav)
        _wsp_box(m, f, c - .58, c + .58, -.04, .1, D + BALCONY + .3, D + 7.75, GLAZE, True)      # first floor, to the balcony
        _wsp_box(m, f, c - .8, c + .8, -.25, .05, D + 7.9, D + 8.12 + (.25 if end else 0), TRIM)  # its hood (pavilions: a deeper one)
        _wsp_box(m, f, c - .52, c + .52, -.04, .1, D + 9.15, D + 11.2, GLAZE, True)              # second floor
        _wsp_box(m, f, c - .62, c + .62, -.12, .05, D + 8.95, D + 9.08, TRIM)                    # its sill
        _wsp_box(m, f, c - .45, c + .45, -.06, .1, D + 13.95, D + 15.2, GLAZE, True)             # the attic
    if pav:
        for a, b in ((u0 - .4, u0 + pav * pitch + .4), (u1 - pav * pitch - .4, u1 + .4)):
            a, b = max(a, b0 + .057), min(b, b1 - .057)
            _wsp_box(m, f, a, b, -.12, .7, D + PARAPET - .3, D + 17.3, STUCCO)                  # the raised attic
            _wsp_box(m, f, a - .1, b + .1, -.3, .8, D + 17.2, D + 17.5, TRIM)                   # its cornice


def _wsp_link(m, P, base):
    """The single window bay linking the Adelaide Street pair (list entry), on the Strand datum: shopfront between two piers, the
    balcony, a first-floor window under its hood, a second-floor window on its sill, the frieze and the cornice as its coping,
    stopping at the cornice (the DSM's 26 m dip between the crowns). It reaches back into the block's notch behind it."""
    i, j, depth = WSP_LINK
    f = _wsp_frame(P[i], P[j])
    D, L, c = WSP_DATUM["strand"], f[6], f[6] / 2
    _wsp_box(m, f, .02, L - .02, 0, depth + .3, base + .01, D + CORNICE - .5, STUCCO)                 # the bay
    _wsp_box(m, f, .3, L - .3, -.05, .1, base + .02, D + FASCIA + .05, GLAZE, True)                   # shop glass
    for u in (.4, L - .4):
        _wsp_box(m, f, u - .35, u + .35, -.2, .15, base + .03, D + FASCIA + .02, STUCCO)              # its piers
    _wsp_box(m, f, .032, L - .032, -.3, .2, D + FASCIA, D + BALCONY + .1, TRIM)                       # fascia
    _wsp_box(m, f, .038, L - .038, -.95, .1, D + BALCONY, D + BALCONY + .22, STUCCO)                  # balcony
    _wsp_box(m, f, .044, L - .044, -.92, -.87, D + BALCONY + .2, D + BALCONY + 1.15, IRON)             # railing
    _wsp_box(m, f, .05, L - .05, -.97, -.83, D + BALCONY + 1.13, D + BALCONY + 1.2, IRON)              # handrail
    _wsp_box(m, f, c - .58, c + .58, -.04, .1, D + BALCONY + .3, D + 7.75, GLAZE, True)              # first floor
    _wsp_box(m, f, c - .8, c + .8, -.25, .05, D + 7.9, D + 8.12, TRIM)                                # its hood
    _wsp_box(m, f, .056, L - .056, -.08, .2, D + FLOOR2 - .12, D + FLOOR2 + .08, TRIM)                # second-floor band
    _wsp_box(m, f, c - .52, c + .52, -.04, .1, D + 9.15, D + 11.2, GLAZE, True)                      # second floor
    _wsp_box(m, f, c - .62, c + .62, -.12, .05, D + 8.95, D + 9.08, TRIM)                            # its sill
    _wsp_box(m, f, .062, L - .062, -.14, .2, D + ENTAB, D + CORNICE - .4, TRIM)                       # frieze
    _wsp_box(m, f, .068, L - .068, -.62, depth + .25, D + CORNICE - .45, D + CORNICE, TRIM)           # cornice and coping


def _wsp_turret(m, name, P0, base):
    """A pepperpot: glazed ground storey, balcony, giant pilasters and two storeys of windows, entablature, balustrade, the
    windowed drum, its cornice, the lead dome and the finial. Openings only where the turret stands clear of the block."""
    c, R, faces = WSP_TOWERS[name]
    T = sum(WSP_DATUM[k] for k in faces) / 2 + .012          # its datum: between its faces' (bands a little off theirs)
    H = WSP_DOME[name] - 1.75                                 # the drum's cornice top
    lathe(m, c[0], c[1], [(base - .03, R), (T + FASCIA, R), (T + FASCIA, R + .22), (T + BALCONY, R + .22), (T + BALCONY, R + .95),
                          (T + BALCONY + .22, R + .95), (T + BALCONY + .22, R), (T + ENTAB, R), (T + ENTAB, R + .14),
                          (T + CORNICE - .45, R + .14), (T + CORNICE - .45, R + .62), (T + CORNICE, R + .62), (T + CORNICE, R - .9),
                          (H - .42, R - .9), (H - .42, R - .35), (H, R - .35), (H, R - .9)], STUCCO, 16)
    lathe(m, c[0], c[1], [(T + BALCONY + .2, R + .92), (T + BALCONY + 1.15, R + .92), (T + BALCONY + 1.15, R + .97),
                          (T + BALCONY + 1.2, R + .97), (T + BALCONY + 1.2, R + .5)], IRON, 16)           # the railing round it
    lathe(m, c[0], c[1], [(T + CORNICE - .1, R + .22), (T + CORNICE + .82, R + .22)], SHADE, 16)          # balusters (their shade)
    lathe(m, c[0], c[1], [(T + CORNICE + .78, R + .32), (T + CORNICE + 1.0, R + .32)], TRIM, 16)          # the balustrade's rail
    lathe(m, c[0], c[1], [(H - .03, R - 1.0), (H + .45, R - 1.3), (H + .95, R - 1.9), (H + 1.35, R - 2.6), (H + 1.62, R - 3.2),
                          (H + 1.75, .9)], LEAD, 16)                                                       # the dome
    lathe(m, c[0], c[1], [(H + 1.65, .72), (H + 2.2, .72), (H + 2.2, .95), (H + 2.38, .95), (H + 2.38, .5), (H + 2.7, .36),
                          (H + 2.85, .1)], TRIM, 8)                                                        # the finial: a little lantern
    gx = sum(q[0] for q in P0) / len(P0)
    gy = sum(q[1] for q in P0) / len(P0)
    out = math.atan2(c[1] - gy, c[0] - gx)
    clear = lambda a, rad: not inside((c[0] + rad * math.cos(a), c[1] + rad * math.sin(a)), P0)
    for k in range(-6, 7):
        a = out + k * math.pi / 8
        if not (clear(a, R + .9) and clear(a - .2, R + .4) and clear(a + .2, R + .4)):
            continue
        if k % 2:
            _wsp_tbox(m, c, a, R, .3, -0.100, .2, T + BALCONY + .17, T + ENTAB - .03, TRIM)               # giant pilasters
            _wsp_tbox(m, c, a, R, .4, -0.113, .26, T + ENTAB - .5, T + ENTAB - .02, TRIM)                 # Corinthian capitals
            _wsp_tbox(m, c, a, R, .38, -0.126, .18, base + .05, T + FASCIA + .03, STUCCO)                 # ground-storey piers
        else:
            _wsp_tbox(m, c, a, R, .62, -0.139, .08, base + .1, T + FASCIA - .02, GLAZE, True)             # shop glass
            _wsp_tbox(m, c, a, R, .55, -0.152, .07, T + BALCONY + .3, T + 7.75, GLAZE, True)
            _wsp_tbox(m, c, a, R, .75, -0.165, .22, T + 7.9, T + 8.2, TRIM)
            _wsp_tbox(m, c, a, R, .5, -0.178, .07, T + 9.15, T + 11.2, GLAZE, True)
            if abs(k) <= 4:
                _wsp_tbox(m, c, a, R - .9, .42, -0.191, .07, H - 2.55, H - .75, GLAZE, True)             # the drum's windows
                _wsp_tbox(m, c, a, R + .22, .13, -0.204, .14, T + CORNICE - .05, T + CORNICE + .8, TRIM)  # balustrade pedestals


def west_strand_pepperpots(p):
    assert p["ways"] == [109555], p["ways"]
    m = KitMesh()
    P = [tuple(q) for q in p["outline"]]
    assert ccw(P) == P and len(P) == 57, len(P)
    base = p["ground_min"] - .3

    # The block: the outline, its corner arcs pulled inside the turrets, the atrium notch (points 5-8) cut back to its glass
    x0, x1, (y0, y1), yb = WSP_ATRIUM
    yfx = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)          # the glass front follows the notch
    assert abs(P[4][0] - x1) < .1 and abs(P[9][0] - x0) < .1 and all(P[i][1] > 21.0 for i in range(4, 10)), P[4:10]
    pulled = {}
    for name, idx in WSP_ARCS.items():
        c, r, _ = WSP_TOWERS[name]
        for i in idx:
            d = math.dist(P[i], c)
            k = (min(d, r) - .25) / d
            pulled[i] = (c[0] + (P[i][0] - c[0]) * k, c[1] + (P[i][1] - c[1]) * k)
    P0 = [pulled.get(i, q) for i, q in enumerate(P)]
    i, j, depth = WSP_LINK                                   # the block steps back behind the link bay, which stands lower
    f = _wsp_frame(P[i], P[j])
    P0 = P0[:i + 1] + [_wsp_pt(f, 0, depth), _wsp_pt(f, f[6], depth)] + P0[j:]
    P0 = P0[:5] + [(P[4][0], yb + .4), (P[9][0], yb + .4)] + P0[9:]
    solid(m, [[(x, y, base) for x, y in P0], [(x, y, ROOF) for x, y in P0]], STUCCO)

    # The street fronts: the Strand's two wings either side of the atrium, William IV Street, Adelaide Street
    fronts = {"strand": [_wsp_line(P, "strand", ("adelaide-strand", x1 + .2)), _wsp_line(P, "strand", (x0 - .2, "william"))],
              "william": [_wsp_line(P, "william", ("william", "apex"))], "adelaide": [_wsp_line(P, "adelaide", ("apex", "adelaide"))]}
    for face, lines in fronts.items():
        for f in lines:
            _wsp_front(m, f, WSP_DATUM[face], base, 12 if face == "strand" else None)     # the Strand ranges: 12 windows each
    _wsp_link(m, P, base)

    # The slate mansard behind the parapets and the bank's pale inner blocks (the DSM's 34-36 m), all clear of the atrium
    lines = [(_wsp_pt(f, 0, 0), _wsp_pt(f, f[6], 0)) for f in (fronts["strand"][0], fronts["william"][0], fronts["adelaide"][0])]
    lo, hi = _wsp_tri(lines, 2.0), _wsp_tri(lines, 4.5)
    gx, gy = sum(q[0] for q in P) / len(P), sum(q[1] for q in P) / len(P)
    for corner in ("william", "apex", "adelaide"):            # the mansard ends against each corner's drum
        c = WSP_TOWERS[corner][0]
        d = math.dist(c, (gx, gy))
        ux, uy = (c[0] - gx) / d, (c[1] - gy) / d
        cut = lambda q, c=c, ux=ux, uy=uy: -3.0 - ((q[0] - c[0]) * ux + (q[1] - c[1]) * uy)
        lo, hi = clip(lo, cut), clip(hi, cut)
    behind = lambda r: clip(clip(clip(r, lambda q: q[0] - x0 + .38), lambda q: x1 + .38 - q[0]), lambda q: yb + .4 - q[1])   # 2 cm apart
    for cut in (lambda r: clip(r, lambda q: x0 - .4 - q[0]), lambda r: clip(r, lambda q: q[0] - x1 - .4), behind):
        rings = [cut(lo), cut(hi)]                           # either side of the atrium, and behind it
        n = len(rings[1])                                    # the upper ring turned to start at the lower ring's first corner
        k = min(range(n), key=lambda j: sum(math.dist(rings[0][i], rings[1][(i + j) % n]) for i in range(n)))
        rings[1] = rings[1][k:] + rings[1][:k]
        assert len(rings[0]) == len(rings[1]) and len(lo) == len(hi) == 6, rings
        solid(m, [[(x, y, ROOF - .05) for x, y in rings[0]], [(x, y, 32.0) for x, y in rings[1]]], "wsp-slate")
    core = clip(_wsp_tri(lines, 11.0), lambda q: yb + .5 - q[1])
    solid(m, [[(x, y, ROOF - .2) for x, y in core], [(x, y, 35.3) for x, y in core]], "wsp-core")
    cx, cy = sum(q[0] for q in core) / len(core), sum(q[1] for q in core) / len(core)
    for dx, dy, top in ((-6, 2, 36.4), (5, -3, 35.95)):
        solid(m, [[(cx + dx + u, cy + dy + v, 35.2) for u, v in ((-3, -2), (3, -2), (3, 2), (-3, 2))],
                  [(cx + dx + u, cy + dy + v, top) for u, v in ((-3, -2), (3, -2), (3, 2), (-3, 2))]], "wsp-plant")

    # The glazed atrium front: a glass wall to the Nash cornice, then the glass leaning back to the inner blocks
    D = WSP_DATUM["strand"]
    zf, zt = D + 11.0, 31.3
    solid(m, [[(x, y, z) for y, z in ((yb, base + .03), (yfx(x), base + .03), (yfx(x), zf), (yb + 1.0, zt), (yb, zt))]
              for x in (x0, x1)], GLAZE, True)
    k = 10
    for j in range(k + 1):
        x = x0 + .12 + (x1 - x0 - .24) * j / k
        yf = yfx(x)
        run = math.hypot(yf - yb - 1.0, zt - zf)
        ny, nz = (zt - zf) / run, (yf - yb - 1.0) / run                      # the slope's outward normal (y, z)
        solid(m, [[(xx, y, z) for y, z in ((yf - .05, base + .02), (yf + .08, base + .02), (yf + .08, zf + .05), (yf - .05, zf + .05))]
                  for xx in (x - .07, x + .07)], IRON)                                             # the front's mullions
        slope = [(yf + ny * o, zf + nz * o) for o in (-.05, .08)]
        top = [(yb + 1.0 + ny * o, zt + nz * o) for o in (-.05, .08)]
        solid(m, [[(xx, y, z) for y, z in (slope[0], slope[1], top[1], top[0])] for xx in (x - .06, x + .06)], IRON)
    for z in (D + 3.7, D + 7.4):
        solid(m, [[(xx, y, zz) for y, zz in ((yfx(xx) - .05, z), (yfx(xx) + .1, z), (yfx(xx) + .1, z + .12), (yfx(xx) - .05, z + .12))]
                  for xx in (x0 + .02, x1 - .02)], IRON)                                           # transoms
    # The entrance under its black canopy, in the outline's bump (points 5-8)
    door = [(P[8][0], yfx(P[8][0]) - .3), (P[5][0], yfx(P[5][0]) - .3), P[5], P[6], P[7], P[8]]
    hood = [(P[8][0] - .3, yfx(P[8][0]) - .2), (P[5][0] + .3, yfx(P[5][0]) - .2), (P[5][0] + .3, P[6][1] + .4), (P[8][0] - .3, P[7][1] + .4)]
    solid(m, [[(x, y, z) for x, y in door] for z in (base + .01, D + 3.2)], GLAZE, True)
    solid(m, [[(x, y, z) for x, y in hood] for z in (D + 3.15, D + 3.6)], IRON)

    for name in WSP_TOWERS:
        _wsp_turret(m, name, P0, base)
    return m


MODELS = {"west-strand-pepperpots": west_strand_pepperpots}
