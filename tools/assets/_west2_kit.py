"""Shared set-up for the 1.6.4 west2 landmark builders (tools/assets/west2_<name>.py; build_assets.py runs those, never this): Vauxhall
and Nine Elms (the bus station canopy, St George Wharf Tower), Kensington Gore (the Royal College of Organists, the Royal College of
Art's Darwin Building) and Knightsbridge (One Hyde Park).

The builders reuse the covent group's helpers (_covent_kit.py: the borough group's windows, plinths and survey runner, the tower
group's rings, the fleet group's lane-rule guard, strips and ring bands) as they are; this module only points the kit at
lm164_west2_survey.json and adds glass(), a prism on the Heritage Window glazing (the cityeast group's Tower 42 does the same).
"""
import _borough_kit as kit
from _covent_kit import *  # noqa: F401,F403  (the builders take the covent helpers from here; importing it points the kit at its survey)
from _covent_kit import GLASS, plinth

kit.SURVEY = kit.HERE / "lm164_west2_survey.json"


def glass(m, ring, z0, z1):
    """A prism of glass on the Heritage Window glazing (it lights at night)."""
    k = len(m.finishes)
    plinth(m, ring, z0, z1, GLASS)
    m.finishes[k:] = [(GLASS, True)] * (len(m.finishes) - k)
