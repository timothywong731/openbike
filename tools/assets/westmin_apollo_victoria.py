"""The Apollo Victoria Theatre, Wilton Road (Ernest Wamsley Lewis with W. E. Trent, 1929-30, built as the New Victoria cinema; OSM
way 219800264). Historic England list entry 1066085, "New Victoria Theatre", grade II*.

python tools/assets/build_assets.py westmin_apollo_victoria

Survey (lm163_westmin_survey.json "apollo-victoria", run with --route chelsea-bridge-westminster). The OSM outline is a quadrilateral
turned about 61 degrees from the survey frame, so the model is built in the building's own axis frame (u along the long sides, from
the north-west end to the south-east end; v across, +v towards Vauxhall Bridge Road) and turned back. Its two long sides are the two
street fronts: Wilton Road runs 12 m off the -v side and Vauxhall Bridge Road 11 m off the +v side; the short ends meet taller
neighbours (an office block to the south-east, a retail block to the north-west), so they carry no front. EA LiDAR DTM: 4.4-4.7 m OD
along Wilton Road, 3.5-3.9 along Vauxhall Bridge Road (ground_min 3.45). EA LiDAR DSM, read on 1.5 m grids in the axis frame:
- the walls' parapets at 23.5-23.7 m OD all round;
- a raised roof over the auditorium, u -11..9, at 25-27.5;
- the stage end, u 13..23, at 24-27.9 (27.9 the highest reading inside the outline);
- the survey's DSM top (33.0) is the neighbouring blocks' walls read over the party lines at the short ends, not this building.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used): two near-identical art deco fronts, long and
low, rendered cream and scored with deep horizontal bands that wrap round rounded corners; a central stepped tower of vertical fins
crossed by the bands, with tall glazed slits between them; a shallow canopy over the entrance doors; ribbon windows over the canopy
line. Band count and pitch, the tower's steps and widths, the fin count, window and door sizes are stylised. No lettering or signs
(the canopy carries no name).

Lane rule: below 2.3 m every part stands inside the outline; above it the canopy and the tower's fins stand at most 0.35 m out of it,
and both streets run 11 m or more off the fronts.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westmin import GLASS, at, door, feat, rect, run, turn, window   # noqa: E402
from city_landmarks import box, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "apollo-victoria"
INSCRIPTIONS = {}
TOPS = {"apollo-victoria": (27.9, "EA LiDAR DSM inside the outline: the stage end's highest reading, 27.9 m OD (the survey's 33.0 is "
                                  "the neighbouring blocks' walls over the party lines)")}
FINISH = {"av-cream": "e9dcbc", "av-groove": "b3a181", "av-shade": "d2c2a1", "av-upper": "d8cbae", "av-dado": "9c9284"}
CREAM, GROOVE, SHADE, UPPER, DADO = FINISH
GW, GV = 4.45, 3.5                         # the ground along Wilton Road (-v) and Vauxhall Bridge Road (+v), m OD
R = 3.0                                    # the rounded corners' radius on the wall face
FACE = .35                                 # the wall face, in from the outline
PARAPET = 23.6
BANDS = [12.0 + 1.25 * k for k in range(9)]


def inset(poly, d):
    """A convex anticlockwise polygon with every edge moved d inwards."""
    n, lines = len(poly), []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L        # inward (left of the edge)
        lines.append(((x0 + nx * d, y0 + ny * d), ((x1 - x0) / L, (y1 - y0) / L)))
    out = []
    for i in range(n):
        (p, u), (q, w) = lines[i - 1], lines[i]
        den = u[0] * w[1] - u[1] * w[0]
        t = ((q[0] - p[0]) * w[1] - (q[1] - p[1]) * w[0]) / den
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def normal(core, i):
    """Edge i's outward unit normal."""
    (x0, y0), (x1, y1) = core[i], core[(i + 1) % len(core)]
    L = math.hypot(x1 - x0, y1 - y0)
    return (y1 - y0) / L, -(x1 - x0) / L


def rounded(core, r, segs=8):
    """The core polygon grown by r with round corners (its Minkowski sum with a circle)."""
    out = []
    for i, (x, y) in enumerate(core):
        a0, a1 = math.atan2(*reversed(normal(core, i - 1))), math.atan2(*reversed(normal(core, i)))
        if a1 < a0:
            a1 += math.tau
        out += [(x + r * math.cos(a0 + (a1 - a0) * k / segs), y + r * math.sin(a0 + (a1 - a0) * k / segs)) for k in range(segs + 1)]
    return out


def ring(m, core, r, z0, z1, color):
    solid(m, [at(rounded(core, r), z0), at(rounded(core, r), z1)], color)


