"""Shared set-up for the 1.6.2 Sloane Square landmark builders (tools/assets/sloane_*.py; build_assets.py runs those, never this).

The builders reuse the Chelsea group's helpers (_chelsea_kit.py) as they are; this module only points the kit's main at
lm162_sloane_survey.json and adds the Sloane group's swatches. That survey ran with --route chelsea-bridge-knightsbridge, so each
frame's +y faces the ride (Sloane Square or Sloane Street) and an edge's outward normal says which front it is.
"""
import json
import math

import _chelsea_kit as kit
from _chelsea_kit import *  # noqa: F401,F403  (the builders take the Chelsea helpers from here)

kit.SURVEY = json.loads((kit.HERE / "lm162_sloane_survey.json").read_text(encoding="utf-8"))
kit.TONES |= {
    "s-panel": "c9d3c8",        # Peter Jones's pale green-grey spandrel glass, opaque
    "s-bronze": "a98a4e",       # its bronze-gold mullions (lighter than #5a3b30, so not read as glass)
    "s-white": "ece8dd",        # painted render: the canopy slab, the roof drum
    "s-fascia": "5e6066",       # the dark fascia over the shopfronts
}
main = kit.main


def facing(a, b):
    """The bearing-frame direction an edge's outward normal points (CCW ring): its angle from +y in degrees, 0 facing the ride."""
    nx, ny = b[1] - a[1], -(b[0] - a[0])
    return abs(math.degrees(math.atan2(nx, ny)))
