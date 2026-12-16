"""Shared set-up for the 1.6.4 citychurches landmark builders (tools/assets/citychurches_*.py; build_assets.py runs those, never this).

Wren's City churches and their neighbours. The builders reuse the borough group's helpers (_borough_kit.py) and the fleet group's
lane-rule guard as they are; this module only points the kit at lm164_citychurches_survey.json (no --route: each frame's +y is grid
north, x east).
"""
import _borough_kit as kit
from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)
from _fleet_kit import guard  # noqa: F401  (importing it points the kit at the fleet survey: set ours after)

kit.SURVEY = kit.HERE / "lm164_citychurches_survey.json"
