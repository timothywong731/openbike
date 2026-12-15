"""The Tower Hill Memorial, Trinity Square Gardens (Historic England 1260087, grade I): Sir Edwin Lutyens's Mercantile Marine War
Memorial of the First World War, unveiled 1928, sculpture by William Reid Dick.
A Portland stone vaulted pavilion like a Doric temple on a podium, three bays long and open at both ends: on each long side four
square piers clad in bronze name panels laid like rusticated ashlar (stretcher bond; no names lettered) and a pair of round Doric
columns in each bay; a Doric entablature with its frieze of triglyphs and roundels, low pitched roof behind side parapets,
pedimented gable ends over the round entrance arches (the arch rises into the pediment), and on the roof the square stepped attic
with the drum and its low flat dome. On the attic's south face, to the street, the bronze dedication between two bronze wreaths;
on its north face the carved dates.
Proportions: 21.5 by 7 m, up to 10 m tall (Wikipedia, "Tower Hill Memorial"), the list entry, and the look-only Commons photographs
"Southern Face of the Tower Hill Memorial (I).jpg" and "Merchant Marine memorial, Tower Hill (01).JPG" for the bay rhythm and the
storey heights; heights tied to the LiDAR DSM (cornice 18.9, ridge 19.7, attic 20.4-20.6, drum 21.6 m OD; the survey's top is
the drum, not trees). Built on the OSM outline in the survey frame: x across (+x west), y along the bearing (+y south, Tower Hill).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, pointed, prism, slab_x, slab_y, solid
from urban import KitMesh
from _lettering import inscription

FINISH = {"thm-bronze": "35312f", "thm-joint": "1c1a1b", "thm-iron": "1c1b20", "thm-cut": "a89c86"}
INSCRIPTIONS = {"tower-hill-memorial": [
    ("1914 - 1918", "NHLE list entry 1260087: the north side of the attic is carved 1914 - 1918; the dates also head the "
                    "bronze dedication on the south face (Wikipedia, Tower Hill Memorial)"),
]}

STONE, PODIUM, BRONZE, JOINT, IRON, CUT = "portland", "portland-shade", "thm-bronze", "thm-joint", "thm-iron", "thm-cut"

LONG, END = 9.95, 3.45          # the piers' outer faces: +-x (the ends) and +-y (the long sides)
VAULT = 1.35                    # the barrel vault's radius, its springing at the piers' inner faces
COL_Y, COL_R = 3.1, .28         # the columns' axis and radius
PIERS = ((7.1, LONG), (1.9, 4.1), (-4.1, -1.9), (-LONG, -7.1))
COLS = (6.4, 4.8, .85, -.85, -4.8, -6.4)


def put(dst, src, ang, dx, dy):
    """src turned ang about z and moved by (dx, dy), appended to dst."""
    c, s = math.cos(ang), math.sin(ang)
    base = len(dst.verts)
    dst.verts += [(dx + x * c - y * s, dy + x * s + y * c, z) for x, y, z in src.verts]
    dst.faces += [tuple(base + i for i in f) for f in src.faces]
    dst.finishes += src.finishes


def grown(pts, d):
    """A convex counter-clockwise outline pushed out by d along its corners' bisectors."""
    out = []
    for i, (x, y) in enumerate(pts):
        (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % len(pts)]
        n1 = (y - ay, -(x - ax))
        n2 = (by - y, -(bx - x))
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        nx, ny = n1[0] / l1 + n2[0] / l2, n1[1] / l1 + n2[1] / l2
        k = d / ((nx * n1[0] + ny * n1[1]) / l1)
        out.append((x + nx * k, y + ny * k))
    return out


def arch(zs, r, n=8):
    """A round arch's soffit over |y| <= r springing at zs, the springings left out, as (y, z)."""
    return pointed(-r, r, zs, zs + r, n)


