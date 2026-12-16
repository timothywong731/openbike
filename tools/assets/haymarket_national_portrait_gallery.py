"""The National Portrait Gallery, St Martin's Place (Ewan Christian and J K Colling, 1890-95; the Duveen wing on Orange Street, 1933;
Historic England 1066285, grade I; OSM way 59161723).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/haymarket_national_portrait_gallery.py

Christian's freely composed Italian Renaissance gallery in Portland stone, behind the National Gallery (whose model stands on its own
outline beside this one; nothing here crosses into it). The St Martin's Place front: a rusticated ground floor with square-headed
windows, an upper floor of paired windows under round arches, string courses, a cornice and a deep parapet; at its south end the
entrance in a lower pedimented block on the stepped corner, and the bowed end of the south wing with its pilasters. Behind, the top-lit
galleries' glazed roofs. The taller, plainer 1933 wing runs west along Orange Street.

Built in the survey frame (x east, y north, metres from the site; z metres OD) on OSM's outline simplified to 0.8 m, the walls 30 cm
inside it. Heights from the EA 1 m LiDAR: the ground 14.1-15.7 m OD on St Martin's Place and Charing Cross Road, 15.9-16.4 on Orange
Street, 11.5 in the passage along the National Gallery; the St Martin's Place front's parapet 29-30; the Orange Street wing and the
galleries' roofs 34-37, the top-lights to 39.4. Bay sizes, the arches and the lanterns are stylised, after the list entry's
description. No lettering, no busts.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _haymarket_kit import GLASS, course, door, feat, grow, guard, plinth, rakes, rect, run, window   # noqa: E402
from city_landmarks import clip   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "national-portrait-gallery"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"np-stone": "dccfb6", "np-shade": "c7baa1", "np-trim": "e6dbc6", "np-lead": "a7a4ad"}
STONE, SHADE, TRIM, LEAD = FINISH
WEST = 19.5                    # the 1933 wing and the Orange Street ranges stand west of this, to 35 m OD
LOW, HIGH = 28.4, 34.4         # the cornices of the front ranges and of the west wing


def simplified(outline):
    """OSM's outline simplified to 0.8 m (Douglas-Peucker, as shapely's simplify; no shapely in Blender's Python)."""
    def dp(pts):
        a, b = pts[0], pts[-1]
        L = math.dist(a, b) or 1e-9
        d = [abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / L for q in pts[1:-1]]
        if not d or max(d) <= .8:
            return [a, b]
        k = d.index(max(d)) + 1
        return dp(pts[:k + 1])[:-1] + dp(pts[k:])
    pts = [tuple(q) for q in outline]
    k = max(range(len(pts)), key=lambda i: math.dist(pts[0], pts[i]))
    return dp(pts[:k + 1])[:-1] + dp(pts[k:] + [pts[0]])[:-1]


def ground(mx, my):
    """The pavement under a street edge (the LiDAR's DTM): St Martin's Place rises north towards Charing Cross Road."""
    return 14.4 + max(0.0, (my + 20) * .04) if mx > WEST else 16.1


def ridge(m, a, b, w, z0, h, color, sheen=False):
    """A pitched top-light along a -> b (plan), w either side of its axis, its ridge h over z0."""
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    o = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    L = math.dist(a, b)
    feat(m, o, ang, [(-w, z0), (w, z0), (0, z0 + h)], -L / 2, L / 2, color, sheen)


