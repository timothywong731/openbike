"""20 Fenchurch Street, the "Walkie-Talkie" (Rafael Vinoly, 2009-14; not listed), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_20_fenchurch_street.py

The plan is the OSM outline (way 201247295, lm162_city_survey.json; the survey frame's +y runs south): convex east and west sides,
straight north and south ends, 63 m north to south. The EA LiDAR DSM over it is the top floors' plan and the Sky Garden's roof: 145 m
over the ground at the south end rising to 160 m at the north (177.2 m OD). The section is stylised from look-only Commons photographs:
the east and west faces stand upright, the north and south faces lean out as the tower rises (the floors grow from two thirds of the top
floor's depth at the street, curving out to the full plan at the top), and the top three storeys are the Sky Garden's glass enclosure
under its curved roof, highest at the north. Floor bands every 4 m, light vertical fins on the north and south faces. Every floor stays
within the outline; the street floors are set in, never out.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import face, run

NAME = "20-fenchurch-street"
FINISH = {"wt-glass": "6f8796", "wt-band": "c6c9cd", "wt-fin": "d9dadb", "wt-garden": "a2b8c1", "wt-frame": "4b5661",
          "wt-lobby": "3d4751"}
INSCRIPTIONS = {}

TOP_FLOOR = 140.0        # the offices' top, over the ground: the Sky Garden above it
SOUTH, NORTH = 145.0, 160.0   # the Sky Garden roof at the south and north ends (DSM)
FLOOR, BAY = 4.0, 4.5
BASE_SHARE = .66         # the street floor's depth, a share of the top floor's (stylised)
ROWS = 14


def flare(h):
    """The floor's depth north to south as a share of the top floor's: curving out as the tower rises."""
    return BASE_SHARE + (1 - BASE_SHARE) * min(1.0, max(0.0, h) / TOP_FLOOR) ** 1.7


def cut(outline, y):
    """The outline's west and east x at a row y (the outline is convex enough: its extreme crossings)."""
    xs = []
    for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
        if (y1 - y) * (y2 - y) <= 0 and y1 != y2:
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return min(xs), max(xs)


def build(p):
    from city_landmarks import rod
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    o = p["outline"]
    # the plan resampled in rows across the tower, inside the outline's slanted ends
    y0 = max(min(y for x, y in o if x > 0), min(y for x, y in o if x < 0)) + .3
    y1 = min(max(y for x, y in o if x > 0), max(y for x, y in o if x < 0)) - .3
    ys = [y0 + (y1 - y0) * k / ROWS for k in range(ROWS + 1)]
    rows = [(y, *cut(o, y)) for y in ys]
    plan = [(a, y) for y, a, b in rows][::-1] + [(b, y) for y, a, b in rows]   # anticlockwise in the frame
    if sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(plan, plan[1:] + plan[:1])) < 0:
        plan = plan[::-1]
    yc = (y0 + y1) / 2

    def at(q, h):
        return (q[0], yc + (q[1] - yc) * flare(h), g + h)

    # the walls: floors of glass with a band at the slab, the fins on the north and south faces
    heights = [base - g] + [FLOOR * k for k in range(1, int(TOP_FLOOR / FLOOR) + 1)]
    for a, b in zip(plan, plan[1:] + plan[:1]):
        L = math.dist(a, b)
        n = (b[1] - a[1], -(b[0] - a[0]))
        n = (n[0] / L, n[1] / L, 0)
        fins = abs(n[1]) > .6
        cols = max(1, round(L / BAY))
        for c in range(cols):
            qa = (a[0] + (b[0] - a[0]) * c / cols, a[1] + (b[1] - a[1]) * c / cols)
            qb = (a[0] + (b[0] - a[0]) * (c + 1) / cols, a[1] + (b[1] - a[1]) * (c + 1) / cols)
            qf = (qa[0] + (qb[0] - qa[0]) * .1, qa[1] + (qb[1] - qa[1]) * .1) if fins else qa
            for h0, h1 in zip(heights, heights[1:]):
                hb = h0 + .55 if h0 > 0 else 4.0                 # the street floor: a dark lobby to 4 m
                face(m, [at(qa, h0), at(qb, h0), at(qb, hb), at(qa, hb)], n, "wt-band" if h0 > 0 else "wt-lobby", h0 <= 0)
                if hb < h1:
                    face(m, [at(qf, hb), at(qb, hb), at(qb, h1), at(qf, h1)], n, "wt-glass", True)
                    if fins:
                        face(m, [at(qa, hb), at(qf, hb), at(qf, h1), at(qa, h1)], n, "wt-fin")
    face(m, [at(q, heights[0]) for q in plan], (0, 0, -1), "wt-lobby")

    # the Sky Garden: glass walls from the top floor up to the curved roof, highest at the north (-y), the roof in glass strips
    def roof(y):
        t = (y - y0) / (y1 - y0)            # 0 north, 1 south
        return SOUTH + (NORTH - SOUTH) * (1 - t * t)
    top = TOP_FLOOR
    west = [(a, y) for y, a, b in rows]
    east = [(b, y) for y, a, b in rows]
    for side, sgn in ((west, -1), (east, 1)):
        for qa, qb in zip(side, side[1:]):
            face(m, [(*qa, g + top), (*qb, g + top), (*qb, g + roof(qb[1])), (*qa, g + roof(qa[1]))], (sgn, 0, 0), "wt-garden", True)
    for k, sgn in ((0, -1), (-1, 1)):    # the north and south glass ends
        y, a, b = rows[k]
        face(m, [(a, y, g + top), (b, y, g + top), (b, y, g + roof(y)), (a, y, g + roof(y))], (0, sgn, 0), "wt-garden", True)
    for (ya, aa, ba), (yb, ab, bb) in zip(rows, rows[1:]):
        face(m, [(aa, ya, g + roof(ya)), (ba, ya, g + roof(ya)), (bb, yb, g + roof(yb)), (ab, yb, g + roof(yb))], (0, 0, 1),
             "wt-garden", True)
    for y, a, b in rows[1:-1]:           # the roof's ribs, and a frame round its eaves
        rod(m, (a + .3, y, g + roof(y) + .08), (b - .3, y, g + roof(y) + .08), .22, "wt-frame", 4)
    for (ya, aa, ba), (yb, ab, bb) in zip(rows, rows[1:]):
        for xa, xb in ((aa + .3, ab + .3), (ba - .3, bb - .3)):
            rod(m, (xa, ya, g + roof(ya) + .12), (xb, yb, g + roof(yb) + .12), .2, "wt-frame", 4)
    for side, sgn in ((west, -1), (east, 1)):   # the enclosure's mullions
        for x, y in side[1:-1]:
            rod(m, (x - sgn * .05, y, g + top + .1), (x - sgn * .05, y, g + roof(y) - .1), .16, "wt-frame", 4)
    for k in (0, -1):
        y, a, b = rows[k]
        cols = round((b - a) / BAY)
        for c in range(1, cols):
            x = a + (b - a) * c / cols
            yy = y + (.05 if k == 0 else -.05)
            rod(m, (x, yy, g + top + .1), (x, yy, g + roof(y) - .1), .16, "wt-frame", 4)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
