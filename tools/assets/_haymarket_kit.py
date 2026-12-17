"""Shared set-up for the 1.6.3 Haymarket landmark builders (tools/assets/haymarket_*.py; build_assets.py runs those, never this):
the Theatre Royal Haymarket, His Majesty's Theatre, the National Portrait Gallery, St James's Church Piccadilly and the Royal
Institution.

The builders reuse the St James's group's helpers (_stjames_kit.py, on the borough group's windows, doors and columns) as they are;
this module points that kit at lm163_haymarket_survey.json (no ride passes within 80 m of four of them, so their frame is x east,
y north; St James's faces the albert-bridge ride on Piccadilly), and adds a band round a ring and the fleet group's lane-rule
guard. Each builder works in its building's own axis frame (to_uv, turn) and calls run().
"""
import json

import _stjames_kit as kit
from _stjames_kit import *  # noqa: F401,F403  (the builders take the St James's helpers from here)
from _tower import ccw, giant, grow   # noqa: F401
from _fleet_kit import guard   # noqa: F401
from _borough_kit import plinth

kit.SURVEY = SURVEY = json.loads((kit.HERE / "lm163_haymarket_survey.json").read_text(encoding="utf-8"))


def course(m, ring, z0, z1, proud, color):
    """A band right round a (possibly concave) ring from z0 to z1, its face proud of the walls by proud."""
    plinth(m, grow(ring, proud), z0, z1, color)


def rakes(m, o, ang, half, zb, zp, n0, n1, color, w=.4):
    """A pediment's two raking cornices on the wall through o (normal ang): strips from the ends (half either side, at zb) up to the
    apex (zp), w deep at the apex, n0..n1 off the wall; they stop 2 cm past the apex so their end faces never meet."""
    for s in (-1, 1):
        kit.feat(m, o, ang, [(s * (half + .2), zb - .02), (s * (half - .5), zb - .02), (-s * .02, zp - .02), (-s * .02, zp + w)], n0, n1,
             color)
