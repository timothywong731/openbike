"""New Scotland Yard, the Curtis Green Building, Victoria Embankment (OSM way 31117060, "New Scotland Yard", old_name and
addr:housename "Curtis Green Building"; not listed, in the Whitehall Conservation Area). The districts.json site (e 530287, n 179870)
is this building, north of the Norman Shaw pair: the Historic England points for Norman Shaw North (1274511, I) and Norman Shaw South
(1357349, II*) stand 57 m and 112 m south of it.
William Curtis Green, 1935-40, an annexe to Norman Shaw's New Scotland Yard: a stone-fronted, stripped classical block; refurbished and
extended 2015-16 (Allford Hall Monaghan Morris) as the Metropolitan Police's headquarters, with a glass entrance pavilion on the
Embankment and a glazed storey on the roof (Wikipedia, "Curtis Green Building" and "New Scotland Yard").

Look from Commons photographs (look-only, never traced): "Curtis Green Building in 2016.jpg" and "View of New Scotland Yard from
the Embankment - geograph.org.uk - 6099521.jpg": a flat pale Portland ashlar block, about nine bays of plain punched windows on the
Embankment front over a ground storey and seven storeys, the end bays' piers rising a little over the coping, a thin cornice, a dark
glazed storey set back on the roof, and in front the long low glass pavilion with rounded ends under a thin dark overhanging roof
plate, on a pale stone terrace wall. Modelled so, with a granite footing; no lettering (the names-on-signs rule: the pavilion's
"NEW SCOTLAND YARD" letters and the rotating sign are left out).

Heights from the EA 1 m LiDAR (DTM/DSM tile 530000_179500): ground 5.0-5.8 m OD across the footprint; the pavilion's flat roof 10.7;
the main roofs 31.3 (cornice and west terrace) and 34.6-35.7 (the attic); the glazed roof storey 38.4-39.5 over x -14..-2,
y -18..21 from the site. Outline (BNG metres from the site, x east, y north) from districts.json: the main block is its west quad
G-D-E-F, the pavilion H-A-B-C. Storeys: a 4.5 m ground storey, then seven of 3.55 m to the coping at 34.7 (DSM 34.7-35.7 on the Embankment side).
"""
import math

from city_landmarks import prism, solid
from urban import COLORS, linear
from _palace_limehouse_norman_shaw_north import frame, lbox, off, pt

FINISH = {"ncy-portland": "ebddc4",   # the art bible's Portland stone albedo
          "ncy-granite": "8f8b85",    # grey granite footing, as Norman Shaw North's podium next door
          "ncy-frame": "3e3a36",      # the 2016 pavilion's and roof storey's dark metal
          "ncy-roof": "77746f"}       # flat roofs, read as slate by the rich-materials classifier
