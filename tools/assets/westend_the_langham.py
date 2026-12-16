"""The Langham, Langham Place (John Giles with James Murray, 1863-65; Grade II, Historic England list entry 1227056), from OSM way
9261429 in lm162_westend_survey.json and look-only photographs (Wikimedia Commons). Original geometry; sources in
content/landmarks/SOURCES.md.

The list entry: a vast Italianate hotel of stock brick with Portland stone dressings, five main storeys over basements with
dormered attics, French pavilion roofs, lofty chimney stacks, rusticated lower floors and a heavy cornice, and a two-storey bow on
Langham Place. The OSM way is cut into four parts (survey frame: x east, y north of the site) where the DSM's heights change:
- MAIN, the hotel (DSM 39-42 m over the ground): stone ground and first floors, three brick storeys, the cornice at 27.3 m and a
  slate mansard of dormers to 38.6 m, with four steep pavilion roofs where the DSM peaks: the south-west corner (46.5 m, the
  survey top), the middle of the north front, the west range and the inner east range (44-45 m);
- EASTLOW, the low range with the rounded corner on Langham Place (DSM 13-15 m): two stone storeys and a parapet;
- SE, the block on the south-east (DSM 28-29 m) and ANNEX, the strip west of the narrow light slot (DSM 18-22 m): plain brick
  over a stone ground floor.
The inner light court is roofed over at the mansard: it cannot be seen from the street. No lettering. Storey heights, window pitch
and the roofs' slopes are stylised, not measured.

Every wall stands on the OSM outline; string courses are 5 cm proud and the cornice 0.35 m, at 26.5 m. Langham Place's lanes are
more than 5 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import KitMesh, corners, edges, obox, offset, prism, run, sheen, solid  # noqa: E402

FINISH = {"lh-brick": "c9b38a", "lh-stone": "dcd2bd", "lh-shade": "c4b9a3", "lh-slate": "7f848c", "lh-glass": "33414e"}
GLASS = {"lh-glass"}
INSCRIPTIONS = {}   # no lettering: the hotel's name is left out
# the four parts (CCW rings, survey frame), cut along the light slot's centre line, y 12, x 34.5, y -5, x 41.2 and y 0
MAIN = [(-23.87, 22.31), (-52.56, 13.8), (-52.05, 12.0), (-41.03, 12.0), (-38.04, 2.35), (-37.12, 2.58), (-27.52, -28.88),
        (29.83, -12.36), (29.26, -10.59), (32.63, -9.46), (33.5, -11.06), (34.5, -14.24), (34.5, 17.25), (34.1, 19.12), (29.1, 18.33),
        (28.32, 22.72), (25.04, 25.16), (18.49, 23.68), (16.9, 30.18), (11.74, 28.82), (11.0, 31.53), (8.28, 30.88), (7.79, 32.35),
        (-0.02, 30.31), (0.31, 28.94), (-2.53, 28.17), (-3.35, 32.08), (-9.22, 30.62), (-8.28, 26.75), (-11.72, 25.77),
        (-12.09, 27.36), (-24.17, 23.79)]
ANNEX = [(-38.96, 2.12), (-38.04, 2.35), (-41.03, 12.0), (-52.05, 12.0), (-41.01, -27.17), (-34.04, -25.41), (-32.67, -30.49),
         (-29.06, -29.39)]
EASTLOW = [(35.03, 14.77), (34.5, 17.25), (34.5, -5.0), (40.92, -5.0), (38.2, 4.78), (40.42, 6.05), (41.59, 7.47), (42.12, 10.63),
           (41.9, 12.03), (41.13, 13.16), (38.56, 14.82)]
SE = [(41.08, -5.56), (40.92, -5.0), (34.5, -5.0), (34.5, -14.24), (40.0, -31.76), (59.5, -25.85), (52.52, -2.38)]
# MAIN with its projections under 8 m opened out and 0.6 m in (shapely, mitred): the mansard's foot, and 3.5 m in its top
ROOF = [(-41.76, 16.38), (-37.63, 3.07), (-36.71, 3.3), (-27.12, -28.14), (29.07, -11.95), (28.51, -10.21), (33.9, -8.4), (33.9, 18.48),
        (28.61, 17.65), (27.77, 22.38), (24.9, 24.51), (18.05, 22.96), (16.46, 29.44), (11.32, 28.09), (10.57, 30.81), (-12.16, 25.02),
        (-12.53, 26.6), (-23.47, 23.37), (-23.17, 21.89)]
AXIS = math.radians(16.07)   # the hotel's grid: its south front's bearing from east
# pavilion roofs: centre, half side, top over the ground (the DSM's peaks)
PAVILIONS = [((-23.35, -21.34), 5.0, 46.5), ((11.28, 23.54), 4.5, 45.0), ((-31.5, 3.5), 4.5, 44.0), ((19.0, -3.0), 4.5, 44.0)]
CORNICE, MANSARD = 27.3, 38.6
CUTS = [((-38.04, 2.35), (-28.29, -29.13)), ((0, 12.0), (1, 12.0)), ((34.5, 0), (34.5, 1)), ((0, -5.0), (1, -5.0)),
        ((41.2, 0), (41.2, 1)), ((0, 0.0), (1, 0.0))]


def on_cut(p):
    for (ax, ay), (bx, by) in CUTS:
        L = math.hypot(bx - ax, by - ay)
        if abs((p[0] - ax) * (by - ay) - (p[1] - ay) * (bx - ax)) / L < .05:
            return True
    return False


def storeys(m, ring, z, levels, pitch, half, cut):
    """Storeys (height, sill, head, wall colour) from z: a wall band to the sill and one over the window head, glass between, a
    stone string course at each floor; piers between the windows through each run of one colour, stone quoins at the corners. cut:
    no piers on the parts' shared edges."""
    runs = []
    for h, sill, head, col in levels:
        prism(m, ring, z - .01, z + sill, col)
        first = len(m.finishes)
        prism(m, offset(ring, -.3), z + sill - .02, z + h - head + .02, "lh-glass")
        sheen(m, first, GLASS)
        prism(m, ring, z + h - head, z + h - .04, col)
        prism(m, offset(ring, .05), z + h - .06, z + h + .02, "lh-stone")
        if runs and runs[-1][0] == col:
            runs[-1][2] = z + h - .07
        else:
            runs.append([col, z + sill - .03, z + h - .07])
        z += h
    for col, z0, z1 in runs:
        for a, b, L, d, n in edges(ring):
            if cut and on_cut(a) and on_cut(b) or L < 5.0:
                continue
            k = max(2, round((L - 1.6) / pitch))   # a pier at least in the middle: no window wider than one bay
            for j in range(1, k):   # the end ones are the quoins
                u = .8 + (L - 1.6) * j / k
                obox(m, a[0] + d[0] * u - n[0] * .15, a[1] + d[1] * u - n[1] * .15, min(half, (L - 1.6) / k / 2 - .55), .17, z0, z1,
                     math.atan2(d[1], d[0]), col)
        corners(m, ring, z0, z1, .75, .4, "lh-stone", .03, True, on_cut if cut else None)
    return z


