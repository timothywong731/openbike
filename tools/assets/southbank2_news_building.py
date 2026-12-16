"""The News Building, 1 London Bridge Street (Renzo Piano Building Workshop with Adamson Associates, completed 2013, opened 2014;
17 storeys; not listed): a glass office slab whose curved river front is screened by dense pale vertical fins, over a recessed glazed
ground floor on round columns.

python tools/assets/build_assets.py southbank2_news_building

Survey (lm164_southbank2_survey.json, OSM way 171614694; the frame is x east, y north from the site). EA LiDAR DSM on 3, 2, 1 and 0.5 m
grids; the ground is 4.3-5.0 m OD (DTM), flat. Three masses:
- the main slab's flat roof at 82.4 m OD over the outline's north and east, its south-west face a line from (-39.6, 22) to
  (-5.5, -14.6), a small notch at x 0, then on to (17.6, -28.5), its south face along y -28.5;
- a lower wing at 61.7 m along the outline's south-west and south sides (a band 6-12 m deep), with a glazed screen on its outer edge
  at 64 (the DSM's ridge of 64 cells there);
- the north-west block at 58 m beyond the wing.
The DSM top, 85.9 m, is a roof plant strip about 3.5 m wide that runs diagonally across the slab's roof from (-19, 14) to (-1, -9) at
85-85.9 m, well inside the outline and 3.5 m over the roof, so it is roof plant and not the Shard or Shard Place leaking into the
sample (they stand outside the outline, and the Shard would read hundreds of metres higher). The storeys (an 8.7 m double-height
ground floor, then 4.34 m floors), the fin pitch (0.75 m on the curved north and north-east faces), the slim mullions on the other faces and the colours
are stylised (content/landmarks/SOURCES.md). No lettering: the occupiers' names, mastheads and logos are left out.

Lane rule: everything stands on or inside the OSM outline. The fins and floor bands reach the outline itself; the ground floor's
glazing is set 1.5 m in from the outline simplified to 1 m behind round columns 0.8 m in.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack

NAME = "news-building"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"nb-glass": "3a4a58", "nb-fin": "e2ddd3", "nb-band": "cfcac0", "nb-mullion": "b5b0a7", "nb-soffit": "a8a197",
           "nb-column": "d4cec3", "nb-roof": "9c958b", "nb-plant": "aca598"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
GLASS, FIN, BAND, MULLION = ("nb-glass", True), ("nb-fin", False), ("nb-band", False), ("nb-mullion", False)
SOFFIT, COLUMN, ROOF, PLANT = ("nb-soffit", False), ("nb-column", False), ("nb-roof", False), ("nb-plant", False)
FIRST, STOREY = 13.0, 4.34   # the first upper floor over the double-height ground floor, and the floor-to-floor height, m OD / m

OUTLINE = SURVEY[NAME]["outline"]
# (ring in x, y CCW; roof m OD; band nudge): the main slab, the south-west/south wing, the north-west block. The wing's inner side runs
# 0.9 m inside the slab, the block's east side 0.4 m inside the wing, so their inner walls are hidden.
MAIN = [(-5.5, -14.6), (-1.2, -13.2), (2.6, -16.3), (17.6, -28.5), (36.97, -28.6), (40.02, -7.15), (37.47, -6.77), (36.95, -3.68),
        (38.71, -1.37), (24.62, 10.85), (25.93, 14.46), (12.97, 19.9), (2.08, 23.77), (-7.35, 26.06), (-23.63, 28.27),
        (-34.26, 28.79), (-34.22, 26.23), (-36.61, 23.31), (-38.9, 25.16), (-39.6, 22.0)]
WING = [(-46.87, 10.12), (-14.03, -14.45), (-12.88, -12.93), (14.8, -35.2), (16.34, -32.98), (31.97, -35.77), (33.06, -28.71),
        (36.87, -29.27), (36.95, -27.7), (17.9, -27.6), (2.8, -15.3), (-1.3, -12.3), (-5.4, -13.7), (-38.8, 22.6), (-40.8, 23.6),
        (-44.82, 12.92)]
NORTHWEST = [(-50.65, 17.73), (-45.77, 13.7), (-44.2, 13.7), (-40.2, 23.6), (-39.3, 25.4), (-42.53, 28.1)]
WING_TOP = 61.7
BLOCKS = ((MAIN, 82.4, 0.0), (WING, WING_TOP, .017), (NORTHWEST, 58.0, .031))
SCREEN = 64.0   # the wing's glazed edge screen (DSM 64 along its outer edge)
# the roof plant strip (DSM 85-85.9): its centre line's ends, half width, top
PLANT_RUN = (((-18.8, 13.6), (-9.6, 2.2)), ((-7.2, -1.0), (-0.8, -8.8)))
PLANT_HALF, PLANT_TOP = 1.75, 85.8


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours (the OSM ring's jogs)."""
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def box(m, pts, z0, z1, finish, cap=None):
    stack(m, [at(pts, z0), at(pts, z1)], [finish], cap or finish, cap or finish)


