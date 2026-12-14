"""Centre Point, St Giles Circus (Richard Seifert and Partners, design partner George Marsh, 1961-66; Grade II, Historic England
list entry 1113172): the tower (OSM way 41117907), the first-floor link to the east and Centre Point House (OSM way 41117906,
which touches the tower; their union is the survey outline). Original geometry from palace_tottenham_court_road_survey.json (OSM
outline, EA LiDAR heights), the list entry and look-only CC photographs (content/landmarks/SOURCES.md):
- the tower: a 33-storey slab with slightly convex long faces and narrow ends recessed at the centre between canted projections
  (list entry; the OSM outline), on eight paired wasp-waisted mosaic pilotis round a glazed ground-floor hall (2000), a
  double-height first floor behind vertical fins on a zig-zag valance, then 31 storeys of facetted precast "H turned on its side"
  mullion units, deepest at the bottom and shallower to the top (list entry): continuous mullions and V-shaped (chevron) sills and
  heads at every floor, which make the honeycomb and serrate the corners (photos); an open viewing gallery
  under a zig-zag cornice with a facetted edge (DSM 138.5 m OD) and roof plant to the DSM top (141.95 m OD);
- the link: a continuous two-storey glazed band over a deep dark soffit (2016 photos) on mosaic pilotis either side of the old
  roadway (list entry; the glazed shop infill under it is assumed from the 2010s conversion, not seen in a photo), with a set-back
  clerestory under a very shallow pitched apex (list entry; DSM 38 m OD at the edges, 41 in the middle);
- Centre Point House: shops, a 2-storey office tier of the link's height (DSM 38-39 m OD), its recessed windows behind a
  staggered concrete brise-soleil, a set-back intermediary storey and a 6-storey section (to the survey eaves, 56.3 m OD) of curtain
  walling with three tiers of projecting balconies faced in grey mosaic (list entry), a glazed stair compartment rising at the
  south end (DSM 59 m OD).
The tower's own outline is the survey outline's vertices 0-14 and OSM way 41117907's vertex (14.25, 26.83) on the House side.
"""
import math

from city_landmarks import lathe, obox, prism, slab_y, solid
from urban import KitMesh

FINISH = {"cp-concrete": "d6d0c4", "cp-glass": "3c4f52", "cp-slot": "33403f", "cp-gallery": "2d3134", "cp-cornice": "dcd6ca",
          "cp-plant": "aaa59c", "cp-mosaic": "7e8082", "cp-mosaic-dark": "57595c", "cp-lobby": "2e383d", "cp-paving": "8f8a85",
          "cp-fin": "cfc9bd", "cp-shop": "394247", "cp-curtain": "5a6a70", "cp-band": "cbc5b8", "cp-roof": "8d8984"}
GLASS = {"centre-point"}
INSCRIPTIONS = {}   # the CENTRE POINT letters on the gallery are a later neon addition (list entry): a building name, not built
# 22000: the tower's 31 storeys of chevron flanges and panes on 48 bays round the slab are its likeness (about 12k triangles: a
# bay's two flange fronts, sill, head and pane); the base, fins, cornice, link and House take the rest. The GLB's 1.5 MB cap, not
# the triangles, sets the bay count.
BUDGET = {"centre-point": 22000}

CP_GROUND = (25.566, .0059, -.0026)   # the DTM under the outline as a plane in the survey frame (fit to its 23 vertices, +-0.25 m)
CP_FOOT = 24.9
CP_LOBBY, CP_VALANCE, CP_SHAFT = 30.4, 31.2, 37.0   # glazed hall top, zig-zag valance top, first typical storey (photos)
CP_STOREYS, CP_GALLERY = 31, 133.7                  # typical storeys (33 with the double first floor), gallery floor
CP_EAVES, CP_PLANT = 138.45, 141.75                 # cornice top (DSM 138.5), plant top (DSM top 141.95)
CP_BAY = 2.2                                        # the long faces' unit width (18 bays a face, photos)
# the tower outline (in the order below) from the survey outline's indices; None is OSM 41117907's vertex inside the union
CP_TOWER = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, None, 0, 1, 2, 3]
CP_TOWER_HIDDEN = (14.246, 26.829)
# the tower outline's runs, CCW: (first vertex, last vertex, kind); "bays" are faced with mullion units, the others plain
CP_RUNS = [(1, 4, "bays"), (4, 5, "bays"), (5, 6, "side"), (6, 7, "slot"), (7, 8, "side"), (8, 9, "bays"), (9, 12, "bays"),
           (12, 13, "bays"), (13, 14, "side"), (14, 15, "slot"), (15, 0, "side"), (0, 1, "bays")]