def panels(m, u0, u1, z0, z1, place, rows=9, width=.74, gap=.035):
    """Bronze panels in stretcher bond on a face: place(u0, u1, z0, z1) builds one between u0..u1 along the face."""
    h = (z1 - z0) / rows
    for row in range(rows):
        u = u0 - (width / 2 if row % 2 else 0)
        while u < u1 - .05:
            a, b = max(u, u0) + gap / 2, min(u + width, u1) - gap / 2
            if b - a > .1:
                place(a, b, z0 + row * h + gap / 2, z0 + (row + 1) * h - gap / 2)
            u += width


def column(m, x, y, F, top):
    m.box(x, y, F - .05, .74, .74, .2, STONE)                                   # the plinth
    lathe(m, x, y, [(F + .1, COL_R + .04), (F + .2, COL_R), (top - .45, COL_R - .04), (top - .3, COL_R - .02),
                    (top - .2, COL_R + .1)], STONE, 12)                         # base torus, shaft with entasis, echinus
    m.box(x, y, top - .22, .74, .74, .27, STONE)                                # the abacus, up into the architrave


def railing(m, y, x0, x1, F):
    """A low iron railing across the bay between x0 and x1 on the column line."""
    m.beam((x0, y, F + .95), (x1, y, F + .95), .025, IRON, 4)
    m.beam((x0, y, F + .12), (x1, y, F + .12), .02, IRON, 4)
    k = max(2, int((x1 - x0) / .2))
    for i in range(1, k):
        x = x0 + (x1 - x0) * i / k
        m.beam((x, y, F - .02), (x, y, F + 1.08), .014, IRON, 4, tip=.004)


def wreath(m, x, y, z):
    """A bronze wreath on the attic's south face, a swag ribbon either side up to the attic's top."""
    n, r = 12, .42
    pts = [(x + r * math.cos(a * math.tau / n), z + r * math.sin(a * math.tau / n)) for a in range(n)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:] + pts[:1]):
        m.beam((xa, y, za), (xb, y, zb), .07, BRONZE, 4)
    for s in (-1, 1):   # the ribbon tied at the top, out to the attic's top corners, its ends hanging under the wreath
        m.beam((x + s * .08, y, z + .42), (x + s * .62, y, z + .7), .05, BRONZE, 4)
        m.beam((x + s * .62, y, z + .7), (x + s * .72, y, z + .35), .045, BRONZE, 4, tip=.02)
        m.beam((x + s * .12, y, z - .4), (x + s * .3, y, z - .62), .045, BRONZE, 4, tip=.02)