def front(m, core, i, g):
    """One street front on core edge i (ground g): the dado, ground-floor windows, the entrance doors under a canopy, ribbon windows
    and the stepped tower of banded fins with glazed slits between them."""
    nx, ny = normal(core, i)
    ang = math.atan2(ny, nx)
    (x0, y0), (x1, y1) = core[i], core[(i + 1) % len(core)]
    o = ((x0 + x1) / 2 + nx * R, (y0 + y1) / 2 + ny * R)            # the wall face's midpoint
    half = math.hypot(x1 - x0, y1 - y0) / 2
    face = lambda n: (o[0] + nx * n, o[1] + ny * n)
    feat(m, o, ang, rect(-half, half, 3.1, g + .6), -.05, .2, DADO)
    # ground floor: shop and foyer windows on the flanks, the doors in the middle
    for k in range(int((half - 7.2) / 3.2)):
        for a in (7.8 + 3.2 * k, -7.8 - 3.2 * k):
            window(m, (face(.12)[0] - ny * a, face(.12)[1] + nx * a), ang, 2.0, g + 1.0, g + 3.6, "square", SHADE, fw=.16, proud=.1,
                   depth=.12, sill=False)
    for k in range(5):
        a = -5.6 + 2.8 * k
        door(m, (face(.12)[0] - ny * a, face(.12)[1] + nx * a), ang, 1.7, g, g + 3.3, "square", SHADE)
    feat(m, o, ang, rect(-11.0, 11.0, g + 4.3, g + 4.9), -.05, FACE + .3, SHADE)              # the canopy
    feat(m, o, ang, rect(-10.9, 10.9, g + 4.1, g + 4.32), -.07, FACE + .22, GROOVE)          # its soffit's edge
    # ribbon windows over the canopy line, along each flank
    for a0, a1 in ((-half + .6, -6.6), (6.6, half - .6)):
        for k in range(int((a1 - a0) / 2.4)):
            a = a0 + 1.2 + 2.4 * k
            window(m, (face(.12)[0] - ny * a, face(.12)[1] + nx * a), ang, 2.0, g + 5.7, g + 7.0, "square", SHADE, fw=.12,
                   proud=.08, depth=.1, sill=False)
    # the stepped tower: three steps, each prouder, higher and narrower than the last
    for k, (w, top, n1, n0) in enumerate(((5.8, 25.0, .30, -3.0), (4.2, 26.3, .40, -3.3), (2.6, 27.6, .48, -3.6))):
        feat(m, o, ang, rect(-w, w, g + 4.88 - .02 * k, top), n0, n1, CREAM if k != 1 else SHADE)
        feat(m, o, ang, rect(-w - .12, w + .12, top - .02, top + .2), n0 - .12, n1 + .11, GROOVE)    # its coping
    for j, (w0, w1, n) in enumerate(((4.19, 5.9, .30), (2.59, 4.3, .40))):                                         # the bands across the steps
        for z in BANDS:
            for s in (-1, 1):
                feat(m, o, ang, rect(min(s * w0, s * w1), max(s * w0, s * w1), z + .03 + .02 * j, z + .62 - .02 * j), n - .08, n + .14, CREAM)
    for a in (-1.95, -.65, .65, 1.95):                                                             # the fins and their bands
        feat(m, o, ang, rect(a - .14, a + .14, g + 5.3, 27.9), .3, .7, CREAM)
        for z in BANDS:
            feat(m, o, ang, rect(a - .2, a + .2, z + .1, z + .5), .26, .76, GROOVE)
    for a in (-1.3, 0, 1.3):                                                                       # glazed slits between them
        window(m, (face(.48)[0] - ny * a, face(.48)[1] + nx * a), ang, .62, g + 6.2, 26.6, "square", SHADE, fw=.08, proud=.06,
               depth=.1, sill=False)


def build(p):
    a, b = p["outline"][0], p["outline"][1]
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    c, s = math.cos(th), math.sin(th)
    quad = [(x * c + y * s, -x * s + y * c) for x, y in p["outline"]]
    core = inset(quad, FACE + R)
    m = KitMesh()
    base = p["ground_min"] - .3
    ring(m, core, R, base, PARAPET, GROOVE)                       # the walls: the grooves between the bands
    ring(m, core, R + .12, base - .03, BANDS[0] - .55, CREAM)     # the ground and first storeys
    for z in BANDS:
        ring(m, core, R + .28, z, z + .65, CREAM)                  # the bands, round the corners
    ring(m, core, R + .3, PARAPET - .2, PARAPET + .15, SHADE)    # the coping
    front(m, core, 0, GW)                                         # Wilton Road
    front(m, core, 2, GV)                                         # Vauxhall Bridge Road
    # the roofs: the auditorium's raised roof and the stage end
    box(m, -11.0, 9.0, -11.0, 11.0, PARAPET - .3, 26.2, UPPER)
    box(m, -11.2, 9.2, -11.2, 11.2, 26.1, 26.4, SHADE)
    box(m, 13.5, 22.5, -12.0, 11.5, PARAPET - .32, 26.9, UPPER)
    box(m, 13.3, 22.7, -12.2, 11.7, 26.8, 27.1, SHADE)
    turn(m, th)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