# the link's footprint: OSM 41117906 north of the House (its vertices 0-3 and 14-16), cut from the House at x 12 and y -20.6
# where the DSM drops from 56 to 41 m OD, and drawn 0.4 m into the tower; then the House's, and its 6-storey section's
CP_LINK = [(4.37, 21.07), (7.39, -5.05), (12.0, -6.1), (12.0, -20.6), (32.77, -20.6), (27.36, 23.98), (26.6, 29.4), (14.2, 26.4),
           (4.2, 25.0)]
CP_HOUSE = [(32.7, -20.0), (12.6, -20.0), (12.6, -6.2)]   # after the survey outline's vertices 15-22: the cut from the link
# the flats: DSM over 50 m OD, 14 m deep from the west face (on the outline's line through vertices 15 and 16)
CP_FLATS = [(12.8, -3.834), (-42.103, -16.139), (-41.607, -18.819), (-49.113, -20.317), (-55.356, -28.994), (-54.49, -33.0),
            (-44.0, -30.9), (12.8, -18.1)]


def centre_point_ground(x, y):
    return CP_GROUND[0] + CP_GROUND[1] * x + CP_GROUND[2] * y


def centre_point_plan(outline):
    """The facade's points round the outline, CCW, and each edge's kind. A run of bays is resampled on a curve through its
    vertices (the long faces are slightly convex), a straight run bowed 0.1 m so no three points are in line."""
    pts, kinds = [], []
    for first, last, kind in CP_RUNS:
        idx = list(range(first, last + 1)) if last > first else [first, last]
        chain = [outline[i] for i in idx]
        a, b = chain[0], chain[-1]
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        out = (u[1], -u[0])
        if kind != "bays":
            pts.append(a)
            kinds.append(kind)
            continue
        inner = [((q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1], (q[0] - a[0]) * out[0] + (q[1] - a[1]) * out[1]) for q in chain[1:-1]]
        inner = [(s / length, o) for s, o in inner]
        if len(inner) >= 2:    # o(t) = t(1-t)(c0 + c1 t), least squares through the interior vertices
            rows = [(t * (1 - t), t * t * (1 - t), o) for t, o in inner]
            saa, sab, sbb = (sum(r[0] * r[0] for r in rows), sum(r[0] * r[1] for r in rows), sum(r[1] * r[1] for r in rows))
            sao, sbo = sum(r[0] * r[2] for r in rows), sum(r[1] * r[2] for r in rows)
            det = saa * sbb - sab * sab
            c0, c1 = (sao * sbb - sbo * sab) / det, (saa * sbo - sab * sao) / det
        else:
            c0, c1 = .4, 0.0
        n = max(1, round(length / (CP_BAY if len(inner) >= 2 else 2.0)))
        for k in range(n):
            t = k / n
            o = t * (1 - t) * (c0 + c1 * t)
            pts.append((a[0] + u[0] * t * length + out[0] * o, a[1] + u[1] * t * length + out[1] * o))
            kinds.append("bay")
    return pts, kinds


