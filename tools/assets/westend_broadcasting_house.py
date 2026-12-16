"""Broadcasting House, Portland Place (G. Val Myer with M. T. Tudsbery and Raymond McGrath, 1932; Grade II*, Historic England list
entry 1265570), with the 2005 east wing, the 2013 rear wing round the piazza and the lower block to the east, all of them one OSM
way (10811256), from lm162_westend_survey.json and look-only photographs (Wikimedia Commons). Original geometry; sources in
content/landmarks/SOURCES.md.

The OSM outline is cut into four parts by lines at x 8 and 33 m and y -9 m (survey frame: x east, y north of the site), where the
DSM's roof heights change:
- the 1932 building (OLD): the wedge from Portland Place to the piazza, its rounded ship's-prow end facing All Souls. Nine
  storeys, 34 m (Wikipedia's "Broadcasting House"; the DSM 34-35 m over the Portland Place range): Portland stone, a tall ground
  floor, a regular grid of windows, the two top storeys set back; on the piazza side the floors step back from the fourth floor up,
  where light rights cut the roof back (Wikipedia; the DSM falls to 30-31 m there). The mast stands on its roof near the prow; the
  LiDAR does not see it, so it is held within 1.5 m of the DSM top (68.45 m OD);
- the 2005 east wing (EAST), stone-framed and the same height (DSM 34-35 m), its top storey set back;
- the 2013 rear wing (NORTH), joining both round the piazza's curved glass end (DSM 40.5 m flat roof), glass behind stone fins;
- the lower block east of x 33 (LOW, DSM 19-22 m), plain.
No lettering or logos. Prospero and Ariel over the entrance and the bas-reliefs are left out. Storey heights, window pitches and the
setbacks' depths are stylised, not measured.

Every wall stands on the OSM outline; string courses stand 0.04 m proud. Portland Place's lanes are more than 8 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import KitMesh, corners, edges, lathe, obox, offset, prism, run, sheen  # noqa: E402
from city_landmarks import clip  # noqa: E402

FINISH = {"bh-stone": "d8cdb7", "bh-shade": "c2b6a0", "bh-glass": "33414e", "bh-fin": "cfc4ae", "bh-roof": "a9a7ae",
          "bh-mast": "aeb0b2", "bh-low": "c9b9a0"}
GLASS = {"bh-glass"}
INSCRIPTIONS = {}   # no lettering: the operator's name and arms are left out
# the four parts (CCW rings, survey frame), cut at x 8 and 33 m and y -9 m
OLD = [(-7.34, -11.81), (-7.21, -9.0), (-41.14, -9.0), (-34.55, -31.96), (-29.11, -43.43), (-13.36, -64.66), (-6.42, -67.72),
       (-0.56, -67.7), (1.78, -67.23), (5.33, -63.01), (6.54, -59.73), (6.17, -55.44)]
EAST = [(32.45, -46.44), (33.0, -46.26), (33.0, -9.0), (10.45, -9.0), (24.49, -43.79), (28.8, -46.14)]
NORTH = [(9.88, -7.6), (10.45, -9.0), (33.0, -9.0), (33.0, 9.55), (30.81, 16.93), (32.89, 17.17), (19.43, 61.12), (-54.74, 38.43),
         (-41.14, -9.0), (-7.21, -9.0), (-7.12, -7.14), (-3.58, -3.01), (0.36, -1.9), (2.77, -2.03), (4.9, -2.61), (8.34, -5.4)]
LOW = [(39.35, -11.85), (33.0, 9.55), (33.0, -46.26), (65.12, -35.79), (60.54, -18.38), (65.31, -16.98), (59.6, -13.32), (61.71, -5.33)]
PIAZZA = 11          # OLD's edge facing the piazza: its floors step back from the fourth up
MAST = (-16.0, -40.0)   # on the 1932 roof, behind the prow


def ring_solid(m, pts, z0, z1, color, glass=False):
    first = len(m.finishes)
    prism(m, pts, z0, z1, color)
    if glass:
        sheen(m, first, GLASS)


def floor(m, ring, outer, z0, h, sill, pitch, half, stone, ledge=.04, corner=True):
    """One storey on a CCW ring: a spandrel to the sill, glass behind piers on the edges outer(a, b, n) picks (outer None: no
    piers, they run through several storeys), a string course at the head."""
    ring_solid(m, ring, z0 - .01, z0 + sill, stone)
    ring_solid(m, offset(ring, -.3), z0 + sill - .02, z0 + h - .02, "bh-glass", True)
    if outer:
        piers(m, ring, outer, z0 + sill - .03, z0 + h - .04, pitch, half, stone, corner)
    ring_solid(m, offset(ring, ledge), z0 + h - .05, z0 + h + .02, stone)


def piers(m, ring, outer, z0, z1, pitch, half, stone, corner=True):
    for a, b, L, d, n in edges(ring):
        if not outer(a, b, n) or L < 2 * half + 1.2:
            continue
        k = max(1, int((L - 1.2) // pitch))
        for j in range(k):
            u = .6 + (L - 1.2) * (j + .5) / k
            obox(m, a[0] + d[0] * u - n[0] * .15, a[1] + d[1] * u - n[1] * .15, half, .17, z0, z1, math.atan2(d[1], d[0]), stone)
    if corner:
        corners(m, ring, z0, z1, .7, .38, stone, .02, True, on_cut)   # depth != (c - proud) / 2: at right angles that triangle would be flat   # 2 cm proud: never on the spandrels' plane


def on_cut(v):
    """A vertex on one of the cut lines between the parts, where two parts' corner piers would meet."""
    return abs(v[1] + 9.0) < 4.0 or abs(v[0] - 33.0) < 4.0 or abs(v[0] - 8.0) < 4.0 and v[1] > -50