COLORS.update({k: tuple(linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in FINISH.items()})
STONE, GRANITE, FRAME, ROOF, GLASS = "ncy-portland", "ncy-granite", "ncy-frame", "ncy-roof", "window-dark"

PLINTH = 9.8                                    # the ground storey's top and string course
FLOORS = [PLINTH + 3.55 * k for k in range(7)]  # the upper storeys
COPING = 34.7                                   # the stone walls' top
TOP = 38.5                                      # the 2016 glazed storey's roof plate
D = .42                                         # wall depth; the core stands at D - .02
CP = 1.8                                        # corner pier, along each edge
PITCH = 4.6                                     # bay
WIN = 1.9                                       # window width


def corner(m, poly, i, z0, z1, color):
    """The corner pier at poly[i]: an L along both edges, D deep."""
    f1, f2 = frame(poly[i - 1], poly[i]), frame(poly[i], poly[(i + 1) % len(poly)])
    p, q = poly[i], off(poly, -D)[i]
    prism(m, [pt(f1, f1[6] - CP, 0), p, pt(f2, CP, 0), pt(f2, CP, D), q, pt(f1, f1[6] - CP, D)], z0, z1, color)


def storey(m, poly, z0, z1, rows, color, skip=lambda i, u, row: False, rise=0.0):
    """A flat ashlar wall round a convex ccw poly from z0 to z1 with punched windows: a core, corner piers (rising `rise` over z1),
    bands between the window rows 3 cm behind the piers' faces, piers between the windows within each row, and glass 0.22 m back
    in each opening. Parts overlap into their neighbours (no shared edges) and never share a plane where they overlap."""
    prism(m, off(poly, -(D - .02)), z0 - .05, z1 + .07, color)   # its caps clear the bands' planes and the next core
    for i in range(len(poly)):
        corner(m, poly, i, z0, z1 + rise, color)
        f = frame(poly[i], poly[(i + 1) % len(poly)])
        run = f[6] - 2 * CP
        n = max(1, round(run / PITCH))
        bay = run / n
        hw = min(WIN, bay - .8) / 2
        cuts = [z0] + [z for r in rows for z in r] + [z1]
        for a, b in zip(cuts[::2], cuts[1::2]):
            lbox(m, f, CP - .05, f[6] - CP + .05, .03, D - .01, a, b, color)
        for r, (s, h) in enumerate(rows):
            us = [CP + (k + .5) * bay for k in range(n)]
            edges = [CP] + [x for u in us for x in (u - hw, u + hw)] + [f[6] - CP]
            for a, b in zip(edges[::2], edges[1::2]):
                lbox(m, f, a, b, 0, D, s - .05, h + .05, color)
            for u in us:
                if not skip(i, u, r):
                    lbox(m, f, u - hw - .05, u + hw + .05, .22, D + .05, s - .04, h + .04, GLASS, True)


def rounded(poly, corners, r, steps=4):
    """poly with the given corners turned into quadratic arcs reaching r along each edge."""
    out = []
    for i, p in enumerate(poly):
        if i not in corners:
            out.append(p)
            continue
        a, b = poly[i - 1], poly[(i + 1) % len(poly)]
        p0 = [p[j] + (a[j] - p[j]) * r / math.dist(a, p) for j in (0, 1)]
        p2 = [p[j] + (b[j] - p[j]) * r / math.dist(b, p) for j in (0, 1)]
        for k in range(steps + 1):
            t = k / steps
            out.append(tuple((1 - t) ** 2 * p0[j] + 2 * (1 - t) * t * p[j] + t * t * p2[j] for j in (0, 1)))
    return out


def curtis_green(m, p):
    m.verts.clear(), m.faces.clear(), m.finishes.clear()       # replace the generic massing build() laid down
    base = p["ground"] - 1.8                                   # the generic model's foot: keeps the origin
    o = [tuple(v) for v in p["outline"]]
    A, B, C, Dn, E, F, G, H = o
    main = [G, Dn, E, F]                                       # OSM's west quad; G-D is the Embankment front
    pav = [H, A, B, C, (5.5, 13.7), (5.5, -13.6)]              # the pavilion; its back runs into the main block's core

    # The stone block: granite footing, ground storey (its windows behind the pavilion left out), string course, seven storeys,
    # the end piers rising over a thin cornice, a flat roof inside the coping
    prism(m, off(main, .1), base, 5.7, GRANITE)
    hid = lambda i, u, r: i == 0 and 7.0 < u < 37.0
    storey(m, main, 5.6, PLINTH - .1, [(6.4, 8.8)], STONE, hid)
    prism(m, off(main, .1), PLINTH - .3, PLINTH + .1, STONE)
    storey(m, main, PLINTH, COPING - .35, [(z + .9, z + 2.9) for z in FLOORS], STONE, rise=1.3)
    solid(m, [[(*q, z) for q in off(main, d)] for d, z in ((.04, COPING - .55), (.3, COPING - .25), (.3, COPING))], STONE)
    prism(m, off(main, -.5), COPING - .1, COPING + .12, ROOF)

    # The 2016 glazed roof storey: glass over a dark base, mullions, a thin dark roof plate with a small overhang
    top = [(-.5, -18.5), (-.3, 20.0), (-14.6, 20.0), (-14.8, -18.5)]
    prism(m, off(top, -.3), COPING + .1, TOP - .3, GLASS, True)
    prism(m, off(top, -.2), COPING + .05, COPING + .45, FRAME)
    prism(m, off(top, .3), TOP - .35, TOP, FRAME)
    for i in range(4):
        f = frame(top[i], top[(i + 1) % 4])
        n = round(f[6] / 1.6)
        for k in range(1, n):
            lbox(m, f, f[6] * k / n - .06, f[6] * k / n + .06, .15, .36, COPING + .4, TOP - .25, FRAME)

    # The glass entrance pavilion: a pale stone terrace wall, rounded glass 1 m in, a thin dark roof plate out to the outline
    prism(m, pav, base + .05, 6.6, STONE)
    glass = rounded(off(pav, -1.0), (1, 2), 3.0)
    prism(m, glass, 6.55, 10.3, GLASS, True)
    prism(m, rounded(pav, (1, 2), 4.0), 10.25, 10.65, FRAME)
    for a, b in zip(glass, glass[1:] + glass[:1]):
        f = frame(a, b)
        if f[6] < 1.5 or min(a[0], b[0]) < 7.0:
            continue
        n = round(f[6] / 1.5)
        for k in range(1, n):
            lbox(m, f, f[6] * k / n - .06, f[6] * k / n + .06, -.1, .1, 6.5, 10.35, FRAME)
    return m