def centre_point_offset(pts, d):
    """Each point moved d metres out (negative: in) along its corner's bisector, mitred."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n1 = centre_point_normal(a, p)
        n2 = centre_point_normal(p, b)
        bis = (n1[0] + n2[0], n1[1] + n2[1])
        length = math.hypot(*bis)
        bis = (bis[0] / length, bis[1] / length)
        k = d / max(.5, bis[0] * n1[0] + bis[1] * n1[1])
        out.append((p[0] + bis[0] * k, p[1] + bis[1] * k))
    return out


def centre_point_normal(a, b):
    length = math.dist(a, b)
    return ((b[1] - a[1]) / length, -(b[0] - a[0]) / length)


def centre_point_shaft(m, pts, kinds):
    """The typical storeys as one closed solid. At every floor line a precast flange 0.6 m deep runs round the slab as a chevron
    in plan: back to the face at each mullion, out to a point at each bay's centre, so sill and head are V-shaped and the edge
    serrates at the corners; the flanges project 0.6 m at the bottom and 0.35 m at the top (the units "decrease in depth from
    bottom to top", list entry). Between them each bay's pane sits on the face line; the continuous mullions are separate fins."""
    n, height, t = len(pts), (CP_GALLERY - CP_SHAFT) / CP_STOREYS, .3
    tips = []   # each bay's outward unit normal and the point midway along it
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        nrm = centre_point_normal(a, b)
        tips.append((nrm, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) if kinds[i] == "bay" else None)
    verts, faces, colors, glass = [], [], [], []
    rings = []   # per ring: (index of each pts[i], index of each bay's tip or None)
    for k in range(CP_STOREYS + 1):
        out = .6 - .25 * k / CP_STOREYS
        z0 = CP_SHAFT + k * height
        for z in (z0 - t, z0 + t):
            pi, ti = [], []
            for i in range(n):
                pi.append(len(verts))
                verts.append((*pts[i], z))
                if tips[i]:
                    (nx, ny), (cx, cy) = tips[i]
                    ti.append(len(verts))
                    verts.append((cx + nx * out, cy + ny * out, z))
                else:
                    ti.append(None)
            rings.append((pi, ti))
    for r in range(len(rings) - 1):
        (lp, lt), (up, ut) = rings[r], rings[r + 1]
        flange = r % 2 == 0          # rings 2k and 2k+1 bound a flange, 2k+1 and 2k+2 a storey
        for i in range(n):
            j = (i + 1) % n
            if lt[i] is None:
                faces.append((lp[i], lp[j], up[j], up[i]))
                colors.append("cp-slot" if kinds[i] == "slot" and not flange else "cp-concrete")
                if colors[-1] == "cp-slot":
                    glass.append(len(faces) - 1)
            elif flange:             # the flange's two front faces
                faces += [(lp[i], lt[i], ut[i], up[i]), (lt[i], lp[j], up[j], ut[i])]
                colors += ["cp-concrete"] * 2
            else:                    # the sill (top of the flange below), the pane, the head (soffit of the flange above)
                faces += [(lp[i], lt[i], lp[j]), (lp[i], lp[j], up[j], up[i]), (up[i], up[j], ut[i])]
                colors += ["cp-concrete", "cp-glass", "cp-concrete"]
                glass.append(len(faces) - 2)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        loop = [v for i in range(n) for v in ((ring[0][i], ring[1][i]) if ring[1][i] is not None else (ring[0][i],))]
        faces.append(tuple(reversed(loop)) if flip else tuple(loop))
        colors.append("cp-concrete")
    first = len(m.finishes)
    m.add(verts, faces, colors)
    for f in glass:
        m.finishes[first + f] = (colors[f], True)
    # the continuous mullions: a fin at every bay line, standing 0.3 m proud of the face (inside the flanges' points)
    for i in range(n):
        if kinds[i] != "bay" and kinds[i - 1] != "bay":
            continue
        n1 = centre_point_normal(pts[i - 1], pts[i])
        n2 = centre_point_normal(pts[i], pts[(i + 1) % n])
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        length = math.hypot(bx, by)
        bx, by = bx / length, by / length
        obox(m, pts[i][0] + bx * .1, pts[i][1] + by * .1, .2, .16, CP_SHAFT - t + .05, CP_GALLERY + t - .05,
             math.atan2(by, bx), "cp-concrete")


def centre_point_sheen(m, first):
    for i in range(first, len(m.finishes)):
        m.finishes[i] = (m.finishes[i][0], True)


def centre_point_tower(m, outline):
    pts, kinds = centre_point_plan(outline)
    hull = [outline[i] for i in (0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13)]   # the outline without the end recesses
    # the glazed ground-floor hall (2000), set back under the valance
    first = len(m.finishes)
    prism(m, centre_point_offset(hull, -1.6), CP_FOOT + .15, CP_LOBBY + .1, "cp-lobby")
    centre_point_sheen(m, first)
    # eight paired wasp-waisted pilotis, mosaic-clad, the upper facet darker (list entry), two pairs on each long face
    for p0, p1 in ((1, 4), (9, 12)):
        a, b = outline[p0], outline[p1]
        nrm = centre_point_normal(a, b)
        length = math.dist(a, b)
        for t in (.22, .74):
            for s in (-1.25, 1.25):
                cx = a[0] + (b[0] - a[0]) * t + (b[0] - a[0]) / length * s - nrm[0] * 1.2
                cy = a[1] + (b[1] - a[1]) * t + (b[1] - a[1]) / length * s - nrm[1] * 1.2
                lathe(m, cx, cy, [(CP_FOOT + .2, .78), (26.4, .66), (27.7, .4), (29.0, .7), (CP_LOBBY + .15, .95)],
                      ["cp-mosaic"] + ["cp-mosaic"] * 16 + ["cp-mosaic-dark"] * 16 + ["cp-mosaic-dark"])
    # the zig-zag valance carrying the first floor: points at the bays, notches between them
    mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:] + pts[:1])]
    zig = [q for pair in zip(centre_point_offset(pts, .05), centre_point_offset(mids, -.45)) for q in pair]
    solid(m, [[(x, y, CP_LOBBY - .1) for x, y in centre_point_offset(zig, -.25)], [(x, y, CP_LOBBY + .25) for x, y in zig],
              [(x, y, CP_VALANCE) for x, y in zig]], "cp-concrete")
    # the double-height first floor: dark glazing behind a vertical fin at every bay
    first = len(m.finishes)
    prism(m, centre_point_offset(pts, -.75), CP_VALANCE - .1, CP_SHAFT + .1, "cp-lobby")
    centre_point_sheen(m, first)
    for i, (a, kind) in enumerate(zip(pts, kinds)):
        if kind != "bay":
            continue
        b = pts[(i + 1) % len(pts)]
        nrm = centre_point_normal(a, b)
        ang = math.atan2(nrm[1], nrm[0])
        c = ((a[0] + b[0]) / 2 - nrm[0] * .35, (a[1] + b[1]) / 2 - nrm[1] * .35)
        obox(m, c[0], c[1], .38, .09, CP_VALANCE - .1, CP_SHAFT + .1, ang, "cp-fin")
    centre_point_shaft(m, pts, kinds)
    # the open viewing gallery, then the zig-zag cornice projecting to the building edge with a facetted edge (list entry)
    prism(m, centre_point_offset(pts, -1.0), CP_GALLERY - .1, 136.5, "cp-gallery")
    edge = [q for pair in zip(centre_point_offset(pts, .45), centre_point_offset(mids, .05)) for q in pair]
    solid(m, [[(x, y, 136.4) for x, y in centre_point_offset(zig, -.35)], [(x, y, 136.95) for x, y in edge],
              [(x, y, 137.95) for x, y in edge], [(x, y, CP_EAVES) for x, y in centre_point_offset(edge, -.3)]], "cp-cornice")
    # roof plant over the middle of the roof (DSM over 140.5 m OD) and a lift overrun at each end
    prism(m, [(-6.5, 33.4), (18.5, 34.4), (18.5, 38.1), (-6.5, 37.1)], CP_EAVES - .2, CP_PLANT - .4, "cp-plant")
    prism(m, [(-6.1, 33.8), (18.1, 34.8), (18.1, 37.7), (-6.1, 36.7)], CP_PLANT - .45, CP_PLANT, "cp-plant")
    for x, y in ((-9.5, 33.2), (22.5, 36.0)):
        obox(m, x, y, 1.6, 1.9, CP_EAVES - .2, 140.6, math.radians(4), "cp-plant")