def pavilion(m, cx, cy, h, top, base):
    """A French pavilion roof: a steep truncated pyramid, a dormer on each face, cresting."""
    c, s = math.cos(AXIS), math.sin(AXIS)
    sq = lambda r, z: [(cx + u * c - v * s, cy + u * s + v * c, z) for u, v in ((-r, -r), (r, -r), (r, r), (-r, r))]
    solid(m, [sq(h, base + .05), sq(h - 1.6, top - .45)], "lh-slate")
    obox(m, cx, cy, h - 1.5, h - 1.5, top - .5, top, AXIS, "lh-slate")   # the cresting's kerb
    z = base
    for k in range(4):   # a dormer on each face, its front on the roof's foot (the slope is steep)
        a = AXIS + k * math.pi / 2
        ex, ey = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
        ox, oy = cx + ex * (h - .6), cy + ey * (h - .6)
        obox(m, ox, oy, .75, .6, z + 1.0, z + 4.2, a, "lh-stone")
        obox(m, ox + ex * .61, oy + ey * .61, .45, .03, z + 2.3, z + 3.8, a, "lh-glass")
        sheen(m, len(m.finishes) - 6, GLASS)
        obox(m, ox, oy, .85, .7, z + 4.2, z + 4.5, a, "lh-stone")