def on_outline(a, b):
    """Whether edge a-b lies along the OSM outline (its midpoint within 0.1 m of an outline edge): an outside face."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    for p, q in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        t = max(0, min(1, ((mx - p[0]) * dx + (my - p[1]) * dy) / (dx * dx + dy * dy)))
        if math.hypot(mx - p[0] - t * dx, my - p[1] - t * dy) < .1:
            return True
    return False


def edges(ring):
    """Each edge as (a, b, length, unit direction, unit inward normal)."""
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        yield a, b, length, d, (-d[1], d[0])


def ribs(m, ring, pitch, width, w0, w1, z0, z1, finish, keep):
    """Thin vertical boxes on the ring's edges that keep(a, b, inward) passes: pitch apart, none within 0.6 m of a corner, from w0 to
    w1 inside the edge."""
    for a, b, length, d, inward in edges(ring):
        if not keep(a, b, inward) or length < 1.5:
            continue
        n = max(1, int((length - 1.2) // pitch) + 1)
        for k in range(n):
            c = length / 2 + (k - (n - 1) / 2) * pitch
            p = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
            box(m, [p(c - width / 2, w0), p(c + width / 2, w0), p(c + width / 2, w1), p(c - width / 2, w1)], z0, z1, finish)


STEP = iter(.003 * i for i in range(1000))   # each column's foot and head a few mm apart: no two coplanar where they meet


def column(m, c, z0, z1, r=.45):
    e = next(STEP)
    z0, z1 = z0 - e, z1 + e
    box(m, [(c[0] + r * math.cos(k * math.pi / 4 + math.pi / 8), c[1] + r * math.sin(k * math.pi / 4 + math.pi / 8)) for k in range(8)],
        z0, z1, COLUMN)


def north(a, b, inward):
    return -inward[1] > .3   # the outward normal faces north: the curved river front and its north-east return


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    outline = simplify([tuple(q) for q in OUTLINE], 1.0)
    for ring in (MAIN, WING, NORTHWEST, outline):
        assert area(ring) > 0
    # The ground floor: glazing set 1.5 m in, round columns 0.8 m in along the outline and at its convex corners.
    stack(m, [at(offset(outline, 1.5), foot), at(offset(outline, 1.5), FIRST + .05)], [GLASS], GLASS, SOFFIT)
    inner = offset(outline, .8)
    for i, q in enumerate(outline):
        a, b = outline[i - 1], outline[(i + 1) % len(outline)]
        if (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0]) > 0:
            column(m, inner[i], foot + .02, FIRST - .25)
    for a, b, length, d, inward in edges(outline):
        n = int((length - 3.0) // 7.2)
        for k in range(n):
            u = length / 2 + (k - (n - 1) / 2) * 7.2
            column(m, (a[0] + d[0] * u + inward[0] * .8, a[1] + d[1] * u + inward[1] * .8), foot + .03, FIRST - .25)
    # The upper floors: a glass body 0.5 m in, a pale floor band at each storey, the top fascia, fins or mullions.
    for k, (ring, roof, nudge) in enumerate(BLOCKS):
        body, band = offset(ring, .5), offset(ring, .15)
        stack(m, [at(body, FIRST - .4 - .013 * k), at(body, roof - .3)], [GLASS], SOFFIT, ROOF)
        z = FIRST + nudge
        while z < roof - 2.0:
            stack(m, [at(band, z - .35), at(band, z)], [BAND], SOFFIT, BAND)
            z += STOREY
        stack(m, [at(band, roof - 1.0 + nudge), at(band, roof)], [BAND], BAND, ROOF)
        if ring is MAIN:
            ribs(m, ring, .75, .2, .02, .6, FIRST - .3, roof + .6, FIN, lambda a, b, n: north(a, b, n))
            ribs(m, ring, 1.5, .1, .05, .4, FIRST - .2, roof - .5, MULLION, lambda a, b, n: not north(a, b, n) and on_outline(a, b))
            ribs(m, ring, 1.5, .1, .05, .4, WING_TOP - .7, roof - .5, MULLION, lambda a, b, n: not north(a, b, n) and not on_outline(a, b))
        else:
            ribs(m, ring, 1.5, .1, .05, .4, FIRST - .2 + nudge, roof - .5, MULLION, lambda a, b, n: on_outline(a, b))
    # The wing's glazed edge screen on its outer edges, 0.25 m thick, from its roof to 64 m.
    for k, (a, b, length, d, inward) in enumerate(edges(WING)):   # each its own foot and head: no coplanar caps where two meet
        if not on_outline(a, b) or length < 1.0:
            continue
        p_ = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
        box(m, [p_(.3, .22), p_(length - .3, .22), p_(length - .3, .47), p_(.3, .47)], 61.6 - .007 * k, SCREEN + .007 * k, GLASS)
    # The roof plant strip.
    for (x0, y0), (x1, y1) in PLANT_RUN:
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length * PLANT_HALF, (x1 - x0) / length * PLANT_HALF
        box(m, [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], 82.3, PLANT_TOP, PLANT, ROOF)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