def centre_point_profile(m, poly, levels, sheen=()):
    """A solid through rings of poly offset by d at height z, for (z, d, colour of the band above) levels; sheen: glazed colours."""
    rings = [[(x, y, z) for x, y in centre_point_offset(poly, d)] for z, d, _ in levels]
    first = len(m.finishes)
    colors = [levels[0][2]] + [c for _, _, c in levels[:-1] for _ in poly] + [levels[-1][2]]
    solid(m, rings, colors)
    for i in range(first, len(m.finishes)):
        if m.finishes[i][0] in sheen:
            m.finishes[i] = (m.finishes[i][0], True)


def centre_point_link(m):
    """The first-floor link: glazed shops under it, two glazed storeys, a set-back clerestory and its shallow apex."""
    first = len(m.finishes)
    prism(m, centre_point_offset(CP_LINK, -1.4), CP_FOOT + .1, 31.1, "cp-shop")
    centre_point_sheen(m, first)
    # three mosaic pilotis each side of the old roadway (list entry), 1.1 m in from the link's west and east faces, spaced along
    # them as in the 2014 photographs
    for (x0, y0), (x1, y1), ys in (((4.37, 21.07), (7.39, -5.05), (17.0, 6.0, -3.0)), ((27.36, 23.98), (32.77, -20.6), (17.0, 2.0, -13.0))):
        for y in ys:
            x = x0 + (x1 - x0) * (y - y0) / (y1 - y0) + (1.1 if x0 < 10 else -1.1)
            lathe(m, x, y, [(CP_FOOT + .2, .85), (27.9, .5), (31.15, 1.25)], "cp-mosaic", 6)
    centre_point_profile(m, CP_LINK, [(30.6, 0, "cp-gallery"), (31.0, 0, "cp-band"), (31.5, 0, "cp-band"), (31.5, -.3, "cp-curtain"),
                                      (37.8, -.3, "cp-band"), (37.8, 0, "cp-band"), (38.3, 0, "cp-roof")], {"cp-curtain"})
    centre_point_profile(m, CP_LINK, [(38.2, -2.0, "cp-curtain"), (40.4, -2.0, "cp-roof")], {"cp-curtain"})
    slab_y(m, [(14.6, 40.3), (25.0, 40.3), (19.8, 41.2)], -17.0, 21.0, "cp-roof")


