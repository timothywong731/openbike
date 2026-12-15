"""The 1930 cinema at 72 Hill Street, Richmond (Leathart and Granger; Historic England 1254263, grade II).

The listing: a steel frame clad in brick with a three-storey, three-bay Art Deco faience front, chevron-patterned metal windows
and a central feature with lion's-mask motifs. Built here: the pale faience front block on Hill Street (OSM's 13.5 m frontage),
rising above the flats either side, with stepped piers framing the recessed centre of three tall window bays over two storeys,
blue lion-mask panels over them, a cornice band, the attic's lettering frame between two roundels, a key-pattern frieze and coping,
the flat entrance canopy over the pavement (3.4 m clear, 9 m short of the lane on Hill Street) and blue-tiled door piers; behind it
the plain brick auditorium (OSM's 16-point outline) under a low hipped roof to the DSM's top. The operator's name on the attic is
replaced by the generic trade word CINEMA. Proportions from the list entry and a look-only photograph
(Wikimedia Commons, The_Odeon_Cinema_Richmond-upon-Thames_-_panoramio.jpg).

Survey frame: x across, y along the bearing (+y is Hill Street), z metres OD.
"""
from city_landmarks import box, lathe, prism, rod, slab_x, solid
from urban import KitMesh
from _lettering import inscription

FINISH = {"odeon-richmond-faience": "e6e1d4", "odeon-richmond-shade": "cbc5b6", "odeon-richmond-brick": "8a5a45",
          "odeon-richmond-blue": "2f4d9a", "odeon-richmond-maroon": "5e2a36"}
GLASS = {"odeon-richmond"}
INSCRIPTIONS = {"odeon-richmond": [("CINEMA", "generic trade word (owner direction 2026-12-14)")]}

FAIENCE, SHADE, BRICK, BLUE = "odeon-richmond-faience", "odeon-richmond-shade", "odeon-richmond-brick", "odeon-richmond-blue"
GF = 14.6          # the pavement at the front (graph: Hill Street 14.5-14.6 m OD along the frontage)
XC = -13.6         # the front's centre line (OSM frontage x -20.36 to -6.82)
EAVES = 28.6       # the auditorium's brick walls


def grow(poly, d):
    """A counter-clockwise polygon offset outward by d (mitred corners)."""
    out = []
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1 = ((by - ay), -(bx - ax))
        n2 = ((cy - by), -(cx - bx))
        l1, l2 = (n1[0] ** 2 + n1[1] ** 2) ** .5, (n2[0] ** 2 + n2[1] ** 2) ** .5
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + (n1[0] + n2[0]) * k, by + (n1[1] + n2[1]) * k))
    return out