def cuts(*lines):
    """outer(a, b, n): False for an edge on one of the internal cut lines, ("x", value) or ("y", value), moved in by setbacks."""
    def outer(a, b, n):
        for axis, v in lines:
            k = 0 if axis == "x" else 1
            if abs(abs(n[k]) - 1) < 1e-3 and abs(a[k] - b[k]) < 1e-3 and abs(a[k] - v) < 6.0:
                return False
        return True
    return outer


def old_building(m, G):
    outer = cuts(("y", -9.0))
    a, b = OLD[PIAZZA], OLD[0]
    L = math.dist(a, b)
    n = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)
    floor(m, OLD, outer, G + .88, 4.0, .4, 2.9, .55, "bh-stone", .08)   # the tall ground floor
    z = G + 4.9
    side = lambda step: (lambda q: -((q[0] - a[0]) * n[0] + (q[1] - a[1]) * n[1]) - step)
    piazza = lambda e, f, k: abs(k[0] * n[0] + k[1] * n[1] - 1) < 1e-3
    for s in range(1, 9):   # nine storeys over the ground: the last two set back, the piazza side stepping back from the fourth
        back, step = {7: 1.6, 8: 3.4}.get(s, 0.0), 1.3 * max(0, s - 3)
        ring = clip(offset(OLD, -back), side(step))
        h = 3.3 if s < 7 else 3.2
        # piers run up storeys 1-6 on the street fronts; the piazza side's and the set-back storeys' are a storey high
        each = (lambda e, f, k: outer(e, f, k) and (s > 6 or piazza(e, f, k))) if s > 1 else None
        floor(m, ring, each or (lambda e, f, k: piazza(e, f, k)), z, h, 1.0, 2.9, .8, "bh-stone", .1 if s == 6 else .04, s > 6)
        z += h
    piers(m, OLD, lambda e, f, k: outer(e, f, k) and not piazza(e, f, k), G + 4.9 + .97, G + 4.9 + 6 * 3.3 - .04, 2.9, .8, "bh-stone")
    ring = clip(offset(OLD, -3.4), lambda q: -((q[0] - a[0]) * n[0] + (q[1] - a[1]) * n[1]) - 6.5)
    ring_solid(m, offset(ring, -.1), z - .02, z + .35, "bh-roof")
    # the mast: a lattice of four legs to a pole, with a yard
    mx, my = MAST
    obox(m, mx, my, 1.0, 1.0, z + .3, z + 1.1, 0, "bh-mast")
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        m.beam((mx + .8 * sx, my + .8 * sy, z + 1.0), (mx + .18 * sx, my + .18 * sy, z + 5.0), .07, "bh-mast", 4)
    lathe(m, mx, my, [(z + 4.8, .32, "bh-mast"), (z + 5.2, .2, "bh-mast"), (69.8, .08, "bh-mast")], 6)
    m.beam((mx - 1.4, my, z + 6.2), (mx + 1.4, my, z + 6.2), .06, "bh-mast", 4)
    return z


def wing(m, ring, outer, G, gf, top, storey, pitch, half, stone, back_top=0.0):
    """A later wing: a plinth, storeys to G + top, its top storey set back back_top."""
    z = G + .9 + gf
    n = max(2, round((G + top - z) / storey))
    h = (G + top - z) / n
    b = G + .88 + (gf - 4.0) * .1   # each part's ground floor from its own level: their faces meet at the cuts
    floor(m, ring, outer, b, G + .9 + gf - b + .02, gf - 3.8, pitch, half, stone)
    for s in range(n):
        floor(m, offset(ring, -back_top) if s == n - 1 else ring, outer if s == n - 1 else None, z, h, .9, pitch, half, stone)
        z += h
    piers(m, ring, outer, G + .9 + gf + .87, z - h - .04, pitch, half, stone)   # through every storey but the top
    ring_solid(m, offset(ring, -back_top - .4), z - .03, z + .3, "bh-roof")


def broadcasting_house(p):
    m = KitMesh()
    G, foot = p["ground"], p["ground_min"] - .3
    prism(m, offset([tuple(v) for v in p["outline"]], .05), foot, G + .9, "bh-shade")   # one plinth on the OSM outline
    top = old_building(m, G)
    wing(m, EAST, cuts(("x", 33.0), ("y", -9.0)), G, 4.1, 34.2, 3.3, 3.0, .7, "bh-stone", 1.5)
    wing(m, NORTH, cuts(("x", 33.0), ("y", -9.0)), G, 4.17, 40.3, 3.6, 2.2, .3, "bh-fin")
    wing(m, LOW, cuts(("x", 33.0)), G, 4.03, 20.5, 3.1, 3.0, .75, "bh-low")
    print(f"broadcasting-house: 1932 roof at {top:.2f} m OD")
    return m


MODELS = {"broadcasting-house": broadcasting_house}

if __name__ == "__main__":
    run(MODELS, FINISH)