def centre_point_along(m, a, b, pitch, start, depth, half, z0, z1, color, out):
    """Boxes along the face a-b (CCW, outward to its right) every pitch metres from start: depth across the face centred out
    metres from it, half their length along it."""
    length = math.dist(a, b)
    u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    ang = math.atan2(u[1], u[0])
    t = start
    while t < length - half - .5:
        x, y = a[0] + u[0] * t + u[1] * out, a[1] + u[1] * t - u[0] * out
        obox(m, x, y, half, depth / 2, z0, z1, ang, color)
        t += pitch


def centre_point_house(m, house):
    """Centre Point House: shops, the 2-storey office tier with recessed windows behind a staggered concrete brise-soleil, a
    set-back storey, the 6-storey flats of curtain walling with three tiers of projecting mosaic-faced balconies alternating
    with it, the south stair compartment."""
    centre_point_profile(m, house, [(CP_FOOT + .05, -.08, "cp-shop"), (29.4, -.08, "cp-band"), (29.4, .2, "cp-band"), (31.2, .2, "cp-band"),
                                    (31.2, -.4, "cp-glass"), (33.9, -.4, "cp-band"), (33.9, .2, "cp-band"), (35.3, .2, "cp-band"),
                                    (35.3, -.4, "cp-glass"), (37.7, -.4, "cp-band"), (37.7, .2, "cp-band"), (38.5, .2, "cp-roof")],
                         {"cp-shop", "cp-glass"})
    for a, b in ((house[0], house[1]), (house[5], house[6])):   # the long west and east faces (outline vertices 15-16, 20-21)
        for z0, z1, start in ((31.1, 34.0, 2.0), (35.2, 37.8, 4.4)):
            centre_point_along(m, a, b, 4.8, start, .8, .12, z0, z1, "cp-band", .05)
    levels = [(38.2, -1.2, "cp-lobby"), (40.6, -1.2, "cp-band"), (40.6, 0, "cp-curtain")]
    for k in range(1, 6):   # a slab edge at every floor of the six
        levels += [(40.6 + k * 2.6, 0, "cp-band"), (40.9 + k * 2.6, 0, "cp-curtain")]
    centre_point_profile(m, CP_FLATS, levels + [(56.0, 0, "cp-band"), (56.3, 0, "cp-roof")], {"cp-curtain", "cp-lobby"})
    for a, b in ((CP_FLATS[0], CP_FLATS[1]), (CP_FLATS[6], CP_FLATS[7])):
        for z in (41.3, 46.6, 51.9):
            centre_point_along(m, a, b, 7.2, 3.6, 1.6, 3.0, z, z + 1.15, "cp-mosaic", .5)
    first = len(m.finishes)
    prism(m, [(-51.0, -24.0), (-45.5, -21.0), (-46.4, -29.6), (-52.8, -29.4)], 56.1, 59.3, "cp-curtain")
    centre_point_sheen(m, first)
    obox(m, -12.0, -20.0, 4.0, 2.5, 56.1, 57.8, math.radians(12.6), "cp-plant")


def centre_point(p):
    m = KitMesh()
    outline = [tuple(v) for v in p["outline"]]
    tower = [CP_TOWER_HIDDEN if i is None else outline[i] for i in CP_TOWER]
    # granite paving under the whole composition, its top a plane just over the DTM
    solid(m, [[(x, y, CP_FOOT) for x, y in outline], [(x, y, centre_point_ground(x, y) + .2) for x, y in outline]], "cp-paving")
    centre_point_tower(m, tower)
    centre_point_link(m)
    centre_point_house(m, outline[15:23] + CP_HOUSE)
    return m


MODELS = {"centre-point": centre_point}
