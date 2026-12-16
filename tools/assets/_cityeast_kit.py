"""Shared set-up for the 1.6.3 cityeast landmark builders (tools/assets/cityeast_*.py; build_assets.py runs those, never this).

Smithfield, the City's east side and the river front by the Tower. The builders reuse the borough group's helpers (_borough_kit.py)
and the fleet group's lane-rule guard as they are; this module only points the kit at lm163_cityeast_survey.json (no --route for
most: no ride passes within 130 m, so their frames' +y is grid north; One New Change faces the royal-exchange ride).
"""
import _borough_kit as kit
from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)
from _fleet_kit import guard  # noqa: F401  (importing it points the kit at the fleet survey: set ours after)

kit.SURVEY = kit.HERE / "lm163_cityeast_survey.json"
