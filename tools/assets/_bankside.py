"""Shared helpers for the 1.6.3 bankside landmarks (tools/assets/bankside_<name>.py, one standalone builder each): the river front
from London Bridge to St Katharine Docks, along the tower-bridge ride.

The tower group's kit (_tower.py, itself on _borough_kit.py) pointed at lm163_bankside_survey.json: each builder reads its survey
entry (the OSM outline in the survey frame, x across and +y facing the ride; the EA LiDAR heights, metres OD), builds a KitMesh and
calls run(). Two materials: London Finish, and Heritage Window for every pane.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _tower   # noqa: E402
from _tower import GLASS, ccw, door, face, feat, grow, loft, plinth, rect, section, to_uv, turn, window   # noqa: E402,F401

_tower.SURVEY = json.loads((HERE / "lm163_bankside_survey.json").read_text(encoding="utf-8"))   # ponytail: run() reads it at call
SURVEY = _tower.SURVEY
run = _tower.run
