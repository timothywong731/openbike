"""Shared set-up for the 1.6.3 fleet landmark builders (tools/assets/fleet_*.py; build_assets.py runs those, never this).

The builders reuse the borough group's helpers (_borough_kit.py) as they are; this module only points the kit at
lm163_fleet_survey.json (run with --route canary-wharf, so each frame's +y faces the Strand or Fleet Street) and adds the lane-rule
guard: below 2.3 m over the street every vertex stands inside the OSM outline.
"""
import math

import _borough_kit as kit
from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)

kit.SURVEY = kit.HERE / "lm163_fleet_survey.json"


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _inside(p, ring):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def guard(m, p, street):
    """The lane rule: every vertex below street + 2.3 m stands inside the survey outline (or on it, within 2 cm). Call after turn()."""
    ring = [tuple(q) for q in p["outline"]]
    bad = [v for v in m.verts if v[2] < street + 2.3 and not _inside(v, ring)
           and min(_seg_dist(v, a, b) for a, b in zip(ring, ring[1:] + ring[:1])) > .02]
    assert not bad, ("outside the footprint below 2.3 m", len(bad), bad[:4])