def tower_hill_memorial(p):
    out = [tuple(q) for q in p["outline"]]
    base = p["ground_min"] - .1
    F = p["ground_min"] + 1.64          # the floor: five steps over the street; photo storey heights to the DSM's 18.9 m cornice
    TOP = F + 3.45                      # the columns' and piers' top, the vault's springing
    CORNICE = F + 4.7
    RIDGE = F + 6.0
    m = KitMesh()

    # The podium on the OSM outline, down to the lowest ground: base course, die and capping
    prism(m, out, base, F, PODIUM)
    prism(m, grown(out, .05), base + .03, p["ground_min"] + .45, PODIUM)
    solid(m, [[(x, y, F - .32) for x, y in grown(out, .02)], [(x, y, F - .2) for x, y in grown(out, .08)],
              [(x, y, F - .06) for x, y in grown(out, .08)]], STONE)
    prism(m, [(-.6, 3.5), (.6, 3.5), (.6, 3.645), (-.6, 3.645)], F - 1.3, F - .55, BRONZE)    # the podium's bronze tablet

    # The piers, bronze-clad on their outer faces (rusticated panels), plain bronze inside, the corner piers on their ends too
    for x0, x1 in PIERS:
        for s in (-1, 1):
            prism(m, [(x0, s * VAULT), (x1, s * VAULT), (x1, s * END), (x0, s * END)], F - .1, TOP + .15, STONE)
            prism(m, [(x0 + .05, s * (VAULT - .05)), (x1 - .05, s * (VAULT - .05)), (x1 - .05, s * (VAULT + .02)),
                      (x0 + .05, s * (VAULT + .02))], F + .15, TOP - .15, BRONZE)
            corner = 1 if x0 > 0 and abs(x1) == LONG else -1 if abs(x0) == LONG else 0
            if corner:
                # the cladding wraps the corner: one L-shaped backing, so no two slabs meet face to face
                c, sx = corner, x1 if corner > 0 else x0
                inner = x0 - .02 if corner > 0 else x1 + .02
                plan = [(inner, s * (END - .05)), (sx - c * .05, s * (END - .05)), (sx - c * .05, s * 2.3),
                        (sx + c * .07, s * 2.3), (sx + c * .07, s * (END + .02)), (inner, s * (END + .02))]
                prism(m, plan, F + .15, TOP - .1, JOINT)
                panels(m, 2.3, END + .02, F + .15, TOP - .1,
                       lambda a, b, z0, z1, s=s, sx=sx, c=c: prism(
                           m, [(sx + c * .03, s * a), (sx + c * .1, s * a), (sx + c * .1, s * b), (sx + c * .03, s * b)],
                           z0, z1, BRONZE), width=.6)
                u0, u1 = (x0, sx + c * .05) if corner > 0 else (sx + c * .05, x1)
            else:
                prism(m, [(x0 - .02, s * (END - .05)), (x1 + .02, s * (END - .05)), (x1 + .02, s * (END + .02)), (x0 - .02, s * (END + .02))],
                      F + .15, TOP - .1, JOINT)
                u0, u1 = x0, x1
            panels(m, u0, u1, F + .15, TOP - .1,
                   lambda a, b, z0, z1, s=s: prism(m, [(a, s * (END - .01)), (b, s * (END - .01)), (b, s * (END + .05)),
                                                       (a, s * (END + .05))], z0, z1, BRONZE))

    # The columns, a pair in each bay, and the low railings between them
    for s in (-1, 1):
        for x in COLS:
            column(m, x, s * COL_Y, F, TOP + .05)
        for x0, x1 in ((4.1, 4.8), (4.8, 6.4), (6.4, 7.1), (-.85, .85), (.85, 1.9), (-1.9, -.85),
                       (-7.1, -6.4), (-6.4, -4.8), (-4.8, -4.1)):
            railing(m, s * COL_Y, x0 + (COL_R - .03 if any(abs(x0 - c) < 1e-6 for c in COLS) else -.02),
                    x1 - (COL_R - .03 if any(abs(x1 - c) < 1e-6 for c in COLS) else -.02), F)

    # The entablature and roof in one section run end to end, the barrel vault cut through it
    W = END + .05
    section = ([(-W, TOP), (-VAULT, TOP)] + arch(TOP, VAULT) + [(VAULT, TOP), (W, TOP), (W, CORNICE), (0, RIDGE),
                                                                  (-W, CORNICE)])
    slab_x(m, section, -LONG - .05, LONG + .05, STONE)
    # the arches' archivolts and jambs on the end faces, up into the pediment
    R = VAULT - .04   # the archivolt's reveal stands a little inside the vault's soffit
    band = ([(-1.6, F - .05), (-R, F - .05), (-R, TOP)] + arch(TOP, R) + [(R, TOP), (R, F - .05), (1.6, F - .05), (1.6, TOP)]
            + arch(TOP, 1.6)[::-1] + [(-1.6, TOP)])
    for c in (-1, 1):
        slab_x(m, band, *sorted((c * (LONG + .02), c * (LONG + .14))), STONE)
        m.box(c * (LONG + .1), 0, TOP + 1.3, .14, .32, .5, STONE)                  # the keystone

    for s in (-1, 1):
        q = lambda pts: [(y * s, z) for y, z in pts]
        # architrave fillet, frieze and cornice down the long sides
        slab_x(m, q([(W - .02, TOP + .3), (W + .04, TOP + .3), (W + .04, TOP + .38), (W - .02, TOP + .38)]),
               -LONG - .03, LONG + .03, STONE)
        slab_x(m, q([(W - .05, CORNICE - .35), (W, CORNICE - .35), (W + .3, CORNICE - .2), (W + .3, CORNICE),
                     (W - .05, CORNICE)]), -LONG - .37, LONG + .37, STONE)
        prism(m, [(-LONG + .1, s * (W - .45)), (LONG - .1, s * (W - .45)), (LONG - .1, s * (W + .05)),
                  (-LONG + .1, s * (W + .05))], CORNICE - .05, CORNICE + .4, STONE)       # the side parapets
        k = 22
        for i in range(k + 1):
            x = -LONG + .25 + (2 * LONG - .5) * i / k
            prism(m, [(x - .13, s * (W - .02)), (x + .13, s * (W - .02)), (x + .13, s * (W + .05)),
                      (x - .13, s * (W + .05))], TOP + .42, CORNICE - .37, STONE)         # triglyphs
            if i < k:
                xm = x + (LONG - .25) / k
                m.beam((xm, s * (W - .02), TOP + .65), (xm, s * (W + .04), TOP + .65), .13, STONE, 8)   # roundels
        # the pediments' horizontal cornices, broken by the arch
        for c in (-1, 1):
            sec = [(c * (LONG + .03), CORNICE - .34), (c * (LONG + .08), CORNICE - .34), (c * (LONG + .38), CORNICE - .2),
                   (c * (LONG + .38), CORNICE - .03), (c * (LONG + .03), CORNICE - .03)]
            slab_y(m, sec, *sorted((s * 1.4, s * (W + .1))), STONE)
    for c in (-1, 1):   # the raking cornices
        rake = [(W + .35, CORNICE - .04), (0, RIDGE + .16), (-W - .35, CORNICE - .04), (-W + .1, CORNICE - .04),
                (0, RIDGE - .15), (W - .1, CORNICE - .04)]
        slab_x(m, rake, *sorted((c * (LONG - .02), c * (LONG + .36))), STONE)

    # The attic, stepped: a broad block, the raised centre with the dedication, the drum and its low flat dome
    A0, A1, A2 = F + 4.9, F + 6.55, F + 6.75
    prism(m, [(-3.7, -2.3), (3.7, -2.3), (3.7, 2.3), (-3.7, 2.3)], A0, A1, STONE)
    solid(m, [[(x, y, A1 - .02) for x, y in [(-3.78, -2.38), (3.78, -2.38), (3.78, 2.38), (-3.78, 2.38)]],
              [(x, y, A1 + .08) for x, y in [(-3.78, -2.38), (3.78, -2.38), (3.78, 2.38), (-3.78, 2.38)]]], STONE)
    prism(m, [(-1.85, -2.45), (1.85, -2.45), (1.85, 2.45), (-1.85, 2.45)], A0 + .05, A2, STONE)
    prism(m, [(-1.93, -2.53), (1.93, -2.53), (1.93, 2.53), (-1.93, 2.53)], A2 - .12, A2 - .02, STONE)
    lathe(m, 0, 0, [(A2 - .2, 2.0), (A2 + .75, 2.0), (A2 + .75, 2.1), (A2 + .9, 2.1), (A2 + .9, 1.92),
                    (A2 + 1.04, 1.7), (A2 + 1.14, 1.15), (A2 + 1.19, .45)], STONE, 16)
    for x in (-2.75, 2.75):
        wreath(m, x, 2.33, F + 5.75)
    # the dedication in bronze: the dates lettered; its six lines (TO THE GLORY OF GOD ... WHO HAVE NO GRAVE BUT THE SEA, 14 cm
    # letters that do not read from the street, at ~200 triangles a glyph) as raised bronze rules of their lengths
    ded = KitMesh()
    # sans: the roman font's 4 comes out with its counter's walls wound inside out (_lettering, 6 edges)
    inscription(ded, "1914 - 1918", 1.3, 0, A2 - .24, BRONZE, font="sans", cap=.15)
    for i, w in enumerate((2.5, 2.9, 2.3, 2.8, 2.6, 3.4)):
        ded.box(0, -.01, A2 - .5 - i * .2, w, .07, .08, BRONZE)
    put(m, ded, math.pi, 0, 2.45)
    inscription(m, "1914 - 1918", 2.6, -2.45, F + 5.9, CUT, font="sans", cap=.34)       # carved on the north side
    return m


MODELS = {"tower-hill-memorial": tower_hill_memorial}
