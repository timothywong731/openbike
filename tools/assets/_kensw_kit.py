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
    kit.feat(m, o, ang, [(-w / 2, z0), (w / 2, z0), (0, z1)], d0, d1, color)



def _along(axis, a, b, z):
    """A point at a along the ridge and b across it, for a ridge along u (axis "u") or along v."""
    return (a, b, z) if axis == "u" else (b, a, z)


def house(m, axis, a0, a1, b0, b1, z0, eave, ridge, wall, roof, ov=.35, t=.35, gables=True):
    """A gabled range: walls from z0 under a pitched roof whose ridge runs along axis from a0 to a1 over b0..b1. The roof is two
    slabs t thick (vertical), their top faces through the eaves line (b0 - ov or b1 + ov at eave) and the ridge (mid-span at ridge),
    crossing 15 cm past the ridge so they close it; the walls' gable tops stop 5 cm inside the slabs. gables=False: hipless flat
    ends are still gables, but the roof overhangs a0/a1 by only 2 cm (a wall continues past them)."""
    bm = (b0 + b1) / 2
    s = (ridge - eave) / (bm - b0 + ov)
    under = lambda b: eave + (min(b, 2 * bm - b) - (b0 - ov)) * s - t
    sec = [(b0, z0), (b1, z0), (b1, under(b1) + .05), (bm, under(bm) + .05), (b0, under(b0) + .05)]
    solid(m, [[_along(axis, a, b, z) for b, z in sec] for a in (a0, a1)], wall)
    e = .3 if gables else .02
    for sgn in (1, -1):
        edge, tip = (b0 - ov, bm + .15) if sgn == 1 else (b1 + ov, bm - .15)
        top = lambda b: eave + abs(b - edge) * s
        sec = [(edge, top(edge)), (tip, top(tip)), (tip, top(tip) - t), (edge, top(edge) - t)]
        solid(m, [[_along(axis, a, b, z) for b, z in sec] for a in (a0 - e, a1 + e)], roof)


def lean(m, axis, a0, a1, b_low, b_high, z_low, z_high, roof, t=.3):
    """A lean-to roof slab along axis from a0 to a1, falling from z_high over b_high to z_low over b_low."""
    sec = [(b_low, z_low), (b_high, z_high), (b_high, z_high - t), (b_low, z_low - t)]
    solid(m, [[_along(axis, a, b, z) for b, z in sec] for a in (a0, a1)], roof)


def aisle(m, axis, a0, a1, b_out, b_in, z0, z_low, z_high, wall, roof, ov=.25, t=.3):
    """An aisle along axis from a0 to a1: its outer wall at b_out, running into the higher wall at b_in, under a lean-to roof that
    falls from z_high at b_in to z_low at the eaves (ov past b_out). The wall's sloped top stops 5 cm inside the slab."""
    sgn = 1 if b_in > b_out else -1
    edge = b_out - sgn * ov
    s = (z_high - z_low) / abs(b_in + sgn * .05 - edge)
    top = lambda b: z_low + abs(b - edge) * s
    sec = [(b_out, z0), (b_in, z0), (b_in, top(b_in) - t + .05), (b_out, top(b_out) - t + .05)]
    solid(m, [[_along(axis, a, b, z) for b, z in sec] for a in (a0, a1)], wall)
    lean(m, axis, a0 - .02, a1 + .02, edge, b_in + sgn * .05, z_low, top(b_in + sgn * .05), roof, t)