def odeon_richmond(p):
    m = KitMesh()
    base = p["ground_min"] - .35
    o = [tuple(v) for v in p["outline"]]
    # The auditorium: the outline with its front cut back to y 22 inside the front block (no coplanar walls)
    hall = o[:2] + [(-6.897, 22.0), (-22.257, 22.0)] + o[5:]
    prism(m, hall, base, EAVES, BRICK)
    prism(m, grow(hall, .1), EAVES - .15, EAVES + .15, SHADE)
    solid(m, [[(-15.3, -19.5, EAVES + .12), (19.8, -21.1, EAVES + .12), (20.4, 13.7, EAVES + .12), (-16.4, 14.5, EAVES + .12)],
              [(.5, -14.0, 33.95), (3.5, -14.1, 33.95), (3.7, 7.0, 33.95), (.7, 7.1, 33.95)]], "slate")
    # The faience front block, its sides just outside the outline's, its back buried in the auditorium
    core = [(-6.72, 21.0), (-6.74, 25.14), (-20.36, 25.19), (-22.47, 23.39), (-22.52, 21.0)]
    top = GF + 14.5
    prism(m, core, base - .05, top, FAIENCE)
    prism(m, grow(core, .3), top - .15, top + .2, SHADE)

    def face(x0, x1, z0, z1, back, front, color, sheen=False):
        box(m, min(x0, x1), max(x0, x1), back, front, GF + z0, GF + z1, color, sheen)

    # Stepped piers either side of the recessed centre, each with a sunk panel line
    for x0, x1, s0, s1 in ((-9.97, -6.70, -9.6, -7.1), (-20.40, -17.28, -19.95, -17.65)):
        face(x0, x1, base - GF - .1, 12.15, 25.06, 25.70, FAIENCE)
        face(s0, s1, 4.6, 11.6, 25.62, 25.75, SHADE)
    face(-8.6, -7.4, -.05, 2.4, 25.66, 25.74, "odeon-richmond-maroon")                 # the side door in the east pier
    for x0, x1 in ((-10.40, -9.90), (-17.35, -16.80)):                       # the inner step of the jambs
        face(x0, x1, 4.2, 11.7, 25.08, 25.50, FAIENCE)
    face(-16.85, -10.35, 11.05, 11.75, 25.09, 25.48, FAIENCE)                # its lintel
    # Cornice band with a chamfered underside, full width
    z0, z1 = GF + 12.10, GF + 12.55
    slab_x(m, [(25.07, z0), (25.62, z0), (25.86, z0 + .2), (25.86, z1), (25.07, z1)], -20.50, -6.62, SHADE)
    # The attic: the lettering frame between two roundels, the key-pattern frieze over it
    face(-16.0, -11.2, 12.7, 13.95, 25.10, 25.26, SHADE)
    start = len(m.verts)
    inscription(m, "CINEMA", 4.3, 0, GF + 13.32, "ink", font="sans", cap=.95)
    m.verts[start:] = [(XC - x, 25.26 - y, z) for x, y, z in m.verts[start:]]   # turned to face +y, the street
    for x in (XC + 3.15, XC - 3.15):
        rod(m, (x, 25.08, GF + 13.3), (x, 25.30, GF + 13.3), .45, SHADE, 10)
    face(-20.45, -6.67, 13.98, 14.42, 25.09, 25.32, SHADE)
    k = 0
    while -20.2 + .55 * k + .28 < -6.9:
        x = -20.2 + .55 * k
        face(x, x + .28, 14.06, 14.34, 25.28, 25.40, FAIENCE)
        k += 1
    # Three bays of tall chevron windows over two storeys, blue lion-mask panels over them, pilasters with pyramid finials
    for c in (XC + 2.05, XC, XC - 2.05):
        for w0, w1 in ((5.0, 6.5), (7.7, 9.2)):
            face(c - .7, c + .7, w0, w1, 25.10, 25.23, "window-dark", True)
            face(c - .09, c + .09, w0 + .02, w1 - .02, 25.12, 25.27, FAIENCE)
            face(c - .68, c + .68, (w0 + w1) / 2 - .04, (w0 + w1) / 2 + .04, 25.13, 25.26, FAIENCE)
            face(c - .8, c + .8, w0 - .15, w0 + .03, 25.11, 25.33, SHADE)
            for j in range(4):                                               # the chevron glazing bars, pointing down
                z = GF + w0 + .2 + .3 * j
                for s in (-1, 1):
                    rod(m, (c + s * .22, 25.25, z + .2), (c, 25.25, z), .04, FAIENCE)
        face(c - .7, c + .7, 10.1, 10.9, 25.09, 25.24, BLUE)
        rod(m, (c, 25.20, GF + 10.5), (c, 25.34, GF + 10.5), .26, "gilt", 8)
        for s in (-1, 1):
            rod(m, (c + s * .5, 25.20, GF + 10.55), (c + s * .5, 25.30, GF + 10.55), .14, "gilt", 6)
        face(c - .72, c + .72, -.05, 2.6, 25.10, 25.24, "window-dark", True)   # the entrance doors
    for c, w in ((XC + 1.025, .3), (XC - 1.025, .3), (XC + 2.96, .18), (XC - 2.96, .18)):
        face(c - w, c + w, 4.2, 10.05, 25.07, 25.42, FAIENCE)
        lathe(m, c, 25.25, [(GF + 10.0, w * 1.25), (GF + 10.75, .02)], FAIENCE, 4)
        face(c - .16, c + .16, -.1, 3.45, 25.08, 25.30, BLUE)                 # blue-tiled door piers
    # The flat canopy over the entrance, over the pavement only
    slab_x(m, [(25.05, GF + 3.4), (27.4, GF + 3.4), (27.4, GF + 4.0), (27.25, GF + 4.25), (25.05, GF + 4.25)],
           -18.75, -7.55, FAIENCE)
    return m


MODELS = {"odeon-richmond": odeon_richmond}
