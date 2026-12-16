"""Shared set-up for the 1.6.4 cityarch landmarks (tools/assets/cityarch_*.py; build_assets.py runs those, never this): Temple Bar,
Paternoster Square Column, the National Firefighters Memorial, Little Ben and the Seven Dials pillar.

The builders reuse the borough group's helpers (_borough_kit.py) and the fleet group's lane guard (_fleet_kit.guard: below 2.3 m over
the street every vertex stands inside the survey outline); this module points the kit at lm164_cityarch_survey.json (written by
_cityarch_survey.py) and adds the section, disc and figure helpers the arches, columns and statues share.
"""
import math

import _borough_kit as kit
from _fleet_kit import guard   # noqa: F401  (importing it points the kit at the fleet survey: set ours after)
from _borough_kit import *  # noqa: F401,F403
from city_landmarks import box, lathe, solid   # noqa: F401

kit.SURVEY = kit.HERE / "lm164_cityarch_survey.json"


def axis(p):
    """The survey outline's longest edge's angle from the frame's x: the structure's main axis."""
    ring = [tuple(q) for q in p["outline"]]
    a, b = max(zip(ring, ring[1:] + ring[:1]), key=lambda e: math.dist(*e))
    return math.atan2(b[1] - a[1], b[0] - a[0])


def north_v(p, th):
    """+1 if grid north lies on the +v side of the axis frame at th, else -1 (the frame's +y is the survey bearing)."""
    b = math.radians(p["bearing"])
    nx, ny = -math.sin(b), math.cos(b)                       # grid north in the survey frame
    return 1 if -nx * math.sin(th) + ny * math.cos(th) > 0 else -1


def arc(a, b, zs, za, n):
    """An arch's intrados from its left springing (a, zs) over the crown (.., za) to (b, zs): round when za - zs is half the span,
    segmental when less. Both springings included."""
    w, h = (b - a) / 2, za - zs
    r = (w * w + h * h) / (2 * h)
    t0 = math.asin(min(1.0, w / r))
    c = ((a + b) / 2, za - r)
    return [(c[0] - r * math.sin(t0 * (1 - 2 * i / n)), c[1] + r * math.cos(t0 * (1 - 2 * i / n))) for i in range(n + 1)]


def arcaded(x0, x1, z0, z1, openings, n=8):
    """A wall section in (u, z) from x0 to x1 and z0 to z1, its openings (a, b, springing, crown) cut up from z0."""
    pts = [(x0, z0)]
    for a, b, zs, za in sorted(openings):
        pts += [(a, z0)] + arc(a, b, zs, za, n) + [(b, z0)]
    return pts + [(x1, z0), (x1, z1), (x0, z1)]


def band_arch(a, b, zs, za, d, n=8, foot=0.0):
    """The horseshoe band round an arch's opening, d wide, from foot under the springings: (u, z) points, anticlockwise."""
    inner = arc(a, b, zs, za, n)
    outer = arc(a - d, b + d, zs, za + d, n)
    if not foot:
        return outer + inner[::-1]
    return [(a - d, zs - foot)] + outer + [(b + d, zs - foot), (b, zs - foot)] + inner[::-1] + [(a, zs - foot)]


def slab_v(m, section, v0, v1, color, sheen=False):
    """A (u, z) section run across v from v0 to v1 (the axis frame's y)."""
    solid(m, [[(u, v0, z) for u, z in section], [(u, v1, z) for u, z in section]], color, sheen)


def circle(cx, cz, r, sides=12, phase=0.0):
    return [(cx + r * math.cos(phase + a * math.tau / sides), cz + r * math.sin(phase + a * math.tau / sides)) for a in range(sides)]


def figure(m, x, y, z, h, color, facing, crown=None, staff=False, sheen=False):
    """A standing robed figure h tall on z, stylised and faceted: the robe's skirt and body, the shoulders, the head, the arms (one
    across the chest, one down, or holding a staff), and a crown (its colour) when given. facing: the angle it looks toward."""
    k = h / 1.95
    c, s = math.cos(facing), math.sin(facing)
    at = lambda f, l, dz: (x + f * c - l * s, y + f * s + l * c, z + dz)    # forward, left, up
    lathe(m, x, y, [(z, .34 * k), (z + .2 * k, .33 * k), (z + .95 * k, .25 * k), (z + 1.35 * k, .26 * k), (z + 1.55 * k, .3 * k),
                    (z + 1.62 * k, .16 * k)], color, 8, sheen)
    lathe(m, x + .02 * k * c, y + .02 * k * s, [(z + 1.6 * k, .09 * k), (z + 1.66 * k, .12 * k), (z + 1.86 * k, .12 * k),
                                                (z + 1.95 * k, .07 * k)], color, 6, sheen)
    m.beam(at(0, .28 * k, 1.5 * k), at(.2 * k, .12 * k, 1.12 * k), .065 * k, color, 5)            # the near arm, across the chest
    m.beam(at(0, -.28 * k, 1.5 * k), at(.08 * k, -.3 * k, .95 * k), .065 * k, color, 5)          # the other, down
    if staff:
        m.beam(at(.12 * k, -.32 * k, .55 * k), at(.16 * k, -.34 * k, 1.75 * k), .025 * k, color, 4)
    if crown:
        lathe(m, x, y, [(z + 1.9 * k, .1 * k), (z + 2.0 * k, .12 * k)], crown, 6, sheen)