def mansard(m, G):
    top = offset(ROOF, -3.5)
    solid(m, [[(x, y, G + CORNICE - .02) for x, y in ROOF], [(x, y, G + MANSARD) for x, y in top]], "lh-slate")
    prism(m, offset(ROOF, -3.6), G + MANSARD - .05, G + MANSARD + .35, "lh-slate")
    c, s = math.cos(AXIS), math.sin(AXIS)
    clear = lambda x, y: all(max(abs((x - px) * c + (y - py) * s), abs(-(x - px) * s + (y - py) * c)) > h + 1.2
                             for (px, py), h, _ in PAVILIONS)
    for a, b, L, d, n in edges(ROOF):   # dormers, their fronts 0.5 m in from the mansard's foot
        k = int((L - 2.0) // 3.4)
        for j in range(k):
            u = 1.0 + (L - 2.0) * (j + .5) / k
            x, y = a[0] + d[0] * u - n[0] * 1.1, a[1] + d[1] * u - n[1] * 1.1
            if not clear(x, y):
                continue
            ang = math.atan2(d[1], d[0])
            obox(m, x, y, .7, .6, G + CORNICE + .3, G + CORNICE + 3.4, ang, "lh-stone")
            obox(m, x + n[0] * .58, y + n[1] * .58, .42, .03, G + CORNICE + 1.9, G + CORNICE + 3.0, ang, "lh-glass")
            sheen(m, len(m.finishes) - 6, GLASS)
            obox(m, x, y, .8, .7, G + CORNICE + 3.4, G + CORNICE + 3.7, ang, "lh-stone")
    for a, b, L, d, n in edges(top):   # the chimney stacks, on the mansard's top
        if L > 9 and clear((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
            for u in (L / 2 - 2.0, L / 2 + 2.0):
                obox(m, a[0] + d[0] * u - n[0] * 1.2, a[1] + d[1] * u - n[1] * 1.2, .55, .9, G + MANSARD - .1, G + MANSARD + 4.2,
                     math.atan2(d[1], d[0]), "lh-brick")


def low(m, ring, G, b, levels, parapet, cut=True):
    z = storeys(m, ring, G + b, levels, 3.4, .85, cut)
    prism(m, offset(ring, .12), z - .05, G + parapet, "lh-stone")


def the_langham(p):
    m = KitMesh()
    G, foot = p["ground"], p["ground_min"] - .3
    prism(m, offset([tuple(v) for v in p["outline"]], .05), foot, G + .9, "lh-shade")   # the basement's stone plinth
    stone, brick = "lh-stone", "lh-brick"
    z = storeys(m, MAIN, G + .88, [(6.5, .9, 1.4, stone), (5.2, .9, 1.3, stone), (5.0, 1.0, 1.3, brick), (4.6, 1.0, 1.2, brick),
                                   (4.32, 1.0, 1.1, brick)], 3.4, .85, False)
    prism(m, offset(MAIN, .35), z - .05, G + CORNICE, stone)   # the heavy cornice
    mansard(m, G)
    for (cx, cy), h, top in PAVILIONS:
        pavilion(m, cx, cy, h, G + top, G + CORNICE)
    low(m, EASTLOW, G, .895, [(6.5, .9, 1.4, stone), (5.3, .9, 1.3, stone)], 13.9)
    low(m, SE, G, .885, [(5.6, .9, 1.3, stone), (4.4, 1.0, 1.2, brick), (4.4, 1.0, 1.2, brick), (4.4, 1.0, 1.2, brick),
                         (4.4, 1.0, 1.2, brick), (4.4, 1.0, 1.2, brick)], 29.2)
    low(m, ANNEX, G, .89, [(5.2, .9, 1.3, stone), (4.4, 1.0, 1.2, brick), (4.3, 1.0, 1.2, brick), (4.3, 1.0, 1.2, brick)], 20.0)
    return m


MODELS = {"the-langham": the_langham}

if __name__ == "__main__":
    run(MODELS, FINISH)
