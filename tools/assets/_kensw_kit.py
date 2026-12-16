"""Shared set-up for the 1.6.3 kensw landmark builders (tools/assets/kensw_*.py; build_assets.py runs those, never this): South
Kensington, Chelsea, Hammersmith and Kew Bridge.

The builders reuse the borough group's helpers (_borough_kit.py: window, door, feat, plinth, column, run) and the fleet group's
lane-rule guard as they are; this module only points the kit at lm163_kensw_survey.json and adds two plan helpers. Each builder
works in its building's own axis frame (u along the plan's main axis, TH radians anticlockwise of the survey frame's x; v square to
it; z metres OD), then turn()s the mesh back into the survey frame before the guard and the export.
"""
import _fleet_kit  # noqa: F401  (imported first: it points the shared kit at its own survey, which the next line replaces)
import _borough_kit as kit
from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)
from _fleet_kit import guard  # noqa: F401
from city_landmarks import solid

kit.SURVEY = kit.HERE / "lm163_kensw_survey.json"


def square(m, cx, cy, levels, color):
    """A square-plan solid through (z, half-width[, half-depth]) levels about (cx, cy): a tapering shaft, a stepped cornice."""
    rings = []
    for lv in levels:
        z, a = lv[0], lv[1]
        b = lv[2] if len(lv) > 2 else a
        rings.append([(cx - a, cy - b, z), (cx + a, cy - b, z), (cx + a, cy + b, z), (cx - a, cy + b, z)])
    solid(m, rings, color)


def gable_end(m, o, ang, w, z0, z1, d0, d1, color):
    """A triangular gable face (base w wide at z0, apex at z1) on the wall through o facing ang, d0..d1 off the wall."""
    feat(m, o, ang, [(-w / 2, z0), (w / 2, z0), (0, z1)], d0, d1, color)