def front(m, p0, p1, g, top):
    """One street edge (counter-clockwise p0 -> p1): the rusticated ground floor and its windows, the string course, the upper
    floor's paired windows under round arches (the front ranges) or its few plain windows (the 1933 wing)."""
    L = math.dist(p0, p1)
    ang = math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])
    o = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    for k in range(4):
        z = g + .55 + 1.05 * k
        feat(m, o, ang, rect(-L / 2 + .05, L / 2 - .05, z, z + .07), -.05, .03 + .005 * k, SHADE)   # the rustication's joints
    feat(m, o, ang, rect(-L / 2 + .02, L / 2 - .02, g + 4.9, g + 5.35), -.05, .18, TRIM)
    if L < 4.5:
        return
    n = max(1, int((L - 1.0) / 3.6))                     # bays: centred, at least 3.6 m apart, clear of the corners
    for i in range(n):
        a = -L / 2 + L * (i + .5) / n
        q = (o[0] - a * math.sin(ang), o[1] + a * math.cos(ang))
        window(m, q, ang, 1.3, g + 1.1, g + 3.9, "square", TRIM, fw=.13)
        if top == LOW:
            window(m, q, ang, 2.3, g + 6.6, g + 11.6, "round", TRIM, fw=.2, lights=2)
        elif i % 2 == n % 2 - 1 or n == 1:
            window(m, q, ang, 1.4, g + 7.2, g + 10.2, "square", TRIM, fw=.14)
    if top == LOW:
        feat(m, o, ang, rect(-L / 2 + .02, L / 2 - .02, g + 6.05, g + 6.35), -.05, .12, TRIM)


def build(p):
    m = KitMesh()
    ring = simplified(p["outline"])
    walls = grow(ring, -.3)
    west = clip(walls, lambda q: WEST - q[0])
    plinth(m, ring, p["ground_min"] - .3, 14.05, SHADE)
    plinth(m, walls, 14.0, LOW + .02, STONE)
    plinth(m, west, LOW, HIGH + .02, STONE)
    # the cornices and parapets: the front ranges' right round, then the west wing's
    course(m, walls, LOW - .02, 28.9, .3, TRIM)
    course(m, walls, 28.85, 29.9, .05, STONE)
    course(m, walls, 29.85, 30.15, .12, TRIM)
    course(m, west, HIGH - .02, 34.9, .28, TRIM)
    course(m, west, 34.85, 35.5, .06, STONE)
    # the street fronts: St Martin's Place and Charing Cross Road (normal east), Orange Street (normal north)
    for p0, p1 in zip(walls, walls[1:] + walls[:1]):
        L = math.dist(p0, p1)
        nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        if L > 2.5 and (nx > .5 or ny > .5) and math.dist((mx, my), (46.3, -19.1)) > 1.5:   # not the entrance's edge
            front(m, p0, p1, ground(mx, my), LOW if mx > WEST else HIGH)
    # the entrance: a lower pedimented block with an arched doorway in the stepped corner
    a, b = (47.6, -22.69), (45.57, -15.42)
    ang = math.atan2(-(b[0] - a[0]), b[1] - a[1])
    o = ((a[0] + b[0]) / 2 - .3 * math.cos(ang), (a[1] + b[1]) / 2 - .3 * math.sin(ang))
    feat(m, o, ang, rect(-3.2, 3.2, 14.02, 22.4), -.8, .15, TRIM)
    door(m, (o[0] + .15 * math.cos(ang), o[1] + .15 * math.sin(ang)), ang, 2.0, 14.55, 19.6, "round", STONE)
    feat(m, o, ang, rect(-3.4, 3.4, 22.35, 22.9), -.8, .27, TRIM)
    feat(m, o, ang, [(-3.2, 22.86), (3.2, 22.86), (0, 24.4)], -.75, .12, STONE)
    rakes(m, o, ang, 3.2, 22.9, 24.4, -.7, .27, TRIM, w=.3)
    # the south wing's bowed end: pilasters
    for a, b in (((51.32, -34.76), (54.52, -29.47)), ((54.52, -29.47), (53.55, -25.56))):
        ang = math.atan2(-(b[0] - a[0]), b[1] - a[1])
        for t in (.1, .9):
            q = (a[0] + t * (b[0] - a[0]) - .3 * math.cos(ang), a[1] + t * (b[1] - a[1]) - .3 * math.sin(ang))
            feat(m, q, ang, rect(-.3, .3, 20.8, LOW - .05), -.05, .24, TRIM)
    # the galleries' top-lights: along the St Martin's Place range, and along the Orange Street wing
    ridge(m, (48.0, -35.0), (40.8, -4.5), 2.4, 30.1, 2.4, GLASS, True)
    ridge(m, (-45.0, 1.0), (12.0, 8.0), 3.0, 35.45, 3.4, GLASS, True)
    ridge(m, (20.5, 12.0), (35.0, 3.5), 2.0, 30.1, 2.2, GLASS, True)
    guard(m, p, 14.3)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
