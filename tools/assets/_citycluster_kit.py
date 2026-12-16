"""Shared set-up for the 1.6.4 City cluster towers (tools/assets/citycluster_*.py; build_assets.py runs those, never this).

The towers round Bishopsgate, St Mary Axe and Lime Street. The builders reuse the borough group's helpers (_borough_kit.py), the 1.6.3
tower helpers (_tower.py) and the fleet group's lane-rule guard as they are; this module points the kit at lm164_citycluster_survey.json
(no --route: each frame is x east, y north) and adds the curtain-wall tier every tower is stacked from.
"""
import _borough_kit as kit
from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)
from _fleet_kit import guard  # noqa: F401  (importing it points the kit at the fleet survey: set ours after)
from _tower import ccw, grow
from city_landmarks import along_edges

kit.SURVEY = kit.HERE / "lm164_citycluster_survey.json"


def glass(m, ring, z0, z1, color, sheen=True):
    """A prism on the ring in the colour on the Heritage Window glazing (it lights at night; sheen=False: a clad wall)."""
    k = len(m.finishes)
    kit.plinth(m, ring, z0, z1, color)
    m.finishes[k:] = [(color, sheen)] * (len(m.finishes) - k)


def band(m, ring, z0, z1, d, color):
    """A prism on the ring grown d out: a spandrel, a coping or a louvre band standing d proud of the glass."""
    kit.plinth(m, grow(ring, d), z0, z1, color)


def tier(m, ring, z0, z1, c, floor, first=None, fins=None, louvre=None, coping=.25, sheen=True):
    """One curtain-walled tier on a CCW ring from z0 to z1: the glass, a spandrel band at every floor from first (default z0 +
    floor) up, full-height mullions (fins: (pitch, colour) or None), a louvred plant band at the top (louvre: its height, or None)
    and a coping. c: {"glass", "band", "louvre", "coping"} colours; sheen=False clads the tier instead of glazing it."""
    ring = ccw(ring)
    glass(m, ring, z0, z1, c["glass"], sheen)
    top = z1 - (louvre or 0)
    z = first if first is not None else z0 + floor
    while z < top - 1.0:
        band(m, ring, z - .25, z + .25, .05, c["band"])
        z += floor
    if louvre:
        band(m, ring, top, z1 - coping - .02, .08, c["louvre"])
    if fins:
        along_edges(m, ring, fins[0], .07, .3, .2, z0 + .06, z1 - .05, fins[1], margin=.6)   # their feet 6 cm up: off the cap below
    band(m, ring, z1 - coping, z1 + .2, .12, c["coping"])
